"""Run a scripted session and a scripted order, and write them to demo/index.html.

The demo page has to be readable without running anything, so the transcript is generated here and committed.
Run: python3 src/transcript.py
"""
import html
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from assistant import NO_AFFILIATION, Assistant, OrderFlow, catalogue  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SESSION = [
    "بكام شامبو لوفيرا؟",
    "الشحن بياخد كام يوم؟",
    "الاسترجاع خلال كام يوم؟",
    "How long does delivery take?",
    "بشرتي دهنية، إيه أحسن روتين؟",
    "How often should I use sunscreen?",
    "مين بيسلّم الطلبات؟",
]
ORDER = [("شامبو", 2), ("بلسم", 1)]


def bubble(text, cls, meta=None, rtl=True):
    body = html.escape(text).replace("\n", "<br>")
    m = f'<div class="meta">{html.escape(meta)}</div>' if meta else ""
    return f'<div class="msg {cls}" dir="{"rtl" if rtl else "ltr"}">{body}{m}</div>'


def main():
    a = Assistant()
    turns = []
    for question in SESSION:
        r = a.ask(question)
        rtl = r["lang"] == "ar"
        meta = ("المصدر: " + " | ".join(f"{s['section']} — {s['url']}" for s in r["sources"])) if r["mode"] == "grounded" \
            else "إجابة عامة، مش من صفحات لوفيرا"
        turns.append(bubble(question, "user", rtl=rtl))
        turns.append(bubble(r["answer"], "bot" + (" fallback" if r["mode"] == "fallback" else ""), meta, rtl))

    flow = OrderFlow(catalogue())
    steps = []
    for name, qty in ORDER:
        res = flow.add(name, qty)
        steps.append(bubble(f"{name} × {qty}", "user", rtl=False))
        steps.append(bubble(f"أضفنا {res['item']} — {res['price']:.0f} جنيه للقطعة، الإجمالي قبل الشحن {res['subtotal']:.0f} جنيه",
                            "bot", rtl=True))
    flow.set_address("عميل تجريبي", "01000000000", "الجيزة", "عنوان تجريبي")
    flow.set_payment("cod")
    done = flow.confirm()
    steps.append(bubble("تأكيد الطلب", "user", rtl=True))
    steps.append(bubble(f"تم تأكيد الطلب التجريبي {done['order_number']}\nالمجموع {done['subtotal']:.0f} جنيه، "
                        f"الشحن {done['shipping']:.0f} جنيه، الإجمالي {done['total']:.0f} جنيه\n{done['notice']}",
                        "bot", rtl=True))

    report = json.loads((ROOT / "eval" / "report_heldout.json").read_text(encoding="utf-8"))
    page = f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>مساعد لوفيرا — عرض تجريبي مستقل</title>
<style>
  :root {{ --bg:#0f1419; --card:#161d24; --line:#243039; --ink:#eef2f6; --muted:#93a4b4; --accent:#5cc8a1; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); font-family:-apple-system,"Segoe UI",Roboto,Arial,sans-serif; }}
  .wrap {{ max-width:860px; margin:0 auto; padding:20px 16px 52px; }}
  .banner {{ border:1px solid #7a5a3a; background:#1d1712; color:#e8c9a0; border-radius:10px; padding:11px 13px;
             font-size:13.5px; margin-bottom:14px; }}
  h1 {{ font-size:21px; margin:0 0 6px; }}
  h2 {{ font-size:15px; margin:22px 0 8px; }}
  .muted {{ color:var(--muted); font-size:12.5px; }}
  .msg {{ padding:10px 13px; border-radius:12px; margin-bottom:10px; font-size:14px; line-height:1.65;
          overflow-wrap:anywhere; word-break:break-word; max-width:100%; }}
  body, .wrap {{ overflow-x:hidden; }}
  code {{ overflow-wrap:anywhere; }}
  .user {{ background:#22303b; margin-inline-start:auto; max-width:88%; }}
  .bot {{ background:var(--card); border:1px solid var(--line); max-width:92%; }}
  .bot.fallback {{ border-color:#7a5a3a; }}
  .meta {{ font-size:11px; color:var(--muted); margin-top:6px; }}
  table.eval {{ border-collapse:collapse; font-size:12px; }}
  table.eval th, table.eval td {{ border:1px solid var(--line); padding:5px 8px; text-align:right; }}
  footer {{ color:var(--muted); font-size:12px; border-top:1px solid var(--line); margin-top:26px; padding-top:12px; }}
  a {{ color:var(--accent); }}
</style>
</head>
<body>
<div class="wrap">
  <div class="banner">{html.escape(NO_AFFILIATION)}</div>
  <h1>مساعد لوفيرا — عرض تجريبي مستقل</h1>
  <p class="muted">جلسة محفوظة، مش نموذج شغال: كل إجابة تحت اتولدت من كود الاسترجاع في <code>src/</code> على صفحات لوفيرا
     المنشورة، ومكتوب معاها المصدر. لو السؤال مش في صفحاتهم، الإجابة بتيجي من معرفة عامة ومكتوب قدامها إنها مش من
     صفحاتهم.</p>
  <h2>أسئلة وأجوبة</h2>
  {chr(10).join(turns)}
  <h2>طلب تجريبي</h2>
  {chr(10).join(steps)}
  <h2>التقييم (30 سؤال محجوز، اتعمل مرة واحدة بعد التعديلات)</h2>
  <table class="eval">
    <tr><th>المقياس</th><th>النتيجة</th></tr>
    <tr><td>دقة الإجابات من صفحات لوفيرا</td><td>{report['grounded_accuracy']:.1%} ({report['grounded_questions']} سؤال)</td></tr>
    <tr><td>دقة الإجابات العامة</td><td>{report['fallback_accuracy']:.1%} ({report['fallback_questions']} سؤال)</td></tr>
    <tr><td>اختيار المسار الغلط</td><td>{report['mode_error_rate']:.1%} ({report['mode_errors']} من {report['grounded_questions'] + report['fallback_questions']})</td></tr>
    <tr><td>نجاح تدفق الطلب</td><td>{report['order_pass_rate']:.0%} ({report['order_cases']} حالات)</td></tr>
  </table>
  <footer>
    بيانات المنتجات والأسعار والسياسات ملك لوفيرا، واتقرأت من صفحاتها العامة يوم 2026-12-23؛ قائمة الروابط موجودة في
    <code>corpus/raw/manifest.json</code>. مفيش لوجو أو أصول علامة تجارية مستخدمة هنا. الكود برخصة MIT.
    التشغيل محليًا: <code>python3 app/server.py</code>.
  </footer>
</div>
</body>
</html>
"""
    (ROOT / "demo" / "index.html").write_text(page, encoding="utf-8")
    (ROOT / "demo" / "transcript.json").write_text(json.dumps({"session": SESSION, "order": done},
                                                               ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote demo/index.html: {len(SESSION)} turns, order {done['order_number']}, total {done['total']}")


if __name__ == "__main__":
    main()
