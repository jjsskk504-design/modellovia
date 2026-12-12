# 모델 이름·프로필 사진 검증 기록

## 이름 확인 (2026-11-23)

DB에 `model_name_ko`, `model_name_en`, `name_source`, `name_verified` 컬럼을 추가하고, 공식 출처에서 확인된 값만 넣었습니다. 기존 `model_name`은 바꾸지 않았습니다. (변경 SQL: `database/migrations/2026-11-23_model_names_photos.sql`, 변경 전 백업: `database/backup_model_2026-11-23.json`)

- **ESteem Fashion 5명:** 에이전시 공식 프로필 페이지의 한글·영문 이름으로 확인 (송경아 Song Kyung A, 지현정 Ji Hyun Jung, 박슬기 Park Seul Ki, 진정선 Jin Jung Sun, 박서희 Park Seo Hee)
- **KPLUS 9명:** 공식 사이트 한글·영문 이름과 신장으로 교차 확인 (장한나, 전영훈, 성예진, 서윤, 김혜아, 유고, 손지민, 정준우, 이동규)
  - Yugo Takano는 공식 사이트에 "유고 / YUGO"로만 올라 있어 한글 이름을 "유고"로 넣었습니다.
  - Yun Seo는 공식 사이트에 "서윤 / SEO, YUN"(성이 서)으로 올라 있습니다.
  - 정준우는 공식 신장 187cm, 성예진은 175cm로 DB 값과 1cm 다릅니다. DB의 신장 값은 바꾸지 않았습니다.
- **KPLUS Shin Jin:** 공식 사이트 명단에서 찾지 못해 한글 이름 미확인
- **Gost 14명:** 공식 사이트(gostagency.com)가 접속되지 않아 미확인. Ungho Go는 사용자가 알려 준 "고웅호"를 넣었지만 공식 출처 확인 전이라 `name_verified = 0`

한글 이름이 확인되지 않은 모델은 한국어 화면에서 영문 이름과 "한글명 확인 필요" 표시가 함께 나옵니다.

## 명단 변경과 소속 상태 (2026-11-23)

- 사용자가 HeidiSQL에서 Gost 모델 6명(Tenny Suh, Ahjoon Lee, Minki Kwon, Minyoung Jang, Junsu Kim, So Jin Ho)을 삭제하고 5명(최소라, 신현지, 박희정, 정소현, 선윤미)을 추가함. 현재 총 28명.
- Gost 8명의 한글 이름과 신규 5명은 사용자가 직접 입력한 값입니다.
- `affiliation_status` 컬럼으로 소속을 구분합니다. (변경 SQL: `database/migrations/2026-11-23_model_affiliation.sql`)
  - **current (14명):** 에이전시 공식 사이트에서 현재 소속으로 확인한 ESteem 5명, KPLUS 9명
  - **unverified (14명):** Gost 13명은 models.com에 Gost(서울)로 표기되어 있지만 Gost 공식 사이트가 열리지 않아 공식 확인 전. KPLUS Shin Jin은 models.com에는 KPLUS로 나오지만 KPLUS 공식 명단에는 없음.
  - **past:** 아직 없음
- 신규 5명의 `profile_url`에 models.com 프로필 주소를 넣었습니다. 사진은 아래 기준과 같이 사용 허락이 없어 연결하지 않았습니다.

## 명단 변경 2차와 공식 명단 대조 (2026-11-23)

- 사용자가 HeidiSQL에서 ESteem 10명 추가, KPLUS Shin Jin 삭제, KPLUS 2명(권은지, 김현준) 추가. 현재 총 39명 (ESteem 15, KPLUS 11, Gost 13).
- ESteem 신규 10명(요요, 안나킴, 안아름, 한경현, 황기쁨, 오송화, 우와, 샤넬김, 히나, 마유카): ESteem 공식 아티스트 페이지의 한글·영문 이름과 모두 일치. 현재 소속으로 표시하고 비어 있던 `profile_url`, `height`를 공식 값으로 채움.
- KPLUS 신규 2명(권은지 KWON, EUN JI 174cm / 김현준 KIM, HYUN JUNE 188cm): KPLUS 공식 명단에서 확인. 현재 소속으로 표시.
- 기존 ESteem 5명과 KPLUS 3명(서윤, 김혜아, 이동규)의 비어 있던 신장도 공식 값으로 채움. 이미 값이 있던 신장은 바꾸지 않음.
- Gost 13명은 공식 사이트가 열리지 않아 계속 소속 확인 필요.
- 변경 SQL: `database/migrations/2026-11-23_new_models_verified.sql`, 변경 전 백업: `database/backup_model_before_new_models_2026-11-23.json`

