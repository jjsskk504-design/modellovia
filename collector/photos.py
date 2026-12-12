"""쇼가 끝난 뒤 사진 후보를 찾는다.

우선순위: 1) FHCM 공식 컬렉션 페이지(브랜드 제공 룩·공식 영상)  2) Vogue RSS(쇼 리뷰 대표 이미지)
          3) models.com — 수집 제외  4) 공식 YouTube — API 키 설정 시
원칙
- 파일을 내려받지 않는다. 이미지 주소만 photo_candidate에 '검토 대기'로 저장하고, 관리자가 승인해야 사이트에 표시.
- 페이지에 적힌 브랜드·시즌·연도가 쇼와 정확히 맞을 때만 후보로 넣는다.
- 이미지 주소가 실제로 열리는지 확인하고, 이미 쓰인 이미지(기존 사진 포함)는 다시 넣지 않는다.
- 기존 수동 데이터(collected_by IS NULL)는 대상이 아니다.
- 못 찾으면 재검색 시각을 늘려 가며(6시간 → 최대 7일) 다시 시도한다.
"""
import html
import json
import re
import urllib.parse
from datetime import timedelta

from . import config, net
from .normalize import brand_key
from .store import now_kst

MAX_ATTEMPTS = 8
MAX_PAGES_PER_RUN = 80  # 한 번 실행에 여는 컬렉션 페이지 수 (상대 사이트 부담 제한)
FHCM = "https://www.fhcm.paris"
FHCM_LISTS = [FHCM + "/en/paris-fashion-week/collections", FHCM + "/en/haute-couture-week/collections"]
SLUG = re.compile(r"/en/collection/([a-z0-9-]+?)-(womenswear|menswear|haute-couture|couture)-(springsummer|fallwinter)-(\d{4})$")
SEASON = {"springsummer": "S/S", "fallwinter": "F/W"}
TYPE = {"womenswear": "womenswear", "menswear": "menswear", "haute-couture": "couture", "couture": "couture"}
PAGE_TITLE = re.compile(r'<h1 class="page-title">\s*(Womenswear|Menswear|Haute Couture)\s+(Spring/Summer|Fall/Winter)\s+(\d{4})', re.I)


def retry_after(attempts):
    """재검색 간격: 6시간, 12시간, 24시간 … 최대 7일"""
    return timedelta(hours=min(config.INTERVAL_HOURS * 2 ** max(attempts - 1, 0), 24 * 7))


# ---------- 1) FHCM 공식 컬렉션 페이지 ----------
def fhcm_index(warnings):
    """컬렉션 목록 → {(브랜드키, 시즌, 연도, 쇼 종류): 페이지 주소}"""
    index = {}
    for url in FHCM_LISTS:
        try:
            page = net.fetch(url).decode("utf-8", "ignore")
        except net.FetchError as e:
            warnings.append(str(e))
            continue
        for path in set(re.findall(r'href="(/en/collection/[a-z0-9-]+)"', page)):
            m = SLUG.search(path)
            if m:
                index[(brand_key(m.group(1)), SEASON[m.group(3)], int(m.group(4)), TYPE[m.group(2)])] = FHCM + path
    return index


def fhcm_candidate(page_url, event):
    """컬렉션 페이지에서 1번 룩 이미지와 공식 영상을 읽고, 페이지 제목의 시즌이 쇼와 맞는지 다시 확인"""
    page = net.fetch(page_url).decode("utf-8", "ignore")
    t = PAGE_TITLE.search(page)
    if not t:
        return None, "페이지 제목에서 시즌을 읽지 못함"
    season = "S/S" if t.group(2).lower().startswith("spring") else "F/W"
    ptype = {"womenswear": "womenswear", "menswear": "menswear", "haute couture": "couture"}[t.group(1).lower()]
    if (season, int(t.group(3))) != (event["season"], event["year"]) or event["show_type"] not in (ptype, "co-ed", None):
        return None, f"시즌 불일치: 페이지 {t.group(0)} / 쇼 {event['season']} {event['year']} {event['show_type']}"
    look = re.search(r'<div class="field-gallery">.*?<img[^>]+src="([^"]+)"', page, re.S)
    if not look:
        return None, "룩 이미지 없음"
    video = re.search(r'youtube(?:-nocookie)?\.com/embed/([\w-]{11})', page)
    return {
        "image_url": urllib.parse.urljoin(FHCM, html.unescape(look.group(1))),
        "page_url": page_url,
        "credit": f"{event['brand']} / FHCM",
        "rights": "FHCM 공식 컬렉션 페이지의 브랜드 제공 룩 이미지. 사이트 게시 조건 확인 필요",
        "note": f"FHCM 페이지 제목 '{t.group(0).split('>')[-1].strip()}' = {event['brand']} {event['season']} {event['year']}",
        "video_url": f"https://www.youtube.com/watch?v={video.group(1)}" if video else None,
    }, None


