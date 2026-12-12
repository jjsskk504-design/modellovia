"""관리자: 패션쇼 자동 수집 모니터링 (/admin/collector)

- 관리자 = collector.env의 MODELFIND_ADMIN_EMAILS에 있는 이메일로 로그인한 사용자.
  비어 있으면 '설정 대기' 안내만 보여 주고 어떤 기능도 열지 않는다.
- 읽고 쓰는 DB는 수집기와 같은 DB(collector.config.DB_NAME).
- 사진 승인은 수집기가 만든 쇼에만 가능 (기존 수동 데이터는 바꾸지 않음).
"""
import os
import secrets
import subprocess
import sys
from datetime import timedelta

from flask import Blueprint, abort, redirect, render_template, request, session, url_for

from collector import config
from collector import store as st

bp = Blueprint("admin_collector", __name__, url_prefix="/admin/collector")
ROOT = os.path.dirname(os.path.abspath(__file__))


def admin_state():
    """'ok' / 'login' / 'not_configured' / 'forbidden'"""
    if not config.ADMIN_EMAILS:
        return "not_configured"
    if not session.get("user_id"):
        return "login"
    return "ok" if (session.get("user_email") or "").lower() in config.ADMIN_EMAILS else "forbidden"


def require_admin():
    state = admin_state()
    if state == "login":
        return redirect(url_for("login"))
    if state != "ok":
        return render_template("admin_collector.html", state=state), 403
    return None


def check_csrf():
    token = session.get("admin_csrf")
    if not token or request.form.get("csrf") != token:
        abort(400)


def next_scheduled(cur, last):
    """다음 자동 수집 예정 시각: 작업 스케줄러는 첫 실행 시각부터 일정 간격으로 돌므로
    마지막 '자동' 실행 시작 + 주기. 자동 실행 기록이 없으면 마지막 실행이 적어 둔 예정 시각."""
    cur.execute("SELECT MAX(started_at) t FROM collector_run WHERE trigger_type='schedule' AND status <> 'running'")
    t = cur.fetchone()["t"]
    if t:
        nxt = t + timedelta(hours=config.INTERVAL_HOURS)
        while nxt < st.now_kst():
            nxt += timedelta(hours=config.INTERVAL_HOURS)
        return nxt
    return last["next_run_at"] if last else None


