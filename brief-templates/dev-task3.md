# brief 템플릿: 개발 담당 — 작업 3 (기사별 요약 생성)

아래는 spawn_agent brief로 그대로 쓸 수 있는 뼈대다.
`context:` 줄만 현재 상황에 맞게 바꿔 채운다. goal·done_when·constraints는 고정이다.

---

brief = {
  goal: "GeekNews 작업 3 — 기사별 요약 생성",
  context: "[현재 단계] work/articles.json에 기사 [N]개가 이미 있다. 이를 입력으로 각 기사별 1~2문장 요약 + '왜 중요한지'를 작성해 work/summaries.json으로 저장한다. topic.html 성공 기준(질문 2: 요약 4개 중 3개 이상 원문 핵심 포함)을 충족해야 한다. geeknews-digest-workflow/SKILL.md의 작업 3 절차를 따른다. 작업 2는 [완료/미완료] 상태이다.",
  done_when: "work/summaries.json에 요약 [N]개가 1~2문장씩 작성되고, 모두 '왜 중요한지'가 붙는다. 질문 2 충족 여부를 스스로 확인하고 결과를 보고한다.",
  constraints: "이 호출에서는 작업 3만 수행한다. articles.json은 수정하지 않는다(이미 있는 앞 작업 그대로). 요약은 제공된 기사 내용만 근거로 작성하고 추측하지 않는다. 요약 길이 1~2문장. 링크 포함. 중복 제거. 작업 2가 통과한 것을 전제로 진행한다. 작업 2가 통과하지 않았으면 작업 3을 시작하지 않는다.",
  name: "개발-작업3"
}

workspace: { isolation: "shared" }
