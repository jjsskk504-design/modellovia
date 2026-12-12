-- 모델의 소속 상태를 현재 / 과거 / 확인 필요로 구분하기 위한 컬럼 추가
-- current: 에이전시 공식 사이트에서 현재 소속으로 확인
-- past: 과거 소속으로 확인
-- unverified: 공식 출처로 확인 전 (기본값)

ALTER TABLE model
    ADD COLUMN IF NOT EXISTS affiliation_status VARCHAR(20) NOT NULL DEFAULT 'unverified' AFTER agency_id,
    ADD COLUMN IF NOT EXISTS affiliation_source VARCHAR(500) NULL AFTER affiliation_status,
    ADD COLUMN IF NOT EXISTS affiliation_checked DATE NULL AFTER affiliation_source;

-- ESteem Fashion 5명, KPLUS 9명: 에이전시 공식 사이트 명단에서 확인 (2026-11-23)
UPDATE model SET affiliation_status = 'current', affiliation_source = name_source, affiliation_checked = '2026-11-23'
WHERE model_id IN (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15);

-- KPLUS Shin Jin: models.com에는 KPLUS(서울)로 나오지만 KPLUS 공식 명단에는 없음
UPDATE model SET affiliation_status = 'unverified', affiliation_source = 'models.com에는 KPLUS 표기, KPLUS 공식 명단에는 없음', affiliation_checked = '2026-11-23'
WHERE model_id = 10;

-- Gost 13명: models.com에 Gost(서울) 표기. Gost 공식 사이트 접속 불가로 공식 확인 전
UPDATE model SET affiliation_status = 'unverified', affiliation_source = CONCAT('models.com에 Gost(서울) 표기, 공식 사이트 미확인: ', COALESCE(profile_url, '')), affiliation_checked = '2026-11-23'
WHERE agency_id = 12;

-- 새로 추가된 5명의 공개 프로필 주소 (비어 있을 때만 채움, 사진 연결 검증용)
UPDATE model SET profile_url = 'https://models.com/models/sora-choi' WHERE model_id = 30 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://models.com/models/hyunji-shin' WHERE model_id = 31 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://models.com/models/heejung-park' WHERE model_id = 32 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://models.com/models/sohyun-jung' WHERE model_id = 33 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://models.com/models/yoonmi-sun' WHERE model_id = 34 AND profile_url IS NULL;
UPDATE model SET affiliation_source = CONCAT('models.com에 Gost(서울) 표기, 공식 사이트 미확인: ', profile_url) WHERE model_id BETWEEN 30 AND 34;
