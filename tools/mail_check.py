"""이메일 제출 점검 도구 (사이트와 같은 코드 사용).

  py tools/mail_check.py
      SMTP 설정 확인 + 메일 서버 연결·보안 연결·로그인만 해 본다 (메일은 보내지 않음).

  py tools/mail_check.py --send-test 내주소@example.com --user-id 67
      이메일 제출이 가능한 에이전시마다, 그 사용자의 실제 프로필로 PDF 지원 메일을 만들어
      '--send-test 주소로만' 보낸다. 에이전시 주소로는 절대 보내지 않고, 지원 내역도 만들지 않는다.
      제목 앞에 [TEST → 원래 받을 에이전시 주소]가 붙는다.
"""
import argparse
import os
import smtplib
import ssl
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
import app as site  # noqa: E402


def check_connection(settings):
    cls = smtplib.SMTP_SSL if settings["security"] == "ssl" else smtplib.SMTP
    kwargs = {"context": ssl.create_default_context()} if settings["security"] == "ssl" else {}
    with cls(settings["host"], settings["port"], timeout=20, **kwargs) as smtp:
        smtp.ehlo()
        if settings["security"] == "starttls":
            smtp.starttls(context=ssl.create_default_context())
            smtp.ehlo()
        if settings["user"]:
            smtp.login(settings["user"], settings["password"])
        return smtp.noop()[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--send-test", metavar="EMAIL", help="테스트 메일을 받을 주소 (본인 동의 주소)")
    parser.add_argument("--user-id", type=int, help="PDF에 쓸 프로필의 user_id")
    args = parser.parse_args()

    s = site.smtp_settings()
    print("SMTP 설정")
    print(f"  SMTP_HOST      : {s['host'] or '(없음)'}")
    print(f"  SMTP_PORT      : {s['port']}  /  SMTP_SECURITY: {s['security']}")
    print(f"  SMTP_USER      : {'설정됨' if s['user'] else '(없음)'}  /  SMTP_PASSWORD: {'설정됨' if s['password'] else '(없음)'}")
    print(f"  SMTP_FROM      : {s['sender'] or '(없음)'}  /  보내는 이름: {s['name']}")
    if not s["ready"]:
        print(f"\n✗ 전송 불가: 필요한 설정이 없습니다 → {', '.join(s['missing'])}  (.env에 넣고 사이트를 다시 시작)")
        return 1
    try:
        code = check_connection(s)
        print(f"\n✓ 메일 서버 연결·보안 연결·로그인 성공 (NOOP {code})")
    except Exception as error:  # noqa: BLE001
        with site.app.test_request_context():
            print(f"\n✗ 연결 실패: {site.smtp_error_text(error)}  [{type(error).__name__}: {error}]")
        return 1

    if not args.send_test:
        return 0
    if not args.user_id:
        print("--send-test 에는 --user-id 가 필요합니다.")
        return 1

    conn = site.get_db_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT a.email, a.display_name, p.profile_id FROM user_account a JOIN user_profile p USING(user_id) WHERE a.user_id = %s",
                    (args.user_id,))
        user = cur.fetchone()
        if not user:
            print("그 user_id의 프로필이 없습니다.")
            return 1
        cur.execute("""SELECT portfolio_id FROM user_portfolio WHERE profile_id = %s AND LOWER(file_type) IN ('jpg','jpeg','png','webp')
                       ORDER BY sort_order, portfolio_id LIMIT 4""", (user["profile_id"],))
        photo_ids = ",".join(str(r["portfolio_id"]) for r in cur.fetchall())
        cur.execute("""SELECT DISTINCT a.agency_id, a.agency_name FROM agency a JOIN agency_contact ac ON ac.agency_id = a.agency_id
                       WHERE ac.contact_type IN ('submission', 'general') AND ac.verification_status = 'verified' AND ac.is_public = 1
                         AND ac.email_apply_enabled = 1 ORDER BY a.agency_id""")
        agencies = cur.fetchall()
        targets = {site.agency_email_channel(cur, a["agency_id"])["contact_email"].lower() for a in agencies}
        if args.send_test.strip().lower() in targets:
            print("테스트 주소가 에이전시 공식 주소와 같습니다. 보내지 않습니다.")
            return 1
        print(f"\n테스트 메일 → {args.send_test} (에이전시로는 보내지 않음)")
        for a in agencies:
            ch = site.agency_email_channel(cur, a["agency_id"])
            ap = {"profile_id": user["profile_id"], "agency_name": a["agency_name"], "portfolio_ids": photo_ids,
                  "message": f"[테스트] {a['agency_name']} 지원 메일 미리보기입니다. 실제 지원이 아닙니다."}
            with site.app.test_request_context():
                site.session.update(user_id=args.user_id, display_name=user["display_name"], user_email=user["email"])
                stage = "pdf"
                try:
                    facts, pdf, pdf_name = site.make_application_pdf(cur, ap)
                    stage = "attach"
                    photos = site.attachment_photos(cur, ap) if ch["contact_type"] == "general" else None
                    msg = site.build_application_message(s, ch, a["agency_name"], facts, ap["message"], pdf, pdf_name,
                                                         user["email"], test_to=args.send_test, photos=photos)
                    stage = "smtp"
                    resp = site.send_smtp(s, msg)
                    kind = "일반 문의" if ch["contact_type"] == "general" else "지원 전용"
                    print(f"  ✓ {a['agency_name']:<20} [{kind}] 원래 수신 {ch['contact_email']:<34} PDF {len(pdf)//1024}KB + 사진 {len(photos or [])}장  서버 {resp[:40]}")
                except Exception as error:  # noqa: BLE001
                    print(f"  ✗ {a['agency_name']:<12} [{stage}] {site.mail_failure_reason(stage, error)}  ({type(error).__name__}: {error})")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
