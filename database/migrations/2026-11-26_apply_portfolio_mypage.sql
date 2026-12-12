-- 2026-11-26 에이전시 지원 · 관심 에이전시 · 지원 내역
-- 기존 데이터는 지우거나 바꾸지 않고, 칸과 표를 추가하고 공식 지원 경로만 채운다.
-- 공식 지원 경로는 2026-11-26에 각 에이전시 공식 사이트에서 직접 확인한 것만 넣었다 (출처 URL 함께 저장).
-- 확인하지 못한 곳(Aile Company, A.SSET, Gost, 1ST MGT, LEGACY AGENCY)은 비워 둔다. 주소를 만들어 넣지 않는다.

-- 1) 에이전시 공식 지원 페이지
ALTER TABLE agency
  ADD COLUMN IF NOT EXISTS apply_url VARCHAR(500) NULL COMMENT '공식 모델 지원 페이지',
  ADD COLUMN IF NOT EXISTS apply_source VARCHAR(500) NULL COMMENT '지원 경로를 확인한 공식 페이지',
  ADD COLUMN IF NOT EXISTS apply_checked_at DATE NULL COMMENT '지원 경로 확인 날짜';

UPDATE agency SET apply_url = 'https://esteemgroup.com/apply-carrer/', apply_source = 'https://esteemgroup.com/apply-carrer/', apply_checked_at = '2026-11-26' WHERE agency_id = 1;   -- "아티스트 지원" 상시 지원 양식
UPDATE agency SET apply_url = 'https://www.platinummgt.co.kr/page/?pid=contact', apply_source = 'https://www.platinummgt.co.kr/page/?pid=contact', apply_checked_at = '2026-11-26' WHERE agency_id = 3;   -- "BECOME A MODEL" 양식
UPDATE agency SET apply_url = 'https://almodele.com/get-scouted/korean/', apply_source = 'https://almodele.com/get-scouted/korean/', apply_checked_at = '2026-11-26' WHERE agency_id = 8;   -- "KOREAN MODEL APPLICATION"
UPDATE agency SET apply_url = 'https://morphmgmt.com/get-scouted', apply_source = 'https://morphmgmt.com/', apply_checked_at = '2026-11-26' WHERE agency_id = 10;   -- 홈 "Model Application" 버튼
UPDATE agency SET apply_url = 'https://modeldirectors.com/apply', apply_source = 'https://modeldirectors.com/', apply_checked_at = '2026-11-26' WHERE agency_id = 11;   -- 하단 "Model Inquiry" → /apply
UPDATE agency SET apply_url = 'http://www.jsagency.kr/become/', apply_source = 'http://www.jsagency.kr/', apply_checked_at = '2026-11-26' WHERE agency_id = 14;   -- 메뉴 "BECOME" 지원 양식
UPDATE agency SET apply_url = 'https://www.kinkorea.com/join', apply_source = 'https://www.kinkorea.com/join', apply_checked_at = '2026-11-26' WHERE agency_id = 15;   -- "지원해주세요" 양식
UPDATE agency SET apply_url = 'https://www.themodels.co.kr/', apply_source = 'https://www.themodels.co.kr/', apply_checked_at = '2026-11-26' WHERE agency_id = 17;   -- Online CONTACT 양식의 "모델 지망" 항목

-- 2) 공식 지원 이메일 (기존 agency_contact 표 사용)
INSERT IGNORE INTO agency_contact (agency_id, contact_email, contact_type, source_url, verification_status, verified_at, is_public) VALUES
  (2, 'models@kplusmail.com', 'submission', 'https://www.kplusholdings.com/main/company?action=contact', 'verified', '2026-11-26 00:00:00', 1),   -- CONTACT US > CASTING > Fashion
  (8, 'alkoreanscout1@gmail.com', 'submission', 'https://almodele.com/get-scouted/korean/', 'verified', '2026-11-26 00:00:00', 1);  -- KOREAN MODEL APPLICATION > E-MAIL

-- 3) 지원 내역 (기존 application 표에 칸 추가)
ALTER TABLE application
  ADD COLUMN IF NOT EXISTS channel VARCHAR(20) NULL COMMENT 'email | page',
  ADD COLUMN IF NOT EXISTS apply_url VARCHAR(500) NULL,
  ADD COLUMN IF NOT EXISTS message TEXT NULL COMMENT '지원 메시지',
  ADD COLUMN IF NOT EXISTS portfolio_ids VARCHAR(500) NULL COMMENT '선택한 포트폴리오 id (쉼표)',
  ADD COLUMN IF NOT EXISTS opened_at DATETIME NULL COMMENT '이메일 작성/공식 페이지를 연 시각',
  ADD COLUMN IF NOT EXISTS replied_at DATETIME NULL COMMENT '사용자가 답변 받았다고 기록한 시각',
  ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP;

-- 4) 관심 에이전시
CREATE TABLE IF NOT EXISTS user_saved_agency (
  user_id INT NOT NULL,
  agency_id INT NOT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, agency_id),
  KEY agency_id (agency_id),
  CONSTRAINT fk_saved_user FOREIGN KEY (user_id) REFERENCES user_account (user_id) ON DELETE CASCADE,
  CONSTRAINT fk_saved_agency FOREIGN KEY (agency_id) REFERENCES agency (agency_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
