"""Subjects (فنون) for book lessons.

Used two ways:
- Darsiyat books are grouped by subject (data.json "fann": {book name: subject}).
- Single lesson videos on a classical book that sit in ordinary channels (e.g. "Noor-ul-Idah Lesson 12")
  go to the category "duroos" with the subject as sub-category.

Matching is deliberately strict: a video counts as a lesson only if its title names a known book or
subject AND looks like a lesson (lesson / dars / سبق / episode / part ...). Anything unclear stays
in its normal topic.
"""
import re

SARF = "صرف، نحو و عربی زبان"
MANTIQ = "منطق، فلسفہ و مناظرہ"
ADAB = "ادب و بلاغت"
FIQH = "فقہ"
USUL = "اصولِ فقہ و افتاء"
MEERAS = "فرائض و میراث"
TAFSEER = "تفسیر و علوم القرآن"
HADITH = "حدیث"
USUL_H = "اصولِ حدیث"
AQAID = "عقائد و علمِ کلام"
TASAWWUF = "تصوف"
SEERAT = "سیرت"
MISC = "متفرق"

# order shown on the site
FANN = [TAFSEER, HADITH, USUL_H, FIQH, USUL, MEERAS, AQAID, TASAWWUF, SEERAT, SARF, MANTIQ, ADAB, MISC]


def fold(s):
    """Lower-case and fold Arabic/Urdu letter variants so one keyword matches both scripts' spellings."""
    s = s.lower()
    s = re.sub(r"[ً-ٰٟۖ-ۭـ‌-‏]", "", s)  # harakat, tatweel, marks
    for a, b in (("ي", "ی"), ("ى", "ی"), ("ك", "ک"), ("ة", "ہ"), ("ۃ", "ہ"), ("ه", "ہ"), ("ھ", "ہ"),
                 ("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ٱ", "ا"), ("ؤ", "و"), ("ئ", "ی")):
        s = s.replace(a, b)
    s = re.sub(r"[|•·\-_/\\,:;!?()\[\]{}\"'“”.#،؛]+", " ", s)
    return " " + re.sub(r"\s+", " ", s) + " "


