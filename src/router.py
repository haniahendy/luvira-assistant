"""Decide between the company's pages and general knowledge.

The decision is a comparison, not a threshold on one score: the question is embedded once and compared against both
corpora, and the closer corpus wins. A small intent prior breaks ties, because a question about shipping is a policy
question even when a general passage about Egyptian couriers reads similarly. The answer-type gate is a veto on the
grounded side only: if the best passage cannot answer the question asked, the answer falls back.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import dense  # noqa: E402

POLICY_WORDS = {
    "شحن", "توصيل", "استرجاع", "استرداد", "ارجاع", "سعر", "بكام", "كام", "دفع", "كوريير", "طلب", "مخزون",
    "متوفر", "مقاس", "خصم", "ضمان", "فاتوره", "اوردر", "سياسه", "شروط",
    "shipping", "delivery", "return", "returns", "refund", "price", "cost", "pay", "payment", "courier",
    "order", "stock", "size", "discount", "warranty", "policy", "track", "tracking", "bosta",
}
ADVICE_WORDS = {
    "بشره", "بشرة", "دهنيه", "دهنية", "جافه", "جافة", "حساسه", "حساسة", "روتين", "شعر", "تقصف", "حبوب",
    "واقي", "شمس", "سيروم", "مرطب", "تقشير", "حساسيه", "حساسية", "افضل", "أفضل", "انصح", "نصيحه",
    "skin", "oily", "dry", "sensitive", "routine", "hair", "acne", "sunscreen", "spf", "serum",
    "moisturiser", "moisturizer", "exfoliate", "allergy", "best", "recommend", "advice", "patch",
}
PRIOR = 0.2


def _hits(words, tokens):
    return len([w for w in tokens if w in words])


def route(question, tokens, site_matrix, general_matrix):
    if site_matrix is None or general_matrix is None:
        return None
    v = dense.embed_query(question)
    if v is None:
        return None
    site = float((site_matrix @ v).max())
    general = float((general_matrix @ v).max())
    policy = _hits(POLICY_WORDS, tokens)
    advice = _hits(ADVICE_WORDS, tokens)
    site_score = site + PRIOR * (1 if policy > advice else 0)
    general_score = general + PRIOR * (1 if advice > policy else 0)
    return {"site": round(site, 3), "general": round(general, 3),
            "site_score": round(site_score, 3), "general_score": round(general_score, 3),
            "choice": "site" if site_score >= general_score else "general",
            "policy_words": policy, "advice_words": advice}
