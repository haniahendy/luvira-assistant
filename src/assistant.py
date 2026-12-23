"""Grounded-or-fallback assistant over Luvira's public pages, plus a simulated order flow.

Two answer paths, never blended:
  grounded  - a passage from the company's own pages answers it, and the answer quotes that passage and its URL.
  fallback  - nothing on the site answers it, so the answer comes from knowledge/general.md and opens with a line
              saying it is not from Luvira's pages.
The order flow is a local simulation. It never calls the company's site, never creates a real order and never contacts
them; the confirmation says so.
"""
import json
import pathlib
import random
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gate  # noqa: E402
import router  # noqa: E402
from translations import GLOSS, NOTE_AR, NOTE_EN  # noqa: E402
from retrieve import Index  # noqa: E402
from text import is_arabic, tokens  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
ADVICE = {"best", "suitable", "routine", "advice", "recommend",
          "مناسب", "مناسبه", "روتين", "افضل", "أفضل", "انصح", "نصيحه", "استخدم", "للبشره", "للبشرة", "ازاي", "إزاي"}
MIN_COVERAGE = 0.25
MIN_IDF = 1.8
SAME_DOC_RATIO = 0.7

DISCLAIMER_AR = ("إجابة عامة، مش من صفحات لوفيرا: المعلومة اللي تحت من معرفة عامة عن العناية بالبشرة أو عن السوق "
                 "المصري، ومش سياسة الشركة ولا وعد منها.")
DISCLAIMER_EN = ("General answer, not from Luvira's pages: the note below is general skincare or Egyptian-market "
                 "knowledge, not the company's policy or a promise from them.")
NO_AFFILIATION = ("Independent demo. Not affiliated with Luvira Cosmetics; no order is placed with them and nothing "
                  "is sent to their site.")


def top_is_arabic(chunk):
    return chunk.get("lang") == "ar"


class Assistant:
    def __init__(self, index=None):
        self.index = index or Index()
        self.general = self._load_general()

    def _load_general(self):
        path = ROOT / "knowledge" / "general.md"
        chunks, section, buf = [], "general", []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                if buf:
                    chunks.append({"section": section, "text": " ".join(buf),
                                   "tokens": tokens(section + " " + " ".join(buf))})
                section, buf = line[3:].strip(), []
            elif line.strip() and not line.startswith("# "):
                buf.append(line.strip())
        if buf:
            chunks.append({"section": section, "text": " ".join(buf),
                           "tokens": tokens(section + " " + " ".join(buf))})
        return chunks

    def _general_match(self, question):
        dense_hit = self._general_dense(question)
        if dense_hit is not None:
            return dense_hit
        q = [t for t in tokens(question) if t not in gate.GENERIC]
        best, best_hits = None, 0
        for chunk in self.general:
            hits = len([t for t in q if set(gate.expand(t)) & set(chunk["tokens"])])
            if hits > best_hits:
                best, best_hits = chunk, hits
        return best if best_hits >= 1 else None

    def _price_answer(self, question, q_all, lang):
        """A price question about a named product answers from the catalogue entry, not from a retrieved passage."""
        if gate._question_type(q_all) not in ("amount", "size"):
            return None
        topic = [t for t in q_all if t not in {"لوفيرا", "luvira"} and t not in gate.GENERIC]
        best, best_score = None, 0
        for c in self.index.chunks:
            if c.get("kind") != "product":
                continue
            title = set(tokens(c["title"]))
            section = set(tokens(c.get("section", "")))
            exact = len([t for t in topic if t in title])
            typed = len([t for t in topic if t not in title and set(gate.expand(t)) & (title | section)])
            score = exact * 2 + typed
            if "مجموعة" in c["title"] and not ({"مجموعة", "مجموعه", "bundle"} & set(topic)):
                score -= 3
            if score > best_score:
                best, best_score = c, score
        if best is None or best_score < 2:
            return None
        variants = "; ".join(f"{v['title']}: {v['price']:.0f}" for v in best.get("variants", []))
        if lang == "ar":
            text = f"من صفحة المنتج على موقع لوفيرا:\n\n{best['title']}: {best['price']:.0f} جنيه."
        else:
            text = f"From the product page on Luvira's site:\n\n{best['title']}: {best['price']:.0f} EGP."
        if variants and variants.count(":") > 1:
            text += f" ({variants})"
        return {"mode": "grounded", "lang": lang, "answer": text,
                "sources": [{"title": best["title"], "section": best.get("section", "product"), "url": best["url"]}],
                "reason": "product price from the catalogue"}

    def _general_matrix(self):
        import dense
        if getattr(self, "_gmatrix", None) is None:
            texts = [c["section"] + ". " + c["text"] for c in self.general]
            matrix = dense.embed(texts)
            if matrix is not None:
                self._gmatrix = matrix
        return getattr(self, "_gmatrix", None)

    def _general_dense(self, question):
        import dense
        if not dense.available():
            return None
        if getattr(self, "_gmatrix", None) is None:
            texts = [c["section"] + ". " + c["text"] for c in self.general]
            self._gmatrix = dense.embed(texts)
        scores = dense.embed_query(question) @ self._gmatrix.T if self._gmatrix is not None else None
        if scores is None:
            return None
        best = int(scores.argmax())
        return self.general[best] if scores[best] > 0.35 else None

    def ask(self, question):
        lang = "ar" if is_arabic(question) else "en"
        q_all = list(dict.fromkeys(tokens(question)))
        if not q_all:
            return self._fallback(lang, None, "no content words")
        hits = self.index.hybrid_search(question, k=4, lang=None)
        decision = router.route(question, q_all, self.index.dense_matrix(), self._general_matrix())
        if decision is not None and decision["choice"] == "general":
            return self._fallback(lang, question, f"closer to general knowledge ({decision})")
        if not hits:
            return self._fallback(lang, question, "no passage retrieved")
        if lang == "en" and top_is_arabic(hits[0][1]):
            passage = hits[0][1]
            gloss = GLOSS.get(passage["section"]) or GLOSS.get(passage["title"])
            body = f"{NOTE_EN}\n\n{passage['section']}: {passage['text']}"
            if gloss:
                body += f"\n\ntranslation: {gloss}"
            return {"mode": "grounded", "lang": "en", "answer": body,
                    "sources": [{"title": passage["title"], "section": passage["section"], "url": passage["url"]}],
                    "reason": "grounded in the Arabic policy page, translation labelled", "route": decision}
        price = self._price_answer(question, q_all, lang)
        if price is not None:
            return price
        score, top = hits[0]
        same = [c for s_, c in hits if c.get("url") == top.get("url") and s_ >= score * SAME_DOC_RATIO]
        # a whole-page passage is a retrieval target, not a quotable answer: prefer the section that carries the fact
        sections = [c for c in same if c.get("quotable", True) and c["section"] != "whole page"]
        quoted = (sections or same)[:4]
        ok, reason = gate.check(question, " ".join(c["section"] + " " + c["text"] for c in quoted),
                                set().union(*[set(c["tokens"]) for c in quoted]), require_focus=False)
        if not ok:
            return self._fallback(lang, question, f"gate veto: {reason}")
        body = "\n\n".join(f"{c['section']}: {c['text']}" for c in quoted)
        head = "من صفحات لوفيرا" if lang == "ar" else "From Luvira's pages"
        return {"mode": "grounded", "lang": lang, "answer": f"{head}:\n\n{body}",
                "sources": [{"title": c["title"], "section": c["section"], "url": c["url"]} for c in quoted],
                "reason": "answers", "route": decision}

    def _fallback(self, lang, question, reason):
        chunk = self._general_match(question) if question else None
        note = chunk["text"] if chunk else (
            "المعلومات المتاحة عندي مابتغطيش السؤال ده، والأفضل تسأل خدمة عملاء لوفيرا مباشرة." if lang == "ar"
            else "Nothing I have covers that; the shop's own support is the right place to ask.")
        head = DISCLAIMER_AR if lang == "ar" else DISCLAIMER_EN
        return {"mode": "fallback", "lang": lang, "answer": f"{head}\n\n{note}",
                "sources": [], "reason": reason,
                "general_section": chunk["section"] if chunk else None}


