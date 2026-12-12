"""Vogue — RSS만 사용 (쇼 페이지는 열지 않고 링크만 저장).
RSS 항목 중 주소가 /fashion-shows/<시즌>/<브랜드> 인 것이 쇼 리뷰. 이미 열린 쇼라서 '종료'로 기록하고,
RSS에 딸린 사진은 사용 권한이 확인되지 않았으므로 검토 대기 후보로만 넘긴다."""
import re
import xml.etree.ElementTree as ET

from .. import net
from ..normalize import make_show

SOURCE_KEY = "vogue_rss"
FEEDS = ["https://www.vogue.com/feed/rss", "https://www.vogue.com/feed/fashion/rss"]
MEDIA = "{http://search.yahoo.com/mrss/}"
SLUG = re.compile(r"/fashion-shows/(spring|fall|resort|pre-fall)-(\d{4})-?(ready-to-wear|menswear|couture)?/([a-z0-9-]+)")
SEASON = {"spring": "S/S", "fall": "F/W", "resort": "Resort", "pre-fall": "Pre-Fall"}
SHOW_TYPE = {"ready-to-wear": "womenswear", "menswear": "menswear", "couture": "couture", None: "womenswear"}


def parse(xml_bytes, feed_url):
    shows = []
    for item in ET.fromstring(xml_bytes).iter("item"):
        link = (item.findtext("link") or "").strip()
        m = SLUG.search(link)
        if not m:
            continue
        title = (item.findtext("title") or "").strip()
        # 제목 'Stine Goya Pre-Fall 2027 Collection'에서 시즌 앞부분이 브랜드
        brand = re.split(r"\s+(?:Spring|Fall|Resort|Pre-Fall)\b", title)[0].strip() or m.group(4).replace("-", " ").title()
        thumb = item.find(MEDIA + "thumbnail")
        shows.append(make_show(
            source_key=SOURCE_KEY, brand=brand, season=SEASON[m.group(1)], year=int(m.group(2)),
            show_type=SHOW_TYPE[m.group(3)], kind="Show", city=None, zone=None, start_utc=None,
            official_url=link, detail_url=link,
            image_url=thumb.get("url") if thumb is not None else None, image_page=link, image_credit="Vogue (RSS)"))
    return shows


def collect():
    shows, warnings, seen = [], [], set()
    for url in FEEDS:
        try:
            for s in parse(net.fetch(url, accept="application/rss+xml"), url):
                if s["official_url"] not in seen:
                    seen.add(s["official_url"])
                    shows.append(s)
        except net.FetchError as e:
            warnings.append(str(e))
        except ET.ParseError as e:
            warnings.append(f"{url}: RSS 해석 실패 {e}")
    return shows, warnings
