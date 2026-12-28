# 에이전트 팀 호출 스킬

이 스킬은 GeekNews 아침 다이제스트 프로젝트의 5개 담당(계획·개발·리뷰·평가·문서)을
필요할 때마다 subagent로 호출하는 절차를 담는다.
이 스킬을 읽을 때마다, 매번 구조를 새로 만들지 않고 정해진 순서대로 담당을 부른다.

이 스킬은 구축 단계 — 이 세션 안에서 5개 담당(계획·개발·리뷰·평가·문서)을 호출해 작업을 검토·채점·문서 갱신하는 절차 — 를 위한 것이다. 운영 실행(스크립트 기반 daily 실행, 결과 Slack 통지)은 geeknews-digest-workflow/SKILL.md를 따르며, 이 스킬과는 별개이다. 이 스킬의 작업 4에서 언급하는 결과 화면(app/index.html)은 구축 단계의 검토용이며, 운영 실행의 results는 Slack 통지이다.

## 전제

- 주제 페이지: topic.html
- 계획: agents-plan.md / draft.md
- 작업 계획: work/tasks.md (작업 1~4, 담당·통과 기준 명시)
- 역할 정의: roles/planning.md, roles/dev.md, roles/review.md, roles/eval.md, roles/docs.md
- 스킬: geeknews-digest-workflow/SKILL.md (작업 1~4 절차와 통과 기준)
- 입력 예시: sample/input-1.txt, sample/input-2.txt
- 결과 파일: work/articles.json(작업2), work/summaries.json(작업3), app/index.html(작업4, 구축 단계 검토용. 운영 실행 결과는 Slack 통지)

## 현재 규칙

