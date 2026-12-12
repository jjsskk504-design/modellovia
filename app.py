
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, abort
)
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from decimal import Decimal, InvalidOperation
from datetime import datetime
import pymysql
import io
import os
import secrets
import shutil
import uuid

from i18n import translate, translate_db

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "temporary-local-key")

# 실행 환경: 개발(기본)은 debug 켬, 운영(MODELFIND_ENV=production)은 debug 끄고 HTTPS 전용 쿠키
IS_PRODUCTION = os.getenv("MODELFIND_ENV", "development").strip().lower() == "production"
if IS_PRODUCTION and app.secret_key == "temporary-local-key":
    raise RuntimeError("운영 환경에는 .env 의 SECRET_KEY 가 필요합니다.")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",       # 다른 사이트에서 보낸 POST에는 로그인 쿠키가 실리지 않음
    SESSION_COOKIE_SECURE=IS_PRODUCTION,  # 운영(HTTPS)에서만 Secure (로컬 http 개발은 그대로)
    CSRF_ENABLED=True,
)

# 업로드 설정
UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

LANGS = ("ko", "en")


def current_lang():
    return session.get("lang") if session.get("lang") in LANGS else "ko"


def t(key, **values):
    """현재 언어의 화면 문구 (공통 번역 사전 i18n.py)"""
    return translate(current_lang(), key, **values)


def tv(value):
    """DB에 한국어로 저장된 값을 현재 언어로 표시"""
    return translate_db(current_lang(), value)


def model_display_name(model):
    """선택된 언어의 이름. 한글 이름이 확인되지 않았으면 영문 이름을 대신 쓴다."""
    en = model.get("model_name_en") or model.get("model_name")
    if current_lang() == "en":
        return en
    return model.get("model_name_ko") or en


def is_light(color):
    """'#rrggbb' 배경이 밝은지 (로고 카드 글자색 고르기용)"""
    c = (color or "#000000").lstrip("#")
    c = "".join(x * 2 for x in c) if len(c) == 3 else c
    r, g, b = (int(c[k:k + 2], 16) for k in (0, 2, 4))
    return 0.299 * r + 0.587 * g + 0.114 * b > 150


assert is_light("#ffffff") and is_light("#f5f5f5") and not is_light("#000000") and not is_light("#000")


def agency_display_name(agency):
    """한국어 화면은 공식 한국어 명칭, 확인되지 않았으면 영문 이름"""
    if current_lang() == "ko" and agency.get("agency_name_ko"):
        return agency["agency_name_ko"]
    return agency.get("agency_name")


app.jinja_env.filters["is_light"] = is_light


def plus_count(n):
    """화면 표시용 어림수: 1,000 이상은 천 단위, 100 이상은 백 단위로 내림 + '+'. 100 미만은 정확한 숫자 (과장 없음)"""
    n = int(n or 0)
    unit = 1000 if n >= 1000 else 100 if n >= 100 else 1
    shown = n // unit * unit
    return f"{shown:,}" + ("+" if shown < n else "")


assert [plus_count(x) for x in (2233, 2000, 1999, 450, 100, 99, 0)] == ["2,000+", "2,000", "1,000+", "400+", "100", "99", "0"]
app.jinja_env.filters["plus_count"] = plus_count


def without_photo_line(text):
    """지원 내용 확인 화면용: '사진 Photos: 파일명…' 줄만 숨긴다 (DB에 저장된 지원서 본문·사진 첨부는 그대로)"""
    return "\n".join(line for line in (text or "").split("\n") if not line.startswith("사진 Photos:"))


assert without_photo_line("메시지\n\n사진 Photos: a.jpg\n연락처 Contact: x") == "메시지\n\n연락처 Contact: x"
app.jinja_env.filters["without_photo_line"] = without_photo_line


@app.context_processor
def inject_lang():
    return {"lang": current_lang(), "mname": model_display_name, "aname": agency_display_name, "t": t, "tv": tv}


@app.route("/lang/<code>")
def set_lang(code):
    if code in LANGS:
        session["lang"] = code
    # 같은 사이트 안의 주소로만 돌려보냄
    target = request.args.get("next", "")
    if not target.startswith("/") or target.startswith("//"):
        target = url_for("index")
    return redirect(target)


IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
PORTFOLIO_EXTENSIONS = IMAGE_EXTENSIONS | {"pdf"}


def get_db_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "model_agency_db"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )


def upload_content_ok(file, extension):
    """확장자만 믿지 않고 실제 내용 확인: 사진은 Pillow로 열려야 하고 형식이 확장자와 맞아야, PDF는 %PDF- 로 시작해야 함"""
    from PIL import Image, UnidentifiedImageError
    stream = file.stream
    try:
        if extension == "pdf":
            return stream.read(5) == b"%PDF-"
        with Image.open(stream) as img:
            fmt = (img.format or "").lower()
            img.verify()  # 잘린·깨진 파일 거부
        return fmt in {"jpg": {"jpeg", "mpo"}, "jpeg": {"jpeg", "mpo"}, "png": {"png"}, "webp": {"webp"}}.get(extension, set())
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        return False
    finally:
        stream.seek(0)  # 저장할 때 처음부터 다시 읽도록


def save_upload(file, user_id, allowed_extensions):
    if not file or not file.filename:
        return None

    original_name = secure_filename(file.filename)

    if not original_name or "." not in original_name:
        raise ValueError(t("err_file_pick"))

    extension = original_name.rsplit(".", 1)[1].lower()

    if extension not in allowed_extensions:
        raise ValueError(t("err_file_type"))
    if not upload_content_ok(file, extension):
        raise ValueError(t("err_file_content"))

    folder = os.path.join(UPLOAD_FOLDER, f"user_{user_id}")
    os.makedirs(folder, exist_ok=True)

    saved_name = f"{uuid.uuid4().hex}.{extension}"
    file_path = os.path.join(folder, saved_name)

    file.save(file_path)

    relative_path = f"uploads/user_{user_id}/{saved_name}"

    return {
        "file_name": original_name,
        "file_url": relative_path,
        "file_type": extension
    }


