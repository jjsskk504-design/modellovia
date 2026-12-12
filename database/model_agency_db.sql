CREATE DATABASE IF NOT EXISTS model_agency_db
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE model_agency_db;

DROP TABLE IF EXISTS model;
DROP TABLE IF EXISTS agency;

CREATE TABLE agency (
    agency_id INT AUTO_INCREMENT PRIMARY KEY,
    agency_name VARCHAR(100) NOT NULL,
    location VARCHAR(50) NOT NULL,
    specialty VARCHAR(50) NOT NULL,
    phone VARCHAR(30),
    website VARCHAR(255),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE model (
    model_id INT AUTO_INCREMENT PRIMARY KEY,
    agency_id INT NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    gender VARCHAR(20),
    height INT,
    profile_image VARCHAR(500),
    introduction TEXT,
    CONSTRAINT fk_model_agency
      FOREIGN KEY (agency_id) REFERENCES agency(agency_id)
      ON DELETE CASCADE
      ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 아래 데이터는 사이트 화면 확인을 위한 가상 샘플입니다.
-- 실제 에이전시 정보로 교체해서 사용하세요.
INSERT INTO agency
(agency_name, location, specialty, phone, website, description)
VALUES
('서울 패션 모델 에이전시 (샘플)', '서울', '패션 모델', '02-000-0001', 'https://example.com', '국내 패션 화보와 런웨이 분야를 중심으로 활동하는 가상의 샘플 에이전시입니다.'),
('인천 모델 매니지먼트 (샘플)', '인천', '패션 모델', '032-000-0002', 'https://example.com', '신인 모델 발굴과 패션 촬영 분야를 소개하기 위한 가상 샘플 업체입니다.'),
('글로벌 모델 스튜디오 (샘플)', '서울', '패션·광고 모델', '02-000-0003', 'https://example.com', '패션 및 광고 모델 분야를 함께 보여주기 위한 가상 샘플 에이전시입니다.'),
('부산 런웨이 에이전시 (샘플)', '부산', '패션 모델', '051-000-0004', 'https://example.com', '지역 기반 패션 모델 검색 기능을 테스트하기 위한 가상 샘플 업체입니다.');

INSERT INTO model
(agency_id, model_name, gender, height, profile_image, introduction)
VALUES
(1, '김도윤', '남성', 187, '', '런웨이와 패션 에디토리얼 분야에 관심이 있는 샘플 프로필입니다.'),
(1, '이서연', '여성', 177, '', '패션 화보와 브랜드 촬영 분야의 샘플 프로필입니다.'),
(1, '박준호', '남성', 184, '', '신인 남성 모델 샘플 프로필입니다.'),
(2, '최민지', '여성', 175, '', '인천 지역 소속 모델 샘플 프로필입니다.'),
(2, '정현우', '남성', 188, '', '패션 모델 검색 테스트용 샘플 프로필입니다.'),
(3, '한유진', '여성', 179, '', '패션 및 광고 분야의 샘플 프로필입니다.'),
(4, '강태오', '남성', 186, '', '부산 지역 모델 샘플 프로필입니다.');

-- 확인용 JOIN: 에이전시와 소속 모델을 함께 조회
SELECT a.agency_name, m.model_name, m.gender, m.height
FROM agency a
LEFT JOIN model m ON a.agency_id = m.agency_id
ORDER BY a.agency_id, m.model_id;
