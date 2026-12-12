-- 마이페이지 리뉴얼: 1단계 '기본 정보'에 필요한 칸만 추가 (모두 비어 있는 값으로 시작, 기존 프로필 값은 그대로)
-- 활동 분야는 기존 style_tag / user_style_preference 표를 사용하므로 칸을 만들지 않음.
ALTER TABLE user_profile
  ADD COLUMN IF NOT EXISTS name_en VARCHAR(100) NULL COMMENT '영문 이름',
  ADD COLUMN IF NOT EXISTS birth_year SMALLINT NULL COMMENT '출생 연도 (나이 대신 연도만 표시)',
  ADD COLUMN IF NOT EXISTS nationality VARCHAR(10) NULL COMMENT '국적 코드 (KR, US, JP, CN, FR, GB, other)',
  ADD COLUMN IF NOT EXISTS activity_regions VARCHAR(200) NULL COMMENT '활동 가능 지역 코드, 쉼표 구분 (seoul,incheon,overseas …)',
  ADD COLUMN IF NOT EXISTS languages VARCHAR(100) NULL COMMENT '사용 언어 코드, 쉼표 구분 (ko,en,ja,zh,other)';
