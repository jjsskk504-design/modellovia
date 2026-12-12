-- 2026-11-25 사용자 확인: 새로 등록한 12개 에이전시 모델 사진 사용 허락 받음 ("허락 받음, 모두 표시")
-- 공식 사이트 사진 주소가 기록된 모델만 표시로 바꿈. 주소·출처 등 다른 값은 그대로.
-- 백업: database/backups/model_agency_db_2026-11-25_1349_before_photo_permission_all.sql
UPDATE model SET image_verified = 1 WHERE image_verified = 0 AND profile_image IS NOT NULL AND profile_image <> '';

-- kin: 원본 PNG가 장당 1~7MB라 목록이 매우 느림 → 같은 공식 사진의 Wix 축소본(600x800 JPG, 약 90KB) 주소로 바꿈
UPDATE model SET profile_image = CONCAT(profile_image, '/v1/fill/w_600,h_800,al_t,q_80/', REGEXP_REPLACE(SUBSTRING_INDEX(profile_image, '/', -1), '\.[a-z]+$', '.jpg'))
 WHERE agency_id = 15 AND profile_image LIKE 'https://static.wixstatic.com/media/%' AND profile_image NOT LIKE '%/v1/%';

-- Gost: 공식 카드의 마우스 올림 사진(onImg)에는 키·사이즈 글자가 겹쳐 있어, 같은 카드의 기본 사진(offImg, thumb-..._400x0.jpg)으로 183명 교체 (scripts: 목록 페이지에서 onImg→offImg 짝을 찾아 UPDATE, 183/183 HTTP 200 확인)
