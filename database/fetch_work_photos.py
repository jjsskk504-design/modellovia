"""캠페인·화보 사진: 각 작업의 models.com 작업 페이지 첫 번째 대표 이미지 (사용자 허락 확인, 2026-11-24)"""
import os, re, sys, time, urllib.request
PROJECT = r"C:\Users\jjssk\Downloads\model_find_project"
os.chdir(PROJECT); sys.path.insert(0, PROJECT)
import app as site

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36"}
conn = site.get_db_connection()
with conn.cursor() as cur:
    cur.execute("SELECT event_id, source_url FROM fashion_event WHERE activity_type <> 'runway' AND image_verified = 0 ORDER BY event_id")
    rows = cur.fetchall()

picks, missing = {}, []
for r in rows:
    try:
        h = urllib.request.urlopen(urllib.request.Request(r["source_url"], headers=UA), timeout=25).read().decode("utf-8", "ignore")
    except Exception as e:
        missing.append((r["event_id"], str(e)[:60]))
        continue
    slider = h.split('class="workSlider', 1)
    # 슬라이더 첫 칸 = 이 작업 페이지의 대표 이미지
    m = re.search(r'https://i\.mdel\.net/i/db/\d{4}/\d+/\d+/\d+-800w\.jpg', slider[1]) if len(slider) == 2 else None
    if m:
        picks[r["event_id"]] = m.group(0)
    else:
        missing.append((r["event_id"], "no image"))
    time.sleep(6)

q = conn.escape
out = ["""-- 캠페인·화보 사진 (2026-11-24). 사용 허락은 사용자가 확인.
-- 각 작업의 models.com 작업 페이지에 공개된 첫 번째 이미지를 주소로 표시 (파일 저장 안 함).
-- image_source = models.com 작업 페이지, image_credit = 매체·브랜드 / 사진가.
"""]
with conn.cursor() as cur:
    cur.execute("SELECT event_id, brand, photographer, source_url FROM fashion_event WHERE event_id IN (%s)" % ",".join(str(i) for i in picks) if picks else "SELECT 1 WHERE 0")
    meta = {r["event_id"]: r for r in cur.fetchall()}
for eid, img in picks.items():
    m = meta[eid]
    credit = m["brand"] + (f" / {m['photographer']}" if m["photographer"] else "")
    out.append(f"UPDATE fashion_event SET image_path = {q(img)}, image_source = {q(m['source_url'])}, image_credit = {q(credit[:150])}, "
               f"image_official = 0, image_verified = 1 WHERE event_id = {eid} AND image_verified = 0;")
open(os.path.join(PROJECT, "database", "migrations", "2026-11-24_work_photos.sql"), "a", encoding="utf-8").write("\n".join(out) + "\n")
with conn.cursor() as cur:
    for s in out[1:]:
        cur.execute(s.rstrip(";"))
    conn.commit()
    cur.execute("SELECT activity_type, SUM(image_verified) n, COUNT(*) total FROM fashion_event GROUP BY activity_type")
    print(cur.fetchall())
conn.close()
print("picked", len(picks), "missing", missing)