@bp.route("/")
def dashboard():
    denied = require_admin()
    if denied:
        return denied
    session.setdefault("admin_csrf", secrets.token_urlsafe(24))
    page = max(int(request.args.get("page", "1") or 1), 1)
    conn = st.connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM collector_run ORDER BY run_id DESC LIMIT 10")
        runs = cur.fetchall()
        last = next((r for r in runs if r["status"] != "running"), None)
        running = any(r["status"] == "running" for r in runs)
        cur.execute("SELECT * FROM collector_source ORDER BY enabled DESC, source_key")
        sources = cur.fetchall()
        cur.execute("""SELECT l.*, r.trigger_type FROM collector_log l LEFT JOIN collector_run r ON r.run_id = l.run_id
                       WHERE l.level IN ('error', 'warning') ORDER BY l.log_id DESC LIMIT 30""")
        logs = cur.fetchall()
        cur.execute("""SELECT COUNT(*) n FROM fashion_event WHERE collected_by IS NOT NULL
                       AND created_at >= NOW() - INTERVAL 1 DAY""")
        new_24h = cur.fetchone()["n"]
        cur.execute("""SELECT (SELECT COUNT(*) FROM fashion_event WHERE collected_by IS NOT NULL) AS collected,
                              (SELECT COUNT(*) FROM fashion_event WHERE collected_by IS NOT NULL AND event_status='scheduled') AS scheduled,
                              (SELECT COUNT(*) FROM photo_candidate WHERE status='pending') AS pending,
                              (SELECT COUNT(*) FROM photo_candidate WHERE status='approved') AS approved,
                              (SELECT COUNT(*) FROM fashion_event WHERE collected_by IS NOT NULL AND event_status='completed'
                                 AND image_verified = 0 AND COALESCE(image_status,'none') = 'none') AS no_photo""")
        totals = cur.fetchone()
        per = 30
        cur.execute("""SELECT c.*, e.brand, e.title, e.season, e.year, e.city, e.event_date, e.source_url AS event_source
                       FROM photo_candidate c JOIN fashion_event e ON e.event_id = c.event_id
                       WHERE c.status = 'pending' ORDER BY e.event_date DESC, c.candidate_id LIMIT %s OFFSET %s""",
                    (per, (page - 1) * per))
        pending = cur.fetchall()
        return render_template(
            "admin_collector.html", state="ok", runs=runs, last=last, running=running, sources=sources, logs=logs,
            new_24h=new_24h, totals=totals, pending=pending, page=page, pages=max((totals["pending"] + per - 1) // per, 1),
            next_run=next_scheduled(cur, last), db_name=config.DB_NAME, youtube_ready=bool(config.YOUTUBE_API_KEY),
            interval=config.INTERVAL_HOURS, csrf=session["admin_csrf"], msg=request.args.get("msg", ""))
    finally:
        conn.close()


@bp.route("/run", methods=["POST"])
def run_now():
    denied = require_admin()
    if denied:
        return denied
    check_csrf()
    # 화면을 기다리게 하지 않도록 따로 실행 (겹치면 수집기가 DB 잠금으로 건너뜀)
    exe = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    subprocess.Popen([exe if os.path.exists(exe) else sys.executable, "-m", "collector.run", "--manual"],
                     cwd=ROOT, creationflags=flags, close_fds=True)
    return redirect(url_for("admin_collector.dashboard", msg="started"))


@bp.route("/photo/<int:candidate_id>/<action>", methods=["POST"])
def review_photo(candidate_id, action):
    denied = require_admin()
    if denied:
        return denied
    check_csrf()
    if action not in ("approve", "reject"):
        abort(404)
    conn = st.connect()
    try:
        cur = conn.cursor()
        cur.execute("""SELECT c.*, e.collected_by FROM photo_candidate c JOIN fashion_event e ON e.event_id = c.event_id
                       WHERE c.candidate_id = %s AND c.status = 'pending'""", (candidate_id,))
        c = cur.fetchone()
        if not c or not c["collected_by"]:  # 이미 처리됐거나 기존 수동 데이터
            abort(404)
        who, now = session.get("user_email"), st.now_kst()
        if action == "approve":
            cur.execute("""UPDATE fashion_event SET image_path=%s, image_source=%s, image_credit=%s, image_rights=%s,
                           image_official=%s, image_verified=1, image_status='approved', updated_at=%s
                           WHERE event_id=%s AND collected_by IS NOT NULL""",
                        (c["image_url"], c["page_url"] or c["image_url"], (c["credit"] or "")[:150], c["rights_info"],
                         1 if c["source_key"] == "youtube" else 0, now, c["event_id"]))
            cur.execute("UPDATE photo_candidate SET status='approved', reviewed_by=%s, reviewed_at=%s WHERE candidate_id=%s",
                        (who, now, candidate_id))
            # 같은 쇼의 다른 후보는 더 볼 필요 없음
            cur.execute("""UPDATE photo_candidate SET status='rejected', reviewed_by=%s, reviewed_at=%s
                           WHERE event_id=%s AND status='pending'""", (who, now, c["event_id"]))
        else:
            cur.execute("UPDATE photo_candidate SET status='rejected', reviewed_by=%s, reviewed_at=%s WHERE candidate_id=%s",
                        (who, now, candidate_id))
            cur.execute("SELECT COUNT(*) n FROM photo_candidate WHERE event_id=%s AND status='pending'", (c["event_id"],))
            if cur.fetchone()["n"] == 0:  # 남은 후보가 없으면 다음 수집 때 다시 찾기
                cur.execute("""UPDATE fashion_event SET image_status='none', photo_retry_at=%s
                               WHERE event_id=%s AND collected_by IS NOT NULL AND image_verified = 0""", (now, c["event_id"]))
        conn.commit()
    finally:
        conn.close()
    return redirect(url_for("admin_collector.dashboard", page=request.form.get("page", 1), msg=action))
