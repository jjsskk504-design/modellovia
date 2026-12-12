"""에이전시 공식 모델 명단 수집·등록 공통 도구.
- 공식 목록에 있는 모델만, 공식 자료에 있는 값만 넣는다 (성별·키는 확인된 경우만).
- 사진은 주소·출처만 기록하고 image_verified = 0 (사용 권한 미확인 → 사이트는 기본 이미지).
- 같은 에이전시에 같은 이름(대소문자·공백 무시)이 이미 있으면 넣지 않는다.
- 실행: py roster.py <agency_key> [--apply]   (--apply 없으면 결과만 보여 줌)
"""
import html, json, os, re, sys, time, urllib.request
from datetime import date
from urllib.parse import urljoin, quote
PROJECT = r"C:\Users\jjssk\Downloads\model_find_project"
os.chdir(PROJECT); sys.path.insert(0, PROJECT)
import app as site

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rosters")
os.makedirs(OUT, exist_ok=True)


def get(u, binary=False):
    u = quote(u, safe=":/?=&%#~+,;@")
    r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25)
    data = r.read()
    return (r.status, r.headers.get("Content-Type", ""), data) if binary else data.decode("utf-8", "ignore")


def text(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " | ", re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S))))


def height_from(t):
    m = re.search(r"(?i)(?:height|키|신장)\s*[:：]?\s*\|?\s*(\d{3})(?:\.\d)?\s*(?:cm)?", t)
    return int(m.group(1)) if m and 140 <= int(m.group(1)) <= 210 else None


def image_ok(u):
    try:
        st, ct, data = get(u, binary=True)
        return st == 200 and ct.startswith("image/") and len(data) > 3000
    except Exception:
        return False


def clean(name):
    """이모지·기호(국기, 📍 등) 제거, 공백 정리 — 글자·숫자·공백·점·하이픈·작은따옴표만 남김"""
    name = re.sub(r"\([^)]*\)", " ", html.unescape(name or ""))  # 괄호 속 별칭·표시(예: (ALEX), (SPECIAL))는 이름이 아님
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s.\-'가-힣]", " ", name)).strip()


assert clean("ERI 📍🇯🇵") == "ERI" and clean("CHAEEUN KIM") == "CHAEEUN KIM" and clean("ALEXIA C (ALEX)") == "ALEXIA C" and clean("COY(SPECIAL)") == "COY"


def key(name):
    return re.sub(r"[^a-z0-9가-힣]", "", (name or "").lower())


# ---------------- 에이전시별 수집 ----------------
def legacy():
    """LEGACY AGENCY: Female / MALE 목록 카드 (링크·사진·이름) + 프로필의 Height"""
    out = []
    for path, gender in (("/Female", "여성"), ("/MALE", "남성")):
        list_url = "https://legacyagencylegacy.com" + path
        h = get(list_url)
        for href, img, alt in re.findall(r'<a href="(/[A-Za-z0-9_-]+)"[^>]*class="_fade_link[^"]*"\s*>\s*<div class="_img_box[^"]*"\s*>\s*<img[^>]+src="([^"]+)"[^>]*alt="([^"]+)"', h):
            out.append({"name_en": clean(alt), "gender": gender, "profile_url": "https://legacyagencylegacy.com" + href,
                        "image": img, "list_url": list_url})
    for m in out:
        try:
            m["height"] = height_from(text(get(m["profile_url"])))
        except Exception as e:
            m["height"], m["note"] = None, f"프로필 접속 실패 {e}"
        time.sleep(0.8)
    return 16, out


def jsagency():
    """JS AGENCY: women / men / k-women / k-men 목록 (Mediaslide). 키는 공개 목록에 없어 비워 둠"""
    out = []
    for path, gender in (("women", "여성"), ("men", "남성"), ("k-women", "여성"), ("k-men", "남성")):
        list_url = f"http://www.jsagency.kr/{path}/"
        h = get(list_url)
        for book, img, name in re.findall(r'<a href="#(book-\d+)">\s*<img[^>]+data-original="([^"]+)"[^>]*/?>\s*<br\s*/?>\s*<div class="modelName[^"]*">([^<]+)</div>', h):
            out.append({"name_en": clean(name), "gender": gender, "profile_url": f"{list_url}#{book}", "image": img, "list_url": list_url})
    return 14, out


