-- 2026-11-26 MODEL FIND에서 PDF 지원서를 공식 지원 이메일로 직접 전송
-- 기존 데이터는 지우지 않고 칸·표만 추가한다.

-- 1) 신발 사이즈 (PDF 컴카드용, 입력한 사람만)
ALTER TABLE user_profile
  ADD COLUMN IF NOT EXISTS shoe_size_mm SMALLINT NULL COMMENT '신발 사이즈 (mm)';

-- 2) 에이전시 공식 지원 이메일 관리 (agency_contact 한 줄 = 공식 지원 이메일 하나)
ALTER TABLE agency_contact
  ADD COLUMN IF NOT EXISTS email_apply_enabled TINYINT(1) NOT NULL DEFAULT 1 COMMENT '이메일 지원 가능 여부',
  ADD COLUMN IF NOT EXISTS apply_note VARCHAR(500) NULL COMMENT '이메일 지원 안내 (공식 사이트 문구 요약)',
  ADD COLUMN IF NOT EXISTS subject_format VARCHAR(255) NOT NULL DEFAULT 'Model Application - {name} - {agency}' COMMENT '이메일 제목 형식';

UPDATE agency_contact SET apply_note = 'CONTACT US > CASTING > Fashion 담당 이메일' WHERE agency_id = 2 AND contact_email = 'models@kplusmail.com';
UPDATE agency_contact SET apply_note = 'GET SCOUTED > KOREAN MODEL APPLICATION의 E-MAIL' WHERE agency_id = 8 AND contact_email = 'alkoreanscout1@gmail.com';

-- 1ST MGT: 공식 CONTACT 페이지 "한국인 모델 지원은 jin@1st-mgt.com 으로 이메일 부탁드립니다" (2026-11-26 확인)
-- (해외 모델 지원 주소 mimi@1st-mgt.com 은 이 플랫폼 대상이 아니라 넣지 않음)
INSERT IGNORE INTO agency_contact (agency_id, contact_email, contact_type, source_url, verification_status, verified_at, is_public, email_apply_enabled, apply_note)
VALUES (13, 'jin@1st-mgt.com', 'submission', 'https://www.1st-mgt.kr/contact', 'verified', '2026-11-26 00:00:00', 1, 1, '한국인 모델 지원 전용 이메일 (PLACEMENT INQUIRY · 모델 지원)');

-- 3) 지원 내역: 이메일 전송 결과
ALTER TABLE application
  ADD COLUMN IF NOT EXISTS consent_at DATETIME NULL COMMENT '전송 동의 시각',
  ADD COLUMN IF NOT EXISTS sent_via VARCHAR(20) NULL COMMENT 'email | page',
  ADD COLUMN IF NOT EXISTS pdf_path VARCHAR(500) NULL COMMENT '보낸 PDF (private 폴더, 본인만 열람)',
  ADD COLUMN IF NOT EXISTS pdf_name VARCHAR(255) NULL,
  ADD COLUMN IF NOT EXISTS profile_snapshot TEXT NULL COMMENT '보낸 시점의 프로필 정보 (JSON)',
  ADD COLUMN IF NOT EXISTS message_id VARCHAR(255) NULL,
  ADD COLUMN IF NOT EXISTS send_error VARCHAR(500) NULL,
  ADD COLUMN IF NOT EXISTS send_attempts INT NOT NULL DEFAULT 0;

-- 4) 이메일 전송 기록 (성공·실패 모두)
CREATE TABLE IF NOT EXISTS application_email_log (
  log_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  application_id INT NOT NULL,
  agency_id INT NOT NULL,
  recipient VARCHAR(255) NOT NULL,
  subject VARCHAR(255) NULL,
  pdf_name VARCHAR(255) NULL,
  result VARCHAR(20) NOT NULL COMMENT 'sent | failed',
  server_response VARCHAR(500) NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  KEY application_id (application_id),
  CONSTRAINT fk_maillog_application FOREIGN KEY (application_id) REFERENCES application (application_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
