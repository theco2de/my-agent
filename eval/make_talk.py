from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
HEAD = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{t}</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#eef1f6;color:#1b2430;font-family:"Apple SD Gothic Neo","Malgun Gothic",sans-serif;font-size:22px;line-height:1.45;word-break:keep-all}}
.screen{{min-height:100vh;padding:20px 48px;display:flex;flex-direction:column;justify-content:center;gap:18px}}
h1{{margin:0;font-size:40px;line-height:1.3}}h2{{margin:0 0 6px;font-size:26px;color:#1d5fc4}}p{{margin:0}}
.row{{display:grid;gap:18px}}.card{{background:#fff;border:1px solid #d7dce4;border-radius:16px;padding:20px}}
table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #d7dce4;padding:8px 14px;text-align:left;vertical-align:top}}
th{{background:#f3f6fb}}strong{{color:#1d5fc4}}small{{color:#5b6779;font-size:17px}}
.flow{{grid-template-columns:repeat(6,1fr);gap:12px}}.flow .card{{padding:14px;font-size:18px}}.flow b{{display:block;color:#1d5fc4;font-size:21px;margin-bottom:6px}}
@media(max-width:800px){{.screen{{padding:16px}}.row{{grid-template-columns:1fr!important}}table{{font-size:15px}}}}</style></head><body>
"""


def table(rows, widths=()):
    cols = "".join(f'<col style="width:{w}">' for w in widths)
    head = "<tr>" + "".join(f"<th>{c}</th>" for c in rows[0]) + "</tr>"
    body = "".join(f"<tr><th>{r[0]}</th>" + "".join(f"<td>{c}</td>" for c in r[1:]) + "</tr>" for r in rows[1:])
    return f"<table>{cols}{head}{body}</table>"


flow = [
    ("① 모으기", "아침 8시에 GeekNews 최신 글 20개를 가져옵니다"),
    ("② 거르기", "이미 보낸 글과 싫다고 한 글을 뺍니다"),
    ("③ 고르기", "광고와 같은 사건을 빼고 6개까지 고릅니다"),
    ("④ 요약하기", "소개글에 있는 내용만 짧게 씁니다"),
    ("⑤ 확인하기", "없는 내용이 섞였으면 다시 씁니다"),
    ("⑥ 보내기", "Slack으로 보내고 기록을 남깁니다"),
]
skills = [
    ("select-news", "고르기", "무엇을 보낼지 정합니다", "사람 채점 전"),
    ("summarize-news", "요약하기", "지어내지 않고 요약합니다", "핵심 반영 4.0 → 4.9점"),
    ("verify-summary", "확인하기", "틀린 내용을 찾아냅니다", "거짓 문장 20개 중 20개 발견"),
    ("judge-summary", "시험할 때", "같은 기준으로 채점합니다", "사람 판정과 비교 전"),
]

intro = HEAD.format(t="과제 소개") + """<style>body{font-size:26px}.screen{gap:28px;padding:32px 64px}h1{font-size:46px}h2{font-size:30px;margin-bottom:8px}
.lead{font-size:30px}.chips{display:flex;flex-wrap:wrap;gap:10px;align-items:center;font-weight:700}.chips span{background:#1d5fc4;color:#fff;border-radius:999px;padding:8px 22px}
.chips i{font-style:normal;color:#5b6779}table{font-size:23px}th,td{padding:10px 20px}.card{padding:26px}.num{display:block;font-size:30px;color:#1d5fc4;margin-bottom:10px}
.res{margin-top:14px;border-top:1px solid #d7dce4;padding-top:12px;font-weight:700}.tag{color:#5b6779;font-size:21px}small{font-size:18px}</style>
<section class="screen"><h1>GeekNews 아침 다이제스트</h1>
<p class="lead">아침마다 <strong>읽을 만한 기술 소식 6개</strong>를 골라 Slack으로 보내 줍니다.</p>
<div class="row" style="grid-template-columns:1fr 1fr">
<div class="card"><h2>누가 쓰나</h2><p>매일 아침 GeekNews를 보는 개발자와 학습자</p></div>
<div class="card"><h2>무엇이 불편한가</h2><p>다 읽을 시간이 없어 중요한 소식을 놓칩니다</p></div></div>
<div class="chips">""" + "<i>→</i>".join(f"<span>{t[2:]}</span>" for t, _ in flow) + """</div>
""" + table([
    ("바뀌는 숫자", "지금", "목표"),
    ("보낸 기사 수", "6개 중 6개", "<strong>5개 이상</strong>"),
    ("요약에 핵심이 담김", "4개 중 4개 (AI 판정)", "<strong>4개 중 3개 이상</strong>"),
    ("링크와 출처 표시", "100%", "<strong>100%</strong>"),
    ("실패하면 안내 보내기", "3번 중 3번", "<strong>100%</strong>"),
], ("40%", "34%", "26%")) + """</section>
<section class="screen"><h1>어떻게 동작하나</h1>
<div class="row" style="grid-template-columns:repeat(3,1fr)">""" + "".join(f'<div class="card"><b class="num">{t}</b>{d}</div>' for t, d in flow) + """</div>
<p class="card">👍·👎를 누르면 <strong>다음에 고를 때 반영</strong>합니다. 같은 회사 소식은 2개까지만 담습니다.</p></section>
<section class="screen"><h1>어떤 스킬을 썼나</h1>
<p class="lead">AI가 판단하는 일마다 <strong>지시문(스킬)</strong>을 따로 만들었습니다.</p>
<div class="row" style="grid-template-columns:1fr 1fr">""" + "".join(
    f'<div class="card"><p class="tag">{when}</p><h2>{name}</h2><p>{what}</p><p class="res">{result}</p></div>' for name, when, what, result in skills) + """</div>
<small>점수와 발견 수는 기사 20개를 AI가 시험한 값이며, 사람 확인 전입니다. 처음 정한 작업 순서와 통과 기준은 geeknews-digest-workflow 스킬에 있습니다.</small></section>
</body></html>
"""

steps = [
    ("일주일 뒤", "① 정확하게", "요약을 믿을 수 있게", ["소개글이 아닌 <b>원문</b>을 읽고 요약", "원문에 없는 내용은 걸러내기", "다음 확장을 위해 단계별로 코드 나누기"],
     "요약만 보고도 판단할 수 있습니다", "사람이 채점한 30건 중 27건 통과"),
    ("한 달 뒤", "② 넓게", "더 많은 소식을, 내 취향대로", ["뉴스 출처를 <b>3곳 이상</b>으로", "Slack에서 바로 👍·👎", "컴퓨터를 꺼도 되게 서버로 옮기기"],
     "놓치던 소식까지 골라 받습니다", "2주 동안 6건 중 4건 이상이 ‘읽을 만함’"),
    ("세 달 뒤", "③ 함께", "팀이 같이 쓰는 서비스", ["<b>채널마다</b> 다른 다이제스트", "요약은 한 번만, 고르기는 사람마다", "한 주 흐름 정리와 질문 답변"],
     "팀이 같은 흐름을 공유합니다", "5명이 4주 연속 사용, 발송 성공 99%"),
]
cards = "".join(
    f'<div class="card step"><h2>{when}</h2><p class="tag">{tag}</p><h3>{title}</h3><ul>' + "".join(f"<li>{x}</li>" for x in items)
    + f'</ul><p class="change">{change}</p><p class="goal"><small>목표</small><br><strong>{goal}</strong></p></div>'
    for when, tag, title, items, change, goal in steps)
road = HEAD.format(t="로드맵") + """<style>.step{display:flex;flex-direction:column;gap:12px;padding:24px}.tag{font-weight:700;color:#5b6779}
h3{margin:0;font-size:28px;line-height:1.35}ul{margin:0;padding-left:22px}li{margin-bottom:8px}.change{margin-top:auto;background:#f3f6fb;border-radius:10px;padding:12px 14px}
.goal{border-top:1px solid #d7dce4;padding-top:10px}</style><section class="screen"><h1>검증 결과와 로드맵</h1>
<p class="card">요약 시험 10건: <strong>5/10 → 8/10</strong> (규칙 한 줄 추가, AI 판정)</p>
<div class="row" style="grid-template-columns:repeat(3,1fr)">""" + cards + """</div>
</section>
</body></html>
"""
(ROOT / "talk/intro.html").write_text(intro, encoding="utf-8")
(ROOT / "talk/roadmap.html").write_text(road, encoding="utf-8")