@app.route("/agencies", endpoint="agencies")
@app.route("/")
def index():
    keyword = request.args.get("keyword", "").strip()
    location = request.args.get("location", "").strip()
    specialty = request.args.get("specialty", "").strip()
    sort = request.args.get("sort", "models")

    # 에이전시 화면은 모델 수 많은 순이 기본, 홈 화면은 기존처럼 이름순
    order = "a.agency_name"
    if request.endpoint == "agencies" and sort != "name":
        order = "model_count DESC, a.agency_name"

    sql = """
        SELECT a.*,
               (SELECT COUNT(*) FROM model m
                WHERE m.agency_id = a.agency_id) AS model_count
        FROM agency a
        WHERE (%s = '' OR a.agency_name LIKE %s
               OR a.agency_name_ko LIKE %s
               OR a.description LIKE %s OR a.address LIKE %s)
          AND (%s = '' OR a.location = %s OR a.address LIKE %s)
          AND (%s = '' OR a.specialty = %s)
        ORDER BY {order}
    """.format(order=order)

    like_keyword = f"%{keyword}%"
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, (
                keyword, like_keyword, like_keyword, like_keyword, like_keyword,
                location, location, f"%{location}%",
                specialty, specialty
            ))
            agencies = cursor.fetchall()

            cursor.execute(
                "SELECT DISTINCT location FROM agency ORDER BY location"
            )
            locations = [row["location"] for row in cursor.fetchall()]

            # 지역 값이 대부분 "서울"이라 주소의 구 이름도 지역 필터 선택지로 사용
            cursor.execute("SELECT address FROM agency WHERE address IS NOT NULL")
            districts = sorted({
                part for row in cursor.fetchall()
                for part in row["address"].split() if part.endswith("구")
            })
            locations += [d for d in districts if d not in locations]

            cursor.execute(
                "SELECT DISTINCT specialty FROM agency ORDER BY specialty"
            )
            specialties = [row["specialty"] for row in cursor.fetchall()]

            # 메인 통계: DB에서 실제로 조회되는 숫자만 사용
            cursor.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM model) AS model_total,
                    (SELECT COUNT(*) FROM agency) AS agency_total,
                    (SELECT COUNT(DISTINCT agency_id) FROM model) AS agencies_with_models
                """
            )
            stats = cursor.fetchone()

        return render_template(
            "agencies.html" if request.endpoint == "agencies" else "index.html",
            stats=stats,
            agencies=agencies,
            keyword=keyword,
            selected_location=location,
            selected_specialty=specialty,
            locations=locations,
            specialties=specialties,
            sort=sort
        )
    finally:
        conn.close()


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        display_name = request.form.get("display_name", "").strip()

        if not email or not password or not display_name:
            return render_template(
                "register.html",
                error=t("err_all_fields")
            )

        if len(password) < 8:
            return render_template(
                "register.html",
                error=t("err_password_length")
            )

        if len(display_name) > 100:
            return render_template(
                "register.html",
                error=t("err_name_length")
            )

        password_hash = generate_password_hash(password)
        conn = get_db_connection()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO user_account
                    (email, password_hash, display_name)
                    VALUES (%s, %s, %s)
                    """,
                    (email, password_hash, display_name)
                )

            return render_template(
                "register.html",
                success=t("ok_registered")
            )

        except pymysql.err.IntegrityError:
            return render_template(
                "register.html",
                error=t("err_email_taken")
            )
        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        limit_keys = ("ip:" + (request.remote_addr or "?"), "email:" + email)
        if login_blocked(*limit_keys):
            return render_template("login.html", error=t("err_login_wait"), next=safe_next(request.form.get("next")))

        conn = get_db_connection()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT user_id, email, password_hash, display_name
                    FROM user_account
                    WHERE email = %s
                    """,
                    (email,)
                )
                user = cursor.fetchone()

            if user and check_password_hash(
                user["password_hash"], password
            ):
                lang = current_lang()
                session.clear()
                session["lang"] = lang
                session["user_id"] = user["user_id"]
                session["user_email"] = user["email"]
                session["display_name"] = user["display_name"]
                login_ok(*limit_keys)

                return redirect(safe_next(request.form.get("next")) or url_for("index"))

            login_failed(*limit_keys)
            return render_template(
                "login.html",
                error=t("err_login"),
                next=safe_next(request.form.get("next"))
            )
        finally:
            conn.close()

    return render_template("login.html", next=safe_next(request.args.get("next")))


# ---------- CSRF: 세션 토큰을 모든 POST 폼·fetch에 실어 보내고 서버에서 확인 (관리자 페이지는 자체 토큰 사용) ----------
def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def check_csrf_token():
    if request.method != "POST" or not app.config["CSRF_ENABLED"] or request.blueprint == "admin_collector":
        return None
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token") or ""
    if not secrets.compare_digest(sent, session.get("csrf_token", "")) or not sent:
        return render_template("error.html", title=t("err_csrf_title"), message=t("err_csrf")), 400
    return None


# ---------- 로그인 실패 횟수 제한 (15분에 IP·이메일별 10번) ----------
# shortcut: 서버 프로세스 메모리에 저장 (재시작하면 초기화, 서버 여러 대면 따로 셈) — 여러 대로 운영하면 DB/Redis로 옮길 것
LOGIN_WINDOW, LOGIN_MAX = 15 * 60, 10
_login_fails = {}
_login_lock = __import__("threading").Lock()


def login_blocked(*keys):
    now = __import__("time").time()
    with _login_lock:
        return any(len([t for t in _login_fails.get(k, []) if now - t < LOGIN_WINDOW]) >= LOGIN_MAX for k in keys)


def login_failed(*keys):
    now = __import__("time").time()
    with _login_lock:
        for k in keys:
            _login_fails[k] = [t for t in _login_fails.get(k, []) if now - t < LOGIN_WINDOW] + [now]


def login_ok(*keys):
    with _login_lock:
        for k in keys:
            _login_fails.pop(k, None)


def safe_next(value):
    """로그인 뒤 돌아갈 주소: 이 사이트 안의 경로만 허용 (외부 주소로 보내지 않음)"""
    if value and value.startswith("/") and not value.startswith("//") and "\\" not in value:
        return value
    return None


assert safe_next("/agency/3/apply") == "/agency/3/apply"
assert safe_next("//evil.com") is None and safe_next("https://evil.com") is None and safe_next("/\\evil") is None


@app.route("/logout")
def logout():
    # 로그아웃해도 선택한 언어는 유지
    lang = current_lang()
    session.clear()
    session["lang"] = lang
    return redirect(url_for("index"))


# 마이페이지 선택지 (DB에는 코드로 저장, 화면 표시는 i18n)
NATIONALITIES = ["KR", "US", "JP", "CN", "FR", "GB", "other"]
ACTIVITY_REGIONS = ["seoul", "gyeonggi", "incheon", "busan", "daegu", "daejeon", "gwangju", "jeju", "overseas"]
SPOKEN_LANGS = ["ko", "en", "ja", "zh", "other"]
IMAGE_TYPES = {"jpg", "jpeg", "png", "webp", "image/jpeg", "image/png", "image/webp"}


def profile_completion(profile, tag_count, portfolio_count):
    """프로필 완성도(%)와 완료된 단계 목록. 화면의 실시간 계산(profile.html)과 같은 기준."""
    p = profile or {}
    steps = {
        1: [p.get("gender"), p.get("birth_year"), p.get("nationality"), p.get("height_cm"), p.get("weight_kg"),
            p.get("activity_regions"), p.get("languages")],
        2: [p.get("bust_cm"), p.get("waist_cm"), p.get("hip_cm")],
        3: [p.get("experience_level"), tag_count, p.get("desired_model_direction"), p.get("introduction")],
        4: [p.get("profile_photo_url"), portfolio_count],
        5: [p.get("name_en"), profile is not None],
    }
    filled = sum(1 for vals in steps.values() for v in vals if v)
    total = sum(len(vals) for vals in steps.values())
    done = [n for n, vals in steps.items() if all(vals)]
    return round(filled * 100 / total), done


def render_profile(cursor, user_id, error=None, success=None):
    """마이페이지 화면: 프로필·포트폴리오·활동 분야·완성도를 DB에서 읽어 그린다."""
    cursor.execute("SELECT * FROM user_profile WHERE user_id = %s", (user_id,))
    user_profile = cursor.fetchone()
    cursor.execute(
        """
        SELECT up.*
        FROM user_portfolio up
        JOIN user_profile p ON up.profile_id = p.profile_id
        WHERE p.user_id = %s
        ORDER BY up.sort_order, up.portfolio_id
        """,
        (user_id,)
    )
    portfolio_files = cursor.fetchall()
    cursor.execute("SELECT tag_id, tag_code, tag_name FROM style_tag ORDER BY tag_id")
    style_tags = cursor.fetchall()
    selected_tags = set()
    if user_profile:
        cursor.execute("SELECT tag_id FROM user_style_preference WHERE profile_id = %s", (user_profile["profile_id"],))
        selected_tags = {r["tag_id"] for r in cursor.fetchall()}
    percent, steps_done = profile_completion(user_profile, len(selected_tags), len(portfolio_files))
    split = lambda v: [x for x in (v or "").split(",") if x]
    return render_template(
        "profile.html",
        profile=user_profile,
        portfolio_files=portfolio_files,
        style_tags=style_tags,
        selected_tags=selected_tags,
        regions=split(user_profile and user_profile.get("activity_regions")),
        spoken=split(user_profile and user_profile.get("languages")),
        completion=percent,
        steps_done=steps_done,
        nationalities=NATIONALITIES,
        all_regions=ACTIVITY_REGIONS,
        all_langs=SPOKEN_LANGS,
        image_types=IMAGE_TYPES,
        birth_years=list(range(datetime.now().year - 10, 1939, -1)),
        error=error,
        success=success,
    )


# 내 프로필 등록 및 파일 첨부
@app.route("/profile", methods=["GET", "POST"])
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    user_id = session["user_id"]
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:

            cursor.execute(
                "SELECT * FROM user_profile WHERE user_id = %s",
                (user_id,)
            )
            existing_profile = cursor.fetchone()

            if request.method == "POST":
                gender = request.form.get("gender", "").strip()
                experience = request.form.get(
                    "experience_level", ""
                ).strip()
                direction = request.form.get(
                    "desired_model_direction", ""
                ).strip()
                introduction = request.form.get(
                    "introduction", ""
                ).strip()

                is_public = (
                    1 if request.form.get("is_public") == "1" else 0
                )

                try:
                    height_text = request.form.get(
                        "height_cm", ""
                    ).strip()
                    height = int(height_text) if height_text else None

                    def parse_decimal(field):
                        value = request.form.get(field, "").strip()
                        if not value:
                            return None

                        number = Decimal(value)

                        if not number.is_finite() or number <= 0:
                            raise ValueError

                        return number

                    weight = parse_decimal("weight_kg")
                    bust = parse_decimal("bust_cm")
                    waist = parse_decimal("waist_cm")
                    hip = parse_decimal("hip_cm")

                    if height is not None and not 1 <= height <= 250:
                        raise ValueError

                    if weight is not None and weight > 300:
                        raise ValueError

                    for measurement in (bust, waist, hip):
                        if measurement is not None and measurement > 300:
                            raise ValueError

                    shoe_text = request.form.get("shoe_size_mm", "").strip()
                    shoe_size = int(shoe_text) if shoe_text else None
                    if shoe_size is not None and not 150 <= shoe_size <= 350:
                        raise ValueError

                    birth_text = request.form.get("birth_year", "").strip()
                    birth_year = int(birth_text) if birth_text else None
                    if birth_year is not None and not 1940 <= birth_year <= datetime.now().year:
                        raise ValueError

                except (ValueError, InvalidOperation, TypeError):
                    return render_profile(cursor, user_id, error=t("err_body_values"))

                # 정해진 선택지만 저장 (그 밖의 값은 무시)
                nationality = request.form.get("nationality", "").strip()
                nationality = nationality if nationality in NATIONALITIES else None
                regions = ",".join(r for r in ACTIVITY_REGIONS if r in request.form.getlist("activity_regions")) or None
                spoken = ",".join(lang for lang in SPOKEN_LANGS if lang in request.form.getlist("languages")) or None
                name_en = " ".join(request.form.get("name_en", "").split())[:100] or None

                # 기존 프로필 사진 유지
                photo_path = (
                    existing_profile["profile_photo_url"]
                    if existing_profile else None
                )

                new_files = []  # 이번 요청에서 새로 저장한 파일 (DB 저장이 실패하면 지움)

                # 새 프로필 사진이 첨부된 경우 저장
                photo_file = request.files.get("profile_photo")

                if photo_file and photo_file.filename:
                    try:
                        saved_photo = save_upload(
                            photo_file, user_id, IMAGE_EXTENSIONS
                        )
                        photo_path = saved_photo["file_url"]
                        new_files.append(photo_path)
                    except ValueError as error:
                        return render_profile(cursor, user_id, error=str(error))

                # 프로필·활동 분야·포트폴리오를 한 트랜잭션으로: 하나라도 실패하면 모두 되돌림
                conn.begin()
                try:
                    # 로그인한 계정이 실제로 있는지 확인하고, 저장이 끝날 때까지 그 계정을 잠가 둔다
                    cursor.execute("SELECT user_id FROM user_account WHERE user_id = %s FOR UPDATE", (user_id,))
                    if not cursor.fetchone():
                        raise LookupError("account_missing")
                    save_profile_rows(cursor, user_id, new_files, (
                        user_id, gender or None, height, weight,
                        bust, waist, hip, experience or None,
                        direction or None, introduction or None,
                        photo_path, is_public,
                        name_en, birth_year, nationality, regions, spoken,
                        shoe_size
                    ))
                    conn.commit()
                except LookupError:
                    conn.rollback()
                    remove_uploads(new_files)
                    return end_missing_account()
                except (ValueError, pymysql.MySQLError) as error:
                    conn.rollback()
                    remove_uploads(new_files)
                    if isinstance(error, pymysql.MySQLError):
                        app.logger.exception("profile save failed (user_id=%s)", user_id)
                    message = str(error) if isinstance(error, ValueError) else t("err_profile_save")
                    return render_profile(cursor, user_id, error=message)

                return redirect(url_for("profile", saved="1"))

            return render_profile(
                cursor, user_id,
                success=(
                    t("ok_profile_saved")
                    if request.args.get("saved") == "1"
                    else t("ok_photo_deleted")
                    if request.args.get("photo_deleted") == "1"
                    else None
                ),
                error=(
                    t("err_photo_delete")
                    if request.args.get("photo_error") == "1" else None
                )
            )

    finally:
        conn.close()


def save_profile_rows(cursor, user_id, new_files, values):
    """프로필 저장 SQL (profile()의 트랜잭션 안에서만 호출). user_id는 로그인 세션 값만 쓴다.
    프로필이 있으면 UPDATE, 없으면 INSERT (user_profile.user_id UNIQUE + ON DUPLICATE KEY UPDATE)."""
    cursor.execute(
        """
        INSERT INTO user_profile (
            user_id, gender, height_cm, weight_kg,
            bust_cm, waist_cm, hip_cm,
            experience_level, desired_model_direction,
            introduction, profile_photo_url, is_public,
            name_en, birth_year, nationality, activity_regions, languages,
            shoe_size_mm
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s
        )
        ON DUPLICATE KEY UPDATE
            shoe_size_mm = VALUES(shoe_size_mm),
            name_en = VALUES(name_en),
            birth_year = VALUES(birth_year),
            nationality = VALUES(nationality),
            activity_regions = VALUES(activity_regions),
            languages = VALUES(languages),
            gender = VALUES(gender),
            height_cm = VALUES(height_cm),
            weight_kg = VALUES(weight_kg),
            bust_cm = VALUES(bust_cm),
            waist_cm = VALUES(waist_cm),
            hip_cm = VALUES(hip_cm),
            experience_level = VALUES(experience_level),
            desired_model_direction = VALUES(desired_model_direction),
            introduction = VALUES(introduction),
            profile_photo_url = VALUES(profile_photo_url),
            is_public = VALUES(is_public)
        """,
        values
    )

    cursor.execute("SELECT profile_id FROM user_profile WHERE user_id = %s", (user_id,))
    profile_id = cursor.fetchone()["profile_id"]

    # 활동 분야 (기존 style_tag 표의 태그만, 이 사용자 것만 교체)
    if request.form.get("style_tags_sent") == "1":
        cursor.execute("SELECT tag_id FROM style_tag")
        valid_tags = {r["tag_id"] for r in cursor.fetchall()}
        chosen = {int(v) for v in request.form.getlist("style_tags") if v.isdigit()} & valid_tags
        cursor.execute("DELETE FROM user_style_preference WHERE profile_id = %s", (profile_id,))
        for tag_id in sorted(chosen):
            cursor.execute(
                "INSERT INTO user_style_preference (profile_id, tag_id, preference_weight) VALUES (%s, %s, 3)",
                (profile_id, tag_id)
            )

    # 포트폴리오 여러 파일 저장 (잘못된 파일이면 ValueError → 호출한 쪽에서 전체 되돌림)
    sort_order = 1
    for portfolio_file in request.files.getlist("portfolio_files"):
        if not portfolio_file or not portfolio_file.filename:
            continue
        saved_file = save_upload(portfolio_file, user_id, PORTFOLIO_EXTENSIONS)
        new_files.append(saved_file["file_url"])
        cursor.execute(
            """
            INSERT INTO user_portfolio (
                profile_id, file_name, file_url,
                file_type, sort_order, is_primary
            )
            VALUES (%s, %s, %s, %s, %s, 0)
            """,
            (profile_id, saved_file["file_name"], saved_file["file_url"], saved_file["file_type"], sort_order)
        )
        sort_order += 1


def remove_uploads(paths):
    """저장에 실패한 요청에서 새로 올린 파일만 지운다 (업로드 폴더 안만)"""
    upload_root = os.path.abspath(UPLOAD_FOLDER)
    for rel in paths:
        path = os.path.abspath(os.path.join(app.root_path, "static", rel))
        if os.path.commonpath([upload_root, path]) == upload_root and os.path.isfile(path):
            try:
                os.remove(path)
            except OSError:
                pass


def end_missing_account():
    """세션의 user_id가 user_account에 없을 때: 세션을 비우고 다시 로그인하게 한다 (계정을 새로 만들지 않음)"""
    lang = current_lang()
    session.clear()
    session["lang"] = lang
    return redirect(url_for("login", expired="1"))


@app.before_request
def check_logged_in_account():
    """로그인 세션의 user_id가 실제 계정인지 매 요청마다 확인 (삭제된 계정의 오래된 세션 차단)"""
    user_id = session.get("user_id")
    if not user_id or request.endpoint in (None, "static", "logout", "login", "set_lang"):
        return None
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT user_id FROM user_account WHERE user_id = %s", (user_id,))
            exists = cursor.fetchone() is not None
    finally:
        conn.close()
    return None if exists else end_missing_account()


# 포트폴리오 개별 삭제
@app.route("/portfolio/delete/<int:portfolio_id>", methods=["POST"])
def delete_portfolio(portfolio_id):
    if not session.get("user_id"):
        return redirect(url_for("login"))

    user_id = session["user_id"]
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            # 로그인한 사용자가 소유한 파일인지 확인
            cursor.execute(
                """
                SELECT up.portfolio_id, up.file_url
                FROM user_portfolio AS up
                JOIN user_profile AS p ON up.profile_id = p.profile_id
                WHERE up.portfolio_id = %s AND p.user_id = %s
                """,
                (portfolio_id, user_id)
            )
            file_record = cursor.fetchone()

            if not file_record:
                abort(404)

            # DB에서 해당 파일 정보 삭제
            cursor.execute(
                "DELETE FROM user_portfolio WHERE portfolio_id = %s",
                (portfolio_id,)
            )

            # 서버에 저장된 실제 파일도 삭제 (업로드 폴더 내부만 허용)
            upload_root = os.path.abspath(UPLOAD_FOLDER)
            file_path = os.path.abspath(
                os.path.join(app.root_path, "static", file_record["file_url"])
            )

            if (
                os.path.commonpath([upload_root, file_path]) == upload_root
                and os.path.isfile(file_path)
            ):
                os.remove(file_path)

        if request.form.get("next") == "portfolio":
            return redirect(url_for("my_portfolio_page", deleted="1"))
        return redirect(url_for("profile", deleted="1"))

    finally:
        conn.close()


# 프로필 사진 삭제 (주소에 ID를 받지 않고 로그인한 본인의 사진만 처리)
@app.route("/profile/photo/delete", methods=["POST"])
def delete_profile_photo():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    user_id = session["user_id"]
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT profile_photo_url FROM user_profile WHERE user_id = %s",
                (user_id,)
            )
            profile_row = cursor.fetchone()

            if not profile_row or not profile_row["profile_photo_url"]:
                return redirect(url_for("profile"))

            # 본인 업로드 폴더 내부의 파일만 삭제
            user_folder = os.path.abspath(
                os.path.join(UPLOAD_FOLDER, f"user_{user_id}")
            )
            file_path = os.path.abspath(
                os.path.join(
                    app.root_path, "static", profile_row["profile_photo_url"]
                )
            )

            if (
                file_path.startswith(user_folder + os.sep)
                and os.path.isfile(file_path)
            ):
                try:
                    os.remove(file_path)
                except OSError:
                    # 파일을 지우지 못하면 DB도 그대로 두어 화면과 일치시킴
                    return redirect(url_for("profile", photo_error="1"))

            cursor.execute(
                """
                UPDATE user_profile
                SET profile_photo_url = NULL
                WHERE user_id = %s
                """,
                (user_id,)
            )

        return redirect(url_for("profile", photo_deleted="1"))

    finally:
        conn.close()


# ---------- MY PAGE: 포트폴리오 · 지원 · 지원 내역 · 관심 에이전시 · 계정 설정 ----------
# 지원 상태: 사용자가 실제로 한 일만 기록한다. 에이전시의 합격/불합격은 만들지 않는다.
#   이메일: ready 제출 준비 → sending 전송 중 → submitted 제출 완료(메일 서버가 받음) / failed 전송 실패(다시 제출 가능)
#   공식 페이지: ready → page_opened 공식 페이지 지원 중 → submitted(본인 확인)
#   → replied 답변 확인(본인 기록).  email_pending 은 예전(메일 앱 열기) 방식 기록용으로만 남김
APPLY_STATUSES = ["ready", "sending", "failed", "page_opened", "email_pending", "submitted", "replied"]
APPLY_NEXT = {  # 사용자가 직접 바꾸는 상태 (이메일 전송 결과는 서버만 기록)
    "page_opened": {"ready", "failed", "page_opened", "email_pending"},
    "submitted": {"page_opened", "email_pending"},
    "replied": {"submitted"},
}
assert all(s in APPLY_STATUSES for s in APPLY_NEXT) and "ready" not in APPLY_NEXT["submitted"] and "sending" not in APPLY_NEXT


def need_login():
    return redirect(url_for("login", next=request.full_path.rstrip("?")))


def my_profile_row(cursor, user_id):
    cursor.execute("SELECT * FROM user_profile WHERE user_id = %s", (user_id,))
    return cursor.fetchone()


def my_portfolio_files(cursor, user_id):
    cursor.execute(
        """
        SELECT up.* FROM user_portfolio up
        JOIN user_profile p ON up.profile_id = p.profile_id
        WHERE p.user_id = %s
        ORDER BY up.sort_order, up.portfolio_id
        """,
        (user_id,)
    )
    return cursor.fetchall()


def agency_apply_channel(cursor, agency):
    """공식 사이트에서 확인한 지원 경로. 이메일(공식 지원 → 일반 문의 순) 우선, 없으면 공식 지원 페이지. 없으면 None."""
    email = agency_email_channel(cursor, agency["agency_id"])
    if email:
        return {"type": "email", "kind": email["contact_type"], "email": email["contact_email"], "contact_id": email["contact_id"],
                "source": email["source_url"], "checked": email["verified_at"], "url": agency.get("apply_url")}
    if agency.get("apply_url"):
        return {"type": "page", "kind": None, "url": agency["apply_url"], "source": agency.get("apply_source"),
                "checked": agency.get("apply_checked_at"), "email": None, "contact_id": None}
    return None


def agency_email_channel(cursor, agency_id):
    """보낼 수 있는 공식 이메일 하나: 공식 모델 지원 이메일(submission)이 있으면 그것, 없으면 일반 문의 이메일(general).
    공식 사이트에서 확인(verified)·공개·사용 가능한 것만. 없으면 None."""
    cursor.execute(
        """
        SELECT contact_id, contact_email, contact_type, source_url, verified_at, apply_note, subject_format FROM agency_contact
        WHERE agency_id = %s AND contact_type IN ('submission', 'general') AND verification_status = 'verified'
          AND is_public = 1 AND email_apply_enabled = 1
        ORDER BY contact_type = 'submission' DESC, contact_id LIMIT 1
        """,
        (agency_id,)
    )
    return cursor.fetchone()


def smtp_settings():
    """이메일 전송 설정 (서버 환경변수에서만 읽음, 화면·브라우저로 보내지 않음)"""
    host = os.getenv("SMTP_HOST", "").strip()
    port = int(os.getenv("SMTP_PORT", "587") or 587)
    user = os.getenv("SMTP_USER", "").strip()
    sender = os.getenv("SMTP_FROM", "").strip() or user
    security = (os.getenv("SMTP_SECURITY", "") or ("ssl" if port == 465 else "starttls")).lower()
    password = os.getenv("SMTP_PASSWORD", "")
    missing = [name for name, ok in [("SMTP_HOST", host), ("SMTP_FROM", "@" in sender),
                                     ("SMTP_PASSWORD", password or not user)] if not ok]
    return {"host": host, "port": port, "user": user, "password": password,
            "sender": sender, "name": os.getenv("SMTP_FROM_NAME", "MODEL FIND"), "security": security,
            "missing": missing, "ready": not missing}


def build_application_message(settings, ch, agency_name, facts, message, pdf, pdf_name, reply_to, test_to=None, photos=None):
    """지원 이메일 (제목·본문·PDF 첨부 [+ 사진 첨부]). test_to가 있으면 에이전시 대신 그 주소로만 가는 테스트 메일.
    photos: [(파일 이름, JPEG 바이트)] — 일반 문의 이메일로 컴카드를 보낼 때 사진도 따로 붙인다."""
    from email.message import EmailMessage
    from email.utils import formataddr, make_msgid
    kind = ch.get("contact_type") or "submission"
    name = (facts["name_en"] or facts["name"]).upper()
    default_subject = "Model Comp Card - {name} - {agency}" if kind == "general" else "Model Application - {name} - {agency}"
    subject = (ch["subject_format"] or default_subject).replace("{name}", name).replace("{agency}", agency_name)
    msg = EmailMessage()
    msg["Subject"] = f"[TEST → {ch['contact_email']}] {subject}" if test_to else subject
    msg["From"] = formataddr((settings["name"], settings["sender"]))
    msg["To"] = test_to or ch["contact_email"]
    if reply_to:
        msg["Reply-To"] = reply_to
    msg["Message-ID"] = make_msgid(domain=settings["sender"].split("@")[1])
    msg.set_content(application_email_text(facts, agency_name, message, pdf_name, reply_to, kind=kind,
                                           photo_names=[n for n, _ in photos or []]))
    msg.add_attachment(pdf, maintype="application", subtype="pdf", filename=pdf_name)
    for filename, data in photos or []:
        msg.add_attachment(data, maintype="image", subtype="jpeg", filename=filename)
    return msg


def attachment_photos(cursor, ap):
    """메일에 따로 붙일 사진: 프로필 사진 + 지원 때 고른 포트폴리오 사진 (원본 비율 그대로, 긴 변 1600px JPEG로 줄임)"""
    from PIL import Image, ImageOps
    cursor.execute("SELECT profile_photo_url FROM user_profile WHERE profile_id = %s", (ap["profile_id"],))
    row = cursor.fetchone()
    sources = []
    if row and row["profile_photo_url"]:
        sources.append(("profile", row["profile_photo_url"]))
    sources += [(os.path.splitext(p["file_name"])[0], p["file_url"]) for p in application_photos(cursor, ap)
                if p["file_type"].lower() in IMAGE_TYPES]
    out = []
    for i, (label, rel) in enumerate(sources, 1):
        path = os.path.join(app.root_path, "static", rel)
        if not os.path.isfile(path):
            continue
        img = ImageOps.exif_transpose(Image.open(path))
        if img.mode != "RGB":
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img.convert("RGBA"), mask=img.convert("RGBA").split()[-1])
            img = bg
        img.thumbnail((1600, 1600))  # 비율 유지, 큰 사진만 줄임
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=88)
        safe = secure_filename(label) or "photo"
        out.append((f"{i:02d}_{safe}.jpg", buf.getvalue()))
    return out


def mail_failure_reason(stage, error):
    """실패 단계별로 사용자에게 보여줄 이유"""
    return {"config": t("mail_err_config"), "pdf": t("mail_err_pdf"), "attach": t("mail_err_attach")}.get(stage) or smtp_error_text(error)


def send_smtp(settings, message):
    """메일 서버로 보내고 서버 응답을 돌려준다. 서버가 250(접수)으로 답하지 않으면 예외."""
    import smtplib
    import ssl
    cls = smtplib.SMTP_SSL if settings["security"] == "ssl" else smtplib.SMTP
    kwargs = {"context": ssl.create_default_context()} if settings["security"] == "ssl" else {}
    with cls(settings["host"], settings["port"], timeout=30, **kwargs) as smtp:
        smtp.ehlo()
        if settings["security"] == "starttls":
            smtp.starttls(context=ssl.create_default_context())
            smtp.ehlo()
        if settings["user"]:
            smtp.login(settings["user"], settings["password"])
        code, resp = smtp.mail(settings["sender"])
        if code != 250:
            raise smtplib.SMTPSenderRefused(code, resp, settings["sender"])
        for rcpt in message.get_all("To", []):
            code, resp = smtp.rcpt(rcpt)
            if code not in (250, 251):
                raise smtplib.SMTPRecipientsRefused({rcpt: (code, resp)})
        code, resp = smtp.data(message.as_bytes())
        if code != 250:
            raise smtplib.SMTPDataError(code, resp)
        return f"{code} {resp.decode('utf-8', 'replace') if isinstance(resp, bytes) else resp}"[:450]


def smtp_error_text(error):
    """사용자에게 보여줄 실패 이유 (비밀번호 같은 설정값은 넣지 않음)"""
    import smtplib
    import socket
    import ssl
    if isinstance(error, smtplib.SMTPAuthenticationError):
        return t("mail_err_auth")
    if isinstance(error, smtplib.SMTPRecipientsRefused):
        return t("mail_err_rcpt")
    if isinstance(error, smtplib.SMTPSenderRefused):
        return t("mail_err_sender")
    if isinstance(error, smtplib.SMTPDataError):
        return t("mail_err_refused", code=getattr(error, "smtp_code", ""))
    if isinstance(error, (smtplib.SMTPNotSupportedError, ssl.SSLError)):
        return t("mail_err_tls")
    if isinstance(error, (socket.timeout, TimeoutError)):
        return t("mail_err_timeout")
    if isinstance(error, (smtplib.SMTPConnectError, smtplib.SMTPServerDisconnected, ConnectionError, socket.gaierror)):
        return t("mail_err_connect")
    if isinstance(error, smtplib.SMTPResponseException):  # 그 밖에 메일 서버가 거절 코드로 답한 경우
        return t("mail_err_refused", code=error.smtp_code)
    if isinstance(error, OSError):  # smtplib 예외도 OSError라서 맨 마지막에 확인
        return t("mail_err_connect")
    return t("mail_err_other", name=type(error).__name__)


def application_email_text(facts, agency_name, message, pdf_name, reply_to, kind="submission", photo_names=None):
    """에이전시 담당자에게 보내는 본문 (입력된 정보만). kind='general'이면 일반 문의 이메일로 보내는 컴카드 안내."""
    name = facts["name"] + (f" ({facts['name_en']})" if facts["name_en"] else "")
    body = " / ".join(x for x in [f"{facts['height']} cm" if facts["height"] else "",
                                  f"{facts['weight']} kg" if facts.get("weight") else "",
                                  f"B{facts['bust']}-W{facts['waist']}-H{facts['hip']}" if facts["bust"] and facts["waist"] and facts["hip"] else ""] if x)
    intro = (facts["intro"] or "").strip()
    intro = intro[:400] + ("…" if len(intro) > 400 else "")
    attach_ko = f"첨부: 컴카드 PDF({pdf_name})" + (f", 사진 {len(photo_names)}장" if photo_names else "")
    attach_en = f"Attached: comp card PDF ({pdf_name})" + (f" and {len(photo_names)} photos" if photo_names else "")
    if kind == "general":
        ko = [f"{agency_name} 담당자님께,", "", f"안녕하세요. 모델 {facts['name']}입니다.",
              f"{agency_name}의 공식 모델 지원 이메일을 찾지 못해, 공식 홈페이지에 공개된 문의 이메일로 컴카드를 보내드립니다.",
              "소속 모델 지원으로 검토해 주시거나, 담당 부서로 전달해 주시면 감사하겠습니다.", ""]
        en = [f"Dear {agency_name} team,", "",
              f"My name is {facts['name_en'] or facts['name']}. I could not find a dedicated model application email, so I am sending my comp card to the contact email on your official website.",
              "I would be grateful if you could consider me as a model or forward this to the right team.", ""]
    else:
        ko = [f"{agency_name} 모델 담당자님께,", "", f"안녕하세요. {agency_name}에 모델로 지원하고자 연락드립니다.", ""]
        en = [f"Dear {agency_name} team,", "", f"My name is {facts['name_en'] or facts['name']}, and I would like to apply to {agency_name} as a model.", ""]
    ko.append(f"이름: {name}")
    if body:
        ko.append(f"키·몸무게·사이즈: {body}")
        en.append(f"Height / weight / measurements: {body}")
    if facts.get("experience"):
        ko.append(f"경력: {facts['experience']}")
    if facts.get("fields"):
        ko.append(f"활동 분야: {facts['fields']}")
    if facts["regions"]:
        ko.append(f"활동 가능 지역: {facts['regions']}")
    if intro:
        ko += ["", intro]
    ko += ["", message, "", attach_ko, f"연락처: {reply_to} (회신은 이 주소로 부탁드립니다)" if reply_to else "", "", "감사합니다.", f"{facts['name']} 드림"]
    en += ["", attach_en + ".", f"Contact: {reply_to} (please reply to this address)" if reply_to else "", "",
           "Thank you for your time.", facts["name_en"] or facts["name"]]
    foot = ["", "—", "This email was sent through MODEL FIND at the applicant's request. Replies go directly to the applicant."]
    return "\n".join(ko + ["", "—", ""] + en + foot)


def profile_facts(cursor, profile):
    """지원서에 들어갈 프로필 정보 (MY PROFILE에서 그대로 불러옴, 화면 언어로 표시)"""
    split = lambda v: [x for x in (v or "").split(",") if x]
    cursor.execute(
        """
        SELECT st.tag_name, st.tag_code FROM user_style_preference usp
        JOIN style_tag st ON st.tag_id = usp.tag_id WHERE usp.profile_id = %s ORDER BY st.tag_id
        """,
        (profile["profile_id"],)
    )
    tags = [r["tag_name"] if current_lang() == "ko" else r["tag_code"].replace("_", " ").title() for r in cursor.fetchall()]
    num = lambda v: ("%g" % v) if v is not None else None
    return {
        "name": session.get("display_name") or "",
        "name_en": profile.get("name_en") or "",
        "gender": tv(profile.get("gender")) if profile.get("gender") else None,
        "birth_year": profile.get("birth_year"),
        "height": profile.get("height_cm"),
        "weight": num(profile.get("weight_kg")),
        "sizes": " / ".join(num(profile.get(k)) or "-" for k in ("bust_cm", "waist_cm", "hip_cm")),
        "bust": num(profile.get("bust_cm")), "waist": num(profile.get("waist_cm")), "hip": num(profile.get("hip_cm")),
        "shoes": profile.get("shoe_size_mm"),
        "nationality": t("nat_" + profile["nationality"]) if profile.get("nationality") else None,
        "regions": ", ".join(t("region_" + r) for r in split(profile.get("activity_regions"))),
        "languages": ", ".join(t("lang_" + c) for c in split(profile.get("languages"))),
        "experience": tv(profile.get("experience_level")) if profile.get("experience_level") else None,
        "fields": ", ".join(tags),
        "direction": profile.get("desired_model_direction"),
        "intro": profile.get("introduction"),
        "photo": profile.get("profile_photo_url"),
    }


def application_text(facts, agency, message, files, contact_email):
    """에이전시에 보낼 지원서 본문. 이메일 본문이자, 공식 지원 양식에 붙여 넣을 내용."""
    v = lambda x: x if x not in (None, "") else "-"
    lines = [
        f"[{agency['agency_name']}] 모델 지원 / Model application — {facts['name']}" + (f" ({facts['name_en']})" if facts["name_en"] else ""),
        "",
        f"이름 Name: {facts['name']}" + (f" / {facts['name_en']}" if facts["name_en"] else ""),
        f"성별 Gender: {v(facts['gender'])}   출생 연도 Birth year: {v(facts['birth_year'])}",
        f"키 Height: {v(facts['height'])} cm   몸무게 Weight: {v(facts['weight'])} kg",
        f"가슴/허리/엉덩이 B/W/H: {facts['sizes']} cm   신발 Shoes: {v(facts['shoes'])} mm",
        f"국적 Nationality: {v(facts['nationality'])}   활동 지역 Regions: {v(facts['regions'])}",
        f"사용 언어 Languages: {v(facts['languages'])}",
        f"경력 Experience: {v(facts['experience'])}",
        f"분야 Fields: {v(facts['fields'])}",
        f"활동 방향 Direction: {v(facts['direction'])}",
        f"자기소개 Introduction: {v(facts['intro'])}",
        "",
        "지원 메시지 Message:",
        message,
        "",
        "사진 Photos: " + (", ".join(files) if files else "-"),
        f"연락처 Contact: {contact_email or '-'}",
    ]
    return "\n".join(lines)


@app.route("/mypage/portfolio", methods=["GET", "POST"])
def my_portfolio_page():
    if not session.get("user_id"):
        return need_login()
    user_id = session["user_id"]
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            profile_row = my_profile_row(cursor, user_id)
            error = None
            if request.method == "POST":
                if not profile_row:
                    return redirect(url_for("my_portfolio_page"))
                files = [f for f in request.files.getlist("portfolio_files") if f and f.filename]
                names = [secure_filename(f.filename) for f in files]
                if not files:
                    error = t("err_file_pick")
                elif any("." not in n or n.rsplit(".", 1)[1].lower() not in PORTFOLIO_EXTENSIONS for n in names):
                    error = t("err_file_type")  # 하나라도 안 되면 아무것도 저장하지 않음
                elif not all(upload_content_ok(f, n.rsplit(".", 1)[1].lower()) for f, n in zip(files, names)):
                    error = t("err_file_content")  # 내용 검사도 저장 전에 전부 먼저 (일부만 저장되지 않게)
                else:
                    cursor.execute("SELECT COALESCE(MAX(sort_order), 0) AS m FROM user_portfolio WHERE profile_id = %s",
                                   (profile_row["profile_id"],))
                    order = cursor.fetchone()["m"]
                    for f in files:
                        saved = save_upload(f, user_id, PORTFOLIO_EXTENSIONS)
                        order += 1
                        cursor.execute(
                            """
                            INSERT INTO user_portfolio (profile_id, file_name, file_url, file_type, sort_order, is_primary)
                            VALUES (%s, %s, %s, %s, %s, 0)
                            """,
                            (profile_row["profile_id"], saved["file_name"], saved["file_url"], saved["file_type"], order)
                        )
                    return redirect(url_for("my_portfolio_page", added=len(files)))
            msg = (t("pf_added", n=request.args.get("added")) if (request.args.get("added") or "").isdigit()
                   else t("pf_deleted") if request.args.get("deleted") else t("pf_edited") if request.args.get("edited") else None)
            return render_template("mypage_portfolio.html", active="portfolio", profile=profile_row,
                                   files=my_portfolio_files(cursor, user_id), image_types=IMAGE_TYPES,
                                   error=error, success=msg)
    finally:
        conn.close()


@app.route("/mypage/portfolio/<int:portfolio_id>/edit", methods=["POST"])
def edit_portfolio(portfolio_id):
    if not session.get("user_id"):
        return need_login()
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT up.portfolio_id, up.profile_id FROM user_portfolio up
                JOIN user_profile p ON up.profile_id = p.profile_id
                WHERE up.portfolio_id = %s AND p.user_id = %s
                """,
                (portfolio_id, session["user_id"])
            )
            row = cursor.fetchone()
            if not row:
                abort(404)
            title = " ".join(request.form.get("file_name", "").split())[:255]
            if title:
                cursor.execute("UPDATE user_portfolio SET file_name = %s WHERE portfolio_id = %s", (title, portfolio_id))
            if request.form.get("primary") == "1":
                cursor.execute("UPDATE user_portfolio SET is_primary = (portfolio_id = %s) WHERE profile_id = %s",
                               (portfolio_id, row["profile_id"]))
        return redirect(url_for("my_portfolio_page", edited="1"))
    finally:
        conn.close()


