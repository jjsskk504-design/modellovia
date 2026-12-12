"""수집기 설정. 값은 .env 또는 환경 변수에서 읽고, 비어 있으면 해당 기능은 '설정 대기'로 둔다."""
import os

from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))
load_dotenv(os.path.join(ROOT, "collector.env"))  # 수집기 전용 설정 (비밀값 없음)

# 수집 결과를 쓸 DB (비어 있으면 사이트와 같은 DB_NAME)
DB_NAME = os.getenv("MODELFIND_COLLECTOR_DB") or os.getenv("DB_NAME", "model_agency_db")
DB_RETRIES = int(os.getenv("MODELFIND_DB_RETRIES", "3"))
DB_RETRY_SECONDS = float(os.getenv("MODELFIND_DB_RETRY_SECONDS", "60"))
LOG_FILE = os.path.join(ROOT, "logs", "collector.log")

# 6시간마다 자동 수집
INTERVAL_HOURS = int(os.getenv("MODELFIND_COLLECT_INTERVAL_HOURS", "6"))

# 나중에 설정: 비어 있으면 YouTube 사진 검색과 관리자 페이지는 설정 대기 상태
YOUTUBE_API_KEY = os.getenv("MODELFIND_YOUTUBE_API_KEY", "").strip()
ADMIN_EMAILS = [e.strip().lower() for e in os.getenv("MODELFIND_ADMIN_EMAILS", "").split(",") if e.strip()]

# 사이트에 자신을 숨기지 않는 수집기 이름 (robots.txt 판단에도 사용)
USER_AGENT = os.getenv("MODELFIND_COLLECTOR_UA", "ModelFindCollector/0.1 (fashion show schedule; non-commercial)")
TIMEOUT = 25
RETRIES = 2
DELAY_SECONDS = 1.5  # 같은 사이트에 연달아 요청할 때 쉬는 시간
