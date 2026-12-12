"""출처 목록. 각 모듈은 SOURCE_KEY와 collect() -> (쇼 목록, 경고 목록)을 가진다.
models.com·CFDA는 수집 제외 (robots.txt·유료 구독), YouTube는 API 키 설정 대기."""
from . import cnmi, fhcm, lfw, vogue_rss, youtube

SOURCES = [fhcm, cnmi, lfw, vogue_rss, youtube]
