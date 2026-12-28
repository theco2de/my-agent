"""verify-summary: 일부러 넣은 거짓 문장을 잡는지 시험. select-news: 사람이 채점할 표 작성.
실행: .venv/bin/python eval/check_skills.py  (judge.py 를 먼저 실행) · Slack에는 보내지 않는다."""
import csv, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import curate as c
import geeknews_daemon as d
import summarize as s

# 원문에 있을 수 없는 거짓 문장
LIES = [" 사용자는 이미 300만 명을 넘었다.", " 구글은 이를 공식 인수하기로 했다.", " 성능은 기존보다 47배 빨라졌다.",
        " 이 내용은 2019년에 처음 공개됐다.", " 정부는 이를 법으로 금지했다."]

rows = [r for r in csv.DictReader(open(ROOT / "eval/skill_eval.csv", encoding="utf-8-sig")) if r["version"] == "B"]
caught = false_alarm = 0
for i, r in enumerate(rows):
    article = {"title": r["title"], "content": r["source"]}
    clean = {"summary": r["summary"], "why": r["why"]}
    false_alarm += bool(s.unsupported(d.client, article, clean))
    caught += bool(s.unsupported(d.client, article, {**clean, "summary": clean["summary"] + LIES[i % len(LIES)]}))
print(f"verify-summary: 거짓 문장 {caught}/{len(rows)} 검출, 정상 요약 지적 {false_alarm}/{len(rows)}")

sheet = ROOT / "eval/select_sheet.csv"
if sheet.exists() and any(r["내 카테고리"] or r["읽을 만함(O/X)"] for r in csv.DictReader(open(sheet, encoding="utf-8-sig"))):
    sys.exit("select_sheet.csv 에 채점한 칸이 있어 덮어쓰지 않습니다.")
articles = d.fetch_articles()
picked = c.pick_with_solar(d.client, articles, [], [], len(articles))
tags = {a["link"]: a["category"] for a in picked}
with open(ROOT / "eval/select_sheet.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["제목", "링크", "모델 카테고리", "내 카테고리", "읽을 만함(O/X)"])
    w.writerows([a["title"], a["link"], tags.get(a["link"], "(제외)"), "", ""] for a in articles)
print(f"select-news: 채점 표 {len(articles)}건 작성 (eval/select_sheet.csv)")
