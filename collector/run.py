"""수집 실행.
  py -m collector.run --dry-run    → 각 출처를 읽어 결과만 보여 줌 (DB에 쓰지 않음)
  py -m collector.run              → DB에 반영 (자동 실행용)
  py -m collector.run --manual     → 관리자 수동 실행으로 기록
한 출처가 실패해도 다른 출처는 계속 진행하고, 결과·오류는 collector_run / collector_log에 남긴다."""
import argparse
import collections
import os
import sys
import time
import traceback
from datetime import datetime

from . import config
from .normalize import merge_sittings
from .sources import SOURCES


def collect_all(only=None):
    results = {}
    for src in SOURCES:
        if only is not None and src.SOURCE_KEY not in only:
            continue
        try:
            shows, warnings = src.collect()
        except Exception as e:  # 파서 버그도 다른 출처를 멈추지 않게
            shows, warnings = [], [f"수집 중 오류: {type(e).__name__}: {e}"]
        results[src.SOURCE_KEY] = (merge_sittings(shows), warnings)
    return results


def print_dry(results, samples):
    total = 0
    for key, (shows, warnings) in results.items():
        total += len(shows)
        st = collections.Counter(s["event_status"] for s in shows)
        dup = len(shows) - len({s["dedupe_key"] for s in shows})
        print(f"\n[{key}] 쇼 {len(shows)}건 (예정 {st['scheduled']}, 종료 {st['completed']}), 같은 키 중복 {dup}건")
        for w in warnings:
            print("  경고:", w)
        for s in shows[:samples]:
            when = f"{s['start_local']:%Y-%m-%d %H:%M} 현지 / {s['start_kst']:%Y-%m-%d %H:%M} 한국" if s["start_local"] else "날짜 미상"
            print(f"  - {s['title']} | {s['show_type']} | {s['city'] or '-'} | {when} | {s['event_status']}"
                  f"{' | 사진 후보 있음' if s['image_url'] else ''}{' | 영상 있음' if s['video_url'] else ''}")
    print(f"\n합계 {total}건 (DB에는 쓰지 않음)")


def file_log(msg):
    """DB에 못 남기는 상황(접속 실패 등)까지 기록하는 파일 로그: logs/collector.log"""
    os.makedirs(os.path.dirname(config.LOG_FILE), exist_ok=True)
    with open(config.LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")
    print(msg)


def connect_with_retry():
    """DB가 꺼져 있으면 몇 번 기다렸다 다시 시도. 끝내 실패하면 None (다음 주기에 다시 실행됨)"""
    from . import store as st
    for attempt in range(1, config.DB_RETRIES + 1):
        try:
            return st.connect()
        except Exception as e:
            file_log(f"DB 접속 실패 {attempt}/{config.DB_RETRIES} ({config.DB_NAME}): {e}")
            if attempt < config.DB_RETRIES:
                time.sleep(config.DB_RETRY_SECONDS)
    return None


def run_to_db(trigger):
    from . import store as st
    file_log(f"수집 시작 ({trigger}, DB={config.DB_NAME})")
    conn = connect_with_retry()
    if conn is None:
        file_log("DB에 접속하지 못해 이번 수집을 건너뜀. 다음 주기에 다시 시도함")
        return 1
    db = st.Store(conn)
    if not db.lock():
        file_log("다른 수집이 실행 중이라 이번 실행은 건너뜀")
        conn.close()
        return 0
    run_id = db.start_run(trigger)
    counts = collections.Counter(new=0, updated=0, photos_found=0, photos_failed=0)
    failed = []
    try:
        enabled = db.enabled_sources()
        results = collect_all(enabled)
        for key, (shows, warnings) in results.items():
            result = collections.Counter()
            try:
                for s in shows:
                    result[db.upsert(s)] += 1
                conn.commit()
            except Exception as e:  # DB 오류: 이 출처 분량만 되돌리고 다음 출처로
                conn.rollback()
                failed.append(key)
                db.log(run_id, key, "error", f"DB 반영 실패: {e}", traceback.format_exc())
                db.source_done(key, False, 0, str(e))
                continue
            counts["new"] += result["new"]
            counts["updated"] += result["updated"]
            for w in warnings:
                db.log(run_id, key, "warning", w)
            ok = bool(shows) or not warnings
            if not ok:
                failed.append(key)
            db.source_done(key, ok, len(shows), "; ".join(warnings) if not ok else None)
            db.log(run_id, key, "info", f"읽음 {len(shows)}건: 신규 {result['new']}, 변경 {result['updated']}, "
                                        f"변화 없음 {result['unchanged']}, 기존 데이터와 같은 쇼 {result['legacy']}")
        closed = db.close_past_shows()
        conn.commit()
        # 끝난 쇼의 사진 후보 찾기 (실패해도 일정 수집 결과는 그대로 둠)
        try:
            from . import photos
            found, missed = photos.run(db, run_id, results.get("vogue_rss", ([], []))[0])
        except Exception as e:
            conn.rollback()
            found, missed = 0, 0
            db.log(run_id, None, "error", f"사진 검색 실패: {e}", traceback.format_exc())
        # 패션위크 전체 일정: 공식 발표 JSON 반영 + 공식 페이지 재확인 (실패해도 쇼 수집 결과는 그대로)
        try:
            from . import fashion_weeks
            fw = fashion_weeks.run(conn)
            v = fw["verify"]
            db.log(run_id, "fashion_weeks", "warning" if v["needs_review"] or v["failed"] else "info",
                   f"패션위크 신규 {fw['new']}, 변경 {fw['updated']}, 재확인 {v['ok']}건 OK"
                   + (f", 재확인 필요 {', '.join(v['needs_review'])}" if v["needs_review"] else "")
                   + (f", 접속 실패 {len(v['failed'])}건" if v["failed"] else ""))
        except Exception as e:
            conn.rollback()
            db.log(run_id, "fashion_weeks", "error", f"패션위크 일정 반영 실패: {e}", traceback.format_exc())
        counts["photos_found"] = db.new_candidates + found
        counts["photos_failed"] = missed
        status = "ok" if not failed else ("error" if len(failed) == len(enabled) else "partial")
        msg = f"신규 {counts['new']}, 변경 {counts['updated']}, 종료 처리 {closed}, " \
              f"사진 후보 {counts['photos_found']} (못 찾음 {missed})" + (f", 실패 출처: {', '.join(failed)}" if failed else "")
        db.finish_run(run_id, status, counts, msg)
        file_log(f"[run {run_id}] {status}: {msg}")
        return 0 if status != "error" else 1
    except Exception as e:
        conn.rollback()
        db.log(run_id, None, "error", f"수집 실행 실패: {e}", traceback.format_exc())
        db.finish_run(run_id, "error", counts, str(e))
        file_log(f"[run {run_id}] error: {e}")
        return 1
    finally:
        db.unlock()
        conn.close()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="DB에 쓰지 않고 결과만 출력")
    ap.add_argument("--manual", action="store_true", help="관리자 수동 실행으로 기록")
    ap.add_argument("--samples", type=int, default=3)
    args = ap.parse_args(argv)
    if args.dry_run:
        print_dry(collect_all(), args.samples)
        return 0
    return run_to_db("manual" if args.manual else "schedule")


if __name__ == "__main__":
    sys.exit(main())
