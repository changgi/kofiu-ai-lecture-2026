/*!
 * KO/EN bilingual switch — dictionary overlay, zero network requests.
 * Add:  <script src="/i18n.js" data-theme="dark" defer></script>
 * Read: ?lang=en  ·  Toggle: fixed pill (KO | EN), bottom-left.
 * Dictionary keys are the Korean strings as rendered; values are the English edition.
 * Optional inline markup (<b>, <em>) is allowed in values; everything else is plain text.
 */
(function () {
  'use strict';

  var DICT = {
"5개 모듈, 41장": "Five modules, 41 slides",
"41장 마스터 키노트 웹 덱 열기": "Open the 41-slide master keynote web deck",
"공직 실무자를 위한 생성형 AI 기초 활용법과 금융·기록 분석. 도구 소개에서 멈추지 않고 41장에 오늘 쓰는 절차를 담았습니다.": "Generative AI fundamentals and financial-records analysis for public officials. The deck does not stop at introducing tools — all 41 slides carry a procedure you can use today.",
"09 Mac Studio·ANA": "09 Mac Studio · ANA",
"10 AI 비서 8종": "10 AI assistants (eight)",
"12 포피 v1.0": "12 Poppy v1.0",
"13 개인 AI 워크벤치": "13 Personal AI workbench",
"14 피지컬 AI": "14 Physical AI",
"16 특화·인프라": "16 Specialised tools · infrastructure",
"17 AI 영상": "17 AI video",
"18 테크트리": "18 Tech tree",
"20 소문기 스포트라이트": "20 Loan-note spotlight",
"21 어휘 해제": "21 Unpacking the words",
"22 체감 시간 화두": "22 The 23.5% question",
"24 연결 5층": "24 Five layers of connection",
"25 추천 라인업": "25 Recommended line-up",
"26 MCP 주소": "26 MCP addresses",
"27 프롬프트 제작": "27 Writing prompts",
"28 AI 팀 하네스": "28 Build an AI team (harness)",
"29 ANA": "29 ANA",
"30 FIU 하네스": "30 The FIU harness",
"31 브라우저 6종": "31 Six browser agents",
"32 여섯 기관 추적": "32 Tracing six institutions",
"33 통계·법령 분석": "33 Statistics and statute analysis",
"34 실습·분석기": "34 Hands-on · analyser",
"35 규정 반례(Z3)": "35 Rule counter-examples (Z3)",
"36 서비스 두 개(사례)": "36 Two services (case)",
"37 ANA 패키지": "37 The ANA package",
"38 붙임 PDF": "38 Attached PDFs",
"39 정리·퀴즈": "39 Wrap-up · quiz",
"AI 워크벤치": "AI workbench",
"개인 AI 워크벤치 · 피지컬 AI": "Personal AI workbench · Physical AI",
"부록 열기 →": "Open appendix →",
"현업 교수의 실제 세팅 — AI 비서 · 오케스트레이션(Orca·Paseo·Tailscale) · 에이전트 브라우저(Aside·ego lite) · 구독과 로컬 LLM. 유통기한 한 달, 남는 것은 스킬·하네스·메모리 표준. 다음 물결은 화면 밖 피지컬 AI.": "One professor's real setup — AI assistant · orchestration (Orca·Paseo·Tailscale) · agent browser (Aside·ego lite) · subscription and local LLM. A one-month shelf life; what remains is the skill · harness · memory standard. Next wave: Physical AI outside the screen.",
"브라우저 · 데스크톱 · 터미널은 성능이 아니라 권한이 다릅니다. 망분리 환경을 위한 로컬 LLM(Ollama · LM Studio · vLLM)과 클라우드 GPU 임대, 온프레미스 Mac Studio 1대·N대 연결 가이드(ANA 결합·구독형 비교), 상시가동형 에이전트 8종, 글로벌 5 vs 한국 6(카카오 「하츠」 29일 시범 서비스), 에이전트가 기업의 문을 여는 표준 포피(Poppy) v1.0, 현업의 실제 세팅을 묶은 개인 AI 워크벤치(비서·오케스트레이션·브라우저·구독/로컬 LLM), 그리고 화면 밖으로 나온 피지컬 AI까지 봅니다.": "Browser, desktop and terminal differ in permissions, not performance. Local LLMs for air-gapped networks (Ollama, LM Studio, vLLM) and rented cloud GPUs, an on-premise Mac Studio guide for one unit or N joined together (with ANA and subscription comparison), eight always-on agents, global five vs Korean six (Kakao Hats pilot service on the 29th), the Poppy v1.0 standard for how agents open a company's door, a personal AI workbench built from a real practitioner's setup (assistant · orchestration · browser · subscription/local LLM), and Physical AI stepping out of the screen.",
"에이전트가 기업의 문을 여는 표준 포피(Poppy) v1.0, 현업의 실제 세팅을 묶은 개인 AI 워크벤치(비서·오케스트레이션·브라우저·구독/로컬 LLM), 그리고 화면 밖으로 나온 피지컬 AI까지 봅니다.": "the Poppy v1.0 standard for how agents open a company's door, a personal AI workbench built from a real practitioner's setup (assistant · orchestration · browser · subscription/local LLM), and Physical AI stepping out of the screen.",
"34 서비스 두 개(사례)": "34 Two services (case)",
"34 ANA 패키지": "34 The ANA package",
"35 붙임 PDF": "35 Attached PDFs",
"36 정리·퀴즈": "36 Wrap-up · quiz",
"은행은 고객을, 우리는 담당자를 지킵니다": "Banks protect their customers; we protect the officers",
"카카오뱅크 「AI-Safety 콜봇」(도입 첫 달 10만 건·이체 취소율 +54%)과 우리가 만든 「음성 자금세탁방지 상담 데스크」 — 전화 한 통으로 법 조문 근거까지, 개인정보는 자동으로 가립니다. 라이브 +1 650-252-2401.": "KakaoBank's AI-Safety call bot (about 100,000 notices in its first month, suspicious transfer cancellations up 54%) beside our Voice AML desk — statute citations over a single phone call, with personal data masked automatically. Live on +1 650-252-2401.",  // nextsast:ignore ULTRA-PII-KR-005 — 강의 소개 문구 속 미국 전화번호(+1 650-252-2401)이며 계좌번호가 아님
"36장 서비스 보기 →": "See the two services (slide 36) →",
"11 글로벌 5 vs 한국 6": "11 Global five vs Korean six",
"11 포피 v1.0": "11 Poppy v1.0",
"24 MCP 주소": "24 MCP addresses",
"28 FIU 하네스": "28 The FIU harness",
"29 브라우저 6종": "29 Six browser agents",
"30 여섯 기관 추적": "30 Tracing six institutions",
"31 통계·법령 분석": "31 Statistics and statute analysis",
"32 실습·분석기": "32 Hands-on · analyser",
"33 규정 반례(Z3)": "33 Rule counter-examples (Z3)",
"35 ANA 패키지": "35 The ANA package",
"36 붙임 PDF": "36 Attached PDFs",
"37 정리·퀴즈": "37 Wrap-up · quiz",
"모바일 CSV 체험": "mobile CSV check",
"1분 설치 온보딩": "one-minute setup onboarding",
"구조 도판 3장 — kofiu-harness 도판 03 ↗": "Three plates — plate 03 is this harness ↗",
"포트폴리오 218점 전시장 ↗": "The 218-work gallery ↗",
"이 여섯 층은 도판 한 장으로도 볼 수 있습니다. 포트폴리오 구조도의 도판 03이 kofiu-harness의 계층과, 각 계층이 실제로 통과한 시험 수치를 같은 색 체계(파랑 실행 · 초록 엔진 · 빨강 경계)로 그렸습니다. 나머지 218점은 changgi.archives.ai.kr 전시장에 있습니다.": "These six layers also fit on a single plate. Plate 03 of the portfolio draws the layers of kofiu-harness and the test figures each layer actually passes, in one colour system — blue for execution, green for engines, red for boundaries. The other 218 works sit in the gallery at changgi.archives.ai.kr.",
"구조 도판 3장 보기": "See the three plates",
" / 3 단계 완료": " / 3 steps done",
"\"하네스 구성해줘\"": "\"Set up the harness\"",
"# 1. 마켓플레이스 등록": "# 1. Register the marketplace",
"# 2. 하네스 플러그인 설치": "# 2. Install the harness plugin",
"# 3. 대화로 팀 구성": "# 3. Assemble the team in conversation",
"# 4. 반복 개선": "# 4. Improve iteratively",
"(2026. 9. 16.) · 금융정보분석원 「국가 자금세탁·테러자금조달·확산금융 방지 전략 및 정책 운영방향」(2026. 9.)": "(16 Sep 2026.) · FIU, National Strategy and Policy Direction against Money Laundering, Terrorist Financing and Proliferation Financing (Sep 2026)",
"(SheetJS · 서버 전송 0바이트), 넣기 전에 지우고 답을 받은 뒤 되돌리는": "(SheetJS · zero bytes sent), the masking tool that strips data before you submit and restores it after the answer comes back —",
"(WSL 불필요) · macOS/Linux는": "(no WSL needed) · on macOS and Linux the",
"(WordprocessingML · UTF-8 BOM)에 프롬프트 전문 + 예상 Q&A 21문항 + 망분리 주의 6 + 체크리스트 8 · 한글용 .doc 동시 제공 · 브라우저 로컬 생성 0B": "(WordprocessingML · UTF-8 BOM) with the full prompts, 21 anticipated Q&As, six air-gap cautions and an eight-item checklist · a Hangul .doc is provided too · generated locally, 0 B",
"(start.bat · WSL 불필요) · macOS/Linux(start.sh) — OS별 ZIP, 하네스 4·5, harness-100, 실습 6기관, 가이드 10쪽 · 매뉴얼 8쪽.": "(start.bat · no WSL) · macOS/Linux (start.sh) — a ZIP per OS, harness 4 and 5, harness-100, the six-institution exercise, a 10-page guide and an 8-page manual.",
"(덱 우상단": "(top right of the deck",
"(없으면 Python 폴백)가 뜨고 브라우저가 자동으로 열립니다. 포트는": "(Python fallback if needed) starts and the browser opens automatically. The port is",
")을 열면 현재·다음 장표와 노트 29장·120분 타임키퍼가 함께 움직입니다.": ") and the current and next slide, all 29 notes and a 120-minute timer move together.",
", CTR 약": "and roughly",
", macOS·Linux는": "; on macOS and Linux one",
", 교차검증 20개, 가상 2만 건에서 브라우저·CLI 경보": ", 20 cross-checks and 20,000 synthetic records in which browser and CLI alerts matched",
", 사용 중이면 빈 포트를 스스로 찾습니다.": "; if it is taken, a free port is found automatically.",
", 열 이름이 제각각인 파일을 맞추는": " — and the Python CLI and column mapper that align files with mismatched column names.",
", 한글 파일명은 UTF-8 플래그(0x0800)로 Windows·macOS·Linux에서 그대로 열립니다.": ". Korean filenames carry the UTF-8 flag (0x0800) and open unchanged on Windows, macOS and Linux.",
". 12개 파일 33.7MB에 하네스·법령 DB·실습 데이터·매뉴얼이 들어 있습니다. 3분 시연과 샘플 6종은": ". The 12 files (33.7 MB) hold the harness, statute DB, practice data and manuals. The 3-minute demo and six samples are waiting at",
". 같은 파일에서 브라우저와 CLI가 같은 경보를 냅니다(교차검증 20).": " On the same file the browser and the CLI raise the same alerts (20 cross-checks).",
". 결과가 애매하면 “왜 그렇게 묶었는지 근거를 표로” 되묻고, 마지막 판단은 사람이 합니다(Human Review).": ". When a result is ambiguous it asks back for “a table of evidence for why these were grouped”, and a person makes the final call (human review).",
"/ 3 단계 완료": "/ 3 steps done",
"/harness/#explorer에서 조문을 먼저 확인하고, “아래 조문만 근거로”라고 못 박아 환각을 줄입니다.": "Check the provisions first in /harness/#explorer, then pin the model down with “use only the provisions below” to cut hallucination.",
"0.31초": "0.31 s",
"00-안내.txt · 01-실무-프롬프트-12종.csv · 02-R1-R13-탐지규칙-일람.csv · 03-현업도입-자가진단-안내.doc · 04-1장-요약-핸드아웃.doc — 브라우저 안에서 무압축 ZIP으로 조립 · UTF-8 BOM · 외부 전송 0B": "00 read-me.txt · 01 twelve work prompts.csv · 02 R1–R13 detection rules.csv · 03 adoption self-check.doc · 04 one-page handout.doc — assembled as a stored ZIP in the browser · UTF-8 BOM · 0 B sent",
"01장부터": "From slide 01",
"02 여는 다리 — MBC 뉴스": "02 Opening bridge — MBC News",
"04 리더보드": "04 Leaderboards",
"05 4대 도구": "05 The four tools",
"07 사용 환경": "07 Environments",
"08 로컬 LLM·GPU": "08 Local LLM · GPU",
"09 AI 비서 8종": "09 AI assistants (eight)",
"13 특화·인프라": "13 Specialised tools · infrastructure",
"14 AI 영상": "14 AI video",
"0바이트": "0 bytes",
"0바이트 개인정보 마스킹·비식별화 전처리기": "Zero-byte personal-data masking and de-identification preprocessor",
"0바이트 개인정보 마스킹기": "the zero-byte personal-data masker",
"0바이트 마스킹·역복원": "zero-byte masking and restoration",
"1 프롬프트 = 1 부품, 최대 3바퀴": "One prompt, one part — three rounds at most",
"1,084,143건": "1,084,143 STRs",
"15 테크트리": "15 Tech tree",
"100% 네이티브 PPTX · 다크 섹션 표지 5 + 화이트 본문 36 · 41장 전부 발표자 노트(장 번호·권장 시간·멘트) 내장": "100% native PPTX · five dark section covers plus 32 white body slides · speaker notes on all 37 (slide number, suggested time, talking points)",
"17 소문기 스포트라이트": "17 Loan-note spotlight",
"18 어휘 해제": "18 Unpacking the words",
"120분 · 상시학습 2시간 인정": "120 min · 2 hours of recognised in-service training",
"120분 실강연 큐시트 (A4 9쪽)": "120-minute lecture cue sheet (A4, 9 pages)",
"120분 큐시트 — 준비·클릭 순서·비상 플랜": "120-minute cue sheet — setup, click order, contingency",
"12·21 특강 3단계 체험 코스": "The 21 Dec lecture in three hands-on steps",
"22 연결 5층": "22 Five layers of connection",
"23 추천 라인업": "23 Recommended line-up",
"25 프롬프트 제작": "25 Writing prompts",
"26 AI 팀 하네스": "26 Build an AI team (harness)",
"27 ANA": "27 ANA",
"1870 소문기": "Loan note",
"1870년 소문기": "The 1870 loan note",
"1870년 소문기 — 기록 한 장이 곧 데이터": "The 1870 loan note — one record that is already data",
"1870년 소문기 금융대차 분석 보고서": "Analytical report on the 1870 loan note",
"1870년 소문기 도판": "1870 loan note plate",
"1870년 소문기 원문 탈초·국역과 계약 6대 조건, 오늘의 STR 시사점.": "Transcription and translation of the 1870 loan note, its six contract terms, and what it implies for STRs today.",
"1870년 소문기 한 장. 다큐멘터리 스포트라이트로 네 구절을 비추고, 한자 독음 · 낱말 뜻 · 오늘의 계약서 언어로 1:1 해제합니다.": "One loan note from 1870. A documentary spotlight picks out four passages and unpacks each one-to-one: Sino-Korean reading, word meaning, and the contract language we still use today.",
"1870년 소문기(疎文記)": "The 1870 loan note (疏文記)",
"1870년 차용증서와 오늘의 계좌 이체 내역은 같은 항목을 묻습니다. 누가, 얼마를, 언제, 어떤 조건으로.": "An 1870 loan document and today's bank transfer ask the same questions: who, how much, when, on what terms.",
"1단계": "Step 1",
"1분 54초": "1 min 54 s",
"1쪽 치트시트 →": "One-page cheat sheet →",
"2,059만 건": "20.59m CTRs",
"2005년 1만 3천 건과 비교하면 약 100배. 증가분의 상당 부분을 가상자산이 끌어올렸고, 정부는 가상자산의 자금세탁 위험도를 현금과 같은 ‘높음’으로 평가했습니다.": "Roughly 100× the 13,000 reports of 2005. Crypto drove much of the increase, and the government now rates crypto's money-laundering risk as “high”, level with cash.",
"2021년 199건 → 2025년 62,055건(311.8배). 같은 기간 전체 STR은 884,655건에서 1,333,391건으로 약 1.5배 늘었습니다.": "199 reports in 2021 → 62,055 in 2025 (311.8×). All STRs grew about 1.5× over the same period, from 884,655 to 1,333,391.",
"2025년 전체 STR 접수": "All STRs received in 2025",
"2026 FIU 기록물관리 AI 교육계획서": "2026 FIU records-management AI course plan",
"2026 FIU 기록물관리 AI 교육계획서 (v9)": "2026 FIU records-management AI course plan (v9)",
"2026. 11. 23. 국제세미나 — 고위험 분야에 감독역량을 집중하는 RBA·RBS 고도화. 싱가포르 통화청(MAS)·미즈호은행·신한은행의 운영 사례를 공유했습니다.": "International seminar, 23 Nov 2026 — RBA and RBS upgraded to concentrate supervisory capacity on high-risk sectors. Operating cases from the Monetary Authority of Singapore, Mizuho Bank and Shinhan Bank were shared.",
"2026. 12. 21.(월) 14:00–16:00": "Mon 21 Dec 2026, 14:00–16:00",
"2026. 12. 21.(월) 14:00–16:00 · 온나라 PC 영상회의": "Mon 21 Dec 2026, 14:00–16:00 · Onnara PC video conference",
"2026년 11월 23일, 설립 25주년과 제20회 자금세탁방지의 날을 맞아 FIU는 위험기반접근법(RBA)과 위험기반 감독(RBS) 고도화를 공식화했습니다. 특강 1부의 “왜 지금 AI인가”는 이 여섯 숫자에서 출발합니다.": "On 23 November 2026, marking its 25th anniversary and the 20th Anti-Money Laundering Day, the FIU formalised the upgrading of its risk-based approach (RBA) and risk-based supervision (RBS). Part one of the lecture, “Why AI, why now”, starts from these six numbers.",
"2026년도 FIU 전직원 기록물관리 기본 교육": "2026 FIU all-staff records management foundation course",
"2026년도 금융정보분석원(FIU) 전직원 기록물관리 기본 교육": "2026 Financial Intelligence Unit (FIU) all-staff records management foundation course",
"2027년 AI·추적 예산": "2027 AI and tracing budget",
"231건 1:1 일치": "231 for 231",
"29장 마스터 키노트 실습 · 열 이름과 날짜 형식이 모두 다름": "The 29-slide master keynote exercise · every file uses different column names and date formats",
"29장 마스터 키노트 웹 덱": "29-slide master keynote web deck",
"29장 마스터 키노트 웹 덱 열기": "Open the 29-slide master keynote",
"41장 전부가 도형과 텍스트 상자로 구성되어, 파워포인트에서 문구·표를 그대로 고칠 수 있습니다. 다크 섹션 표지 5장 + 화이트 본문 36장.": "All 41 slides are real shapes and text boxes, so wording and tables can be edited directly in PowerPoint. Five dark section covers plus 32 white body slides.",
"29장 전체를 읽지 않아도 됩니다. 오늘의 줄기는 두 장에 다 있습니다.": "You do not need all 29 slides. Today's thread is in two of them.",
"2단계": "Step 2",
"3단계": "Step 3",
"3단계 코스": "3 steps",
"3분 시연 보기 →": "Watch the 3-minute demo →",
"527/527": "527/527",
"42초": "42 s",
"51초": "51 s",
"60초 핵심 퀴즈": "60-second core quiz",
"63조문": "63 provisions",
"6개 기관 52건": "Six institutions, 52 records",
"6개 기관 분석": "Institutions analysed",
"6개 기관 엑셀 통합→R1~R13 탐지→법령 매칭→STR 공문 초안. 브라우저 무전송 분석기·에이전트 4·스킬 5·공식 PDF 75건.": "Six institutions' spreadsheets joined → R1–R13 detection → statute matching → a draft STR notice. Browser zero-transfer analyser, four agents, five skills, 75 official PDFs.",
"6계층 구조로 보기 ↓": "See the six-layer structure ↓",
"6계층 에이전트 아키텍처 —": "A six-layer agent architecture —",
"6계층 에이전트 아키텍처 — FIU 업무에 옮긴 구조": "A six-layer agent architecture — mapped onto FIU work",
"6종 원클릭 → 52건 · 경보 23건 · 위험도 100": "Six samples in one click → 52 records, 23 alerts, risk score 100",
"75건": "75",
"7대 금융법": "Seven financial laws",
"7대 금융법 63조문": "Seven laws, 63 provisions",
"A4 인쇄 / PDF로 결과 남기기": "Print A4 or keep the result as PDF",
"AI 기반 심사분석 시스템 81억 + 가상자산 분석·추적 솔루션 19억(체이널리시스 등). 정보 제공 2배, 범죄수익 환수 2.2조 → 4조 원을 목표로 합니다.": "KRW 8.1bn for an AI-based analysis system plus KRW 1.9bn for crypto analytics and tracing (Chainalysis and others). Targets: double the intelligence output and lift criminal-proceeds recovery from KRW 2.2tn to 4tn.",
"AI 답변 원클릭 복호화(역복원)": "one-click decryption (restoration) of the AI's answer",
"AI 상황실": "AI command room",
"AI 지형 읽기": "Reading the AI landscape",
"ANA 스탠드얼론 01 실행방법 가이드": "ANA standalone 01: how to run it",
"ANA 스탠드얼론 02 실무 사용법 매뉴얼": "ANA standalone 02: work manual",
"ANA 스탠드얼론 실무 사용법 매뉴얼": "ANA standalone work manual",
"ANA 스탠드얼론 실행방법 가이드": "ANA standalone run guide",
"ANA 스탠드얼론 올인원 실행 패키지": "ANA standalone all-in-one run package",
"ANA 스탠드얼론 올인원 패키지": "ANA standalone all-in-one package",
"ANA 실무 사용법 매뉴얼 1쪽 미리보기": "ANA work manual, page 1 preview",
"ANA 실행방법 가이드 1쪽 미리보기": "ANA run guide, page 1 preview",
"ANA 압축 해제 →": "Unzip ANA →",
"ANA 패키지 받기": "Get the ANA package",
"API · 플러그인 · 커넥터 · 스킬 · MCP 다섯 층을 비유로 구분하고, 추천 스택과 프롬프트 한 줄로 직접 만드는 법을 거쳐 하네스 팀 구성, ANA(앱을 고치는 에이전트), 에이전트에 브라우저를 붙이는 6가지 방법, 다중 은행 추적, 그리고 카카오뱅크가 고객을 지키는 서비스와 우리가 만든 음성 자금세탁방지 상담 데스크 — AI가 먼저 멈추고 사람이 마지막에 판단하는 두 서비스까지 갑니다.": "Tell apart the five layers — API, plugin, connector, skill, MCP — with plain analogies, then build with a recommended stack and a single prompt line, and go on to assembling a harness team, ANA (an agent that repairs apps), six ways to give an agent a browser, multi-bank tracing, and two services — KakaoBank protecting its customers and our own voice AML desk protecting the officer (the AI stops first, the person decides last).",
"CSV는 Excel에서 바로 열리고, .doc는 Word·한글에서 [파일 → 불러오기]로 엽니다.": "The CSVs open straight in Excel; the .doc files open in Word or Hangul through [File → Import].",
"Claude × Blender 3D 제작": "Claude × Blender 3D work",
"Claude × Blender — 라이브·헤드리스 3D 제작": "Claude × Blender — live and headless 3D work",
"Claude × Blender — 라이브·헤드리스 3D 제작 부록": "Claude × Blender — live and headless 3D appendix",
"Claude·Gemini에 공문·법령을 통째로 넣고, 조문 단위로 인용을 받습니다.": "Feed the whole notice or statute to Claude or Gemini and ask for citations at the article level.",
"Claude×Blender": "Claude×Blender",
"Core · LLM + 에이전트 팀": "Core · LLM + agent team",
"Deployment · 배포": "Deployment · shipping",
"EBN 뉴스센터": "EBN News Centre",
"FIU 2026": "FIU 2026",
"Slide 01 / 29 · 클린 모던 라이트 테마": "Slide 01 / 29 · clean modern light theme",
"FIU 25 — 인쇄된 활자는 그대로 서 있고, 앞에 선 사람만 3초 동안 숨을 쉽니다 · 16:9 무음 루프": "FIU 25 — the printed letters stay exactly where they are; only the person standing in front of them breathes, for three silent seconds · 16:9 silent loop",
"FIU 2026 지표": "FIU 2026 stats",
"FIU 6계층 에이전트 아키텍처": "FIU six-layer agent architecture",
"FIU 설립 25주년 인트로 영상 (42초 · 오프닝)": "FIU 25th-anniversary intro film (42 s · opening)",
"FIU 실무 하네스": "FIU work harness",
"FIU 실무 하네스 패키지": "FIU work harness package",
"FIU 업무에 옮긴 구조": "mapped onto FIU work",
"FIU 전체 80명 가운데 심사분석 43명(호주 600·독일 700·프랑스 220명). 1건을 분석해 법집행기관에 넘기기까지 평균 5개월 — 신속한 동결의 골든타임을 놓친다는 지적이 나옵니다.": "Of the FIU's 80 staff, 43 work in analysis (Australia has 600, Germany 700, France 220). Taking one case from analysis to law enforcement averages five months — critics say the golden window for freezing assets is being missed.",
"FIU 하네스 — 6개 기관이 0.31초에 한 줄로": "FIU harness — six institutions in one line in 0.31 s",
"GitHub Pages 100MB 이내": "Under GitHub Pages' 100 MB limit",
"GitHub 저장소 ↗": "GitHub repository ↗",
"LLM 경계 · 규모 스펙트럼 · 도메인 루프 · 세션 분리 · 도구/컨텍스트 · 망분리 · Freehand": "LLM boundaries · scale spectrum · domain loop · session separation · tools and context · air gap · freehand",
"LLM·RAG·MCP·가드레일을 이야기할 때 쓰는 여섯 층을, 이 하네스가 실제로 도는 구성으로 옮겼습니다. 위에서 아래로 흐르는 것은": "The six layers people mean when they talk about LLMs, RAG, MCP and guardrails are translated here into how this harness actually runs. What flows from top to bottom is",
"LLM·RAG·MCP·가드레일을 이야기할 때 쓰는 여섯 층을, 이 하네스가 실제로 도는 구성으로 옮겼습니다. 위에서 아래로 흐르는 것은 부서 엑셀 한 장이고, 아래 세 층은 그 파일이 근거 있는 STR 초안이 되도록 받치는 자리입니다.": "The six layers people mean when they talk about LLMs, RAG, MCP and guardrails are translated here into how this harness actually runs. What flows from top to bottom is <b>one departmental spreadsheet</b>, and the three layers below support that file until it becomes a grounded STR draft.",
"LMSYS Arena · Artificial Analysis · SWE-bench로 성능을 읽고, Claude · ChatGPT · Gemini · Manus를 역할별로 배치합니다.": "Read performance through LMSYS Arena, Artificial Analysis and SWE-bench, then assign Claude, ChatGPT, Gemini and Manus by role.",
"Node 18+ · tmux 3.0+ · Claude Code · Python 3.10+ · 한글 로케일 자동": "Node 18+ · tmux 3.0+ · Claude Code · Python 3.10+ · Korean locale handled automatically",
"PDF · 10쪽 · 실행": "PDF · 10 pages · running it",
"PDF · 2쪽 · 공문": "PDF · 2 pages · official notice",
"PDF · 2쪽 · 사례": "PDF · 2 pages · case study",
"PDF · 8쪽 · Q&A": "PDF · 8 pages · Q&A",
"PDF · 8쪽 · 실무": "PDF · 8 pages · in practice",
"PDF 열기": "Open PDF",
"PDF 열기 →": "Open PDF →",
"PII 마스킹": "PII masking",
"PPTX 내려받기": "Download the PPTX",
"Playwright CLI · agent-browser · BrowserSkill · ego lite · Aside · Browser Use — 컴퓨터 유즈와 브라우저 유즈의 차이, 두 축 비교표, 보안 체크리스트.": "Playwright CLI, agent-browser, BrowserSkill, ego lite, Aside and Browser Use — the difference between computer use and browser use, a comparison on two axes, and a security checklist.",
"Python CLI·컬럼 매퍼": "Python CLI · column mapper",
"R1~R13 탐지규칙": "R1–R13 detection rules",
"S18 소문기 열기": "Open S18, the loan note",
"S28 하네스 열기": "Open S28, the harness",
"STEP 1 · 1분": "STEP 1 · 1 minute",
"STEP 2 · 3분": "STEP 2 · 3 minutes",
"STEP 3 · 5분": "STEP 3 · 5 minutes",
"STR 심사요지서(시행령 제7조 ①~⑥) · 자금흐름 요약 · 타 기관 거래 비교 · 법령 조문 비교 · 제재공시 요약 · 공문 요약 · 열 매핑 · R1~R13 검증 · 수치 검산 · 고문서 탈초·국역 · 기록물 기술 · 비식별화 감수 — 마스킹한 가명 데이터 전용": "STR review memo (Enforcement Decree article 7, items ①–⑥) · fund-flow summary · cross-institution comparison · provision comparison · sanction-summary · notice summary · column mapping · R1–R13 validation · figure re-checking · old-document transcription and translation · archival description · de-identification review — for masked, pseudonymised data only",
"STR 초안 마크다운": "STR draft in Markdown",
"Safety & Eval · 가드레일": "Safety & Eval · guardrails",
"Slide 01 / 24 · 클린 모던 라이트 테마": "Slide 01 / 24 · clean modern light theme",
"TOOL FINDER · 1분": "TOOL FINDER · 1 minute",
"User Goal · 업무 목표": "User Goal · business objective",
"Windows ZIP 받기 ↗": "Get the Windows ZIP ↗",
"Windows · macOS · Linux": "Windows · macOS · Linux",
"Windows 네이티브": "Windows native",
"Windows 네이티브 — WSL 불필요": "Windows native — no WSL needed",
"Windows는": "on Windows",
"Windows는 start.bat 더블클릭(WSL 불필요), macOS/Linux는 bash start.sh — 압축 해제부터 첫 로그인까지.": "On Windows, double-click start.bat (no WSL); on macOS and Linux, bash start.sh — from unzipping to first sign-in.",
"WordprocessingML": "WordprocessingML",
"kofiu-regulations로 조문을 인용하고 aml-report-writer 형식(시행령 제7조 ①~⑥)으로 초안을 받은 뒤, 보고책임자 검토를 거칩니다.": "Cite provisions with kofiu-regulations, have aml-report-writer draft in its formal shape (Enforcement Decree article 7, items ①–⑥), then pass it to the reporting officer for review.",
"macOS·Linux ZIP 받기 ↗": "Get the macOS · Linux ZIP ↗",
"macOS·Linux — tmux 미러링": "macOS · Linux — tmux mirroring",
"parts.json — 숫자로 먼저 검토": "parts.json — review the numbers first",
"start.bat 더블클릭": "double-click start.bat",
"start.sh 한 줄, WSL은": "start.sh line; on WSL,",
"str-analyst (R1~R13 탐지) · kofiu-legal-advisor (법령 조문 인용) · cdd-sanction-checker (고객확인·CTR/CDD 점검) · aml-report-writer (시행령 제7조 6항목 공문 초안) 네 역할이 나눠 맡습니다. 읽고 설명하는 일은 모델에, 숫자·조문·임계값은 코드에 고정했습니다.": "str-analyst (R1–R13 detection) · kofiu-legal-advisor (citing statutory provisions) · cdd-sanction-checker (KYC and CTR/CDD checks) · aml-report-writer (draft notices covering the six items of Enforcement Decree article 7) — four roles share the work. Reading and explaining go to the model; numbers, provisions and thresholds are fixed in code.",
"v1.3.0 · 최종 갱신 2026. 12. 11. · 출처 — 금융정보분석원 공개자료 75건 · 금융위원회 보도자료(2026. 11. 23.) · 국가법령정보센터 · 슬라이드 수치는 2026.12 공개값 참고치": "v1.3.0 · last updated 11 Dec 2026 · sources — 75 public FIU documents · Financial Services Commission press release (23 Nov 2026) · Korean Law Information Centre · slide figures are reference values public as of December 2026 · sources — 75 public FIU documents · Financial Services Commission press release (23 Nov 2026) · Korean Law Information Centre · slide figures are reference values public as of December 2026",
"visual-harness-guide 스킬·스크립트 ZIP": "visual-harness-guide skill and script ZIP",
"© 2026 송창기": "© 2026 Changgi Song",
"· PowerShell 5.1 대응 · AI 대화는": "· works with PowerShell 5.1 · AI conversation runs on",
"· 국가기록원 기록관리교육센터 ·": "· National Archives of Korea, Records Management Training Centre ·",
"· 서버 전송 0바이트": "· zero bytes sent to a server",
"‘샘플 6종 바로 분석’": "‘Analyse the six samples now’",
"※ 진행 표시는 이 브라우저에만 저장됩니다(서버 전송 없음). 같은 자리에서 다시 열면 이어서 볼 수 있습니다. 발표 중에는 STEP 2의": "※ Your progress is stored only in this browser (nothing is sent). Reopen it on the same machine and you carry on where you left off. During the talk, use STEP 2's",
"←/→ 이동, N 발표자 노트, F 전체화면. 설치 없이 브라우저에서 바로 발표할 수 있습니다. 보조 모니터에서는": "←/→ to move, N for speaker notes, F for full screen. Present straight from the browser with nothing installed. On a second monitor, open the",
"→ A4 한 부의": "→ into one A4",
"통합 패키지 .zip 받기": "Download the bundle .zip",
"특강·하네스 통합 패키지 (.zip)": "Lecture and harness bundle (.zip)",
"특강·하네스 통합 패키지 (.zip) — 5개 파일 한 번에": "Lecture and harness bundle (.zip) — five files at once",
"「이 엑셀, 어디가 수상한가」 — 6개 기관 거래를 한 줄로": "“Where does this spreadsheet look wrong?” — six institutions' transactions in one line",
"가상자산 STR 62,055건 · 312배 · 누적 1,333,391건 · 43명 · 평균 5개월 · 2027년 100억 원 · 2028 FATF RBA — 끊이지 않는 시네마 B-roll 위에 Pillow로 그린 결정적 숫자(오탈자 0건) · 한국어 낭독·BGM 덕킹 · 제작 키트 tools/cinema-kinetic-harness": "62,055 crypto STRs · 312× · 1,333,391 cumulative · 43 analysts · five months on average · KRW 10bn in 2027 · FATF RBA 2028 — decisive figures drawn with Pillow over unbroken cinema B-roll (zero typos) · Korean voice-over with BGM ducking · production kit in tools/cinema-kinetic-harness",
"가상자산 의심거래보고(STR) 폭증": "Crypto suspicious transaction reports (STRs) surge",
"강사": "Instructor",
"강사 송창기 · 국가기록원 기록관리교육센터": "Instructor Changgi Song · National Archives of Korea, Records Management Training Centre",
"강의 뒤에 혼자 복습할 수 있게 그림과 실행 파일을 챙겨 갑니다.": "Take the diagrams and the runnable files with you so you can review alone afterwards.",
"강의 자료": "Lecture materials",
"강의 자료 바로가기": "Lecture shortcuts",
"같은 분석기가 로컬에서도 그대로": "the same analyser runs locally, unchanged",
"같은 숫자와 7개 법령 조문 63개가 탐지 규칙의 근거입니다.": "together with 63 provisions from seven statutes, are the evidence behind the detection rules.",
"개인정보·망분리": "Personal data · air-gapped",
"건": "reports",
"검색 결과": "Search results",
"검증": "Verify",
"경보 23건 · 위험도 100": "23 alerts · risk score 100",
"고문서 한 장으로 보는 조선시대 금융대차": "Joseon-era lending seen through a single old document",
"고지도": "Old map",
"고지도 → 빛의 궤적 → 광화문의 밤 → 정부서울청사 → AI 분석 상황실 → 타이틀 · 720p 13.6MB 가벼운본 + 원본 29.2MB · 한국어 내레이션": "Old map → path of light → Gwanghwamun at night → Government Complex → AI analysis room → title · 720p 13.6 MB light copy plus a 29.2 MB original · Korean narration",
"고지도 위로 흐르는 빛에서 시작해 광화문의 밤, 정부서울청사, AI 분석 상황실을 지나 타이틀까지. 중복 타이틀 구간을 덜어내고 단일 성우로 다시 녹음한 최종본입니다. 12·21 특강은 이 영상으로 문을 열고, 아래 구간을 누르면 그 장면부터 재생됩니다.": "It opens with light sweeping across an old map, then moves through Gwanghwamun at night, the Government Complex in Seoul and the AI analysis room, and closes on the title. The duplicate title sequence was cut and the narration re-recorded with a single voice. The 21 December lecture opens with this film; press any chapter below to start from that scene.",
"공개 자료라도 개인정보가 섞여 있으면 지운 뒤 넣습니다.": "Even public material is masked before submission if it contains personal data.",
"공개·일반": "Public · general",
"공개·일반 등급은 클라우드 AI를 그대로 써도 됩니다. 긴 공문·법령은 통째로 읽히고 조문을 인용하게 하는 쪽이 빠릅니다. 설치 없이 브라우저 페이지만으로 오늘 바로 시작할 수 있습니다.": "For public material you can use a cloud AI as it is. Long notices and statutes are quicker to feed whole and ask for article-level citations. You can start today in a browser tab, with nothing installed.",
"공문 주제·일시·세부 내용 1:1 매칭 · 2026-12-03 최신본": "Matches the official notice's subject, date and details one-to-one · latest version, 3 Dec 2026",
"공문·법령·보고서": "Notices · statutes · reports",
"공문·법령·보고서 · 공개·일반 → Claude · Gemini (긴 문맥)": "Notices, statutes, reports · public → Claude · Gemini (long context)",
"공식 PDF": "Official PDFs",
"공식 PDF 분석": "Official PDFs analysed",
"공식 자료 75건과 법령 DB — 지어내지 않을 재료": "75 official documents and a statute DB — material it cannot invent",
"공직 실무자를 위한 생성형 AI 기초 활용법과 금융·기록 분석 쉽게 따라하기. 도구 소개에서 멈추지 않고, 29장 안에 오늘 바로 쓰는 절차까지 담았습니다.": "A hands-on grounding in generative AI for public-sector practitioners, plus an easy walk through financial and records analysis. It does not stop at introducing tools: all twenty-nine slides carry the steps you can use this afternoon.",
"광화문의 밤": "Gwanghwamun at night",
"교육계획서 1쪽 미리보기": "Course plan, page 1 preview",
"교육계획서 2쪽 · 소문기 분석 2쪽 · ANA 실행 가이드 10쪽 · 실무 매뉴얼 8쪽 — 1쪽 미리보기와 바로 열리는 PDF.": "Two-page course plan, two-page loan-note analysis, ten-page ANA run guide and eight-page work manual — a one-page preview and the PDF opening right here.",
"교육계획서 PDF ↓": "Course plan PDF ↓",
"교육계획서 PDF ↗": "Course plan PDF ↗",
"교육계획서 · 전체 강의안 · 슬라이드 이미지 · 실습 파일. 모두 이 페이지에서 바로 내려받습니다.": "Course plan, full deck, slide images and practice files — all downloadable from this page.",
"국가기록원 기록관리교육센터 · 인공지능 담당": "National Archives of Korea, Records Management Training Centre · AI lead",
"저서·창작": "Books · carols",
"11종 17권 · AI 캐럴 12곡": "11 titles, 17 volumes · 12 AI carols",
"부크크 국문 5권 · Amazon KDP 영문 6권 · AiM 차트 크리스마스 음악 공모전 공개 출품": "Five Korean titles at Bookkku, six English on Amazon KDP · 12 carols entered in the AiM Chart Christmas music competition",
"국민·신한·농협·신협·가상자산거래소·핀테크 샘플 6종, 열 매핑표, 4단계 가이드, 복사해서 쓰는 프롬프트.": "Six samples — KB, Shinhan, NongHyup, a credit union, a crypto exchange and a fintech — with a column-mapping table, a four-step guide and prompts you can copy.",
"국민·신한·농협·신협의 열 이름과 날짜 형식이 전부 다릅니다. 통일하고 나면 돈의 이동이 한 줄로 보입니다.": "KB, Shinhan, NongHyup and the credit union all use different column names and date formats. Once they are aligned, the movement of money reads as a single line.",
"근거 고정": "Pin the evidence",
"근거 조회": "Look up evidence",
"금융위원회 보도자료": "Financial Services Commission press release",
"금융정보분석원 · 전직원 특강": "Financial Intelligence Unit · All-staff lecture",
"금융정보분석원 설립 25주년 인트로 영상 — 42초": "FIU 25th-anniversary intro film — 42 s",
"금융정보분석원(FIU)의 현재": "where the Financial Intelligence Unit stands",
"기록에서 금융으로": "From records to finance",
"기록을 읽는 훈련은 데이터를 읽는 훈련": "Learning to read records is learning to read data",
"기록이 데이터가 된 42초": "and the 42 seconds that turned records into data",
"기획·심사분석·제도운영·보안 담당이 물을 15문항 — 15초 결론, 60초 근거로.": "The twelve questions planning, analysis, policy and security colleagues will ask, answered with statutes and measured figures.",
"긴급 자금 50냥, 연리 3푼 5리, 1년 만기. 증인과 필집의 연서로 위변조를 막았습니다.": "Fifty nyang for an emergency, 3.5 per cent a month, one-year term. Witnesses and the scribe signed together to prevent forgery.",
"까지 한 번에": "with your team, name and auto-scored result arrives in one step",
"내 PC에서도 돌려 봅니다": "and run it on your own PC",
"내려받기": "Download",
"내려받기 →": "Download →",
"내부 보고·심사자료": "Internal reports, review papers",
"네이티브 PPTX": "Native PPTX",
"년": "years",
"노코드 웹": "No-code web",
"다른 기관에서 10분 만에 쓰기 (EXTENDING_FOR_YOUR_AGENCY)": "Adapting it for another agency in ten minutes (EXTENDING_FOR_YOUR_AGENCY)",
"다섯 개를 한 번에 받습니다": "five files in one go",
"다섯 모듈, 서른한 장": "Five modules, thirty-one slides",
"다중 기관 샘플 거래내역 6종 (국민·신한·농협·신협·VASP·핀테크)": "Six multi-institution sample transaction files (KB, Shinhan, NongHyup, credit union, VASP, fintech)",
"단계마다 .py 저장 · .blend 수동 수정 금지 · 매 빌드 렌더 검수. 같은 결과를 다시 만들어야 할 때.": "Save a .py at every step, never hand-edit the .blend, inspect the render on every build. The way to reproduce the same result again.",
"단일 성우 전체 재녹음": "Re-recorded end to end with one narrator",
"답변집 열기": "Open the answer book",
"대비": "Prepare",
"더블클릭": "double-click",
"데이터 보안 등급": "Data security level",
"도구": "Tool",
"도구 추천": "Tools",
"도구 호출": "Call tools",
"도구는 매달 바뀌고, 절차는 남는다.": "Tools change every month; procedure remains.",
"도해": "Diagrams",
"도해는 저장하고,": "Save the diagrams,",
"동일": "same",
"드라이브에서 받기 ↗": "Get it from Drive ↗",
"라이브 방식 보기 →": "See the live method →",
"라이브·헤드리스 2방식 · 숫자 5원칙 · 감독·꾼 역할 분담 · 처방전 4 · 부품 프롬프트 조립기 · 최종 검수 8항목.": "Live and headless methods, five numerical rules, director–worker split, four prescriptions, a part-prompt builder and an eight-point final check.",
"라이브·헤드리스 2방식 · 숫자 5원칙 · 감독·일꾼 역할 분담 · 처방전 4 · 부품 프롬프트 조립기 · 최종 검수 8항목.": "Live and headless methods, five numerical rules, director–worker split, four prescriptions, a part-prompt builder and an eight-point final check.",
"를 마치면 소속·성명과 자동 채점 결과가 담긴": ", and a",
"리포트": "Report",
"마스킹": "Masking",
"마스킹기 열기": "Open the masker",
"망분리 0바이트 증명 · 오탐/미탐과 책임 · 시행령 제7조 초안 범위 · 대용량 · 타 부서 엑셀 매핑 · 모델 교체 — 근거 법령과 실측 수치": "Proving zero bytes on an air gap · false positives, misses and responsibility · the scope of an article 7 draft · large files · mapping another team's spreadsheet · swapping models — with the statutes and measured figures",
"망분리 · 0바이트": "Air-gapped · zero bytes",
"망분리에서도 돌고, 모든 변경은 승인과 로그로": "Runs even on an air-gapped network, and every change is approved and logged",
"매핑": "Mapping",
"먼저 봅니다": "come first",
"명": "staff",
"명령어 복사": "Copy commands",
"모듈 구성": "Modules",
"모바일 메뉴": "Mobile menu",
"무압축(store) · CRC-32 · UTF-8 BOM(01~04) · 외부 전송 0B": "Stored (no compression) · CRC-32 · UTF-8 BOM (files 01–04) · 0 B sent",
"무전송 분석기": "Zero-transfer analyser",
"무전송 분석기 · 탐색기 · 실무 프롬프트 10선 — 8쪽": "Zero-transfer analyser · explorer · ten work prompts — 8 pages",
"무전송 분석기·법령 탐색기 사용법과 바로 붙여 넣는 실무 프롬프트 10선.": "How to use the zero-transfer analyser and statute explorer, plus ten work prompts to paste straight in.",
"무전송 분석기로": "Run the zero-transfer analyser",
"무전송 엑셀 분석기": "zero-transfer spreadsheet analyser",
"문서 · 저장소": "Documents · repository",
"문서와 저장소": "Documents and repository",
"문의": "Contact",
"물건부터 구분 — 코드 vs 생성기": "Classify the thing first — code or generator",
"민감도": "Sensitivity",
"바로 쓰는 열네 가지": "Fourteen things you can use today",
"바로가기": "Shortcuts",
"발표자 콘솔": "Presenter console",
"발표자 콘솔 — 보조 모니터용(덱과 동기화)": "Presenter console — for a second monitor (synced to the deck)",
"발표장은 웹 덱, 배포는 PPTX, 사전 학습은 교육계획서, 실습은 하네스 명령 한 줄 — 도구 비교는 브라우저 6종 페이지에서.": "The room gets the web deck, distribution gets the PPTX, pre-reading gets the course plan, hands-on gets one harness command — and tool comparisons live on the six-browser page.",
"방식": "Format",
"배": "×",
"배포": "Handout",
"배포 12개 파일 33.7MB": "Ship 12 files, 33.7 MB",
"배포용 · 다크 섹션 표지 5장을 뺀 본문 26쪽만": "For distribution · the 26 body pages only, without the five dark covers",
"법령 DB 근거 인용": "Statute DB citations",
"법령 탐색기 →": "Statute explorer →",
"법정 상한": "Legal ceiling",
"보기를 누르면 그 자리에서 정오답·해설·관련 페이지 링크. 5항목 체크로 내일 아침 1~2분 액션 요약이 만들어집니다 — 외부 요청 0건.": "Pick an answer and the verdict, explanation and a link to the relevant page appear in place. Tick five boxes and you get a one-to-two-minute action summary for tomorrow morning — zero external requests.",
"보도자료·공개 통계": "Press releases, open statistics",
"부록 열기": "Open the appendix",
"부록 열기 →": "Open the appendix →",
"부록 페이지 열기 — 5원칙·템플릿": "Open the appendix — five rules and templates",
"부서 엑셀 한 장": "one departmental spreadsheet",
"부서·난이도로 12종을 걸러": "Filter the twelve by team and difficulty, then",
"부품 프롬프트 조립기": "Part-prompt builder",
"분 · 상시학습 2시간": "min · 2 h in-service credit",
"분할·이동": "Split & move",
"붙임 PDF 4종": "Four annex PDFs",
"브라우저 · 데스크톱 · 터미널은 성능이 아니라 권한이 다릅니다. 망분리 환경을 위한 로컬 LLM(Ollama · LM Studio · vLLM)과 클라우드 GPU 임대, 온프레미스 Mac Studio 1대·N대 연결 가이드(ANA 결합·구독형 비교), 상시가동형 에이전트 8종, 글로벌 5 vs 한국 6(카카오 「하츠」 29일 시범 서비스), 그리고 에이전트가 기업의 문을 여는 표준 포피(Poppy) v1.0까지 봅니다.": "Browser, desktop and terminal differ in permissions, not performance. Local LLMs for air-gapped networks (Ollama, LM Studio, vLLM) and rented cloud GPUs, an on-premise Mac Studio guide for one unit or N joined together (with ANA and a subscription comparison), an always-on rundown of eight assistants, the agent race — global five vs Korean six, with Kakao's Hearts opening its closed beta on the 29th — and Poppy v1.0, the standard that lets agents knock on an enterprise's door.",
"브라우저 도구": "Browsers",
"브라우저 안에서만 읽는": "Reads only inside the browser: the",
"브라우저 안에서만 읽는 무전송 엑셀 분석기(SheetJS · 서버 전송 0바이트), 넣기 전에 지우고 답을 받은 뒤 되돌리는 0바이트 개인정보 마스킹기, 열 이름이 제각각인 파일을 맞추는 Python CLI·컬럼 매퍼. 같은 파일에서 브라우저와 CLI가 같은 경보를 냅니다(교차검증 20).": "The <b>zero-transfer spreadsheet analyser</b> that reads only inside the browser (SheetJS · zero bytes sent), the <b>zero-byte personal-data masker</b> that strips data before you submit and restores it when the answer returns, and the <b>Python CLI and column mapper</b> that align files with mismatched column names. On the same file, browser and CLI raise the same alerts (20 cross-checks).",
"블렌더 창을 열어 두고 클로드가 씬·오브젝트·렌더를 직접 다룹니다. 형태를 탐색할 때 빠릅니다.": "Leave Blender open and let Claude drive scenes, objects and renders directly. Fast when you are exploring shapes.",
"블록체인투데이": "Blockchain Today",
"비교 가이드 열기 →": "Open the comparison →",
"빌더 열기": "Open the builder",
"빛의 궤적": "Path of light",
"사내 비공개": "Internal, non-public",
"사례 보기 →": "See the case →",
"사례 자료": "Case material",
"산출물": "Output",
"삼국지 V 「화룡진군」 102 BPM 다운비트에 맞춰 넘어가는 14개 개조식 카드 — 일시 · 120분 구성 · 52→23 · 0B · 회귀 검사 · 12.21 · 자막 .srt 16큐 동봉 · Pillow 결정적 타이포(잘림·겸침 0) · loudnorm −16 LUFS": "Fourteen bullet cards turning on a 102 BPM downbeat from Romance of the Three Kingdoms V — date · 120-minute structure · 52→23 · 0 B · regression checks · 12.21 · 16-cue .srt subtitles · decisive Pillow typography (no clipping or overlap) · loudnorm −16 LUFS",
"상황별 도구 선택표 · 공직자 프롬프트 4선 · 망분리 3원칙 · 바로가기 7종 — 인쇄해 모니터 옆에": "Tool-by-situation table · four prompts for public servants · three air-gap rules · seven shortcuts — print it and keep it beside the monitor",
"샘플": "Samples",
"샘플 6종 바로 분석": "Analyse the six samples now",
"생성형 인공지능(AI)": "Generative AI",
"FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화": "FIU-Tailored Generative AI Competency Enhancement",
"FIU 맞춤형 생성형 인공지능(AI)": "FIU-tailored generative AI",
"생성형 인공지능(AI) 에이전트(Claude, ChatGPT, Gemini) 및 최신 AI 비서(에이전틱) 도구 소개": "Generative AI agents (Claude, ChatGPT, Gemini) and the latest agentic AI assistant tools",
"AI 하네스 기반 FIU 데이터* 분석기 제작 및 활용 시연 등": "Building and demonstrating an AI-harness-based FIU data* analyser",
"* FIU 홈페이지 게시 제재 공시, 법령, 자금세탁방지 연차보고서 정보 활용": "* Based on information published on the FIU website: sanctions disclosures, statutes and the annual anti-money-laundering report",
"생성형AI 활용 역량 강화 — 전체 강의안 (29장)": "Building capability with generative AI — full deck (29 slides)",
"서버 전송": "Sent to server",
"선택: 공개·일반 × 공문·법령·보고서 × 노코드 웹 · 근거: FAQ Q3·Q5·Q8": "Selection: public · notices/statutes/reports · no-code web — basis: FAQ Q3, Q5, Q8",
"선택값은 이 브라우저에 저장하지도, 어디로 보내지도 않습니다. 등급 판단이 애매하면": "Your selections are neither stored nor sent anywhere. If the classification is unclear, start from the three-way test in",
"설립 25주년 · 제20회 자금세탁방지의 날": "25th anniversary · 20th Anti-Money Laundering Day",
"설립 25주년 인트로": "25th anniversary intro",
"설립 25주년 인트로 · 42초 · 1280×720 · H.264/AAC · 음악과 한국어 내레이션": "25th anniversary intro · 42 s · 1280×720 · H.264/AAC · music with Korean narration",
"설립 25주년 인트로(42초) · 숫자로 보는 FIU 시네마 키네틱(51초) · 화룡진군 개조식 브리핑(1분 54초). 탭으로 바꾸고 구간 버튼으로 그 장면부터 재생하며, 화룡진군은 자막 .srt도 함께 받습니다.": "The 25th-anniversary intro (42 s), FIU in numbers as cinema kinetic type (51 s) and the Hwaryongjin-gun bullet briefing (1 min 54 s). Switch tabs, jump into a scene with the chapter buttons, and download the Hwaryongjin-gun subtitles as .srt.",
"설립 25주년,": "Twenty-five years,",
"설치 없이 브라우저로": "In a browser, nothing installed",
"설치·스크립트 허용": "Install and scripts permitted",
"설치도 로그인도 필요 없습니다. 1분 → 3분 → 5분, 순서대로만 따라오세요. 발표장 화면과 같은 순서라 강의 중에 그대로 같이 눌러 보면 됩니다.": "No install, no sign-in. One minute, then three, then five — just follow along in order. It runs in the same order as the room screen, so you can press the same buttons during the lecture.",
"성능 지표를 읽는 법에서 시작해, 여러 은행 엑셀을 하나로 묶어 자금의 생애주기를 따라가는 실습까지. 각 장 번호를 누르면 웹 덱의 해당 슬라이드로 바로 갑니다.": "From reading benchmark scores to an exercise that joins several banks' spreadsheets and follows money through its lifecycle. Press a slide number to jump straight to it in the web deck.",
"세 가지만 고르면 오늘 바로 쓸 조합과 주의사항이 나옵니다. 판단 기준은 데이터 등급이고, 계산은 이 브라우저 안에서만 합니다 — 서버 요청 0건.": "Pick three things and get a combination you can use today, with the caveats. The test is data classification, and the calculation runs only in this browser — zero server requests.",
"소문기 분석 보고서 1쪽 미리보기": "Loan-note analysis report, page 1 preview",
"소문기 사례": "1870 loan note",
"송창기": "Changgi Song",
"수강생 1쪽 실무 치트시트 (A4 1장)": "One-page attendee cheat sheet (A4)",
"수강생 1쪽 치트시트 — 도구 선택·프롬프트 4선·보안 3원칙": "One-page attendee cheat sheet — tool choice, four prompts, three security rules",
"수치·인용은 원문과 다시 대조합니다 — 그럴듯한 오답(환각)은 검수로만 걸립니다.": "Check figures and quotations against the source again — plausible-sounding errors are caught only by review.",
"숫자 5원칙": "Five numerical rules",
"숫자로 보는 25주년 —": "Twenty-five years in numbers —",
"숫자로 보는 25주년 — 금융정보분석원(FIU)의 현재": "Twenty-five years in numbers — where the Financial Intelligence Unit stands",
"숫자로 보는 FIU": "FIU in numbers",
"숫자로 보는 FIU 25주년 — 시네마 키네틱 영상 (51초 · 1부 도입)": "FIU's 25 years in numbers — cinema kinetic film (51 s · opens part one)",
"스킬 5종 →": "Five skills →",
"스킬·스크립트 ZIP 받기": "Get the skill and script ZIP",
"슬라이드 (전체 강의안)": "Slides (full deck)",
"슬라이드 이미지 29장 (1920×1080)": "29 slide images (1920×1080)",
"승인 · 로그": "Approval · logs",
"시각 가이드 그림 02~04의 ‘PNG 저장 ×2’": "‘Save PNG ×2’ on figures 02–04 of the visual guide",
"시각 가이드 열기": "Open the visual guide",
"시각적 아키텍처 가이드 →": "Visual architecture guide →",
"시네마 키네틱 영상 구간 이동": "Cinema kinetic film chapters",
"실무 프롬프트": "Work prompts",
"실무 프롬프트 12종 →": "Twelve work prompts →",
"실무 프롬프트 빌더 — 12종 (4분류 · 변수 치환 · 원클릭 복사)": "Work prompt builder — twelve (four groups, variable substitution, one-click copy)",
"실무 프롬프트 워크북 & Q&A 모범답안집 (.doc)": "Work prompt workbook & model Q&A (.doc)",
"실습": "Hands-on",
"실습 · 분석기": "Hands-on · analyser",
"실습 · 하네스 · 퀴즈": "Hands-on · harness · quiz",
"실습 가이드": "Practice guide",
"실습 가이드 →": "Practice guide →",
"실습과": "Finish the exercises and the",
"실습과 60초 핵심 퀴즈 를 마치면 소속·성명과 자동 채점 결과가 담긴 이수 확인서(.doc) 까지 한 번에": "Finish the exercises and the <a href=\"#practice\">60-second core quiz</a>, and a <a href=\"#practice\">certificate of completion (.doc)</a> with your team, name and auto-scored result arrives in one step",
"실시간 비대면 교육": "Live remote training",
"실전": "In practice",
"실전 5문항 퀴즈 & 내 업무 체크리스트": "Five-question quiz & my work checklist",
"실행": "Running it",
"실행 가이드 PDF": "Run guide PDF",
"실행형 스킬": "Executable skills",
"심사분석 인력 · 평균 5개월": "Analysis staff · 5 months on average",
"압축을 풀고": "Unzip and",
"압축을 풀고 Windows는": "Unzip, and on Windows",
"압축을 풀고 Windows는 start.bat 더블클릭, macOS·Linux는 start.sh 한 줄, WSL은 start-wsl.ps1. 12개 파일 33.7MB에 하네스·법령 DB·실습 데이터·매뉴얼이 들어 있습니다. 3분 시연과 샘플 6종은 kofiu.archives.ai.kr/harness에서 바로.": "Unzip, and on Windows double-click start.bat; on macOS and Linux one start.sh line; on WSL, start-wsl.ps1. The 12 files (33.7 MB) hold the harness, statute DB, practice data and manuals. The 3-minute demo and six samples are waiting at kofiu.archives.ai.kr/harness.",
"약정 금리": "Agreed rate",
"어떤 프로젝트든 같은 시각 가이드를 생성하는 Claude 스킬 + Python": "A Claude skill plus Python that produce the same visual guide for any project",
"억 원": "KRW 100m",
"업무 질문": "Work question",
"업무 질문 → 판단 → 도구 호출 → 근거 조회 → 검증 → 배포": "Work question → Judgement → Tool call → Evidence lookup → Verification → Deployment",
"에서 7필드를 드롭다운으로 고쳐 바로 분석": "and analyse it immediately",
"에서 바로.": ".",
"에이전트 4 · 스킬 5 · R1~R13 · 법령 DB · 테스트 527개 · 타 기관 프리셋 4종 · 가상 데이터 생성기 · run_full_audit.py": "Four agents · five skills · R1–R13 · statute DB · 527 tests · four agency presets · synthetic data generator · run_full_audit.py",
"에이전트 브라우저 6종": "Six agent browsers",
"에이전트 브라우저 6종 — 컴퓨터 유즈 vs 브라우저 유즈": "Six agent browsers — computer use vs browser use",
"엑셀·이상거래": "Excel · suspicious transactions",
"여섯 기관 엑셀 실습": "Hands-on with six institutions' spreadsheets",
"여섯 기관 엑셀, 하나의 자금": "Six institutions' spreadsheets, one money trail",
"연 30%": "30% a year",
"연 35%": "35% a year",
"연결 2방식 · 숫자 5원칙(직무 기술서·직교뷰·parts.json) · 감독·꾼 역할 · 처방전 4 · 부품 프롬프트 조립기 · 최종 검수 8항목 · 출처 표기": "Two ways to connect · five numerical rules (job spec, orthographic views, parts.json) · director and worker roles · four prescriptions · part-prompt builder · eight-point final check · sources cited",
"연결 2방식 · 숫자 5원칙(직무 기술서·직교뷰·parts.json) · 감독·일꾼 역할 · 처방전 4 · 부품 프롬프트 조립기 · 최종 검수 8항목 · 출처 표기": "Two ways to connect · five numerical rules (job spec, orthographic views, parts.json) · director and worker roles · four prescriptions · part-prompt builder · eight-point final check · sources cited",
"연차보고서 6개 판본(2019~2024)·제재공시 31건·보도자료 33건을 페이지 단위로 판독해 수치를 확인했습니다. 2024년 STR": "Six editions of the annual report (2019–2024), 31 sanction disclosures and 33 press releases were read page by page to verify every figure. Numbers such as 2024's",
"연차보고서 6개 판본(2019~2024)·제재공시 31건·보도자료 33건을 페이지 단위로 판독해 수치를 확인했습니다. 2024년 STR 1,084,143건, CTR 약 2,059만 건 같은 숫자와 7개 법령 조문 63개가 탐지 규칙의 근거입니다.": "Six editions of the annual report (2019–2024), 31 sanction disclosures and 33 press releases were read page by page to verify every figure. Numbers such as 2024's <b>1,084,143 STRs</b> and roughly <b>20.59m CTRs</b>, together with 63 provisions from seven statutes, are the evidence behind the detection rules.",
"열 매핑": "column mapping",
"열 매핑 · 분석기 열기": "Open column mapping · analyser",
"열 이름 → 임계값 → 법령 → 서식 교체 순서 · 새 규칙 추가 예시": "The order — column names, thresholds, statutes, forms · with an example of adding a new rule",
"열기": "Open",
"열기 →": "Open →",
"영상 보기 →": "Watch →",
"오늘 오후 자기 PC에서 같은 화면이 뜨는 것": "the same screen running on your own PC this afternoon",
"오프라인 ZIP": "Offline ZIP",
"온나라 PC 영상회의": "Onnara PC video conference",
"요약·조문·초안": "Summaries, provisions, drafts",
"우리 부서 AI 도구 1분 추천기": "A one-minute AI tool picker for your team",
"운영": "Run of show",
"워크북 열기": "Open the workbook",
"원금": "Principal",
"원문 탈초·국역, 계약 6대 조건, STR 시사점 — 2쪽": "Transcription and translation, six contract terms, implications for STRs — 2 pages",
"원문으로 복원": "restored to the original",
"원본": "Original",
"원본 반출 불가": "Originals cannot leave",
"웹 덱 열기 →": "Open the web deck →",
"웹 포털 반복작업": "Repetitive web-portal work",
"은행 4 + 가상자산거래소 + 핀테크 6개 기관 엑셀을 0.31초에 하나의 자금 흐름으로. 스머핑 탐지부터 특정금융정보법 매칭, 법집행기관 통보용 공문 초안까지 — 금융정보분석원 공식자료 75건을 분석해 만든 전용 에이전트 팀(4)과 실행형 스킬(5)을 지금 내려받으세요.": "Four banks, a crypto exchange and a fintech — six institutions' spreadsheets become one money trail in 0.31 seconds. From smurfing detection to Specific Financial Information Act matching and a draft notice for law enforcement: download the four-agent team and five executable skills built from 75 official FIU documents.",
"은행 4곳·가상자산거래소·핀테크의 엑셀을 끌어다 놓으면 통합·탐지·추적과 STR 초안까지 한 화면에서 끝납니다. 목표는 도구 체험이 아니라": "Drop in the spreadsheets from four banks, a crypto exchange and a fintech, and integration, detection, tracing and the STR draft all finish on one screen. The goal is not a tool demo but",
"은행 4곳·가상자산거래소·핀테크의 엑셀을 끌어다 놓으면 통합·탐지·추적과 STR 초안까지 한 화면에서 끝납니다. 목표는 도구 체험이 아니라 오늘 오후 자기 PC에서 같은 화면이 뜨는 것입니다.": "Drop in the spreadsheets from four banks, a crypto exchange and a fintech, and integration, detection, tracing and the STR draft all finish on one screen. The goal is not a tool demo but <b>the same screen running on your own PC this afternoon</b>.",
"은화 50냥": "50 nyang in silver",
"을": "",
"을 누르면 분석이 끝난 화면이 바로 열립니다.": "to jump straight to a finished analysis.",
"의 세 갈래 기준을 먼저 보세요.": ".",
"이 단계 완료 표시": "Mark this step done",
"이 브라우저에서는 영상을 재생할 수 없습니다.": "Your browser cannot play this video.",
"이고, 아래 세 층은 그 파일이 근거 있는 STR 초안이 되도록 받치는 자리입니다.": "and the three layers below support that file until it becomes a grounded STR draft.",
"이수 확인서(.doc)": "certificate of completion (.doc)",
"인쇄·배포용 고화질 PNG": "High-resolution PNG for print and distribution",
"인쇄용 강의안 PDF (26쪽, 16:9 가로)": "Print deck PDF (26 pages, 16:9 landscape)",
"인터넷 없이도 시작되는 오프라인 ZIP": "An offline ZIP that starts without internet",
"인트로 영상 구간 이동": "Intro film chapters",
"인트로 영상 선택 — 42초 오프닝 · 51초 시네마 키네틱 · 1분 54초 화룡진군 개조식": "Choose an intro film — 42 s opening · 51 s cinema kinetic · 1 min 54 s Hwaryongjin-gun bullets",
"일시": "Date",
"일시·대상·방식·세부 내용을 공문과 1:1로 맞춘 정규 교육계획서.": "A formal course plan matching the official notice's date, audience, format and details one-to-one.",
"입금": "Deposit",
"입니다.": ".",
"자료": "File",
"자료실": "Downloads",
"자료실로 →": "To downloads →",
"자주 찾는 검색어": "Frequent searches",
"전문 복사": "copy in full",
"전문 에이전트": "Specialist agents",
"전용관 열기 →": "Open the gallery →",
"전체 강의 웹 덱 (29장, 발표자 노트 포함)": "Full lecture web deck (29 slides, speaker notes included)",
"전체 강의안 PDF (34쪽, 16:9 가로)": "Full deck PDF (34 pages, 16:9 landscape)",
"정부서울청사": "Government Complex Seoul",
"제5차 상호평가 대비": "Preparing for the fifth mutual evaluation",
"제7조 초안 범위 →": "Scope of the article 7 draft →",
"제재 사례 5건": "5 sanction cases",
"제품군": "Products",
"제품군 · 47": "Products · 47",
"조선시대 차용증서 한 장으로 보는 금융거래 구조 — 원문 탈초·국역, 카드뉴스, 30초 영상.": "How a financial transaction was structured, seen through a single Joseon-era loan document — transcription, translation, card news and a 30-second film.",
"조합 복사": "Copy combination",
"조회·입력·다운로드": "Look up, enter, download",
"종결": "Close out",
"주 업무": "Main task",
"주의 — 이 순서를 지켜야 합니다": "Caution — keep this order",
"준비·브라우저 탭·장별 멘트·라이브 클릭 순서·마스킹 시연·비상 플랜·리허설 기록표": "Setup, browser tabs, per-slide talking points, live click order, masking demo, contingency plan, rehearsal log",
"직교뷰 3장 — 정면·측면·윗면": "Three orthographic views — front, side, top",
"직무 기술서 — 단위·예산·OK 전 렌더 금지": "A job spec — units, budget, no rendering before approval",
"직접 돌려 봅니다": "yourself",
"창 없이 스크립트로 다시 짓기": "Rebuild from scripts with no window",
"창을 띄워 실시간으로 조종": "Keep the window open and steer in real time",
"처음부터": "Start over",
"최종 검수 8항목 →": "Final eight-point check →",
"추천 조합 · 공개 자료": "Recommended combination · public material",
"출처 · YouTube Robin 「Claude x Blender 5분 해부」": "Source · YouTube, Robin, “Claude x Blender in five minutes”",
"출처 —": "Sources —",
"커리큘럼": "Curriculum",
"퀴즈 풀기 →": "Take the quiz →",
"크기": "Size",
"클라우드 AI에 넣기 전 성명·계좌·주민번호·전화·이메일·카드를 가명으로 — 원문→마스킹 비교, 마스킹 CSV, AI용 안전 프롬프트,": "Before anything goes to a cloud AI, names, accounts, resident numbers, phones, emails and cards become pseudonyms — an original-to-masked diff, a masked CSV, a safe prompt for the AI, and",
"클라우드 AI에 넣기 전 성명·계좌·주민번호를 가명으로, 답변은": "Names, account numbers and resident numbers become pseudonyms before anything reaches a cloud AI, and the answer is",
"클로드 코드 하네스 설치": "Installing the Claude Code harness",
"클로바노트 · 젠스파크 · 감마로 기록과 조사를 정리하고, GitHub · Vercel · Supabase로 서비스로 띄웁니다. 영상은 엔진 4종과 통합 스튜디오 3종으로 고릅니다.": "Organise notes and research with Clova Note, Genspark and Gamma, then ship a service with GitHub, Vercel and Supabase. For video, choose among four engines and three integrated studios.",
"키보드 ←/→ · N · F · G(전체 보기)": "Keys ←/→ · N · F · G (overview)",
"타 부서 엑셀은": "Another team's spreadsheet: fix the seven fields from dropdowns in the",
"타 부서 엑셀은 열 매핑 에서 7필드를 드롭다운으로 고쳐 바로 분석": "Another team's spreadsheet: fix the seven fields from dropdowns in the <b>column mapping</b> and analyse it immediately",
"타이틀": "Title",
"터미널(Claude Code)에서 순서대로 실행하면 FIU 금융분석 팀의 뼈대가 만들어집니다.": "Run these in order in the terminal (Claude Code) and the skeleton of an FIU financial-analysis team is built.",
"터미널·CLI 가능": "Terminal · CLI allowed",
"터미널에서": "In the terminal, one",
"통합 검색 — 장표·하네스·PDF·용어": "Search — slides, harness, PDFs, terms",
"통합 검색 열기": "Open search",
"통합 패키지 .zip": "Bundle .zip",
"통합 패키지 받기": "Get the bundle",
"통합·탐지·STR": "Integration, detection, STRs",
"특강에서는 이 숫자를 1부 “왜 지금 AI인가”의 출발점으로 쓰고, 2부에서 여섯 기관 엑셀을 한 줄로 잇는 생애주기 추적과 R1~R13 탐지 규칙, 브라우저 무전송 분석기로 이어갑니다. 심사분석 43명·평균 5개월이라는 제약이 곧 “사람이 검토할 시간을 벌어 주는 AI”의 필요성입니다.": "In the lecture these numbers open part one, “Why AI, why now”, and part two carries them into lifecycle tracing that joins six institutions' spreadsheets into one line, the R1–R13 detection rules and the browser-side zero-transfer analyser. The constraint — 43 analysts and five months per case — is exactly why we need AI that buys people time to review.",
"특화 · 영상 · 인프라": "Specialised tools · video · infrastructure",
"파일을 올리는 것이 아니라, 이 브라우저 안에서만 계산합니다. 서버 전송 0바이트.": "Nothing is uploaded — the work happens only inside this browser. Zero bytes sent.",
"파일이 PC를 떠나지 않는 도구 세 가지": "Three tools that never let the file leave your PC",
"파일이 밖으로 나가지 않는 구조 자체가 첫 가드레일입니다. 회귀 검사": "The very architecture that keeps files from leaving is the first guardrail. Regression tests",
"파일이 밖으로 나가지 않는 구조 자체가 첫 가드레일입니다. 회귀 검사 527/527, 교차검증 20개, 가상 2만 건에서 브라우저·CLI 경보 231건 1:1 일치. 결과가 애매하면 “왜 그렇게 묶었는지 근거를 표로” 되묻고, 마지막 판단은 사람이 합니다(Human Review).": "The very architecture that keeps files from leaving is the first guardrail. Regression tests 527/527, 20 cross-checks, and 20,000 synthetic records in which browser and CLI alerts matched <b>231 for 231</b>. When a result is ambiguous it asks back for “a table of evidence for why these were grouped”, and a person makes the final call (human review).",
"판단": "Judge",
"판단은 모델이, 계산과 법령은 코드가": "The model judges; code does the arithmetic and the statutes",
"포털 통합 검색": "Portal search",
"포털 통합 검색 결과": "Portal search results",
"폴더 열기 ↗": "Open folder ↗",
"표준 · 정밀 · 광역으로 같은 자료 다시 보기": "Re-read the same data as standard, precise or wide",
"표지 슬라이드 — FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화": "Cover slide — FIU-tailored generative AI competency enhancement",
"프롬프트 12종 · R1~R13 탐지규칙 · 자가진단 안내 · 1장 핸드아웃 · 안내문을 이 브라우저 안에서 ZIP으로 조립해 내려받습니다. 서버로 보내는 파일은": "Twelve prompts, the R1–R13 detection rules, the adoption self-check, a one-page handout and a read-me are assembled into a ZIP inside this browser and downloaded. Bytes sent to a server:",
"프롬프트 12종 · R1~R13 탐지규칙 · 자가진단 안내 · 1장 핸드아웃 · 안내문을 이 브라우저 안에서 ZIP으로 조립해 내려받습니다. 서버로 보내는 파일은 0바이트, 한글 파일명은 UTF-8 플래그(0x0800)로 Windows·macOS·Linux에서 그대로 열립니다.": "Twelve prompts, the R1–R13 detection rules, the adoption self-check, a one-page handout and a read-me are assembled into a ZIP inside this browser and downloaded. Bytes sent to a server: <b>zero</b>. Korean filenames carry the UTF-8 flag (0x0800) and open unchanged on Windows, macOS and Linux.",
"프롬프트가 아니라 숫자로 짓는 3D. 연결 2방식과 숫자 5원칙, 감독·꾼 역할 분담, 막혔을 때 처방전 4가지 — 5분 요약과 바로 쓰는 실습 템플릿.": "3D built from numbers, not prompts. Two ways to connect, five numerical rules, the split between director and worker, and four prescriptions for when it stalls — a five-minute summary plus templates you can use now.",
"프롬프트가 아니라 숫자로 짓는 3D. 연결 2방식과 숫자 5원칙, 감독·일꾼 역할 분담, 막혔을 때 처방전 4가지 — 5분 요약과 바로 쓰는 실습 템플릿.": "3D built from numbers, not prompts. Two ways to connect, five numerical rules, the split between director and worker, and four prescriptions for when it stalls — a five-minute summary plus templates you can use now.",
"하네스 4·5 · revfactory harness + harness-100 · 6개 기관 실습 — 구글 드라이브 12개 파일·33.7MB": "Harness 4 and 5 · revfactory harness + harness-100 · six-institution exercise — 12 files, 33.7 MB on Google Drive",
"하네스 ZIP (Win)": "Harness ZIP (Win)",
"하네스 ZIP (mac/Linux)": "Harness ZIP (mac/Linux)",
"하네스 시각적 아키텍처 가이드 (7개 SVG 다이어그램 · 10장)": "Harness visual architecture guide (seven SVG diagrams · 10 pages)",
"하네스 전용관 열기": "Open the harness gallery",
"하면 끝입니다. tmux·WSL 없이": "and you are done. With no tmux or WSL, the",
"한 줄. tmux 안의 에이전트 화면을 브라우저로 그대로 비추고, 대화를 주입합니다. 포트는": "line. It mirrors the agent's tmux screen into the browser and injects the conversation. The port is",
"핵심 장표 두 장만": "The two slides that matter",
"헤드리스 방식 보기 →": "See the headless method →",
"현장 Q&A": "On-site Q&A",
"현장 Q&A Q3": "On-site Q&A Q3",
"현장 Q&A 답변집": "On-site Q&A answer book",
"현장 Q&A 예상답변집": "On-site Q&A answer book",
"현장 Q&A 예상답변집 1쪽 미리보기": "On-site Q&A answer book, page 1 preview",
"현장 Q&A 예상답변집 — 웹 12문항 · PDF 15문항 (A4 9쪽)": "On-site Q&A answer book — 12 questions on the web, 15 in the PDF (A4, 9 pages)",
"현장 질문 12문항 — 근거 법령과 실측 수치": "Twelve live questions — with the statutes and the measured figures",
"형식": "Type",
"형식적 구축이 아니라 RBA의 실질적 이행과 제도의 효과성이 평가 핵심. 금융회사의 차등 관리체계와 당국의 위험기반 감독을 고도화해 대비합니다.": "The assessment weighs real RBA implementation and the effectiveness of the regime, not paper compliance. The FIU is preparing by strengthening risk-differentiated controls at financial firms and risk-based supervision by the authorities.",
"화룡진군 개조식": "Hwaryongjin-gun bullet briefing",
"화룡진군 에디션 — 개조식 브리핑 영상 (1분 54초 · 1080p)": "Hwaryongjin-gun edition — bullet-point briefing film (1 min 54 s · 1080p)",
"화룡진군 에디션 구간 이동": "Hwaryongjin-gun edition chapters",
"화면과 같은 29장 — 다크 섹션 표지까지 그대로 · 인쇄·이메일 첨부용": "The same 29 slides as on screen, dark section covers included · for printing and email attachments",
"확인서": "Certificate",
"환경": "Environment",
"환경 · 로컬 LLM · 비서": "Environment · local LLMs · assistants",
"활용 역량 강화": "Competency enhancement",
"회귀": "Regression",
"회귀 527/527": "Regression 527/527",
"720p 가벼운본": "720p light copy",
"인트로 영상": "Intro films",
"인트로 영상 3편 (42초 · 51초 · 1분 54초)": "Three intro films (42 s · 51 s · 1 min 54 s)",
"실습 미션 5종 — 자동 채점·수료 배지": "Five practice missions — auto-scored, with a badge",
"금융정보분석원(FIU) 실무 하네스": "The FIU work harness",
"실무 하네스 전용관": "Work harness gallery",
"하네스 전용관": "Harness gallery",
"개인정보 비식별 처리 확인서(.doc)": "personal-data de-identification certificate (.doc)",
"6종 비교 페이지": "Comparison page",
"현업 도입 자가진단 →": "Team adoption self-check →",
"Windows 네이티브(start.bat · WSL 불필요) · macOS/Linux(start.sh) · WSL2 · 첫 로그인 — 10쪽": "Windows native (start.bat · no WSL) · macOS/Linux (start.sh) · WSL2 · first sign-in — 10 pages"
};
  /* 2026-12-12 — 실시간 Q&A(카톡 @lecture_qna · 웹 보드) 포털 띠 */
  DICT["실시간 Q&A"] = "Live Q&A";
  DICT["질문은 카톡으로 남기고, 화면에서 함께 봅니다."] = "Ask on KakaoTalk; watch the answers together.";
  DICT["강연 중 궁금한 것을 카카오톡 채널 @lecture_qna로 보내면 AI가 먼저 답하고, 강사가 덧붙입니다. 같은 질문과 답변이 웹 보드에 실시간으로 쌓여 강연장 스크린에 그대로 띄울 수 있습니다."] =
    "Send a question to the KakaoTalk channel @lecture_qna during the session: the bot answers first and the speaker adds to it. The same thread collects on the web board in real time, ready to put on the lecture-room screen.";
  DICT["1 · 카톡 채널 추가"] = "1 · Add the KakaoTalk channel";
  DICT["2 · 주제를 골라 질문"] = "2 · Pick a topic and ask";
  DICT["3 · 보드에서 답 확인"] = "3 · Read the answer on the board";
  DICT["카톡으로 질문하기 ↗"] = "Ask on KakaoTalk ↗";
  DICT["질문 보드 열기 ↗"] = "Open the question board ↗";
  DICT["예상 Q&A 24문항"] = "24 anticipated Q&As";
  DICT["카톡 채널 @lecture_qna"] = "KakaoTalk channel @lecture_qna";
  DICT["폰 카메라로 스캔 · 1:1 채팅"] = "Scan · 1:1 chat";
  DICT["질문 보드"] = "Question board";
  /* 2026-12-14 — 타산지석 3원칙 포털 반영분(히어로 10초 범용 행정 프레임 · 실측 벤치마크 표) 영문 */
  DICT["10초 요약 — 기관이 달라도 같은 절차"] = "Ten-second summary — one procedure, any agency";
  DICT["내 업무"] = "Your task";
  DICT["공공기관 담당자가 매달 반복하는 대조·정리·보고"] = "The monthly reconcile, tidy-up and report every public-sector officer repeats";
  DICT["줄어드는 시간"] = "Time it takes";
  DICT["6개 기관 52건 손보정 반나절 → 0.31초"] = "Six institutions, 52 rows: half a day of hand-fixing → 0.31 s";
  DICT["우리 기관에도"] = "In your agency";
  DICT["열 이름·기관 프리셋만 바꾸면 같은 절차"] = "Change the column names and the agency preset — same procedure";
  DICT["Before(수작업)는 실습 시나리오 가정값입니다."] = "Before (manual) is an assumed figure from the class scenario.";
  DICT["표본·한계까지 적은 실측 벤치마크 ↓"] = "Measured benchmark, samples and limits included ↓";
  DICT["실측 벤치마크,"] = "A measured benchmark,";
  DICT["표본과 한계까지"] = "samples and limits included";
  DICT["강의에서 쓰는 숫자는 같은 스크립트를 이 자리에서 돌려 나온 값입니다. 무엇을 어떤 표본으로 쟀고 무엇을 놓치는지를 같은 표에 적었습니다. 전체 표와 재현 명령은 하네스 전용관에 있습니다."] =
    "Every figure in the session comes from running the same script here. The table states what was measured, on which sample, and what it misses. The full table and the reproduction command are in the harness gallery.";
  DICT["2026-12-14 측정 · Python 3.12 · Linux x86_64 · 합성 표본 · 재현"] = "Measured 2026-12-14 · Python 3.12 · Linux x86_64 · synthetic sample · reproduce with";
  DICT["항목"] = "Item";
  DICT["표본"] = "Sample";
  DICT["측정값"] = "Measured";
  DICT["한계 · 조건"] = "Limit · condition";
  DICT["계좌·주민·전화 마스킹"] = "Account, resident-ID and phone masking";
  DICT["계좌 300 · 주민 171 · 전화 226"] = "300 accounts · 171 IDs · 226 phones";
  DICT["정밀 71.5~79.5% · 재현 100%"] = "precision 71.5–79.5% · recall 100%";
  DICT["수작업 → 가린 사본 자동"] = "by hand → masked copy, automatic";
  DICT["과잉 227건(대표번호까지 가림)"] = "227 over-masks (agency numbers masked too)";
  DICT["이메일·카드번호 마스킹"] = "Email and card-number masking";
  DICT["정밀 100% · 재현 100%"] = "precision 100% · recall 100%";
  DICT["눈으로 찾기 → 규칙 자동"] = "found by eye → matched by rule";
  DICT["패턴 확정형만"] = "fixed patterns only";
  DICT["성명 마스킹"] = "Name masking";
  DICT["표의 성명 열 60"] = "60 values in a name column";
  DICT["재현 100%"] = "recall 100%";
  DICT["수작업 → 자동"] = "by hand → automatic";
  DICT["메모에만 있으면 재현 0%"] = "0% recall when the name sits only in a memo";
  DICT["마스킹 처리 속도"] = "Masking speed";
  DICT["합성 300문서 · 셀 1,961"] = "300 synthetic docs · 1,961 cells";
  DICT["0.05초"] = "0.05 s";
  DICT["메모리 안 처리 · 단일 프로세스"] = "in memory, single process";
  DICT["6개 기관 통합·탐지"] = "Six institutions merged and screened";
  DICT["xlsx 6개 · 52행"] = "6 .xlsx files · 52 rows";
  DICT["손보정 반나절 → 0.31초"] = "half a day of hand-fixing → 0.31 s";
  DICT["Before는 실습 시나리오 가정값"] = "Before is a class-scenario assumption";
  DICT["생애주기 추적"] = "Life-cycle tracing";
  DICT["합성 50,000건"] = "50,000 synthetic records";
  DICT["3.12초"] = "3.12 s";
  DICT["경보 6,149건 · R1~R13 고정 규칙"] = "6,149 alerts · fixed R1–R13 rules";
  DICT["한계를 숨기지 않습니다."] = "We do not hide the limits.";
  DICT["표본은 합성 데이터이고, 정밀도가 71~79%인 이유는 개인정보가 아닌 사업자등록번호·기관 대표번호까지 가리기 때문입니다(과잉 227건). 표에 성명 열이 없고 메모에만 있는 이름은 잡지 못하므로 재현 0%입니다 — 그런 파일은 --name-list 옵션으로 명단을 주십시오. 수작업 기준(Before)은 강의 실습 시나리오의 가정값이며 측정값이 아닙니다."] =
    "The sample is synthetic. Precision of 71–79% comes from also masking business registration numbers and agency switchboard numbers that are not personal data (227 over-masks) — the safer side to err on, but it catches the eye in review. A name that appears only in a memo, with no name column in the sheet, is not caught (0% recall), so hand such a file a name list with --name-list. The manual figures (Before) are class-scenario assumptions, not measurements.";
  DICT["벤치마크 전체 표 · 재현 명령 →"] = "Full benchmark table and reproduce command →";
  DICT["망분리·로컬 sLLM 구성 →"] = "Air-gapped local sLLM setup →";
  DICT["Slide 01 / 34 · 클린 모던 라이트 테마"] = "Slide 01 / 34 · clean modern light theme";
  DICT["다섯 모듈, 서른두 장"] = "Five modules, thirty-two slides";
  var RULES = [];
  var TITLE_EN = "FIU-Tailored Generative AI Competency Enhancement | 2026 FIU All-Staff Lecture · Changgi Song";
  var SITE_CSS = "\nhtml[lang=\"en\"] .facts li{grid-template-columns:90px 1fr}\nhtml[lang=\"en\"] .top-in{gap:12px}\nhtml[lang=\"en\"] nav.main{gap:12px;font-size:12.5px}\nhtml[lang=\"en\"] .eyebrow{letter-spacing:0}\n@media (max-width:1500px){html[lang=\"en\"] nav.main{gap:10px;font-size:12px}}\n@media (max-width:640px){html[lang=\"en\"] .facts li{grid-template-columns:78px 1fr}}\n";

  var KO = /[\uac00-\ud7af]/;
  var script = document.currentScript || document.querySelector('script[src*="i18n.js"]');
  var theme = (script && script.dataset && script.dataset.theme) || 'dark';
  var useBlocks = !(script && script.dataset && script.dataset.blocks === 'off');
  // Server-rendered React (Next.js) hydrates on load; touching the DOM before that
  // makes React throw removeChild errors. Sites set data-when="load" to translate after it.
  var whenLoad = !!(script && script.dataset && script.dataset.when === 'load') || window.__I18N_WHEN__ === 'load';

  var params;
  try { params = new URLSearchParams(location.search); } catch (e) { params = null; }

  /* ── 접속 환경 자동 언어 (2026-12-08) ──────────────────────────────────────
     우선순위: ① ?lang=ko|en  ② KO|EN 을 직접 눌러 저장한 localStorage  ③ 자동 판별.
     시간대가 Asia/Seoul 이거나 브라우저 언어가 ko* 이면 한국어, 그 외(해외 시간대 +
     비한국어 브라우저)면 영어. 외부 네트워크 요청 없음 — Intl·localStorage 만 쓴다. */
  var LKEY = 'ls-lang:' + (location.pathname.split('/')[1] || 'root');
  var qLang = '', savedLang = '';
  try { qLang = String((params && params.get('lang')) || '').toLowerCase(); } catch (e) { qLang = ''; }
  try { savedLang = String(localStorage.getItem(LKEY) || '').toLowerCase(); } catch (e) { savedLang = ''; }
  /* 포털 공통 키(pickle-lang)도 본다 — /en/·/harness/ 영문판에서 고른 언어가 홈까지 이어진다. */
  if (savedLang !== 'ko' && savedLang !== 'en') {
    try {
      var pl = String(localStorage.getItem('pickle-lang') || '').toLowerCase();
      if (pl === 'ko' || pl === 'en') savedLang = pl;
    } catch (e) { /* noop */ }
  }

  function autoLang() {
    /* 검색·미리보기 봇은 국문으로 둔다 — 색인·공유 카드가 한국어로 유지된다(lang-boot 와 같은 규칙). */
    try {
      if (/bot|crawl|spider|slurp|preview|facebookexternalhit|kakaotalk|naver|daum|twitterbot|linkedinbot|telegrambot|whatsapp|slackbot|discordbot|embedly|quora/i.test(navigator.userAgent || '')) return 'ko';
    } catch (e) { /* noop */ }
    try {
      var tz = '';
      try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) { tz = ''; }
      var nl = ((navigator.languages && navigator.languages[0]) || navigator.language || '').toLowerCase();
      if (tz === 'Asia/Seoul' || nl.indexOf('ko') === 0) return 'ko';
    } catch (e) { /* noop */ }
    return 'en';
  }

  var LANG = (qLang === 'ko' || qLang === 'en') ? qLang
           : (savedLang === 'ko' || savedLang === 'en') ? savedLang
           : autoLang();
  var isEN = LANG === 'en';

  /* 자동으로 정한 언어도 주소에 반영한다 — 일부 앱 스크립트가 ?lang= 을 직접 읽어
     데이터 라벨·영문 스냅샷을 고르기 때문(예: regional-balance-finder·semi-dashboard).
     방문 기록을 늘리지 않도록 replaceState 로만 바꾼다. */
  if (!qLang) {
    try {
      var u0 = new URL(location.href);
      u0.searchParams.set('lang', LANG);
      history.replaceState(null, '', u0.pathname + (u0.search || '') + u0.hash);
    } catch (e) { /* noop */ }
  }

  /* KO|EN 을 직접 누르면 그 선택을 저장한다 — 해외에서도 한국어로 고정되고 다음 방문에도 유지된다 */
  document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('.ls a[lang], #lang-switch a[lang]') : null;
    if (!a) return;
    var v = String(a.getAttribute('hreflang') || a.getAttribute('lang') || '').toLowerCase();
    if (v !== 'ko' && v !== 'en') return;
    try { localStorage.setItem(LKEY, v); } catch (e) { /* noop */ }
  }, true);

  function norm(s) {
    return String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
  }
  function lookup(s) {
    var k = norm(s);
    if (!k || !KO.test(k)) return null;
    return Object.prototype.hasOwnProperty.call(DICT, k) ? DICT[k] : null;
  }

  /* Dynamic strings (counts, dates) — a short ordered rule list per site. */
  function ruleify(s) {
    if (!KO.test(s)) return null;
    var out = s;
    for (var i = 0; i < RULES.length; i++) {
      try { out = out.replace(new RegExp(RULES[i][0], RULES[i][1] || 'g'), RULES[i][2]); } catch (e) {}  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 정적 규칙 표의 정규식 컴파일 실패만 건너뛰는 의도적 가드
    }
    return KO.test(out) || out === s ? null : out;
  }

  var ATTRS = ['placeholder', 'aria-label', 'title', 'alt', 'aria-description'];

  function applyAttrs(root) {
    var els = root.querySelectorAll('[placeholder],[aria-label],[title],[alt],[aria-description]');
    for (var i = 0; i < els.length; i++) {
      var el = els[i], a, v, t;
      for (var j = 0; j < ATTRS.length; j++) {
        a = ATTRS[j]; v = el.getAttribute(a);
        if (!v || !KO.test(v)) continue;
        t = lookup(v) || ruleify(v);
        if (t != null) el.setAttribute(a, t);
      }
    }
  }

  function applyTextNodes(root) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var jobs = [], n, t, r;
    while ((n = walker.nextNode())) {
      if (!n.nodeValue || !KO.test(n.nodeValue)) continue;
      t = lookup(n.nodeValue);
      if (t != null) { jobs.push([n, t, 1]); continue; }
      r = ruleify(n.nodeValue);
      if (r != null) jobs.push([n, r, 0]);
    }
    for (var i = 0; i < jobs.length; i++) {
      if (!jobs[i][2]) { jobs[i][0].nodeValue = jobs[i][1]; continue; }
      var raw = jobs[i][0].nodeValue;
      var lead = (raw.match(/^\s*/) || [''])[0];
      var trail = (raw.match(/\s*$/) || [''])[0];
      jobs[i][0].nodeValue = lead + jobs[i][1] + trail;
    }
  }

  /* Block pass: a paragraph whose Korean text is split by inline markup (<b>, <br>, <em>)
     is matched as a whole against the dictionary. Interactive or media descendants are
     never replaced, so links, buttons, images and players keep working. */
  var BLOCK_SEL = 'h1,h2,h3,h4,h5,h6,p,li,td,th,summary,figcaption,dt,dd,blockquote,caption,label,span,div,strong,em,b,small';
  var GUARD = 'a,button,input,select,textarea,img,svg,video,iframe,audio,[role="button"],[onclick]';

  function applyBlocks(root) {
    var els = root.querySelectorAll(BLOCK_SEL), i, el, t;
    for (i = 0; i < els.length; i++) {
      el = els[i];
      if (el.children.length === 0) continue;
      if (!KO.test(el.textContent)) continue;
      t = lookup(el.innerText) || lookup(el.textContent) || ruleify(el.innerText);
      if (t == null) continue;
      // A block that contains links or buttons is replaced only when the EN edition
      // carries its own <a> markup (interactive parts would otherwise be lost).
      if (el.querySelector(GUARD) && t.indexOf('<a ') === -1) continue;
      el.innerHTML = t;  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — 번역 사전(정적 상수)의 값만 대입
    }
  }

  function applyAll() {
    if (useBlocks) applyBlocks(document.body);
    applyTextNodes(document.body);
    applyAttrs(document.body);
    if (TITLE_EN && document.title !== TITLE_EN) document.title = TITLE_EN;
    document.documentElement.lang = 'en';
    /* 번역이 붙었다 — <head> lang-boot 가 잠가 둔 본문을 푼다(깜빡임 0) */
    try { document.documentElement.setAttribute('data-i18n-ready', '1'); } catch (e) { /* noop */ }
  }

  // ── Toggle pill ────────────────────────────────────────────────────────────
  var CSS = '' +
    '#lang-switch{position:fixed;left:12px;bottom:12px;z-index:2147483000;display:flex;align-items:center;' +
    'gap:2px;padding:3px;border-radius:2px;border:1px solid var(--ls-line);background:var(--ls-bg);' +
    '' +
    'font:700 12px/1 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;' +
    'letter-spacing:.04em}' +
    '#lang-switch .ls-sep{width:1px;height:16px;background:var(--ls-line)}' +
    '#lang-switch a{display:inline-flex;align-items:center;justify-content:center;min-width:44px;height:44px;' +
    'border-radius:2px;color:var(--ls-dim);text-decoration:none;transition:background-color .18s,color .18s}' +
    '#lang-switch a:hover{color:var(--ls-ink);background:var(--ls-hover)}' +
    '#lang-switch a:focus-visible{outline:2px solid var(--ls-focus);outline-offset:2px}' +
    '#lang-switch a[aria-current="true"]{background:var(--ls-on);color:var(--ls-onink)}' +
    '#lang-switch[data-theme="dark"]{--ls-bg:#10141E;--ls-line:rgba(255,255,255,.18);--ls-ink:#f8fafc;' +
    '--ls-dim:#c8d1e0;--ls-hover:rgba(255,255,255,.10);--ls-on:#e2e8f0;--ls-onink:#0b1220;--ls-focus:#7dd3fc}' +
    '#lang-switch[data-theme="light"]{--ls-bg:#FFFFFF;--ls-line:rgba(15,23,42,.16);--ls-ink:#0f172a;' +
    '--ls-dim:#3f4a5c;--ls-hover:rgba(15,23,42,.06);--ls-on:#0f172a;--ls-onink:#ffffff;--ls-focus:#0ea5e9}' +
    '@media print{#lang-switch{display:none}}';

  function hrefFor(lang) {
    var u;
    try { u = new URL(location.href); } catch (e) { return lang === 'en' ? '?lang=en' : '?'; }
    /* KO 도 ?lang=ko 로 남긴다 — 해외 접속자가 링크를 복사·북마크해도 한국어로 고정된다 */
    u.searchParams.set('lang', lang === 'en' ? 'en' : 'ko');
    return u.pathname + (u.search || '') + u.hash;
  }

  function buildToggle() {
    if (document.getElementById('lang-switch')) return;
    var st = document.createElement('style');
    st.textContent = CSS + SITE_CSS;
    document.head.appendChild(st);
    var box = document.createElement('div');
    box.id = 'lang-switch';
    box.setAttribute('data-theme', theme);
    box.setAttribute('role', 'group');
    box.setAttribute('aria-label', 'Language / 언어');
    box.innerHTML =  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — 현재 페이지 주소(따옴표 이스케이프)와 정적 태그만 조합
      '<a href="' + hrefFor('ko').replace(/"/g, '%22') + '" lang="ko" hreflang="ko"' + (isEN ? '' : ' aria-current="true"') + '>KO</a>' +
      '<span class="ls-sep" aria-hidden="true"></span>' +
      '<a href="' + hrefFor('en').replace(/"/g, '%22') + '" lang="en" hreflang="en"' + (isEN ? ' aria-current="true"' : '') + '>EN</a>';
    document.body.appendChild(box);
  }

  function start() {
    if (!isEN) {
      try { document.documentElement.setAttribute('data-i18n-ready', '1'); } catch (e) { /* noop */ }
    }
    buildToggle();
    if (!isEN) return;
    applyAll();
    // dynamic content (React views, hub-nav, tab panels) — re-apply as it appears
    var pending = false;
    var obs = new MutationObserver(function () {
      if (pending) return;
      pending = true;
      setTimeout(function () { pending = false; applyAll(); }, 40);
    });
    obs.observe(document.body, { childList: true, subtree: true, characterData: true });
    // Heavy dashboards stream panels in for several seconds after hydration; keep
    // sweeping for a while so no panel is left in the source language.
    var sweeps = 0;
    var timer = setInterval(function () {
      applyAll();
      if (++sweeps >= 30) clearInterval(timer);
    }, 400);
  }

  function boot() {
    var delay = Number((script && script.dataset && script.dataset.delay) || window.__I18N_DELAY__ || 0);
    if (delay > 0) setTimeout(start, delay);
    else start();
  }
  function afterLoad() {
    var d = Number((script && script.dataset && script.dataset.delay) || 150);
    setTimeout(start, d > 0 ? d : 150);
  }
  if (document.readyState === 'complete') { whenLoad ? afterLoad() : boot(); }
  else if (whenLoad) window.addEventListener('load', afterLoad);
  else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
