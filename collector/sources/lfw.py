"""British Fashion Council — London Fashion Week 공개 일정.
일정 페이지(londonfashionweek.co.uk/schedule)가 불러오는 /api/events JSON을 그대로 읽는다 (PDF 불필요)."""
import json
from datetime import datetime

from .. import net
from ..normalize import display_brand, make_show, season_for

SOURCE_KEY = "bfc"
SCHEDULE_URL = "https://londonfashionweek.co.uk/schedule"
API_URL = "https://londonfashionweek.co.uk/api/events"
KIND = {"Catwalk": "Show", "Presentation": "Presentation"}
SHOW_TYPE = {"WW": "womenswear", "MW": "menswear", "MW/WW": "co-ed"}


def parse(data):
    shows, warnings = [], []
    for day in data.get("data", {}).get("dates", []):
        for ev in day.get("physical") or []:
            kind = KIND.get(ev.get("type"))
            if not kind or not ev.get("start_dt"):
                continue
            start = datetime.fromisoformat(ev["start_dt"].replace("Z", "+00:00"))
            codes = [i.get("code") for i in ev.get("initiatives") or []]
            show_type = next((SHOW_TYPE[c] for c in codes if c in SHOW_TYPE), "womenswear")
            season, year = season_for(start.month, start.year)
            media = (ev.get("content") or {}).get("media") or {}
            yt = (media.get("youtube_id") or "").strip()
            shows.append(make_show(
                source_key=SOURCE_KEY, brand=display_brand(ev.get("title") or ""), season=season, year=year,
                show_type=show_type, kind=kind, city="London", zone="Europe/London", start_utc=start,
                official_url=SCHEDULE_URL,
                detail_url=("https://londonfashionweek.co.uk" + ev["uri"]) if ev.get("uri") else None,
                video_url=f"https://www.youtube.com/watch?v={yt}" if yt else None,
                image_url=media.get("image") or None,
                image_page=("https://londonfashionweek.co.uk" + ev["uri"]) if ev.get("uri") else None,
                image_credit="British Fashion Council" if media.get("image") else None))
    if not shows:
        warnings.append(f"{API_URL}: 일정을 하나도 읽지 못함 (시즌 사이라 비어 있거나 구조가 바뀜)")
    return shows, warnings


def collect():
    try:
        return parse(json.loads(net.fetch(API_URL, accept="application/json")))
    except net.FetchError as e:
        return [], [str(e)]
    except ValueError as e:
        return [], [f"{API_URL}: JSON 해석 실패 {e}"]