# (subject, keywords). Latin keywords match at a word start; Arabic-script ones anywhere.
BOOKS = [
    (SARF, ["kafiya", "kafiyah", "kafia", "الکافیہ", "کافیہ", "safiyah", "الصافیہ", "sharh e jami", "sharhe jami", "sharh jami", "شرح جامی", "الجامی", "mulla jami",
            "hidayat ul nahv", "hidayat ul nahw", "hidayatun nahw", "hidayat un nahw", "ہدایہ النحو", "ہدایۃ النحو", "nahw meer", "nahv meer", "نحو میر", "sarf meer", "صرف میر",
            "صرف بہائی", "ilm us seegha", "ilmu seegha", "ilm ul seegha", "seegha", "علم الصیغہ", "fusool e akbari", "fusool akbari", "فصول اکبری", "miat amil", "مایہ عامل", "مائہ عامل",
            "panj ganj", "پنج گنج", "meezan us sarf", "میزان الصرف", "zubdat un nahw", "alfiyyah", "الفیہ", "ibn aqeel", "ابن عقیل", "ajrumiyyah", "الاجرومیہ", "qatr un nada",
            "kanooncha", "قانونچہ", "nahw", "nahv", "nhav", "النحو", "علم النحو", "علم الصرف", "دورہ فی الصرف", "علم صرف", "ilm us sarf", "ilm e sarf", "صرف و نحو", "sarf o nahw", "sarf bhutral",
            "marah ul arwah", "مراح الارواح", "qatr ul nada", "قطر الندی", "علم الاعراب", "arabic grammar", "arabic course", "arabic language course", "عربی عبارت", "عربی گرامر", "عربی زبان"]),
    (MANTIQ, ["mantiq", "mantaq", "منطق", "qutbi", "قطبی", "shamsiya", "shamsiyah", "شمسیہ", "sullam ul uloom", "سلم العلوم", "isaghoji", "eesaghoji", "ایساغوجی",
              "sharah tahzeeb", "sharh tahzeeb", "sharh e tahzeeb", "شرح تہذیب", "تہذیب المنطق", "mulla hasan", "mullah hassan", "mulla hassan", "ملا حسن", "hamdullah", "hamd ullah", "حمد اللہ",
              "qazi mubarak", "قاضی مبارک", "mir zahid", "meer zahid", "میر زاہد", "shams ul bazigha", "شمس البازغہ", "maibzi", "mibzi", "میبذی", "مبیذی", "hidayat ul hikmat", "ہدایہ الحکمہ",
              "falsafa", "فلسفہ", "الفلسفہ", "munazra rasheediya", "munazrah rasheediah", "munazara rashidiya", "مناظرہ رشیدیہ", "رشیدیہ", "qaala aqoolu", "qala aqool", "قال اقول", "almirqat", "المرقاہ", "imdad ul labib", "imdadul labib", "امداد اللبیب"]),
    (ADAB, ["balaghat", "balagha", "balaghah", "بلاغت", "البلاغہ", "mukhtasar ul maani", "mukhtasar al maani", "مختصر المعانی", "talkhees ul miftah", "تلخیص المفتاح", "mutawwal", "مطول",
            "maqamat e hariri", "maqamat hariri", "مقامات حریری", "المقامات الحریریہ", "hamasa", "حماسہ", "الحماسہ", "muallaqat", "معلقات", "mutanabbi", "متنبی", "arooz", "aruz", "عروض", "العروض", "muheet ul daira", "محیط الدائرہ",
            "nafhat ul yaman", "نفحہ الیمن", "pand nama", "پند نامہ", "gulistan e saadi", "گلستان سعدی", "bostan e saadi", "بوستان سعدی", "karima", "کریما", "الجوہر المکنون"]),
    (USUL, ["usool e shashi", "usool shashi", "usool ush shashi", "usool e shashee", "usool shachi", "usool shasi", "shashi", "الشاشی", "noor ul anwar", "noor ul anwaar", "nurul anwar", "نور الانوار",
            "husami", "hussami", "حسامی", "الحسامی", "tawzeeh", "tauzeeh", "taozeeh", "touzih", "talweeh", "talwih", "التلویح", "التوضیح والتلویح", "musallam us suboot", "musallam ul suboot", "مسلم الثبوت",
            "fawatih ur rahmoot", "فواتح الرحموت", "usool e fiqh", "usool ul fiqh", "usul al fiqh", "usool al fiqh", "اصول فقہ", "اصول الفقہ", "rasm ul mufti", "rasm e almufti", "رسم المفتی",
            "al ashbah", "الاشباہ", "qawaid e fiqhiyya", "قواعد فقہیہ", "القواعد الفقہیہ", "al manar", "المنار", "mufti course"]),
    (MEERAS, ["siraji", "sirajiyyah", "sirajia", "سراجی", "السراجیہ", "ilm ul meeras", "ilm ul miras", "علم المیراث", "علم میراث", "meeras course", "meeras", "miras", "علم الفرائض", "میراث"]),
    (FIQH, ["qudoori", "quduri", "qudori", "قدوری", "القدوری", "kanz ud daqaiq", "kanzud daqaiq", "kanz ul daqaiq", "daqaiq", "کنز الدقائق", "sharh e wiqaya", "sharh wiqayah", "wiqayah", "wiqaya", "الوقایہ",
            "al hidayah", "hidaya kitab", "hidaya kitaab", "hidaya akherain", "hidaya akhirain", "hidaya awwalain", "hidaya lesson", "hidaya shareef",
            "ہدایہ اولین", "ہدایہ اخرین", "ہدایہ شریف", "الہدایہ شرح", "bidayat ul mubtadi", "بدایہ المبتدی", "munyat ul musalli", "munyat", "منیہ المصلی", "noor ul idah", "noor ul izah",
            "nur ul idah", "نور الایضاح", "maraqi ul falah", "مراقی الفلاح", "tahtawi", "طحطاوی", "fatawa shami", "ftawa shami", "fatawa alshami", "فتاوی شامی", "ردالمحتار", "رد المحتار", "الدر المختار", "dur e mukhtar", "durr e mukhtar",
            "bahar e shariat", "bahare shariat", "بہار شریعت", "fatawa razaviyyah", "fatawa rizvia", "فتاوی رضویہ", "alamgiri", "عالمگیری", "jawhara", "الجوہرہ النیرہ", "fiqh hanafi", "fiqh e hanafi",
            "kitab ul buyu", "kitab un nikah", "kitab ul waqf", "kitab ul zakat", "kitab ul soum", "naam e haq", "نام حق", "متن ابی شجاع"]),
    (TAFSEER, ["jalalain", "jalalayn", "جلالین", "madarik", "مدارک", "baizawi", "baidawi", "bezawi", "بیضاوی", "usool ut tafseer", "usool e tafseer", "اصول التفسیر", "fauz ul kabeer", "faoz ul kabeer", "fauz ul kabir", "الفوز الکبیر",
               "itqan", "الاتقان", "ejaz e quran", "ejaz ul quran", "uloom ul quran", "علوم القران"]),
    (USUL_H, ["nukhbat", "nukhba", "نخبہ", "bayquniyya", "baiqooniyah", "البیقونیہ", "mustalah", "مصطلح الحدیث", "usool e hadees", "usool e hadith", "usool ul hadith", "usool al hadith",
              "اصول حدیث", "اصول الحدیث", "muqaddima ibn salah", "مقدمہ ابن الصلاح", "tadreeb ur rawi", "تدریب الراوی"]),
    (HADITH, ["bukhari", "بخاری", "البخاری", "sahih muslim", "muslim shareef", "muslim sharif", "مسلم شریف", "صحیح مسلم", "tirmizi", "tirmazi", "tirmidhi", "tirmizee", "ترمذی", "الترمذی",
              "abu dawood", "abu dawud", "ابی داود", "ابو داود", "ابی داؤد", "ابو داؤد", "nasai", "nasaai", "نسائی", "ibn majah", "ابن ماجہ", "mishkat", "mishkaat", "مشکوہ", "مشکاہ",
              "mirqat ul mafatih", "مرقاہ المفاتیح", "muwatta", "موطا", "musnad imam azam", "musnad e imam azam", "musnad al imam al azam", "مسند الامام الاعظم", "مسند امام اعظم",
              "sharh maani al athar", "شرح معانی الاثار", "tahawi shareef", "tahawi sharif", "shamail", "شمائل", "الشمائل", "riyaz us saliheen", "riyad us saliheen", "ریاض الصالحین",
              "sihah e sitta", "saha sitta", "صحاح ستہ", "dars e hadees", "dars e hadith", "darse hadith", "darse hadees", "درس حدیث"]),
    (AQAID, ["sharh ul aqaid", "sharh e aqaid", "sharhul aqaid", "شرح العقائد", "العقائد النسفیہ", "aqaid nasafi", "aqaid e nasafi", "khayali", "khiali", "خیالی", "tahawiyyah", "tahawiyya", "tahawiya",
             "aqeedah tahawi", "aqidah at tahawi", "الطحاویہ", "fiqh e akbar", "fiqh al akbar", "feqh e akbar", "fiqh ul akbar", "الفقہ الاکبر", "فقہ اکبر", "musamara", "musayara", "المسامرہ", "المسایرہ",
             "ilm ul kalam", "ilm e kalam", "ilmul kalam", "علم الکلام", "علم کلام", "mutaqad", "motaqad", "المعتقد المنتقد", "dawlat ul makkiyah", "addula tul makkiya", "addaulatul makkiya", "الدولہ المکیہ",
             "sanusiyya", "السنوسیہ", "jawharat ut tawheed", "جوہرہ التوحید", "bad ul amali", "بدء الامالی", "umm ul barahin", "ام البراہین", "nihayat ul iqdam", "نہایہ الاقدام"]),
    (TASAWWUF, ["ihya", "احیاء علوم الدین", "احیاء العلوم", "hikam", "الحکم العطائیہ", "masnavi", "masnawi", "mathnawi", "مثنوی", "kashf ul mahjoob", "kashf ul mahjub", "کشف المحجوب",
                "risala qushayriya", "الرسالہ القشیریہ", "awarif ul maarif", "عوارف المعارف", "minhaj ul abideen", "منہاج العابدین", "kimiya e saadat", "کیمیائے سعادت", "maktubat", "مکتوبات", "تاج العروس الحاوی", "لواقح الانوار", "رسالہ الولی ارسلان"]),
    (SEERAT, ["dars e shifa", "darse shifa", "shifa shareef", "shifa sharif", "الشفا بتعریف", "شفا شریف", "seerat ibn hisham", "sirat ibn hisham", "سیرہ ابن ہشام", "madarij un nubuwwat",
              "مدارج النبوہ", "mawahib", "المواہب اللدنیہ", "dars e seerat", "darse seerat", "مختصر من کتاب الشفا"]),
    # the bare word "fiqh" last, so "Fiqh-e-Akbar", "Usool-e-Fiqh" etc. are matched by their own subject first
    (FIQH, ["fiqh", "فقہ", "الفقہ", "فقہیہ"]),
]

