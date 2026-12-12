-- 2026-11-26 에이전시별 지원 경로 안내 (이메일 제출이 안 되는 이유) + 한눈에 보는 관리용 VIEW
-- 기존 데이터는 바꾸지 않고 칸 추가 + 안내 문구만 채운다. 공식 사이트 2차 확인(2026-11-26) 결과 그대로.

ALTER TABLE agency
  ADD COLUMN IF NOT EXISTS apply_route_note VARCHAR(500) NULL COMMENT '지원 경로 안내 (이메일 제출 불가 이유 등)',
  ADD COLUMN IF NOT EXISTS apply_route_note_en VARCHAR(500) NULL;

UPDATE agency SET apply_route_note = '공식 지원 이메일 없음 — 공식 사이트의 ''아티스트 지원'' 상시 지원 양식으로만 받습니다. (esteem_info@ 주소는 일반 문의·개인정보 담당)',
  apply_route_note_en = 'No official application email — the agency accepts applications only through its "Artist application" form. (esteem_info@ is for general inquiries)' WHERE agency_id = 1;
UPDATE agency SET apply_route_note = '공식 지원 이메일 없음 — 공식 사이트 CONTACT의 ''BECOME A MODEL'' 양식으로 지원합니다. (official@ 주소는 모델 섭외 문의, booking@ 주소는 해외 섭외용)',
  apply_route_note_en = 'No official application email — apply through the "BECOME A MODEL" form on the official CONTACT page. (official@ is for booking models, booking@ for international booking)' WHERE agency_id = 3;
UPDATE agency SET apply_route_note = '공식 지원 경로 미확인 — 공식 사이트에 모델 지원 안내가 없습니다. (aile@ 주소는 용도 표시가 없는 회사 연락처)',
  apply_route_note_en = 'No official application route found — the official site has no model application guide. (aile@ is an unlabeled company contact)' WHERE agency_id = 7;
UPDATE agency SET apply_route_note = '공식 지원 경로 미확인 — 공식 사이트에 모델 지원 양식이나 이메일이 없습니다. (info@ 주소는 GENERAL INQUIRY)',
  apply_route_note_en = 'No official application route found — no application form or email on the official site. (info@ is GENERAL INQUIRY)' WHERE agency_id = 9;
UPDATE agency SET apply_route_note = '공식 지원 이메일 없음 — 공식 사이트 ''GET SCOUTED'' 양식(사진 3장 업로드)으로 지원합니다. (morph@ 주소는 일반 연락처)',
  apply_route_note_en = 'No official application email — apply through the "GET SCOUTED" form (3 photo uploads). (morph@ is a general contact)' WHERE agency_id = 10;
UPDATE agency SET apply_route_note = '공식 지원 경로 미확인 — 공식 사이트에 접속되지 않아 확인하지 못했습니다.',
  apply_route_note_en = 'No official application route found — the official site could not be reached.' WHERE agency_id = 12;
UPDATE agency SET apply_route_note = '공식 지원 이메일 없음 — 공식 사이트 ''BECOME'' 지원 양식으로 지원합니다. (admin@ 주소는 일반 연락처)',
  apply_route_note_en = 'No official application email — apply through the "BECOME" form. (admin@ is a general contact)' WHERE agency_id = 14;
UPDATE agency SET apply_route_note = '공식 지원 이메일 없음 — 공식 사이트 ''JOIN'' 지원 양식으로 지원합니다. (info@ 주소는 마케팅·모델 섭외 문의)',
  apply_route_note_en = 'No official application email — apply through the "JOIN" form. (info@ is for marketing / model booking inquiries)' WHERE agency_id = 15;
UPDATE agency SET apply_route_note = '공식 지원 경로 미확인 — 공식 사이트에 모델 지원 안내가 없습니다. (official@ 주소는 CONTACT US 일반 연락처)',
  apply_route_note_en = 'No official application route found — the official site has no model application guide. (official@ is a general CONTACT US address)' WHERE agency_id = 16;
UPDATE agency SET apply_route_note = '공식 지원 이메일 없음 — 공식 사이트 ''Online contact'' 양식에서 문의 유형 ''모델 지망''을 골라 지원합니다. (themodelspd@ 주소는 일반 연락처)',
  apply_route_note_en = 'No official application email — use the "Online contact" form and choose "모델 지망" (model applicant). (themodelspd@ is a general contact)' WHERE agency_id = 17;

-- 관리용: 에이전시별 지원 경로를 한 번에 보기 (SELECT * FROM agency_apply_route;)
CREATE OR REPLACE VIEW agency_apply_route AS
SELECT a.agency_id, a.agency_name,
       CASE WHEN ac.contact_id IS NOT NULL AND ac.email_apply_enabled = 1 AND a.apply_url IS NOT NULL THEN 'email+page'
            WHEN ac.contact_id IS NOT NULL AND ac.email_apply_enabled = 1 THEN 'email'
            WHEN a.apply_url IS NOT NULL THEN 'page'
            ELSE 'none' END AS route,
       ac.contact_email AS apply_email, ac.email_apply_enabled, ac.subject_format, ac.source_url AS email_source,
       a.apply_url, a.apply_source, a.apply_route_note
FROM agency a
LEFT JOIN agency_contact ac ON ac.agency_id = a.agency_id AND ac.contact_type = 'submission'
     AND ac.verification_status = 'verified' AND ac.is_public = 1;