# 프로필 사진 검증 기록

- 확인한 날: 2026-11-23
- 결과: 29명 모두 **사진 연결 보류**. DB의 `profile_image`는 비워 두었고, 사진 파일은 하나도 받지 않았습니다.
- 화면에는 모델 이름 머리글자로 만든 기본 플레이스홀더가 표시됩니다.

## 출처별 사용 권한 확인

| 출처 | 확인 내용 | 판단 |
|---|---|---|
| models.com (Gost, KPLUS 모델 24명) | 프로필 사진마다 사진작가 이름이 표시됨. 사이트에서 이용약관이나 재사용 허락을 찾지 못함 (법률 링크는 개인정보 처리방침만 있음). | 권한 없음 |
| KPLUS 공식 사이트 (kplusholdings.com) | 하단에 "All rights Reserved" 표기만 있고 재사용 허락 없음 | 권한 없음 |
| Gost 공식 사이트 (gostagency.com) | 확인 시점에 접속 거부로 내용을 볼 수 없음 | 확인 불가 |
| ESteem 공식 사이트 (esteemgroup.com) | "Copyright © ESteem.co.Ltd. All Rights Reserved." 표기만 있고 재사용 허락 없음 | 권한 없음 |

사진의 저작권은 사진작가와 에이전시에 있으므로, 해당 에이전시의 서면 허락을 받기 전에는 저장하거나 다시 게시하지 않습니다.
인물 일치 여부 확인은 사진을 쓰지 않기로 해서 진행하지 않았습니다.

## 모델별 상태

| ID | 모델 | 에이전시 | 공식 출처 (DB의 profile_url) | 사진 |
|---|---|---|---|---|
| 1 | 송경아 | ESteem Fashion | 에이전시 메인 페이지 (개별 프로필 링크 없음) | 보류 |
| 2 | 지현정 | ESteem Fashion | 에이전시 메인 페이지 (개별 프로필 링크 없음) | 보류 |
| 3 | 박슬기 | ESteem Fashion | 에이전시 메인 페이지 (개별 프로필 링크 없음) | 보류 |
| 4 | 진정선 | ESteem Fashion | 에이전시 메인 페이지 (개별 프로필 링크 없음) | 보류 |
| 5 | 박서희 | ESteem Fashion | 에이전시 메인 페이지 (개별 프로필 링크 없음) | 보류 |
| 6 | Hanna Jang | KPLUS | https://models.com/models/hanna-jang | 보류 |
| 7 | Younghoon Jeon | KPLUS | https://models.com/models/young-hoon-jeon | 보류 |
| 8 | Yejin Sung | KPLUS | https://models.com/models/yejin-sung | 보류 |
| 9 | Yun Seo | KPLUS | https://models.com/models/yun-seo | 보류 |
| 10 | Shin Jin | KPLUS | https://models.com/models/shin-jin | 보류 |
| 11 | Hyeah Kim | KPLUS | https://models.com/models/hyeah-kim | 보류 |
| 12 | Yugo Takano | KPLUS | https://models.com/models/yugo-takano | 보류 |
| 13 | Jimin Son | KPLUS | https://models.com/models/jimin-son | 보류 |
| 14 | Junwoo Jung | KPLUS | https://models.com/models/junwoo-jung | 보류 |
| 15 | DongGyu Lee | KPLUS | https://models.com/models/lee-donggyu | 보류 |
| 16 | Xu Meen | Gost | https://models.com/models/xu-meen | 보류 |
| 17 | Hoyong Kim | Gost | https://models.com/models/hoyong-kim | 보류 |
| 18 | Taemin Park | Gost | https://models.com/models/taemin-park | 보류 |
| 19 | Hamin Yu | Gost | https://models.com/models/hamin-yu | 보류 |
| 20 | Tenny Suh | Gost | https://models.com/models/tenny-suh | 보류 |
| 21 | Ahjoon Lee | Gost | https://models.com/models/ahjoon-lee | 보류 |
| 22 | Minki Kwon | Gost | https://models.com/models/minki-kwon | 보류 |
| 23 | Bomi Youn | Gost | https://models.com/models/youn-bomi | 보류 |
| 24 | Yongsoo Jeong | Gost | https://models.com/models/yong-soo-jeong | 보류 |
| 25 | Minyoung Jang | Gost | https://models.com/models/minyoung-jang | 보류 |
| 26 | Ungho Go | Gost | https://models.com/models/ungho-go | 보류 |
| 27 | Sanggun Lee | Gost | https://models.com/models/sanggun-lee | 보류 |
| 28 | Junsu Kim | Gost | https://models.com/models/junsu-kim | 보류 |
| 29 | So Jin Ho | Gost | https://models.com/models/so-jin-ho | 보류 |

