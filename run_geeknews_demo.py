#!/usr/bin/env python3
"""GeekNews 아침 다이제스트 데모 실행 스크립트 (Solar API 요약 + Slack 통지 포맷)"""

import os
import sys
import json
import time
import xml.etree.ElementTree as ET
import urllib.request
from datetime import datetime, timezone, timedelta

# .env에서 키 로드
ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")

def load_env(path: str) -> dict:
    env = {}
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip().strip('"').strip("'")
    return env

env = load_env(ENV_PATH)
API_KEY = env.get("UPSTAGE_API_KEY", "")
if not API_KEY or API_KEY.startswith("sk-여기에"):
    print("❌ .env에 UPSTAGE_API_KEY가 설정되지 않았어요. 키를 넣어주세요.")
    sys.exit(1)

# Solar API 설정
from openai import OpenAI
client = OpenAI(api_key=API_KEY, base_url="https://api.upstage.ai/v1")

FEED_URL = "https://feeds.feedburner.com/geeknews-feed"
SLACK_WEBHOOK_URL = os.environ.get("SLACK_WEBHOOK_URL", "")  # 실제 연동 시 사용
NUM_ARTICLES = 6  # input-1 설정값 (5~7개, 예시 6개)


def fetch_feed(url: str) -> ET.Element:
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = resp.read()
    return ET.fromstring(data)


def parse_articles(feed: ET.Element, n: int) -> list:
    """Atom 피드에서 상위 n개 기사 추출"""
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    entries = feed.findall("atom:entry", ns)
    articles = []
    for e in entries[:n]:
        title_el = e.find("atom:title", ns)
        link_el = e.find("atom:link", ns)
        published_el = e.find("atom:published", ns)
        content_el = e.find("atom:content", ns)
        title = (title_el.text or "").strip() if title_el is not None else ""
        link = ""
        if link_el is not None:
            link = link_el.get("href", "")
        published = (published_el.text or "").strip() if published_el is not None else ""
        content = (content_el.text or "").strip() if content_el is not None else ""
        if title:
            articles.append({
                "title": title,
                "link": link,
                "published": published,
                "content": content[:2000],  # 요약용 내용 일부
            })
    return articles


def summarize_with_solar(article: dict) -> dict:
    """Solar API로 기사별 1~2문장 요약 + 왜 중요한지 생성"""
    title = article["title"]
    content = article["content"]

    prompt = f"""다음 GeekNews 기사를 읽고, 아래 형식으로 요약해 주세요.

기사 제목: {title}
기사 내용(일부):
{content}

규칙: 본문이 비었거나 링크 안내·광고뿐이면 내용을 지어내지 말고 요약에는 '요약할 본문 없음'과 그 이유(빈 본문·링크만·광고)를, 왜 중요한지에는 '해당 없음'을 쓴다.

출력 형식 (아래 두 줄만 출력, 다른 말 없이):
- 요약: (1~2문장, 기사 핵심 내용)
- 왜 중요한지: (기술·AI·스타트업 맥락에서의 의미, 한 문장)

요약에는 기사 핵심 내용과 왜 중요한지가 포함되어야 해요."""

    resp = client.chat.completions.create(
        model="solar-pro4",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=300,
        temperature=0.3,
    )
    text = resp.choices[0].message.content.strip()
    summary = ""
    why = ""
    for line in text.split("\n"):
        if line.startswith("- 요약:"):
            summary = line[len("- 요약:"):].strip()
        elif line.startswith("- 왜 중요한지:"):
            why = line[len("- 왜 중요한지:"):].strip()
    return {"summary": summary, "why": why}


