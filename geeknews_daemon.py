#!/usr/bin/env python3
"""
GeekNews 아침 다이제스트 데몬
- 계속 실행되면서 매일 08:00 KST에 워크플로우를 실행
- Ctrl+C 또는 SIGTERM으로 중지 가능
- 실행 로그는 geeknews_daemon.log에 기록
"""

import os
import sys
import json
import time
import signal
import logging
import xml.etree.ElementTree as ET
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

# .env에서 키 로드
ENV_PATH = Path(__file__).parent / ".env"

def load_env(path: Path) -> dict:
    env = {}
    if path.exists():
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

from openai import OpenAI
from curate import curate, save_history
from summarize import summarize_checked
client = OpenAI(api_key=API_KEY, base_url="https://api.upstage.ai/v1")

SLACK_WEBHOOK_URL = os.environ.get("SLACK_WEBHOOK_URL") or env.get("SLACK_WEBHOOK_URL", "")
FEED_URL = "https://feeds.feedburner.com/geeknews-feed"
NUM_ARTICLES = 6
NUM_CANDIDATES = 20  # 이 중에서 골라 보낸다
RUN_HOUR_KST = 8  # 매일 08:00 KST
RUN_MINUTE_KST = 0

# 로깅 설정
LOG_DIR = Path(__file__).parent
LOG_FILE = LOG_DIR / "geeknews_daemon.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("geeknews_daemon")

# 중지 플래그
running = True


def signal_handler(signum, frame):
    global running
    logger.info(f"중지 신호(SIG{signal.Signals(signum).name}) 받음. 정리 중...")
    running = False


signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


def fetch_feed(url: str) -> ET.Element:
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = resp.read()
    return ET.fromstring(data)


def parse_articles(feed: ET.Element, n: int) -> list:
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    entries = feed.findall("atom:entry", ns)
    articles = []
    for e in entries[:n]:
        title_el = e.find("atom:title", ns)
        link_el = e.find("atom:link", ns)
        published_el = e.find("atom:published", ns)
        content_el = e.find("atom:content", ns)
        title = (title_el.text or "").strip() if title_el is not None else ""
        link = link_el.get("href", "") if link_el is not None else ""
        published = (published_el.text or "").strip() if published_el is not None else ""
        content = (content_el.text or "").strip() if content_el is not None else ""
        if title:
            articles.append({
                "title": title,
                "link": link,
                "published": published,
                "content": content[:2000],
            })
    return articles


def summarize_with_solar(article: dict) -> dict:
    """skills/summarize-news 로 요약하고 skills/verify-summary 로 근거를 확인한다."""
    return summarize_checked(client, article, log=logger.info)


def build_slack_message(articles: list, date_str: str) -> dict:
    blocks = [
        {
            "type": "header",
            "text": {"type": "plain_text", "text": f"🌅 GeekNews 아침 다이제스트 — {date_str}"},
        },
        {
            "type": "section",
            "text": {"type": "plain_text", "text": f"GeekNews 공식 RSS에서 고른 새 기사 {len(articles)}개 요약이에요. 🚀"},
        },
    ]
    for i, a in enumerate(articles, 1):
        summ = a.get("summary", "요약 생성 실패")
        why = a.get("why", "")
        blocks.append({
            "type": "section",
            "fields": [
                {"type": "mrkdwn", "text": f"*{i}. [{a.get('category', '기타')}] {a['title']}*"},
                {"type": "mrkdwn", "text": f"*{a['published'][:10]}*"},
            ],
        })
        blocks.append({
            "type": "section",
            "text": {"type": "mrkdwn", "text": f"{summ}\n{why}"},
            "accessory": {
                "type": "button",
                "text": {"type": "plain_text", "text": "기사 보기"},
                "url": a["link"],
                "style": "primary",
            },
        })
    blocks.append({"type": "divider"})
    blocks.append({
        "type": "section",
        "text": {"type": "mrkdwn", "text": "*오늘의 3가지*\n" + "\n".join(f"{i+1}. {a['title']}" for i, a in enumerate(articles[:3]))},
    })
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
            articles = parse_articles(fetch_feed(FEED_URL), NUM_CANDIDATES)
            if not articles:
                raise ValueError("피드에 기사가 없어요")
            return articles
        except Exception as e:
            logger.warning(f"피드 수집 실패 ({attempt}/{retries}): {e}")
            if attempt == retries:
                raise
            time.sleep(wait)


def build_failure_message(date_str: str) -> dict:
    text = f"{FAILURE_TEXT}\n출처: GeekNews 공식 RSS · {FEED_URL}"
    return {"blocks": [{"type": "section", "text": {"type": "mrkdwn", "text": text}}], "text": FAILURE_TEXT}


