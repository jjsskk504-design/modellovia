"""DB 전체 백업: python database/backup_db.py [이름표]
.env의 DB 접속 정보를 사용하고, 비밀번호는 명령줄에 남기지 않도록 환경 변수로 넘긴다."""
import os
import subprocess
import sys
from datetime import datetime

from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))
DUMP = os.getenv("MARIADB_DUMP", r"C:\Program Files\MariaDB 12.3\bin\mariadb-dump.exe")

label = sys.argv[1] if len(sys.argv) > 1 else "manual"
db = os.getenv("DB_NAME", "model_agency_db")
out_dir = os.path.join(ROOT, "database", "backups")
os.makedirs(out_dir, exist_ok=True)
out = os.path.join(out_dir, f"{db}_{datetime.now():%Y-%m-%d_%H%M}_{label}.sql")

env = dict(os.environ, MYSQL_PWD=os.getenv("DB_PASSWORD", ""))
subprocess.run([DUMP, "-h", os.getenv("DB_HOST", "localhost"), "-u", os.getenv("DB_USER", "root"),
                "--single-transaction", "--routines", "--triggers", "--default-character-set=utf8mb4",
                f"--result-file={out}", db], env=env, check=True)
text = open(out, encoding="utf-8").read()
assert "-- Dump completed" in text, "백업 파일이 끝까지 써지지 않음"
print(out, os.path.getsize(out), "bytes,", text.count("CREATE TABLE"), "tables")
