"""사용법: python eval/run_eval.py work/run1.csv  (기대 답 열은 읽지 않음)"""
import csv, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from run_geeknews_demo import summarize_with_solar

with open(ROOT / "eval/cases.csv", encoding="utf-8-sig") as f:
    cases = [(r["id"], r["입력"]) for r in csv.DictReader(f)]
with open(ROOT / sys.argv[1], "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["id", "입력", "결과"])
    for cid, name in cases:
        title, _, body = (ROOT / "sample" / name).read_text(encoding="utf-8").partition("\n")
        r = summarize_with_solar({"title": title, "content": body.strip()})
        out = f"요약: {r['summary']}\n왜 중요한지: {r['why']}" if r["summary"] else ""
        w.writerow([cid, name, out])
        print(f"--- {cid} {title[:60]}\n{out}", flush=True)
