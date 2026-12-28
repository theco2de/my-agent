"""데몬 Slack 전송 시험. 로컬 임시 수신기만 사용하고, 요약은 대체 함수로 바꾼다."""
import json, sys, threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import geeknews_daemon as d

got, status = [], [200]
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        got.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(status[0]); self.end_headers()
    def log_message(self, *a): pass

srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
hook = f"http://127.0.0.1:{srv.server_port}/SECRET-HOOK"
d.curate = lambda client, articles, *a, **k: articles  # 선별은 test_curate.py에서 시험
d.summarize_with_solar = lambda a: {"summary": "시험 요약", "why": "시험"}
d.LOG_DIR = Path(sys.argv[1])  # 결과 파일은 임시 폴더에
art = [{"title": "t", "link": "https://example.com", "published": "2026-12-24", "content": "c"}]
def run(hook_url, code=200, feed_ok=True):
    d.SLACK_WEBHOOK_URL, status[0] = hook_url, code
    d.fetch_articles = (lambda: [dict(a) for a in art]) if feed_ok else (lambda: (_ for _ in ()).throw(OSError("x")))
    got.clear()
    d.run_workflow(datetime.now(timezone.utc))
    return list(got)

r = run(hook); print("정상 전송", len(r) == 1 and "다이제스트" in r[0]["text"])
r = run(hook, feed_ok=False); print("실패 안내 전송", len(r) == 1 and r[0]["text"] == d.FAILURE_TEXT)
r = run(hook, code=500); print("전송 오류 시 3회 시도", len(r) == 3)
r = run(""); print("웹훅 없으면 건너뜀", r == [])
r = run("bad-SECRET-HOOK"); print("잘못된 주소에도 중단 없음", r == [])
srv.shutdown()
