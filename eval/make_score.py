import csv, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
def read(p):
    with open(ROOT / p, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
cases, r1, r2 = read("eval/cases.csv"), read("work/run1.csv"), read("work/run2.csv")
# 초기 판정: {id: (판정, 비고)}. 나머지는 맞음.
g1 = {6: ("고침", "입력 · 광고 문구(평생 무료)를 그대로 옮김"), 7: ("고침", "모델 한계 · 독립 확장을 잃었다는 내용 누락"),
      8: ("틀림", "지어냄 · 빈 본문인데 성능·AI 기능을 만들어 냄"), 9: ("틀림", "입력 · 광고를 기술 소식처럼 의미 부여"),
      10: ("고침", "입력 · 본문에 내용이 없다고 밝히지 않고 의미를 추측")}
g2 = {1: ("고침", "형식 · '왜 중요한지'가 요약 줄에 붙어 별도 칸이 빔"), 6: ("고침", "입력 · 광고 문구(평생 무료)가 남음")}
rows = []
for c, a, b in zip(cases, r1, r2):
    i = int(c["id"])
    text = (ROOT / "sample" / c["입력"]).read_text(encoding="utf-8")
    rows.append({"id": i, "kind": c["종류"], "input": text[:120], "expected": c["기대 답"], "r": [a["결과"], b["결과"]],
                 "g": [g1.get(i, ("맞음", ""))[0], g2.get(i, ("맞음", ""))[0]],
                 "n": [g1.get(i, ("", ""))[1], g2.get(i, ("", ""))[1]]})
data = json.dumps(rows, ensure_ascii=False).replace("<", "\\u003c")
page = """<!doctype html><html lang="ko"><meta charset="utf-8"><title>GeekNews 요약 채점표</title>
<style>body{font:14px/1.6 sans-serif;margin:16px;color:#1b2430;background:#fff}table{border-collapse:collapse;width:100%}
th,td{border:1px solid #d7dce4;padding:8px;vertical-align:top;text-align:left}td{white-space:pre-wrap;overflow-wrap:anywhere}
#top{position:sticky;top:0;background:#fff;padding:8px 0;font-weight:700;font-size:16px}
button{margin:6px 4px 4px 0;cursor:pointer}button.on{background:#1d5fc4;color:#fff}textarea{width:95%;min-height:48px}</style>
<h1>GeekNews 요약 채점표 (10건)</h1><p>점수 = 맞음 개수 / 10. 처음 표시된 판정은 AI 초안입니다.</p>
<div id="top"></div><table><thead><tr><th>id</th><th>입력</th><th>기대 답</th><th>1차</th><th>2차</th></tr></thead><tbody></tbody></table>
<script>
const rows=__DATA__, KEY="geeknews-score";
let s={};try{s=JSON.parse(localStorage.getItem(KEY))||{}}catch(e){}
const get=(k,d)=>s[k]??d, set=(k,v)=>{s[k]=v;try{localStorage.setItem(KEY,JSON.stringify(s))}catch(e){}};
function total(){document.getElementById("top").textContent=[0,1].map(n=>{const c={"맞음":0,"고침":0,"틀림":0};
rows.forEach(r=>c[get("g"+n+r.id,r.g[n])]++);return `${n+1}차: 맞음 ${c["맞음"]} · 고침 ${c["고침"]} · 틀림 ${c["틀림"]} → 점수 ${c["맞음"]} / 10`}).join("   |   ")}
const tb=document.querySelector("tbody");
rows.forEach(r=>{const tr=tb.insertRow();[r.id,r.kind+"\\n"+r.input,r.expected].forEach(t=>tr.insertCell().textContent=t);
[0,1].forEach(n=>{const td=tr.insertCell();td.append(r.r[n]||"(비어 있음)",document.createElement("br"));
const bs=["맞음","고침","틀림"].map(v=>{const b=document.createElement("button");b.textContent=v;
b.onclick=()=>{set("g"+n+r.id,v);bs.forEach(x=>x.classList.toggle("on",x===b));total()};
b.classList.toggle("on",get("g"+n+r.id,r.g[n])===v);td.append(b);return b});
const t=document.createElement("textarea");t.placeholder="비고";t.value=get("n"+n+r.id,r.n[n]);t.oninput=()=>set("n"+n+r.id,t.value);
td.append(document.createElement("br"),t)})});
total();
</script></html>"""
(ROOT / "eval/score.html").write_text(page.replace("__DATA__", data), encoding="utf-8")