class OrderFlow:
    """A simulated checkout. Nothing leaves this process."""

    def __init__(self, catalogue):
        self.catalogue = catalogue
        self.state = {"items": [], "address": None, "payment": None, "order_number": None}

    def add(self, query, quantity=1):
        hits = [p for p in self.catalogue if query.strip() in p["title"] or query.strip() in p.get("product_type", "")]
        if not hits:
            return {"ok": False, "message": "لم أجد المنتج في كتالوج لوفيرا."}
        product = hits[0]
        self.state["items"].append({"title": product["title"], "price": product["price"], "qty": int(quantity)})
        return {"ok": True, "item": product["title"], "price": product["price"],
                "subtotal": self.subtotal()}

    def subtotal(self):
        return round(sum(i["price"] * i["qty"] for i in self.state["items"]), 2)

    def shipping(self):
        return 0.0 if self.subtotal() >= 1000 else 60.0

    def total(self):
        return round(self.subtotal() + self.shipping(), 2)

    def set_address(self, name, phone, city, address):
        self.state["address"] = {"name": name, "phone": phone, "city": city, "address": address}
        return {"ok": True, "address": self.state["address"]}

    def set_payment(self, method):
        if method not in ("cod", "card_demo"):
            return {"ok": False, "message": "طريقة الدفع غير مدعومة في العرض التجريبي."}
        self.state["payment"] = method
        return {"ok": True, "payment": method}

    def confirm(self):
        if not self.state["items"] or not self.state["address"] or not self.state["payment"]:
            return {"ok": False, "message": "الطلب ناقص: محتاج منتج وعنوان وطريقة دفع."}
        number = f"LUV-DEMO-{random.randint(10000, 99999)}"
        self.state["order_number"] = number
        return {"ok": True, "order_number": number, "subtotal": self.subtotal(),
                "shipping": self.shipping(), "total": self.total(),
                "payment": self.state["payment"], "address": self.state["address"],
                "notice": "طلب تجريبي محلي: لم يتم إرسال أي شيء إلى لوفيرا ولا تم إنشاء طلب حقيقي."}


def catalogue():
    return [json.loads(line) for line in (ROOT / "corpus" / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
            if json.loads(line)["kind"] == "product"]


if __name__ == "__main__":
    a = Assistant()
    for q in ["بكام شامبو لوفيرا؟", "الشحن بكام لمحافظة الجيزة؟", "الاسترجاع خلال كام يوم؟",
              "هل السيروم مناسب للبشرة الدهنية؟", "What is the best routine for oily skin?"]:
        r = a.ask(q)
        print(f"{q}\n  mode={r['mode']} reason={r.get('reason')}\n  {r['answer'][:150]}\n")
    flow = OrderFlow(catalogue())
    print(flow.add("شامبو", 2), flow.set_address("هانيا", "01000000000", "الجيزة", "شارع 9"),
          flow.set_payment("cod"), flow.confirm())
