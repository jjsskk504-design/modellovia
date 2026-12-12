-- 2026-11-26 M Directors 공식 지원 이메일 추가 (기존 데이터 변경 없음)
-- 근거: https://www.mdirectors.com/contact/contact.php — "국내 모델 지원 +82) 70-5056-5933 md_marketing02@modeldirectors.com"
-- (외국인 모델 지원 booking_kr02@ 는 이 플랫폼 대상이 아니라 넣지 않음, '모델 문의' 주소들은 섭외 문의라 제외)
INSERT IGNORE INTO agency_contact (agency_id, contact_email, contact_type, source_url, verification_status, verified_at, is_public, email_apply_enabled, apply_note)
VALUES (11, 'md_marketing02@modeldirectors.com', 'submission', 'https://www.mdirectors.com/contact/contact.php', 'verified', '2026-11-26 00:00:00', 1, 1, 'CONTACT > 국내 모델 지원 담당 이메일');
