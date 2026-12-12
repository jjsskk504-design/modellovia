"""출처마다 다른 표기를 같은 모양의 쇼 정보로 맞춘다."""
import re
import unicodedata
from datetime import datetime, timezone

from . import timeutil


def season_for(month, year, kind="rtw"):
    """개최 월 → (시즌, 시즌 연도). 공식 캘린더에 시즌 표기가 없을 때 사용.
    기성복: 6~12월 쇼는 다음 해 S/S, 1~5월 쇼는 그 해 F/W. 꾸뛰르: 1월 S/S, 7월 F/W (같은 해)."""
    if kind == "couture":
        return ("S/S", year) if month <= 6 else ("F/W", year)
    return ("S/S", year + 1) if month >= 6 else ("F/W", year)


def brand_key(brand):
    """중복 비교용 브랜드 키: 악센트·기호·대소문자 무시 ('AGNES B.' == 'agnès b')"""
    s = unicodedata.normalize("NFKD", brand).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", s)


def dedupe_key(brand, season, year, show_type, kind="Show"):
    """같은 브랜드·시즌·연도·쇼 종류(여성복 등)·행사 종류(Show/Presentation)면 같은 쇼"""
    return f"{brand_key(brand)}|{season}|{year}|{show_type or ''}|{kind}"


def display_brand(raw):
    """공식 표기가 전부 대문자면 보기 좋게 (CHANEL → Chanel). 섞여 있으면 그대로."""
    raw = re.sub(r"\s+", " ", raw).strip(" *")
    return raw.title() if raw.isupper() else raw


def make_show(*, source_key, brand, season, year, show_type, kind, city, zone, start_utc,
              official_url, detail_url=None, video_url=None, image_url=None, image_page=None, image_credit=None):
    """모든 출처가 돌려주는 쇼 정보 한 건"""
    local, kst = timeutil.from_utc(start_utc, zone) if start_utc else (None, None)
    yy = str(year)[-2:]
    return {
        "source_key": source_key,
        "brand": brand,
        "title": f"{brand} {season} {yy} {kind}",
        "season": season,
        "year": year,
        "show_type": show_type,          # womenswear / menswear / couture
        "kind": kind,                    # Show / Presentation
        "city": city,
        "local_timezone": zone,
        "start_utc": start_utc,
        "start_local": local,
        "start_kst": kst,
        "event_status": "scheduled" if start_utc and start_utc > datetime.now(timezone.utc) else "completed",
        "official_url": official_url,
        "detail_url": detail_url,
        "video_url": video_url,
        "image_url": image_url,          # 있으면 사진 후보 (검토 대기)
        "image_page": image_page,
        "image_credit": image_credit,
        "models": [],                    # 공식 캘린더에는 출연 모델 정보가 없음
        "dedupe_key": dedupe_key(brand, season, year, show_type, kind),
    }


def merge_sittings(shows):
    """같은 쇼가 여러 회차로 실린 경우(예: 10:00·12:00 두 번) 하나로 합치고 가장 이른 회차를 남긴다."""
    best = {}
    for s in shows:
        k = s["dedupe_key"]
        if k not in best or (s["start_utc"] and (not best[k]["start_utc"] or s["start_utc"] < best[k]["start_utc"])):
            best[k] = s
    return list(best.values())


assert season_for(9, 2026) == ("S/S", 2027) and season_for(2, 2027) == ("F/W", 2027)
assert season_for(6, 2026) == ("S/S", 2027) and season_for(1, 2027) == ("F/W", 2027)
assert season_for(7, 2026, "couture") == ("F/W", 2026) and season_for(1, 2027, "couture") == ("S/S", 2027)
assert brand_key("AGNES B.") == brand_key("Agnès b") == "agnesb"
assert display_brand("CHANEL") == "Chanel" and display_brand("Maison Margiela") == "Maison Margiela"
