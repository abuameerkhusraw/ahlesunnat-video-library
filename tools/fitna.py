"""Videos refuting particular fitnas, as sub-categories of Aqaid.

A video goes to a fitna's sub-category when its title names that fitna (its founder, its
best-known figure or its name). When a title names several, the one named first wins.

Two kinds of rule:
- person/movement rules (e.g. Engineer Muhammad Ali Mirza) apply to every ordinary topic,
  because a Sunni channel naming them is nearly always answering them;
- sect rules (e.g. Rafziyat, Wahabiyat) leave fiqh questions in Masail alone
  ("Shia se nikah ka hukm" stays a fiqh ruling).
A title that only gives the person as its speaker ("... | Dr Tahir ul Qadri") is their own talk,
not a refutation, and is left where it is. Lessons (duroos, darsiyat) are never moved.

The site shows these sub-categories together under one chip "ردِّ فتن" inside Aqaid
(data.json "fitna" lists them in order).
"""
import re

# (sub-category, english label, kind, pattern). kind: "p" = person/movement, "s" = sect.
FITNAS = [
    ("فتنۂ انجینئر محمد علی مرزا", "Fitna: Engineer Muhammad Ali Mirza", "p",
     r"(?<![a-z])(engineer|enginer|engr?\.?)\s*(muhammad\s*|mohammad\s*)?(ali\s*)?mirza|(?<![a-z])mirza\s*(muhammad\s*|mohammad\s*)?ali(?![a-z])|mirza\s*ali|chot[aey]\s*mirza|mirza\s*jhelumi|mirza\s*-?\s*engi?n?e+r"
     r"|انجینئر|انجنیئر|انجینیئر|انجینیر|مرزا\s*(محمد\s*)?علی(?!\s*شاہ)|مرزا\s*جہلمی|علمی\s*کتابی"),
    ("فتنۂ طاہر القادری", "Fitna: Tahir-ul-Qadri", "p",
     r"tahir\s*-?\s*ul\s*-?\s*qadri|tahirul\s*qadri|(?<![a-z])dr\.?\s*tahir\s*qadri|طاہر\s*ال\s*قادری|طاہرالقادری|minhaj\s*-?\s*ul\s*-?\s*quran|منہاج\s*القرآن"),
    ("فتنۂ غامدیت", "Fitna: Ghamidi", "p",
     r"ghamd|ghamid|غامدی|ghamdi|hassan\s*ilyas|حسن\s*الیاس"),
    ("فتنۂ ساحل عدیم", "Fitna: Sahil Adeem", "p", r"sahil\s*adee?m|ساحل\s*عدیم"),
    ("فتنۂ ذاکر نائیک", "Fitna: Zakir Naik", "p", r"zakir\s*nai?y?k|ذاکر\s*نائ?یک"),
    ("فتنۂ قادیانیت", "Fitna: Qadiyaniyat", "s",
     r"qaa?di?y?aa?n|قادیان|قادیانی|mirzai|mirzaai|مرزائی|مرضائی|ghulam\s*ahmad\s*qadi|lahori\s*group|(?<![a-z])ahmadi(s|yya|yyat)?(?![a-z])"),
    ("فتنۂ رافضیت و شیعیت", "Fitna: Rafziyat & Shiyat", "s",
     r"(?<![a-z])shia|(?<![a-z])shi'a|شیعہ|شیعوں|شیعی|rafz|rafiz|رافض|rawafiz|روافض|tabarra|تبرا"),
    ("فتنۂ تفضیلیت", "Fitna: Tafzeeliyat", "s", r"tafzee?l|تفضیلی|تفضیلیت"),
    ("فتنۂ ناصبیت و خارجیت", "Fitna: Nasibiyat & Kharijiyat", "s",
     r"naa?sibi|nawasib|ناصبی|ناصبیت|نواصب|khaa?riji|kharjiy|khawarij|kawarij|خارجی|خوارج|خارجیت|yazeedi|yazidi(?!s)|یزیدی"),
    ("فتنۂ وہابیت و غیر مقلدیت", "Fitna: Wahabiyat & Ghair-Muqallidiyat", "s",
     r"wahh?aa?bi|wahh?abiyat|وہابی|وہابیت|najdi|نجدی|ibn\s*(e\s*)?abdul\s*wahh?ab|ابن\s*عبد\s*الوہاب|ghair\s*-?\s*muqallid|غیر\s*مقلد|ahle?\s*-?\s*hadee?s|ahle?\s*-?\s*hadith|اہل\s*حدیث|اہلحدیث|(?<![a-z])salafi|سلفی|ibn\s*taymiy|ibn\s*taimi|ابن\s*تیمیہ"),
    ("فتنۂ دیوبندیت", "Fitna: Deobandiyat", "s", r"deo\s*band|دیوبند|tablee?ghi\s*jamaa?t|تبلیغی\s*جماعت"),
    ("فتنۂ انکارِ حدیث", "Fitna: Inkar-e-Hadith", "s",
     r"munkir\w*\s*(e\s*|-e-\s*|ے\s*)?hadee?s|munkir\w*\s*(e\s*|-e-\s*)?hadith|منکری?ن?\s*(ِ|ے)?\s*حدیث|ahle?\s*quran|اہل\s*قرآن|ghulam\s*ahmad\s*parvez|غلام\s*احمد\s*پرویز|parvezi|پرویزی|chakralvi|چکڑالوی"),
    ("فتنۂ الحاد و دہریت", "Fitna: Ilhad & Atheism", "s",
     r"atheis|ملحد|(?<![ا-ی])الحاد(?![یيىثة])|الإلحاد|(?<![a-z])ilhaa?d|mulhid|dahri|دہریہ|دہریت|منکرین?\s*خدا|munkir\w*\s*(e\s*)?khuda"),
]

