"""One-time full fetch for newly added channels and darsiyat playlists.

The daily RSS update only sees each channel's latest 15 videos, so a channel or playlist
added to the library needs its whole video list fetched once. Put it in data.json under
"pending", e.g.
    {"kind": "channel", "id": "UC..."}      (or the channel's handle: "@name")
    {"kind": "playlist", "id": "PL...", "book": "Book name shown in Darsiyat"}
and the daily workflow runs this script (needs yt-dlp) before tools/update.py.
Finished items are removed from "pending"; an item that fails stays for the next run.
Run from the repository root:  python3 tools/backfill.py
"""
import datetime
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from classify import classify, EXCLUDE, own_talk_excluded  # noqa: E402
from fann import book_fann  # noqa: E402

DATA = "data.json"


def ytdlp(url):
    cmd = ["yt-dlp", "--flat-playlist", "-J", "--no-warnings", "--ignore-errors",
           "--extractor-args", "youtubetab:approximate_date", url]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if not r.stdout.strip():
        raise RuntimeError((r.stderr or "no output").strip()[-400:])
    info = json.loads(r.stdout)
    if not isinstance(info, dict):
        raise RuntimeError((r.stderr or "empty result").strip()[-400:])
    return info


def length(sec):
    if not sec:
        return ""
    sec = int(sec)
    h, m, s = sec // 3600, sec // 60 % 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def date(e):
    ud = e.get("upload_date")
    if ud and len(ud) == 8:
        return f"{ud[:4]}-{ud[4:6]}-{ud[6:]}"
    ts = e.get("timestamp") or e.get("release_timestamp")
    if ts:
        return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).date().isoformat()
    return ""


def avatar(info):
    best = ""
    for t in info.get("thumbnails") or []:
        u = t.get("url") or ""
        if "yt3." in u and t.get("id") in ("avatar_uncropped", "avatar"):
            return u
        if "yt3." in u and not best:
            best = u
    return best


def channel_index(d, cid, name="", av="", core=0):
    for i, c in enumerate(d["channels"]):
        if c["id"] == cid:
            if core:
                c["core"] = 1
            if av and not c.get("av"):
                c["av"] = av
            return i
    d["channels"].append({"id": cid, "name": name or cid, "n": 0, "av": av, "core": core})
    return len(d["channels"]) - 1


def entries(info):
    out = []
    for e in info.get("entries") or []:
        if e and e.get("_type") == "playlist":  # a channel page split into tabs
            out += entries(e)
        elif e and e.get("id") and len(e["id"]) == 11:
            out.append(e)
    return out


def do_channel(d, item, main_ids):
    cid = item["id"]
    base = f"https://www.youtube.com/{cid}" if cid.startswith("@") else f"https://www.youtube.com/channel/{cid}"
    vids, info = [], None
    for tab in ("videos", "streams"):
        try:
            got = ytdlp(f"{base}/{tab}")
        except Exception as ex:
            print(f"  {cid}/{tab}: {ex}")
            continue
        info = info or got
        vids += [(e, tab == "streams") for e in entries(got)]
    if not vids:  # channel without those tabs: read the whole channel page (shorts are skipped below)
        got = ytdlp(base)
        info = info or got
        vids = [(e, False) for e in entries(got)]
    if not vids:
        raise RuntimeError("no videos found")
    if cid.startswith("@"):  # a handle: use the channel's real id from here on
        cid = info.get("channel_id") or ""
        if not cid.startswith("UC"):
            raise RuntimeError(f"could not find the channel id for {item['id']}")
        if cid in set(d.get("blocked", [])):
            print(f"  {item['id']} is blocked; skipped")
            return []
    name = (info.get("channel") or info.get("uploader") or info.get("title") or cid).removesuffix(" - Videos")
    ci = channel_index(d, cid, name, avatar(info), core=1)
    rows = []
    for e, live in vids:
        t = (e.get("title") or "").strip()
        if e["id"] in main_ids or not t or EXCLUDE.search(t) or own_talk_excluded(t) or "/shorts/" in (e.get("url") or ""):
            continue
        cat, sub = classify(t, d["channels"][ci]["name"])
        rows.append([e["id"], t, ci, date(e), length(e.get("duration")), cat, sub, 1 if live or e.get("live_status") == "was_live" else 0])
        main_ids.add(e["id"])
    print(f"  channel {d['channels'][ci]['name']}: {len(rows)} videos")
    return rows


def do_playlist(d, item, main_ids):
    info = ytdlp(f"https://www.youtube.com/playlist?list={item['id']}")
    book = item.get("book") or info.get("title") or item["id"]
    owner = info.get("channel_id") or info.get("uploader_id") or ""
    oi = channel_index(d, owner, info.get("channel") or info.get("uploader") or "") if owner.startswith("UC") else None
    blocked = set(d.get("blocked", []))
    have = {r[0] for r in d["v"] if r[5] == "darsiyat" and r[6] == book}
    order = max([r[8] for r in d["v"] if r[5] == "darsiyat" and r[6] == book] or [0])
    rows = []
    for e in entries(info):
        t = (e.get("title") or "").strip()
        ch = e.get("channel_id") or owner
        if not t or t in ("[Private video]", "[Deleted video]") or e["id"] in have or ch in blocked or own_talk_excluded(t):
            continue
        ci = channel_index(d, ch, e.get("channel") or "") if ch.startswith("UC") else oi
        if ci is None:
            continue
        order += 1
        rows.append([e["id"], t, ci, date(e), length(e.get("duration")), "darsiyat", book, 0, order, 1 if e["id"] in main_ids else 0])
        have.add(e["id"])
    if not rows:
        raise RuntimeError("no lessons found")
    if book not in d["subs"]["darsiyat"]:
        d["subs"]["darsiyat"].append(book)
    d.setdefault("plids", {})[book] = item["id"]
    if book not in d.setdefault("fann", {}):
        d["fann"][book] = book_fann(book, [r[1] for r in rows])
    print(f"  playlist {book}: {len(rows)} lessons")
    return rows


def main():
    d = json.load(open(DATA, encoding="utf-8"))
    pending = d.get("pending") or []
    if not pending:
        print("nothing pending")
        return
    main_ids = {r[0] for r in d["v"] if r[5] != "darsiyat"}
    left, new_rows = [], []
    for item in pending:
        try:
            new_rows += (do_channel if item["kind"] == "channel" else do_playlist)(d, item, main_ids)
        except Exception as ex:
            print(f"  failed {item}: {ex}")
            left.append(item)
    d["v"] = new_rows + d["v"]
    counts = {}
    for r in d["v"]:
        counts[r[2]] = counts.get(r[2], 0) + 1
    for i, c in enumerate(d["channels"]):
        c["n"] = counts.get(i, 0)
    if left:
        d["pending"] = left
    else:
        d.pop("pending", None)
    json.dump(d, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"backfill added {len(new_rows)} videos; {len(left)} item(s) still pending; total {len(d['v'])}")


if __name__ == "__main__":
    main()
