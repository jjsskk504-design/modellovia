# MODEL FIND

국내 패션 모델 에이전시 검색 및 소속 모델 확인을 위한 Flask + MariaDB 웹 프로젝트입니다.

## 1. 준비물
- Python 3.10 이상 권장
- MariaDB
- HeidiSQL

## 2. 데이터베이스 만들기
1. MariaDB 서버에 HeidiSQL로 접속합니다.
2. 새 쿼리 탭을 엽니다.
3. `database/model_agency_db.sql` 파일 전체를 열어 복사합니다.
4. HeidiSQL 쿼리 창에 붙여넣고 실행(F9)합니다.
5. 왼쪽 데이터베이스 목록을 새로고침하고 `model_agency_db`가 생겼는지 확인합니다.

주의: SQL 파일은 테이블을 다시 만들기 위해 기존 `model`, `agency` 테이블을 삭제합니다. 기존 데이터가 있다면 실행 전 백업하세요.

## 3. Python 패키지 설치
프로젝트 폴더에서 터미널을 열고 실행합니다.

```bash
python -m venv venv
```

Windows:
```bash
venv\\Scripts\\activate
```

macOS/Linux:
```bash
source venv/bin/activate
```

```bash
pip install -r requirements.txt
```

## 4. DB 비밀번호 설정
`app.py`는 기본적으로 MariaDB 사용자 `root`, 비밀번호 빈 문자열을 사용합니다.
비밀번호가 설정되어 있다면 실행 전에 환경변수를 설정하세요.

Windows PowerShell:
```powershell
$env:DB_HOST="localhost"
$env:DB_USER="root"
$env:DB_PASSWORD="본인의 MariaDB 비밀번호"
$env:DB_NAME="model_agency_db"
```

macOS/Linux:
```bash
export DB_HOST=localhost
export DB_USER=root
export DB_PASSWORD='본인의 MariaDB 비밀번호'
export DB_NAME=model_agency_db
```

## 5. 서버 실행
```bash
python app.py
```
터미널에 `Running on http://127.0.0.1:5000`이 표시되면 브라우저에서 아래 주소를 엽니다.

http://127.0.0.1:5000

## 6. 주요 기능
- 에이전시 이름/소개 키워드 검색
- 지역 필터
- 전문 분야 필터
- 에이전시 상세 정보
- 에이전시별 소속 모델 조회
- 소속 모델 수 표시

## 7. 데이터 수정
실제 에이전시 정보를 등록할 때는 HeidiSQL에서 `agency` 테이블에 데이터를 추가하고, 소속 모델은 `model` 테이블에 추가합니다.
`model.agency_id`는 반드시 존재하는 `agency.agency_id`를 사용해야 합니다.

현재 SQL의 연락처, 홈페이지, 모델 이름은 화면 테스트를 위한 가상 샘플입니다. 실제 업체 정보로 오인하지 않도록 실제 데이터로 교체한 후 사용하세요.
