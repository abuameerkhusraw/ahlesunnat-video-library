# Ahl-e-Sunnat Videos — by Abu Ameer Khusraw

A free, static index of videos by trusted Ahl-e-Sunnat scholars, arranged by topic:

- **Aqaid-e-Ahlesunnat** (beliefs)
- **Masail-e-Shariyya** (fiqh rulings)
- **Tasawwuf** (sound Sufism)
- **Darsiyat** (lessons on classical books, in lesson order, from saved playlists)
- Other talks (tafseer, hadith, seerah/history, general bayans)

Nothing is downloaded or re-uploaded. Each video plays through YouTube's own embedded player (or opens on YouTube), so views count on the original channel.

## Files

- `index.html` – the whole site (search, topic and sub-topic filters, channel filter, paging, player dialog)
- `data.json` – the video index: channels, categories and rows of `[videoId, title, channelIndex, published, length, category, subCategory, isLiveStream]`
- `tools/classify.py` – builds `data.json` from a raw channel dump by matching title keywords to topics

## Updating

1. Collect the channels' video lists into `raw.json` (`{channelId: {name, vids: [{id, t, d, l, k}]}}`).
2. Run `python3 tools/classify.py raw.json data.json`.
3. Commit and push; GitHub Pages republishes automatically.

To add a channel or a darsiyat playlist later, list it under `pending` in `data.json` (`{"kind": "channel", "id": "UC..."}` or `{"kind": "playlist", "id": "PL...", "book": "Book name"}`). The daily workflow then fetches its full video list once with `tools/backfill.py` (yt-dlp) and follows it from then on. Removed channels go in `blocked` so they never come back.

Topic sorting is keyword-based, so some videos may land in the wrong section; fix by editing the keyword lists in `tools/classify.py`.

Lessons by subject: a video whose title names a classical book and looks like a lesson (for example "Noor-ul-Idah Lesson 12") goes to the category `duroos`, with its subject (فن) as the sub-category. Darsiyat books are grouped by subject through `fann` in `data.json` (`{book name: subject}`). The rules are in `tools/fann.py`; new videos and new books are sorted by them automatically. To move a book to another subject, change its entry in `fann`.

Facebook reels: their thumbnails are stored in `thumbs/fb/` because Facebook's image links expire. After adding reels, run the "Facebook reel thumbnails" workflow (Actions tab) to fetch the missing ones; reels without a saved picture show their title on a coloured card.