def almodels():
    """AL Models: /models/ 카드 하나에 프로필 링크·data-gender·사진(alt=이름)·HEIGHT"""
    list_url = "https://almodele.com/models/"
    h = get(list_url)
    out = []
    for card in re.findall(r'<a class="al-card"(.*?)</a>', h, re.S):
        href = re.search(r'href="([^"]+)"', card); g = re.search(r'data-gender="(\w+)"', card)
        img = re.search(r'<img[^>]+src="([^"]+)"[^>]*alt="([^"]*)"', card); ht = re.search(r"HEIGHT\s*(\d{3})", card)
        if not (href and img and img.group(2).strip()):
            continue
        out.append({"name_en": clean(img.group(2)), "gender": {"women": "여성", "men": "남성"}.get(g.group(1) if g else ""),
                    "height": int(ht.group(1)) if ht else None, "profile_url": href.group(1), "image": img.group(1), "list_url": list_url})
    return 8, out


def platinum():
    """PLATINUM: model_list 분류 페이지들의 카드 (data-filter=female/male, md_id 프로필, 사진, 이름, HEIGHT)"""
    base = "https://www.platinummgt.co.kr/page/?pid=model_list"
    out, seen = [], set()
    # 공식 메뉴: ca_id2=2 WOMEN, 3 MEN, 4 KOREA(성별 구분 없음). 성별 분류 페이지를 먼저 읽어 그 분류를 성별로 씀
    for list_url, cat_gender in ((base + "&ca_id2=2", "여성"), (base + "&ca_id2=3", "남성"), (base + "&ca_id2=4", None), (base, None)):
        h = get(list_url)
        for li in re.findall(r'<li class="grid-item"(.*?)</li>\s*(?=<li class="grid-item"|</ul>)', h, re.S):
            href = re.search(r'href="([^"]*md_id=(\d+)[^"]*)"', li)
            name = re.search(r"<em>\s*([^<]+?)\s*</em>", li); img = re.search(r'<img[^>]+src="([^"]+)"', li)
            if not (href and name) or href.group(2) in seen:
                continue
            seen.add(href.group(2))
            g = re.search(r'data-filter="(\w+)"', li); ht = re.search(r"<i>HEIGHT</i><span>(\d{3})", li)
            out.append({"name_en": clean(name.group(1)), "gender": cat_gender or {"female": "여성", "male": "남성"}.get(g.group(1) if g else ""),
                        "height": int(ht.group(1)) if ht else None,
                        "profile_url": f"https://www.platinummgt.co.kr/page/?pid=model_view&md_id={href.group(2)}",
                        "image": img.group(1) if img else None, "list_url": list_url})
    return 3, out


def mdirectors():
    """M Directors(엠디렉터스, mdirectors.com) FASHION WOMEN/MEN. 목록은 페이지의 검색 양식(my_form)을 user_ajax.php로 보내 받음.
    GLOBAL 명단은 계열사 MODEL DIRECTORS(international) 소속이라 제외."""
    out = []
    for cat, gender in (("34", "여성"), ("35", "남성")):
        list_url = f"https://www.mdirectors.com/main_artist/model_list.php?md_type=M&cat_idx={cat}"
        page = get(list_url)
        form = re.search(r'<form[^>]+id="my_form"(.*?)</form>', page, re.S).group(1)
        fields = {n: html.unescape(v) for n, v in re.findall(r'<input[^>]+name="([^"]+)"[^>]*value="([^"]*)"', form)}
        body = urllib.parse.urlencode(fields).encode()
        req = urllib.request.Request("https://www.mdirectors.com/user_ajax.php", data=body,
                                     headers=dict(UA, **{"Content-Type": "application/x-www-form-urlencoded", "Referer": list_url, "X-Requested-With": "XMLHttpRequest"}))
        res = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "ignore")
        for li in re.findall(r"<li>(.*?)</li>", res, re.S):
            href = re.search(r'href="([^"]*view\.php\?md_idx=\d+)"', li); img = re.search(r'<img[^>]+src="([^"]+)"', li)
            name = re.search(r'<div class="name">\s*([^<]+?)\s*<', li); ht = re.search(r"HEIGHT</dt>\s*<dd>\s*(\d{3})", li)
            if href and name:
                out.append({"name_en": clean(name.group(1).split(" / ")[0]),  # ' / THAILAND', ' / ARMY' 등은 활동 상태 표시
                            "gender": gender, "height": int(ht.group(1)) if ht else None,
                            "profile_url": urljoin("https://www.mdirectors.com/main_artist/", href.group(1)),
                            "image": urljoin(list_url, img.group(1)) if img else None, "list_url": list_url})
    return 11, out


