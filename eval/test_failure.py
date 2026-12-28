"""실패 처리 시험: 접속 거부·깨진 응답·빈 피드에서 대체 안내가 나오는지 확인."""
import json, sys, threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import run_geeknews_demo as demo
import geeknews_daemon as daemon

sent = []
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers()
        self.wfile.write(b"<broken" if self.path == "/broken" else b"<feed xmlns='http://www.w3.org/2005/Atom'/>")
    def do_POST(self):
        sent.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(200); self.end_headers()
    def log_message(self, *a): pass

srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_port}"
demo.SLACK_WEBHOOK_URL = daemon.SLACK_WEBHOOK_URL = base + "/hook"   # 시험용 로컬 수신기 (실제 채널로 가지 않게 둘 다 바꾼다)
fail = ROOT / "work/slack_failure.json"
results = []
for name, url in [("접속 거부", "http://127.0.0.1:9/x"), ("깨진 응답", base + "/broken"), ("빈 피드", base + "/empty")]:
    demo.FEED_URL = daemon.FEED_URL = url
    before = len(sent); fail.unlink(missing_ok=True)
    demo.main()
    ok_demo = len(sent) == before + 1 and demo.FAILURE_TEXT in sent[-1]["text"] and fail.exists()
    fail.unlink(missing_ok=True)
    out = daemon.run_workflow(datetime.now(timezone.utc))
    ok_daemon = daemon.FAILURE_TEXT in out["slack_message"]["text"] and fail.exists()
    results.append((name, ok_demo, ok_daemon))
fail.unlink(missing_ok=True)
srv.shutdown()
for r in results:
    print(f"{r[0]}: demo={'통과' if r[1] else '실패'} daemon={'통과' if r[2] else '실패'}")
