# brief 템플릿: 리뷰 담당 — 작업 3 검토 (요약 충실도, 질문 2)

아래는 spawn_agent brief로 그대로 쓸 수 있는 뼈대다.
`context:` 줄만 현재 상황에 맞게 바꿔 채운다. goal·done_when·constraints는 고정이다.

---

brief = {
  goal: "GeekNews 작업 3 결과 리뷰 — 요약 충실도(질문 2) 점검",
  context: "[현재 단계] work/summaries.json을 work/articles.json과 대조해, 요약 [N]개 중 원문 핵심 내용을 포함하는지 확인한다. topic.html 성공 기준 측정표(요약 충실도: 요약 4개 중 3개 이상이 원문 핵심 포함)와 geeknews-digest-workflow/SKILL.md 작업 3 통과 기준을 기준으로 삼는다. 현재 Day [N], 작업 3 완료 직후이다.",
  done_when: "요약별 맞음/확인필요가 정리되고, 고칠 점이 최대 3개 이내로 정리된다. 맞는 부분도 함께 언급된다. 직접 수정 없이 보고만 한다.",
  constraints: "반론과 고칠 점은 최대 3개까지만 낸다. 직접 고치지 않는다(파일 수정·요약 다시 작성 금지). 근거를 밝힌다(어떤 파일·어떤 기준·어떤 대조). 주제 페이지와 스킬에 적힌 통과 기준을 그대로 쓴다.",
  name: "리뷰-작업3"
}

workspace: { isolation: "shared" }