def morph():
    """Morph MGMT: /models/women·men(성별)·development(성별 표기 없음). 카드 하나에 프로필 링크·이름(alt)·Height.
    INTERNATIONAL·DIRECT BOOKING은 해외 소속사 모델의 국내 대행이라 제외 (M Directors GLOBAL과 같은 기준).
    사진은 10시간 뒤 만료되는 서명 주소라 저장하지 않음."""
    out, seen = [], set()
    for cat, gender in (("women", "여성"), ("men", "남성"), ("development", None)):
        list_url = f"https://morphmgmt.com/models/{cat}"
        h = get(list_url)
        for box in re.split(r'<div class="model-box"', h)[1:]:
            href = re.search(r'href="(/models/[^/]+/(\d+)/[^"]+)"', box); alt = re.search(r'alt="([^"]+)"', box)
            ht = re.search(r"Height\s*(\d{3})", box)
            if href and alt and href.group(2) not in seen:
                seen.add(href.group(2))  # 같은 사람이 여러 분류에 있으면 처음 것만
                out.append({"name_en": clean(alt.group(1)).upper(), "gender": gender, "height": int(ht.group(1)) if ht else None,
                            "profile_url": "https://morphmgmt.com" + href.group(1), "image": None, "list_url": list_url})
    return 10, out


def firstmgt():
    """1ST MGT: 사이트가 쓰는 공개 Sanity 질의 그대로 (GIRLS CLUB=여성, BOYS SQUAD=남성; in-town·out-of-town·up-coming).
    프로필 주소는 사이트 링크 형식 /girls-club/<이름>. 사진은 첫 modelPictures."""
    out = []
    for typ, path, gender in (("girlsClubModels", "girls-club", "여성"), ("boysSquadModels", "boys-squad", "남성")):
        for status, page in (("in-town", "in-town"), ("out-of-town", "out-of-town"), ("up-coming", "upcoming")):
            q = (f"*[_type == '{typ}' && defined(modelStats) && defined(modelPictures) && status == '{status}']"
                 "|order(orderRank) { modelName, modelStats, modelPictures }")
            res = json.loads(get("https://gvoh9rir.apicdn.sanity.io/v2021-10-21/data/query/production?query=" + urllib.parse.quote(q)))["result"]
            for m in res:
                ht = ((m.get("modelStats") or {}).get("height") or {})
                pics = (m.get("modelPictures") or {}).get("content") or []
                ref = pics[0]["asset"]["_ref"] if pics else None  # image-<id>-<WxH>-<ext>
                img = None
                if ref:
                    _, iid, size, ext = ref.split("-")
                    img = f"https://cdn.sanity.io/images/gvoh9rir/production/{iid}-{size}.{ext}"
                out.append({"name_en": clean(m["modelName"]), "gender": gender,
                            "height": int(ht["initialMeasurement"]) if ht.get("unit") == "cm" and ht.get("initialMeasurement") else None,
                            "profile_url": f"https://www.1st-mgt.kr/{path}/" + quote(m["modelName"]), "image": img,
                            "list_url": f"https://www.1st-mgt.kr/{path}/{page}"})
    return 13, out


