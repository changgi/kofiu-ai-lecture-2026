# kofiu-ai-lecture-2026 — 디자인 규칙 (DESIGN.md)

> 화면의 색 · 글꼴 · 간격 · 컴포넌트를 이 문서의 토큰만으로 정한다. 상세 점검은 `design-md` 스킬을 쓴다.
> 최종 갱신: 2026-12-25

## 색 (Color)

- 포털(`index.html` · 강의 덱)은 밝은 토큰만 쓴다 — `--ink #0F172A` · `--body #334155` · `--muted #475569` ·
  `--line #E2E8F0` · `--bg #FFFFFF` · `--surf #F8FAFC` · `--blue #2563EB` · `--teal #0D9488` · `--amber #B45309`.
- 하네스(`harness/index.html`)는 어두운 판 — `--bg #070B14` · `--panel #0D1524` · `--gold #D4AF37` ·
  `--cyan #5EEAD4` · 상태색 `--ok #34D399` / `--warn #FBBF24` / `--crit #FB7185`.
- 강조색은 한 화면에 하나 — 파랑(포털) 또는 금색(하네스). 오류·경보에는 상태색만 쓴다.

## 글꼴 (Font)

- 본문 `--sans`: `Pretendard Variable` → Pretendard → Apple SD Gothic Neo → 맑은 고딕 → Noto Sans KR.
- 인용·서신 `--serif`: `Noto Serif KR`. 코드·명령 `D2Coding`, ui-monospace.
- 본문 `line-height: 1.7` · `letter-spacing: -.01em` · `word-break: keep-all`(한글 어절 유지).
- 크기 단계는 rem/px 혼용 대신 장표 CSS 의 pt·px 고정값을 따르고, 문서(.doc) 본문은 10.5pt · 표 9pt.

## 간격 (Spacing)

- 4px 배수 — 4 · 8 · 12 · 16 · 24 · 32 · 48. 컨테이너 최대 폭 `--max 1180px`(하네스 1200px), 좌우 여백 32px(하네스 28px).
- 섹션 사이 64–96px, 카드 안쪽 16–24px. 인쇄 문서는 `@page{size:A4;margin:20mm}` 기준을 지킨다.

## 컴포넌트 (Component)

- **버튼 `.btn`** — 기본은 흰 바탕 + `--line` 테두리, `primary` 만 강조색 바탕. 초점은 2px 윤곽선, 누른 뒤 결과는 버튼 옆 배지·메시지로 보여 준다.
- **칩 `.pl-chip` / `.mk-chip`** — 선택 상태는 `aria-pressed`, 고른 개수를 목록 머리에 숫자로 표시한다.
- **.doc 내려받기 버튼** — WordprocessingML(.doc)과 「한글용 .doc」 두 개를 나란히, 내려받기 직후 발행 게이트 결과(통과/확인)를 메시지에 적는다.
- **카드·표** — 표는 머리글 배경 `--surf2`, 숫자는 `tabular-nums`, 경보 등급은 글자와 색을 함께 쓴다.

## 접근성 (Accessibility)

- 본문 대비 4.5:1 이상 — `--muted` 7.6:1 · `--soft` 5.7:1 (2026-12-05 대비 상향, 흰색·#F8FAFC·#EFF6FF 기준).
- 키보드만으로 모든 버튼·칩에 닿고, 초점 표시를 지우지 않는다. 이미지에는 대체 텍스트, 장표에는 장 번호 `<section>` 을 둔다.
- 번역이 붙기 전 영문 접속은 국문이 깜빡이지 않도록 첫 페인트 전에 `data-lang=en` 을 잠근다(lang-boot).
