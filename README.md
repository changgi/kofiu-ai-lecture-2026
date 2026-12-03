# 2026년도 FIU 전직원 기록물관리 교육 — 생성형 인공지능(AI) 활용 역량 강화

금융정보분석원(KoFIU) 전 직원 대상 **「생성형 인공지능(AI) 활용 역량 강화」** 특강의 발표·배포 자산입니다.
*공직 실무자를 위한 생성형 AI 기초 활용법과 금융·기록 분석 쉽게 따라하기*

- **일시** 2026. 12. 21.(월) 14:00–16:00 (120분, 상시학습 2시간 인정)
- **대상** 금융정보분석원 전 직원 (기획·심사분석·제도운영)
- **방식** 온나라 PC 영상회의 (실시간 비대면)
- **강사** 송창기 (국가기록원 기록관리교육센터 · 인공지능 담당)
- **사이트** <https://changgi.github.io/kofiu-ai-lecture-2026/>

## 한눈에

| 항목 | 수 | 어디에 |
|---|---|---|
| 웹 페이지 | 8 | 포털 · 웹 덱 · 하네스 · 시각 가이드 · 브라우저 에이전트 · 실습 · 현장 Q&A · 소문기 사례 |
| 강의 장표 | 24장 (5개 모듈) | `lecture_deck.html` · PPTX · PDF · PNG 24장 |
| 통합 검색 인덱스 | 134항목 | 장표 24 · 페이지 절 37 · 자료 10 · 도구·용어 63 (`assets/search-index.js`) |
| 도구 추천 조합 | 18가지 (3×3×2) | 포털 `#tool-finder` |
| 하네스 검사 | 311/311 | `kofiu-harness` — 브라우저↔CLI 교차검증 포함 |
| 배포 PDF | 8종 | 계획서 · 소문기 · 실행 가이드 · 실무 매뉴얼 · Q&A · 큐시트 · 치트시트 · 전체 강의안 |

## 구성

| 경로 | 내용 |
|---|---|
| `index.html` | 특강 포털 — 개요, **통합 검색(Ctrl K)**, **우리 부서 AI 도구 1분 추천기**, 12·21 3단계 체험 코스, 5개 모듈 커리큘럼, 바로가기, 자료실(붙임 PDF 미리보기) |
| `assets/search-index.js` | **정적 검색 인덱스 134항목** — 장표 제목·키워드, 페이지 절, PDF·ZIP, 도구·용어. 생성기 `tools/build_search_index.py` |
| `lecture_deck.html` | **24장 웹 덱**(단일 HTML, 244K) — ←/→ 이동, `N` 발표자 노트, `F` 전체화면, `G` 24장 전체 보기, 프롬프트·명령 원클릭 복사, 모바일 하단 고정 내비·스와이프 |
| `assets/lecture/` | 전체 강의안 **100% 네이티브 PPTX**(24장, MP4 2편 내장) + **24쪽 PDF**(16:9, 인쇄용) + 고화질 PNG 24장(1920×1080) |
| `assets/lecture/previews/` | 장표에 삽입된 실제 사이트·앱 캡처 34종 + 시각 가이드 도해 3종 |
| `assets/plan/` | 공식 교육계획서 — PDF · HWPX · MD, 페이지 미리보기 |
| `assets/docs/` | ANA 스탠드얼론 실행 가이드(9쪽) · 실무 매뉴얼(8쪽) · **120분 실강연 큐시트**(A4 9쪽) · **수강생 1쪽 치트시트** · **현장 Q&A 예상답변집**(7쪽) + 1쪽 미리보기 |
| `harness/` | **KoFIU 전용 하네스** — 무전송 분석기(R1~R13 · 탐지 민감도 3단 · 열 매핑 · 타 기관 1분 체험 · SVG 자금 흐름 · CSV · STR 초안 · A4 리포트 인쇄) · **0바이트 개인정보 마스킹·비식별화(`#masker`)** · 법령 탐색기 · 시각적 아키텍처 가이드, 에이전트 4 · 스킬 5 · **검사 311개**, ZIP 배포 |
| `harness/visual-guide.html` | 시각적 아키텍처 가이드 — Maarten 6축 · 7개 SVG 도해 · 그림마다 `SVG 저장`/`PNG 저장 ×2` · `PDF 저장 / 인쇄`(A4 약 14쪽) |
| `browser-agents/` | **AI 에이전트용 브라우저 도구 6종 비교** — 컴퓨터 유즈 vs 브라우저 유즈 3계층, 인라인 SVG 두 축, 6종 카드·비교표, **빅테크 크롬 에디션 3사**(Claude in Chrome · Gemini in Chrome · ChatGPT 확장), 상황별 선택, 보안 8체크, 용어 8개 (S18 상세판) |
| `practice/` | 다중 기관 엑셀 실습 — 샘플 거래내역 6종(XLSX), 열 매핑표, 4단계 가이드, 프롬프트, 라이브 3클릭 |
| `faq/` | **현장 Q&A 예상답변집 12문항** — 보안·망분리 3, 법령·책임 3, 기술·성능 4, 도입·운영 2 (근거 법령·실측 수치) |
| `case-somungi/` | 1870년 소문기(疎文記) 사례 — 보고서 PDF·HWPX·MD, 발표 PPTX, 카드뉴스 5컷, 30초 영상 |
| `qa_portal_v20.py` | 포털 검색·추천기 브라우저 점검(데스크톱 1920×1080 / 모바일 390×844, 42검사) |
| `tools/build_search_index.py` | 검색 인덱스 생성기 — `--check`로 저장본과 일치 여부 확인 |

