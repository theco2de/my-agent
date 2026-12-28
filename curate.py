"""보낼 기사 고르기: 보낸 기사 제외 → 제외 키워드 → 비슷한 제목 → Solar로 같은 사건·광고 거르기와 분류."""
import json
import re
import sqlite3
from contextlib import closing
from difflib import SequenceMatcher
from pathlib import Path

from summarize import load_skill, plain

CATEGORIES = ["AI", "개발·도구", "보안", "스타트업·비즈니스", "기타"]
MAX_PER_CATEGORY = 3
MAX_PER_TOPIC = 2  # 같은 회사·인물


def load_interests(path: Path) -> tuple:
    """interests.txt: 한 줄에 키워드 하나. '-'로 시작하면 제외, '#'은 설명."""
    like, block = [], []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("-"):
                if line[1:].strip():
                    block.append(line[1:].strip().lower())
            else:
                like.append(line)
    return like, block


def connect(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=10)
    con.execute("""CREATE TABLE IF NOT EXISTS articles (
        link TEXT PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL, topic TEXT,
        summary TEXT, why TEXT, published TEXT, sent_date TEXT NOT NULL,
        sent_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')))""")
    con.execute("""CREATE TABLE IF NOT EXISTS seen (
        link TEXT PRIMARY KEY, title TEXT NOT NULL, published TEXT,
        first_seen TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
        vote INTEGER NOT NULL DEFAULT 0, voted_at TEXT)""")
    return closing(con)


def load_history(path: Path) -> list:
    """보낸 순서대로 돌려준다."""
    with connect(path) as con:
        rows = con.execute("SELECT link, title FROM articles ORDER BY sent_at, rowid").fetchall()
    return [{"link": link, "title": title} for link, title in rows]


def save_history(path: Path, articles: list, date_str: str):
    """전송에 성공한 기사만 기록한다."""
    rows = [(a["link"], a["title"], a.get("category", "기타"), a.get("topic", ""), a.get("summary", ""),
             a.get("why", ""), a.get("published", ""), date_str) for a in articles]
    with connect(path) as con, con:
        con.executemany("""INSERT OR REPLACE INTO articles
            (link, title, category, topic, summary, why, published, sent_date) VALUES (?,?,?,?,?,?,?,?)""", rows)


def record_seen(path: Path, articles: list):
    """본 기사를 모두 남긴다. 이미 있으면 반응은 그대로 둔다."""
    with connect(path) as con, con:
        con.executemany("INSERT OR IGNORE INTO seen (link, title, published) VALUES (?,?,?)",
                        [(a["link"], a["title"], a.get("published", "")) for a in articles])


def set_vote(path: Path, link: str, vote: int) -> bool:
    """1: 👍, -1: 👎, 0: 취소. 본 적 없는 기사면 False."""
    with connect(path) as con, con:
        cur = con.execute("UPDATE seen SET vote=?, voted_at=datetime('now', 'localtime') WHERE link=?", (vote, link))
    return cur.rowcount == 1


def load_votes(path: Path) -> dict:
    """{link: (vote, title)} 최근 반응 순."""
    with connect(path) as con:
        rows = con.execute("SELECT link, vote, title FROM seen WHERE vote != 0 ORDER BY voted_at DESC, rowid DESC").fetchall()
    return {link: (vote, title) for link, vote, title in rows}


def similar(a: str, b: str) -> bool:
    norm = lambda s: re.sub(r"[\W_]+", "", s.lower())
    return SequenceMatcher(None, norm(a), norm(b)).ratio() >= 0.8


def prefilter(candidates: list, history: list, block: list) -> list:
    """규칙만으로 거를 수 있는 것: 보낸 기사, 제외 키워드, 제목이 거의 같은 기사."""
    sent_links = {h["link"] for h in history}
    kept = []
    for a in candidates:
        text = (a["title"] + " " + a["content"]).lower()
        if a["link"] in sent_links or any(word in text for word in block):
            continue
        if any(similar(a["title"], t) for t in [h["title"] for h in history] + [k["title"] for k in kept]):
            continue
        kept.append(a)
    return kept


