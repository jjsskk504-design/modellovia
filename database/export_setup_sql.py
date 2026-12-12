"""처음 설치용 SQL 만들기: 실제 DB의 테이블 구조 전체 + 공개 데이터(에이전시·모델·패션위크 등)만 model_agency_db.sql 로 내보낸다.
회원 계정·프로필·지원서 같은 개인정보 테이블은 구조만 넣고 데이터는 빼며, 실제 DB는 읽기만 한다.
사용: py database/export_setup_sql.py"""
import os
import re
import subprocess

from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))
BIN = os.getenv("MARIADB_BIN", r"C:\Program Files\MariaDB 12.3\bin")
db = os.getenv("DB_NAME", "model_agency_db")
env = dict(os.environ, MYSQL_PWD=os.getenv("DB_PASSWORD", ""))
login = ["-h", os.getenv("DB_HOST", "localhost"), "-u", os.getenv("DB_USER", "root")]
dump = [os.path.join(BIN, "mariadb-dump.exe"), *login, "--single-transaction", "--default-character-set=utf8mb4", "--skip-comments"]

# 개인정보 · 운영 기록 · 임시 백업 테이블: 구조만 내보냄
NO_DATA = ["user_account", "user_profile", "user_portfolio", "user_saved_agency", "user_style_preference",
           "application", "application_email_log", "collector_log", "collector_run",
           "model_gost_backup_20261123", "model_import_staging"]

schema = subprocess.run([*dump, "--no-data", "--routines", db], env=env, check=True, capture_output=True).stdout.decode("utf-8")
data = subprocess.run([*dump, "--no-create-info", "--skip-triggers", *[f"--ignore-table={db}.{t}" for t in NO_DATA], db],
                      env=env, check=True, capture_output=True).stdout.decode("utf-8")
schema = re.sub(r"DEFINER=`[^`]+`@`[^`]+`\s*", "", schema)  # 다른 PC의 계정 이름에 묶이지 않게

assert "INSERT INTO `user_account`" not in data and "INSERT INTO `application`" not in data
header = (f"-- MODELLOVIA 처음 설치용 DB (구조 + 공개 데이터, 회원 데이터 없음)\n"
          f"CREATE DATABASE IF NOT EXISTS `{db}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;\nUSE `{db}`;\n\n")
out = os.path.join(ROOT, "database", "model_agency_db.sql")
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write(header + schema + "\n" + data)
print(f"{out} 저장 ({os.path.getsize(out):,} bytes)")
