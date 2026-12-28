# brief 템플릿: 문서 담당 — 작업 4 완료 후 현황판 갱신

아래는 spawn_agent brief로 그대로 쓸 수 있는 뼈대다.
`context:` 줄만 현재 상황에 맞게 바꿔 채운다. goal·done_when·constraints는 고정이다.

---

brief = {
  goal: "문서 담당 — 현황판(index.html) 갱신: 성공 기준 지금 값 반영",
  context: "[현재 단계] app/index.html·work/articles.json·work/summaries.json·topic.html을 보고, 현재 결과물이 존재하면 현황판(index.html)의 성공 기준 측정표 지금 값을 실제 값으로 반영한다. 작업 2·3·4 결과의 존재 여부·통과 기준 점검 결과를 확인해 반영할 수 있는 값만 채운다. 누락된 값이나 아직 확정되지 않은 값은 '아직'/'미측정'/'예정'으로 둔다.",
  done_when: "index.html의 성공 기준 측정표 지금 값이 확인되는 값으로만 갱신되고, 없는 값은 '아직'/'미측정'/'예정'으로 유지된다. 정해진 항목 외 새 섹션은 추가하지 않는다.",
  constraints: "정해진 항목만 채운다(현황판의 성공 기준 측정표·로드맵·막힌 것·결과물 링크). 없는 내용은 '아직'/'미측정'/'예정'으로 둔다. 참조 파일에서 확인된 값만 반영한다. 문서 형식(표·스타일)은 바꾸지 않고 내용만 갱신한다. topic.html·index.html은 외부 라이브러리 없이 유지한다.",
  name: "문서-현황판갱신"
}

workspace: { isolation: "shared" }
