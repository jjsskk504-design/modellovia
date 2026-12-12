# 에이전시 공식 지원 경로 (2026-11-26 확인)

공식 홈페이지에서 직접 확인한 것만 넣었다. 찾지 못한 곳은 비워 두고, 이메일 주소를 만들어 넣지 않는다.
DB: 이메일은 `agency_contact`(contact_type='submission', verification_status='verified', email_apply_enabled, apply_note, subject_format),
공식 지원 페이지는 `agency.apply_url / apply_source / apply_checked_at`.

| 에이전시 | 공식 지원 이메일 (이메일 제출) | 공식 지원 페이지 | 확인한 곳 · 근거 |
|---|---|---|---|
| ESteem Fashion | 없음 (esteem_info@는 일반 문의·개인정보 담당) | https://esteemgroup.com/apply-carrer/ | "아티스트 지원" 상시 지원 양식 |
| KPLUS | **models@kplusmail.com** | 없음 | https://www.kplusholdings.com/main/company?action=contact — CONTACT US > CASTING > Fashion |
| PLATINUM MANAGEMENT | 없음 (official@는 "모델섭외 문의", booking@는 섭외용) | https://www.platinummgt.co.kr/page/?pid=contact | "BECOME A MODEL" 양식 |
| Aile Company | 없음 | 없음 | 연락처 페이지에 지원 안내 없음 |
| AL Models | **alkoreanscout1@gmail.com** | https://almodele.com/get-scouted/korean/ | 같은 페이지 "KOREAN MODEL APPLICATION > E-MAIL" |
| A.SSET | 없음 (info@는 GENERAL INQUIRY) | 없음 | 홈 하단 |
| Morph MGMT | 없음 (morph@는 일반 연락처) | https://morphmgmt.com/get-scouted | 홈 "Model Application" |
| M Directors | **md_marketing02@modeldirectors.com** (국내 모델 지원) | https://modeldirectors.com/apply | https://www.mdirectors.com/contact/contact.php — "국내 모델 지원" (외국인 모델 지원 booking_kr02@는 대상 아님) |
| Gost | 확인 못 함 (사이트 접속 불가) | 확인 못 함 | — |
| 1ST MGT | **jin@1st-mgt.com** (한국인 모델) | 없음 | https://www.1st-mgt.kr/contact — "한국인 모델 지원은 jin@1st-mgt.com 으로 이메일 부탁드립니다" (해외 모델은 mimi@, 이 플랫폼 대상 아님) |
| JS AGENCY.KR | 없음 (admin@는 일반 연락처) | http://www.jsagency.kr/become/ | 메뉴 "BECOME" 지원 양식 |
| kin | 없음 (info@는 "kin Marketing · 모델 문의" = 섭외 문의로 보여 제외) | https://www.kinkorea.com/join | "지원해주세요" 양식 |
| LEGACY AGENCY | 없음 (official@는 CONTACT US 일반) | 없음 | 홈·ABOUT |
| THE MODELS | 없음 (themodelspd@는 일반) | https://www.themodels.co.kr/ | Online CONTACT 양식의 "모델 지망" 항목 |

이메일 제목 형식(기본): `Model Application - {name} - {agency}` → 예) `Model Application - KANG JAESEOK - 1ST MGT`
에이전시별로 바꾸려면 `agency_contact.subject_format` 수정. 이메일 제출을 끄려면 `email_apply_enabled = 0`.

## DB에서 관리하기
- 한눈에 보기: `SELECT * FROM agency_apply_route;` → route = email / email+page / page / none
- 공식 지원 이메일 추가: `agency_contact`에 contact_type='submission', verification_status='verified', is_public=1, email_apply_enabled=1, source_url(확인한 공식 페이지) 함께 넣기 → 그 에이전시는 바로 이메일 제출 가능
- 공식 지원 페이지: `agency.apply_url`, `apply_source`, `apply_checked_at`
- 이메일 제출이 안 되는 이유(화면에 표시): `agency.apply_route_note` (영문 `apply_route_note_en`)
- 2차 확인(2026-11-26)에서도 위 표와 같음: Platinum의 official@는 "모델섭외 문의", booking@는 섭외용이라 지원 이메일이 아님 → 'BECOME A MODEL' 양식 안내

## 일반 문의 이메일 (2026-11-26 추가, contact_type='general')
공식 모델 지원 이메일이 없는 에이전시는 공식 사이트에 공개된 일반 문의 이메일로 '컴카드 이메일 보내기'를 할 수 있다.
화면에는 항상 "일반 문의 이메일 (공식 지원 이메일 아님)"으로 구분해 표시하고, 보낸 기록은 '일반 문의 이메일로 컴카드 전송'(application.sent_via='general_email')으로 남는다.
메일에는 컴카드 PDF + 프로필·선택 사진(긴 변 1600px JPEG)이 첨부된다. 공식 지원 이메일은 기존처럼 PDF만.

| 에이전시 | 일반 문의 이메일 | 출처 |
|---|---|---|
| ESteem Fashion | esteem_info@esteemgroup.com | https://esteemgroup.com/en/contact/ |
| PLATINUM MANAGEMENT | official@platinummgt.co.kr | https://www.platinummgt.co.kr/page/?pid=contact |
| Aile Company | aile@ailecompany.com | https://www.ailecompany.com/contact |
| A.SSET | info@assetseoul.com | https://assetseoul.com/ |
| Morph MGMT | morph@morphmgmt.com | https://www.morphmgmt.com/contact |
| JS AGENCY.KR | admin@jsagency.kr | http://www.jsagency.kr/contact/ |
| kin | info@kinkorea.com | https://www.kinkorea.com/contact |
| LEGACY AGENCY | official@legacyagencylegacy.com | https://legacyagencylegacy.com/ABOUT |
| THE MODELS | themodelspd@naver.com | https://www.themodels.co.kr/ |
| Gost | 없음 (공식 사이트 접속 불가, 예전 DB 값 gostmodel@는 확인 못 해 사용 안 함) | — |
