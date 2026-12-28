# brief 템플릿: 계획 담당 — 작업 1 (입력 확정 및 처리 범위 확인)

아래는 spawn_agent brief로 그대로 쓸 수 있는 뼈대다.
`context:` 줄만 현재 상황에 맞게 바꿔 채운다. goal·done_when·constraints는 고정이다.

---

brief = {
  goal: "GeekNews 작업 1 — 입력 확정 및 처리 범위 확인",
  context: "[현재 단계] sample/input-1.txt(또는 input-2.txt)와 topic.html 3번 항목(입력)의 정합성을 확인한다. topic.html·draft.md·agents-plan.md·work/tasks.md·geeknews-digest-workflow/SKILL.md을 참조한다. 현재 Day [N] 상태, 작업 [N] 단계이다.",
  done_when: "input-1(또는 input-2)의 피드 주소·기사 수·언어·처리 방식이 topic.html 3번 항목과 일치하는지 정리되고, 불일치/모호 항목이 메모로 남는다. 작업 2로 넘어갈지 판단이 정리된다.",
  constraints: "질문은 한 번에 하나만 한다. 추천 답을 '이렇게 보면 어떨까요?' 형식으로 덧붙인다. 파일에 있는 내용만 근거로 판단한다. 통과 기준은 스킬과 topic.html에 적힌 것을 그대로 쓴다. 직접 작업을 수행하거나 파일을 수정하지 않는다.",
  name: "계획-작업1"
}

workspace: { isolation: "shared" }
