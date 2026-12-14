"""Classify YouTube video titles into Aqaid / Masail / Tasawwuf topics by keyword.

Input: raw.json  {channelId: {name, vids:[{id,t,d,l,k}]}}
Output: site/data.json  {channels:[...], cats:{...}, v:[[id,title,ch,date,len,cat,sub],...]}
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fann import lesson_subject  # noqa: E402
from fitna import fitna_of, own_talk_excluded  # noqa: F401  # noqa: E402

# (category, sub-category, [keywords])  -- matched case-insensitively on the title
RULES = [
    # ---------------- عقائد ----------------
    ("aqaid", "توحید و رسالت", ["tauheed", "tawheed", "toheed", "توحید", "توحيد", "risalat", "رسالت", "shirk", "شرک", "الشرك", "aqeed", "aqaid", "aqida", "عقید", "عقائد", "العقيدة", "ایمان", "imaan", "iman ki", "kufr", "کفر", "kalma", "kalima", "taqdeer", "taqdir", "تقدیر", "القدر", "القضاء والقدر"]),
    ("aqaid", "شانِ مصطفیٰ ﷺ", ["ilm e ghaib", "ilm ghaib", "ilme gaib", "ilm e gaib", "ilm-e-ghaib", "ilme ghaib", "علم غیب", "hazir nazir", "haazir", "حاضر ناظر", "noor", "نور", "bashar", "بشر", "shafa", "شفاعت", "mojza", "mojiz", "معجز", "khatm e nabuw", "khatme nabuw", "ختم نبوت", "khatam e nabuw", "meraj", "miraj", "معراج", "ikhtiyar", "اختیار", "mukhtar", "شان مصطفی", "shan e mustafa", "shaan e mustafa", "maqam e mustafa", "ishq e rasool", "عشق رسول", "gustakh", "گستاخ", "namoos", "ناموس", "milad", "میلاد", "مولد", "mawlid", "mawlid", "rabi ul awal", "ربیع الاول", "seerat", "سیرت", "السيرة"]),
    ("aqaid", "صحابہ و اہل بیت", ["sahaba", "sahabi", "sahabah", "صحابہ", "صحابی", "صحابۂ", "الصحابة", "ahle bait", "ahl e bait", "ahlebait", "اہل بیت", "آل البيت", "abu bakr", "abubakr", "siddiq", "صدیق", "umar farooq", "farooq e azam", "فاروق", "usman", "uthman", "عثمان", "maula ali", "mola ali", "hazrat ali", "مولا علی", "حضرت علی", "ameer muawiya", "amir muawiya", "muawiya", "معاویہ", "karbala", "کربلا", "imam hussain", "imam husain", "امام حسین", "hasnain", "حسنین", "fatima", "فاطمہ", "ayesha", "aisha", "عائشہ", "khilafat", "خلافت"]),
    ("aqaid", "اولیاء، وسیلہ و ایصالِ ثواب", ["wasila", "waseela", "wasilah", "وسیلہ", "التوسل", "isal e sawab", "esal e sawab", "ایصال ثواب", "mazar", "mazaar", "مزار", "urs", "عرس", "fatiha", "fateha", "فاتحہ", "giyarhwi", "gyarwi", "gyarhwi", "گیارہویں", "niyaz", "نیاز", "karamat", "کرامات", "کرامت", "karamaat", "auliya", "aulia", "awliya", "اولیاء", "الأولياء", "wali allah", "ولی", "ghaus", "gaus", "غوث", "data sahab", "khwaja gharib", "khawaja", "خواجہ", "ala hazrat", "alahazrat", "اعلی حضرت", "اعلیٰ حضرت", "imam ahmad raza", "امام احمد رضا"]),
    ("aqaid", "آخرت، قبر و قیامت", ["qabr", "قبر", "barzakh", "برزخ", "qiyamat", "qayamat", "قیامت", "القيامة", "aakhirat", "akhirat", "آخرت", "الآخرة", "jannat", "جنت", "jahannam", "jahanum", "جہنم", "dajjal", "دجال", "imam mehdi", "imam mahdi", "مہدی", "maut", "موت", "pul sirat"]),
    ("aqaid", "ردِّ بدمذہب و مناظرہ", ["deoband", "دیوبند", "wahabi", "wahhabi", "وہابی", "najdi", "نجدی", "ghair muqallid", "غیر مقلد", "ahle hadees", "ahle hadith", "اہل حدیث", "shia", "شیعہ", "rafzi", "rafiz", "رافض", "qadiani", "قادیانی", "mirzai", "ahmadi", "ghamdi", "غامدی", "engineer mirza", "mirza ali", "munazra", "munazara", "مناظرہ", "radd", "رد ", "bad mazhab", "badmazhab", "بد مذہب", "atheis", "ملحد", "ilhad", "الحاد", "fitna", "فتنہ", "maslak e ala hazrat", "maslak", "مسلک", "ahle sunnat", "ahlesunnat", "ahl e sunnat", "اہلسنت", "اہل سنت", "أهل السنة", "sunni"]),

    # ---------------- مسائل شرعیہ ----------------
    ("masail", "طہارت", ["wuzu", "wudu", "wazu", "وضو", "ghusl", "غسل", "taharat", "tahara", "طہارت", "الطهارة", "napak", "na pak", "ناپاک", "najas", "نجاست", "tayammum", "tayamum", "تیمم", "haiz", "haiz", "حیض", "nifas", "نفاس", "istinja", "استنجا"]),
    ("masail", "نماز", ["namaz", "nimaz", "نماز", "salah", "salat", "الصلاة", "صلاۃ", "jamaat", "jama'at", "جماعت", "imamat", "imam ke", "امامت", "sajda", "sajdah", "سجدہ", "witr", "وتر", "jumma", "juma", "jumuah", "جمعہ", "qaza", "قضا", "azan", "azaan", "اذان", "iqamat", "اقامت", "qasr", "قصر", "musafir", "مسافر", "nawafil", "nafl", "نفل", "sunnat e muakkada", "tahajjud", "تہجد", "ishraq", "chasht", "eid ki namaz", "janaza", "جنازہ"]),
    ("masail", "روزہ و رمضان", ["roza", "rozay", "rozah", "روزہ", "روزے", "الصيام", "sawm", "ramzan", "ramadan", "رمضان", "sehri", "sahri", "سحری", "iftar", "افطار", "itikaf", "aitkaf", "etikaf", "اعتکاف", "taraweeh", "taravih", "تراویح", "shab e qadr", "lailatul qadr", "شب قدر"]),
    ("masail", "زکوٰۃ و صدقات", ["zakat", "zakaat", "zakah", "زکوۃ", "زکوٰۃ", "زكاة", "fitra", "fitrana", "فطرہ", "sadqa", "sadaqa", "sadqah", "صدقہ", "ushr", "عشر", "khairat", "خیرات", "chanda", "چندہ", "nisab", "نصاب"]),
    ("masail", "حج، عمرہ و قربانی", ["hajj", "حج", "umrah", "umra", "عمرہ", "ihram", "احرام", "qurbani", "qurbaani", "قربانی", "الأضحية", "udhiya", "aqeeqa", "aqiqa", "aqeeqah", "عقیقہ"]),
    ("masail", "نکاح، طلاق و خانگی مسائل", ["nikah", "nikkah", "نکاح", "talaq", "talaaq", "tallaq", "talaq", "طلاق",  "طلاق", "khula", "خلع", "iddat", "iddah", "عدت", "mehr", "mahr", "مہر", "jahez", "jahaiz", "جہیز", "shadi", "شادی", "biwi", "bivi", "بیوی", "shohar", "shauhar", "شوہر", "husband", "wife", "mian biwi", "walima", "ولیمہ", "rishta", "رشتہ", "parda", "pardah", "پردہ", "hijab", "محرم", "na mehram", "namehram", "nafqa", "نفقہ", "walidain", "والدین", "parents", "aulad", "اولاد", "bachon", "بچوں", "tarbiyat", "tarbiat", "تربیت"]),
    ("masail", "تجارت، سود و معاملات", ["business", "karobar", "kaarobar", "کاروبار", "tijarat", "تجارت", "trading", "ٹریڈنگ", "crypto", "کرپٹو", "bitcoin", "forex", "فاریکس", "sood", "sud ", "سود", "riba", "ربا", "interest", "bank", "بینک", "loan", "qarz", "قرض", "insurance", "انشورنس", "kiraya", "kiraye", "کرایہ", "rent", "deposit", "ڈپازٹ", "commission", "کمیشن", "online earning", "earning", "kamai", "کمائی", "job", "naukri", "نوکری", "salary", "tankhwah", "تنخواہ", "bai", "بیع", "khareed", "خرید", "bech", "بیچ", "plot", "property", "committee", "کمیٹی", "share", "stock", "investment", "انویسٹمنٹ", "mudarabat", "مضاربت", "shirkat", "شرکت", "installment", "qist", "قسط", "lottery", "satta", "سٹہ", "jua", "جوا"]),
    ("masail", "وراثت و وصیت", ["wirasat", "virasat", "warasat", "وراثت", "mirath", "inheritance", "tarka", "ترکہ", "wasiyat", "wasiyyat", "وصیت", "hiba", "ہبہ", "gift"]),
    ("masail", "حلال و حرام، لباس و زینت", ["halal", "حلال", "haram", "حرام", "makrooh", "makruh", "مکروہ", "jaiz", "jaaiz", "جائز", "najaiz", "nājaiz", "ناجائز", "daarhi", "darhi", "dari ", "داڑھی", "beard", "libas", "لباس", "kapre", "kapray", "zewar", "zevar", "زیور", "sona", "gold", "silver", "chandi", "angoothi", "anguthi", "انگوٹھی", "tattoo", "nail polish", "mehndi", "مہندی", "baal", "hair", "music", "موسیقی", "gaana", "gana", "tasveer", "tasweer", "تصویر", "photo", "video bana", "mobile", "tv ", "smoking", "cigarette", "سگریٹ", "naswar", "gutka", "khana", "کھانا", "gosht", "گوشت", "zabh", "ذبح", "shikar", "شکار", "janwar", "pets", "kutta", "کتا", "billi", "بلی", "qasam", "قسم", "mannat", "nazr", "نذر", "منت", "kaffara", "کفارہ"]),
    ("masail", "عمومی شرعی مسائل", ["masla", "masail", "masaail", "مسئلہ", "مسائل", "شرعی", "shari", "sharai", "sharee", "fiqh", "فقہ", "الفقه", "fatwa", "fatawa", "فتوی", "فتویٰ", "الفتوى", "darul ifta", "dar ul ifta", "darulifta", "دارالافتاء", "sawal jawab", "أسئلة وأجوبة", "اسئلة واجوبة", "سؤال وجواب", "فتوى", "حكم ", "يجوز", "الحكم الشرعي", "sawal o jawab", "sawalat", "سوال", "جواب", "q&a", "q & a", "question", "ask mufti", "مفتی سے", "kya hukm", "kia hukm", "hukm", "حکم", "شرعی حکم", "kya karen", "kya kare", "kaisa", "کیسا", "kaise", "کیسے", "ka hukum", "ka hukam", "rules", "ahkam", "احکام", "madani muzakara", "madani muzakarah", "مدنی مذاکرہ", "fard", "فرض", "wajib", "واجب", "sunnat", "سنت", "mustahab", "مستحب", "gunah", "گناہ", "toba", "tauba", "توبہ", "masjid", "مسجد", "imam masjid", "masjid committee"]),

    # ---------------- تصوف ----------------
    ("tasawwuf", "تصوف و سلوک", ["tasawwuf", "tasawuf", "tasavvuf", "تصوف", "التصوف", "sufi", "sufism", "صوفی", "الصوفية", "suluk", "sulook", "سلوک", "السلوك", "tariqat", "tareeqat", "طریقت", "الطريقة", "marifat", "maarifat", "معرفت", "المعرفة", "haqeeqat e muhammadiya", "حقیقت محمدیہ", "ihsan", "احسان", "الإحسان", "ruhaniyat", "روحانیت", "ruhani", "روحانی", "wilayat", "ولایت"]),
    ("tasawwuf", "پیری مریدی و بیعت", ["peeri mureedi", "piri muridi", "peer e kamil", "peer kamil", "پیری مریدی", "پیر کامل", "murshid", "مرشد", "المرشد", "mureed", "murid", "مرید", "baiat", "bayat", "bai'at", "بیعت", "البيعة", "silsila e qadri", "silsila e chisht", "silsila e naqshband", "silsila e tariq", "سلسلہ قادریہ", "سلسلہ چشتیہ", "سلسلہ نقشبندیہ", "qadri", "qadria", "قادری", "chishti", "chishtia", "چشتی", "naqshband", "نقشبند", "suharward", "سہروردی", "shazli", "shadhili", "الشاذلي", "khanqah", "khanqa", "خانقاہ", "sheikh e kamil", "shaikh e kamil", "الشيخ المربي", "khilafat e"]),
    ("tasawwuf", "تزکیۂ نفس و اخلاق", ["tazkiya", "tazkiyah", "تزکیہ", "التزكية", "nafs", "نفس", "النفس", "qalb", "قلب", "القلب", "dil ki", "ikhlas", "ikhlaas", "اخلاص", "الإخلاص", "riya", "ریا", "takabbur", "تکبر", "hasad", "حسد", "kibr", "ghibat", "gheebat", "غیبت", "tawakkul", "توکل", "التوكل", "sabr", "صبر", "shukr", "شکر", "zuhd", "زہد", "الزهد", "taqwa", "taqwah", "تقوی", "تقویٰ", "التقوى", "akhlaq", "akhlaaq", "اخلاق", "الأخلاق", "adab", "aadab", "آداب", "ادب", "الأدب", "muhasaba", "محاسبہ", "muraqaba", "muraqba", "مراقبہ", "المراقبة", "khauf", "خوف", "khashiyat", "عاجزی", "aajizi", "tawazu", "تواضع", "mohabbat e ilahi", "ishq e ilahi", "عشق الہی", "المحبة", "dunya", "دنیا", "الدنيا"]),
    ("tasawwuf", "ذکر و اوراد", ["zikr", "dhikr", "zikar", "ذکر", "الذكر", "wazifa", "wazaif", "وظیفہ", "وظائف", "aurad", "awrad", "اوراد", "الأوراد", "wird", "hizb", "حزب", "dua", "duain", "دعا", "durood", "darood", "درود", "isme azam", "ism e azam", "اسم اعظم", "muraqib", "darood e taj", "dalail ul khairat", "دلائل الخیرات", "qasida burda", "burda", "بردہ", "البردة", "khatm e qadria"]),
    # ---------------- دیگر: تفسیر، حدیث، سیرت ----------------
    ("other", "تفسیرِ قرآن", ["tafseer", "tafsir", "تفسیر", "التفسير", "تفسير", "surah", "surat", "سورہ", "سورۃ", "سورة", "ayat", "ayah", "aayat", "آیت", "آية", "quran", "qur'an", "قرآن", "القرآن", "tilawat", "تلاوت", "tajweed", "tajwid", "تجوید", "التجويد", "para "]),
    ("other", "حدیث و شرحِ حدیث", ["hadees", "hadith", "hadis", "ahadees", "حدیث", "احادیث", "الحديث", "حديث", "bukhari", "بخاری", "البخاري", "muslim shareef", "sahih muslim", "مسلم شریف", "tirmizi", "ترمذی", "الترمذي", "mishkat", "مشکوۃ", "شمائل", "الشمائل", "riyad", "رياض الصالحين", "اربعین", "الأربعين"]),
    ("other", "سیرت و تاریخ", ["tareekh", "tarikh", "تاریخ", "التاريخ", "history", "waqia", "waqiya", "واقعہ", "قصة", "qissa", "قصہ", "ghazwa", "ghazwah", "غزوہ", "غزوة", "fath e makka", "fateh makka", "فتح مکہ", "hijrat", "ہجرت", "الهجرة", "ambiya", "anbiya", "انبیاء", "الأنبياء", "hazrat musa", "hazrat ibrahim", "hazrat yusuf", "hazrat nooh", "hazrat adam"]),
]

CAT_LABEL = {"aqaid": "عقائدِ اہلسنت", "masail": "مسائلِ شرعیہ", "tasawwuf": "تصوف", "other": "دیگر بیانات"}

# Things that are clearly not library material even from these channels
EXCLUDE = re.compile(r"\b(naat|naats|manqabat|qawwali|qawali|qawwal|nasheed|kalam e|live stream test|promo|trailer|advertis|ad\b|teaser)\b|نعت|منقبت|قوالی|کلام", re.I)

# Channels that are tasawwuf by nature: fall back to tasawwuf instead of "other"
TASAWWUF_CHANNELS = re.compile(r"^tasawwuf|sufism", re.I)
# Astronomy / prayer-timing channels: moon-sighting dates, timings and falkiyat talks stay in one place
ASTRO_CHANNELS = re.compile(r"astronomy|فلکیات|توقیت|tauqeet", re.I)
ASTRO_SUB = "رؤیتِ ہلال، فلکیات و توقیت"
MASAIL_CHANNELS = re.compile(r"darulifta|dar ul ifta|bahar e shariat|madani muzakar|al-mufti|المفتی", re.I)


def norm(s):
    s = s.lower()
    s = s.replace("ـ", "")
    return " " + re.sub(r"[|•·\-_/\\,:;!?()\[\]{}\"'“”]+", " ", s) + " "


COMPILED = []
for cat, sub, kws in RULES:
    pats = []
    for k in kws:
        k2 = k.lower()
        if re.search(r"[a-z]", k2):
            # latin keyword: word-start boundary
            pats.append(r"(?<![a-z])" + re.escape(k2.strip()) + ("" if k2.endswith(" ") else ""))
        else:
            pats.append(re.escape(k2.strip()))
    COMPILED.append((cat, sub, re.compile("|".join(pats))))


NAME_WORDS = {"saen", "sain", "sahab", "sahib", "mufti", "allama", "allaamah", "official", "channel", "peer", "pir", "syed", "muhammad", "hazrat", "maulana", "molana", "shaykh", "sheikh", "dr", "live", "urdu"}


def strip_names(n, chname):
    # speaker names inside titles (e.g. "Kaukab Noorani", "Qadri") must not act as topic keywords
    for w in re.split(r"[\s()\-|]+", chname.lower()):
        if len(w) >= 3 or w in NAME_WORDS:
            n = re.sub(r"(?<![a-z؀-ۿ])" + re.escape(w) + r"\w*", " ", n)
    # common speaker surnames, removed only as whole words (so "qadria" / "chishtia" still count)
    n = re.sub(r"(?<![a-z])(attari|qadri|rizvi|razvi|madani|naqshbandi|chishti|okarvi|noorani|shazli|ashrafi|misbahi|saeedi|amjadi|ilyas|عطاری|قادری|رضوی|مدنی|نقشبندی|چشتی|اوکاڑوی|نورانی)(?![a-z])", " ", n)
    return n


def classify(title, chname):
    cat, sub = _topic(title, chname)
    # a video answering a fitna (Engineer Mirza, Qadiyaniyat ...) goes to its own sub-category in Aqaid
    f = fitna_of(title, cat)
    return ("aqaid", f) if f else (cat, sub)


def _topic(title, chname):
    # a lesson on a classical book (e.g. "Noor-ul-Idah Lesson 12") goes to "duroos", by subject (fann)
    f = lesson_subject(title)
    if f:
        return ("duroos", f)
    if ASTRO_CHANNELS.search(chname):
        return ("masail", ASTRO_SUB)
    n = strip_names(norm(title), chname)
    # score each sub-category by number of keyword hits; first rule wins ties
    best = None
    best_score = 0
    for cat, sub, rx in COMPILED:
        hits = len(rx.findall(n))
        if hits > best_score:
            best, best_score = (cat, sub), hits
    if best:
        return best
    if TASAWWUF_CHANNELS.search(chname):
        return ("tasawwuf", "تصوف و سلوک")
    if MASAIL_CHANNELS.search(chname):
        return ("masail", "عمومی شرعی مسائل")
    return ("other", "اصلاحی و عمومی بیانات")


BLOCKED_NAMES = {"Aaj Tak", "The Lallantop", "Md Saad Afaqui", "Hi-Tech Islamic Naat", "Terus Sinau"}  # stray clips found inside lesson playlists
DROP_CHANNELS = {"UCBuG_JVjYjkMaswf_kb6B9w"}  # "Tasawwuf" channel: qawwali, not bayanat
AVATARS = {}


def main(src, dst):
    global AVATARS
    raw = json.load(open(src, encoding="utf-8"))
    try:
        AVATARS = json.load(open("avatars.json", encoding="utf-8"))
    except FileNotFoundError:
        AVATARS = {}
    channels, rows = [], []
    seen = set()
    for cid, c in raw.items():
        if cid in DROP_CHANNELS:
            continue
        ci = len(channels)
        channels.append({"id": cid, "name": c["name"].strip(), "n": 0, "av": AVATARS.get(cid, ""), "core": 1})
        for v in c["vids"]:
            vid, t = v.get("id"), (v.get("t") or "").strip()
            if not vid or not t or vid in seen:
                continue
            if EXCLUDE.search(t):
                continue
            seen.add(vid)
            cat, sub = classify(t, c["name"])
            rows.append([vid, t, ci, v.get("d", ""), v.get("l", ""), cat, sub, 1 if v.get("k") == "s" else 0])
            channels[ci]["n"] += 1
    # ---- Facebook pages: reels/videos (column 10 = "fb"; id is "fb_<videoId>") ----
    try:
        fbs = json.load(open("fb.json", encoding="utf-8"))
    except FileNotFoundError:
        fbs = []
    for page in fbs:
        ci = len(channels)
        channels.append({"id": "fb:" + page["page"], "name": page["name"], "n": 0, "av": "", "fb": page["page"]})
        for r in page["reels"]:
            t = (r.get("t") or "").strip() or "Reel"
            if EXCLUDE.search(t):
                continue
            cat, sub = classify(t, page["name"])
            rows.append(["fb_" + r["id"], t, ci, "", "", cat, sub, 0, 0, 0, "fb"])
            channels[ci]["n"] += 1

    # ---- Darsiyat: book-lesson playlists (lesson order kept in column 8) ----
    main_ids = {r[0] for r in rows}
    cindex = {c["id"]: i for i, c in enumerate(channels)}
    dars_titles = []
    plids = {}
    try:
        dars = json.load(open("dars.json", encoding="utf-8"))
    except FileNotFoundError:
        dars = {"pl": [], "av": {}}
    for pl in dars["pl"]:
        title = re.sub(r"\s+", " ", pl["t"]).strip()
        if not pl["vids"]:
            continue
        if title in dars_titles or not title:
            owner = (dars.get("av", {}).get(pl["vids"][0].get("ch", ""), {}) or {}).get("name") or pl["vids"][0].get("cn", "")
            title = (title or "Lessons") + " – " + owner
            n = 2
            while title in dars_titles:
                title = title.rsplit(" #", 1)[0] + f" #{n}"; n += 1
        dars_titles.append(title)
        plids[title] = pl["id"]
        for v in pl["vids"]:
            cid = v.get("ch") or "unknown"
            if cid not in cindex:
                info = dars.get("av", {}).get(cid, {})
                cindex[cid] = len(channels)
                channels.append({"id": cid, "name": (info.get("name") or v.get("cn") or "Unknown").strip(), "n": 0, "av": info.get("av", ""), "core": 0})
            ci = cindex[cid]
            if channels[ci]["name"] in BLOCKED_NAMES:
                continue
            dup = 1 if v["id"] in main_ids else 0
            rows.append([v["id"], v.get("t", ""), ci, "", v.get("l", ""), "darsiyat", title, 0, v.get("o", 0), dup])
            channels[ci]["n"] += 1
    CAT_LABEL["darsiyat"] = "درسیات"
    subs = {"darsiyat": dars_titles}
    for cat, sub, _ in RULES:
        subs.setdefault(cat, [])
        if sub not in subs[cat]:
            subs[cat].append(sub)
    subs["other"].append("اصلاحی و عمومی بیانات")
    import datetime
    try:
        from fix_dates import to_date
    except ImportError:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ahlesunnat-video-library", "tools"))
        from fix_dates import to_date
    for r in rows:  # store real dates, not "x days ago"
        if r[3] and not re.match(r"^\d{4}-\d\d-\d\d$", str(r[3])):
            r[3] = to_date(str(r[3])) or r[3]
    out = {"channels": channels, "catLabel": CAT_LABEL, "subs": subs, "plids": plids, "updated": datetime.date.today().isoformat(), "v": rows}
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    from collections import Counter
    print("videos", len(rows))
    print(Counter(r[5] for r in rows))
    print(Counter((r[5], r[6]) for r in rows).most_common(40))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