## 포털 첫 화면의 두 가지 도구

### 1. 통합 검색 — `Ctrl K` 또는 `/`

- 상단 내비 오른쪽 입력창에서 **네트워크 요청 0건**으로 즉시 필터링합니다(정적 인덱스 134항목).
- 결과를 누르면 해당 위치로 바로 이동합니다 — `lecture_deck.html#p18`, `harness/#masker`, `harness/#analyzer`, `browser-agents/#chrome`, `faq/#q3` 처럼 앵커까지 정확히 붙습니다.
- `↑↓` 이동 · `Enter` 열기 · `Esc` 닫기. 모바일에서는 돋보기 버튼이 전체 화면 검색 시트를 엽니다.
- 자주 찾는 검색어 칩: 마스킹 · 0바이트 · 하네스 · 브라우저 유즈 · 소문기 · 시행령 제7조 · STR · 로컬 LLM
- 인덱스를 고칠 때는 `python3 tools/build_search_index.py` 로 재생성하고 `--check` 로 검증합니다.

### 2. 우리 부서 AI 도구 1분 추천기 — `#tool-finder`

세 가지만 고르면 **추천 조합 · 이유 · 절차 3~4단계 · 주의사항 · 바로가기**가 즉시 나옵니다. 계산은 브라우저 안에서만(서버 요청 0건).

| 선택 | 값 |
|---|---|
| ① 데이터 보안 등급 | 공개·일반 / 사내 비공개 / 개인정보·망분리 |
| ② 주 업무 | 공문·법령·보고서 / 엑셀·이상거래 / 웹 포털 반복작업 |
| ③ 환경 | 노코드 웹 / 터미널·CLI 가능 |

- 18조합 전부 다른 조합명을 냅니다(예: `엑셀·이상거래 · 개인정보·망분리 → 무전송 분석기 — 로컬 전용`).
- 등급이 올라갈수록 도구가 로컬로 이동합니다 — 격리 등급에서 공문·법령은 로컬 LLM(Ollama·Qwen2.5/Llama 3.3), 엑셀은 무전송 분석기, 웹은 Playwright 로컬 스크립트.
- `조합 복사` 버튼으로 선택·추천·주의·바로가기를 한 번에 복사해 부서 게시판에 붙일 수 있습니다.

## 하네스 실습 (`/harness/`)

| 기능 | 하는 일 |
|---|---|
| 무전송 분석기 `#analyzer` | 6개 기관 엑셀을 브라우저 메모리에서 통합·탐지·추적 — 경보 23건 · 위험도 100 · 0.31초 |
| 열 매핑 · 민감도 | 우리 부서 열 이름을 드롭다운 7필드로 맞추고, 표준·정밀·광역 3단으로 같은 자료 다시 보기 |
| **0바이트 마스킹 `#masker`** | 성명·계좌·주민번호·전화·이메일·카드를 가명으로 — 원문 대비 비교, 마스킹 CSV, **다중 시트 `.xlsx` → `<원본명>_비식별화.xlsx`** |
| **역복원(3단계)** | AI 답변의 가명을 **원클릭 복호화** — 매핑표는 로컬 전용, 브라우저와 CLI(`mask_pii.py --unmask`) 결과가 1:1 |
| 원클릭 직결 | `#analyzer ↔ #masker` — STR 초안을 그대로 마스킹 화면으로, 마스킹 표를 그대로 R1~R13 분석으로(네트워크 0) |
| 법령 탐색기 `#explorer` | 조문·제재공시·연차보고서 통계를 한 화면에서 |
| 가상 거래내역 생성기 | **20,000건**을 브라우저에서 즉시 생성 — 대용량·오탐 훈련용 |
| 리포트 | A4 인쇄/PDF — 자금 흐름·KPI·R1~R13 히트·경보 표 |

