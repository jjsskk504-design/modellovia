"""외부 사이트 요청. robots.txt가 막은 주소는 요청하지 않고, 실패는 예외 대신 FetchError로 알린다."""
import time
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import urlsplit

from . import config


class FetchError(Exception):
    pass


_robots = {}
_last_hit = {}


def allowed(url):
    parts = urlsplit(url)
    base = f"{parts.scheme}://{parts.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": config.USER_AGENT})
            with urllib.request.urlopen(req, timeout=config.TIMEOUT) as resp:
                rp.parse(resp.read().decode("utf-8", "ignore").splitlines())
        except urllib.error.HTTPError as e:
            # 404 등: robots.txt가 없으면 제한 없음. 401/403이면 전부 막힌 것으로 봄 (표준 동작)
            rp.parse([] if e.code >= 500 or e.code in (404, 410) else ["User-agent: *", "Disallow: /"])
        except Exception:
            rp.parse([])
        _robots[base] = rp
    return _robots[base].can_fetch(config.USER_AGENT, url)


def fetch(url, accept="*/*"):
    """주소 내용을 bytes로 돌려준다. robots.txt 금지·접속 실패는 FetchError."""
    if not allowed(url):
        raise FetchError(f"robots.txt가 허용하지 않는 주소: {url}")
    host = urlsplit(url).netloc
    wait = config.DELAY_SECONDS - (time.monotonic() - _last_hit.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    last = None
    for attempt in range(config.RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": config.USER_AGENT, "Accept": accept})
            with urllib.request.urlopen(req, timeout=config.TIMEOUT) as resp:
                _last_hit[host] = time.monotonic()
                return resp.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (403, 404, 410, 451):  # 다시 해도 같은 결과
                break
            if e.code == 429:  # 요청 제한: 우회하지 않고 이번 실행에서는 포기
                break
        except Exception as e:  # 네트워크 오류·시간 초과
            last = e
        time.sleep(2 * (attempt + 1))
    _last_hit[host] = time.monotonic()
    raise FetchError(f"{url} 요청 실패: {last}")


def url_ok(url):
    """이미지 주소가 실제로 열리는지 (사진 검증용). 요청 실패는 False."""
    try:
        return len(fetch(url, accept="image/*")) > 1000
    except FetchError:
        return False
