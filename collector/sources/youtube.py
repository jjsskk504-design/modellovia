"""YouTube Data API v3 — 공식 쇼 영상 검색 (사진 수집 단계에서 사용).
API 키(MODELFIND_YOUTUBE_API_KEY)가 없으면 아무것도 하지 않고 '설정 대기'로 알린다."""
from .. import config

SOURCE_KEY = "youtube"


def ready():
    return bool(config.YOUTUBE_API_KEY)


def collect():
    # 일정 수집 출처가 아니라 사진·영상 후보 출처. 실제 검색은 사진 수집 단계에서 구현.
    if not ready():
        return [], ["설정 대기: MODELFIND_YOUTUBE_API_KEY가 비어 있어 YouTube 검색을 건너뜀"]
    return [], []