def asset():
    """A.SSET: 사이트가 쓰는 목록 JSON(INTERNATIONAL × WOMEN/MEN × MAIN_BOARD/IMAGE)과 프로필 API(api/fashion-model-show: 성별 sex·height).
    ASIAN 보드는 공식 서버가 500 오류를 내서 이번에 못 받음."""
    build = re.search(r'"buildId":"([^"]+)"', get("https://assetseoul.com/")).group(1)
    api_hdr = dict(UA, **{"Content-Type": "application/json", "Origin": "https://assetseoul.com", "Referer": "https://assetseoul.com/"})
    out, seen = [], set()
    for gender in ("WOMEN", "MEN"):
        for cat in ("MAIN_BOARD", "IMAGE"):
            q = f"territory=INTERNATIONAL&gender={gender}&internationalCategory={cat}"
            for m in json.loads(get(f"https://assetseoul.com/_next/data/{build}/fashionModel.json?{q}"))["pageProps"]["res"]["fashionModels"]:
                if m["pk"] in seen:
                    continue
                seen.add(m["pk"])
                d = json.loads(urllib.request.urlopen(urllib.request.Request("https://assetseoul.co.kr/api/fashion-model-show",
                               data=json.dumps({"pk": m["pk"]}).encode(), headers=api_hdr), timeout=25).read())["data"]
                h = d.get("height")
                out.append({"name_en": clean(d.get("fullName") or m["fullName"]).upper(), "name_ko": clean(d.get("nameKor") or m.get("nameKor")) or None,
                            "gender": {"FEMALE": "여성", "MALE": "남성"}.get(d.get("sex")),
                            "height": int(float(h)) if h and 140 <= float(h) <= 210 else None,
                            "profile_url": f"https://assetseoul.com/fashionModel/show/{m['pk']}",
                            "image": (m.get("image") or {}).get("url"), "list_url": f"https://assetseoul.com/fashionModel?{q}"})
                time.sleep(0.3)
    return 9, out


def aile():
    """Aile Company (Wix): /women·/men 목록의 프로필 링크 → 프로필의 제목(영문), 한글 이름, Height.
    목록 사진은 HTML만으로 어느 모델 것인지 확정할 수 없어 저장하지 않음."""
    out, nav = [], {"women", "men", "model", "artist", "actor", "contact"}
    for cat, gender in (("women", "여성"), ("men", "남성")):
        list_url = f"https://www.ailecompany.com/{cat}"
        for purl in dict.fromkeys(re.findall(r'href="(https://www\.ailecompany\.com/([a-z0-9\-]+))"', get(list_url))):
            if purl[1] in nav:
                continue
            p = get(purl[0]); t = re.sub(r"(\|\s*)+", "| ", text(p))
            en = re.search(r"<title>(.*?)\s*\|\s*ailecompany</title>", p)
            ko = re.search(r"\|\s*([가-힣]{2,5})\s*\|", t)
            if en:
                out.append({"name_en": clean(en.group(1)), "name_ko": ko.group(1) if ko else None, "gender": gender,
                            "height": height_from(t), "profile_url": purl[0], "image": None, "list_url": list_url})
            time.sleep(0.4)
    return 7, out


def kin():
    """kin (Wix): 각 분류 페이지에 실린 CMS 'Models' 레코드(title·GENDER·height·IMG1·link-models-1-title)를 모음.
    사진은 그 모델 레코드의 IMG1(wix:image) → static.wixstatic.com/media/<id>."""
    out, seen = [], set()
    for sub in ("in-town", "upcoing", "image", "inter-in-town-woman", "inter-in-town-man", "inter-upcoming",
                "korea-in-town-woman", "korea-in-town-man", "korea-image", "inter-image"):
        list_url = f"https://www.kinkorea.com/models-sub/{sub}"
        h = get(list_url); j = h.find('"Models":{', h.find('"recordsByCollectionId"'))
        if j < 0:
            continue
        recs, _ = json.JSONDecoder().raw_decode(h, j + len('"Models":'))
        for r in recs.values():
            if r["_id"] in seen or r.get("_publishStatus", "PUBLISHED") != "PUBLISHED" or not r.get("link-models-1-title"):
                continue
            seen.add(r["_id"])
            img = re.match(r"wix:image://v1/([^/]+)/", r.get("IMG1") or r.get("IMG3") or "")
            ht = r.get("height")
            out.append({"name_en": clean(r.get("title")).upper(), "gender": r.get("GENDER") if r.get("GENDER") in ("여성", "남성") else None,
                        "height": int(float(ht)) if ht and re.fullmatch(r"\d{3}(\.\d)?", ht) else None,
                        "profile_url": "https://www.kinkorea.com" + r["link-models-1-title"],
                        "image": f"https://static.wixstatic.com/media/{img.group(1)}" if img else None, "list_url": list_url})
    return 15, out


