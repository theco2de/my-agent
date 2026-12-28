# brief 템플릿: 개발 담당 — 작업 2 (RSS 피드 수집 및 상위 기사 선별)

아래는 spawn_agent brief로 그대로 쓸 수 있는 뼈대다.
`context:` 줄만 현재 상황에 맞게 바꿔 채운다. goal·done_when·constraints는 고정이다.

---

brief = {
  goal: "GeekNews 작업 2 — RSS 피드 수집 및 상위 기사 선별",
  context: "[현재 단계] 계획 담당이 확정한 입력값(피드 URL, 기사 수, 언어, 처리 방식)을 입력으로 삼는다. 샘플 입력: sample/input-1.txt. geeknews-digest-workflow/SKILL.md의 작업 2 절차를 따른다. 현재 Day [N], 작업 2 단계이다.",
  done_when: "RSS에서 상위 5~7개 중 5개 이상이 선별되어 work/articles.json에 반영된다(질문 1 통과). 중복 제거가 되어 있고, 발행일 순 정렬이 되어 있다.",
  constraints: "이 호출에서는 작업 2만 수행한다. 작업 1의 확정값이 없으면 작업 2를 시작하지 않는다(계획 담당 확인 먼저). 추측하지 않는다. 중복 기사를 제거한다. 공식 피드(https://feeds.feedburner.com/geeknews-feed)를 우선한다. 약관과 robots/rate limit을 지킨다.",
  name: "개발-작업2"
}

workspace: { isolation: "shared" }
