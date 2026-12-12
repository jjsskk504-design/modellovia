# MODEL FIND 패션쇼 자동 수집기

공식 패션위크 일정을 6시간마다 자동으로 모아 `fashion_event`에 등록하고, 쇼가 끝나면 사진 후보를 찾습니다.
기존 수동 데이터(`collected_by`가 비어 있는 행)는 읽기만 하고 절대 바꾸지 않습니다.

## 수집 출처
| 출처 | 방법 | 상태 |
|---|---|---|
| FHCM (파리) | 공개 캘린더·컬렉션 페이지 | 사용 |
| CNMI (밀라노) | 공개 캘린더 페이지 | 사용 |
| British Fashion Council (런던) | 일정 페이지가 쓰는 공개 JSON | 사용 |
| Vogue | RSS만 | 사용 |
| YouTube Data API | 공식 영상 검색 | API 키 설정 대기 |
| models.com, CFDA | - | 수집 제외 (robots.txt, 유료 구독) |

## 나중에 설정할 것
- **관리자 이메일**: 프로젝트 폴더의 `collector.env`에 `MODELFIND_ADMIN_EMAILS=이메일` 추가 → 사이트 재시작 → 그 계정으로 로그인 후 `/admin/collector`
- **YouTube API 키**: 비밀값이라 `.env`에 `MODELFIND_YOUTUBE_API_KEY=키` 추가. 관리자 페이지 출처 표에서 YouTube를 켜려면
  `UPDATE collector_source SET enabled=1, status='idle' WHERE source_key='youtube';`

## 자주 쓰는 명령 (프로젝트 폴더에서)
- 결과만 보기 (DB에 안 씀): `py -m collector.run --dry-run`
- 지금 바로 수집: `py -m collector.run --manual` (관리자 페이지의 "지금 수집 실행"과 같음)
- 자동 실행 등록/해제: `powershell -ExecutionPolicy Bypass -File collector\schedule_task.ps1` / `... -Remove`
- DB 백업: `py database\backup_db.py 이름표`
- 시험용 DB 다시 만들기: `py database\make_test_db.py` → `collector.env`의 `MODELFIND_COLLECTOR_DB`를 `model_agency_db_test`로 바꾸면 수집기가 시험 DB에 씀

## 기록 보는 곳
- 관리자 페이지 `/admin/collector`: 마지막·다음 수집, 새 쇼 수, 사진 성공·실패, 출처별 상태, 오류 로그, 사진 승인·거절
- DB 접속 실패처럼 DB에 못 남기는 기록: `logs/collector.log`

## 사진 원칙
- 파일을 내려받지 않고 원본 주소만 저장합니다.
- 자동으로 찾은 사진은 `photo_candidate`에 "검토 대기"로만 들어가고, 관리자가 승인해야 사이트에 표시됩니다.
- 못 찾은 쇼는 6시간 → 12시간 → 24시간 … 최대 7일 간격으로 8번까지 다시 찾습니다.