에이전트 4(`str-analyst` · `kofiu-legal-advisor` · `cdd-sanction-checker` · `aml-report-writer`) · 스킬 5(`str-pattern-detection` · `kofiu-regulations` · `aml-lifecycle-tracer` · `fiu-annual-report-insights` · `harness-setup`).

## 붙임 PDF

| PDF | 쪽 | 내용 | 위치 |
|---|---|---|---|
| 2026_FIU 기록물관리 AI교육계획서 | 2 | 공문 주제·일시·세부 내용 1:1 매칭 | `assets/plan/` |
| 고문서 한 장으로 보는 조선시대 금융대차 분석 | 2 | 1870년 소문기 원문 탈초·국역, STR 시사점 | `case-somungi/` |
| ANA 스탠드얼론 실행방법 가이드 | 9 | `start.sh` · `start-wsl.ps1` · 첫 로그인 | `assets/docs/` |
| ANA 스탠드얼론 실무 사용법 매뉴얼 | 8 | 무전송 분석기·탐색기·실무 프롬프트 10선 | `assets/docs/` |
| 현장 Q&A 예상답변집 | 7 | 12문항 — 근거 법령과 실측 수치 | `assets/docs/` |

추가 배포물: **120분 실강연 큐시트**(A4 9쪽), **수강생 1쪽 실무 치트시트**, **전체 강의안 PDF 24쪽**.
각 PDF의 1쪽 미리보기 PNG는 `assets/plan/preview/`, `case-somungi/preview/`, `assets/docs/preview/`에 있고,
포털 `index.html#resources`와 웹 덱 23장에서 바로 열립니다.

## 24장 구성

| # | 모듈 | 장 |
|---|---|---|
| 01 | 표지 | 생성형 인공지능(AI) 활용 역량 강화 — 일시·방식·강사, 오늘의 다섯 모듈 |
| 02 | 01 | 실시간 AI 성능 리더보드 |
| 03 | 01 | 4대 Agent Tool |
| 04 | 02 | 사용 환경의 차이 |
| 05 | 02 | 로컬 LLM · GPU 임대 |
| 06 | 02 | 에이전트형 AI 비서 7종 |
| 07 | 03 | 특화 AI 6종 |
| 08 | 03 | AI 영상 7종 |
| 09 | 03 | 도구가 아니라 구조를 만든다 |
| 10 | 04 | 1870년 소문기 스포트라이트 |
| 11 | 04 | 소문기 어휘 해제 |
| 12 | 05 | 연결 5층 — API · 플러그인 · 커넥터 · 스킬 · MCP |
| 13 | 05 | 추천 라인업 |
| 14 | 05 | 프롬프트로 도구 만들기 |
| 15 | 05 | 클로드 코드 하네스 |
| 16 | 05 | ANA (Agent-Native Agent) |
| 17 | 05 | 금융정보분석원 전용 업무 하네스 (kofiu-harness) |
| 18 | 05 | 에이전트에 브라우저를 붙이는 6가지 방법 — 컴퓨터 유즈 · 브라우저 유즈 · 빅테크 크롬 에디션 |
| 19 | 05 | 여섯 기관 엑셀, 하나의 자금 생애주기 |
| 20 | 05 | 공식 PDF 75건이 말하는 세 개의 숫자 |
| 21 | 05 | 6개 기관 실습 — 무전송 분석기 3단계 |
| 22 | 05 | ANA 스탠드얼론 올인원 패키지 · harness-100 |
| 23 | 05 | 붙임 PDF 4종 — 1쪽부터 그대로 |
| 24 | 05 | 정리·퀴즈 (항상 마지막) |

## 웹 덱 조작

