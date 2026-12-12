# MODELLOVIA — 모델의 꿈을 잇는 길

**MODELLOVIA = MODEL + VIA**

- **MODEL:** 패션 모델, 그리고 모델을 꿈꾸는 사람
- **VIA:** 라틴어에서 온 말로 '길', '경로'라는 뜻

모델 지망생이 국내 모델 에이전시와 소속 모델을 찾아보고, 자기 프로필과 포트폴리오로 지원서를 만들어 지원하는 웹서비스입니다.

- 백엔드: Python Flask
- 데이터베이스: MariaDB
- 화면: Jinja2 템플릿 (HTML/CSS/JavaScript)

---

## 화면 미리보기

| 홈 | 에이전시 목록 |
|---|---|
| ![홈 화면](docs/screenshots/home.png) | ![에이전시 목록](docs/screenshots/agencies.png) |
| **에이전시 상세 (소속 모델, 지원 정보)** | **모델 (런웨이·캠페인 소식, 모델 검색)** |
| ![에이전시 상세](docs/screenshots/agency_detail.png) | ![모델](docs/screenshots/models.png) |
| **지원 방법 안내** | |
| ![지원 방법 안내](docs/screenshots/how_to_apply.png) | |

### 마이페이지 (로그인 후, 예시 계정으로 촬영)

| 내 프로필 (단계별 입력, 완성도) | 포트폴리오 |
|---|---|
| ![내 프로필](docs/screenshots/mypage_profile.png) | ![포트폴리오](docs/screenshots/mypage_portfolio.png) |
| **지원 내역** | **지원서 상세 (PDF 미리보기, 제출 방법)** |
| ![지원 내역](docs/screenshots/mypage_applications.png) | ![지원서 상세](docs/screenshots/mypage_application_detail.png) |
| **관심 에이전시** | **계정 설정 (프로필 삭제, 회원탈퇴)** |
| ![관심 에이전시](docs/screenshots/mypage_saved.png) | ![계정 설정](docs/screenshots/mypage_account.png) |

---

## 1. 빠른 실행 (Windows 기준, 약 10분)

> 이미 Python과 MariaDB가 설치되어 있다면 **1-3 단계부터** 하시면 됩니다.

### 1-1. 필요한 프로그램 설치

| 프로그램 | 버전 | 받는 곳 |
|---|---|---|
| Python | 3.10 이상 | https://www.python.org/downloads/ (설치할 때 **"Add python.exe to PATH" 체크**) |
| MariaDB | 10.6 이상 (개발은 12.3) | https://mariadb.org/download/ (설치 중 정하는 **root 비밀번호를 기억**해 두세요) |
| HeidiSQL | 선택 | MariaDB를 설치하면 함께 설치됩니다 (DB를 화면으로 볼 때 사용) |

### 1-2. 소스 코드 받기

GitHub 페이지에서 **Code → Download ZIP**을 눌러 받은 뒤 압축을 풉니다.
git을 쓴다면 아래처럼 받아도 됩니다.

```powershell
git clone https://github.com/jjsskk504-design/modellovia.git
cd modellovia
```

### 1-3. 데이터베이스 만들기

`database/model_agency_db.sql` 한 파일에 **테이블 24개 + 뷰 1개 구조와 공개 데이터**가 모두 들어 있습니다.
공개 데이터는 에이전시 14곳, 모델 2,233명, 패션위크 일정 같은 것들이며, 회원 데이터는 들어 있지 않습니다.

**방법 A: HeidiSQL (마우스로)**
1. HeidiSQL을 열고 `root` 계정으로 접속합니다.
2. 메뉴에서 **파일 → SQL 파일 실행...**을 누르고 `database/model_agency_db.sql`을 고릅니다.
3. 왼쪽 목록을 새로고침(F5)하면 `model_agency_db`가 보입니다.

**방법 B: 명령어로** (프로젝트 폴더에서 실행)
```powershell
cmd /c '"C:\Program Files\MariaDB 12.3\bin\mariadb.exe" -u root -p --default-character-set=utf8mb4 < database\model_agency_db.sql'
```
- 경로의 `MariaDB 12.3`은 설치한 버전에 맞게 바꿔 주세요.
- 실행하면 비밀번호를 물어봅니다.

> ⚠️ 같은 이름(`model_agency_db`)의 DB가 이미 있으면 그 안의 테이블을 지우고 새로 만듭니다.

### 1-4. 비밀번호 설정 파일(.env) 만들기

프로젝트 폴더에 있는 `.env.example`을 복사해서 이름을 `.env`로 바꾸고, 아래 줄만 고칩니다.

```
DB_PASSWORD=MariaDB_설치할_때_정한_root_비밀번호
```

- 나머지 값은 그대로 두어도 됩니다.
- `SMTP_...` 줄은 지원서를 실제 이메일로 보낼 때만 필요하고, 비워 두어도 사이트는 정상 동작합니다.

### 1-5. 패키지 설치 후 실행

프로젝트 폴더에서 PowerShell을 열고 차례대로 실행합니다.

```powershell
py -m pip install -r requirements.txt
```

```powershell
py app.py
```

터미널에 `Running on http://127.0.0.1:5000`이 나오면 브라우저에서 **http://localhost:5000** 을 엽니다.
서버를 끌 때는 터미널에서 `Ctrl + C`를 누릅니다.

> macOS/Linux에서는 `py` 대신 `python3`를 쓰면 됩니다.

### 1-6. 둘러보기 순서 (시연 추천)