@app.route("/agency/<int:agency_id>/apply", methods=["GET", "POST"])
def apply_agency(agency_id):
    if not session.get("user_id"):
        return need_login()
    user_id = session["user_id"]
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM agency WHERE agency_id = %s", (agency_id,))
            agency = cursor.fetchone()
            if not agency:
                abort(404)
            channel = agency_apply_channel(cursor, agency)
            profile_row = my_profile_row(cursor, user_id)
            facts = profile_facts(cursor, profile_row) if profile_row else None
            files = [f for f in my_portfolio_files(cursor, user_id) if f["file_type"].lower() in IMAGE_TYPES] if profile_row else []
            error, message, chosen = None, "", []
            if request.method == "POST" and channel and profile_row:
                message = request.form.get("message", "").strip()[:2000]
                owned = {f["portfolio_id"]: f for f in files}
                chosen = [int(v) for v in request.form.getlist("portfolio") if v.isdigit() and int(v) in owned][:10]
                if not message:
                    error = t("ap_err_message")
                elif not chosen and not facts["photo"]:
                    error = t("ap_err_photo")
                else:
                    names = ([f"{t('profile_photo')}"] if facts["photo"] else []) + [owned[i]["file_name"] for i in chosen]
                    body = application_text(facts, agency, message, names, session.get("user_email"))
                    subject = f"[MODEL FIND] 모델 지원 / Model application — {facts['name']}"
                    cursor.execute(
                        """
                        INSERT INTO application (profile_id, agency_id, contact_id, email_to, email_subject, email_body,
                                                 status, channel, apply_url, message, portfolio_ids)
                        VALUES (%s, %s, %s, %s, %s, %s, 'ready', %s, %s, %s, %s)
                        """,
                        (profile_row["profile_id"], agency_id, channel["contact_id"], channel["email"], subject, body,
                         channel["type"], channel["url"], message, ",".join(map(str, chosen)))
                    )
                    return redirect(url_for("my_application", application_id=cursor.lastrowid))
            return render_template("apply.html", active="applications", agency=agency, channel=channel,
                                   profile=profile_row, facts=facts, files=files, error=error,
                                   message=message, chosen=chosen)
    finally:
        conn.close()