def build_slack_message(articles: list, date_str: str) -> dict:
    """Slack 통지 메시지 구성 (블록 키트 형식)"""
    blocks = [
        {
            "type": "header",
            "text": {"type": "plain_text", "text": f"🌅 GeekNews 아침 다이제스트 — {date_str}"},
        },
        {
            "type": "section",
            "text": {"type": "plain_text", "text": "GeekNews 공식 RSS에서 상위 6개 기사 요약이에요. 🚀"},
        },
    ]

    for i, a in enumerate(articles, 1):
        summ = a.get("summary", "요약 생성 실패")
        why = a.get("why", "")
        blocks.append({
            "type": "section",
            "fields": [
                {
                    "type": "mrkdwn",
                    "text": f"*{i}. {a['title']}*"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*{a['published'][:10]}*"
                },
            ],
        })
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"{summ}\n{why}",
            },
            "accessory": {
                "type": "button",
                "text": {"type": "plain_text", "text": "기사 보기"},
                "url": a["link"],
                "style": "primary",
            },
        })

    # 오늘의 3가지 (선택)
    blocks.append({
        "type": "divider"
    })
    blocks.append({
        "type": "section",
        "text": {
            "type": "mrkdwn",
            "text": "*오늘의 3가지*\n" + "\n".join(f"{i+1}. {a['title']}" for i, a in enumerate(articles[:3]))
        }
    })

    # 출처와 한계
    blocks.append({
        "type": "context",
        "elements": [
            {"type": "mrkdwn", "text": "출처: GeekNews 공식 RSS (FeedBurner) · https://feeds.feedburner.com/geeknews-feed"},
            {"type": "mrkdwn", "text": "한계: 요약은 제공된 기사 내용만 근거로 작성되었으며, 추측은 포함하지 않아요."},
        ]
    })

    return {"blocks": blocks, "text": f"GeekNews 아침 다이제스트 — {date_str}"}


FAILURE_TEXT = "⚠️ GeekNews 피드를 가져오지 못했어요. 잠시 후 다시 시도하거나 이전 다이제스트를 확인해 주세요."


def fetch_articles(retries: int = 3, wait: float = 2.0) -> list:
    """피드 수집·해석을 재시도한다. 모두 실패하거나 기사가 0건이면 예외."""
    for attempt in range(1, retries + 1):
        try:
            articles = parse_articles(fetch_feed(FEED_URL), NUM_ARTICLES)
            if not articles:
                raise ValueError("피드에 기사가 없어요")
            return articles
        except Exception as e:
            print(f"   피드 수집 실패 ({attempt}/{retries}): {e}")
            if attempt == retries:
                raise
            time.sleep(wait)


def build_failure_message(date_str: str) -> dict:
    text = f"{FAILURE_TEXT}\n출처: GeekNews 공식 RSS · {FEED_URL}"
    return {"blocks": [{"type": "section", "text": {"type": "mrkdwn", "text": text}}], "text": FAILURE_TEXT}


def send_to_slack(message: dict):
    req = urllib.request.Request(
        SLACK_WEBHOOK_URL,
        data=json.dumps(message).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            print(f"✅ Slack 전송 완료: {resp.status}")
    except Exception as e:
        print(f"❌ Slack 전송 실패: {e}")


def notify_failure():
    """대체 안내를 표시·저장하고, 웹훅이 있으면 전송한다. 이전 다이제스트는 덮어쓰지 않는다."""
    date_str = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")
    message = build_failure_message(date_str)
    print("\n" + message["text"])
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work", "slack_failure.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"date": date_str, "slack_message": message}, f, ensure_ascii=False, indent=2)
    if SLACK_WEBHOOK_URL:
        send_to_slack(message)


