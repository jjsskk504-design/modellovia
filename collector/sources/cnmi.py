"""CNMI (밀라노 여성복·남성복 패션위크) 공개 캘린더 페이지.
날짜별 묶음(div.day) 안에 쇼(sfilata)·프레젠테이션(presentazione) 줄이 있고, 시즌은 페이지 제목에 'SS 2027' 형식으로 적혀 있다."""
import html
import re
from datetime import datetime

from .. import net, timeutil
from ..normalize import display_brand, make_show

SOURCE_KEY = "cnmi"
PAGES = [
    ("https://www.cameramoda.it/en/milano-moda-donna/calendar/", "womenswear"),
    ("https://www.cameramoda.it/en/milano-moda-uomo/calendar/", "menswear"),
]
ROW_KIND = {"sfilata": "Show", "presentazione": "Presentation"}
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}
# CNMI 자체 행사·공간 이름은 브랜드 쇼가 아님
NOT_A_BRAND = re.compile(r"\bCNMI\b|OPENING|AWARD|CEREMONY|COCKTAIL|FASHION HUB", re.I)


def _text(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def parse(page_html, url, show_type):
    shows, warnings = [], []
    title = re.search(r"<title>(.*?)</title>", page_html, re.S)
    sm = re.search(r"\b(SS|FW|AW)\s*(\d{4})\b", title.group(1) if title else "")
    if not sm:
        return [], [f"{url}: 페이지 제목에서 시즌을 찾지 못함"]
    season = "S/S" if sm.group(1) == "SS" else "F/W"
    season_year = int(sm.group(2))
    event_year = season_year - 1 if season == "S/S" else season_year  # SS 2027 쇼는 2026년에 열림

    for day in re.split(r'<div class="day" id="day-\d+">', page_html)[1:]:
        head = re.search(r'<h2 class="title">\s*\w+\s+(\d{1,2})\s+([A-Za-z]+)', day)
        if not head or head.group(2) not in MONTHS:
            continue
        d, month = int(head.group(1)), MONTHS[head.group(2)]
        for row in re.finditer(r'<div class="cal-table-row (sfilata|presentazione)"[^>]*>(.*?)event-address', day, re.S):
            t = re.search(r'event-time">\s*<strong>\s*(\d{1,2}):(\d{2})', row.group(2))
            name = re.search(r'event-title">(.*?)</div>', row.group(2), re.S)
            raw = _text(name.group(1)) if name else ""
            if not t or not raw or NOT_A_BRAND.search(raw):
                continue
            local = datetime(event_year, month, d, int(t.group(1)), int(t.group(2)))
            shows.append(make_show(
                source_key=SOURCE_KEY, brand=display_brand(raw.split(" - ")[0]), season=season, year=season_year,
                show_type=show_type, kind=ROW_KIND[row.group(1)], city="Milan", zone="Europe/Milan",
                start_utc=timeutil.from_local(local, "Europe/Milan"), official_url=url))
    if not shows:
        warnings.append(f"{url}: 일정을 하나도 읽지 못함 (페이지 구조가 바뀌었을 수 있음)")
    return shows, warnings


def collect():
    shows, warnings = [], []
    for url, show_type in PAGES:
        try:
            s, w = parse(net.fetch(url).decode("utf-8", "ignore"), url, show_type)
            shows += s
            warnings += w
        except net.FetchError as e:
            warnings.append(str(e))
    return shows, warnings