def load_application(cursor, application_id, user_id):
    cursor.execute(
        """
        SELECT ap.*, a.agency_name, a.agency_name_ko, a.logo_url, a.logo_bg, a.website, p.profile_photo_url
        FROM application ap
        JOIN user_profile p ON p.profile_id = ap.profile_id
        JOIN agency a ON a.agency_id = ap.agency_id
        WHERE ap.application_id = %s AND p.user_id = %s
        """,
        (application_id, user_id)
    )
    row = cursor.fetchone()
    if not row:
        abort(404)
    return row


@app.route("/mypage/applications")
def my_applications():
    if not session.get("user_id"):
        return need_login()
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT ap.application_id, ap.agency_id, ap.status, ap.channel, ap.created_at, ap.sent_at, ap.sent_via, ap.portfolio_ids,
                       a.agency_name, a.agency_name_ko, a.logo_url, a.logo_bg, p.profile_photo_url
                FROM application ap
                JOIN user_profile p ON p.profile_id = ap.profile_id
                JOIN agency a ON a.agency_id = ap.agency_id
                WHERE p.user_id = %s
                ORDER BY ap.created_at DESC, ap.application_id DESC
                """,
                (session["user_id"],)
            )
            rows = cursor.fetchall()
        return render_template("mypage_applications.html", active="applications", applications=rows,
                               success=t("ap_deleted") if request.args.get("deleted") else None)
    finally:
        conn.close()


@app.route("/mypage/applications/<int:application_id>")
def my_application(application_id):
    if not session.get("user_id"):
        return need_login()
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            ap = load_application(cursor, application_id, session["user_id"])
            photos = application_photos(cursor, ap)
            email_ch = agency_email_channel(cursor, ap["agency_id"])
            cursor.execute("SELECT apply_url, apply_route_note, apply_route_note_en FROM agency WHERE agency_id = %s", (ap["agency_id"],))
            route = cursor.fetchone()
            apply_url = route["apply_url"]
            route_note = route["apply_route_note_en"] if current_lang() == "en" and route["apply_route_note_en"] else route["apply_route_note"]
            cursor.execute("SELECT * FROM application_email_log WHERE application_id = %s ORDER BY log_id DESC", (application_id,))
            logs = cursor.fetchall()
        notice = {"sent": ("success", t("mail_ok")), "failed": ("error", ap["send_error"] or t("mail_err_other", name="")),
                  "consent": ("error", t("mail_need_consent")), "mismatch": ("error", t("mail_err_mismatch")),
                  "busy": ("error", t("mail_err_busy")), "no_email": ("error", t("mail_no_email")),
                  "limit_agency": ("error", t("mail_limit_agency")), "limit_hour": ("error", t("mail_limit_hour"))}.get(request.args.get("r"))
        return render_template("mypage_application.html", active="applications", ap=ap, photos=photos, email_ch=email_ch,
                               apply_url=apply_url or ap["apply_url"], route_note=route_note, smtp_ready=smtp_settings()["ready"], smtp_missing=smtp_settings()["missing"], logs=logs, notice=notice)
    finally:
        conn.close()


def application_photos(cursor, ap):
    """이 지원에서 고른 포트폴리오 사진 (지원자 본인 것만, 고른 순서대로)"""
    ids = [int(i) for i in (ap["portfolio_ids"] or "").split(",") if i.isdigit()]
    if not ids:
        return []
    cursor.execute(
        "SELECT * FROM user_portfolio WHERE profile_id = %s AND portfolio_id IN (" + ",".join(["%s"] * len(ids)) + ")",
        (ap["profile_id"], *ids)
    )
    rows = {r["portfolio_id"]: r for r in cursor.fetchall()}
    return [rows[i] for i in ids if i in rows]


def make_application_pdf(cursor, ap):
    """지금 저장된 MY PROFILE + 고른 사진 + 지원 메시지로 PDF를 만든다. (facts, pdf 바이트, 파일 이름)"""
    import application_pdf
    cursor.execute("SELECT * FROM user_profile WHERE profile_id = %s", (ap["profile_id"],))
    prof = cursor.fetchone()
    facts = profile_facts(cursor, prof)
    static_path = lambda rel: os.path.join(app.root_path, "static", rel)
    photo = static_path(prof["profile_photo_url"]) if prof.get("profile_photo_url") and os.path.isfile(static_path(prof["profile_photo_url"])) else None
    files = [static_path(p["file_url"]) for p in application_photos(cursor, ap)
             if p["file_type"].lower() in IMAGE_TYPES and os.path.isfile(static_path(p["file_url"]))]
    pdf = application_pdf.build_pdf(facts, ap["agency_name"], ap["message"] or "", photo, files, session.get("user_email"))
    return facts, pdf, application_pdf.pdf_filename(facts["name_en"], facts["name"], ap["agency_name"])


PRIVATE_FOLDER = os.path.join(app.root_path, "private", "applications")  # 지원서 PDF: static 밖, 본인만 열람
MAIL_HOURLY_LIMIT = 20  # 사용자 한 명의 1시간 발송 시도 한도 (실패 포함). 이메일 지원 가능 에이전시 13곳에 한 번에 지원 + 재시도 여유


@app.route("/mypage/applications/<int:application_id>/pdf")
def application_pdf_file(application_id):
    """보낸 PDF(있으면) 또는 지금 프로필로 만든 미리보기 PDF"""
    if not session.get("user_id"):
        return need_login()
    from flask import send_file
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            ap = load_application(cursor, application_id, session["user_id"])
            if ap["pdf_path"] and request.args.get("preview") != "1":
                path = os.path.abspath(os.path.join(PRIVATE_FOLDER, ap["pdf_path"]))
                if path.startswith(os.path.abspath(PRIVATE_FOLDER) + os.sep) and os.path.isfile(path):
                    return send_file(path, mimetype="application/pdf", download_name=ap["pdf_name"], as_attachment=False)
            _, pdf, name = make_application_pdf(cursor, ap)
        return send_file(io.BytesIO(pdf), mimetype="application/pdf", download_name=name, as_attachment=False)
    finally:
        conn.close()


@app.route("/mypage/applications/<int:application_id>/send", methods=["POST"])
def send_application(application_id):
    """MODEL FIND에서 공식 지원 이메일로 PDF 지원서를 보낸다. 메일 서버가 받았을 때만 '제출 완료'."""
    if not session.get("user_id"):
        return need_login()
    import json
    back = lambda r: redirect(url_for("my_application", application_id=application_id, r=r))
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            ap = load_application(cursor, application_id, session["user_id"])
            ch = agency_email_channel(cursor, ap["agency_id"])
            if not ch:
                return back("no_email")
            if request.form.get("consent") != "1":
                return back("consent")
            # 화면에서 확인한 에이전시·주소와 지금 DB의 공식 주소가 같아야만 보냄 (다른 곳으로 잘못 가지 않게)
            if request.form.get("confirm_to") != ch["contact_email"] or request.form.get("confirm_agency") != str(ap["agency_id"]):
                return back("mismatch")
            # 발송 횟수 제한: 같은 에이전시에는 (다른 지원서로) 24시간에 1번 성공 발송, 전체 시도는 1시간에 MAIL_HOURLY_LIMIT번까지 (실패 후 재시도는 가능)
            cursor.execute(
                """
                SELECT COALESCE(SUM(l.result = 'sent' AND l.agency_id = %s AND l.application_id <> %s AND l.created_at > NOW() - INTERVAL 1 DAY), 0) AS agency_day,
                       COALESCE(SUM(l.created_at > NOW() - INTERVAL 1 HOUR), 0) AS hour_all
                FROM application_email_log l
                JOIN application a2 ON a2.application_id = l.application_id
                JOIN user_profile p2 ON p2.profile_id = a2.profile_id
                WHERE p2.user_id = %s
                """,
                (ap["agency_id"], application_id, session["user_id"])
            )
            used = cursor.fetchone()
            if used["agency_day"] >= 1:
                return back("limit_agency")
            if used["hour_all"] >= MAIL_HOURLY_LIMIT:
                return back("limit_hour")
            # 중복 전송 방지: 한 번에 하나만 'sending'으로 잡는다 (10분 넘게 멈춘 전송만 다시 허용)
            cursor.execute(
                """
                UPDATE application SET status = 'sending', send_attempts = send_attempts + 1, consent_at = NOW(),
                       email_to = %s, contact_id = %s, send_error = NULL
                WHERE application_id = %s
                  AND (status IN ('ready', 'failed', 'page_opened', 'email_pending')
                       OR (status = 'sending' AND updated_at < NOW() - INTERVAL 10 MINUTE))
                """,
                (ch["contact_email"], ch["contact_id"], application_id)
            )
            if cursor.rowcount != 1:
                return back("busy")

            settings = smtp_settings()
            facts = pdf = pdf_name = subject = None
            stage = "config"  # 어느 단계에서 실패했는지: config → pdf → attach → smtp
            try:
                if not settings["ready"]:
                    raise RuntimeError("SMTP not configured, missing: " + ", ".join(settings["missing"]))
                stage = "pdf"
                facts, pdf, pdf_name = make_application_pdf(cursor, ap)
                stage = "attach"
                # 일반 문의 이메일로 보내는 컴카드에는 고른 사진도 따로 붙인다 (공식 지원 이메일은 기존처럼 PDF만)
                photos = attachment_photos(cursor, ap) if ch["contact_type"] == "general" else None
                msg = build_application_message(settings, ch, ap["agency_name"], facts, ap["message"] or "",
                                                pdf, pdf_name, session.get("user_email"), photos=photos)
                subject = msg["Subject"]
                stage = "smtp"
                response = send_smtp(settings, msg)
            except Exception as error:  # noqa: BLE001 — 어떤 실패든 '전송 실패'로 기록하고 다시 보낼 수 있게
                reason = mail_failure_reason(stage, error)
                detail = f"[{stage}] {type(error).__name__}: {error}"[:500]
                app.logger.error("application %s email failed: %s", application_id, detail)  # 실제 원인 (비밀번호 등 설정값은 들어가지 않음)
                cursor.execute("UPDATE application SET status = 'failed', send_error = %s WHERE application_id = %s",
                               (reason[:500], application_id))
                cursor.execute(
                    """INSERT INTO application_email_log (application_id, agency_id, recipient, recipient_kind, subject, pdf_name, result, server_response)
                       VALUES (%s, %s, %s, %s, %s, %s, 'failed', %s)""",
                    (application_id, ap["agency_id"], ch["contact_email"], ch["contact_type"], subject, pdf_name, detail)
                )
                return back("failed")

            # 보낸 PDF를 본인만 볼 수 있는 폴더에 보관
            folder = os.path.join(PRIVATE_FOLDER, f"user_{session['user_id']}")
            os.makedirs(folder, exist_ok=True)
            stored = f"user_{session['user_id']}/{application_id}_{uuid.uuid4().hex[:8]}.pdf"
            with open(os.path.join(PRIVATE_FOLDER, stored), "wb") as fh:
                fh.write(pdf)
            snapshot = {k: (str(v) if v is not None else None) for k, v in facts.items() if k != "photo"}
            snapshot["photos"] = [p["file_name"] for p in application_photos(cursor, ap)]
            snapshot["recipient_kind"] = ch["contact_type"]
            sent_via = "general_email" if ch["contact_type"] == "general" else "email"  # 일반 문의 이메일로 컴카드 전송
            cursor.execute(
                """
                UPDATE application SET status = 'submitted', sent_at = NOW(), sent_via = %s, email_subject = %s,
                       pdf_path = %s, pdf_name = %s, profile_snapshot = %s, message_id = %s, send_error = NULL
                WHERE application_id = %s
                """,
                (sent_via, subject, stored, pdf_name, json.dumps(snapshot, ensure_ascii=False), msg["Message-ID"], application_id)
            )
            cursor.execute(
                """INSERT INTO application_email_log (application_id, agency_id, recipient, recipient_kind, subject, pdf_name, result, server_response)
                   VALUES (%s, %s, %s, %s, %s, %s, 'sent', %s)""",
                (application_id, ap["agency_id"], ch["contact_email"], ch["contact_type"], subject, pdf_name, response)
            )
        return back("sent")
    finally:
        conn.close()


@app.route("/mypage/applications/<int:application_id>/status", methods=["POST"])
def application_status(application_id):
    if not session.get("user_id"):
        return need_login()
    new = request.form.get("status", "")
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            ap = load_application(cursor, application_id, session["user_id"])
            if new not in APPLY_NEXT or ap["status"] not in APPLY_NEXT[new]:
                abort(400)  # 정해진 순서로만 바뀜 (예: 이메일을 열지 않고 바로 '제출 완료' 불가)
            stamp = {"page_opened": "opened_at", "submitted": "sent_at", "replied": "replied_at"}[new]
            via = ", sent_via = 'page'" if new == "submitted" else ""  # 공식 페이지에서 본인이 제출했다고 확인
            cursor.execute(f"UPDATE application SET status = %s, {stamp} = NOW(){via} WHERE application_id = %s",
                           (new, application_id))
        if request.form.get("ajax") == "1":
            return ("", 204)
        return redirect(url_for("my_application", application_id=application_id))
    finally:
        conn.close()


@app.route("/mypage/applications/<int:application_id>/delete", methods=["POST"])
def delete_application(application_id):
    if not session.get("user_id"):
        return need_login()
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            load_application(cursor, application_id, session["user_id"])  # 본인 것만
            cursor.execute("DELETE FROM application WHERE application_id = %s", (application_id,))
        return redirect(url_for("my_applications", deleted="1"))
    finally:
        conn.close()


@app.route("/agency/<int:agency_id>/save", methods=["POST"])
def toggle_saved_agency(agency_id):
    if not session.get("user_id"):
        return redirect(url_for("login", next=url_for("models_list", agency=agency_id)))
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT agency_id FROM agency WHERE agency_id = %s", (agency_id,))
            if not cursor.fetchone():
                abort(404)
            if request.form.get("save") == "1":
                cursor.execute("INSERT IGNORE INTO user_saved_agency (user_id, agency_id) VALUES (%s, %s)",
                               (session["user_id"], agency_id))
            else:
                cursor.execute("DELETE FROM user_saved_agency WHERE user_id = %s AND agency_id = %s",
                               (session["user_id"], agency_id))
        return redirect(safe_next(request.form.get("next")) or url_for("models_list", agency=agency_id))
    finally:
        conn.close()


@app.route("/mypage/saved")
def my_saved_agencies():
    if not session.get("user_id"):
        return need_login()
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT a.*, s.created_at AS saved_at,
                       (SELECT COUNT(*) FROM model m WHERE m.agency_id = a.agency_id) AS model_count
                FROM user_saved_agency s JOIN agency a ON a.agency_id = s.agency_id
                WHERE s.user_id = %s ORDER BY s.created_at DESC
                """,
                (session["user_id"],)
            )
            rows = cursor.fetchall()
            for r in rows:
                r["channel"] = agency_apply_channel(cursor, r)
        return render_template("mypage_saved.html", active="saved", agencies=rows)
    finally:
        conn.close()