# ---------- 4) YouTube Data API (키가 있을 때만) ----------
def youtube_candidate(event):
    if not config.YOUTUBE_API_KEY:
        return None
    words = {"S/S": "Spring Summer", "F/W": "Fall Winter"}.get(event["season"], event["season"])
    q = urllib.parse.urlencode({"part": "snippet", "type": "video", "maxResults": 5, "key": config.YOUTUBE_API_KEY,
                                "q": f"{event['brand']} {words} {event['year']} show"})
    data = json.loads(net.fetch("https://www.googleapis.com/youtube/v3/search?" + q, accept="application/json"))
    bk, year = brand_key(event["brand"]), str(event["year"])
    for item in data.get("items", []):
        sn = item.get("snippet", {})
        # 공식 채널 판단: 채널 이름이 브랜드 이름을 포함하고, 영상 제목에 브랜드·연도가 있어야 함
        if bk and bk in brand_key(sn.get("channelTitle", "")) and bk in brand_key(sn.get("title", "")) and year in sn.get("title", ""):
            vid = item["id"]["videoId"]
            return {
                "image_url": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                "page_url": f"https://www.youtube.com/watch?v={vid}",
                "credit": f"{sn.get('channelTitle')} (YouTube)",
                "rights": "공식 채널 영상 썸네일. 사이트 게시 조건 확인 필요",
                "note": f"영상 제목 '{sn.get('title', '')[:120]}'",
                "video_url": f"https://www.youtube.com/watch?v={vid}",
            }
    return None


# ---------- 실행 ----------
def targets(cur):
    cur.execute("""SELECT event_id, brand, season, year, show_type, video_url, photo_attempts FROM fashion_event
                   WHERE collected_by IS NOT NULL AND activity_type='runway' AND event_status='completed'
                     AND image_verified = 0 AND (image_status IS NULL OR image_status IN ('none'))
                     AND COALESCE(photo_attempts, 0) < %s AND (photo_retry_at IS NULL OR photo_retry_at <= %s)
                   ORDER BY start_kst DESC""", (MAX_ATTEMPTS, now_kst()))
    return cur.fetchall()


def save_candidate(store, event, cand):
    """중복·주소 검사 후 후보 저장. 저장되면 True"""
    cur = store.cur
    cur.execute("SELECT COUNT(*) n FROM fashion_event WHERE image_path = %s", (cand["image_url"],))
    if cur.fetchone()["n"]:
        return False  # 이미 사이트에서 쓰는 사진
    if not net.url_ok(cand["image_url"]):
        return False
    cur.execute("""INSERT IGNORE INTO photo_candidate (event_id, image_url, page_url, source_key, credit, rights_info, match_note, url_ok)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,1)""",
                (event["event_id"], cand["image_url"][:700], cand["page_url"][:700], cand["source_key"],
                 cand["credit"][:200], cand["rights"][:300], cand["note"][:300]))
    return cur.rowcount == 1


def run(store, run_id, vogue_shows=()):
    """사진 후보 찾기. (찾은 수, 못 찾은 수)를 돌려준다."""
    cur = store.cur
    events = targets(cur)
    if not events:
        return 0, 0
    warnings = []
    index = fhcm_index(warnings)
    vogue = {}
    for s in vogue_shows:  # 이번 수집에서 읽은 Vogue RSS 쇼 리뷰 (브랜드·시즌·연도로 맞춤)
        if s.get("image_url"):
            vogue.setdefault((brand_key(s["brand"]), s["season"], s["year"]), s)
    found = failed = pages = 0
    for ev in events:
        bk = brand_key(ev["brand"])
        cands = []
        types = ("womenswear", "menswear") if ev["show_type"] == "co-ed" else (ev["show_type"],)
        page = next((index[k] for k in ((bk, ev["season"], ev["year"], t) for t in types) if k in index), None)
        if page and pages >= MAX_PAGES_PER_RUN:
            continue  # 이번 실행 한도 초과: 시도 횟수를 늘리지 않고 다음 실행에서 확인
        try:
            if page:
                pages += 1
                c, why = fhcm_candidate(page, ev)
                if c:
                    cands.append(dict(c, source_key="fhcm"))
                else:
                    store.log(run_id, "fhcm", "warning", f"사진 후보 제외 ({ev['brand']} {ev['season']} {ev['year']}): {why}")
            v = vogue.get((bk, ev["season"], ev["year"]))
            if v:
                cands.append({"image_url": v["image_url"], "page_url": v["official_url"], "source_key": "vogue_rss",
                              "credit": "Vogue (RSS)", "rights": "Vogue RSS 이미지. Condé Nast 저작물, 게시 허락 필요",
                              "note": f"Vogue 쇼 페이지 주소 {v['official_url'].split('/fashion-shows/')[-1]}", "video_url": None})
            yt = youtube_candidate(ev)
            if yt:
                cands.append(dict(yt, source_key="youtube"))
        except net.FetchError as e:
            store.log(run_id, None, "warning", f"사진 검색 접속 실패 ({ev['brand']}): {e}")

        saved = sum(1 for c in cands if save_candidate(store, ev, c))
        video = next((c["video_url"] for c in cands if c.get("video_url")), None)
        attempts = (ev["photo_attempts"] or 0) + 1
        if saved:
            found += 1
            cur.execute("""UPDATE fashion_event SET image_status='pending_review', photo_attempts=%s, photo_retry_at=NULL,
                           video_url=COALESCE(video_url, %s), updated_at=%s WHERE event_id=%s AND collected_by IS NOT NULL""",
                        (attempts, video, now_kst(), ev["event_id"]))
        else:
            failed += 1
            cur.execute("""UPDATE fashion_event SET photo_attempts=%s, photo_retry_at=%s, video_url=COALESCE(video_url, %s)
                           WHERE event_id=%s AND collected_by IS NOT NULL""",
                        (attempts, now_kst() + retry_after(attempts), video, ev["event_id"]))
        store.conn.commit()
    for w in warnings:
        store.log(run_id, "fhcm", "warning", f"사진 목록 접속 실패: {w}")
    store.log(run_id, None, "info", f"사진 검색 {len(events)}건: 후보 찾음 {found}, 못 찾음 {failed} (FHCM 페이지 {pages}개 확인)")
    return found, failed
