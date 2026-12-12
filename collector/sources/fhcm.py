"""FHCM (파리 패션위크·오트쿠튀르 위크) 공개 캘린더 페이지.
각 하우스 블록(cal-item)에 브랜드명, 하우스 페이지, 일정(data-date-start, UTC)이 들어 있다."""
import html
import re
from datetime import datetime, timezone

from .. import net
from ..normalize import display_brand, make_show, season_for

SOURCE_KEY = "fhcm"
PAGES = [
    ("https://fhcm.paris/en/paris-fashion-week/calendar", "rtw"),
    ("https://fhcm.paris/en/haute-couture-week/calendar", "couture"),
]
KIND = {"Show": "Show", "Presentation": "Presentation"}


def parse(page_html, url, kind):
    shows, warnings = [], []
    for block in re.split(r'<div class="cal-item', page_html)[1:]:
        name = re.search(r"<h3>(.*?)</h3>", block, re.S)
        if not name:
            continue
        brand = display_brand(html.unescape(re.sub(r"<[^>]+>", "", name.group(1))))
        house = re.search(r'href="([^"]+)" class="house-details"', block)
        for entry in re.finditer(r'<div class="entry[^"]*" data-date-start="(\d{8}T\d{6}Z)"(.*?)</h4>', block, re.S):
            etype = re.search(r'<span class="type[^"]*"[^>]*>([^<]+)</span>', entry.group(2))
            kind_label = KIND.get(etype.group(1).strip() if etype else "")
            if not kind_label:
                continue
            start = datetime.strptime(entry.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            season, year = season_for(start.month, start.year, kind)
            # 1월·6월 파리 기성복 주간은 남성복
            show_type = "couture" if kind == "couture" else ("menswear" if start.month in (1, 6) else "womenswear")
            shows.append(make_show(
                source_key=SOURCE_KEY, brand=brand, season=season, year=year, show_type=show_type,
                kind=kind_label, city="Paris", zone="Europe/Paris", start_utc=start,
                official_url=url, detail_url=house.group(1) if house else None))
            break  # 같은 하우스의 두 번째 줄은 영상 공개 등 부가 일정
    if not shows:
        warnings.append(f"{url}: 일정을 하나도 읽지 못함 (페이지 구조가 바뀌었을 수 있음)")
    return shows, warnings


def collect():
    shows, warnings = [], []
    for url, kind in PAGES:
        try:
            s, w = parse(net.fetch(url).decode("utf-8", "ignore"), url, kind)
            shows += s
            warnings += w
        except net.FetchError as e:
            warnings.append(str(e))
    return shows, warnings
