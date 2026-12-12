-- 모델 성별: 소속 에이전시 공식 사이트의 성별 구분으로 확인된 26명만 입력 (2026-11-25)
-- 저장 값은 사이트 코드 형식(남성/여성). 이름·사진으로 추측하지 않음. gender가 비어 있는 행만 바꿈.
-- 근거
--   ESteem Fashion 여성: https://esteemgroup.com/en/esteem-fashion/?jsf=jet-engine:fashion&meta=artist_sex!is_custom_checkbox:female
--     (공식 필터 '여성' 결과 15명 = DB의 ESteem 15명, '남성' 결과에는 없음)
--   KPLUS WOMEN: https://www.kplusholdings.com/main/management?action=index&view=A  (공식 프로필 view_id 일치)
--   KPLUS MEN:   https://www.kplusholdings.com/main/management?action=index&view=B  (공식 프로필 view_id 일치)
-- Gost 13명: 공식 사이트(gostagency.com) 접속 불가로 확인 못 함 → NULL 유지

UPDATE model SET gender = '여성' WHERE gender IS NULL AND model_id IN (1, 2, 3, 4, 5, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44);
UPDATE model SET gender = '여성' WHERE gender IS NULL AND model_id IN (6, 8, 9, 11, 13, 50);
UPDATE model SET gender = '남성' WHERE gender IS NULL AND model_id IN (7, 12, 14, 15, 51);
