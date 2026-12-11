"""Turn relative upload times captured on the snapshot day ("1 hour ago", "Streamed 3 years ago")
into absolute dates (YYYY-MM-DD), so the site can show the age as of today and sort correctly."""
import datetime, json, re, sys

SNAPSHOT = datetime.date(2026, 12, 8)  # day the first video lists were collected
UNIT_DAYS = {"second": 0, "minute": 0, "hour": 0, "day": 1, "week": 7, "month": 30.44, "year": 365.25}
RX = re.compile(r"(\d+)\s*(second|minute|hour|day|week|month|year|sec|min|hr|mo|h|d|w|y)s?\b", re.I)
SHORT = {"sec": "second", "min": "minute", "hr": "hour", "h": "hour", "d": "day", "w": "week", "mo": "month", "y": "year"}


def to_date(text):
    m = RX.search(text or "")
    if not m:
        return None
    n, u = int(m.group(1)), m.group(2).lower()
    u = SHORT.get(u, u)
    return (SNAPSHOT - datetime.timedelta(days=round(n * UNIT_DAYS[u]))).isoformat()


def main(path):
    d = json.load(open(path, encoding="utf-8"))
    fixed = 0
    for r in d["v"]:
        if r[3] and not re.match(r"^\d{4}-\d\d-\d\d$", str(r[3])):
            iso = to_date(str(r[3]))
            if iso:
                r[3] = iso
                fixed += 1
    json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("fixed", fixed)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data.json")
