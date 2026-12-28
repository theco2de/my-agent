"""수동 발송 페이지 시험. 실제 수집·요약·전송은 대체 함수로 바꿔 아무것도 보내지 않는다."""
import json, sys, threading, urllib.request, urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import web_send as w

calls, result = [], {"sent": True, "articles": [{"title": "시험 기사", "summary": "시험 요약"}]}
def fake(now):
    calls.append(1)
    return dict(result)
w.daemon.run_workflow = fake
srv = w.ThreadingHTTPServer(("127.0.0.1", 0), w.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_port}"

def req(path, method="GET", headers=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(base + path, method=method, headers=headers or {}), timeout=10) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()

code, page = req("/")
print("페이지 열림", code == 200 and "지금 보내기" in page)
print("비밀값 미포함", "hooks.slack.com" not in page and "UPSTAGE" not in page)
print("열기만 하면 발송 안 함", calls == [])
print("토큰 없는 요청 거부", req("/send", "POST")[0] == 403 and calls == [])
print("다른 Host 거부", req("/send", "POST", {"X-Token": w.TOKEN, "Host": "evil.example"})[0] == 403 and calls == [])
code, body = req("/send", "POST", {"X-Token": w.TOKEN})
print("버튼 요청 1회 발송", code == 200 and len(calls) == 1 and "전송 완료" in json.loads(body)["message"])
result["sent"] = False
print("전송 실패 표시", "실패" in json.loads(req("/send", "POST", {"X-Token": w.TOKEN})[1])["message"])
w.busy.acquire(); print("중복 발송 차단", req("/send", "POST", {"X-Token": w.TOKEN})[0] == 409); w.busy.release()
# 👍·👎: 임시 DB와 가짜 피드로 시험
import tempfile
w.daemon.LOG_DIR = Path(tempfile.mkdtemp())
w.daemon.fetch_articles = lambda: [{"title": "가", "link": "https://example.com/a", "content": "", "published": ""}]
h = {"X-Token": w.TOKEN}
def vote(link, v, headers=h):
    try:
        r = urllib.request.Request(base + "/vote", data=json.dumps({"link": link, "vote": v}).encode(), headers=headers, method="POST")
        with urllib.request.urlopen(r, timeout=10) as res:
            return res.status
    except urllib.error.HTTPError as e:
        return e.code
listing = lambda: json.loads(req("/candidates", headers=h)[1])["articles"]
print("토큰 없는 목록·반응 거부", req("/candidates")[0] == 403 and vote("https://example.com/a", 1, {}) == 403)
print("후보 목록 표시", listing()[0]["vote"] == 0)
print("반응 저장", vote("https://example.com/a", 1) == 200 and listing()[0]["vote"] == 1)
print("없는 기사·잘못된 값 거부", vote("https://example.com/zzz", 1) == 404 and vote("https://example.com/a", 5) == 400)
srv.shutdown()
