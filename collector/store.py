"""수집 결과를 DB에 반영한다.

원칙
- 기존 수동 데이터(collected_by IS NULL)는 읽기만 하고 절대 바꾸지 않는다. 같은 쇼면 새로 등록하지 않고 건너뛴다.
- 수집기가 만든 행은 dedupe_key로 찾아 일정·상태만 갱신하고, 사진·모델 연결은 덮어쓰지 않는다.
- 사진은 photo_candidate에 '검토 대기'로만 넣는다 (승인 전에는 사이트에 표시 안 됨).
"""
import hashlib
import os
from datetime import datetime, timedelta

import pymysql

from . import config
from .normalize import brand_key
from .timeutil import KST

SOURCE_NAME = {"fhcm": "FHCM", "cnmi": "CNMI", "bfc": "British Fashion Council", "vogue_rss": "Vogue (RSS)"}
OFFICIAL = {"fhcm", "cnmi", "bfc"}  # 주최 기관 공식 캘린더
LEGACY_DAYS = 3  # 기존 데이터와 날짜가 이만큼 이내면 같은 쇼


def connect(database=None):
    return pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"), user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""), database=database or config.DB_NAME,
        charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor, autocommit=False)


def now_kst():
    return datetime.now(KST).replace(tzinfo=None)


def _row_url(show):
    """fashion_event.source_url은 UNIQUE라 쇼마다 달라야 함: 공식 페이지 주소 + #쇼 키"""
    url = f"{show['official_url']}#{show['dedupe_key']}"
    if len(url) > 255:
        url = show["official_url"][:200] + "#" + hashlib.sha1(show["dedupe_key"].encode()).hexdigest()
    return url


