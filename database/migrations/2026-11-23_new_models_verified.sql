-- 2026-11-23 사용자가 HeidiSQL에서 추가한 모델을 에이전시 공식 사이트와 대조한 결과
-- 이미 값이 있는 칸은 바꾸지 않고, 비어 있는 칸(profile_url, height)만 공식 사이트 값으로 채운다.

-- ESteem Fashion 신규 10명: 공식 사이트 아티스트 페이지에서 한글·영문 이름과 신장 확인
UPDATE model SET profile_url = 'https://esteemgroup.com/en/artists/yoyo/' WHERE model_id = 35 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://esteemgroup.com/en/artists/%ec%95%88%eb%82%98/' WHERE model_id = 36 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://esteemgroup.com/en/artists/ahnahreum/' WHERE model_id = 37 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://esteemgroup.com/en/artists/han-kyung-hyun/' WHERE model_id = 38 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://esteemgroup.com/en/artists/hwang-gi-bbeum/' WHERE model_id = 39 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://esteemgroup.com/en/artists/ohsonghwa/' WHERE model_id = 40 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://esteemgroup.com/en/artists/uwa/' WHERE model_id = 41 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://esteemgroup.com/en/artists/chanelkim/' WHERE model_id = 42 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://esteemgroup.com/en/artists/hina/' WHERE model_id = 43 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://esteemgroup.com/en/artists/mayuka/' WHERE model_id = 44 AND profile_url IS NULL;

UPDATE model SET affiliation_status = 'current', affiliation_source = profile_url, affiliation_checked = '2026-11-23'
WHERE model_id BETWEEN 35 AND 44;

-- ESteem 15명 신장 (공식 사이트 값, 비어 있을 때만)
UPDATE model SET height = 179 WHERE model_id = 1 AND height IS NULL;
UPDATE model SET height = 176 WHERE model_id = 2 AND height IS NULL;
UPDATE model SET height = 178 WHERE model_id = 3 AND height IS NULL;
UPDATE model SET height = 176 WHERE model_id = 4 AND height IS NULL;
UPDATE model SET height = 175 WHERE model_id = 5 AND height IS NULL;
UPDATE model SET height = 170 WHERE model_id = 35 AND height IS NULL;
UPDATE model SET height = 170 WHERE model_id = 36 AND height IS NULL;
UPDATE model SET height = 175 WHERE model_id = 37 AND height IS NULL;
UPDATE model SET height = 171 WHERE model_id = 38 AND height IS NULL;
UPDATE model SET height = 175 WHERE model_id = 39 AND height IS NULL;
UPDATE model SET height = 178 WHERE model_id = 40 AND height IS NULL;
UPDATE model SET height = 160 WHERE model_id = 41 AND height IS NULL;
UPDATE model SET height = 178 WHERE model_id = 42 AND height IS NULL;
UPDATE model SET height = 170 WHERE model_id = 43 AND height IS NULL;
UPDATE model SET height = 170 WHERE model_id = 44 AND height IS NULL;

-- KPLUS 신규 2명: 공식 사이트 명단에서 한글·영문 이름과 신장 확인
UPDATE model SET profile_url = 'https://www.kplusholdings.com/main/management?action=detail&view_id=E7137DB0509840D8F552E9F3AF78DFEBF1018085C04BE0FD47E5A5484BF185A0&art_tp=F2B97C2F61B759D876638ABF132DBB7A' WHERE model_id = 50 AND profile_url IS NULL;
UPDATE model SET profile_url = 'https://www.kplusholdings.com/main/management?action=detail&view_id=199979CA87CA950D0A78EF177501E018BFDBC96386F02EA29890FE41D8066C1F&art_tp=F2B97C2F61B759D876638ABF132DBB7A' WHERE model_id = 51 AND profile_url IS NULL;
UPDATE model SET affiliation_status = 'current', affiliation_source = profile_url, affiliation_checked = '2026-11-23' WHERE model_id IN (50, 51);
UPDATE model SET height = 174 WHERE model_id = 50 AND height IS NULL;
UPDATE model SET height = 188 WHERE model_id = 51 AND height IS NULL;

-- KPLUS 기존 모델 중 신장이 비어 있던 3명 (공식 사이트 값)
UPDATE model SET height = 176 WHERE model_id = 9 AND height IS NULL;
UPDATE model SET height = 179 WHERE model_id = 11 AND height IS NULL;
UPDATE model SET height = 185 WHERE model_id = 15 AND height IS NULL;
