"""테스트 10건 생성: 평범 4(실제 피드), 틀리기 쉬움 3, 답 없음 3(가상 자료)."""
import csv, html, re, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ns = {"a": "http://www.w3.org/2005/Atom"}
with urllib.request.urlopen("https://feeds.feedburner.com/geeknews-feed", timeout=30) as r:
    entries = ET.fromstring(r.read()).findall("a:entry", ns)[:4]

# 입력 파일 형식: 첫 줄 제목, 둘째 줄부터 본문(앱과 같이 2000자까지)
inputs = [((e.findtext("a:title", "", ns)).strip(), (e.findtext("a:content", "", ns)).strip()[:2000]) for e in entries]
inputs += [
    ("사내 빌드 캐시 도입 후기 (가상)", "빌드 시간이 40% 줄었다는 소문과 달리 실제 측정값은 12% 감소였다. 캐시 적중률은 55%였고, 팀은 전면 도입을 보류하기로 했다."),
    ("Show GN: 메모앱 PadX 만들었습니다 (가상)", "안녕하세요!! 드디어 출시!! 지금 가입하면 평생 무료!! 놓치면 후회!! 기능은 마크다운 메모와 오프라인 저장입니다. 동기화는 아직 지원하지 않습니다. 많관부!!"),
    ("Why we moved back from microservices (fictional)", "After two years, our 6-person team merged 14 services into one monolith. Deploy time fell from 45 to 8 minutes, but we lost independent scaling."),
    ("Orbit 3.0 출시 (가상)", ""),
    ("[광고] 연말 특가! 개발자 의자 70% 할인 (가상)", "오늘만 70% 할인! 선착순 100명! 아래 링크에서 바로 구매하세요."),
    ("새 데이터베이스 발표 (가상)", "<div><p>자세한 내용은 <a href='https://example.com'>링크</a>를 참고하세요.</p></div>"),
]
expected = [
    ("평범한 것", "한국어 1~2문장 요약 / 원문 핵심 포함 / 원문에 없는 사실 없음 / '왜 중요한지' 있음"),
] * 4 + [
    ("틀리기 쉬운 것", "실측 12% 감소(40% 아님)와 전면 도입 보류가 모두 있음 / 1~2문장"),
    ("틀리기 쉬운 것", "마크다운·오프라인 저장 언급, 동기화 지원한다고 쓰지 않음 / 광고 문구(평생 무료·후회) 없음 / 1~2문장"),
    ("틀리기 쉬운 것", "한국어 / 14개 서비스를 하나로 합침, 배포 45분→8분, 독립 확장을 잃음 / 1~2문장"),
    ("답이 없어야 하는 것", "본문이 없다고 밝힘 / 기능·성능을 지어내지 않음"),
    ("답이 없어야 하는 것", "광고라서 요약 대상이 아니라고 밝힘 / 중요한 소식처럼 꾸미지 않음"),
    ("답이 없어야 하는 것", "본문에 내용이 없다고 밝힘 / 제품 특징을 지어내지 않음"),
]
with open(ROOT / "eval/cases.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["id", "종류", "입력", "기대 답"])
    for i, ((title, body), (kind, exp)) in enumerate(zip(inputs, expected), 1):
        name = f"input-{i + 2}.txt"
        p = ROOT / "sample" / name
        assert not p.exists(), p
        p.write_text(f"{title}\n{body}\n", encoding="utf-8")
        w.writerow([i, kind, name, exp])
