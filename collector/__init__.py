"""MODEL FIND 글로벌 패션쇼 자동 수집기.

출처별 모듈(collector/sources)이 공식 공개 일정을 읽어 같은 모양의 쇼 정보(dict)로 돌려준다.
2단계에서는 읽기만 하고 DB에는 쓰지 않는다: py -m collector.run --dry-run
"""
