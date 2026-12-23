"""Decide whether a retrieved passage actually answers the question that was asked.

The retriever is lexical, so a passage can share words with a question and still answer a different one:
"do you have a shop in Alexandria?" finds the delivery times for Alexandria. This module asks two things of
the top passage: does it contain the kind of thing the question wants (an amount, a duration, a date), and
does it contain the subject the question is about?
"""
import re

from text import expand, normalise_arabic, tokens

AMOUNT_Q = {"much", "cost", "price", "fee", "charge", "بكام", "سعر", "رسوم", "جنيه", "تكلفه"}
DURATION_Q = {"long", "بياخد", "مده", "وقت", "days", "day", "hours", "hour", "اسبوع", "شهر"}
WHEN_Q = {"when", "امتى", "امتي", "متى"}

AMOUNT_EV = re.compile(r"(\d[\d,\.]*\s*(جنيه|egp|ج\.م|pound|pounds))|(مجاني|\bfree\b)|(\b\d{3,}\b)")
SIZE_EV = re.compile(r"(\d+\s*(×|x)\s*\d+)|(\bcm\b|سم)")
DURATION_EV = re.compile(
    r"(\d+(\s*[-–]\s*\d+)?|one|two|three|four|five|six|seven|eight|ten|twelve|fifteen|thirty|forty|sixty)\s*"
    r"(day|days|hour|hours|week|weeks|month|months|يوم|ايام|ساعه|ساعات|اسبوع|شهر)")
DURATION_EV2 = re.compile(r"(يوم عمل|ايام عمل|working day|working days|same day|نفس اليوم)")
WHEN_EV = re.compile(
    r"(january|february|march|april|may|june|july|august|september|october|november|december|"
    r"يناير|فبراير|مارس|ابريل|مايو|يونيو|يوليو|اغسطس|سبتمبر|اكتوبر|نوفمبر|ديسمبر|"
    r"\d{1,2}\s*(january|february|march|april|may|june|july|august|september|october|november|december))")

GENERIC = {"long", "much", "many", "time", "item", "items", "order", "question", "days", "day", "cost",
           "price", "return", "returns", "shipping", "ship", "payment", "pay", "size", "stock",
           "have", "has", "sell", "offer", "work", "need", "know", "tell", "give", "use", "buy", "visit",
           "install", "get", "arrive", "come", "take", "taking", "week", "weeks", "hour", "hours",
           "charge", "fee", "deliver", "delivery", "delivered", "available",
           "كام", "يوم", "سعر", "شحن", "طلب", "ارجع", "استرجاع", "مقاس", "دفع", "وقت", "مده",
           "بتاع", "تاعت", "حاج", "حاجه", "جوه", "داخل", "بره", "inside", "outside", "egypt", "مصر", "قد", "ايه",
           "تاني", "مين", "who", "which", "what",
           "كم", "ساع", "ساعه"}


TIME_UNITS = {"يوم", "ايام", "ساعه", "ساعات", "اسبوع", "شهر", "day", "days", "hour", "hours", "week", "weeks"}


def _question_type(q_tokens):
    if "كام" in q_tokens:
        return "duration" if any(t in TIME_UNITS for t in q_tokens) else "amount"
    if any(t in {"مقاس", "size", "sizes"} for t in q_tokens) and ({"what", "كام", "which"} & set(q_tokens)):
        return "size"
    if any(t in AMOUNT_Q for t in q_tokens):
        return "amount"
    if any(t in WHEN_Q for t in q_tokens):
        return "when"
    if any(t in DURATION_Q for t in q_tokens):
        return "duration"
    return "subject"


def _focus(q_tokens):
    """The most specific word in the question: the rarest token that is not shop boilerplate."""
    candidates = [t for t in q_tokens if t not in GENERIC]
    return candidates or list(q_tokens)


def check(question, passage_text, passage_tokens, require_focus=True):
    """Return (ok, reason)."""
    q = tokens(question)
    if not q:
        return False, "no content words in the question"
    kind = _question_type(q)
    text = normalise_arabic(passage_text.lower())

    if kind == "size" and not SIZE_EV.search(text):
        return False, "the question asks for a size and the passage carries no dimensions"
    if kind == "amount" and not AMOUNT_EV.search(text):
        return False, "the question asks for a price and the passage carries no amount"
    if kind == "duration" and not (DURATION_EV.search(text) or DURATION_EV2.search(text)):
        return False, "the question asks for a duration and the passage carries none"
    if kind == "when" and not WHEN_EV.search(text):
        return False, "the question asks for a date and the passage carries none"

    if not require_focus:
        return True, "answers"
    have = set(passage_tokens)
    focus = _focus(q)
    matched = [f for f in focus if expand(f) & have]
    if not matched:
        return False, f"the passage does not mention {', '.join(focus[:3])}"
    need = (len(focus) + 1) // 2
    if len(matched) < need:
        return False, (f"the passage mentions {', '.join(matched)} but not "
                       f"{', '.join([f for f in focus if f not in matched][:3])}")
    return True, "answers"
