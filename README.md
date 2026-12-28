# GeekNews 아침 다이제스트

GeekNews 공식 RSS에서 아직 보내지 않은 기사를 최대 6건 골라 AI(Solar)로 요약해 Slack으로 보내는 과제입니다.
GeekNews를 매일 아침 확인하려는 개발자·기술 학습자를 위해 만들었습니다.

- 현황판: https://theco2de.github.io/my-agent/
- 결과 화면: https://theco2de.github.io/my-agent/app/
- 발표 화면: [과제 소개](https://theco2de.github.io/my-agent/talk/intro.html) · [로드맵](https://theco2de.github.io/my-agent/talk/roadmap.html)

## 폴더 구성

| 경로 | 내용 |
| --- | --- |
| `index.html`, `topic.html` | 현황판, 주제 페이지 |
| `app/`, `talk/` | 결과 화면, 발표 화면 |
| `geeknews_daemon.py` | 매일 08:00(KST) 자동 발송 |
| `curate.py`, `interests.txt` | 보낼 기사 고르기, 관심·제외 키워드 |
| `web_send.py` | 내 컴퓨터에서 버튼으로 수동 발송 |
| `run_geeknews_demo.py`, `make_app.py` | 요약 실행, 결과 화면 생성 |
| `eval/`, `sample/`, `work/` | 테스트와 채점, 입력, 결과 |
| `geeknews-digest-workflow/` | 스킬 |
| `roles/`, `brief-templates/` | 에이전트 역할과 지시 틀 |

## 실행 방법

`.env`에 `UPSTAGE_API_KEY`와 `SLACK_WEBHOOK_URL`을 넣습니다. `.env`는 저장소에 올리지 않습니다.

```bash
python3 -m venv .venv && .venv/bin/pip install openai
.venv/bin/python web_send.py          # http://127.0.0.1:8765 에서 수동 발송
.venv/bin/python geeknews_daemon.py   # 매일 08:00 자동 발송
```

데몬 설명은 [README_daemon.md](README_daemon.md)에 있습니다.

## 기사 고르는 방법

자동 발송(데몬)과 수동 발송 화면은 최신 20건에서 다음 순서로 고릅니다.

1. 이미 보낸 기사 제외 (`work/digest.db`, SQLite, 내 컴퓨터에만 저장)
2. `interests.txt`의 제외 키워드와 제목이 거의 같은 글 제외
3. Solar가 같은 사건은 하나만 남기고 광고·홍보·채용 글 제외, 관심 주제를 앞에 배치
4. 카테고리(AI·개발·도구·보안·스타트업·비즈니스·기타)를 붙이고, 같은 회사·인물은 2건, 한 카테고리는 3건까지 (다른 기사가 모자라면 카테고리 제한은 풂)

수동 발송 화면의 **취향 알려주기**에서 기사에 👍·👎를 누르면 다음 발송에 반영됩니다. 👎 한 기사는 빼고, 👍·👎 제목을 Solar에 보여 순위를 정합니다. 마지막 한 자리는 취향과 상관없이 최신 기사를 넣습니다.

보낸 기사는 카테고리와 요약까지 저장합니다. 카테고리별 건수는 이렇게 봅니다.

```bash
sqlite3 work/digest.db "SELECT category, COUNT(*) FROM articles GROUP BY category"
```

## 동작 중에 쓰는 스킬

`skills/` 의 지시문을 코드가 실행할 때 읽어 Solar에 전달합니다. 지시문만 고치면 판단 기준이 바뀝니다.

| 스킬 | 단계 |
| --- | --- |
| `select-news` | 선별·분류 |
| `summarize-news` | 요약 |
| `verify-summary` | 근거 확인, 문제가 있으면 한 번 다시 요약 |
| `judge-summary` | 평가할 때만 |

원문에 없는 숫자는 코드가 잡아 다시 쓰게 하고, 그래도 남으면 원문 앞부분을 그대로 보냅니다. 원문 페이지는 자동 접근을 거부해서, 요약과 확인은 공식 RSS의 소개글을 근거로 합니다.

```bash
.venv/bin/python eval/judge.py 20      # 이전 프롬프트와 비교 → skill_eval.csv, 사람용 blind_sheet.csv
.venv/bin/python eval/check_skills.py  # 거짓 문장 검출 시험, 선별 채점 표 → eval/select_sheet.csv
```

## 확인한 결과

- 요약 테스트 10건: 1차 5/10, 규칙 추가 뒤 2차 8/10 (AI 판정)
- 수집 실패 시험(접속 거부·깨진 응답·빈 피드): 3건 모두 대체 안내

## 아직

- 원문을 읽고 요약하기 (지금은 RSS에 담긴 내용만 사용)
- 스킬 평가 결과를 사람이 확인하기
- 사람이 검토한 평가 기준
- 컴퓨터가 꺼져 있어도 되는 자동 실행
