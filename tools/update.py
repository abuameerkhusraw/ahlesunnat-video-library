"""Auto update (every few minutes): add new uploads from every YouTube channel and darsiyat playlist in data.json.

Uses YouTube's public RSS feeds (no API key), which list each channel's / playlist's
latest 15 videos. New videos are sorted into topics with the same keyword rules as
tools/classify.py. Run from the repository root:  python3 tools/update.py
"""
import datetime
import json
import os
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(__file__))
from classify import classify, EXCLUDE, own_talk_excluded  # noqa: E402

NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "media": "http://search.yahoo.com/mrss/"}
DATA = "data.json"


def feed(kind, ident):
    url = f"https://www.youtube.com/feeds/videos.xml?{kind}={ident}"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (ahlesunnat-video-library updater)"})
            with urllib.request.urlopen(req, timeout=20) as r:
                root = ET.fromstring(r.read())
            out = []
            for e in root.findall("a:entry", NS):
                vid = e.findtext("yt:videoId", default="", namespaces=NS)
                title = (e.findtext("a:title", default="", namespaces=NS) or "").strip()
                pub = (e.findtext("a:published", default="", namespaces=NS) or "")[:10]
                ch = e.findtext("yt:channelId", default="", namespaces=NS)
                if vid:
                    out.append({"id": vid, "t": title, "d": pub, "ch": ch, "short": "/shorts/" in (e.find("a:link", NS).get("href", "") if e.find("a:link", NS) is not None else "")})
            return out
        except Exception as ex:  # network hiccup or removed channel/playlist
            if attempt == 2:
                print(f"  skip {kind}={ident}: {ex}")
                return []
            time.sleep(2 + attempt * 3)


def fill_lengths(rows, limit=40):
    """Videos from the RSS feeds come without their length; read it from each watch page
    (a few dozen per run, so the list shows every video's length within a few hours)."""
    import random
    import re
    todo = [r for r in rows if not r[4] and not r[7] and not (len(r) > 10 and r[10] == "fb")]
    random.shuffle(todo)
    todo = todo[:limit]

    def one(r):
        try:
            req = urllib.request.Request(f"https://www.youtube.com/watch?v={r[0]}&hl=en",
                                         headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"})
            html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
            m = re.search(r'"lengthSeconds":"(\d+)"', html)
            sec = int(m.group(1)) if m else 0
            if sec:
                h, mi, se = sec // 3600, sec // 60 % 60, sec % 60
                r[4] = f"{h}:{mi:02d}:{se:02d}" if h else f"{mi}:{se:02d}"
                return 1
        except Exception:
            pass
        return 0

    with ThreadPoolExecutor(8) as ex:
        done = sum(ex.map(one, todo))
    print(f"video lengths filled: {done} of {len(todo)} tried")


def main():
    d = json.load(open(DATA, encoding="utf-8"))
    rows = d["v"]
    have = {r[0] for r in rows}
    dars_have = {(r[6], r[0]) for r in rows if r[5] == "darsiyat"}
    main_ids = {r[0] for r in rows if r[5] != "darsiyat"}
    added = 0
    new_rows = []
    blocked = set(d.get("blocked", []))

    # read every feed at once (in parallel) so a run takes seconds, then process them in order
    wanted = [("channel_id", c["id"]) for c in d["channels"]
              if c["id"].startswith("UC") and c.get("core") and c["id"] not in blocked]
    wanted += [("playlist_id", plid) for plid in d.get("plids", {}).values()]
    with ThreadPoolExecutor(12) as pool:
        feeds = dict(zip(wanted, pool.map(lambda w: feed(*w), wanted)))

    # 1) channels
    for ci, c in enumerate(d["channels"]):
        cid = c["id"]
        # only channels on the approved list; owners of single darsiyat lessons are not followed
        if not cid.startswith("UC") or not c.get("core") or cid in blocked:
            continue
        for v in feeds.get(("channel_id", cid), []):
            if v["id"] in main_ids or v["short"] or not v["t"] or EXCLUDE.search(v["t"]) or own_talk_excluded(v["t"]):
                continue
            cat, sub = classify(v["t"], c["name"])
            new_rows.append([v["id"], v["t"], ci, v["d"], "", cat, sub, 0])
            main_ids.add(v["id"])
            have.add(v["id"])
            c["n"] = c.get("n", 0) + 1
            added += 1

    # 2) darsiyat playlists: new lessons go to the end of the book, in feed order
    cindex = {c["id"]: i for i, c in enumerate(d["channels"])}
    for title, plid in d.get("plids", {}).items():
        lessons = [r for r in rows if r[5] == "darsiyat" and r[6] == title]
        if not lessons:
            continue
        order = max(r[8] for r in lessons)
        items = feeds.get(("playlist_id", plid), [])
        book_channels = {d["channels"][r[2]]["id"] for r in lessons}
        # a new lesson must come from a channel already teaching this book (keeps stray clips out)
        fresh = [v for v in items if (title, v["id"]) not in dars_have and v["t"] and v["ch"] in book_channels and v["ch"] not in blocked and not own_talk_excluded(v["t"])]
        for v in reversed(fresh):  # feed is newest first
            ci = cindex.get(v["ch"], lessons[0][2])
            order += 1
            new_rows.append([v["id"], v["t"], ci, v["d"], "", "darsiyat", title, 0, order, 1 if v["id"] in main_ids else 0])
            dars_have.add((title, v["id"]))
            added += 1

    if added:
        d["v"] = new_rows + rows
    try:
        fill_lengths(d["v"])
    except Exception as e:
        print("video lengths skipped:", e)
    d["updated"] = datetime.date.today().isoformat()
    json.dump(d, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"added {added} new videos; total {len(d['v'])}")


if __name__ == "__main__":
    main()
