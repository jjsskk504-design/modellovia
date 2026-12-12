"""모델 지원서 PDF (컴카드 + 지원 메시지 + 포트폴리오) 만들기.

Pillow만 사용: A4 페이지를 200dpi 이미지로 그려 여러 쪽 PDF로 저장한다.
shortcut: 글자가 이미지로 들어가 PDF에서 글자 선택·검색이 안 됨, 필요해지면 reportlab(벡터 글자)로 교체.
사진은 원본 비율 그대로(잘라내거나 늘리지 않음) 칸 안에 맞춘다. 비어 있는 프로필 항목은 넣지 않는다.
"""
import io
import os
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps

DPI = 200
W, H = 1654, 2339            # A4 @ 200dpi
M = 120                      # 바깥 여백
INK, MUTED, LINE, PAPER = (17, 17, 17), (120, 120, 116), (210, 210, 205), (255, 255, 255)
FONT_DIR = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def _font(names, size, weight=None):
    for name in names:
        path = os.path.join(FONT_DIR, name)
        if os.path.isfile(path):
            f = ImageFont.truetype(path, size)
            if weight:
                try:
                    f.set_variation_by_axes([weight])
                except (OSError, AttributeError):
                    pass
            return f
    raise RuntimeError("PDF에 쓸 한글 글꼴(맑은 고딕 또는 Noto Sans KR)을 찾지 못했습니다.")


SANS = ["malgun.ttf", "NotoSansKR-VF.ttf"]
SANS_B = ["malgunbd.ttf", "NotoSansKR-VF.ttf"]
SERIF = ["NotoSerifKR-VF.ttf", "malgunbd.ttf"]


def fonts():
    return {
        "title": _font(SERIF, 96, 700), "title_s": _font(SERIF, 70, 700),
        "ko": _font(SANS, 40), "label": _font(SANS_B, 22), "value": _font(SANS_B, 40),
        "head": _font(SANS_B, 26), "body": _font(SANS, 30), "small": _font(SANS, 22),
    }


def _spaced(text):
    return " ".join(text.upper())


def wrap(draw, text, font, width):
    """글자 폭 기준 줄바꿈 (띄어쓰기 우선, 긴 단어/한글은 글자 단위)"""
    lines = []
    for para in (text or "").split("\n"):
        line = ""
        for word in re.split(r"(\s+)", para):
            trial = line + word
            if draw.textlength(trial, font=font) <= width:
                line = trial
                continue
            if line.strip():
                lines.append(line.rstrip())
            line = word.lstrip()
            while draw.textlength(line, font=font) > width:  # 한 단어가 너무 길면 글자 단위로 자름
                cut = len(line)
                while cut > 1 and draw.textlength(line[:cut], font=font) > width:
                    cut -= 1
                lines.append(line[:cut])
                line = line[cut:]
        lines.append(line.rstrip())
    return lines


def fit(img, box_w, box_h):
    """비율 유지(contain): 잘림·찌그러짐 없이 칸 안에 들어가는 크기"""
    scale = min(box_w / img.width, box_h / img.height)
    return img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)


def load_photo(path):
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, PAPER)
        bg.paste(img, mask=img.split()[-1])
        return bg
    return img.convert("RGB")


class Doc:
    def __init__(self, agency_name, contact, applicant):
        self.pages, self.f = [], fonts()
        self.agency, self.contact, self.applicant = agency_name, contact, applicant

    def new_page(self, section):
        page = Image.new("RGB", (W, H), PAPER)
        d = ImageDraw.Draw(page)
        d.text((M, M - 40), _spaced("Model Application"), font=self.f["label"], fill=MUTED)
        right = _spaced(section)
        d.text((W - M - d.textlength(right, font=self.f["label"]), M - 40), right, font=self.f["label"], fill=MUTED)
        d.line((M, M, W - M, M), fill=INK, width=2)
        self.pages.append(page)
        return page, d

    def finish(self):
        total = len(self.pages)
        for i, page in enumerate(self.pages, 1):
            d = ImageDraw.Draw(page)
            y = H - M + 30
            d.line((M, y - 24, W - M, y - 24), fill=LINE, width=1)
            left = f"{self.applicant}  ·  {self.contact}" if self.contact else self.applicant
            d.text((M, y), left, font=self.f["small"], fill=MUTED)
            right = f"TO {self.agency.upper()}  ·  {i} / {total}"
            d.text((W - M - d.textlength(right, font=self.f["small"]), y), right, font=self.f["small"], fill=MUTED)

    def text_block(self, d, page_ref, y, heading, text, section):
        """제목 + 여러 줄 글. 쪽이 넘치면 새 쪽에서 이어 쓴다."""
        f = self.f
        if y + 160 > H - M - 80:
            page_ref[0], d = self.new_page(section)
            y = M + 70
        d.text((M, y), _spaced(heading), font=f["head"], fill=INK)
        y += 58
        for line in wrap(d, text, f["body"], W - 2 * M):
            if y + 46 > H - M - 80:
                page_ref[0], d = self.new_page(section)
                y = M + 70
            d.text((M, y), line, font=f["body"], fill=INK)
            y += 48
        return d, y + 50