NAMES = [f[0] for f in FITNAS]
LABELS = {f[0]: f[1] for f in FITNAS}
_RX = [(sub, kind, re.compile(p, re.I)) for sub, _, kind, p in FITNAS]

# speaker credit: "by Dr Tahir ul Qadri" or a title part that is only the name
_TITLES = r"(dr\.?|doctor|shaykh\s*-?\s*ul\s*-?\s*islam|shaikh\s*-?\s*ul\s*-?\s*islam|prof\.?|professor|engineer|eng\.?|janab|mr\.?|ڈاکٹر|شیخ\s*الاسلام)?\s*"


def _speaker(title, m):
    name = re.escape(m.group(0))
    if re.search(r"(?<![a-z])by\s*" + _TITLES + name, title, re.I):
        return True
    for part in re.split(r"\s[|\-–—]\s|\|", title):
        if re.fullmatch(r"\s*" + _TITLES + name + r"\s*(sahab|sahib|صاحب)?\s*", part, re.I):
            return True
    return False


# People whose own talks are kept out of the library (videos refuting them stay).
NOT_SPEAKERS = ["فتنۂ طاہر القادری"]
REPLY = re.compile(r"(?<![a-z])(reply|replies|jawab|jawaab|radd|rad|refut\w*|response|answer)(?![a-z])|جواب|ردّ?(?![ا-ی])|تردید", re.I)


def own_talk_excluded(title):
    """True when the title gives one of NOT_SPEAKERS as its speaker ("... | Dr Tahir ul Qadri").

    Titles that answer someone ("reply", "jawab", "radd") are never excluded."""
    if REPLY.search(title):
        return False
    for sub, _, _, pat in FITNAS:
        if sub in NOT_SPEAKERS:
            m = re.search(pat, title, re.I)
            if not m:
                continue
            name = _TITLES + re.escape(m.group(0))
            # "... by Dr Tahir ul Qadri" or a title that ends with "| Dr Tahir ul Qadri"
            if re.search(r"(?<![a-z])by\s*" + name, title, re.I) or \
                    re.search(r"[|\-–—]\s*" + name + r"\s*(sahab|sahib|صاحب)?\s*$", title, re.I):
                return True
    return False


def fitna_of(title, cat):
    """Return the fitna sub-category for a video, or None to leave it in its topic."""
    if cat in ("duroos", "darsiyat"):
        return None
    best, pos = None, None
    for sub, kind, rx in _RX:
        if kind == "s" and cat == "masail":
            continue
        m = rx.search(title)
        if not m or (kind == "p" and _speaker(title, m)):
            continue
        if pos is None or m.start() < pos:
            best, pos = sub, m.start()
    return best


def main(path="data.json"):
    """Re-sort the videos already in data.json into the fitna sub-categories."""
    import json
    from collections import Counter
    d = json.load(open(path, encoding="utf-8"))
    gone = [r for r in d["v"] if own_talk_excluded(r[1])]
    if gone:
        d["v"] = [r for r in d["v"] if not own_talk_excluded(r[1])]
        for r in gone:
            if r[5] != "darsiyat":
                d["channels"][r[2]]["n"] = max(0, d["channels"][r[2]].get("n", 0) - 1)
        print(f"removed {len(gone)} own talks of excluded speakers")
    subs = d["subs"]["aqaid"]
    for n in NAMES:
        if n not in subs:
            subs.append(n)
    d["fitna"] = NAMES
    moved = Counter()
    for r in d["v"]:
        f = fitna_of(r[1], r[5])
        if f and (r[5], r[6]) != ("aqaid", f):
            r[5], r[6] = "aqaid", f
            moved[f] += 1
    json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    total = Counter(r[6] for r in d["v"] if r[5] == "aqaid" and r[6] in NAMES)
    for n in NAMES:
        print(f"{total[n]:5d}  {n}")


if __name__ == "__main__":
    main()
