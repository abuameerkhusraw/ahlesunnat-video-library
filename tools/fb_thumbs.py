"""Save thumbnails for the Facebook reels in data.json as small JPEGs in thumbs/fb/<videoId>.jpg,
plus each Facebook page's profile picture as thumbs/fb/page_<pageId>.jpg.

Facebook's own image links expire after a few days, so the pictures are stored in the repository
and the site loads them from there. Runs on GitHub Actions (needs yt-dlp and Pillow):
    python3 tools/fb_thumbs.py [limit]
Only reels without a saved picture are fetched, so it can be run again safely.
"""
import io
import json
import os
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

OUT = "thumbs/fb"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}


def save(url, path, width):
    req = urllib.request.Request(url, headers=UA)
    data = urllib.request.urlopen(req, timeout=30).read()
    im = Image.open(io.BytesIO(data)).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)))
    im.save(path, "JPEG", quality=72, optimize=True)


def reel(vid):
    path = f"{OUT}/{vid}.jpg"
    if os.path.exists(path):
        return "have"
    try:
        p = subprocess.run(["yt-dlp", "-J", "--skip-download", "--no-warnings", f"https://www.facebook.com/reel/{vid}"],
                           capture_output=True, text=True, timeout=90)
        info = json.loads(p.stdout or "null")
        if not isinstance(info, dict):
            raise RuntimeError((p.stderr or "no info").strip().splitlines()[-1][:160])
        url = info.get("thumbnail") or max(info.get("thumbnails") or [{}], key=lambda t: t.get("width") or 0).get("url")
        if not url:
            raise RuntimeError("no thumbnail in info")
        save(url, path, 360)
        return "ok"
    except Exception as e:  # noqa: BLE001
        print(f"  {vid}: {e}")
        return "fail"


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    os.makedirs(OUT, exist_ok=True)
    d = json.load(open("data.json", encoding="utf-8"))
    for c in d["channels"]:
        if c.get("fb"):
            path = f"{OUT}/page_{c['fb']}.jpg"
            if not os.path.exists(path):
                try:
                    save(f"https://graph.facebook.com/{c['fb']}/picture?type=large", path, 176)
                    print(f"page picture saved: {c['name']}")
                except Exception as e:  # noqa: BLE001
                    print(f"page picture failed: {c['name']}: {e}")
    ids = []
    for r in d["v"]:
        if len(r) > 10 and r[10] == "fb":
            vid = r[0][3:]
            if vid not in ids and not os.path.exists(f"{OUT}/{vid}.jpg"):
                ids.append(vid)
    if limit:
        ids = ids[:limit]
    print(f"{len(ids)} reels to fetch")
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(reel, ids))
    print({k: res.count(k) for k in set(res)})


if __name__ == "__main__":
    main()
