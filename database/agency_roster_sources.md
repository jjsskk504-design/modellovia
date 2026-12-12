# 에이전시 공식 모델 명단 등록 기록 (2026-11-25)

도구: `database/roster_import.py <에이전시키> [--apply]` (공식 목록만, 성별·키는 공식 값만, 사진은 주소만 기록·`image_verified = 0`).
등록 시 기존 모델 전체를 비교해 바뀐 행이 있으면 되돌리도록 함 — 모든 실행에서 "기존 모델 데이터 변경 없음" 확인.
백업: `database/backups/model_agency_db_2026-11-25_1029_before_agency_expansion.sql`, `..._1107_before_gost_official.sql`

| 에이전시 (ID) | 공식 목록 출처 | 등록 | 성별 | 키 | 사진 주소 | 비고 |
|---|---|---|---|---|---|---|
| Gost (12) | http://gostagency.com/bbs/board.php?bo_table=models&sca=women / men | 기존 13 + 신규 170 = 183 | 183 | 182 | 183 | https는 연결 거부, http로 확인. 이름 앞 FR·CN·JP·NY·LD·IT·UK·ND(활동 지역 표시)는 뺌. 기존 13명은 빈 칸(성별·키·사진 주소)만 채우고 소속을 '현재 소속'(근거: 공식 프로필)으로 바꿈 |
| PLATINUM (3) | platinum 공식 model_list (WOMEN·MEN·KOREA) | 494 | 485 | 493 | 494 | 성별은 공식 분류로만 |
| AL Models (8) | AL Models /models/ (data-gender) | 356 | 355 | 355 | 356 | |
| JS AGENCY.KR (14) | women·men·k-women·k-men 목록 | 303 | 303 | 0 | 303 | 공개 목록에 키 없음 |
| 1ST MGT (13) | 사이트가 쓰는 공개 Sanity 데이터 (GIRLS CLUB·BOYS SQUAD, in-town·out-of-town·upcoming) | 287 | 287 | 287 | 286 | |
| A.SSET (9) | fashionModel 목록 (INTERNATIONAL × MAIN_BOARD·IMAGE) + 프로필 API | 140 | 140 | 139 | 140 | ASIAN 보드는 공식 서버 500 오류로 못 받음 |
| Morph MGMT (10) | /models/women·men·development | 123 | 87 | 123 | 0 | development 36명은 성별 표기 없음 → 비움. INTERNATIONAL·DIRECT BOOKING(해외 소속사 모델 대행)은 제외. 사진은 10시간 뒤 만료되는 임시 주소라 저장 안 함 |
| kin (15) | Wix CMS 'Models' 레코드 (in-town·upcoming·image 등 10개 분류) | 96 | 96 | 90 | 96 | 사진은 그 모델 레코드의 IMG1 |
| M Directors (11) | mdirectors.com FASHION WOMEN·MEN | 94 | 94 | 94 | 94 | DB 홈페이지(modeldirectors.com)와 다른 계열사 사이트. GLOBAL은 제외 |
| THE MODELS (17) | managment.php (WOMEN·MEN 분류, 프로필 팝업) | 58 | 58 | 58 | 58 | 전체(ALL) 58 = 성별 합계 58 확인 |
| LEGACY AGENCY (16) | /Female · /MALE | 49 | 49 | 49 | 49 | |
| Aile Company (7) | /women · /men (Wix) | 24 | 24 | 24 | 0 | 목록 사진을 모델과 확실히 짝지을 수 없어 저장 안 함 |
| ESteem Fashion (1) | 변경 없음 | 15 | 15 | 15 | 15 (표시 중) | |
| KPLUS (2) | 변경 없음 | 11 | 11 | 11 | 11 (표시 중) | |

전체 2,233명. 사진이 실제로 표시되는 모델은 사용 허락을 받은 ESteem 15 + KPLUS 11 = 26명뿐이고, 나머지는 기본 이미지.