LESSON = re.compile(
    r"(?<![a-z])(lesson|lessons|lecture|lec|class|dars|darse|darsu|daras|episode|ep|part|chapter|day|course|page|pages|baab|bab|vol|jild|session)(?![a-z])"
    r"|سبق|درس|الدرس|دروس|قسط|حصہ|کورس|دورہ|باب|فصل|صفحہ|جلد|لیکچر|کلاس|محاضرہ|المجلس|رقم"
    r"|\d+\s*/\s*\d+|(?<![a-z\d])(no|نمبر)\s*\d+")

def _compile():
    out = []
    for fann, kws in BOOKS:
        pats = []
        for k in kws:
            k = fold(k).strip()
            pats.append((r"(?<![a-z])" + re.escape(k) + r"(?![a-z])") if re.search(r"[a-z]", k) else re.escape(k))
        out.append((fann, re.compile("|".join(pats))))
    return out


COMPILED = _compile()


def book_subject(text):
    """Subject named by a title or book name, or None. First matching subject in BOOKS order wins
    (so "Hidayat-un-Nahw" is grammar, not the fiqh Hidaya)."""
    n = fold(text)
    for fann, rx in COMPILED:
        if rx.search(n):
            return fann
    return None


def lesson_subject(title):
    """Subject for a single lesson video, or None when the title is not clearly a lesson on a book/subject."""
    n = fold(title)
    if not LESSON.search(n):
        return None
    return book_subject(title)


