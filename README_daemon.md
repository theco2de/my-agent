# GeekNews 아침 다이제스트 데몬

계속 실행되는 데몬이에요. 매일 08:00 KST에 RSS 수집 → Solar API 요약 → Slack 통지 포맷 생성까지 실행하고, `geeknews_daemon.log`에 로그를 남겨요.

## 실행

```bash
.venv/bin/python geeknews_daemon.py
```

## 중지

```bash
# 데몬이 실행 중인 터미널에서
Ctrl+C

# 또는 다른 터미널에서 (PID 확인 후)
kill <pid>
```

## 동작 방식

- 계속 실행되면서 **1분마다** 현재 시각이 08:00 KST인지 확인
- 08:00 KST에 도달하면 워크플로우 실행 (RSS 수집 → Solar API 요약 → Slack 메시지 구성 → `work/slack_demo.json` 저장)
- 이미 오늘 실행했으면 다시 실행하지 않음 (하루 1회)
- `Ctrl+C` 또는 `SIGTERM`으로 graceful 중지

## 로그

- `geeknews_daemon.log` — 실행 로그 (콘솔에도 출력됨)

## 필요 조건

- `.env` 파일에 `UPSTAGE_API_KEY` 설정 필요
- `.venv`에 openai SDK 설치 필요 (`python3 -m venv .venv && .venv/bin/pip install openai`)

## 참고

- Slack 전송: `.env` 또는 환경변수의 `SLACK_WEBHOOK_URL`로 보내요. 값이 없으면 전송을 건너뛰고, 실패하면 3번까지 시도해요.
- 수집에 실패하면 대체 안내를 `work/slack_failure.json`에 저장하고 같은 웹훅으로 보내요.
- 데몬은 macOS에서 실행되며, 백그라운드로 돌리려면 `nohup`이나 `disown`을 사용할 수 있어요:
  ```bash
  nohup .venv/bin/python geeknews_daemon.py > /dev/null 2>&1 &
  ```
  중지할 때는 `pkill -f geeknews_daemon.py` 또는 `kill <pid>`.