def gost():
    """GOST AGENCY: http://gostagency.com 게시판 models (sca=women/men). 카드 이름 'Kang Miji (강미지)', 큰 사진(onImg), 프로필의 Height.
    (https는 연결 거부, http만 열림.) 이미 DB에 있는 Gost 모델(models.com 출처)은 한글 이름으로 짝지어 existing_id로 표시."""
    conn = site.get_db_connection(); cur = conn.cursor()
    cur.execute("SELECT model_id, model_name_ko, model_name_en FROM model WHERE agency_id=12"); rows = cur.fetchall()
    have = {r["model_name_ko"]: r["model_id"] for r in rows}; have_en = {key(r["model_name_en"]): r["model_id"] for r in rows}
    conn.close()
    out, seen = [], set()
    for cat, gender in (("women", "여성"), ("men", "남성")):
        list_url = f"http://gostagency.com/bbs/board.php?bo_table=models&sca={cat}"
        for a in re.findall(r'<a class="postLink" href="([^"]+)">(.*?)</a>', get(list_url), re.S):
            wr = re.search(r"wr_id=(\d+)", a[0]).group(1)
            nm = re.search(r"<span>\s*([^<(]+?)\s*(?:\(([^)]*)\))?\s*</span>", a[1]); img = re.search(r'class="onImg" src="([^"]+)"', a[1])
            if not nm or wr in seen:
                continue
            seen.add(wr)
            purl = f"http://gostagency.com/bbs/board.php?bo_table=models&wr_id={wr}"
            ht = re.search(r"Height\s*(\d{3})\s*cm", get(purl)); time.sleep(0.3)
            ko = clean(nm.group(2)) if nm.group(2) else None
            # 'FR ', 'CN ', 'NY ' 등은 활동 지역 표시라 이름에서 뺌 (한글 이름에는 없음)
            en = re.sub(r"^(?:FR|CN|JP|NY|LD|IT|UK|ND)\s+(?=\S)", "", clean(nm.group(1)).upper())
            out.append({"name_en": en, "name_ko": ko, "gender": gender, "height": int(ht.group(1)) if ht else None,
                        "profile_url": purl, "image": img.group(1) if img else None, "list_url": list_url,
                        "existing_id": have.get(ko) or have_en.get(key(en))})
    return 12, out


def gost_fill(models):
    """이미 있던 Gost 모델: 비어 있는 성별·키·사진 주소만 공식 값으로 채움 (사진은 image_verified=0 유지). 다른 열은 손대지 않음."""
    conn = site.get_db_connection(); cur = conn.cursor(); n = 0
    for m in models:
        if m.get("existing_id"):
            n += cur.execute("""UPDATE model SET gender=COALESCE(gender,%s), height=COALESCE(height,%s),
                                profile_image_source=IF(profile_image IS NULL, %s, profile_image_source), profile_image=COALESCE(profile_image,%s)
                                WHERE model_id=%s""", (m["gender"], m["height"], m["profile_url"], m["image"], m["existing_id"]))
    conn.close(); return n


def themodels():
    """THE MODELS: managment.php가 __pro_model.php / __uchic_model.php로 WOMEN(11/21)·MEN(12/22) 목록을 받음.
    프로필 팝업(__models_profile_view.php?idx=N)에 영문·한글 이름과 HEIGHT."""
    base, list_url = "https://www.themodels.co.kr/", "https://www.themodels.co.kr/managment.php"
    hdr = dict(UA, **{"X-Requested-With": "XMLHttpRequest", "Referer": list_url, "Content-Type": "application/x-www-form-urlencoded"})
    out = []
    for path, field, cat, gender in (("__pro_model.php", "category", 11, "여성"), ("__pro_model.php", "category", 12, "남성"),
                                     ("__uchic_model.php", "category2", 21, "여성"), ("__uchic_model.php", "category2", 22, "남성")):
        res = urllib.request.urlopen(urllib.request.Request(base + path, data=urllib.parse.urlencode({field: cat}).encode(), headers=hdr), timeout=25).read().decode("utf-8", "ignore")
        for idx in dict.fromkeys(re.findall(r"openProfile\('(\d+)'\)", res)):
            purl = f"{base}__models_profile_view.php?idx={idx}"
            pv = urllib.request.urlopen(urllib.request.Request(purl, headers=hdr), timeout=25).read().decode("utf-8", "ignore")
            nm = re.search(r'<h2 class="tit1">\s*([^<]*?)\s*<br>\s*<span>\s*([^<]*?)\s*</span>', pv)
            img = re.search(r"top_g\"><div style=\"background-image: url\('(/upload/models/images/[^']+)'", pv)
            if nm:
                out.append({"name_en": clean(nm.group(1)), "name_ko": clean(nm.group(2)) or None, "gender": gender,
                            "height": (lambda h: int(h.group(1)) if h else None)(re.search(r'HEIGHT</p>\s*<p class="t1">\s*(\d{3})', pv)), "profile_url": purl,
                            "image": urljoin(base, img.group(1)) if img else None, "list_url": list_url})
            time.sleep(0.4)
    return 17, out


