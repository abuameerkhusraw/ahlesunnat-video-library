"""Save thumbnails for the Facebook reels in data.json as small JPEGs in thumbs/fb/<videoId>.jpg.

Facebook's own image links expire after a few days, so the pictures are stored in the repository
and the site loads them from there. Runs on GitHub Actions (needs yt-dlp and Pillow):
    python3 tools/fb_thumbs.py [limit]
Only reels without a saved picture are fetched, so it can be run again safely.
Reels added with the placeholder title "Reel" also get their caption as the title and are sorted into a topic.
"""
import io
import re
import json
import os
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from classify import classify, EXCLUDE  # noqa: E402

OUT = "thumbs/fb"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}


def save(url, path, width):
    req = urllib.request.Request(url, headers=UA)
    data = urllib.request.urlopen(req, timeout=30).read()
    im = Image.open(io.BytesIO(data)).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)))
    im.save(path, "JPEG", quality=72, optimize=True)


TITLES = {}


def caption(info):
    text = (info.get("description") or "").strip() or (info.get("title") or "").strip()
    text = re.sub(r"^[\d.,KM]+\s*views?\s*·\s*[\d.,KM]+\s*reactions?\s*\|\s*", "", text)
    line = next((l.strip() for l in text.splitlines() if l.strip()), "")
    line = re.sub(r"\s*\|\s*[^|]*$", "", line) if line.count("|") else line
    line = re.sub(r"\s*#\S+", "", line).strip(" .،-۔")
    return line[:150].rsplit(" ", 1)[0] + "…" if len(line) > 150 else line


def reel(vid, need_title=False):
    path = f"{OUT}/{vid}.jpg"
    if os.path.exists(path) and not need_title:
        return "have"
    try:
        p = subprocess.run(["yt-dlp", "-J", "--skip-download", "--no-warnings", f"https://www.facebook.com/reel/{vid}"],
                           capture_output=True, text=True, timeout=90)
        info = json.loads(p.stdout or "null")
        if not isinstance(info, dict):
            raise RuntimeError((p.stderr or "no info").strip().splitlines()[-1][:160])
        if need_title:
            TITLES[vid] = caption(info)
        if os.path.exists(path):
            return "ok"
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
    ids, untitled = [], set()
    for r in d["v"]:
        if len(r) > 10 and r[10] == "fb":
            vid = r[0][3:]
            if r[1] == "Reel":
                untitled.add(vid)
            if vid not in ids and (vid in untitled or not os.path.exists(f"{OUT}/{vid}.jpg")):
                ids.append(vid)
    if limit:
        ids = ids[:limit]
    print(f"{len(ids)} reels to fetch, {len(untitled)} need a title")
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda v: reel(v, v in untitled), ids))
    print({k: res.count(k) for k in set(res)})
    if TITLES:
        keep = []
        for r in d["v"]:
            vid = r[0][3:] if r[0].startswith("fb_") else None
            if vid in TITLES and TITLES[vid]:
                t = TITLES[vid]
                if EXCLUDE.search(t):
                    d["channels"][r[2]]["n"] -= 1
                    continue
                r[1] = t
                r[5], r[6] = classify(t, d["channels"][r[2]]["name"])
            keep.append(r)
        d["v"] = keep
        json.dump(d, open("data.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"titled {sum(1 for t in TITLES.values() if t)} reels")


if __name__ == "__main__":
    main()
