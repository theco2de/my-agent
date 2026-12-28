"""요약·근거 확인 흐름 시험. 가짜 응답을 쓰며 네트워크를 쓰지 않는다."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import summarize as s

def fake(*replies):
    seen, queue = [], list(replies)
    def create(**kw):
        seen.append(kw["messages"])
        r = queue.pop(0)
        if isinstance(r, Exception):
            raise r
        return NS(choices=[NS(message=NS(content=r))])
    return NS(chat=NS(completions=NS(create=create))), seen

art = {"title": "t", "content": "<p>본문 &amp; 수치 95%</p>"}
two = lambda x: f"- 요약: {x}\n- 왜 중요한지: 이유"
quiet = lambda *_: None
run = lambda *r: (lambda c, seen: (s.summarize_checked(c, art, log=quiet), seen))(*fake(*r))

for name, text in [("기호 없음", "요약: 가\n왜 중요한지: 나"), ("굵은 글씨", "- **요약:** 가\n\n**왜 중요한지**: 나")]:
    print(f"출력 모양({name}) 읽기", s.parse(text) == {"summary": "가", "why": "나"})
out, _ = run("형식이 전혀 다른 답")
print("못 읽으면 빈칸 대신 실패 표시", out["summary"] == "요약 생성 실패")
print("JSON 답 읽기", s.parse('```json\n{"summary":"가","why":"나"}\n```') == {"summary": "가", "why": "나"})
out, seen = run(two("정확도 95%"), '{"unsupported":[]}')
print("원문의 숫자는 통과", out["summary"] == "정확도 95%" and len(seen) == 2)
out, seen = run(two("47배 빠름"), '{"unsupported":[]}', two("빠름"))
print("없는 숫자는 코드가 지적", out["summary"] == "빠름" and "47" in seen[2][1]["content"])
out, _ = run(two("47배"), '{"unsupported":[]}', two("48배"))
print("계속 틀리면 원문 발췌", out["summary"].startswith("(원문 발췌)") and "95%" in out["summary"])
print("HTML 태그 제거", s.plain(art["content"]) == "본문 & 수치 95%")
print("스킬 4개를 읽음", all(s.load_skill(n) for n in ["select-news", "summarize-news", "verify-summary", "judge-summary"]))
out, seen = run(two("첫째"), '{"unsupported":[]}')
print("문제 없으면 그대로", out["summary"] == "첫째" and len(seen) == 2)
out, seen = run(two("첫째"), '{"unsupported":["없는 수치"]}', two("둘째"))
print("문제 있으면 한 번 다시 씀", out["summary"] == "둘째" and "없는 수치" in seen[2][1]["content"])
out, _ = run(two("첫째"), OSError("x"))
print("확인 실패해도 요약 유지", out["summary"] == "첫째")
