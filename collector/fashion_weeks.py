"""패션위크 전체 일정 (예정된 패션쇼 탭).

공식 주최 기관이 발표한 기간만 database/fashion_weeks.json 에 적고, 여기서 DB(fashion_week)에 반영한다.
  - week_key 로 같은 일정을 찾아 중복 없이 넣고, 날짜·상태·출처가 바뀌면 그 행만 고친다.
  - status: announced(발표) / unannounced(일정 미발표, 날짜 비움) / cancelled(취소).
  - 수집 때마다 공식 페이지를 다시 읽어 확인한 날짜 문구(source_quote)가 아직 있는지 본다.
    없으면 verify_state='needs_review' 로만 표시하고 날짜는 바꾸지 않는다 (사람이 공식 페이지 확인 후 JSON 수정).
shortcut: 새 시즌 날짜는 자동 파싱하지 않고 JSON에 사람이 추가, 주최 측 페이지 형식이 안정되면 출처별 파서로 바꿀 것.

  py -m collector.fashion_weeks           → JSON 반영 + 공식 페이지 재확인
  py -m collector.fashion_weeks --no-check → JSON 반영만
"""
import html
import json
import os
import re
import sys

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "database", "fashion_weeks.json")
FIELDS = ["name", "name_ko", "city", "city_ko", "country", "country_ko", "season", "collection", "year",
          "start_date", "end_date", "status", "organizer", "source_url", "source_quote", "checked_at"]
STATUSES = {"announced", "unannounced", "cancelled"}


def load(path=DATA):
    weeks = json.load(open(path, encoding="utf-8"))["weeks"]
    for w in weeks:
        assert w["status"] in STATUSES, w["key"]
        # 발표된 일정만 날짜가 있다 (미발표 일정에 날짜를 만들어 넣지 않게)
        assert (w["status"] == "unannounced") == (w["start_date"] is None), w["key"]
        assert not w["start_date"] or w["start_date"] <= w["end_date"], w["key"]
    return weeks


def sync(conn, weeks):
    """JSON → DB. 반환: {'new': n, 'updated': n, 'unchanged': n, 'changes': [...]}"""
    out = {"new": 0, "updated": 0, "unchanged": 0, "changes": []}
    with conn.cursor() as cur:
        for w in weeks:
            cur.execute("SELECT * FROM fashion_week WHERE week_key = %s", (w["key"],))
            row = cur.fetchone()
            values = [w.get(f) for f in FIELDS]
            if not row:
                cur.execute(f"INSERT INTO fashion_week (week_key, {', '.join(FIELDS)}) VALUES (%s{', %s' * len(FIELDS)})",
                            [w["key"]] + values)
                out["new"] += 1
                continue
            diff = [f for f in FIELDS if str(row[f] if row[f] is not None else "") != str(w.get(f) if w.get(f) is not None else "")]
            if diff:
                cur.execute(f"UPDATE fashion_week SET {', '.join(f + ' = %s' for f in FIELDS)}, verify_state = NULL WHERE week_key = %s",
                            values + [w["key"]])
                out["updated"] += 1
                out["changes"].append(f"{w['key']}: {', '.join(diff)}")
            else:
                out["unchanged"] += 1
    conn.commit()
    return out


def normalize(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text))).replace("–", "-").lower()


assert normalize("15 &ndash; 19 <b>gennaio</b>\n2027") == "15 - 19 gennaio 2027"


def verify(conn, fetch=None):
    """공식 페이지에 날짜 문구가 아직 있는지 확인. 반환: {'ok': n, 'needs_review': [...], 'failed': [...]}"""
    if fetch is None:
        from .net import fetch
    out = {"ok": 0, "needs_review": [], "failed": []}
    pages = {}
    with conn.cursor() as cur:
        cur.execute("SELECT week_key, source_url, source_quote FROM fashion_week WHERE status = 'announced' AND source_quote IS NOT NULL")
        for w in cur.fetchall():
            try:
                if w["source_url"] not in pages:
                    pages[w["source_url"]] = normalize(fetch(w["source_url"]).decode("utf-8", "ignore"))
                state = "ok" if normalize(w["source_quote"]) in pages[w["source_url"]] else "needs_review"
            except Exception as e:  # 접속 실패는 일정 자체를 바꾸지 않고 기록만
                state = "fetch_failed"
                out["failed"].append(f"{w['week_key']}: {e}")
            cur.execute("UPDATE fashion_week SET verify_state = %s, verified_at = NOW() WHERE week_key = %s", (state, w["week_key"]))
            if state == "ok":
                out["ok"] += 1
            elif state == "needs_review":
                out["needs_review"].append(w["week_key"])
    conn.commit()
    return out


def run(conn, check=True):
    weeks = load()
    result = sync(conn, weeks)
    if check:
        result["verify"] = verify(conn)
    return result


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from collector.store import connect
    c = connect()
    print(run(c, check="--no-check" not in sys.argv))
    c.close()