# Broader words used only for darsiyat book names (a whole course on "Tafseer" is a tafseer course,
# but a single video titled "Tafseer ..." is usually an ordinary bayan, so these are not used for videos).
BOOK_EXTRA = [
    (TAFSEER, ["tafseer", "tafsir", "تفسیر", "dars e quran", "darse quran", "درس قران", "faizan e quran"]),
    (AQAID, ["aqeedah", "aqeeda", "aqidah", "aqida", "عقیدہ", "العقیدہ", "atheism", "الحاد", "al haq ul mobeen", "al haq ul mubeen"]),
    (SEERAT, ["seerat", "sirat e rasool", "seerat e rasool", "سیرت", "سیدنا محمد رسول اللہ"]),
    (TASAWWUF, ["tasawwuf", "tasawuf", "تصوف"]),
    (FIQH, ["masail", "مسائل"]),
]


def _compile_extra():
    out = []
    for fann, kws in BOOK_EXTRA:
        pats = [(r"(?<![a-z])" + re.escape(fold(k).strip()) + r"(?![a-z])") if re.search(r"[a-z]", k) else re.escape(fold(k).strip()) for k in kws]
        out.append((fann, re.compile("|".join(pats))))
    return out


COMPILED_EXTRA = _compile_extra()


def book_fann(book, lesson_titles=()):
    """Subject for a darsiyat book (playlist): from its name, else from most of its lesson titles."""
    f = book_subject(book)
    if f:
        return f
    n = fold(book)
    for fann, rx in COMPILED_EXTRA:
        if rx.search(n):
            return fann
    votes = {}
    for t in lesson_titles:
        s = book_subject(t)
        if s:
            votes[s] = votes.get(s, 0) + 1
    if votes:
        best = max(votes, key=votes.get)
        if votes[best] * 2 > len(lesson_titles):
            return best
    return MISC
