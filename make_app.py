#!/usr/bin/env python3
"""가장 최근 다이제스트(work/slack_demo.json)로 결과 화면 app/index.html을 만든다."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
data = json.loads((ROOT / "work/slack_demo.json").read_text(encoding="utf-8"))
arts, n = data["articles"], len(data["articles"])
e = html.escape
cards = "".join(
    f'<li><h2>{e(a["title"])}</h2><p class="date">{e(a["category"] + " · ") if a.get("category") else ""}{e(a["published"][:10])}</p><p>{e(a["summary"] or "요약 생성 실패")}</p>'
    f'<p class="why"><b>왜 중요한지</b> {e(a["why"] or "아직")}</p>'
    f'<a href="{e(a["link"])}">기사 보기 · 출처: GeekNews</a></li>' for a in arts)
page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GeekNews 아침 다이제스트</title><style>
body{{margin:0;padding:24px 16px 48px;background:#eef1f6;color:#1b2430;font:17px/1.7 "Apple SD Gothic Neo","Malgun Gothic",sans-serif;word-break:keep-all}}
main{{max-width:760px;margin:0 auto}}header{{background:#14233b;color:#fff;border-radius:16px;padding:24px}}h1{{margin:0;font-size:28px}}
ol{{list-style:none;padding:0;counter-reset:n}}li{{counter-increment:n;background:#fff;border:1px solid #d7dce4;border-left:6px solid #1d5fc4;border-radius:14px;padding:18px 22px;margin-top:14px}}
h2{{font-size:20px;margin:0;line-height:1.45}}h2::before{{content:counter(n) ". ";color:#1d5fc4}}.date{{margin:2px 0;color:#5b6779;font-size:14px}}
.why{{background:#f3f6fb;border-radius:8px;padding:8px 12px;font-size:15px}}a{{display:inline-block;background:#1d5fc4;color:#fff;border-radius:8px;padding:6px 14px;text-decoration:none;font-size:15px}}
footer{{color:#5b6779;font-size:14px;margin-top:16px}}</style></head><body><main>
<header><h1>GeekNews 아침 다이제스트</h1><p>{e(data["date"])} · GeekNews 공식 RSS 상위 기사 {n}건 요약</p></header>
<ol>{cards}</ol>
<footer><p>출처: <a href="https://feeds.feedburner.com/geeknews-feed">GeekNews 공식 RSS</a></p>
<p>요약은 AI(Solar)가 피드에 담긴 내용만으로 작성했습니다. 보낸 기사, 같은 사건, 광고·채용 글은 걸러 냅니다.</p>
<p>수집에 실패하면 3번 다시 시도한 뒤 대체 안내를 Slack으로 보냅니다.</p></footer>
</main></body></html>"""
(ROOT / "app/index.html").write_text(page, encoding="utf-8")
print(f"app/index.html 생성: {data['date']} 기사 {n}건")