def main():
    print("=" * 60)
    print("GeekNews 아침 다이제스트 데모 실행")
    print("=" * 60)

    # 1. 피드 수집
    print("\n[1] RSS 피드 수집 중...")
    try:
        articles = fetch_articles()
    except Exception:
        notify_failure()
        return
    print(f"   → {len(articles)}개 기사 추출됨")

    # 2. 요약 생성 (Solar API)
    print("\n[2] Solar API로 기사별 요약 생성 중...")
    for a in articles:
        result = summarize_with_solar(a)
        a["summary"] = result["summary"]
        a["why"] = result["why"]
        print(f"   ✓ {a['title'][:40]}...")

    # 3. Slack 통지 메시지 구성
    kst = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=9)))
    date_str = kst.strftime("%Y-%m-%d")
    slack_msg = build_slack_message(articles, date_str)

    # 4. 결과 표시
    print("\n" + "=" * 60)
    print("📋 Slack 통지 메시지 (표시 형태)")
    print("=" * 60)

    # Header
    header_text = slack_msg["blocks"][0]["text"]["text"]
    print(f"\n{header_text}\n")

    # 각 기사
    for i, a in enumerate(articles, 1):
        print(f"▸ {i}. {a['title']}")
        print(f"   발행일: {a['published'][:10]}")
        print(f"   {a['summary']}")
        if a['why']:
            print(f"   {a['why']}")
        print(f"   🔗 {a['link']}")
        print()

    # 오늘의 3가지
    print("─" * 40)
    print("오늘의 3가지")
    for i, a in enumerate(articles[:3], 1):
        print(f"  {i}. {a['title']}")
    print()

    # 출처와 한계
    print("─" * 40)
    print("출처: GeekNews 공식 RSS (FeedBurner)")
    print("https://feeds.feedburner.com/geeknews-feed")
    print("한계: 요약은 제공된 기사 내용만 근거로 작성되었으며, 추측은 포함하지 않아요.")
    print()

    # 5. Slack 연동 방식
    print("=" * 60)
    print("🔌 Slack 연동 방식 (데모 참고)")
    print("=" * 60)
    print("""
방식 A — Incoming Webhook
  - Slack 워크스페이스 → 설정 → 앱 → Incoming Webhooks → 웹훅 URL 생성
  - 스크립트에서 SLACK_WEBHOOK_URL env로 받아서 POST
  - curl 예시:
    curl -X POST -H 'Content-type: application/json' \
      --data '{"blocks": [...], "text": "..."}' \
      "$SLACK_WEBHOOK_URL"

방식 B — Slack Bot (OAuth)
  - Slack 앱 생성 → Bot Token Scopes: chat:write, incoming-webhook 등
  - Bot User OAuth Token을 SLACK_BOT_TOKEN env로 사용
  - Slack SDK 또는 REST API로 메시지 전송:
    POST https://slack.com/api/chat.postMessage
    Authorization: Bearer $SLACK_BOT_TOKEN
    body: {"channel": "#channel-id", "blocks": [...]}

이 데모의 Slack 메시지 블록 구조:
  - header: "🌅 GeekNews 아침 다이제스트 — 날짜"
  - section: 안내 문구
  - 반복: 각 기사별 field(제목·발행일) + section(요약·왜 중요한지 + 기사 보기 버튼)
  - divider
  - section: "오늘의 3가지"
  - context: 출처·한계

실패 처리 (수집 실패 시):
  - Slack 메시지:
    "⚠️ GeekNews 피드를 가져오지 못했어요.
     재시도하거나 이전 다이제스트를 확인해 주세요."
  - 스크립트에서 피드 수집 실패 시 위 메시지로 통지하고 종료
""")

    # 저장 (선택)
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work", "slack_demo.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out = {
        "date": date_str,
        "articles": articles,
        "slack_message": slack_msg,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\n💾 결과 저장: {out_path}")

    # Slack 실제 전송 (웹훅 URL이 있을 때만)
    if SLACK_WEBHOOK_URL:
        send_to_slack(slack_msg)
    else:
        print("\nℹ️ SLACK_WEBHOOK_URL이 설정되지 않아 실제 전송은 건너뛰었어요.")
        print("   실제 연동 시: .env나 환경변수에 SLACK_WEBHOOK_URL을 추가하세요.")


if __name__ == "__main__":
    main()