`←` `→` 이동 · `N` 발표자 노트 · `F` 전체화면 · `G` 24장 전체 보기 · `Home`/`End` 처음·끝 · `T` 타임키퍼
`lecture_deck.html#p18` 처럼 주소 끝에 장 번호를 붙이면 해당 장으로 바로 열립니다 — 포털 통합 검색도 이 주소를 씁니다.
모바일(≤900px)에서는 하단 고정 바(`◀ 이전 / N·Total 목차 ▾ / 다음 ▶ / 노트`)와 좌우 스와이프로 넘깁니다.

## PPTX

`assets/lecture/생성형AI_활용_역량_강화_전체강의안.pptx`(14M) 는 24장 전 슬라이드가 **이미지 없이 도형·표·텍스트 상자**로만 구성되어,
파워포인트에서 문구·숫자·표를 그대로 편집할 수 있습니다. (16:9, 13.333×7.5in)
10장(소문기 티저)·19장(자금 흐름)은 `add_movie()`로 **MP4가 직접 삽입**되어 슬라이드에서 바로 재생됩니다.

## 검증

```bash
# ① 하네스 통합 테스트 — 311/311
cd repos/kofiu-harness && bash scripts/run_all_tests.sh

# ② 포털 검색·추천기 브라우저 점검 — 42검사 (데스크톱 1920×1080 · 모바일 390×844)
cd repos/kofiu-ai-lecture-2026 && python3 qa_portal_v20.py

# ③ 12·21 D-Day 1커맨드 자가진단 — 테스트 + 라이브 + 패키지 + 산출물 (JSON·Markdown 요약)
python3 repos/kofiu-harness/scripts/check_rehearsal.py
```

`check_rehearsal.py`가 보는 것:

1. `run_all_tests.sh` — **311/311**
2. 라이브 GitHub Pages **8개 페이지 + 5개 PDF + 2개 ZIP** — HTTP 200 · 최신 문구 · **로컬 파일과 SHA 일치**
3. `kofiu-ana-standalone.zip` — `testzip` 무결성 · 필수 구성원 12종 · 금지 항목(`__pycache__`·`.git`) 0
4. 로컬 산출물 — 포털·검색 인덱스·웹 덱·PDF·ZIP·슬라이드 PNG 24장
5. 검색 인덱스가 생성기와 같은지(`--check`) + 브라우저 점검(Playwright)

점검 결과는 `downloads/kofiu-rehearsal/latest.json` · `latest.md` 에 남습니다.
빠른 확인: `--skip-tests`(라이브만) · `--offline`(로컬만) · `--skip-ui`.

## ANA 스탠드얼론 올인원 패키지

구글 드라이브 배포 폴더: <https://drive.google.com/drive/folders/1gfsO1tI_j9Z7i5p3t1gsPFHhf02yG4AK>
`start.sh`·`start-wsl.ps1`, KoFIU 하네스(에이전트 4·스킬 5·검사 311개), revfactory harness + harness-100,
6개 기관 실습 데이터, 실행 가이드·실무 매뉴얼·현장 Q&A, 타 기관 확장 가이드가 한 묶음입니다.

```bash
python3 repos/kofiu-harness/scripts/sync_standalone.py          # 최신 하네스 → 스탠드얼론 동기화
python3 repos/kofiu-harness/scripts/make_standalone_zip.py      # kofiu-ana-standalone.zip 재패키징
```

## 영상 자료

| 파일 | 내용 |
|---|---|
| `assets/lecture/lifecycle_flow.mp4` | 12초 · 1920×1080 자금 생애주기 모션 — LIVE FLOW 배지 (Slide 19에 삽입) |
| `case-somungi/video/joseon_finance_teaser.mp4` | 25초 · 1280×720 소문기 티저 (Slide 10 우측 하단 플레이어, PPTX에도 내장) |

## 재생성

```bash
cd repos/kofiu-ai-lecture-2026
python3 tools/build_search_index.py     # assets/search-index.js (134항목)
python3 tools/build_search_index.py --check
```

강의안(PPTX·PDF·PNG)과 웹 덱은 장표 원본 빌더에서 생성합니다 — 장표 문구를 고칠 때는 빌더를 고친 뒤
`lecture_deck.html`·PPTX·PDF를 함께 다시 만들어야 합니다(세 산출물의 장 번호·문구가 어긋나면 통합 검색 앵커도 어긋납니다).

---

GitHub Pages로 서비스 중입니다. 정적 사이트이므로 별도 빌드 단계가 없습니다(`.nojekyll`).
슬라이드의 모델·리더보드 수치는 2026.12 공개값을 반올림한 참고치이며, 실습 거래내역은 모두 가상 데이터입니다.