## 허락을 받은 뒤 연결하는 방법

1. 사진을 `static/uploads/models/model_<ID>.jpg`로 저장합니다.
2. DB에서 해당 모델만 연결합니다. 예: `UPDATE model SET profile_image = 'uploads/models/model_6.jpg' WHERE model_id = 6;`
3. 이 문서의 해당 줄에 허락받은 날짜, 허락한 곳, 사진 출처 URL을 적습니다.

## 2026-11-24 런웨이 카드 사진 (fashion_event)

- 사용 허락: 사용자가 "다 허락했어, 써도 된대"라고 확인 (2026-11-24). 허락 문서는 이 프로젝트에 없음.
- 사진 출처: 브랜드(또는 행사 주최) 공식 YouTube 채널에 올라온 해당 시즌 쇼 영상의 대표 이미지 (i.ytimg.com). 파일은 저장하지 않고 주소로 표시.
- 고른 기준: 채널이 브랜드·주최 공식 채널이고, 영상 제목의 시즌·연도가 쇼와 맞는 것만. 팬·매체 채널(FF Channel, Fashion Feed 등) 영상은 제외.
- 적용: 런웨이 79건 중 42건. 37건은 공식 영상을 찾지 못해 사진 없음. 캠페인·화보에는 사진 없음.
- 참고: Chanel 리프라이즈 쇼(서울·시드니·싱가포르)는 원래 쇼 영상의 이미지를 사용.
- 목록: database/migrations/2026-11-24_runway_photos.sql

### 2차 (같은 날)

- 남은 37건 중 29건 추가. 브랜드 공식 채널 영상이 없으면 그 쇼 영상을 올린 런웨이 영상 채널(FF Channel, Fashion Channel, Fashion Feed 등)의 대표 이미지를 사용하고 `image_official = 0`으로 표시. 카드에는 "사진: {채널} YouTube 런웨이 영상"으로 출처 표기.
- 시즌이 맞는 영상을 못 찾은 8건은 사진 없음: PDF S/S 27, Avon Anglers S/S 27, Private Policy S/S 25, Parsons MFA Spring 2025, Earthling S/S 25, Huishan Zhang F/W 24, KWK by Kay Kwok F/W 23, Fabiana Filippi S/S 23.
- Kartik Research S/S 25(개인 채널 업로드)는 쇼 영상인지 확신이 낮음.
- 목록: database/migrations/2026-11-24_runway_photos_2.sql

## 2026-11-24 캠페인·화보 사진

- 사용 허락: 사용자가 확인 (같은 날).
- 출처: 각 작업의 models.com 작업 페이지(`source_url`)에 공개된 첫 번째 이미지(i.mdel.net, 800px). 파일은 저장하지 않고 주소로 표시.
- 카드 표기: "사진: {매체·브랜드} / {사진가} · models.com", 누르면 models.com 작업 페이지로 이동.
- 목록: database/migrations/2026-11-24_work_photos.sql
- models.com이 요청 제한(429)을 걸어 화보 32건·캠페인 2건은 아직 사진 없음. 캠페인 7건(COS, Zara, Theory, Dolce&Gabbana, Burberry, Moncler, Hermès)은 브랜드 공식 YouTube 캠페인 영상 대표 이미지로 대신 채움.
- 같은 날 제한이 풀린 뒤 `database/fetch_work_photos.py`로 남은 34건(화보 32, 캠페인 2)을 models.com 작업 페이지 사진으로 채움. 캠페인 18/18, 화보 81/81 완료.

## 2026-11-24 남은 런웨이 8건 재조사

- models.com 런웨이 작업 페이지는 로그인해야 사진이 보여서 사용 불가.
- Vogue Runway 해당 시즌 쇼 페이지의 대표 사진으로 3건 추가 (쇼 날짜·시즌 일치 확인, 카드 표기 "사진: Vogue Runway"):
  - Huishan Zhang F/W 24 (2024-02-16) → vogue.com/fashion-shows/fall-2024-ready-to-wear/huishan-zhang
  - Private Policy S/S 25 (2024-09-11) → vogue.com/fashion-shows/spring-2025-ready-to-wear/private-policy
  - Parsons MFA Spring 2025 (2024-09-09) → vogue.com/fashion-shows/spring-2025-ready-to-wear/parsons-mfa
