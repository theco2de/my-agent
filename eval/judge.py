"""이전 프롬프트(A)와 스킬 적용(B)을 비교한다. 실행: .venv/bin/python eval/judge.py [건수]
AI 채점은 요약마다 3회(근거 충실은 다수결, 점수는 평균), 숫자 검사는 코드로 한다. Slack에는 보내지 않는다.
결과: skill_eval.csv(전체), blind_sheet.csv(버전을 가린 사람 채점용), blind_key.csv(정답표, 채점 뒤에 열기)"""
import csv, random, sys
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import geeknews_daemon as d
import summarize as s

OLD = """다음 GeekNews 기사를 읽고, 아래 형식으로 요약해 주세요.

기사 제목: {title}
기사 내용(일부):
{content}

규칙: 본문이 비었거나 링크 안내·광고뿐이면 내용을 지어내지 말고 요약에는 '요약할 본문 없음'과 그 이유(빈 본문·링크만·광고)를, 왜 중요한지에는 '해당 없음'을 쓴다.

출력 형식 (아래 두 줄만 출력, 다른 말 없이):
- 요약: (1~2문장, 기사 핵심 내용)
- 왜 중요한지: (기술·AI·스타트업 맥락에서의 의미, 한 문장)"""


def old_summary(a):
    r = d.client.chat.completions.create(model="solar-pro4", max_tokens=300, temperature=0.3,
        messages=[{"role": "user", "content": OLD.format(title=a["title"], content=a["content"])}])
    return s.parse(r.choices[0].message.content.strip())


def judge(a, r, times=3):
    user = f"[원문]\n{s.source_of(a)}\n\n[요약]\n{r['summary']}\n{r['why']}"
    votes = []
    for _ in range(times):
        try:
            votes.append(s.json_in(s.ask(d.client, "judge-summary", user, 500, 0.3)))
        except Exception:
            pass
    avg = lambda k: round(sum(v[k] for v in votes) / len(votes), 2)
    return {"faithful": int(sum(v["faithful"] for v in votes) * 2 > len(votes)), "coverage": avg("coverage"),
            "clarity": avg("clarity"), "reason": votes[0].get("reason", "")}


def sign_test(wins, losses):
    """차이가 우연일 확률(양쪽 부호 검정)."""
    n = wins + losses
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, k) for k in range(min(wins, losses) + 1)) / 2 ** n)


def filled(name, columns):
    path = ROOT / "eval" / name
    return path.exists() and any(r.get(c) for r in csv.DictReader(open(path, encoding="utf-8-sig")) for c in columns)


if filled("blind_sheet.csv", ["더 나은 쪽(1/2/같음)"]) or filled("skill_eval.csv", ["human_pass"]):
    sys.exit("사람이 채점한 칸이 있습니다. 파일을 다른 이름으로 옮긴 뒤 다시 실행하세요.")


def write(name, rows):
    with open(ROOT / "eval" / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
rows, blind, key = [], [], []
for i, a in enumerate(d.fetch_articles()[:n], 1):
    made = {"A": old_summary(a), "B": s.summarize_checked(d.client, a, log=lambda *_: None)}
    for version, r in made.items():
        rows.append({"id": i, "version": version, "title": a["title"], "source": s.plain(a["content"]),
                     "summary": r["summary"], "why": r["why"], **judge(a, r),
                     "new_numbers": " ".join(s.new_numbers(a, r)), "human_pass": ""})
    order = random.sample(["A", "B"], 2)
    blind.append({"id": i, "title": a["title"], "source": s.plain(a["content"]),
                  "요약1": f"{made[order[0]]['summary']}\n{made[order[0]]['why']}",
                  "요약2": f"{made[order[1]]['summary']}\n{made[order[1]]['why']}", "더 나은 쪽(1/2/같음)": ""})
    key.append({"id": i, "요약1": order[0], "요약2": order[1]})
    print(f"{i}/{n}", flush=True)

write("skill_eval.csv", rows)
write("blind_sheet.csv", blind)
write("blind_key.csv", key)
by = {v: {r["id"]: r for r in rows if r["version"] == v} for v in "AB"}
for v, name in (("A", "이전 프롬프트"), ("B", "스킬 적용")):
    mine = list(by[v].values())
    avg = lambda k: sum(r[k] for r in mine) / len(mine)
    print(f"{name}: 근거 충실 {sum(r['faithful'] for r in mine)}/{len(mine)}, 핵심 {avg('coverage'):.2f}, "
          f"이해 {avg('clarity'):.2f}, 없는 숫자 {sum(bool(r['new_numbers']) for r in mine)}건, "
          f"빈칸·실패 {sum(r['summary'] in ('', '요약 생성 실패') for r in mine)}건, "
          f"원문 발췌 {sum(r['summary'].startswith('(원문 발췌)') for r in mine)}건")
score = lambda r: r["faithful"] * 5 + r["coverage"] + r["clarity"]
wins = sum(score(by["B"][i]) > score(by["A"][i]) for i in by["A"])
losses = sum(score(by["B"][i]) < score(by["A"][i]) for i in by["A"])
print(f"기사별 비교: 스킬이 나음 {wins}, 같음 {len(by['A']) - wins - losses}, 못함 {losses} · 우연일 확률 {sign_test(wins, losses):.3f}")
