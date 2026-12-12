"""시험용 DB 만들기: 실제 DB를 그대로 복사해 <DB_NAME>_test 를 새로 만든다 (실제 DB는 읽기만 함).
사용: py database/make_test_db.py"""
import os
import subprocess

from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))
BIN = os.getenv("MARIADB_BIN", r"C:\Program Files\MariaDB 12.3\bin")
src = os.getenv("DB_NAME", "model_agency_db")
dst = src + "_test"
assert dst.endswith("_test") and dst != src
env = dict(os.environ, MYSQL_PWD=os.getenv("DB_PASSWORD", ""))
login = ["-h", os.getenv("DB_HOST", "localhost"), "-u", os.getenv("DB_USER", "root")]

dump = subprocess.run([os.path.join(BIN, "mariadb-dump.exe"), *login, "--single-transaction", "--routines",
                       "--triggers", "--default-character-set=utf8mb4", src], env=env, check=True, capture_output=True).stdout
client = [os.path.join(BIN, "mariadb.exe"), *login, "--default-character-set=utf8mb4"]
subprocess.run([*client, "-e", f"DROP DATABASE IF EXISTS `{dst}`; CREATE DATABASE `{dst}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"],
               env=env, check=True)
subprocess.run([*client, dst], input=dump, env=env, check=True)
print(f"{src} → {dst} 복사 완료 ({len(dump)} bytes)")
