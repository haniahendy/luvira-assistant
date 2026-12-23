"""Normalisation for English, Modern Standard Arabic and Egyptian Arabizi queries."""
import re

ARABIC_DIACRITICS = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670\u06D6-\u06ED]")
TATWEEL = "\u0640"
AR_PREFIXES = ("وال", "بال", "كال", "فال", "لل", "ال", "و", "ف", "ب", "ل")
AR_SUFFIXES = ("ه", "ات", "ين", "ون", "ي", "ا", "كم", "نا", "ها")

# Arabizi to Arabic. Not a transliteration system: the words that actually appear in support questions.
ARABIZI = {
    "3ayez": "عايز", "3ayza": "عايزة", "3awez": "عايز", "3awza": "عايزة", "3aiz": "عايز",
    "kam": "كام", "kda": "كده", "eh": "ايه", "eih": "ايه", "ezay": "ازاي", "ezzay": "ازاي",
    "2bl": "قبل", "abl": "قبل", "b3d": "بعد", "ba3d": "بعد", "2bal": "قبل",
    "mish": "مش", "msh": "مش", "mesh": "مش", "mafish": "مفيش", "mafeesh": "مفيش",
    "3andoko": "عندكم", "3andkom": "عندكم", "andoko": "عندكم", "3andak": "عندك",
    "arg3": "ارجع", "arga3": "ارجع", "argaa": "ارجاع", "astbdal": "استبدال", "estbdal": "استبدال",
    "istibdal": "استبدال", "bdl": "بدل",
    "shahn": "شحن", "shipping": "شحن", "sh7n": "شحن", "tawseel": "توصيل", "tawsel": "توصيل",
    "floos": "فلوس", "felos": "فلوس", "flous": "فلوس", "geneh": "جنيه", "gnih": "جنيه", "genih": "جنيه",
    "taghyeer": "تغيير", "ta7weel": "تحويل", "7awaleen": "حوالين",
    "ma2as": "مقاس", "ma2asat": "مقاسات", "mogass": "مقاس", "ma2s": "مقاس",
    "talab": "طلب", "talaby": "طلبي", "order": "طلب", "awrdr": "طلب",
    "youm": "يوم", "yom": "يوم", "ayam": "ايام", "yomeen": "يومين",
    "sa3a": "ساعه", "sa3at": "ساعات", "sa3aat": "ساعات",
    "wein": "فين", "fen": "فين", "feen": "فين", "emta": "امتى", "imta": "امتى",
    "7aga": "حاجه", "7agat": "حاجات", "masareef": "مصاريف", "msaref": "مصاريف",
    "law": "لو", "law": "لو", "leh": "ليه", "keda": "كده",
    "tawfeer": "توفير", "mokhda": "مخدة", "mokhadat": "مخدات", "fouta": "فوطة", "fotat": "فوط",
    "sejada": "سجادة", "segada": "سجادة", "saggada": "سجادة", "ghat": "غطاء", "ghata": "غطاء",
    "khosoom": "خصم", "khosm": "خصم", "discount": "خصم",
    "waranty": "ضمان", "daman": "ضمان", "tarkeeb": "تركيب", "install": "تركيب",
    "far3": "فرع", "branch": "فرع", "magasin": "محل",
}

STOPWORDS = {
    "the", "a", "an", "is", "are", "do", "does", "did", "can", "i", "you", "we", "my", "your", "to", "of",
    "and", "or", "for", "in", "on", "at", "it", "this", "that", "how", "what", "when", "where", "if", "with",
    "from", "there", "any", "me", "please", "want", "need", "get", "got", "would", "should", "will", "be",
    "by", "el", "al", "il", "back", "down", "alternative", "one", "some", "much", "many", "long",
    "من", "في", "على", "عن", "الى", "إلى", "لو", "هل", "ايه", "إيه", "ازاي", "إزاي", "امتى", "إمتى",
    "انا", "أنا", "هو", "هي", "ده", "دي", "اللي", "بس", "مع", "كان", "عايز", "عايزة", "ممكن", "فين",
    "عندكم", "عندك", "بتقبلوا", "بتعملوا", "بتوصلوا", "فيه", "فيها", "عاوز", "عاوزة",
}

