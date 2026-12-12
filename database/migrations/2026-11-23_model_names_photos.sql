-- 모델 이름 다국어와 프로필 사진 검증 정보를 위한 컬럼 추가
-- 기존 컬럼과 데이터는 바꾸지 않고, 비어 있는 새 컬럼만 추가한 뒤 확인된 값만 채운다.

ALTER TABLE model
    ADD COLUMN IF NOT EXISTS model_name_ko VARCHAR(100) NULL AFTER model_name,
    ADD COLUMN IF NOT EXISTS model_name_en VARCHAR(100) NULL AFTER model_name_ko,
    ADD COLUMN IF NOT EXISTS name_source VARCHAR(500) NULL AFTER model_name_en,
    ADD COLUMN IF NOT EXISTS name_verified TINYINT(1) NOT NULL DEFAULT 0 AFTER name_source,
    ADD COLUMN IF NOT EXISTS profile_image_source VARCHAR(500) NULL AFTER profile_image,
    ADD COLUMN IF NOT EXISTS image_verified TINYINT(1) NOT NULL DEFAULT 0 AFTER profile_image_source;

-- ESteem Fashion: 에이전시 공식 프로필에서 한글·영문 이름 확인 (2026-11-23)
UPDATE model SET model_name_ko = '송경아', model_name_en = 'Song Kyung A', name_verified = 1, name_source = 'https://esteemgroup.com/en/artists/song-kyung-a/' WHERE model_id = 1;
UPDATE model SET model_name_ko = '지현정', model_name_en = 'Ji Hyun Jung', name_verified = 1, name_source = 'https://esteemgroup.com/en/artists/ji-hyun-jung/' WHERE model_id = 2;
UPDATE model SET model_name_ko = '박슬기', model_name_en = 'Park Seul Ki', name_verified = 1, name_source = 'https://esteemgroup.com/en/artists/parkseulki/' WHERE model_id = 3;
UPDATE model SET model_name_ko = '진정선', model_name_en = 'Jin Jung Sun', name_verified = 1, name_source = 'https://esteemgroup.com/en/artists/jin-jung-sun/' WHERE model_id = 4;
UPDATE model SET model_name_ko = '박서희', model_name_en = 'Park Seo Hee', name_verified = 1, name_source = 'https://esteemgroup.com/en/artists/parkseohee/' WHERE model_id = 5;

-- KPLUS: 에이전시 공식 사이트의 한글·영문 이름과 신장으로 교차 확인 (2026-11-23)
UPDATE model SET model_name_en = model_name WHERE agency_id IN (2, 12) AND model_name_en IS NULL;
UPDATE model SET model_name_ko = '장한나', name_verified = 1, name_source = 'https://www.kplusholdings.com/main/management?action=detail&view_id=2AC929F2A7C2CB6B4DA55781B3B0468812E499DB960866298D17846706F2674D&art_tp=F2B97C2F61B759D876638ABF132DBB7A' WHERE model_id = 6;
UPDATE model SET model_name_ko = '전영훈', name_verified = 1, name_source = 'https://www.kplusholdings.com/main/management?action=detail&view_id=D7A661CFB0132A5193EBB5C340E8EE3153C8CF2E87F20E55B37805269610725C&art_tp=F2B97C2F61B759D876638ABF132DBB7A' WHERE model_id = 7;
UPDATE model SET model_name_ko = '성예진', name_verified = 1, name_source = 'https://www.kplusholdings.com/main/management?action=detail&view_id=1DB1F5B1A1C2350425F976093E8C4B64D26875511789CB80F17E71FB7B592E3B&art_tp=F2B97C2F61B759D876638ABF132DBB7A' WHERE model_id = 8;
UPDATE model SET model_name_ko = '서윤', name_verified = 1, name_source = 'https://www.kplusholdings.com/main/management?action=detail&view_id=9C9AF2DD1BF74702888602D1D5365193C5A8C8FF6E625390E3C9DE349F16AC04&art_tp=F2B97C2F61B759D876638ABF132DBB7A' WHERE model_id = 9;
UPDATE model SET model_name_ko = '김혜아', name_verified = 1, name_source = 'https://www.kplusholdings.com/main/management?action=detail&view_id=BEFD486C1A2C67C84D0D6AA1249A92DA32642DA24E7E465E6CDB297BA788C517&art_tp=F2B97C2F61B759D876638ABF132DBB7A' WHERE model_id = 11;
UPDATE model SET model_name_ko = '유고', name_verified = 1, name_source = 'https://www.kplusholdings.com/main/management?action=detail&view_id=48F5A812BE4F013179595F3ACB80B9A0FA272BAB0AACD15E46C4AF92E6A2BECE&art_tp=F2B97C2F61B759D876638ABF132DBB7A' WHERE model_id = 12;
UPDATE model SET model_name_ko = '손지민', name_verified = 1, name_source = 'https://www.kplusholdings.com/main/management?action=detail&view_id=9C9AF2DD1BF74702888602D1D5365193EE5886EFE6B79602184F3F787C74ADC7&art_tp=F2B97C2F61B759D876638ABF132DBB7A' WHERE model_id = 13;
UPDATE model SET model_name_ko = '정준우', name_verified = 1, name_source = 'https://www.kplusholdings.com/main/management?action=detail&view_id=DE653E0E464D715A8A8144A6389ED15005E5EB98FD2DF7C31D4423B42DB0E7F2&art_tp=F2B97C2F61B759D876638ABF132DBB7A' WHERE model_id = 14;
UPDATE model SET model_name_ko = '이동규', name_verified = 1, name_source = 'https://www.kplusholdings.com/main/management?action=detail&view_id=AEB23FC8F47EAB91EB344A3FF17DC0F1F5DD17C344CCACDC7F5E559F65340528&art_tp=F2B97C2F61B759D876638ABF132DBB7A' WHERE model_id = 15;

-- Gost: 공식 사이트 접속 불가로 한글 이름 미확인. 고웅호는 사용자가 알려 준 이름이라 확인 필요로 둔다.
UPDATE model SET model_name_ko = '고웅호', name_verified = 0, name_source = '사용자 제공 (공식 출처 미확인)' WHERE model_id = 26;
