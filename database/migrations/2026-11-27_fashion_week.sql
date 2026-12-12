-- 2026-11-27 패션위크 전체 일정 (예정된 패션쇼 탭). 기존 fashion_event(개별 쇼)는 그대로 둔다.
-- 정렬 규칙은 fashion_event 와 같게 (utf8mb4_unicode_ci, 목록 UNION 용).
-- 데이터는 database/fashion_weeks.json (공식 발표만) → py -m collector.fashion_weeks 로 반영.
CREATE TABLE IF NOT EXISTS fashion_week (
  week_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  week_key VARCHAR(60) NOT NULL COMMENT '고유 키 (중복 방지)',
  name VARCHAR(120) NOT NULL,
  name_ko VARCHAR(120) NULL,
  city VARCHAR(60) NOT NULL,
  city_ko VARCHAR(60) NULL,
  country VARCHAR(60) NOT NULL,
  country_ko VARCHAR(60) NULL,
  season VARCHAR(30) NULL COMMENT 'F/W, S/S (fashion_event.season 과 같은 값)',
  collection VARCHAR(80) NULL COMMENT '공식 시즌 표기',
  year SMALLINT NULL,
  start_date DATE NULL COMMENT '미발표면 NULL',
  end_date DATE NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'announced' COMMENT 'announced / unannounced / cancelled',
  organizer VARCHAR(120) NOT NULL COMMENT '공식 주최 기관',
  source_url VARCHAR(500) NOT NULL COMMENT '공식 일정 출처',
  source_quote VARCHAR(200) NULL COMMENT '공식 페이지의 날짜 문구 (자동 재확인용)',
  checked_at DATE NULL COMMENT '사람이 공식 페이지에서 확인한 날짜',
  verify_state VARCHAR(20) NULL COMMENT '자동 재확인: ok / needs_review / fetch_failed',
  verified_at DATETIME NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '데이터 업데이트 날짜',
  UNIQUE KEY uq_week_key (week_key),
  KEY idx_start (start_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