class Store:
    def __init__(self, conn):
        self.conn = conn
        self.cur = conn.cursor()
        self._legacy = None
        self.new_candidates = 0

    # ---------- 실행 기록·로그 ----------
    def lock(self):
        """수동 실행과 자동 실행이 겹치지 않게 (DB 이름 잠금)"""
        self.cur.execute("SELECT GET_LOCK('modelfind_collector', 0) AS ok")
        return self.cur.fetchone()["ok"] == 1

    def unlock(self):
        self.cur.execute("DO RELEASE_LOCK('modelfind_collector')")

    def start_run(self, trigger):
        # PC가 꺼지는 등으로 끝나지 못한 이전 실행은 오류로 정리 (잠금이 풀려 있으니 실행 중일 수 없음)
        self.cur.execute("UPDATE collector_run SET status='error', finished_at=%s, message='중간에 멈춤 (PC 종료 등)' "
                         "WHERE status='running'", (now_kst(),))
        self.cur.execute("INSERT INTO collector_run (trigger_type, started_at, status) VALUES (%s, %s, 'running')",
                         (trigger, now_kst()))
        self.conn.commit()
        return self.cur.lastrowid

    def finish_run(self, run_id, status, counts, message=""):
        self.cur.execute(
            """UPDATE collector_run SET finished_at=%s, status=%s, new_events=%s, updated_events=%s,
               photos_found=%s, photos_failed=%s, next_run_at=%s, message=%s WHERE run_id=%s""",
            (now_kst(), status, counts["new"], counts["updated"], counts["photos_found"], counts["photos_failed"],
             now_kst() + timedelta(hours=config.INTERVAL_HOURS), message[:1000], run_id))
        self.conn.commit()

    def log(self, run_id, source_key, level, message, detail=None):
        self.cur.execute("INSERT INTO collector_log (run_id, source_key, level, message, detail) VALUES (%s,%s,%s,%s,%s)",
                         (run_id, source_key, level, message[:1000], detail))
        self.conn.commit()

    def enabled_sources(self):
        self.cur.execute("SELECT source_key FROM collector_source WHERE enabled = 1")
        return {r["source_key"] for r in self.cur.fetchall()}

    def source_done(self, key, ok, found, error=None):
        if ok:
            self.cur.execute("""UPDATE collector_source SET status='ok', last_run_at=%s, last_success_at=%s,
                                last_error=NULL, found_total=%s WHERE source_key=%s""", (now_kst(), now_kst(), found, key))
        else:
            self.cur.execute("UPDATE collector_source SET status='error', last_run_at=%s, last_error=%s WHERE source_key=%s",
                             (now_kst(), (error or "")[:1000], key))
        self.conn.commit()

    # ---------- 기존 수동 데이터와 같은 쇼인지 ----------
    def legacy_match(self, show):
        if self._legacy is None:
            self.cur.execute("""SELECT event_id, brand, title, season, year, event_date FROM fashion_event
                                WHERE collected_by IS NULL AND activity_type = 'runway'""")
            self._legacy = []
            for r in self.cur.fetchall():
                # 기존 데이터는 'Various Shows' 브랜드일 때 제목 앞부분이 실제 브랜드
                b = r["brand"] if r["brand"] != "Various Shows" else r["title"].split(" S/S")[0].split(" F/W")[0]
                self._legacy.append((brand_key(b), r))
        bk = brand_key(show["brand"])
        for key, r in self._legacy:
            if key != bk:
                continue
            if r["event_date"] and show["start_local"]:
                if abs((r["event_date"] - show["start_local"].date()).days) <= LEGACY_DAYS:
                    return r["event_id"]
            elif r["season"] == show["season"] and r["year"] == show["year"]:
                men = "men" in r["title"].lower()
                if men == (show["show_type"] == "menswear"):
                    return r["event_id"]
        return None

    # ---------- 쇼 한 건 반영 ----------
    def upsert(self, show):
        """'new' / 'updated' / 'unchanged' / 'legacy' 중 하나를 돌려준다."""
        if self.legacy_match(show):
            return "legacy"
        self.cur.execute("SELECT * FROM fashion_event WHERE dedupe_key = %s", (show["dedupe_key"],))
        row = self.cur.fetchone()
        t = now_kst()
        if row is None:
            self.cur.execute(
                """INSERT INTO fashion_event
                   (brand, title, activity_type, season, year, city, event_date, date_text, info_source, source_url,
                    info_verified, event_status, show_type, start_local, local_timezone, start_kst, video_url,
                    image_status, photo_attempts, dedupe_key, collected_by, last_seen_at, updated_at)
                   VALUES (%s,%s,'runway',%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'none',0,%s,%s,%s,%s)""",
                (show["brand"], show["title"], show["season"], show["year"], show["city"],
                 show["start_local"].date() if show["start_local"] else None,
                 f"{show['start_local']:%m/%d/%Y}" if show["start_local"] else None,
                 SOURCE_NAME.get(show["source_key"], show["source_key"]), _row_url(show),
                 1 if show["source_key"] in OFFICIAL else 0, show["event_status"], show["show_type"],
                 show["start_local"], show["local_timezone"], show["start_kst"], show["video_url"],
                 show["dedupe_key"], show["source_key"], t, t))
            self.add_candidate(self.cur.lastrowid, show)
            return "new"

        # 이미 있는 수집 행: 일정 정보만 비교해 바뀐 것만 갱신 (사진·모델·출처 칸은 그대로)
        changes = {}
        if show["start_local"]:  # 날짜가 있는 출처만 일정을 바꿀 수 있음 (Vogue RSS는 날짜 없음)
            for col in ("city", "start_local", "local_timezone", "start_kst"):
                if show[col] is not None and row[col] != show[col]:
                    changes[col] = show[col]
            if row["event_date"] != show["start_local"].date():
                changes["event_date"] = show["start_local"].date()
                changes["date_text"] = f"{show['start_local']:%m/%d/%Y}"
        if show["video_url"] and not row["video_url"]:
            changes["video_url"] = show["video_url"]
        if row["event_status"] == "scheduled" and show["event_status"] == "completed":
            changes["event_status"] = "completed"
        sets = ", ".join(f"{c}=%s" for c in changes)
        self.cur.execute(f"UPDATE fashion_event SET {sets + ', ' if sets else ''}last_seen_at=%s"
                         f"{', updated_at=%s' if changes else ''} WHERE event_id=%s",
                         (*changes.values(), t, *([t] if changes else []), row["event_id"]))
        self.add_candidate(row["event_id"], show)
        return "updated" if changes else "unchanged"

    def add_candidate(self, event_id, show):
        """사진 후보를 검토 대기로 저장 (같은 이미지 주소는 한 번만)"""
        if not show.get("image_url"):
            return False
        self.cur.execute(
            """INSERT IGNORE INTO photo_candidate (event_id, image_url, page_url, source_key, credit, rights_info, match_note)
               VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            (event_id, show["image_url"][:700], (show.get("image_page") or "")[:700] or None, show["source_key"],
             show.get("image_credit"), "사용 권한 미확인 - 관리자 검토 필요",
             f"{show['brand']} {show['season']} {show['year']} ({show['source_key']})"))
        if self.cur.rowcount:
            self.new_candidates += 1
            self.cur.execute("UPDATE fashion_event SET image_status='pending_review' WHERE event_id=%s AND collected_by IS NOT NULL "
                             "AND (image_status IS NULL OR image_status='none')", (event_id,))
            return True
        return False

    def close_past_shows(self):
        """일정이 지난 예정 쇼를 종료로 (수집기가 만든 행만)"""
        self.cur.execute("""UPDATE fashion_event SET event_status='completed', updated_at=%s
                            WHERE collected_by IS NOT NULL AND event_status='scheduled' AND start_kst < %s""",
                         (now_kst(), now_kst()))
        return self.cur.rowcount