def build_pdf(facts, agency_name, message, profile_photo_path, portfolio_paths, contact_email):
    """facts: app.profile_facts 결과. 반환: PDF 바이트"""
    name_en = (facts.get("name_en") or "").strip()
    name_ko = (facts.get("name") or "").strip()
    doc = Doc(agency_name, contact_email, name_en.upper() or name_ko)
    f = doc.f

    # ---- 1쪽: 컴카드 ----
    page, d = doc.new_page("Comp card")
    top = M + 70
    text_x = M
    if profile_photo_path:
        photo = fit(load_photo(profile_photo_path), 820, 1100)
        page.paste(photo, (M, top))
        text_x = M + 820 + 80
    col_w = W - M - text_x
    y = top
    title = name_en.upper() or name_ko
    tfont = f["title"] if d.textlength(title.split(" ")[0], font=f["title"]) <= col_w else f["title_s"]
    for line in wrap(d, title, tfont, col_w):
        d.text((text_x, y), line, font=tfont, fill=INK)
        y += tfont.size + 14
    if name_en and name_ko:
        d.text((text_x, y + 30), name_ko, font=f["ko"], fill=MUTED)
        y += 96
    y += 50
    d.line((text_x, y, W - M, y), fill=INK, width=2)
    y += 36
    stats = [("Height", facts.get("height"), "cm"), ("Weight", facts.get("weight"), "kg"), ("Bust", facts.get("bust"), "cm"),
             ("Waist", facts.get("waist"), "cm"), ("Hips", facts.get("hip"), "cm"), ("Shoes", facts.get("shoes"), "mm")]
    for label, value, unit in stats:
        if value in (None, "", "-"):
            continue
        d.text((text_x, y + 12), _spaced(label), font=f["label"], fill=MUTED)
        val = f"{value} {unit}"
        d.text((W - M - d.textlength(val, font=f["value"]), y), val, font=f["value"], fill=INK)
        y += 74
        d.line((text_x, y - 14, W - M, y - 14), fill=LINE, width=1)

    # 아래쪽: 기본 정보 (입력된 것만)
    info = [("Gender", facts.get("gender")), ("Birth year", facts.get("birth_year")), ("Nationality", facts.get("nationality")),
            ("Regions", facts.get("regions")), ("Languages", facts.get("languages")), ("Experience", facts.get("experience")),
            ("Fields", facts.get("fields")), ("Direction", facts.get("direction"))]
    info = [(k, str(v)) for k, v in info if v not in (None, "")]
    y = max(y, top + (1100 if profile_photo_path else 0)) + 70
    half = (W - 2 * M - 60) // 2
    col = 0
    row_y = y
    for label, value in info:
        x = M + col * (half + 60)
        lines = wrap(d, value, f["body"], half)[:3]
        d.text((x, row_y), _spaced(label), font=f["label"], fill=MUTED)
        for i, line in enumerate(lines):
            d.text((x, row_y + 38 + i * 42), line, font=f["body"], fill=INK)
        if col == 1:
            row_y += 38 + 42 * 3 + 20
        col = 1 - col
        if row_y > H - M - 220:
            break

    # ---- 2쪽: 지원 메시지 · 자기소개 ----
    ref = [None]
    ref[0], d = doc.new_page("Message")
    y = M + 70
    d, y = doc.text_block(d, ref, y, "Application message", message, "Message")
    if facts.get("intro"):
        d, y = doc.text_block(d, ref, y, "About me", facts["intro"], "Message")
    if facts.get("direction"):
        d, y = doc.text_block(d, ref, y, "Direction", facts["direction"], "Message")

    # ---- 포트폴리오: 한 쪽에 2장 (둘 다 세로 사진이면 좌우, 아니면 위아래) ----
    for i in range(0, len(portfolio_paths), 2):
        imgs = [load_photo(p) for p in portfolio_paths[i:i + 2]]
        page, d = doc.new_page("Portfolio")
        area_top, area_h, area_w = M + 70, H - 2 * M - 160, W - 2 * M
        side_by_side = len(imgs) == 2 and all(im.height >= im.width for im in imgs)
        for j, im in enumerate(imgs):
            if len(imgs) == 1:
                box = (M, area_top, area_w, area_h)
            elif side_by_side:
                bw = (area_w - 40) // 2
                box = (M + j * (bw + 40), area_top, bw, area_h)
            else:
                bh = (area_h - 40) // 2
                box = (M, area_top + j * (bh + 40), area_w, bh)
            small = fit(im, box[2], box[3])
            page.paste(small, (box[0] + (box[2] - small.width) // 2, box[1] + (box[3] - small.height) // 2))

    doc.finish()
    out = io.BytesIO()
    doc.pages[0].save(out, "PDF", resolution=DPI, save_all=True, append_images=doc.pages[1:], quality=90,
                      title=f"Model Application - {doc.applicant} - {agency_name}", author=doc.applicant)
    return out.getvalue()


def pdf_filename(name_en, name_ko, agency_name):
    """예: KANG_JAESEOK_M_Directors_Model_Profile.pdf (영문 이름이 없으면 Model_Profile_에이전시.pdf)"""
    safe = lambda s: re.sub(r"[^A-Za-z0-9]+", "_", s or "").strip("_")
    agency = safe(agency_name) or "Agency"
    person = safe((name_en or "").upper())
    return f"{person}_{agency}_Model_Profile.pdf" if person else f"Model_Profile_{agency}.pdf"


assert pdf_filename("Kang Jaeseok", "강재석", "M Directors") == "KANG_JAESEOK_M_Directors_Model_Profile.pdf"
assert pdf_filename("", "강재석", "1ST MGT") == "Model_Profile_1ST_MGT.pdf"
