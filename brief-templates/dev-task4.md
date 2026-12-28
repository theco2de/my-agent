# brief 템플릿: 개발 담당 — 작업 4 (결과 화면 app/index.html 생성)

아래는 spawn_agent brief로 그대로 쓸 수 있는 뼈대다.
`context:` 줄만 현재 상황에 맞게 바꿔 채운다. goal·done_when·constraints는 고정이다.

---

brief = {
  goal: "GeekNews 작업 4 — 결과 화면(app/index.html) 생성",
  context: "[현재 단계] work/summaries.json + 입력 설정값(sample/input-1.txt 또는 input-2.txt)을 입력으로, 외부 라이브러리 없는 단일 HTML 결과 화면 app/index.html을 작성한다. topic.html 스타일을 따른다. geeknews-digest-workflow/SKILL.md의 작업 4 절차를 따른다. 작업 3은 [완료/미완료] 상태이다.",
  done_when: "app/index.html에 모든 기사의 제목·링크·요약·왜 중요한지·출처가 표시된다. 링크/출처 표시가 요약 항목 수 대비 100%다(질문 3). 피드 수집 실패 시 대체 안내가 포함된다(질문 4). 질문 1·2는 작업 2·3이 통과한 것을 전제로 한다. 단일 HTML 파일로 저장된다.",
  constraints: "이 호출에서는 작업 4만 수행한다. summaries.json은 수정하지 않는다(이미 있는 앞 작업 그대로). 작업 3이 통과하지 않았으면 작업 4를 시작하지 않는다. 외부 라이브러리(CSS 프레임워크, JS 라이브러리, 외부 폰트, 외부 이미지, 외부 링크) 없이 단일 HTML로 만든다. 링크와 출처를 100% 표시한다. 실패 처리 안내를 포함한다. 공식 피드를 우선한다.",
  name: "개발-작업4"
}

workspace: { isolation: "shared" }