@app.route("/mypage/account", methods=["GET", "POST"])
def my_account():
    if not session.get("user_id"):
        return need_login()
    user_id = session["user_id"]
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT user_id, email, password_hash, display_name, created_at FROM user_account WHERE user_id = %s",
                           (user_id,))
            account = cursor.fetchone()
            error = success = None
            if request.method == "POST":
                if request.form.get("action") == "name":
                    name = request.form.get("display_name", "").strip()
                    if not name or len(name) > 100:
                        error = t("err_name_length") if name else t("err_all_fields")
                    else:
                        cursor.execute("UPDATE user_account SET display_name = %s WHERE user_id = %s", (name, user_id))
                        session["display_name"] = account["display_name"] = name
                        success = t("ac_name_saved")
                elif request.form.get("action") == "password":
                    current, new = request.form.get("current_password", ""), request.form.get("new_password", "")
                    if not check_password_hash(account["password_hash"], current):
                        error = t("ac_err_current")
                    elif len(new) < 8:
                        error = t("err_password_length")
                    elif new != request.form.get("new_password2", ""):
                        error = t("ac_err_match")
                    else:
                        cursor.execute("UPDATE user_account SET password_hash = %s WHERE user_id = %s",
                                       (generate_password_hash(new), user_id))
                        success = t("ac_pw_saved")
                elif request.form.get("action") in ("delete_profile", "delete_account"):
                    # 회원탈퇴만 비밀번호를 다시 확인 (프로필 삭제는 화면의 확인창만)
                    if request.form["action"] == "delete_account" and not check_password_hash(account["password_hash"], request.form.get("confirm_password", "")):
                        error = t("ac_err_current")
                    else:
                        # 외래키 ON DELETE CASCADE로 포트폴리오 · 스타일 · 지원서 · 발송 기록(탈퇴면 관심 에이전시까지)이 함께 지워짐
                        table = "user_profile" if request.form["action"] == "delete_profile" else "user_account"
                        cursor.execute(f"DELETE FROM {table} WHERE user_id = %s", (user_id,))
                        removed = cursor.rowcount
                        for root in (UPLOAD_FOLDER, PRIVATE_FOLDER):  # 사진 · 지원서 PDF 파일
                            shutil.rmtree(os.path.join(root, f"user_{user_id}"), ignore_errors=True)
                        if table == "user_account":
                            session.clear()
                            return redirect(url_for("index"))
                        success = t("ac_profile_deleted") if removed else t("ac_no_profile")
            return render_template("mypage_account.html", active="account", account=account, error=error, success=success)
    finally:
        conn.close()


