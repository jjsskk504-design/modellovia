-- 2026-11-26 일반 문의 이메일 (공식 모델 지원 이메일이 없는 에이전시에 '컴카드 이메일 보내기')
-- 공식 사이트에 공개된 주소만, 확인한 페이지(source_url)와 함께. 기존 데이터는 바꾸지 않고 행·칸만 추가.
-- contact_type: 'submission' = 공식 모델 지원 이메일, 'general' = 일반 문의 이메일 (지원 전용 아님)
-- 제외: Gost (공식 사이트 접속 불가로 확인 못 함), 지원 이메일이 이미 있는 KPLUS·AL Models·M Directors·1ST MGT

ALTER TABLE agency_contact MODIFY subject_format VARCHAR(255) NOT NULL DEFAULT 'Model Application - {name} - {agency}';

INSERT IGNORE INTO agency_contact (agency_id, contact_email, contact_type, source_url, verification_status, verified_at, is_public, email_apply_enabled, apply_note, subject_format) VALUES
  (1,  'esteem_info@esteemgroup.com',      'general', 'https://esteemgroup.com/en/contact/',            'verified', '2026-11-26 00:00:00', 1, 1, 'Contact Us 일반 문의 이메일', 'Model Comp Card - {name} - {agency}'),
  (3,  'official@platinummgt.co.kr',       'general', 'https://www.platinummgt.co.kr/page/?pid=contact', 'verified', '2026-11-26 00:00:00', 1, 1, 'DIRECT CONTACT (DOMESTIC) 문의 이메일', 'Model Comp Card - {name} - {agency}'),
  (7,  'aile@ailecompany.com',             'general', 'https://www.ailecompany.com/contact',             'verified', '2026-11-26 00:00:00', 1, 1, 'Contact 페이지 회사 이메일', 'Model Comp Card - {name} - {agency}'),
  (9,  'info@assetseoul.com',              'general', 'https://assetseoul.com/',                         'verified', '2026-11-26 00:00:00', 1, 1, 'GENERAL INQUIRY 이메일', 'Model Comp Card - {name} - {agency}'),
  (10, 'morph@morphmgmt.com',              'general', 'https://www.morphmgmt.com/contact',               'verified', '2026-11-26 00:00:00', 1, 1, 'CONTACT 페이지 이메일', 'Model Comp Card - {name} - {agency}'),
  (14, 'admin@jsagency.kr',                'general', 'http://www.jsagency.kr/contact/',                 'verified', '2026-11-26 00:00:00', 1, 1, 'CONTACT 페이지 이메일', 'Model Comp Card - {name} - {agency}'),
  (15, 'info@kinkorea.com',                'general', 'https://www.kinkorea.com/contact',                'verified', '2026-11-26 00:00:00', 1, 1, 'kin Marketing · 모델 문의 이메일', 'Model Comp Card - {name} - {agency}'),
  (16, 'official@legacyagencylegacy.com',  'general', 'https://legacyagencylegacy.com/ABOUT',            'verified', '2026-11-26 00:00:00', 1, 1, 'CONTACT US 이메일', 'Model Comp Card - {name} - {agency}'),
  (17, 'themodelspd@naver.com',            'general', 'https://www.themodels.co.kr/',                    'verified', '2026-11-26 00:00:00', 1, 1, '홈페이지 하단 Online CONTACT 이메일', 'Model Comp Card - {name} - {agency}');

-- 어느 종류의 이메일로 보냈는지 기록
ALTER TABLE application_email_log
  ADD COLUMN IF NOT EXISTS recipient_kind VARCHAR(20) NULL COMMENT 'submission(공식 지원 이메일) | general(일반 문의 이메일)';

-- 관리용 VIEW: 공식 지원 이메일 우선, 없으면 일반 문의 이메일
CREATE OR REPLACE VIEW agency_apply_route AS
SELECT a.agency_id, a.agency_name,
       CASE WHEN sub.contact_id IS NOT NULL AND a.apply_url IS NOT NULL THEN 'email+page'
            WHEN sub.contact_id IS NOT NULL THEN 'email'
            WHEN gen.contact_id IS NOT NULL AND a.apply_url IS NOT NULL THEN 'general_email+page'
            WHEN gen.contact_id IS NOT NULL THEN 'general_email'
            WHEN a.apply_url IS NOT NULL THEN 'page'
            ELSE 'none' END AS route,
       sub.contact_email AS apply_email, sub.source_url AS email_source,
       gen.contact_email AS general_email, gen.source_url AS general_email_source,
       a.apply_url, a.apply_source, a.apply_route_note
FROM agency a
LEFT JOIN agency_contact sub ON sub.agency_id = a.agency_id AND sub.contact_type = 'submission'
     AND sub.verification_status = 'verified' AND sub.is_public = 1 AND sub.email_apply_enabled = 1
LEFT JOIN agency_contact gen ON gen.agency_id = a.agency_id AND gen.contact_type = 'general'
     AND gen.verification_status = 'verified' AND gen.is_public = 1 AND gen.email_apply_enabled = 1;
