-- 글로벌 패션쇼 자동 수집 1단계: 칸·표 추가만 함 (기존 행의 값은 바꾸지 않음).
-- 새 칸은 모두 NULL로 시작. 기존 178건(런웨이 79·캠페인 18·화보 81)은 NULL이면 "기존 수동 데이터"로 취급.
-- 여러 번 실행해도 안전 (IF NOT EXISTS).

-- 1) fashion_event: 일정·시간대·사진 상태·중복 방지
ALTER TABLE fashion_event
  ADD COLUMN IF NOT EXISTS event_status VARCHAR(20) NULL COMMENT 'scheduled / completed / cancelled. NULL = 기존 데이터(종료된 작업)',
  ADD COLUMN IF NOT EXISTS show_type VARCHAR(40) NULL COMMENT 'womenswear / menswear / couture / co-ed / presentation 등',
  ADD COLUMN IF NOT EXISTS start_local DATETIME NULL COMMENT '현지 개최 시각',
  ADD COLUMN IF NOT EXISTS local_timezone VARCHAR(50) NULL COMMENT '예: Europe/Paris',
  ADD COLUMN IF NOT EXISTS start_kst DATETIME NULL COMMENT '한국 시간 (Asia/Seoul)',
  ADD COLUMN IF NOT EXISTS video_url VARCHAR(500) NULL,
  ADD COLUMN IF NOT EXISTS image_status VARCHAR(20) NULL COMMENT 'none / pending_review / approved / rejected. NULL = 기존 데이터(image_verified 기준)',
  ADD COLUMN IF NOT EXISTS image_rights VARCHAR(300) NULL COMMENT '저작권·사용 조건 메모',
  ADD COLUMN IF NOT EXISTS photo_attempts INT NULL COMMENT '사진 자동 검색 시도 횟수',
  ADD COLUMN IF NOT EXISTS photo_retry_at DATETIME NULL COMMENT '다음 사진 재검색 시각',
  ADD COLUMN IF NOT EXISTS dedupe_key VARCHAR(255) NULL COMMENT '브랜드|시즌|연도|쇼 종류 (자동 수집분만 채움)',
  ADD COLUMN IF NOT EXISTS collected_by VARCHAR(40) NULL COMMENT '수집 출처 키. NULL = 수동 입력',
  ADD COLUMN IF NOT EXISTS last_seen_at DATETIME NULL COMMENT '수집기가 마지막으로 확인한 시각',
  ADD COLUMN IF NOT EXISTS updated_at DATETIME NULL COMMENT '수집기가 마지막으로 바꾼 시각';

-- NULL은 여러 개 허용되므로 기존 행과 충돌하지 않음
CREATE UNIQUE INDEX IF NOT EXISTS uq_event_dedupe ON fashion_event (dedupe_key);
CREATE INDEX IF NOT EXISTS idx_event_status_start ON fashion_event (event_status, start_kst);

-- 2) 수집 출처별 설정·상태
CREATE TABLE IF NOT EXISTS collector_source (
  source_key VARCHAR(40) PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  method VARCHAR(20) NOT NULL COMMENT 'html / pdf / rss / api',
  base_url VARCHAR(500) NULL,
  enabled TINYINT(1) NOT NULL DEFAULT 1,
  status VARCHAR(20) NOT NULL DEFAULT 'idle' COMMENT 'idle / ok / error / disabled / waiting_config',
  note VARCHAR(500) NULL,
  last_run_at DATETIME NULL,
  last_success_at DATETIME NULL,
  last_error VARCHAR(1000) NULL,
  found_total INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO collector_source (source_key, name, method, base_url, enabled, status, note) VALUES
  ('fhcm', 'FHCM (Paris Fashion Week)', 'html', 'https://fhcm.paris/en/paris-fashion-week/calendar', 1, 'idle', 'robots.txt 허용 공개 캘린더'),
  ('cnmi', 'Camera Nazionale della Moda Italiana', 'html', 'https://www.cameramoda.it/en/', 1, 'idle', 'robots.txt Allow: / , 여성복·남성복 캘린더'),
  ('bfc', 'British Fashion Council (London Fashion Week)', 'pdf', 'https://londonfashionweek.co.uk/schedule', 1, 'idle', '공개 일정 페이지·PDF (pypdf는 해당 단계에서 설치)'),
  ('vogue_rss', 'Vogue (RSS)', 'rss', 'https://www.vogue.com/feed/rss', 1, 'idle', 'RSS만 사용. 쇼 페이지는 링크만 저장'),
  ('youtube', 'YouTube Data API', 'api', 'https://www.googleapis.com/youtube/v3/', 0, 'waiting_config', 'API 키 설정 대기 (MODELFIND_YOUTUBE_API_KEY)'),
  ('models_com', 'Models.com', 'html', 'https://models.com/', 0, 'disabled', '자동 수집 제외: robots.txt가 /work/ 등을 AI 크롤러에 금지, 런웨이 페이지 로그인 필요'),
  ('cfda', 'CFDA Fashion Calendar', 'html', 'https://fashioncalendar.com/', 0, 'disabled', '자동 수집 제외: 유료 구독 서비스, 공개 API 없음');

-- 3) 수집 실행 기록 (6시간마다 + 수동 실행)
CREATE TABLE IF NOT EXISTS collector_run (
  run_id INT AUTO_INCREMENT PRIMARY KEY,
  trigger_type VARCHAR(20) NOT NULL COMMENT 'schedule / manual',
  started_at DATETIME NOT NULL,
  finished_at DATETIME NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'running' COMMENT 'running / ok / partial / error',
  new_events INT NOT NULL DEFAULT 0,
  updated_events INT NOT NULL DEFAULT 0,
  photos_found INT NOT NULL DEFAULT 0,
  photos_failed INT NOT NULL DEFAULT 0,
  next_run_at DATETIME NULL,
  message VARCHAR(1000) NULL,
  KEY idx_run_started (started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4) 수집 로그·오류
CREATE TABLE IF NOT EXISTS collector_log (
  log_id INT AUTO_INCREMENT PRIMARY KEY,
  run_id INT NULL,
  source_key VARCHAR(40) NULL,
  level VARCHAR(10) NOT NULL COMMENT 'info / warning / error',
  message VARCHAR(1000) NOT NULL,
  detail TEXT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_log_run (run_id),
  KEY idx_log_level_time (level, created_at),
  CONSTRAINT fk_log_run FOREIGN KEY (run_id) REFERENCES collector_run (run_id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5) 사진 후보 (검토 대기 → 관리자 승인 후에만 사이트 표시)
CREATE TABLE IF NOT EXISTS photo_candidate (
  candidate_id INT AUTO_INCREMENT PRIMARY KEY,
  event_id INT NOT NULL,
  image_url VARCHAR(700) NOT NULL,
  page_url VARCHAR(700) NULL COMMENT '원본 출처 페이지',
  source_key VARCHAR(40) NOT NULL,
  credit VARCHAR(200) NULL,
  rights_info VARCHAR(300) NULL COMMENT '저작권·사용 조건',
  match_note VARCHAR(300) NULL COMMENT '브랜드·시즌 일치 근거',
  url_ok TINYINT(1) NULL COMMENT '이미지 주소 접속 확인 결과',
  status VARCHAR(20) NOT NULL DEFAULT 'pending' COMMENT 'pending / approved / rejected',
  reviewed_by VARCHAR(200) NULL,
  reviewed_at DATETIME NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_candidate_image (image_url(255)),
  KEY idx_candidate_status (status),
  CONSTRAINT fk_candidate_event FOREIGN KEY (event_id) REFERENCES fashion_event (event_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
