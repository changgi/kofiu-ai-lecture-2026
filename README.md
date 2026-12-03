# 2026년도 FIU 전직원 기록물관리 교육 — 생성형 인공지능(AI) 활용 역량 강화

금융정보분석원(KoFIU) 전 직원 대상 **「생성형 인공지능(AI) 활용 역량 강화」** 특강의 발표·배포 자산입니다.
*공직 실무자를 위한 생성형 AI 기초 활용법과 금융·기록 분석 쉽게 따라하기*

- **일시** 2026. 12. 21.(월) 14:00–16:00 (120분, 상시학습 2시간 인정)
- **대상** 금융정보분석원 전 직원 (기획·심사분석·제도운영)
- **방식** 온나라 PC 영상회의 (실시간 비대면)
- **강사** 송창기 (국가기록원 기록관리교육센터 · 인공지능 담당)

## 구성

| 경로 | 내용 |
|---|---|
| `index.html` | 특강 포털 — 개요, 5개 모듈 커리큘럼, 바로가기, 자료실(붙임 PDF 4종 미리보기) |
| `lecture_deck.html` | **23장 웹 덱** (단일 HTML) — ←/→ 이동, `N` 발표자 노트, `F` 전체화면, `G` 23장 전체 보기, 프롬프트·명령 원클릭 복사, 모바일 하단 고정 내비 |
| `assets/lecture/` | 전체 강의안 **100% 네이티브 PPTX**(23장, MP4 2편 내장) + **23쪽 PDF**(16:9, 인쇄용) + 고화질 PNG 23장(1920×1080) |
| `assets/lecture/previews/` | 장표에 삽입된 실제 사이트·앱 캡처 34종 + 시각 가이드 도해 3종(스펙트럼·루프·세션) |
| `assets/plan/` | 공식 교육계획서 — PDF · HWPX · MD, 페이지 미리보기 |
| `assets/docs/` | **ANA 스탠드얼론 실행 가이드 PDF(9쪽) · 실무 매뉴얼 PDF(8쪽)** + 1쪽 미리보기 |
| `case-somungi/` | 1870년 소문기(疎文記) 사례 — 보고서 PDF·HWPX·MD, 발표 PPTX, 카드뉴스 5컷, 30초 영상 |
| `harness/` | KoFIU 전용 하네스 — 무전송 분석기(R1~R13 히트 바·SVG 자금 흐름·CSV·STR 초안·**A4 분석 리포트 인쇄/PDF**)·법령 탐색기, 에이전트 4·스킬 5, ZIP 배포 |
| `harness/visual-guide.html` | **시각적 아키텍처 가이드** — Maarten 6축 · 6개 SVG 도해 · 그림마다 `SVG 저장`/`PNG 저장 ×2` · 상단 `PDF 저장 / 인쇄`(A4 11쪽) |
| `practice/` | 다중 기관 엑셀 실습 — 샘플 거래내역 6종(XLSX), 열 매핑표, 4단계 가이드, 프롬프트 |

## 붙임 PDF 4종

| PDF | 쪽 | 내용 | 위치 |
|---|---|---|---|
| 2026_FIU 기록물관리 AI교육계획서 | 2 | 공문 주제·일시·세부 내용 1:1 매칭 | `assets/plan/` |
| 고문서 한 장으로 보는 조선시대 금융대차 분석 | 2 | 1870년 소문기 원문 탈초·국역, STR 시사점 | `case-somungi/` |
| ANA 스탠드얼론 실행방법 가이드 | 9 | `start.sh` · `start-wsl.ps1` · 첫 로그인 | `assets/docs/` |
| ANA 스탠드얼론 실무 사용법 매뉴얼 | 8 | 무전송 분석기·탐색기·실무 프롬프트 10선 | `assets/docs/` |

각 PDF의 1쪽 미리보기 PNG는 `assets/plan/preview/`, `case-somungi/preview/`, `assets/docs/preview/`에 있고,
포털 `index.html#resources`와 웹 덱 22장에서 바로 열립니다.

## ANA 스탠드얼론 올인원 패키지

구글 드라이브 배포 폴더: <https://drive.google.com/drive/folders/1gfsO1tI_j9Z7i5p3t1gsPFHhf02yG4AK>
`start.sh`·`start-wsl.ps1`, KoFIU 하네스(에이전트 4·스킬 5), revfactory harness + harness-100,
6개 기관 실습 데이터, 실행 가이드·실무 매뉴얼이 한 묶음입니다.

## 영상 자료

| 파일 | 내용 |
| --- | --- |
| `assets/lecture/lifecycle_flow.mp4` | 12초 · 1920×1080 자금 생애주기 모션 — LIVE FLOW 배지 (Slide 18에 삽입, `build_lifecycle_video.py`로 생성) |
| `case-somungi/video/joseon_finance_teaser.mp4` | 25초 · 1280×720 소문기 티저 (Slide 10 우측 하단 플레이어, PPTX에도 내장) |

## 23장 구성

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
| 12 | 05 | 연결 5층 |
| 13 | 05 | 추천 라인업 |
| 14 | 05 | 프롬프트로 도구 만들기 |
| 15 | 05 | 클로드 코드 하네스 |
| 16 | 05 | ANA (Agent-Native Agent) |
| 17 | 05 | 금융정보분석원 전용 업무 하네스 (kofiu-harness) |
| 18 | 05 | 여섯 기관 엑셀, 하나의 자금 생애주기 |
| 19 | 05 | 공식 PDF 75건 · 7대 금융법령 · 6개년 통계 심층 분석 |
| 20 | 05 | 6개 기관 실습 · 무전송 분석기 · 법령 탐색기 |
| 21 | 05 | ANA 스탠드얼론 올인원 패키지 · harness-100 |
| 22 | 05 | 붙임 PDF 자료실 4종 |
| 23 | 05 | 정리·퀴즈 (항상 마지막) |

## 웹 덱 조작

`←` `→` 이동 · `N` 발표자 노트 · `F` 전체화면 · `Home`/`End` 처음·끝
`lecture_deck.html#p7` 처럼 주소 끝에 장 번호를 붙이면 해당 장으로 바로 열립니다.
모바일(≤900px)에서는 하단 고정 바(`◀ 이전 / N·Total 목차 ▾ / 다음 ▶ / 노트`)와 좌우 스와이프로 넘깁니다.

## PPTX

`assets/lecture/생성형AI_활용_역량_강화_전체강의안.pptx` 는 23장 전 슬라이드가 **이미지 없이 도형·표·텍스트 상자**로만 구성되어,
파워포인트에서 문구·숫자·표를 그대로 편집할 수 있습니다. (16:9, 13.333×7.5in)
10장(소문기 티저)·18장(자금 흐름)은 `add_movie()`로 **MP4가 직접 삽입**되어 슬라이드에서 바로 재생됩니다.

## 재생성

```
cd documents/fiu-lecture-plan/ai-tools-guide
python3 build_clean_deck.py    # PNG 23장 + 네이티브 PPTX(MP4 2편 내장) + check_deck.py
python3 build_web_deck.py      # lecture_deck.html
python3 build_pdf.py lecture_deck.html 생성형AI_활용_역량_강화_전체강의안_23장.pdf  # 23쪽 PDF
python3 generate_samples.py    # 다중 기관 샘플 XLSX 6종
```

---

GitHub Pages로 서비스 중입니다. 정적 사이트이므로 별도 빌드 단계가 없습니다(`.nojekyll`).
슬라이드의 모델·리더보드 수치는 2026.12 공개값을 반올림한 참고치이며, 실습 거래내역은 모두 가상 데이터입니다.