import urllib.parse  # noqa: E402
AGENCIES = {"legacy": legacy, "jsagency": jsagency, "almodels": almodels, "platinum": platinum, "mdirectors": mdirectors, "themodels": themodels, "morph": morph, "firstmgt": firstmgt, "asset": asset, "aile": aile, "kin": kin, "gost": gost}


# ---------------- 등록 ----------------
def apply(agency_id, models):
    conn = site.get_db_connection(); conn.autocommit(False); cur = conn.cursor()  # 전부 성공해야 저장
    cur.execute("SELECT profile_url FROM model WHERE agency_id=%s", (agency_id,))
    have = {r["profile_url"] for r in cur.fetchall() if r["profile_url"]}
    cur.execute("SELECT * FROM model ORDER BY model_id"); before = cur.fetchall()
    added = []
    for m in models:
        names = [m.get("name_en"), m.get("name_ko")]
        if not any(names):
            continue  # 이름이 없는 카드 (예: COMING SOON 표시만 있는 경우)
        if m.get("existing_id"):
            continue  # 이미 있는 모델 (gost_fill이 빈 칸만 채움)
        if m["profile_url"] in have:
            continue  # 이미 등록된 같은 사람 (공식 프로필 주소 기준)
        cur.execute("""INSERT INTO model (agency_id, affiliation_status, affiliation_source, affiliation_checked, model_name, model_name_ko,
                       model_name_en, name_source, name_verified, gender, height, profile_image, profile_image_source, image_verified, profile_url)
                       VALUES (%s,'current',%s,%s,%s,%s,%s,%s,1,%s,%s,%s,%s,0,%s)""",
                    (agency_id, m["list_url"], date.today(), m.get("name_en") or m.get("name_ko"), m.get("name_ko"), m.get("name_en"),
                     m["profile_url"], m.get("gender"), m.get("height"), m.get("image"), m["profile_url"] if m.get("image") else None, m["profile_url"]))
        added.append(cur.lastrowid)
        have.add(m["profile_url"])
    cur.execute("SELECT * FROM model WHERE model_id NOT IN (%s) ORDER BY model_id" % (",".join(map(str, added)) or "0"))
    if json.dumps(cur.fetchall(), default=str) != json.dumps(before, default=str):
        conn.rollback(); conn.close(); raise AssertionError("기존 모델 데이터가 바뀜 — 되돌림")
    conn.commit(); conn.close()
    return added


if __name__ == "__main__":
    name = sys.argv[1]
    agency_id, models = AGENCIES[name]()
    # 같은 이름이 목록에 두 번 나오면 하나만 (예: 여러 분류에 실린 경우)
    seen, uniq, dup = set(), [], []
    for m in models:
        k = m["profile_url"]
        (dup if k in seen else uniq).append(m); seen.add(k)
    ok_img = sum(1 for m in uniq[:5] if m.get("image") and image_ok(m["image"]))
    json.dump(uniq, open(os.path.join(OUT, f"{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from collections import Counter
    print(f"[{name}] 모델 {len(uniq)}명 (목록 중복 {len(dup)}) 성별 {dict(Counter(m.get('gender') for m in uniq))} "
          f"키 확인 {sum(1 for m in uniq if m.get('height'))} 사진 주소 {sum(1 for m in uniq if m.get('image'))} (앞 5장 중 열림 {ok_img})")
    for m in uniq[:4]:
        print("  ", m)
    if dup:
        print("   목록 중복:", [d.get("name_en") or d.get("name_ko") for d in dup][:10])
    if "--apply" in sys.argv:
        added = apply(agency_id, uniq)
        if name == "gost":
            print(f"   기존 Gost 모델 빈 칸 채움 {gost_fill(uniq)}건")
        print(f"   DB 등록 {len(added)}명 (기존 모델 데이터 변경 없음 확인)")
