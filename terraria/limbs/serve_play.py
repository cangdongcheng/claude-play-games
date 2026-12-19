"""serve_play.py [PORT] [test]   serves the situations page (terraria/web_scenarios) on 127.0.0.1 for the player, and keeps every
play, answer and comment it sends in terraria/limbs/play_inbox/ (one JSON file each, rewritten as a play goes on)."""
import json, os, re, sys, time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.normpath(os.path.join(HERE, "..", "web_scenarios"))
INBOX = os.path.join(HERE, "play_inbox_test" if "test" in sys.argv[2:] else "play_inbox")   # my tests never mix with the player's plays


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=WEB, **k)

    def do_POST(self):
        if self.path.rstrip("/") != "/save": return self.send_error(404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0))
            name = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(body["path"]))[:120]
            os.makedirs(INBOX, exist_ok=True)
            tmp = os.path.join(INBOX, name + ".tmp")
            with open(tmp, "w", encoding="utf-8") as f: json.dump(dict(body["data"], saved=time.strftime("%H:%M:%S")), f, ensure_ascii=False, indent=1)
            os.replace(tmp, os.path.join(INBOX, name + ".json"))
        except Exception as e:
            return self.send_error(400, str(e)[:100])
        self.send_response(200); self.send_header("Content-Length", "2"); self.end_headers(); self.wfile.write(b"ok")

    def log_message(self, *a): pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
    print(f"serving {WEB} on http://127.0.0.1:{port}/  inbox {INBOX}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