- 각 담당은 `spawn_agent(brief, workspace: { isolation: "shared" })`로 호출한다.
- brief의 반복 부분(goal·constraints·done_when)은 roles/*.md와 brief-templates/*에 고정해 두고,
  매번 바꿀 부분은 **context(현재 상황과 시킬 일 한 줄)** 뿐이다.
- 리뷰 담당·평가 담당은 직접 수정하지 않는다. 지적·표만 전달한다.
- 개발 담당은 한 번 호출에 한 작업만 수행하고, 앞 작업 파일(articles.json, summaries.json 등)은 수정하지 않는다.

---

## 호출 전에 읽을 것

1. **roles/<담당>.md** — 그 담당의 규칙·완료 기준을 확인한다.
2. **brief-templates/<담당>-<작업>.md** (있는 경우) — brief 뼈대를 읽는다.
   없으면 roles/<담당>.md의 goal·done_when·constraints를 그대로 brief에 쓴다.
3. **work/tasks.md** — 해당 작업의 통과 기준·담당을 확인한다(작업에 따라).
4. **geeknews-digest-workflow/SKILL.md** — 작업 1~4의 통과 기준을 확인한다(작업 2~4에서).

---

## 담당 호출 매핑

작업 번호·담당·읽을 템플릿은 아래 표대로다.
호출은 한 번에 한 담당씩만 한다.

### 작업 1 — 입력 확정 및 처리 범위 확인
- 담당: 계획, 리뷰
- 템플릿: brief-templates/planning-task1.md
- 읽을 파일: sample/input-1.txt(또는 input-2.txt), topic.html, work/tasks.md, geeknews-digest-workflow/SKILL.md
- 통과 기준: 질문 5 (input-1 설정값이 topic.html 3번 항목과 일치)

### 작업 2 — RSS 피드 수집 및 상위 기사 선별
- 담당: 개발
- 템플릿: brief-templates/dev-task2.md
- 읽을 파일: work/tasks.md, geeknews-digest-workflow/SKILL.md, 필요 시 sample/input-1.txt
- 통과 기준: 질문 1 (상위 5~7개 중 5개 이상 반영)

### 작업 3 — 기사별 요약 생성
- 담당: 개발, 리뷰, 평가
- 템플릿: brief-templates/dev-task3.md, brief-templates/review-task3.md, brief-templates/eval-task3.md
- 읽을 파일: work/articles.json(입력), work/tasks.md, geeknews-digest-workflow/SKILL.md
- 통과 기준: 질문 2 (요약 4개 중 3개 이상 원문 핵심 포함)

### 작업 4 — 결과 화면(app/index.html) 생성 (구축 단계 검토용; 운영 실행 결과는 Slack 통지)
- 담당: 개발, 문서, 리뷰, 평가
- 템플릿: brief-templates/dev-task4.md, brief-templates/review-task4.md, brief-templates/eval-task4.md, brief-templates/docs-task4.md
- 읽을 파일: work/summaries.json(입력), work/tasks.md, geeknews-digest-workflow/SKILL.md, topic.html
- 통과 기준: 질문 3(링크/출처 100%), 질문 4(실패 처리 100%), 질문 1·2는 이전 작업 통과 전제

### 상시 — 문서 갱신·계획 검토·채점
- 담당: 문서(언제든), 계획(언제든), 평가(Day 3·4)
- 템플릿: brief-templates/docs-<문서명>.md, brief-templates/planning-<용도>.md, brief-templates/eval-<용도>.md
- 문서를 특정할 수 없으면 roles/docs.md / roles/planning.md / roles/eval.md를 직접 읽는다.

---

## 호출 패턴

### 패턴 A — 템플릿이 있을 때 (가장 짧음)

1. brief-templates/<담당>-<작업>.md를 읽는다.
2. 템플릿의 `context:` 줄을 현재 상황으로 바꿔 채운다. goal·done_when·constraints는 그대로 둔다.
3. name은 "<담당>-<작업>" 또는 "<담당>-<상황>"으로 붙인다.
4. spawn_agent({ brief: {...}, workspace: { isolation: "shared" } })로 호출한다.

### 패턴 B — 템플릿이 없을 때

1. roles/<담당>.md를 읽는다.
2. brief = {
     goal:     <roles 파일에서 가져오거나 한 줄로 구체화>
     context:  "<현재 단계·기존 파일·충족할 통과 기준 한 줄>"
     done_when: <roles 파일의 완료 기준 예시>
     constraints: <roles 파일의 constraints>
     name: "<담당>-<상황>"
   }
3. spawn_agent({ brief, workspace: { isolation: "shared" } })로 호출한다.

---

## context에 항상 넣을 것 (패턴 A·B 공통)

- **현재 단계** — 예: "Day 3, 작업 3 단계. 작업 2 결과(articles.json)는 이미 있음."
- **입력 파일** — 이 담당이 입력으로 볼 파일 이름과 현재 존재 여부.
- **충족할 통과 기준** — 질문 번호와 내용 한 줄, 또는 "질문 2 충족 여부 확인"처럼.
- **앞 작업 상태** — articles.json·summaries.json·app/index.html이 있는지, 누가 만들었는지.
- **직전 리뷰/평가 결과** — 직전 지적·판정 중 반영할 게 있으면 한 줄.

---

## 호출 예시 (실제 brief 조립)

### 예: 개발 담당 — 작업 3

1. brief-templates/dev-task3.md와 roles/dev.md를 읽는다.
2. context를 아래처럼 채운다:
   "work/articles.json에 기사 7개가 이미 있다. 이를 입력으로 각 기사별 1~2문장 요약 + '왜 중요한지'를 작성해 work/summaries.json으로 저장한다. topic.html 성공 기준(질문 2: 요약 4개 중 3개 이상 원문 핵심 포함)을 충족해야 한다. geeknews-digest-workflow/SKILL.md의 작업 3 절차를 따른다. 작업 2는 이미 완료되어 있다."
3. 템플릿의 goal·done_when·constraints를 그대로 brief에 넣는다.
4. name = "개발-작업3".
5. spawn_agent({ brief: {...}, workspace: { isolation: "shared" } })로 호출한다.

### 예: 리뷰 담당 — 작업 3 검토

1. brief-templates/review-task3.md와 roles/review.md를 읽는다.
2. context:
   "work/summaries.json을 work/articles.json과 대조해, 요약 7개 중 원문 핵심 내용을 포함하는지 확인한다. topic.html 성공 기준 측정표(요약 충실도: 요약 4개 중 3개 이상이 원문 핵심 포함)와 geeknews-digest-workflow/SKILL.md 작업 3 통과 기준을 기준으로 삼는다."
3. name = "리뷰-작업3".
4. spawn_agent({ brief: {...}, workspace: { isolation: "shared" } })로 호출한다.

### 예: 평가 담당 — 질문 1~4 채점

1. brief-templates/eval-task4.md와 roles/eval.md를 읽는다.
2. context:
   "app/index.html·work/articles.json·work/summaries.json을 보고, topic.html 성공 기준 측정표(지표·지금 값·목표 값·재는 방법)와 geeknews-digest-workflow/SKILL.md 통과 기준(질문 1~4)을 기준으로 채점한다."
3. name = "평가-질문1~4".
4. spawn_agent({ brief: {...}, workspace: { isolation: "shared" } })로 호출한다.

### 예: 문서 담당 — 현황판 갱신

1. brief-templates/docs-task4.md(현황판 갱신용)와 roles/docs.md를 읽는다.
2. context:
   "app/index.html·work/articles.json·work/summaries.json·topic.html을 보고, 현재 결과물이 존재하면 현황판의 성공 기준 측정표 지금 값을 실제 값으로 반영한다. 작업 2·3·4 결과가 이미 있는지, 통과 기준 점검 결과가 있는지 확인하고 반영할 수 있는 값만 채운다."
3. name = "문서-현황판갱신".
4. spawn_agent({ brief: {...}, workspace: { isolation: "shared" } })로 호출한다.

---

## 결과 처리

- subagent가 보고를 마치면(job 완료), 나는 보고를 읽는다.
- 리뷰 담당 보고: 지적·판정만 있음. 직접 수정은 하지 않는다. 반영할 게 있으면 개발 담당을 다시 부른다.
- 평가 담당 보고: 표만 있음. 직접 수정은 하지 않는다. 현황판/계획서에 반영할 값은 문서 담당을 불러 반영한다.
- 개발 담당 보고: 결과물 파일(work/articles.json, work/summaries.json, app/index.html)이 생겼는지 확인한다.
- 계획 담당 보고: 판단·질문·정리가 있음. 질문이 있으면 내가 답하고, 정리된 판단을 다음 단계 결정에 쓴다.
- 문서 담당 보고: 갱신된 문서를 확인하고, 필요하면 다시 읽는다.

---

## 하루에 여러 담당을 부를 때의 순서 (참고)

1. 계획 담당 — 착수 전 통과 기준 확인·입력 정합성(질문 5) 확인.
2. 리뷰 담당 — 앞 작업 결과(예: 작업 2 articles.json)가 질문 1 충족하는지 점검.
3. 개발 담당 — 다음 작업 수행(예: 작업 3 summaries.json 생성).
4. 리뷰 담당 — 작업 3 결과 질문 2 점검(최대 3개 지적).
5. 필요 시 개발 담당 — 지적 반영(작업 3만, 다른 파일은 그대로).
6. 개발 담당 — 작업 4 수행(app/index.html 생성).
7. 리뷰 담당 — 작업 4 결과 질문 3·4 점검.
8. 평가 담당 — 질문 1~4 표로 정리.
9. 문서 담당 — 현황판·주제 페이지·계획서 등 정해진 항목 갱신(없는 값은 '아직').

각 단계에서 나는 결과를 받고, 다음 담당 호출 여부를 결정한다. 질문·판단이 필요하면 계획 담당을 중간에 부른다.

---

## 템플릿이 없는 경우 처리

- 특정 역할×작업 템플릿이 brief-templates/에 없으면, roles/<담당>.md를 직접 읽어서 패턴 B로 호출한다.
- 새 역할×작업 조합이 생기면, 먼저 roles/<담당>.md가 있는지 확인하고 없으면 roles/<담당>.md를 새로 만든다.
- 자주 쓰는 조합이 생기면 brief-templates/에 템플릿을 추가한다(가급적 호출 후 회고 때 정리).

---

## 담당 호출 시 확인 목록 (짧게)

- [ ] roles/<담당>.md 읽음
- [ ] brief-templates/<담당>-<작업>.md 읽음(있는 경우)
- [ ] work/tasks.md에서 해당 작업 통과 기준 확인
- [ ] context에 "현재 단계 + 입력 파일 존재 + 충족할 통과 기준 + 앞 작업 상태" 넣음
- [ ] constraints에 "직접 수정 금지"(리뷰·평가) 또는 "한 작업만· 앞 작업 유지"(개발) 반영됨
- [ ] workspace: { isolation: "shared" }
- [ ] spawn_agent 호출 후, 결과 파일 생성 여부와 보고 내용을 확인함