# Domain synonyms, so "refund" can reach a passage that says "return" and "بكام" can reach "جنيه".
SYNONYMS = {
    "refund": {"return", "returns", "refund", "money", "فلوس", "مبلغ", "استرجاع", "ارجاع"},
    "return": {"return", "returns", "refund", "استرجاع", "ارجاع", "ترجيع"},
    "استرجاع": {"return", "returns", "refund", "فلوس", "مبلغ", "استرداد", "الاسترداد"},
    "استرداد": {"refund", "return", "استرجاع", "فلوس"},
    "شحن": {"ship", "shipping", "delivery", "توصيل", "تشحنو", "بيشحنوا"},
    "تشحنو": {"شحن", "ship", "shipping", "توصيل"},
    "شرك": {"شريك", "شركه", "company", "courier", "شركة"},
    "شريك": {"شرك", "شركه", "partner", "company"},
    "محافظ": {"محافظه", "محافظات", "governorate", "governorates", "city"},
    "محافظه": {"محافظ", "محافظات", "governorate", "city"},
    "مؤسس": {"founder", "founded", "اسس"},
    "ارجاع": {"return", "returns", "استرجاع"},
    "ship": {"ship", "shipping", "delivery", "شحن", "توصيل"},
    "shipping": {"ship", "shipping", "delivery", "شحن", "توصيل"},
    "شحن": {"ship", "shipping", "delivery", "توصيل"},
    "توصيل": {"ship", "shipping", "delivery", "شحن"},
    "cost": {"cost", "fee", "price", "charge", "جنيه", "egp", "سعر", "رسوم", "بكام"},
    "price": {"price", "cost", "fee", "سعر", "جنيه", "بكام"},
    "بكام": {"price", "cost", "جنيه", "سعر", "رسوم"},
    "سعر": {"price", "cost", "جنيه"},
    "size": {"size", "sizes", "cm", "مقاس", "مقاسات", "سم"},
    "مقاس": {"size", "cm", "مقاسات", "سم"},
    "stock": {"stock", "available", "متوفر", "متوفرة", "مخزون", "المخزون"},
    "متوفر": {"stock", "available", "مخزون"},
    "courier": {"courier", "aramex", "كوريير", "أرامكس", "ارامكس"},
    "tracking": {"tracking", "track", "تتبع", "تتبع"},
    "تتبع": {"tracking", "track"},
    "discount": {"discount", "code", "خصم", "كود"},
    "خصم": {"discount", "code"},
    "exchange": {"exchange", "استبدال", "بدل"},
    "استبدال": {"exchange", "بدل"},
    "payment": {"payment", "pay", "دفع", "الدفع"},
    "دفع": {"payment", "pay"},
    "warranty": {"warranty", "ضمان"},
    "هتتوفر": {"متوفر", "stock", "available"},
    "متوفر": {"stock", "available", "مخزون", "هتتوفر"},
    "مخد": {"pillow", "pillows", "مخدات", "مخدة"},
    "pillow": {"pillow", "pillows", "مخد", "مخدات"},
    "rug": {"rug", "rugs", "سجاد", "سجاده", "سجادة"},
    "towel": {"towel", "towels", "فوط", "فوطه", "فوطة"},
    "ضمان": {"warranty"},
}


def normalise_arabic(text: str) -> str:
    text = ARABIC_DIACRITICS.sub("", text)
    text = text.replace(TATWEEL, "")
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه"), ("ؤ", "و"), ("ئ", "ي")):
        text = text.replace(a, b)
    return text


def stem_arabic(word: str) -> str:
    if len(word) < 4:
        return word
    for prefix in AR_PREFIXES:
        if word.startswith(prefix) and len(word) - len(prefix) >= 3:
            word = word[len(prefix):]
            break
    for suffix in AR_SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    return word


def expand(word: str):
    """The word plus its domain synonyms, so retrieval is not hostage to one phrasing."""
    out = {word}
    out |= {normalise_arabic(s) for s in SYNONYMS.get(word, set())}
    return out


def tokens(text: str):
    text = normalise_arabic(text.lower())
    out = []
    for raw in re.findall(r"[a-z0-9\u0621-\u064A\u0660-\u0669]+", text):
        word = ARABIZI.get(raw, raw)
        word = normalise_arabic(word)
        if word in STOPWORDS or len(word) < 2:
            continue
        if re.match(r"[\u0621-\u064A]", word):
            out.append(stem_arabic(word))
        else:
            out.append(word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word)
    return out


def is_arabic(text: str) -> bool:
    arabic = len(re.findall(r"[\u0600-\u06FF]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    return arabic > latin