def apply_limits(ranked: list, n: int) -> list:
    """순위대로 담되 같은 회사·인물은 제한한다. 카테고리 제한 때문에 모자라면 그 제한만 푼다."""
    picked, held, topics, cats = [], [], {}, {}
    def take(a):
        picked.append(a)
        topics[a["topic"].lower()] = topics.get(a["topic"].lower(), 0) + 1
        cats[a["category"]] = cats.get(a["category"], 0) + 1
    def topic_full(a):
        return a["topic"] and topics.get(a["topic"].lower(), 0) >= MAX_PER_TOPIC
    for a in ranked:
        if len(picked) == n:
            break
        if topic_full(a):
            continue
        if cats.get(a["category"], 0) >= MAX_PER_CATEGORY:
            held.append(a)
        else:
            take(a)
    for a in held:
        if len(picked) == n:
            break
        if not topic_full(a):
            take(a)
    return picked


def pick_with_solar(client, candidates: list, recent_titles: list, like: list, n: int, votes: dict = None) -> list:
    """같은 사건·광고를 빼고 순위·카테고리·주인공을 받는다."""
    listing = "\n".join(
        f"{i}. {a['title']} | {plain(a['content'])[:200]}" for i, a in enumerate(candidates, 1))
    votes = votes or {}
    up = [title for vote, title in votes.values() if vote > 0][:30]
    down = [title for vote, title in votes.values() if vote < 0][:30]
    data = f"""후보:
{listing}

최근에 이미 보낸 제목:
{chr(10).join(recent_titles) or '없음'}

관심 주제: {', '.join(like) or '없음'}

읽는 사람이 좋다고 한 제목(👍):
{chr(10).join(up) or '없음'}

읽는 사람이 별로라고 한 제목(👎):
{chr(10).join(down) or '없음'}"""
    resp = client.chat.completions.create(
        model="solar-pro4", max_tokens=1200, temperature=0,
        messages=[{"role": "system", "content": load_skill("select-news")}, {"role": "user", "content": data}])
    found = re.search(r"\[.*\]", resp.choices[0].message.content, re.S)
    ranked, seen = [], set()
    for item in json.loads(found.group()) if found else []:
        i = item.get("id")
        if not isinstance(i, int) or not 1 <= i <= len(candidates) or i in seen:
            continue
        seen.add(i)
        category = item.get("category")
        ranked.append({**candidates[i - 1], "category": category if category in CATEGORIES else "기타",
                       "topic": str(item.get("topic") or "").strip()})
    if not ranked:
        raise ValueError("고른 기사가 없어요")
    # 직접 👍 한 기사는 맨 앞에 둔다
    ranked.sort(key=lambda a: votes.get(a["link"], (0,))[0] <= 0)
    if not votes:
        return apply_limits(ranked, n)
    # 취향에만 갇히지 않게 마지막 한 자리는 남은 것 중 가장 최신 기사
    picked = apply_limits(ranked, n - 1)
    links = {a["link"] for a in picked}
    order = {a["link"]: i for i, a in enumerate(candidates)}
    for a in sorted((r for r in ranked if r["link"] not in links), key=lambda r: order[r["link"]]):
        if not a["topic"] or sum(p["topic"].lower() == a["topic"].lower() for p in picked) < MAX_PER_TOPIC:
            return picked + [a]
    return picked


def curate(client, candidates: list, history_path: Path, interests_path: Path, n: int, log=print) -> list:
    like, block = load_interests(interests_path)
    record_seen(history_path, candidates)
    history = load_history(history_path)
    votes = load_votes(history_path)
    kept = [a for a in prefilter(candidates, history, block) if votes.get(a["link"], (0,))[0] >= 0]  # 👎 한 기사는 제외
    log(f"후보 {len(candidates)}건 → 보낸 기사·제외어·중복 제목 거른 뒤 {len(kept)}건")
    if not kept:
        return []
    try:
        return pick_with_solar(client, kept, [h["title"] for h in history[-30:]], like, n, votes)
    except Exception as e:  # 고르기에 실패해도 발송은 한다
        log(f"Solar 선별 실패, 최신순으로 대신함: {type(e).__name__}")
        return [{**a, "category": "기타", "topic": ""} for a in kept[:n]]