def send_to_slack(message: dict, retries: int = 3, wait: float = 2.0) -> bool:
    """웹훅으로 전송한다. 웹훅 주소는 비밀값이라 로그에 남기지 않는다."""
    if not SLACK_WEBHOOK_URL:
        logger.warning("SLACK_WEBHOOK_URL이 없어 전송을 건너뜀")
        return False
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(
                SLACK_WEBHOOK_URL,
                data=json.dumps(message).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                logger.info(f"Slack 전송 완료: {resp.status}")
                return True
        except Exception as e:
            reason = getattr(e, "code", None) or type(e).__name__
            logger.warning(f"Slack 전송 실패 ({attempt}/{retries}): {reason}")
            if attempt < retries:
                time.sleep(wait)
    logger.error("Slack 전송을 포기함. work 폴더의 저장 파일을 확인하세요.")
    return False


def run_workflow(now: datetime) -> dict:
    """워크플로우 실행 (RSS 수집 → 요약 → Slack 메시지 구성 → 전송)"""
    kst = now.astimezone(timezone(timedelta(hours=9)))
    date_str = kst.strftime("%Y-%m-%d")
    logger.info(f"워크플로우 시작: {date_str}")

    # RSS 수집
    logger.info("RSS 피드 수집 중...")
    try:
        articles = fetch_articles()
    except Exception as e:
        message = build_failure_message(date_str)
        out_path = LOG_DIR / "work" / "slack_failure.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump({"date": date_str, "slack_message": message}, f, ensure_ascii=False, indent=2)
        logger.error(f"수집 실패, 대체 안내 생성: {out_path} ({e})")
        sent = send_to_slack(message)
        return {"date": date_str, "slack_message": message, "sent": sent, "failed": True}
    history_path = LOG_DIR / "work" / "digest.db"
    articles = curate(client, articles, history_path, Path(__file__).parent / "interests.txt",
                      NUM_ARTICLES, log=logger.info)
    if not articles:
        logger.info("보낼 새 기사가 없어 전송하지 않음")
        return {"date": date_str, "articles": [], "sent": False, "skipped": True}
    logger.info(f"{len(articles)}개 기사 선택됨")

    # 요약 생성
    logger.info("Solar API로 요약 생성 중...")
    for a in articles:
        result = summarize_with_solar(a)
        a["summary"] = result["summary"]
        a["why"] = result["why"]
        logger.info(f"  ✓ {a['title'][:50]}")

    # Slack 메시지 구성
    slack_msg = build_slack_message(articles, date_str)

    # 결과 저장
    out = {
        "date": date_str,
        "articles": articles,
        "slack_message": slack_msg,
        "generated_at": now.isoformat(),
    }
    out_path = LOG_DIR / "work" / "slack_demo.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    logger.info(f"결과 저장: {out_path}")
    out["sent"] = send_to_slack(slack_msg)
    if out["sent"]:
        save_history(history_path, articles, date_str)

    return out


def should_run(now: datetime) -> bool:
    """매일 08:00 KST에 실행할지 판정"""
    kst = now.astimezone(timezone(timedelta(hours=9)))
    return kst.hour == RUN_HOUR_KST and kst.minute == RUN_MINUTE_KST


def main():
    logger.info("=" * 60)
    logger.info("GeekNews 아침 다이제스트 데몬 시작")
    logger.info(f"실행 시각: 매일 {RUN_HOUR_KST:02d}:{RUN_MINUTE_KST:02d} KST")
    logger.info("중지: Ctrl+C 또는 kill <pid>")
    logger.info("=" * 60)

    last_run_date = None  # 이미 오늘 실행했는지 추적

    while running:
        now = datetime.now(timezone.utc)

        # 오늘 이미 실행했으면 스킵
        kst_today = now.astimezone(timezone(timedelta(hours=9)))
        today_str = kst_today.strftime("%Y-%m-%d")
        if last_run_date == today_str:
            logger.debug(f"오늘({today_str}) 이미 실행함. 대기 중...")
            time.sleep(60)
            continue

        # 실행 시각이면 워크플로우 실행
        if should_run(now):
            logger.info(f"실행 시각 도달: {kst_today.strftime('%Y-%m-%d %H:%M')} KST")
            try:
                run_workflow(now)
                last_run_date = today_str
                logger.info("워크플로우 완료")
            except Exception as e:
                logger.error(f"워크플로우 실패: {e}")
                # 실패해도 오늘 실행한 것으로 표시해서 반복 실행 방지
                last_run_date = today_str

        # 1분 대기 (CPU 사용률 낮게)
        time.sleep(60)

    logger.info("데몬 중지됨")


if __name__ == "__main__":
    main()
