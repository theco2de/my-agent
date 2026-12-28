"""요약(summarize-news)과 근거 확인(verify-summary). 지시문은 skills/ 에서 읽는다."""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_skill(name: str) -> str:
    text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
    return text.split("---", 2)[2].strip()


def plain(content: str) -> str:
    """RSS의 HTML을 글자만 남긴다."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", content))).strip()


def ask(client, skill: str, user: str, max_tokens: int, temperature: float = 0.0) -> str:
    resp = client.chat.completions.create(
        model="solar-pro4", max_tokens=max_tokens, temperature=temperature,
        messages=[{"role": "system", "content": load_skill(skill)}, {"role": "user", "content": user}])
    return resp.choices[0].message.content.strip()


def json_in(text: str) -> dict:
    return json.loads(re.search(r"\{.*\}", text, re.S).group())


def source_of(article: dict) -> str:
    return f"기사 제목: {article['title']}\n기사 내용(일부):\n{plain(article['content'])}"


def parse(text: str) -> dict:
    """JSON을 먼저 읽고, 아니면 '요약:' 줄 모양을 읽는다."""
    try:
        data = json_in(text)
        return {"summary": str(data.get("summary") or "").strip(), "why": str(data.get("why") or "").strip()}
    except (AttributeError, ValueError):
        pass
    label = lambda name: rf"^[\s\-*]*{name}[\s*]*:[\s*]*"
    summary = re.search(label("요약") + r"(.*?)(?=\n[\s\-*]*왜 중요한지|\Z)", text, re.M | re.S)
    why = re.search(label("왜 중요한지") + r"(.*)", text, re.M | re.S)
    tidy = lambda m: re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    return {"summary": tidy(summary), "why": tidy(why)}


def unsupported(client, article: dict, result: dict) -> list:
    user = f"[원문]\n{source_of(article)}\n\n[요약]\n{result['summary']}\n{result['why']}"
    return json_in(ask(client, "verify-summary", user, 500))["unsupported"]


def numbers(text: str) -> set:
    return {n.rstrip(".") for n in re.findall(r"\d[\d.]*", text.replace(",", ""))}


def new_numbers(article: dict, result: dict) -> list:
    """원문에 없는 숫자. AI 판단 없이 코드로 확인한다."""
    return sorted(numbers(result["summary"] + " " + result["why"]) - numbers(source_of(article)))


def excerpt(article: dict, limit: int = 160) -> str:
    """요약을 믿을 수 없을 때 쓰는 원문 앞부분."""
    text = plain(article["content"])
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"


def summarize_checked(client, article: dict, log=print) -> dict:
    """요약 → 코드·AI 확인 → 문제가 있으면 한 번 다시 쓴다. 그래도 없는 숫자가 있으면 원문을 옮긴다."""
    result = parse(ask(client, "summarize-news", source_of(article), 400, 0.3))
    if not result["summary"]:  # 모양을 못 읽으면 빈칸을 보내지 않는다
        log("  요약 형식을 읽지 못함")
        return {"summary": "요약 생성 실패", "why": ""}
    problems = [f"원문에 없는 숫자: {n}" for n in new_numbers(article, result)]
    try:
        problems += unsupported(client, article, result)
    except Exception as e:
        log(f"  근거 확인 실패, 코드 확인만 적용: {type(e).__name__}")
    if problems:
        log(f"  근거 확인에서 {len(problems)}건 지적, 다시 요약")
        try:
            retry = parse(ask(client, "summarize-news", source_of(article)
                              + "\n\n이전 요약에서 지적된 점을 고쳐 다시 쓰세요:\n- " + "\n- ".join(map(str, problems)), 400, 0.1))
            if retry["summary"]:
                result = retry
        except Exception as e:
            log(f"  다시 요약 실패: {type(e).__name__}")
    if new_numbers(article, result):
        log("  없는 숫자가 남아 원문 앞부분을 사용")
        return {"summary": "(원문 발췌) " + excerpt(article), "why": ""}
    return result