1. **홈:** 에이전시 검색과 지역·전문 분야 필터를 사용해 봅니다.
2. **모델:** 모델 2,233명을 이름·성별·키·에이전시로 찾아봅니다 (60명씩 페이지).
3. **에이전시 상세:** 소속 모델과 공식 지원 방법을 확인하고, 관심 에이전시로 저장합니다.
4. **회원가입 → 로그인:** 이메일 인증 없이 바로 가입할 수 있습니다 (비밀번호 8자 이상).
5. **마이페이지:**
   - 프로필·사진·포트폴리오를 등록합니다.
   - 에이전시를 골라 지원서 PDF를 미리 봅니다.
   - 지원 상태를 기록합니다.
6. **계정 설정:** 비밀번호를 변경하고, 프로필 삭제와 회원탈퇴를 할 수 있습니다.
7. 오른쪽 위에서 **한국어 / English**를 바꿀 수 있습니다.

---

## 2. 주요 기능

| 구분 | 기능 |
|---|---|
| 찾기 | 에이전시 검색·필터, 에이전시 상세, 모델 목록·상세, 패션위크 일정, 지원 방법 안내 |
| 회원 | 회원가입, 로그인/로그아웃, 비밀번호 변경, 프로필 삭제, 회원탈퇴 |
| 마이페이지 | 프로필·사진, 포트폴리오, 관심 에이전시, 지원서 작성·PDF 생성·상태 관리 |
| 지원 | 에이전시의 공식 이메일로 지원서 발송 (SMTP 설정 시에만) |
| 관리자 | 패션위크 일정 자동 수집기 관리 (`/admin/collector`, `collector/README.md` 참고) |
| 언어 | 한국어 / 영어 |

---

## 3. 폴더 구조

```
app.py               웹서버 본체 (페이지 주소, 로그인, DB 처리)
i18n.py              한국어/영어 문구
application_pdf.py   지원서 PDF 만들기
admin_collector.py   수집기 관리자 페이지
collector/           패션위크 일정 자동 수집기
templates/           화면 HTML (Jinja2)
static/              CSS, 이미지
database/            DB 설치 SQL, 변경 이력(migrations), 데이터 출처 문서
presentation/        발표 자료
.env.example         설정 파일 예시 (.env는 비밀값이라 GitHub에 올리지 않음)
```

---

## 4. 데이터베이스 구조 (주요 테이블)

| 테이블 | 내용 |
|---|---|
| `agency` | 모델 에이전시 정보 |
| `agency_contact`, `agency_apply_form` | 에이전시 공식 연락처와 지원 방법 (`agency_apply_route` 뷰로 합쳐서 사용) |
| `model`, `model_activity` | 모델과 활동 이력 (`model.agency_id` → `agency`) |
| `fashion_week`, `fashion_event` | 패션위크 시즌과 쇼 일정 |
| `user_account` | 회원 계정 (비밀번호는 해시로만 저장) |
| `user_profile`, `user_portfolio`, `user_style_preference` | 회원 프로필, 포트폴리오, 선호 스타일 |
| `application`, `application_email_log` | 지원서와 이메일 발송 기록 |
| `user_saved_agency` | 관심 에이전시 |

- 회원 관련 테이블은 외래키 `ON DELETE CASCADE`로 연결되어 있습니다.
- 그래서 회원탈퇴 시 계정 한 줄만 지우면 프로필, 포트폴리오, 지원서까지 함께 정리됩니다.

---

## 5. 보안과 개인정보

- **비밀번호:** 해시(werkzeug)로만 저장합니다.
- **폼 요청:** 모든 POST 요청에 CSRF 토큰을 검사합니다.
- **로그인:** 15분 안에 10번 실패하면 잠시 막힙니다.
- **업로드:** 파일 확장자뿐 아니라 실제 이미지인지도 검사합니다.
- **이메일 발송:** 1시간 발송 횟수를 제한합니다.
- **GitHub에 올리지 않는 것:** `.env`(비밀번호), 회원 업로드 사진(`static/uploads/`), 지원서 PDF(`private/`), 실제 DB 백업. `.gitignore`에 설정되어 있습니다.
- **운영 환경:** `MODELFIND_ENV=production`으로 실행하면 디버그 모드가 꺼집니다.

---

## 6. 자주 생기는 문제

| 증상 | 해결 |
|---|---|
| `py`를 찾을 수 없음 | Python 설치 시 PATH 체크를 안 한 경우입니다. 다시 설치하거나 `python app.py`로 실행해 보세요. |
| `Access denied for user 'root'` | `.env`의 `DB_PASSWORD`가 MariaDB 비밀번호와 다릅니다. |
| `Unknown database 'model_agency_db'` | 1-3 단계(DB 만들기)를 먼저 해 주세요. |
| `Can't connect to MySQL server` | MariaDB 서비스가 꺼져 있습니다. 작업 관리자 → 서비스에서 `MariaDB`를 시작하세요. |
| `No module named 'flask'` 등 | 1-5의 `py -m pip install -r requirements.txt`를 실행하세요. |
| 한글이 깨져 보임 | DB를 만들 때 `--default-character-set=utf8mb4`를 빼먹은 경우입니다. 1-3을 다시 실행하세요. |
| 5000번 포트 사용 중 | 이미 켜 둔 서버를 `Ctrl + C`로 끄고 다시 실행하세요. |

---

## 7. 데이터 출처

- 에이전시, 모델 정보와 지원 방법은 각 에이전시 공식 홈페이지와 공개 자료에서 모았습니다.
- 출처는 `database/agency_roster_sources.md`와 `database/agency_apply_channels.md`에 정리되어 있습니다.
- 이미지 출처는 `static/images/CREDITS.md`에 있습니다.
- 개발자용 참고: 설치 SQL은 `py database/export_setup_sql.py`로 실제 DB에서 다시 만들 수 있습니다. 회원 데이터는 자동으로 빠집니다.
