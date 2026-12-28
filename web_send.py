#!/usr/bin/env python3
"""수동 발송 웹페이지. 실행: .venv/bin/python web_send.py  → http://127.0.0.1:8765
이 Mac에서만 열리며, 중지는 Ctrl+C."""
import json
import secrets
import signal
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import curate
import geeknews_daemon as daemon

PORT = 8765
TOKEN = secrets.token_urlsafe(24)  # 다른 사이트가 몰래 발송을 요청하지 못하게 막는 값
busy = threading.Lock()

PAGE = """<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>GeekNews 수동 발송</title>
<style>body{font:16px/1.7 -apple-system,sans-serif;max-width:720px;margin:32px auto;padding:0 16px;background:#eef1f6;color:#1b2430}
.card{background:#fff;border:1px solid #d7dce4;border-radius:14px;padding:20px 24px;margin-bottom:16px}
button{font:inherit;font-weight:700;background:#1d5fc4;color:#fff;border:0;border-radius:8px;padding:10px 22px;cursor:pointer}
button:disabled{opacity:.5;cursor:wait}#status{font-weight:700}li{margin-bottom:12px}
.vote{background:#fff;border:1px solid #d7dce4;padding:2px 10px;margin-right:6px}.vote.on{background:#dbe8ff;border-color:#1d5fc4}
small{color:#5b6779}</style>
<div class="card"><h1>GeekNews 수동 발송</h1>
<p>아직 안 보낸 기사 중 최대 6건을 골라 요약해 Slack 채널로 <b>실제 전송</b>합니다.</p>
<button id="send">지금 보내기</button><p id="status"></p></div>
<div class="card" id="result" hidden><h2>보낸 내용</h2><ol id="list"></ol></div>
<div class="card"><h2>취향 알려주기</h2><p>👍·👎는 다음 발송의 기사 선별에 반영됩니다. 다시 누르면 취소됩니다.</p>
<ul id="cands"><li>불러오는 중…</li></ul></div>
<script>
const $=id=>document.getElementById(id);
const H={"X-Token":"__TOKEN__"};
function row(a){
  const li=document.createElement("li"),t=document.createElement(a.link.startsWith("https://")?"a":"span");
  t.textContent=a.title;if(t.tagName==="A"){t.href=a.link;t.target="_blank";t.rel="noopener"}
  const note=document.createElement("small");note.textContent=a.sent?" · 보냄":"";
  li.append(t,note,document.createElement("br"));
  const buttons=[[1,"👍"],[-1,"👎"]].map(([v,label])=>{const b=document.createElement("button");b.textContent=label;b.value=v;
    b.className="vote"+(a.vote===v?" on":"");
    b.onclick=async()=>{const vote=a.vote===v?0:v;
      const res=await fetch("/vote",{method:"POST",headers:H,body:JSON.stringify({link:a.link,vote})});
      if(!res.ok){$("status").textContent=(await res.json()).message;return}
      a.vote=vote;buttons.forEach(x=>x.className="vote"+(+x.value===vote?" on":""))};
    return b});
  li.append(...buttons);return li;
}
async function loadCandidates(){
  try{const d=await (await fetch("/candidates",{headers:H})).json();
    if(!d.articles)throw new Error(d.message);
    $("cands").replaceChildren(...d.articles.map(row));
  }catch(e){$("cands").textContent="기사 목록을 불러오지 못했어요. 새로고침해 주세요."}
}
loadCandidates();
$("send").onclick=async()=>{
  if(!confirm("Slack 채널로 지금 보낼까요?"))return;
  $("send").disabled=true;$("result").hidden=true;$("status").textContent="수집·요약 중입니다. 잠시 기다려 주세요…";
  try{
    const res=await fetch("/send",{method:"POST",headers:{"X-Token":"__TOKEN__"}});
    const d=await res.json();
    $("status").textContent=d.message;
    $("list").replaceChildren(...(d.articles||[]).map(a=>{const li=document.createElement("li"),b=document.createElement("b");
      b.textContent=a.title;li.append(b,document.createElement("br"),a.summary||"(요약 없음)");return li}));
    $("result").hidden=!(d.articles||[]).length;
  }catch(e){$("status").textContent="서버에 연결하지 못했어요. 터미널에서 web_send.py가 켜져 있는지 확인해 주세요."}
  $("send").disabled=false;
  loadCandidates();
};
</script></html>"""


