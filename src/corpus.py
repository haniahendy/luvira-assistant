"""Turn the crawled Luvira pages into retrieval passages.

Products become one passage each (name, type, price, variants, description); policy and help pages are split by
heading. Everything keeps its source URL so an answer can quote where it came from.

Run: python3 src/corpus.py
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "corpus" / "raw"
OUT = ROOT / "corpus" / "chunks.jsonl"


def clean(text):
    text = re.sub(r"\*\*", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{2,}", "\n", text).strip()


def product_chunks():
    products = json.loads((RAW / "products.json").read_text(encoding="utf-8"))
    out = []
    for p in products:
        variants = "; ".join(f"{v['title']}: {v['price']} EGP" for v in p["variants"])
        body = re.sub(r"<[^>]+>", " ", p.get("body_html") or "")
        body = clean(re.sub(r"&[a-z]+;", " ", body))
        title = p["title"]
        text = (f"{title}. {title} — {p.get('product_type') or 'منتج'}. "
                f"السعر: {p['variants'][0]['price']} جنيه. Price: {p['variants'][0]['price']} EGP. "
                f"Variants: {variants}. {body}")
        out.append({"id": f"product:{p['handle']}", "kind": "product", "lang": "ar",
                    "title": p["title"], "section": p.get("product_type") or "منتج",
                    "url": f"https://luviracosmetics.com/products/{p['handle']}",
                    "text": clean(text), "price": float(p["variants"][0]["price"]),
                    "variants": [{"title": v["title"], "price": float(v["price"])} for v in p["variants"]]})
    return out


def page_chunks():
    out = []
    for path in sorted(RAW.glob("*.txt")):
        raw = path.read_text(encoding="utf-8")
        url = re.search(r"^URL: (.+)$", raw, re.M).group(1)
        title = re.search(r"^TITLE: (.+)$", raw, re.M).group(1).split("\n")[0]
        body = raw.split("\n\n", 1)[-1]
        section = title
        buf = []
        for line in body.splitlines():
            if line.startswith("#"):
                if buf:
                    out.append(_chunk(url, title, section, "\n".join(buf)))
                section = line.lstrip("# ").strip() or title
                buf = []
            elif line.strip():
                buf.append(line.strip())
        if buf:
            out.append(_chunk(url, title, section, "\n".join(buf)))
    return [c for c in out if len(c["text"]) > 40]


def _quotable(url):
    """Marketing and landing pages stay searchable but are not quoted as an answer."""
    path = url.replace("https://luviracosmetics.com", "").strip("/")
    return path.startswith("policies/") or path.startswith("pages/") or path.startswith("products/")


def _chunk(url, title, section, text):
    return {"id": f"page:{url.split('/')[-1]}:{section[:40]}", "kind": "page", "quotable": _quotable(url),
            "lang": "ar" if re.search(r"[\u0621-\u064A]", text) else "en",
            "title": title.strip(), "section": section.strip(), "url": url, "text": clean(text)}


def page_docs():
    """Each page also as one document, so a policy question has a whole-page target as well as sections."""
    out = []
    for path in sorted(RAW.glob("*.txt")):
        raw = path.read_text(encoding="utf-8")
        url = re.search(r"^URL: (.+)$", raw, re.M).group(1)
        title = re.search(r"^TITLE: (.+)$", raw, re.M).group(1).split("\n")[0]
        body = raw.split("\n\n", 1)[-1]
        if len(body.strip()) < 120:
            continue
        out.append({"id": f"doc:{url.split('/')[-1]}", "kind": "page", "lang": "ar" if re.search(r"[\u0621-\u064A]", body) else "en",
                    "title": title.strip(), "section": "whole page", "url": url, "quotable": False,
                    "text": clean(body)[:4000]})
    return out


def main():
    chunks = product_chunks() + page_docs() + page_chunks()
    with OUT.open("w", encoding="utf-8") as fh:
        for c in chunks:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")
    kinds = {}
    for c in chunks:
        kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
    print(f"wrote {OUT.relative_to(ROOT)}: {len(chunks)} passages {kinds}")


if __name__ == "__main__":
    main()