- 확보 못 한 5건과 이유:
  - Fabiana Filippi S/S 23 Presentation (2022-09): Vogue Runway에 해당 시즌 없음, YouTube에는 다른 시즌(SS24, SS26, FW26)만 있음.
  - Earthling S/S 25 Men's Presentation (2024-09-06): Vogue Runway·YouTube에 해당 쇼 자료 없음 (같은 이름의 음악·여행 채널만 검색됨).
  - KWK by Kay Kwok F/W 23 (2023-02-17): Vogue Runway에 없음, YouTube에는 SS24 쇼와 시즌 표기가 없는 "Chapter" 영상만 있어 시즌 확인 불가.
  - PDF S/S 27 (2026-09-12): 찾은 영상은 2026년 6월 밀라노 발표라 날짜가 맞지 않음.
  - Avon Anglers S/S 27 Men's Presentation (2026-09-10): Vogue Runway·YouTube에 자료 없음.
- 목록: database/migrations/2026-11-24_runway_photos_3.sql

## 2026-11-24 남은 런웨이 5건 재조사 (완료)

- 패션 매체 기사·사진 갤러리에서 해당 쇼·시즌 사진을 찾아 5건 추가. 사진을 열어 내용 확인, 다른 작업 사진은 전후 비교로 변경 없음 확인.
  - KWK by Kay Kwok F/W 23 → Hypebae LFW FW23 컬렉션 기사 (기사 설명의 크롬 장식 룩과 일치)
  - Fabiana Filippi S/S 23 → Design Scene "MFW: FABIANA FILIPPI Spring Summer 2023 Collection"
  - Earthling S/S 25 → VRAI Magazine New York Men's Day Part I, 대체 텍스트 "Earthling VIP at New York Men's Day NYMD" 사진 (2024-09-06)
  - PDF S/S 27 → Fashion Network 갤러리 "Spring-Summer 2027 New York"
  - Avon Anglers S/S 27 → Fashion Network 갤러리 "Menswear Spring-Summer 2027 New York"
- 결과: 런웨이 79/79, 캠페인 18/18, 화보 81/81.
- 목록: database/migrations/2026-11-24_runway_photos_4.sql

## 2026-11-25 모델 프로필 사진 26명 등록

- 사용 허락: 사용자가 에이전시 허락을 받았다고 확인 (2026-11-25). 허락 문서는 이 프로젝트에 없음.
- 대상: ESteem Fashion 15명, KPLUS 11명. 각 모델의 소속 에이전시 공식 프로필 페이지 본문 대표 사진 (og:image는 에이전시 로고라 제외).
- 저장 방식: 파일을 내려받지 않고 공식 사이트 원본 주소를 `profile_image`에, 공식 프로필 페이지를 `profile_image_source`에 저장, `image_verified = 1`.
- 검증: 26개 모두 서로 다른 주소, HTTP 200·이미지 형식 확인, 브라우저에서 목록·에이전시·상세 화면 로딩 실패 0.
- Gost 13명: 공식 사이트 접속 불가로 사진 없음 (기본 이미지).
- 목록: database/model_photo_candidates.md, 적용 SQL: database/migrations/2026-11-25_model_profile_photos.sql

## 2026-11-25 14개 에이전시 명단 확대 — 사진 주소만 기록 (표시 안 함)
- 새로 등록한 2,194명과 Gost 기존 13명의 사진은 소속 에이전시 공식 페이지의 원본 주소만 `profile_image`에, 출처를 `profile_image_source`에 저장하고 `image_verified = 0`. 사용 권한이 확인되지 않았으므로 사이트에는 기본 이미지가 보임.
- 사진 주소 저장 안 한 곳: Morph MGMT(임시 서명 주소), Aile Company(모델과 짝지음 불확실), 1ST MGT 1명(공식 데이터에 사진 없음).
- 에이전시별 출처: database/agency_roster_sources.md
- 표시하려면 에이전시 허락 후 해당 행의 `image_verified = 1`.

## 2026-11-25 12개 에이전시 사진 표시 (사용자 허락 확인)
- 사용자 확인: "허락 받음, 모두 표시". 사진 주소가 있는 2,059명 `image_verified = 1` (바뀐 열은 image_verified뿐, 행 수 2,233 그대로).
- kin 96명: 원본 PNG(1~7MB)가 너무 커서 같은 공식 사진의 Wix 축소본(600x800 JPG, 약 90KB) 주소로 바꿈. 96/96 HTTP 200.
- Gost 183명: 마우스 올림 사진에 키·사이즈 글자가 겹쳐 있어 같은 카드의 기본 사진(thumb 400px)으로 바꿈. 183/183 HTTP 200.
- 사진 없음(기본 이미지): Morph MGMT 123, Aile Company 24, 1ST MGT 1.
- SQL·근거: database/migrations/2026-11-25_model_photos_permission_all.sql, 백업: database/backups/model_agency_db_2026-11-25_1349_before_photo_permission_all.sql
