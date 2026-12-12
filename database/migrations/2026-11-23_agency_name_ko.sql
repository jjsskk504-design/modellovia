-- 에이전시 공식 한국어 명칭. 공식 출처에서 확인된 곳만 채우고 나머지는 NULL (화면에서는 영문 이름 사용)
ALTER TABLE agency
    ADD COLUMN IF NOT EXISTS agency_name_ko VARCHAR(100) NULL AFTER agency_name,
    ADD COLUMN IF NOT EXISTS agency_name_ko_source VARCHAR(500) NULL AFTER agency_name_ko;

-- ESteem Fashion: 공식 사이트 본문의 "에스팀 패션" (https://esteemgroup.com/esteem-fashion/, 2026-11-23 확인)
UPDATE agency SET agency_name_ko = '에스팀 패션', agency_name_ko_source = 'https://esteemgroup.com/esteem-fashion/'
WHERE agency_id = 1 AND agency_name_ko IS NULL;

-- KPLUS: 공식 사이트 회사 소개의 "(주)케이플러스" (https://www.kplusholdings.com/main/company, 2026-11-23 확인)
UPDATE agency SET agency_name_ko = '케이플러스', agency_name_ko_source = 'https://www.kplusholdings.com/main/company'
WHERE agency_id = 2 AND agency_name_ko IS NULL;