def send_now() -> dict:
    out = daemon.run_workflow(datetime.now(timezone.utc))
    if out.get("skipped"):
        message = "ℹ️ 지난번 이후 새 기사가 없어 보내지 않았어요."
    elif not out["sent"]:
        message = "❌ Slack 전송에 실패했어요. 터미널 로그와 .env의 웹훅을 확인해 주세요."
    elif out.get("failed"):
        message = "⚠️ 피드 수집에 실패해 대체 안내를 Slack으로 보냈어요."
    else:
        message = f"✅ {datetime.now():%H:%M} Slack 전송 완료"
    return {"message": message, "articles": [{"title": f"[{a.get('category', '기타')}] {a['title']}", "summary": a["summary"]} for a in out.get("articles", [])]}


def db_path():
    return daemon.LOG_DIR / "work" / "digest.db"


def candidates() -> list:
    """피드의 최신 기사와 내가 남긴 반응."""
    articles = daemon.fetch_articles()
    curate.record_seen(db_path(), articles)
    votes = curate.load_votes(db_path())
    sent = {h["link"] for h in curate.load_history(db_path())}
    return [{"title": a["title"], "link": a["link"], "sent": a["link"] in sent,
             "vote": votes.get(a["link"], (0,))[0]} for a in articles]


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        data = (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def local_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_GET(self):
        if self.local_host() and self.path == "/candidates":
            if self.headers.get("X-Token") != TOKEN:
                return self.reply(403, {"message": "요청이 거부됐어요. 페이지를 새로고침해 주세요."})
            try:
                return self.reply(200, {"articles": candidates()})
            except Exception as e:
                daemon.logger.error(f"후보 불러오기 실패: {type(e).__name__}")
                return self.reply(502, {"message": "피드를 가져오지 못했어요."})
        if not self.local_host() or self.path != "/":
            return self.reply(404, {"message": "없는 페이지예요."})
        self.reply(200, PAGE.replace("__TOKEN__", TOKEN), "text/html")

    def vote(self):
        try:
            data = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 4096)))
            link, vote = data["link"], data["vote"]
            if not isinstance(link, str) or vote not in (-1, 0, 1):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.reply(400, {"message": "잘못된 요청이에요."})
        if not curate.set_vote(db_path(), link, vote):
            return self.reply(404, {"message": "목록에 없는 기사예요."})
        self.reply(200, {"vote": vote})

    def do_POST(self):
        if not self.local_host() or self.path not in ("/send", "/vote") or self.headers.get("X-Token") != TOKEN:
            return self.reply(403, {"message": "요청이 거부됐어요. 페이지를 새로고침해 주세요."})
        if self.path == "/vote":
            return self.vote()
        if not busy.acquire(blocking=False):
            return self.reply(409, {"message": "이미 보내는 중이에요."})
        try:
            self.reply(200, send_now())
        except Exception as e:
            daemon.logger.error(f"수동 발송 실패: {type(e).__name__}")
            self.reply(500, {"message": f"❌ 발송 중 오류가 났어요 ({type(e).__name__}). 터미널 로그를 확인해 주세요."})
        finally:
            busy.release()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    # daemon 모듈이 바꾼 신호 처리를 되돌려야 Ctrl+C로 꺼진다
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"브라우저에서 열기: http://127.0.0.1:{PORT}  (중지: Ctrl+C)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n중지했어요.")