# 성별 필터 선택지: model.gender에 저장하는 값 그대로 (화면 표시는 tv()로 번역)
GENDER_CHOICES = ["남성", "여성"]
MODELS_PER_PAGE = 60

# 신장 필터 구간: (값, 번역 키, 최소, 최대 미만)
HEIGHT_RANGES = [
    ("under170", "height_under170", 0, 170),
    ("170s", "height_170s", 170, 180),
    ("180s", "height_180s", 180, 190),
    ("190up", "height_190up", 190, 1000),
]


@app.route("/models")
def models_list():
    keyword = request.args.get("keyword", "").strip()
    gender = request.args.get("gender", "").strip()
    height = request.args.get("height", "").strip()
    agency_id = request.args.get("agency", "").strip()
    sort = request.args.get("sort", "latest")

    # 기본 화면은 활동 피드. 에이전시별 모델은 ?agency=, 전체 모델 검색은 ?all=1
    searching = any(request.args.get(k) for k in ("all", "keyword", "gender", "height", "sort"))
    if not agency_id.isdigit() and not searching:
        return activity_feed()

    where = ["1 = 1"]
    params = []

    # 화면에 보이는 언어의 이름으로 검색하고 정렬
    name_col = (
        "COALESCE(m.model_name_en, m.model_name)" if current_lang() == "en"
        else "COALESCE(m.model_name_ko, m.model_name_en, m.model_name)"
    )

    if keyword:
        where.append(f"{name_col} LIKE %s")
        params.append(f"%{keyword}%")
    if gender:
        where.append("m.gender = %s")
        params.append(gender)
    for value, _, low, high in HEIGHT_RANGES:
        if height == value:
            where.append("m.height >= %s AND m.height < %s")
            params += [low, high]
    if agency_id.isdigit():
        where.append("m.agency_id = %s")
        params.append(int(agency_id))

    orders = {
        "name": name_col,
        "height": "m.height IS NULL, m.height DESC, m.model_id DESC",
    }
    order = orders.get(sort, "m.created_at DESC, m.model_id DESC")
    # 전체 모델 검색 목록은 60명씩 나눠 보여 줌 (에이전시 페이지는 그대로 전체)
    paged = not agency_id.isdigit()
    page = int(request.args["page"]) if request.args.get("page", "").isdigit() and int(request.args["page"]) > 0 else 1

    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"SELECT COUNT(*) AS n FROM model m WHERE {' AND '.join(where)}",
                params
            )
            total = cursor.fetchone()["n"]
            pages = max((total + MODELS_PER_PAGE - 1) // MODELS_PER_PAGE, 1) if paged else 1
            page = min(page, pages)
            cursor.execute(
                f"""
                SELECT m.*, a.agency_name
                FROM model m
                JOIN agency a ON a.agency_id = m.agency_id
                WHERE {" AND ".join(where)}
                ORDER BY {order}
                {"LIMIT %s OFFSET %s" if paged else ""}
                """,
                params + ([MODELS_PER_PAGE, (page - 1) * MODELS_PER_PAGE] if paged else [])
            )
            models = cursor.fetchall()

            # 남성·여성은 항상 선택지로 (DB에 값이 아직 없어도), 그 밖의 값은 DB에 있으면 추가
            cursor.execute(
                "SELECT DISTINCT gender FROM model WHERE gender IS NOT NULL AND gender <> '' ORDER BY gender"
            )
            genders = GENDER_CHOICES + [r["gender"] for r in cursor.fetchall() if r["gender"] not in GENDER_CHOICES]
            cursor.execute("SELECT COUNT(*) AS n FROM model WHERE gender IS NOT NULL AND gender <> ''")
            gender_known = cursor.fetchone()["n"]

            cursor.execute(
                """
                SELECT DISTINCT a.agency_id, a.agency_name
                FROM agency a JOIN model m ON m.agency_id = a.agency_id
                ORDER BY a.agency_name
                """
            )
            agencies = cursor.fetchall()

            agency = None
            if agency_id.isdigit():
                cursor.execute(
                    """
                    SELECT a.*,
                           (SELECT COUNT(*) FROM model m WHERE m.agency_id = a.agency_id) AS model_count
                    FROM agency a WHERE a.agency_id = %s
                    """,
                    (int(agency_id),)
                )
                agency = cursor.fetchone()
                if not agency:
                    abort(404)
                apply_channel = agency_apply_channel(cursor, agency)
                saved = False
                if session.get("user_id"):
                    cursor.execute("SELECT 1 FROM user_saved_agency WHERE user_id = %s AND agency_id = %s",
                                   (session["user_id"], agency["agency_id"]))
                    saved = cursor.fetchone() is not None

        return render_template(
            "agency_models.html" if agency else "models.html",
            apply_channel=apply_channel if agency else None,
            saved=saved if agency else False,
            agency=agency,
            models=models,
            genders=genders,
            gender_known=gender_known,
            agencies=agencies,
            height_ranges=HEIGHT_RANGES,
            keyword=keyword,
            selected_gender=gender,
            selected_height=height,
            selected_agency=agency_id,
            sort=sort,
            total=total, page=page, pages=pages,
            page_url=lambda n: url_for("models_list", **{**request.args.to_dict(), "page": n})  # 검색·필터·정렬 유지
        )
    finally:
        conn.close()


FEED_TABS = ["runway", "campaign", "editorial", "spotlight", "upcoming"]
# 예정된 쇼: 공식 일정에서 날짜가 확인된 런웨이 중 아직 시작 전인 것 (지나면 자동으로 빠짐, 날짜 없는 쇼는 넣지 않음)
UPCOMING_SQL = "e.activity_type = 'runway' AND (e.start_kst >= NOW() OR (e.start_kst IS NULL AND e.event_date >= CURDATE()))"
FEED_WHEN = ["", "upcoming", "past"]
FEED_PER_PAGE = 60
MODEL_NAME_LIKE = "(m.model_name_ko LIKE %s OR m.model_name_en LIKE %s OR m.model_name LIKE %s)"


def activity_feed():
    """MODELS 첫 화면: fashion_event / model_activity 테이블에서 최신 활동을 조회"""
    tab = request.args.get("type", "runway")
    if tab not in FEED_TABS:
        tab = "runway"
    q = request.args.get("q", "").strip()
    season = request.args.get("season", "").strip()
    year = request.args.get("year", "").strip()
    ag = request.args.get("ag", "").strip()
    when = request.args.get("when", "")  # '' 전체 / upcoming 예정 / past 종료
    if when not in FEED_WHEN:
        when = ""
    page = int(request.args.get("page", "1")) if request.args.get("page", "1").isdigit() else 1
    page = max(page, 1)
    like = f"%{q}%"

    where, params = ["1 = 1"], []
    if season:
        where.append("e.season = %s")
        params.append(season)
    if year.isdigit():
        where.append("e.year = %s")
        params.append(int(year))
    ag_filter = "EXISTS (SELECT 1 FROM model_activity x JOIN model m ON m.model_id = x.model_id WHERE x.event_id = e.event_id AND m.agency_id = %s)"
    name_filter = f"EXISTS (SELECT 1 FROM model_activity x JOIN model m ON m.model_id = x.model_id WHERE x.event_id = e.event_id AND {MODEL_NAME_LIKE})"

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            events, links, spotlight = [], {}, []
            total, counts = 0, {"all": 0, "upcoming": 0}
            if tab == "spotlight":
                if ag.isdigit():
                    where.append("m.agency_id = %s")
                    params.append(int(ag))
                if q:
                    where.append(MODEL_NAME_LIKE)
                    params += [like] * 3
                cursor.execute(
                    f"""
                    SELECT m.model_id, m.model_name, m.model_name_ko, m.model_name_en, m.agency_id,
                           m.profile_image, m.image_verified,
                           a.agency_name, a.agency_name_ko,
                           COUNT(*) AS total,
                           SUM(e.activity_type = 'runway') AS runway,
                           SUM(e.activity_type = 'campaign') AS campaign,
                           SUM(e.activity_type = 'editorial') AS editorial,
                           MAX(e.event_date) AS last_date
                    FROM model_activity ma
                    JOIN fashion_event e ON e.event_id = ma.event_id
                    JOIN model m ON m.model_id = ma.model_id
                    JOIN agency a ON a.agency_id = m.agency_id
                    WHERE {" AND ".join(where)}
                    GROUP BY m.model_id
                    ORDER BY total DESC, last_date DESC
                    """,
                    params
                )
                spotlight = cursor.fetchall()
            else:
                if tab == "upcoming":
                    where.append(UPCOMING_SQL)
                    when = ""
                else:
                    where.append("e.activity_type = %s")
                    params.append(tab)
                if ag.isdigit():
                    where.append(ag_filter)
                    params.append(int(ag))
                if q:
                    where.append(f"(e.brand LIKE %s OR e.title LIKE %s OR {name_filter})")
                    params += [like, like] + [like] * 3
                # 예정/종료 개수 (event_status가 비어 있는 기존 데이터는 종료된 쇼)
                cursor.execute(
                    f"""SELECT COUNT(*) AS n, COALESCE(SUM(e.event_status = 'scheduled'), 0) AS up
                        FROM fashion_event e WHERE {" AND ".join(where)}""",
                    params
                )
                c = cursor.fetchone()
                counts = {"all": c["n"], "upcoming": int(c["up"])}
                if when == "upcoming":
                    where.append("e.event_status = 'scheduled'")
                elif when == "past":
                    where.append("COALESCE(e.event_status, 'completed') <> 'scheduled'")
                total = counts["all"] if not when else (counts["upcoming"] if when == "upcoming" else counts["all"] - counts["upcoming"])
                # 예정된 쇼는 가까운 날짜부터. 그 밖에는 사진이 표시되는 카드(기존 사진·승인된 사진) 먼저, 그 안에서 최신순
                # (사진 없는 자동 수집 쇼가 날짜순으로 끼어들어 기존 사진 카드가 뒤 페이지로 밀리지 않게)
                order = ("COALESCE(e.start_kst, e.event_date), e.event_id" if tab == "upcoming"
                         else "e.start_kst IS NULL, e.start_kst, e.event_id" if when == "upcoming"
                         else "e.image_verified DESC, e.event_date IS NULL, e.event_date DESC, e.start_kst DESC, e.event_id DESC")
                cursor.execute(
                    f"""
                    SELECT e.* FROM fashion_event e
                    WHERE {" AND ".join(where)}
                    ORDER BY {order}
                    LIMIT %s OFFSET %s
                    """,
                    params + [FEED_PER_PAGE, (page - 1) * FEED_PER_PAGE]
                )
                events = cursor.fetchall()
                if events:
                    ids = [e["event_id"] for e in events]
                    cursor.execute(
                        f"""
                        SELECT ma.event_id, m.model_id, m.model_name, m.model_name_ko, m.model_name_en,
                               a.agency_id, a.agency_name, a.agency_name_ko
                        FROM model_activity ma
                        JOIN model m ON m.model_id = ma.model_id
                        JOIN agency a ON a.agency_id = m.agency_id
                        WHERE ma.event_id IN ({", ".join(["%s"] * len(ids))})
                        ORDER BY m.model_id
                        """,
                        ids
                    )
                    for row in cursor.fetchall():
                        links.setdefault(row["event_id"], []).append(row)

            # 예정된 패션쇼 탭: 공식 발표된 패션위크 전체 기간 (끝난 일정 제외, 가까운 날짜부터, 미발표는 맨 뒤)
            weeks = []
            if tab == "upcoming":
                wq, wp = ["(w.end_date >= CURDATE() OR w.start_date IS NULL)"], []
                if season:
                    wq.append("w.season = %s")
                    wp.append(season)
                if year.isdigit():
                    wq.append("w.year = %s")
                    wp.append(int(year))
                if q:  # 패션위크 이름·도시로 검색 (모델 이름은 개별 쇼에만 있음)
                    wq.append("(w.name LIKE %s OR w.name_ko LIKE %s OR w.city LIKE %s OR w.city_ko LIKE %s)")
                    wp += [like] * 4
                cursor.execute(
                    f"""SELECT w.*, DATEDIFF(w.start_date, CURDATE()) AS days_left FROM fashion_week w
                        WHERE {" AND ".join(wq)} ORDER BY w.start_date IS NULL, w.start_date, w.name""",
                    wp
                )
                weeks = cursor.fetchall()
                total += len(weeks)

            cursor.execute("""SELECT season FROM fashion_event WHERE season IS NOT NULL
                              UNION SELECT season FROM fashion_week WHERE season IS NOT NULL ORDER BY season""")
            seasons = [r["season"] for r in cursor.fetchall()]
            cursor.execute("""SELECT year FROM fashion_event WHERE year IS NOT NULL
                              UNION SELECT year FROM fashion_week WHERE year IS NOT NULL ORDER BY year DESC""")
            years = [r["year"] for r in cursor.fetchall()]
            cursor.execute(
                """
                SELECT DISTINCT a.agency_id, a.agency_name, a.agency_name_ko
                FROM agency a JOIN model m ON m.agency_id = a.agency_id
                JOIN model_activity ma ON ma.model_id = m.model_id
                ORDER BY a.agency_name
                """
            )
            agencies = cursor.fetchall()
            cursor.execute(
                """
                SELECT (SELECT COUNT(*) FROM fashion_event) AS events,
                       (SELECT COUNT(DISTINCT model_id) FROM model_activity) AS models,
                       (SELECT COUNT(*) FROM fashion_event WHERE image_verified = 1) AS photos
                """
            )
            stats = cursor.fetchone()

        return render_template(
            "models_feed.html", tab=tab, tabs=FEED_TABS, events=events, links=links, weeks=weeks,
            spotlight=spotlight, seasons=seasons, years=years, agencies=agencies, stats=stats,
            q=q, season=season, year=year, ag=ag, when=when, page=page, total=total, counts=counts,
            pages=max((total + FEED_PER_PAGE - 1) // FEED_PER_PAGE, 1)
        )
    finally:
        conn.close()


@app.route("/model/<int:model_id>")
def model_detail(model_id):
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT m.*, a.agency_name
                FROM model m
                JOIN agency a ON a.agency_id = m.agency_id
                WHERE m.model_id = %s
                """,
                (model_id,)
            )
            model = cursor.fetchone()

            if not model:
                abort(404)

            cursor.execute(
                """
                SELECT e.*, ma.source_url AS model_source
                FROM model_activity ma
                JOIN fashion_event e ON e.event_id = ma.event_id
                WHERE ma.model_id = %s
                ORDER BY e.event_date IS NULL, e.event_date DESC, e.event_id DESC
                """,
                (model_id,)
            )
            activities = cursor.fetchall()

        return render_template("model_detail.html", model=model, activities=activities)
    finally:
        conn.close()


# Morph MGMT 공식 사진은 10시간 뒤 만료되는 서명 주소로만 열림 → 공식 목록에서 지금 주소를 찾아 넘겨줌 (8시간마다 다시 읽음)
MORPH_LISTS = ["https://morphmgmt.com/models/women", "https://morphmgmt.com/models/men", "https://morphmgmt.com/models/development"]
morph_photo_cache = {"at": 0, "urls": {}}
import threading as _threading
morph_photo_lock = _threading.Lock()  # 첫 화면에서 사진 수십 장이 동시에 와도 공식 목록은 한 번만 읽음


def morph_photo_urls():
    import html as _html, re as _re, time as _time, urllib.request as _req
    with morph_photo_lock:
        if _time.time() - morph_photo_cache["at"] > 8 * 3600:
            urls = {}
            try:
                for page in MORPH_LISTS:
                    h = _req.urlopen(_req.Request(page, headers={"User-Agent": "Mozilla/5.0"}), timeout=15).read().decode("utf-8", "ignore")
                    for box in _re.split(r'<div class="model-box"', h)[1:]:
                        m = _re.search(r'href="/models/[^/]+/(\d+)/', box)
                        img = _re.search(r'<img src="([^"]+)"', box)
                        if m and img:
                            urls.setdefault(int(m.group(1)), _html.unescape(img.group(1)))
                morph_photo_cache.update(at=_time.time(), urls=urls)
            except Exception:
                pass  # 공식 사이트가 잠시 안 열리면 이전 주소를 그대로 씀 (없으면 사이트는 기본 이미지)
    return morph_photo_cache["urls"]


@app.route("/photo/morph/<int:portfolio_id>")
def morph_photo(portfolio_id):
    url = morph_photo_urls().get(portfolio_id)
    return redirect(url) if url else abort(404)


@app.route("/how-to-apply")
def how_to_apply():
    return render_template("how_to_apply.html")


@app.route("/agency/<int:agency_id>")
def agency_detail(agency_id):
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM agency WHERE agency_id = %s",
                (agency_id,)
            )
            agency = cursor.fetchone()

            if not agency:
                abort(404)

            cursor.execute(
                """
                SELECT * FROM model
                WHERE agency_id = %s
                ORDER BY model_name
                """,
                (agency_id,)
            )
            models = cursor.fetchall()

        return render_template(
            "agency_detail.html",
            agency=agency,
            models=models
        )
    finally:
        conn.close()


# 관리자: 패션쇼 자동 수집 모니터링 (/admin/collector)
from admin_collector import bp as admin_collector_bp  # noqa: E402
app.register_blueprint(admin_collector_bp)


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


@app.errorhandler(413)
def file_too_large(error):
    return t("err_too_large"), 413


if __name__ == "__main__":
    app.run(debug=not IS_PRODUCTION)  # 운영 서버는 waitress·gunicorn 같은 WSGI 서버로 실행할 것
