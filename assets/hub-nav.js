/*! hub-nav.js v1.0 — 송창기 제품군 공통 내비게이션 (2026-12-08 · 배포판)
 *
 * 각 사이트에 한 줄:
 *   <script src="https://changgi.archives.ai.kr/hub/hub-nav.js" data-group="g1" defer></script>
 *
 * - 외부 요청 0 — 218점 목록을 이 파일에 내장(망분리·오프라인에서도 동작)
 * - 5대 제품군 G1 발굴 / G2 망분리 워크벤치 / G3 교육·미디어 / G4 개발 유틸 / G5 허브
 * - 한국어/영어: data-lang 속성 → <html lang> → 문서 html[data-lang] 변화 감지
 * - 44px 터치, 하단 안전영역, ESC·바깥 클릭 닫기, prefers-reduced-motion·다크/라이트
 */
(function () {
  'use strict';
  if (window.__hubNavLoaded) return;
  window.__hubNavLoaded = true;

  /* [id, url, 한국어 한 줄, English one-liner] */
  var GROUPS = [
    { id: 'g1', ko: 'G1 · 기록 발굴·해외사료', en: 'G1 · Discovery & overseas sources', items: [
      ['archive-tools', 'https://archive-tools-web.archives.ai.kr/presentation/studio.html?tour=1', '고문서 판독·빈칸 추정', 'old documents, gap inference'],
      ['korea-archive-mcp', 'https://korea-archive-mcp.vercel.app/channels', '43채널 통합검색 MCP', '43-channel search MCP'],
      ['korea-archive-marketplace', 'https://korea-archive-marketplace.archives.ai.kr/', '플러그인 마켓', 'plugin marketplace'],
      ['global-archive-research-monitor', 'https://global-archive.archives.ai.kr/', 'Europeana 연구 동향', 'Europeana monitor'],
      ['nara-ai-project', 'https://nara-ai-project.archives.ai.kr/', 'NARA-AI 11단계', 'NARA-AI pipeline'],
      ['nara-discovery-repro', 'https://changgi.github.io/nara-discovery-repro/', '발굴 재현 파이프라인', 'reproduction pipeline'],
      ['kara-project', 'https://kara-project.archives.ai.kr/', '500만 페이지 발굴', '5m pages, re-catalogued'],
      ['cbi-reel-scanner', 'https://cbi.archives.ai.kr/', '필름 릴 원격 판독', 'film reel scanning'],
      ['korea-records-paper-v20', 'https://korea-records-paper-v20.archives.ai.kr/', 'SCI 논문·정본 수치', 'paper & fixed figures'],
      ['jokbo-tree-viewer', 'https://changgi.github.io/jokbo-tree-viewer/', '족보 CD 계보 열람', 'genealogy tree from a CD'],
      ['morocco-records-law-compare', 'https://changgi.github.io/morocco-records-law-compare/', '모로코 법령 6개국 대조', 'Morocco law, six countries'],
      ['reading-desk', 'https://changgi.github.io/reading-desk/', '판독·빈칸 추정·봉인', 'read, infer gaps, seal'],
      ['holding-rights', 'https://holding-rights.vercel.app/', '소장처 이용 조건', 'holder reuse terms']
    ] },
    { id: 'g2', ko: 'G2 · 망분리 공공기록 워크벤치', en: 'G2 · Air-gapped records workbench', items: [
      ['kofiu-harness', 'https://kofiu.archives.ai.kr/harness/', '0바이트 분석기', 'zero-byte harness'],
      ['archive-bm-tools', 'https://archive-bm-tools-web.archives.ai.kr/promo/', '보존기간 45스킬', 'retention skills'],
      ['aic', 'https://aic.archives.ai.kr/', '기록물 무결성 검사', 'integrity checker'],
      ['pdf-batch-analyzer', 'https://pdf-batch-analyzer.archives.ai.kr/', 'PDF 일괄 점검', 'PDF batch analysis'],
      ['sms-send-console', 'https://changgi.github.io/sms-send-console/', '문자 발신 콘솔', 'SMS console'],
      ['open-go-kr-archive', 'https://open-go-kr-archive.archives.ai.kr/', '원문정보 수집', 'original-text collection'],
      ['kamp-records-collab', 'https://kamp-records-collab.archives.ai.kr/', '기관 통합 대시보드', 'agency dashboard'],
      ['discord-ai-assistant', 'https://discord-ai-assistant.archives.ai.kr/', '기록이 AI 비서', 'records assistant'],
      ['archives-restore-kr', 'https://archives-restore-kr.archives.ai.kr/', '복원 사례 탐색', 'restoration cases'],
      ['project-eun', 'https://project-eun.archives.ai.kr/', '기관변천사', 'institutional history'],
      ['records-ai-workspace', 'https://records-ai-workspace.vercel.app/', '기록물·지식 AI 워크스페이스', 'records AI workspace'],
      ['records-office-toolkit', 'https://changgi.github.io/records-office-toolkit/', '문서번호 추출·명단 대조', 'document numbers & rosters'],
      ['collection-inventory-audit', 'https://changgi.github.io/collection-inventory-audit/', '소장현황 대장 진단', 'inventory audit'],
      ['provenance-records-for-jira', 'https://github.com/changgi/provenance-records-for-jira', 'Jira 보존·폐기 판정', 'retention in Jira'],
      ['archive-keeper', 'https://github.com/changgi/archive-keeper', '기록관의 하루 에이전트', 'records-officer agent']
    ] },
    { id: 'g3', ko: 'G3 · 교육·강연·미디어', en: 'G3 · Teaching & media', items: [
      ['chosen-joseon-lecture', 'https://chosen-joseon-lecture.archives.ai.kr/', '조선 강연 덱', 'lecture deck'],
      ['cardnews-studio', 'https://cardnews-studio.archives.ai.kr/', '카드뉴스 스튜디오', 'card-news studio'],
      ['insta-carousel-skill', 'https://insta-carousel-skill.archives.ai.kr/', '발굴→캐러셀', 'discovery to carousel'],
      ['socialos', 'https://socialos.archives.ai.kr/', 'SNS 운영 작업대', 'social desk'],
      ['schedule-video-maker', 'https://schedule-video-maker.archives.ai.kr/', '일정→영상', 'schedule to video'],
      ['design-studio', 'https://design-studio.archives.ai.kr/', 'PDF→슬라이드', 'PDF to slides'],
      ['meeting-copilot', 'https://meeting-copilot.archives.ai.kr/', '회의 통번역', 'meeting copilot'],
      ['council-hub', 'https://council-hub.archives.ai.kr/', '12 에이전트 회의', '12-agent council'],
      ['telegram-hwp-bot', 'https://telegram-hwp-bot.archives.ai.kr/', '대화→한글 문서', 'chat to HWPX'],
      ['whisper-subtitle-kit', 'https://whisper.archives.ai.kr/', '자막 4종 생성', 'four subtitle formats'],
      ['pptxformoroco', 'https://pptxformoroco.vercel.app/', '모로코 연수 패키지', 'Morocco training pack'],
      ['eduzoom', 'https://eduzoom.archives.ai.kr/', '강의 화면 확대', 'lecture zoom overlay'],
      ['rundown', 'https://changgi.github.io/rundown/', '연수 시간 설계 8신호', 'training day, 8 signals']
    ] },
    { id: 'g4', ko: 'G4 · 개발·데이터 유틸', en: 'G4 · Developer & data utilities', items: [
      ['nextsast', 'https://nextsast.archives.ai.kr/', 'SAST 검사', 'source-code SAST'],
      ['openclaw-framework', 'https://openclaw.archives.ai.kr/', '로컬 AI 게이트웨이', 'local AI gateway'],
      ['openclaw-serverless', 'https://openclaw-serverless.archives.ai.kr/', 'AWS 배포 키트', 'AWS deploy kit'],
      ['semi-dashboard', 'https://semi-dashboard.vercel.app/', '반도체 대시보드', 'semiconductor terminal'],
      ['seoul-subway-live', 'https://seoul-subway-live.archives.ai.kr/', '지하철 실시간', 'live subway map'],
      ['econ-math-atlas', 'https://changgi.github.io/econ-math-atlas/', '3D 경제·수학', '3D economics atlas'],
      ['regional-balance-finder', 'https://regional-balance-finder.archives.ai.kr/', '지역균형 사업검색', 'regional projects'],
      ['powerlingo', 'https://powerlingo.vercel.app/', '업무 영어 단어장', 'work English deck'],
      ['champion_green', 'https://champion-green-eight.vercel.app/policy-notice-finder.html', '정책 공지 찾기', 'policy notice finder'],
      ['unsold-housing-analyzer', 'https://changgi.github.io/unsold-housing-analyzer/', '미분양 분석 스튜디오', 'unsold-housing studio'],
      ['privacy-policy-redline', 'https://changgi.github.io/privacy-policy-redline/', '처리방침 신·구 대조', 'privacy-policy redline'],
      ['survey-metric-studio', 'https://changgi.github.io/survey-metric-studio/', '설문 다지표 분석', 'survey metric studio'],
      ['databrief', 'https://changgi.github.io/databrief/', '표→분석 보고서', 'table to report'],
      ['reading-card-studio', 'https://changgi.github.io/reading-card-studio/', '판독 카드·검사 22종', 'reading card, 22 checks'],
      ['citeready', 'https://changgi.github.io/citeready/', '인용 준비도 8신호', 'citation readiness, 8 signals'],
      ['fieldwalk', 'https://changgi.github.io/fieldwalk/', '답사 동선 2-opt', 'survey route, 2-opt'],
      ['proofmark', 'https://changgi.github.io/proofmark/', '원고 정합 교정대', 'manuscript consistency'],
      ['vaultcheck', 'https://changgi.github.io/vaultcheck/', '노트 연결 지도 8신호', 'note vault map, 8 signals'],
      ['chartcheck', 'https://changgi.github.io/chartcheck/', '표→그래프 적합 8신호', 'table to chart, 8 signals'],
      ['auditrail', 'https://changgi.github.io/auditrail/', '접속기록 월 점검 8신호', 'access-log review, 8 signals'],
      ['rightmark', 'https://changgi.github.io/rightmark/', '게재 권리·출처 8신호', 'rights and provenance, 8 signals'],
      ['fixity', 'https://changgi.github.io/fixity/', '파일 무결성 8신호', 'file integrity, 8 signals'],
      ['captioncheck', 'https://changgi.github.io/captioncheck/', '자막 읽기 속도 8신호', 'subtitle timing, 8 signals'],
      ['packcheck', 'https://changgi.github.io/packcheck/', '패키지 제출 전 점검 8신호', 'package manifest check, 8 signals'],
      ['carryover', 'https://changgi.github.io/carryover/', '회의 결정 이행 8신호', 'meeting decisions, 8 signals'],
      ['topbox', 'https://changgi.github.io/topbox/', '설문 만족도 판정 4축', 'survey verdict, 4 axes'],
      ['noticewatch', 'https://changgi.github.io/noticewatch/', '처리방침 조항 신구대조 10항목', 'policy redline, 10 notices'],
      ['unseal', 'https://changgi.github.io/unseal/', '비공개 기록물 공개 재분류 심사 8신호', 'release review, 8 signals'],
      ['formcheck', 'https://changgi.github.io/formcheck/', '공문서 서식·표기 점검 8신호', 'document form check, 8 signals'],
      ['cadence', 'https://changgi.github.io/preservation-cadence/', '정수점검·상태검사 일정 8신호', 'inspection cadence, 8 signals'],
      ['baseline', 'https://changgi.github.io/records-baseline/', '기록관리표 관리항목 점검 8신호', 'records schedule, 8 signals'],
      ['hygro', 'https://changgi.github.io/hygro/', '서고 온·습도 보존 위험 4축 판정', 'storage climate, 4 axes'],
      ['spellbook', 'https://changgi.github.io/spellbook/', '해외 기록 표기 탐색·발견 대장', 'spelling search, 7 archives'],
      ['recode', 'https://changgi.github.io/recode/', '깨진 한글 복원·손실 표시 3유형', 'broken Hangul, 3 damage types'],
      ['formatcheck', 'https://changgi.github.io/formatcheck/', '이관 포맷 위험 5등급', 'transfer format risk, 5 grades'],
      ['metafit', 'https://changgi.github.io/metafit/', '이관 목록 규격 검증 8신호', 'transfer list schema, 8 signals'],
      ['shelfplan', 'https://changgi.github.io/shelfplan/', '서가 수용·포화 연도 8신호', 'shelf capacity, 8 signals'],
      ['openclock', 'https://changgi.github.io/openclock/', '정보공개 청구 기한·연장 10일', 'disclosure clock, 10 days'],
      ['sampler', 'https://changgi.github.io/sampler/', '표본 설계·배분·재현성 판정', 'sample design, allocation'],
      ['lifeboat', 'https://changgi.github.io/lifeboat/', '필수 기록물 재해 대비 8신호', 'vital records, 8 signals'],
      ['sampleplan', 'https://changgi.github.io/sampleplan/', '층별 표본검사 설계·여력', 'sample plan, capacity'],
      ['sunset', 'https://changgi.github.io/sunset/', '보유기간 만료·파기 도래 8신호', 'retention expiry, 8 signals'],
      ['plaincheck', 'https://changgi.github.io/plaincheck/', '공문 문장·피동·번역투 8신호', 'official prose, 8 signals'],
      ['scanproof', 'https://changgi.github.io/scanproof/', '촬영 납품 해상도·판독 검수', 'scan delivery, 4 axes'],
      ['mend', 'https://changgi.github.io/mend/', '보존 손상 심도·면적 4축 등급', 'condition damage, 4 axes'],
      ['eracheck', 'https://changgi.github.io/eracheck/', '연호·간지·음력 날짜 판독', 'era, ganzhi, lunar dates'],
      ['anoncheck', 'https://changgi.github.io/anoncheck/', '재식별·k-익명성 4축 판정', 're-identification, k'],
      ['lineage', 'https://changgi.github.io/lineage/', '판본 계보·최종본 판정', 'version lineage, final'],
      ['metricfit', 'https://changgi.github.io/metricfit/', '성과지표 측정 가능성 8신호', 'measurable indicators'],
      ['colophon', 'https://changgi.github.io/colophon/', '간행물 발간등록 판정 8신호', 'publication registration'],
      ['licensecheck', 'https://changgi.github.io/licensecheck/', '의존성 라이선스 의무 8신호', 'licence obligations'],
      ['termcheck', 'https://changgi.github.io/termcheck/', '저작권 만료·공유 전환일', 'copyright term, public domain'],
      ['exifguard', 'https://changgi.github.io/exifguard/', '사진 메타데이터 잔존 4축', 'photo metadata, 4 axes'],
      ['quorum', 'https://changgi.github.io/quorum/', '위원회 의결 정족 판정 8신호', 'committee quorum'],
      ['headroom', 'https://changgi.github.io/headroom/', '보존 용량 5년 전망 8신호', 'five-year capacity'],
      ['sightline', 'https://changgi.github.io/sightline/', 'CCTV 설치 적법성 8신호', 'CCTV compliance'],
      ['casefile', 'https://changgi.github.io/casefile/', '기록물철 편철 원칙 8신호', 'file assembly'],
      ['consentcheck', 'https://changgi.github.io/consentcheck/', '개인정보 동의서 효력 8신호', 'consent form validity'],
      ['custody', 'https://changgi.github.io/custody/', '인수인계 사슬·책임 공백 8신호', 'handover chain'],
      ['findaid', 'https://changgi.github.io/findaid/', '다계층 목록 판정 8신호', 'finding aid'],
      ['approvalcheck', 'https://changgi.github.io/approvalcheck/', '결재선 순서 판정 8신호', 'approval line'],
      ['rota', 'https://changgi.github.io/rota/', '당직·교대 편성 판정 8신호', 'duty roster'],
      ['recert', 'https://changgi.github.io/recert/', '교육 이수 유효성 8신호', 'training validity'],
      ['gazette', 'https://changgi.github.io/gazette/', '공고 법정 기간 판정 8신호', 'notice period'],
      ['onloan', 'https://changgi.github.io/onloan/', '대여·반출 소재 판정 8신호', 'loan whereabouts'],
      ['sealbook', 'https://changgi.github.io/sealbook/', '관인·날인 대장 판정 8신호', 'seal ledger'],
      ['breachline', 'https://changgi.github.io/breachline/', '유출 통보·신고 판정 8신호', 'breach notice'],
      ['minutebook', 'https://changgi.github.io/minutebook/', '회의록 결정 판정 8신호', 'minutes decision'],
      ['sunlight', 'https://changgi.github.io/sunlight/', '정보공개 청구 기한 8신호', 'disclosure deadline'],
      ['revline', 'https://changgi.github.io/revline/', '문서 판본·배포 판정 8신호', 'document revisions'],
      ['policyline', 'https://changgi.github.io/policyline/', '처리방침 법정 항목 판정', 'policy items'],
      ['pialine', 'https://changgi.github.io/pialine/', '영향평가 대상·이행 판정', 'impact assessment'],
      ['accesscheck', 'https://changgi.github.io/accesscheck/', '공공 웹 접근성 판정 8신호', 'web accessibility'],
      ['mailstamp', 'https://changgi.github.io/mailstamp/', '업무 메일 기록화 판정 8신호', 'work email records'],
      ['disposalline', 'https://changgi.github.io/disposalline/', '평가·폐기 절차 판정 8신호', 'disposal procedure'],
      ['webline', 'https://changgi.github.io/webline/', '웹기록물 수집·재현 판정 8신호', 'web records'],
      ['impactline', 'https://changgi.github.io/impactline/', '고영향 AI 판정·영향평가 8신호', 'high-impact AI'],
      ['grantcheck', 'https://changgi.github.io/grantcheck/', '보조금 집행·정산 판정 8신호', 'grant settlement'],
      ['datafit', 'https://changgi.github.io/datafit/', '공공데이터 개방 품질 판정 8신호', 'dataset release'],
      ['scopecheck', 'https://changgi.github.io/scopecheck/', 'AI 도구 권한 최소화 판정 8신호', 'agent tool rights'],
      ['attest', 'https://changgi.github.io/attest/', '전자기록 진본성 판정 8신호', 'record authenticity'],
      ['genmark', 'https://changgi.github.io/genmark/', 'AI 생성물 표시·고지 판정 8신호', 'AI disclosure'],
      ['groundcheck', 'https://changgi.github.io/groundcheck/', 'AI 답변 근거 대조·환각 탐지 8신호', 'answer grounding'],
      ['classmark', 'https://changgi.github.io/classmark/', '비밀문서 등급 관리 판정 8신호', 'secret-document grading'],
      ['entrustcheck', 'https://changgi.github.io/entrustcheck/', '개인정보 처리 위탁 관리 판정 8신호', 'processing entrustment'],
      ['replyby', 'https://changgi.github.io/replyby/', '민원 처리기한 관리 판정 8신호', 'petition deadlines'],
      ['recordable', 'https://changgi.github.io/recordable/', '업무 기록화 대상 판별 8신호', 'record duty'],
      ['oralline', 'https://changgi.github.io/oralline/', '구술채록 동의·전사 판정 8신호', 'oral history consent'],
      ['evalbook', 'https://changgi.github.io/evalbook/', '기록관리 자체평가 근거 판정 8신호', 'self-evaluation evidence'],
      ['revoke', 'https://changgi.github.io/revoke/', '퇴직·전출자 계정·권한 회수 판정 8신호', 'account revocation'],
      ['followup', 'https://changgi.github.io/followup/', '감사 지적 조치 판정 8신호', 'audit follow-up'],
      ['tally', 'https://changgi.github.io/tally/', '기록물 생산현황 대장 판정 8신호', 'production tally'],
      ['replay', 'https://changgi.github.io/replay/', 'AI 실행 재현성 판정 8신호', 'AI replay'],
      ['hearing', 'https://changgi.github.io/hearing/', '행정처분 절차 판정 8신호', 'decision procedure'],
      ['deed', 'https://changgi.github.io/deed/', '기록물 수집·기증 권리 판정 8신호', 'acquisition rights'],
      ['veil', 'https://changgi.github.io/veil/', '공개 전 개인정보 14유형 가림', 'mask before release'],
      ['chronicle', 'https://changgi.github.io/chronicle/', '기관 연혁 타임라인·기술문 초안', 'history timeline'],
      ['aigate', 'https://changgi.github.io/aigate/', '외부 AI 서비스 이용 통제 판정 8신호', 'external AI gate'],
      ['pseudonym', 'https://changgi.github.io/pseudonym/', '가명정보 처리·결합·반출 판정 8신호', 'pseudonymisation'],
      ['feeview', 'https://changgi.github.io/feeview/', '정보공개 수수료 계산·검산 8항목', 'disclosure fee check'],
      ['modelcard', 'https://changgi.github.io/modelcard/', 'AI 모델·데이터 카드 판정 8신호', 'model card review'],
      ['luxline', 'https://changgi.github.io/luxline/', '전시 조도·적산조도·온습도 판정 8신호', 'exhibit light budget'],
      ['coursecheck', 'https://changgi.github.io/coursecheck/', '교육과정 설계 정합성 판정 8신호', 'course design check'],
      ['contractcheck', 'https://changgi.github.io/contractcheck/', '계약 이행·검사·대가지급 판정 8신호', 'contract execution'],
      ['authoritycheck', 'https://changgi.github.io/authoritycheck/', '색인어·전거·동명이인 판정 8신호', 'authority control'],
      ['yearplan', 'https://changgi.github.io/yearplan/', '연간 업무계획 24개 표준 대조 판정', 'annual plan vs 24 duties'],
      ['chatkeep', 'https://changgi.github.io/chatkeep/', '업무 메신저 대화 보존 판정 8신호', 'chat preservation'],
      ['datasetcheck', 'https://changgi.github.io/datasetcheck/', '행정정보 데이터세트 등록·선별 판정', 'dataset selection'],
      ['brmcheck', 'https://changgi.github.io/brmcheck/', 'BRM 단위과제·보존기간 대장 판정', 'unit tasks & retention'],
      ['vendorpack', 'https://changgi.github.io/vendorpack/', '위탁·용역 산출물 인수·반납 판정', 'contractor handover'],
      ['holdcheck', 'https://changgi.github.io/holdcheck/', '보존정지(Legal Hold) 관리 대장 판정', 'legal hold'],
      ['staffcheck', 'https://changgi.github.io/staffcheck/', '전문요원 배치·정원·업무분장 판정', 'staffing & establishment'],
      ['tdrcheck', 'https://changgi.github.io/tdrcheck/', '디지털 저장소 OAIS·ISO 16363 자가진단', 'OAIS self-check'],
      ['microcheck', 'https://changgi.github.io/microcheck/', '마이크로필름 검수 대장 판정', 'microfilm inspection'],
      ['fumeline', 'https://changgi.github.io/fumeline/', '서고 방제 일지 판정', 'stack fumigation'],
      ['querygap', 'https://changgi.github.io/querygap/', '이용 요청 로그 0건·반복 수요 판정', 'request log & zero results'],
      ['regcheck', 'https://changgi.github.io/regcheck/', '규제영향분석서 대장 판정', 'regulatory impact analysis'],
      ['relicbook', 'https://changgi.github.io/relicbook/', '행정박물 등록·관리 대장 판정', 'administrative artefacts'],
      ['firecheck', 'https://changgi.github.io/firecheck/', '서고 소방설비 점검 대장 판정', 'stack fire inspection'],
      ['proclaim', 'https://changgi.github.io/proclaim/', '사전정보공표 대장 판정', 'prior disclosure'],
      ['evacbook', 'https://changgi.github.io/evacbook/', '재난대비 계획 대장 판정', 'disaster response plan'],
      ['keycheck', 'https://changgi.github.io/keycheck/', '서고 출입·열쇠·순찰 대장 판정', 'door, key and patrol log'],
      ['assetcheck', 'https://changgi.github.io/assetcheck/', '공공 물품·자산 대장 판정', 'public asset register'],
      ['shelfmark', 'https://changgi.github.io/shelfmark/', '서고·서가 배치·이동 대장 판정', 'shelf movement ledger'],
      ['reachline', 'https://changgi.github.io/reachline/', '기록물 활용 실적 대장 판정', 'outreach record'],
      ['memorymark', 'https://changgi.github.io/memorymark/', '세계기록유산 등재 후보 대장 판정', 'nomination ledger'],
      ['ocrproof', 'https://changgi.github.io/ocrproof/', '디지털화 OCR 검수 대장 판정', 'OCR inspection ledger'],
      ['cascade', 'https://changgi.github.io/cascade/', '기관 비상연락망 연락 사슬 판정', 'emergency call chain'],
      ['perdiem', 'https://changgi.github.io/perdiem/', '출장 여비 정산 대장 판정', 'travel claim'],
      ['tenderline', 'https://changgi.github.io/tenderline/', '공공 입찰공고·개찰·낙찰 대장 판정', 'tender and award ledger'],
      ['budgetline', 'https://changgi.github.io/budgetline/', '세출예산 편성·집행·이월·불용 대장 판정', 'budget execution ledger'],
      ['propline', 'https://changgi.github.io/propline/', '공유재산 실태조사·대부료·변상금 판정', 'public property register'],
      ['certline', 'https://changgi.github.io/certline/', '기록물 열람·사본·인증 발급 대장 판정', 'copy issue ledger'],
      ['costline', 'https://changgi.github.io/costline/', '원가계산서 검산·이윤 재료비 제외 판정', 'cost estimate check'],
      ['untangle', 'https://changgi.github.io/untangle/', '이해충돌 신고·회피·기관장 조치 판정', 'conflict-of-interest register'],
      ['leaveline', 'https://changgi.github.io/leaveline/', '공무원 연가·병가·특별휴가 복무 대장 판정', 'leave and service register'],
      ['reprimand', 'https://changgi.github.io/reprimand/', '공무원 징계 의결·집행·시효 대장 판정', 'disciplinary register'],
      ['salvage', 'https://changgi.github.io/salvage/', '수해·침수 기록물 48시간 응급구조 대장 판정', 'flooded records salvage'],
      ['honorline', 'https://changgi.github.io/honorline/', '강사료·원고료 지급기준·원천징수 대장 검산', 'lecturer fee ledger'],
      ['giftgate', 'https://changgi.github.io/giftgate/', '청탁금지법 금품등 수수 판정·가액/명절 기간 계산', 'gift and money received'],
      ['cardline', 'https://changgi.github.io/cardline/', '업무추진비·법인카드 집행·분할/중복/심야/부적정업종 점검', 'corporate card spending'],
      ['policyfile', 'https://changgi.github.io/policyfile/', '정책실명제 대장 점검·책임관/일지/성과/공개 판정', 'policy file ledger'],
      ['dueline', 'https://changgi.github.io/dueline/', '세외수입 부과·고지·납기·체납·결손·수납 대사 점검', 'non-tax revenue ledger'],
      ['declarline', 'https://changgi.github.io/declarline/', '공직자 재산등록 기한·항목·심사·공개 점검', 'property register ledger'],
      ['safehold', 'https://changgi.github.io/safehold/', '안전보건관리체계·위험성평가·분기별 교육/위원회 점검', 'safety and health ledger'],
      ['floorbook', 'https://changgi.github.io/floorbook/', '국회·지방의회 요구자료·질의 대응 점검', 'house request ledger'],
      ['laurel', 'https://changgi.github.io/laurel/', '정부포상 추천·공적심사 점검', 'award recommendation ledger'],
      ['docket', 'https://changgi.github.io/docket/', '소송·심판 사건대장 점검', 'litigation case register'],
      ['orderline', 'https://changgi.github.io/orderline/', '인사 발령대장 점검', 'appointments register'],
      ['fleetbook', 'https://changgi.github.io/fleetbook/', '공무용 차량 운행일지 점검', 'official vehicle run log'],
      ['afterhours', 'https://changgi.github.io/afterhours/', '초과근무 인정시간 검산', 'overtime hours recount'],
      ['ratingline', 'https://changgi.github.io/ratingline/', '근무성적평정 대장 점검', 'performance-rating register'],
      ['structcheck', 'https://changgi.github.io/structcheck/', '시설물 안전점검 대장 점검', 'facilities inspection register'],
      ['hireline', 'https://changgi.github.io/hireline/', '공개채용 절차 대장 점검', 'public recruitment register'],
      ['revolvingline', 'https://changgi.github.io/revolvingline/', '퇴직공직자 취업심사 대장 점검', 'post-retirement employment register'],
      ['carbonline', 'https://changgi.github.io/carbonline/', '청사 에너지·온실가스 대장 점검', 'building energy register'],
      ['payline', 'https://changgi.github.io/payline/', '보수 지급 대장 검산', 'payroll register recount'],
      ['postline', 'https://changgi.github.io/postline/', '우편·등기 발송 대장 판정', 'mailing register'],
      ['infogate', 'https://changgi.github.io/infogate/', '행정정보 공동이용 대장 판정', 'shared-data register'],
      ['charterline', 'https://changgi.github.io/charterline/', '자치법규 입안·공포 대장 판정', 'charter register'],
      ['wastebook', 'https://changgi.github.io/wastebook/', '사업장 폐기물 대장 판정', 'waste register'],
      ['siteplan', 'https://changgi.github.io/siteplan/', '대지 규모 검산', 'site plan'],
      ['rndsettle', 'https://changgi.github.io/rndsettle/', '연구비 정산 검산', 'grant settlement'],
      ['inspectline', 'https://changgi.github.io/inspectline/', '행정조사 대장 점검', 'inspection register'],
      ['vigilbook', 'https://changgi.github.io/vigilbook/', '감염병 신고 대장 점검', 'notification register'],
      ['roadhold', 'https://changgi.github.io/roadhold/', '도로점용 대장 점검', 'occupation register'],
      ['signbook', 'https://changgi.github.io/signbook/', '옥외광고물 대장 점검', 'sign register'],
      ['domicile', 'https://changgi.github.io/domicile/', '주민등록 대장 점검', 'resident register'],
      ['kinship', 'https://changgi.github.io/kinship/', '가족관계등록 대장 점검', 'family register'],
      ['passline', 'https://changgi.github.io/passline/', '여권 대장 점검', 'passport register'],
      ['strata', 'https://changgi.github.io/strata/', '매장유산 대장 점검', 'buried-heritage register'],
      ['brokerline', 'https://changgi.github.io/brokerline/', '중개·거래신고 대장 점검', 'brokerage register'],
      ['wheelline', 'https://changgi.github.io/wheelline/', '자동차 등록·검사 대장 점검', 'vehicle register'],
      ['appealbook', 'https://changgi.github.io/appealbook/', '행정심판 대장 점검', 'appeal register'],
      ['furrow', 'https://changgi.github.io/furrow/', '농지전용 대장 점검', 'farmland register'],
    ] },
    { id: 'g5', ko: 'G5 · 허브·큐레이션', en: 'G5 · Hub & curation', items: [
      ['UC137 · public-ax', 'https://changgi.archives.ai.kr/public-ax.html', '공공AX 발제 허브', 'public-AX talk hub'],
      ['archive-tools-next', 'https://archive-tools-web.archives.ai.kr/examples/', '전시 영상 407개', '407 exhibit films']
    ] }
  ];

  /* 전시 점수는 목록에서 센다 — 항목을 더하면 표기가 따라온다 */
  var TOTAL = GROUPS.reduce(function (n, g) { return n + g.items.length; }, 0);

  var script = document.currentScript || (function () {
    var s = document.getElementsByTagName('script');
    return s[s.length - 1];
  })();
  var myGroup = (script && script.getAttribute('data-group')) || '';
  if (myGroup === 'hub') myGroup = 'g5';
  var fixedLang = (script && script.getAttribute('data-lang')) || '';

  function pickLang() {
    if (fixedLang === 'ko' || fixedLang === 'en') return fixedLang;
    var attrs = (document.documentElement.getAttribute('data-lang') || '').slice(0, 2);
    if (attrs === 'en' || attrs === 'ko') return attrs;
    var html = (document.documentElement.getAttribute('lang') || '').slice(0, 2);
    return html === 'en' ? 'en' : 'ko';
  }

  var css = [
    '#hubnav-root{position:fixed;right:16px;bottom:calc(16px + env(safe-area-inset-bottom));z-index:2147483000;',
    '--hn-bg:#fff;--hn-fg:#14110f;--hn-line:rgba(0,0,0,.16);--hn-hover:rgba(0,0,0,.06);',
    '--hn-cur:rgba(138,101,40,.14);--hn-acc:#8a6528;--hn-sep:rgba(0,0,0,.1);',
    'font-family:system-ui,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif}',
    '@media (prefers-color-scheme:dark){#hubnav-root{--hn-bg:#14171c;--hn-fg:#f2f3f5;--hn-line:rgba(255,255,255,.18);',
    '--hn-hover:rgba(255,255,255,.1);--hn-cur:rgba(214,178,106,.2);--hn-acc:#d6b26a;--hn-sep:rgba(255,255,255,.14)}}',
    'html[data-theme="light"] #hubnav-root{--hn-bg:#fff;--hn-fg:#14110f;--hn-line:rgba(0,0,0,.16);--hn-hover:rgba(0,0,0,.06);',
    '--hn-cur:rgba(138,101,40,.14);--hn-acc:#8a6528;--hn-sep:rgba(0,0,0,.1)}',
    'html[data-theme="dark"] #hubnav-root{--hn-bg:#14171c;--hn-fg:#f2f3f5;--hn-line:rgba(255,255,255,.18);--hn-hover:rgba(255,255,255,.1);',
    '--hn-cur:rgba(214,178,106,.2);--hn-acc:#d6b26a;--hn-sep:rgba(255,255,255,.14)}',
    '#hubnav-btn{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 15px;border-radius:3px;',
    'border:1px solid var(--hn-line);background:var(--hn-bg);color:var(--hn-fg);font-size:13px;font-weight:600;',
    'letter-spacing:.01em;cursor:pointer}',
    '#hubnav-btn:hover{border-color:var(--hn-acc);color:var(--hn-acc)}',
    '#hubnav-btn:focus-visible{outline:2px solid var(--hn-acc);outline-offset:2px}',
    '#hubnav-root{transition:opacity .2s ease,transform .2s ease}',
    '#hubnav-root[data-off="1"]{opacity:0;pointer-events:none;transform:translateY(10px)}',
    '#hubnav-panel{position:absolute;right:0;bottom:56px;width:min(90vw,360px);max-height:min(72vh,560px);overflow:auto;',
    '-webkit-overflow-scrolling:touch;background:var(--hn-bg);color:var(--hn-fg);border:1px solid var(--hn-line);border-radius:3px;',
    'box-shadow:0 18px 40px rgba(0,0,0,.20);padding:10px 10px 14px;display:none}',
    '#hubnav-panel[data-open="1"]{display:block}',
    '#hubnav-panel h4{margin:12px 8px 6px;font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;opacity:.6;color:var(--hn-fg)}',
    '#hubnav-panel h4.on{opacity:1;color:var(--hn-acc)}',
    '#hubnav-panel a{display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:44px;padding:6px 8px;',
    'border-radius:2px;text-decoration:none;color:inherit;font-size:13px;line-height:1.25}',
    '#hubnav-panel a:hover,#hubnav-panel a:focus-visible{background:var(--hn-hover)}',
    '#hubnav-panel a:focus-visible{outline:2px solid var(--hn-acc);outline-offset:-2px}',
    '#hubnav-panel a[aria-current="page"]{background:var(--hn-cur);font-weight:700}',
    '#hubnav-panel small{opacity:.6;font-size:11px;white-space:nowrap;text-align:right}',
    '#hubnav-panel .hubnav-back{margin-top:12px;border-top:1px solid var(--hn-sep);padding-top:8px;font-weight:700;color:var(--hn-acc)}',
    '@media (prefers-reduced-motion:reduce){#hubnav-btn{transition:none}}',
    '@media (max-width:640px){#hubnav-root{right:10px;bottom:calc(10px + env(safe-area-inset-bottom))}',
    '#hubnav-btn{padding:0 12px;font-size:13px;gap:6px}#hubnav-panel{width:min(92vw,340px)}}'
  ].join('');
  css += '#hubnav-btn,#hubnav-panel{touch-action:manipulation}';

  function build() {
    if (document.getElementById('hubnav-root')) return;
    var lang = pickLang();
    var style = document.createElement('style');
    style.id = 'hubnav-style';
    style.textContent = css;
    document.head.appendChild(style);

    var root = document.createElement('div');
    root.id = 'hubnav-root';
    root.setAttribute('data-lang', lang);

    var btn = document.createElement('button');
    btn.id = 'hubnav-btn';
    btn.type = 'button';
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-controls', 'hubnav-panel');
    var btnText = document.createElement('span');
    btnText.id = 'hubnav-btn-text';
    btn.appendChild(btnText);

    var panel = document.createElement('div');
    panel.id = 'hubnav-panel';
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-label', lang === 'en' ? 'Product suite' : '제품군');

    root.appendChild(panel);
    root.appendChild(btn);

    function currentTarget() {
      return location.hostname + location.pathname.replace(/\/index\.html$/, '/');
    }

    function render() {
      lang = pickLang();
      root.setAttribute('data-lang', lang);
      btnText.textContent = lang === 'en' ? 'Suite · ' + TOTAL : '제품군 · ' + TOTAL;
      panel.setAttribute('aria-label', lang === 'en' ? 'Product suite' : '제품군');
      panel.textContent = '';
      var here = currentTarget();
      var currentHeading = null;
      GROUPS.forEach(function (g) {
        var h = document.createElement('h4');
        var mine = g.id === myGroup;
        h.textContent = (mine ? '● ' : '') + (lang === 'en' ? g.en : g.ko);
        if (mine) { h.className = 'on'; currentHeading = h; }
        panel.appendChild(h);
        g.items.forEach(function (it) {
          var a = document.createElement('a');
          a.href = it[1];
          var target = it[1].replace(/^https?:\/\//, '');
          var cut = target.indexOf('?');
          if (cut >= 0) target = target.slice(0, cut);
          if (target === here || (target === location.hostname + '/' && here === location.hostname + '/')) {
            a.setAttribute('aria-current', 'page');
          }
          var name = document.createElement('span');
          name.textContent = it[0];
          var hint = document.createElement('small');
          hint.textContent = lang === 'en' ? it[3] : it[2];
          a.appendChild(name);
          a.appendChild(hint);
          panel.appendChild(a);
        });
      });
      var back = document.createElement('a');
      back.className = 'hubnav-back';
      back.href = 'https://changgi.archives.ai.kr/';
      var bn = document.createElement('span');
      bn.textContent = lang === 'en' ? 'Song Chang-gi portfolio · all ' + TOTAL : '송창기 포트폴리오 · 전시 ' + TOTAL + '점';
      var bs = document.createElement('small');
      bs.textContent = '↗';
      back.appendChild(bn);
      back.appendChild(bs);
      panel.appendChild(back);
      panel.__current = currentHeading;
    }

    function open(on) {
      panel.setAttribute('data-open', on ? '1' : '0');
      btn.setAttribute('aria-expanded', String(on));
      if (on) {
        var cur = panel.__current;
        if (cur) panel.scrollTop = Math.max(0, cur.offsetTop - 46);
        else panel.scrollTop = 0;
        var f = panel.querySelector('a');
        if (f) f.focus({ preventScroll: true });
      }
    }

    render();
    document.body.appendChild(root);

    btn.addEventListener('click', function () {
      open(panel.getAttribute('data-open') !== '1');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && panel.getAttribute('data-open') === '1') {
        open(false);
        btn.focus();
      }
    });
    document.addEventListener('click', function (e) {
      if (panel.getAttribute('data-open') !== '1') return;
      if (!root.contains(e.target)) open(false);
    });

    /* 전시장처럼 같은 목록을 이미 화면에 펼친 구간에서는 버튼을 비켜 둔다 */
    var hideZone = document.querySelector('[data-hubnav-hide]');
    if (hideZone && window.IntersectionObserver) {
      new IntersectionObserver(function (entries) {
        var on = entries[entries.length - 1].isIntersecting;
        root.setAttribute('data-off', on ? '1' : '0');
        if (on && panel.getAttribute('data-open') === '1') open(false);
      }, { threshold: 0 }).observe(hideZone);
    }

    /* 포트폴리오처럼 페이지 안에서 언어를 바꾸는 곳에 맞춰 목록도 다시 그린다 */
    if (window.MutationObserver) {
      new MutationObserver(function () { render(); })
        .observe(document.documentElement, { attributes: true, attributeFilter: ['data-lang', 'lang'] });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', build);
  } else {
    build();
  }
})();
