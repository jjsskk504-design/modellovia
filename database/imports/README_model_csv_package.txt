MODEL AGENCY DATABASE - CSV PACKAGE

1) model_import_current_18.csv
- 현재 대화에서 확인된 HeidiSQL DB의 모델 18건을 정리한 스테이징 CSV입니다.
- 기존 DB 입력값을 그대로 옮긴 것이며, 모든 개별 모델 소속/URL이 공식적으로 재검증된 상태는 아닙니다.
- verification_status가 '재검증 필요'인 행은 검증 후에만 최종 model 테이블에 반영하세요.
- 이 파일은 verification_status/source_url 컬럼이 추가되어 있으므로 기존 model 테이블에 그대로 CSV import하지 마세요.

2) agency_directory_candidates.csv
- 기존 DB 14개와 Models.com 관련 검색 결과에서 확인된 국내 에이전시 후보를 정리했습니다.
- 빈 agency_id는 아직 DB에 추가하지 말라는 뜻입니다. 정식 프로필, 중복 여부, 공식 홈페이지를 확인한 뒤 등록하세요.
- 국내 소재와 Models.com 등재 상태는 최신 공식 프로필에서 다시 확인해야 합니다.

3) model_collection_template_200.csv
- 모델 200건 수집용 빈 템플릿입니다.
- 200개 빈 행은 목표량을 위한 작업 슬롯이지, 실제 모델 200명이 수집되었다는 뜻이 아닙니다.
- 출처가 확인된 실제 모델만 채우세요. 확인할 수 없는 성별/키/사진은 비워 두세요.

Models.com의 자동화된 대량 수집 제한을 고려해 비허가 스크래핑을 하지 않았습니다.
