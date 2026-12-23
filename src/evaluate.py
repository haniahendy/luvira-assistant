"""Evaluate grounded answers, fallback answers and the order flow. Run: python3 src/evaluate.py"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from assistant import Assistant, OrderFlow, catalogue  # noqa: E402
from text import normalise_arabic  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
EVAL = ROOT / "eval"


def flat(text):
    return re.sub(r"\s+", " ", normalise_arabic(text.lower()))


def main():
    a = Assistant()
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="grounded.jsonl"); ap.add_argument("--out", default="report.json")
    args = ap.parse_args()
    grounded = [json.loads(l) for l in (EVAL / args.set).read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = []
    for item in grounded:
        r = a.ask(item["question"])
        body = flat(r["answer"])
        if "general" in item:
            ok = r["mode"] == "fallback" and any(flat(g) in body for g in item["general"])
            outcome = "correct_fallback" if ok else ("wrong_mode" if r["mode"] != "fallback" else "fallback_miss")
        else:
            def fact_ok(f):
                return any(flat(alt) in body for alt in (f if isinstance(f, list) else [f]))
            ok = r["mode"] == "grounded" and all(fact_ok(f) for f in item["facts"])
            outcome = "correct_grounded" if ok else ("wrong_mode" if r["mode"] != "grounded" else "grounded_miss")
        rows.append({"id": item["id"], "question": item["question"], "mode": r["mode"], "outcome": outcome,
                     "answer": r["answer"][:400], "sources": r.get("sources", [])})

    g_rows = [r for r in rows if "facts" in next(i for i in grounded if i["id"] == r["id"])]
    f_rows = [r for r in rows if "general" in next(i for i in grounded if i["id"] == r["id"])]
    orders = [json.loads(l) for l in (EVAL / "order.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    order_rows = []
    for item in orders:
        flow = OrderFlow(catalogue())
        ok_items = all(flow.add(name, qty)["ok"] for name, qty in item["items"])
        flow.set_address("عميل تجريبي", "01000000000", item["city"], "عنوان تجريبي")
        flow.set_payment(item["payment"])
        result = flow.confirm()
        passed = (ok_items and result["ok"] and result["subtotal"] == item["expect_subtotal"]
                  and result["shipping"] == item["expect_shipping"] and result["total"] == item["expect_total"]
                  and result["order_number"].startswith("LUV-DEMO-"))
        order_rows.append({"id": item["id"], "passed": passed, "total": result.get("total"),
                           "expected": item["expect_total"], "number": result.get("order_number")})

    grounded_ok = sum(r["outcome"] == "correct_grounded" for r in g_rows)
    fallback_ok = sum(r["outcome"] == "correct_fallback" for r in f_rows)
    blended = sum(1 for r in g_rows + f_rows if r["outcome"] == "wrong_mode")
    report = {
        "grounded_questions": len(g_rows), "grounded_accuracy": round(grounded_ok / len(g_rows), 3),
        "fallback_questions": len(f_rows), "fallback_accuracy": round(fallback_ok / len(f_rows), 3),
        "mode_errors": blended, "mode_error_rate": round(blended / len(rows), 3),
        "order_cases": len(order_rows), "order_pass_rate": round(sum(o["passed"] for o in order_rows) / len(order_rows), 3),
        "rows": rows, "orders": order_rows,
    }
    (EVAL / args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("rows", "orders")}, indent=1))
    for r in rows:
        if r["outcome"] not in ("correct_grounded", "correct_fallback"):
            print("  FAIL", r["id"], r["outcome"], "|", r["question"][:50])


if __name__ == "__main__":
    main()
