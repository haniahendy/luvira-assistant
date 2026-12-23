"""Local chat + demo checkout server for the Luvira assistant. No API key, no network, no order sent anywhere.

Run: python3 app/server.py   then open http://127.0.0.1:8000
"""
import json
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from assistant import NO_AFFILIATION, Assistant, OrderFlow, catalogue  # noqa: E402

ASSISTANT = Assistant()
FLOW = OrderFlow(catalogue())
PAGE = pathlib.Path(__file__).resolve().parent / "app.html"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.read_text(encoding="utf-8"), "text/html; charset=utf-8")
        elif self.path == "/catalogue":
            self._send(200, json.dumps([{"title": c["title"], "price": c["price"], "type": c.get("section")}
                                        for c in catalogue()], ensure_ascii=False))
        elif self.path == "/order":
            self._send(200, json.dumps({"state": FLOW.state, "subtotal": FLOW.subtotal(),
                                        "shipping": FLOW.shipping(), "total": FLOW.total()}, ensure_ascii=False))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        global FLOW
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/ask":
            question = (payload.get("question") or "").strip()
            if not question:
                self._send(400, json.dumps({"error": "question required"}))
                return
            self._send(200, json.dumps(ASSISTANT.ask(question), ensure_ascii=False))
        elif self.path == "/order/add":
            self._send(200, json.dumps(FLOW.add(payload["item"], int(payload.get("qty", 1))), ensure_ascii=False))
        elif self.path == "/order/address":
            self._send(200, json.dumps(FLOW.set_address(payload["name"], payload["phone"], payload["city"],
                                                        payload["address"]), ensure_ascii=False))
        elif self.path == "/order/payment":
            self._send(200, json.dumps(FLOW.set_payment(payload["method"]), ensure_ascii=False))
        elif self.path == "/order/confirm":
            self._send(200, json.dumps(FLOW.confirm(), ensure_ascii=False))
        elif self.path == "/order/reset":
            FLOW = OrderFlow(catalogue())
            self._send(200, json.dumps({"ok": True}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"http://127.0.0.1:{port}  ({len(ASSISTANT.index.chunks)} passages indexed)")
    print(NO_AFFILIATION)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
