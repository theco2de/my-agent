"""기사 선별 시험. Solar 대신 가짜 응답을 쓰며 네트워크를 쓰지 않는다."""
import json, sys, tempfile
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import curate as c

def art(i, title, content="본문"):
    return {"title": title, "link": f"https://example.com/{i}", "content": content}

def fake(reply):
    def create(**kw):
        if isinstance(reply, Exception):
            raise reply
        return NS(choices=[NS(message=NS(content=reply))])
    return NS(chat=NS(completions=NS(create=create)))

tmp = Path(tempfile.mkdtemp())
db, inter = tmp / "d.db", tmp / "i.txt"
arts = [art(1, "새 GPU 커널 공개"), art(2, "오픈소스 에이전트 출시"), art(3, "오픈소스 에이전트 출시!"),
        art(4, "백엔드 채용 안내"), art(5, "데이터베이스 새 버전")]
c.save_history(db, [{**arts[0], "category": "AI"}], "2026-12-28")
inter.write_text("# 설명\n-채용\n", encoding="utf-8")
quiet = lambda *_: None
pick = lambda reply, a=arts: c.curate(fake(reply), a, db, inter, 6, log=quiet)
ids = lambda picked: [x["link"][-1] for x in picked]
j = lambda *rows: json.dumps([{"id": i, "category": k, "topic": t} for i, k, t in rows])

print("보낸 기사·제외어·비슷한 제목 거름", ids(pick(j((1, "AI", ""), (2, "보안", "")))) == ["2", "5"])
print("Solar가 고른 순서를 따름", ids(pick(j((2, "AI", ""), (1, "AI", "")))) == ["5", "2"])
print("범위 밖·반복 번호 무시", ids(pick(j((9, "AI", ""), (1, "AI", ""), (1, "AI", "")))) == ["2"])
print("모르는 카테고리는 기타", pick(j((1, "인공지능", "")))[0]["category"] == "기타")
failed = pick(OSError("x"))
print("Solar 실패 시 최신순·기타", ids(failed) == ["2", "5"] and failed[0]["category"] == "기타")
print("새 기사 없으면 빈 목록", pick("[]", [arts[0]]) == [])

many = [{**art(i, f"t{i}"), "category": k, "topic": t} for i, k, t in
        [(1, "AI", "A사"), (2, "AI", "a사"), (3, "AI", "A사"), (4, "AI", ""), (5, "AI", ""), (6, "보안", "")]]
print("같은 회사 2건 제한", ids(c.apply_limits(many, 6)) == ["1", "2", "4", "6", "5"])
print("카테고리 3건 제한", ids(c.apply_limits(many, 4)) == ["1", "2", "4", "6"])

c.save_history(db, [{**arts[1], "category": "개발·도구", "summary": "요약"}], "2026-12-29")
with c.connect(db) as con:
    row = con.execute("SELECT category, summary, sent_date FROM articles WHERE link=?", (arts[1]["link"],)).fetchone()
vdb = tmp / "v.db"
pool = [art(i, title) for i, title in enumerate(["가나다", "라마바", "사아자", "차카타"], 1)]
c.record_seen(vdb, pool)
c.set_vote(vdb, pool[2]["link"], 1)   # 3번 👍
c.set_vote(vdb, pool[1]["link"], -1)  # 2번 👎
seen_prompt = []
def spy(reply):
    client = fake(reply)
    inner = client.chat.completions.create
    client.chat.completions.create = lambda **kw: (seen_prompt.append(" ".join(m["content"] for m in kw["messages"])), inner(**kw))[1]
    return client
# 👎 를 뺀 후보는 1, 3, 4번. 응답은 후보 번호 순서다.
got = ids(c.curate(spy(j((3, "AI", ""), (1, "AI", ""), (2, "AI", ""))), pool, vdb, tmp / "none.txt", 3, log=quiet))
print("👎 기사 제외", "2" not in got)
print("👍 기사를 맨 앞에", got[0] == "3")
print("마지막 자리는 최신 기사", got == ["3", "4", "1"])
print("반응 제목을 Solar에 전달", "사아자" in seen_prompt[0] and "라마바" in seen_prompt[0])
c.record_seen(vdb, pool)
print("다시 봐도 반응 유지", c.load_votes(vdb)[pool[2]["link"]][0] == 1)

print("SQLite에 카테고리·요약 저장", row == ("개발·도구", "요약", "2026-12-29"))
