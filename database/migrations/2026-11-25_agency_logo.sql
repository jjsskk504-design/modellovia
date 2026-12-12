-- 에이전시 카드 로고: 모델 사진과 별도로 에이전시 테이블에서 관리 (2026-11-25)
-- logo_url: 공식 홈페이지 로고 주소 (http…) 또는 static 아래 경로, logo_bg: 카드 배경색(로고가 잘 보이게, 가능하면 공식 사이트 색),
-- logo_source: 로고를 확인한 공식 페이지. 로고를 바꾸려면 이 세 칸만 고치면 됨. NULL이면 기존 기본 카드.
-- 백업: database/backups/model_agency_db_2026-11-25_1435_before_agency_logo.sql
ALTER TABLE agency
  ADD COLUMN logo_url VARCHAR(500) NULL,
  ADD COLUMN logo_bg VARCHAR(20) NULL,
  ADD COLUMN logo_source VARCHAR(500) NULL;

UPDATE agency SET logo_url='https://esteemgroup.com/wp-content/uploads/2022/10/ESteemFashion_NV_20.png', logo_bg='#ffffff', logo_source='https://esteemgroup.com/esteem-fashion/' WHERE agency_id=1;
UPDATE agency SET logo_url='https://www.kplusholdings.com/AppData/images/common/logo_footer.png', logo_bg='#f5f5f5', logo_source='https://www.kplusholdings.com/main/company' WHERE agency_id=2;
UPDATE agency SET logo_url='https://www.platinummgt.co.kr/theme/design/images/common/logo_w.svg', logo_bg='#000000', logo_source='https://www.platinummgt.co.kr/' WHERE agency_id=3;
UPDATE agency SET logo_url='https://static.wixstatic.com/media/d068e0_76e670c8d4784f599c7b8f4b61661b2b~mv2.png', logo_bg='#ffffff', logo_source='https://www.ailecompany.com/' WHERE agency_id=7;
UPDATE agency SET logo_url='https://almodele.com/wp-content/uploads/2026/10/al-models-favicon.webp', logo_bg='#ffffff', logo_source='https://almodele.com/' WHERE agency_id=8;
UPDATE agency SET logo_url='https://assetseoul.com/image/logo-active.svg', logo_bg='#ffffff', logo_source='https://assetseoul.com/' WHERE agency_id=9;
UPDATE agency SET logo_url='https://www.morphmgmt.com/images/logo.svg', logo_bg='#ffffff', logo_source='https://morphmgmt.com/' WHERE agency_id=10;
UPDATE agency SET logo_url='https://www.mdirectors.com/img/main/logo_on.svg', logo_bg='#ffffff', logo_source='https://www.mdirectors.com/' WHERE agency_id=11;
UPDATE agency SET logo_url='http://gostagency.com/img/logo.png', logo_bg='#ffffff', logo_source='http://gostagency.com/' WHERE agency_id=12;
UPDATE agency SET logo_url='https://cdn.sanity.io/images/gvoh9rir/production/a277773c6b9f996ad2c743bee27abdff026b9841-1000x563.png', logo_bg='#000000', logo_source='https://www.1st-mgt.kr/' WHERE agency_id=13;
UPDATE agency SET logo_url='http://www.jsagency.kr/images/logo-js.jpg', logo_bg='#ffffff', logo_source='http://www.jsagency.kr/' WHERE agency_id=14;
UPDATE agency SET logo_url='images/agency_logos/kin.svg', logo_bg='#000000', logo_source='https://www.kinkorea.com/ (헤더 SVG 로고를 그대로 저장)' WHERE agency_id=15;
UPDATE agency SET logo_url='https://cdn.imweb.me/thumbnail/20260324/7bdc2258dc13e.png', logo_bg='#ffffff', logo_source='https://legacyagencylegacy.com/' WHERE agency_id=16;
UPDATE agency SET logo_url='https://www.themodels.co.kr/images/common/logo.png', logo_bg='#000000', logo_source='https://www.themodels.co.kr/' WHERE agency_id=17;
