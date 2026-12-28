# brief 템플릿: 평가 담당 — 작업 3 평가 (질문 2 충족 여부)

아래는 spawn_agent brief로 그대로 쓸 수 있는 뼈대다.
`context:` 줄만 현재 상황에 맞게 바꿔 채운다. goal·done_when·constraints는 고정이다.

---

brief = {
  goal: "GeekNews 작업 3 평가 — 질문 2(요약 충실도) 충족 여부 판정",
  context: "[현재 단계] work/summaries.json과 work/articles.json을 보고, topic.html 성공 기준 측정표(요약 충실도: 요약 4개 중 3개 이상이 원문 핵심 포함)와 geeknews-digest-workflow/SKILL.md 작업 3 통과 기준(질문 2)을 기준으로 판정한다. 현재 Day [N], 작업 3 완료 직후이다.",
  done_when: "질문 2에 대해 건(요약별) 맞음/불일치·근거·비고를 담은 표가 정리된다. 직접 수정 없이 평가표만 보고한다.",
  constraints: "건마다 맞음과 불일치를 표로 낸다. 직접 고치지 않는다. 주제 페이지·스킬에 적힌 기준만 쓴다. 확인 가능한 내용만 판정하고, 확인이 어려우면 '확인 필요'로 표시하고 근거를 남긴다. 지금 값과 목표 값을 구분한다.",
  name: "평가-작업3"
}

workspace: { isolation: "shared" }
