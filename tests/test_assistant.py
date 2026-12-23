"""Checks for the router, the two answer paths, the order flow and the corpus."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from assistant import NO_AFFILIATION, Assistant, OrderFlow, catalogue  # noqa: E402
from router import route  # noqa: E402
from text import is_arabic, tokens  # noqa: E402

failures = []


def check(name, cond, detail=""):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  <- {detail}"))
    if not cond:
        failures.append(name)


chunks = [json.loads(l) for l in (ROOT / "corpus" / "chunks.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
check("corpus has 19 products", sum(c["kind"] == "product" for c in chunks) == 19)
check("corpus has page sections", sum(c["kind"] == "page" for c in chunks) > 40)
check("every passage carries a source URL", all(c["url"].startswith("https://luviracosmetics.com") for c in chunks))
manifest = json.loads((ROOT / "corpus" / "raw" / "manifest.json").read_text(encoding="utf-8"))
check("manifest records the crawl date", manifest["crawled"] == "2026-12-23")
check("manifest lists every source", len(manifest["sources"]) >= 10)

a = Assistant()
price = a.ask("بكام الشامبو؟")
check("price question is grounded", price["mode"] == "grounded")
check("price answer carries the real price", "330" in price["answer"])
check("price answer cites the product page", any("products/" in s["url"] for s in price["sources"]))
ship = a.ask("الشحن بياخد كام يوم؟")
check("shipping question is grounded", ship["mode"] == "grounded")
advice = a.ask("بشرتي دهنية، إيه أحسن روتين؟")
check("advice question falls back", advice["mode"] == "fallback")
check("fallback says it is not from the company's pages", "لوفيرا" in advice["answer"] or "Luvira" in advice["answer"])
check("fallback carries no company sources", advice["sources"] == [])
english = a.ask("What is the return window?")
check("english policy question stays grounded", english["mode"] == "grounded")
check("english policy answer labels the translation", "translation" in english["answer"].lower())
check("no answer blends the two paths",
      all(("general" not in r["answer"].lower()) or r["mode"] == "fallback" for r in [price, ship, advice, english]))

flow = OrderFlow(catalogue())
flow.add("شامبو", 2)
check("order subtotal is right", flow.subtotal() == 660)
check("shipping is charged under 1,000", flow.shipping() == 60)
flow.set_address("عميل", "0100", "الجيزة", "عنوان")
flow.set_payment("cod")
done = flow.confirm()
check("order confirms with a demo number", done["ok"] and done["order_number"].startswith("LUV-DEMO-"))
check("order total is right", done["total"] == 720)
check("order confirmation says nothing was sent", "لم يتم إرسال" in done["notice"])
check("incomplete order is refused", OrderFlow(catalogue()).confirm()["ok"] is False)

report = json.loads((ROOT / "eval" / "report_heldout.json").read_text(encoding="utf-8"))
check("held-out report exists", report["grounded_questions"] + report["fallback_questions"] == 30)
check("mode error rate under 10%", report["mode_error_rate"] < 0.1, report["mode_error_rate"])
check("order flow passes every case", report["order_pass_rate"] == 1.0)
check("independence line exists", "Not affiliated" in NO_AFFILIATION)
page = (ROOT / "demo" / "index.html").read_text(encoding="utf-8")
check("demo page states independence above the content", page.index("Not affiliated") < page.index("أسئلة وأجوبة"))
check("demo page has no logo image", "<img" not in page.lower())

print()
if failures:
    print(f"{len(failures)} check(s) failed: {', '.join(failures)}")
    sys.exit(1)
print("all checks passed")
