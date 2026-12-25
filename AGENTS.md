# 에이전트 공통 규칙

<!-- agentic-repo-standard:start -->
## 원칙 문서와 verify (먼저 읽을 것)

판단이 갈리면 아래 문서가 기준이다. 새 기능 · 버그 수정 전에 읽는다.

- `docs/PRODUCT.md` — 무엇을 왜 만드는가, 하지 않는 것, 성공 지표
- `DESIGN.md` — 색 · 글꼴 · 간격 · 컴포넌트 · 접근성 규칙 (`design-md` 스킬)
- `docs/SECURITY.md` — 자산 · 행위자 · 신뢰 경계 · 위협(STRIDE) · 비밀 관리
- `.claude/skills/verify/SKILL.md` — 끝내기 전에 `verify.recipe.json` 대로 **실제로 실행**해 확인한다. 건너뜀은 통과가 아니다.
<!-- agentic-repo-standard:end -->

## 저장소 구조 (요점)

- 정적 포털 — `index.html`(포털) · `lecture_deck.html`(장표 47장) · `presenter/`(발표자 콘솔) · `practice/` · `quiz/` · `en/`(영문)
- 브라우저 하네스 — `harness/index.html` + `harness/assets/*.js`(마스킹·STR 분석·문서 4종 생성기·`publish-gate.js`) · `harness/assets/vendor/`
- 문서·수치 — `README.md` · `docs/`(사실 라벨·철회 기록·준비도) · `llms.txt` · `prompts/`(12종)
- 검사 — `.github/workflows/portal-check.yml`(언어 부트 · 패처 · 게이트 자기시험 · 문서 동기화)

## 자주 쓰는 명령

```bash
python3 scripts/verify_doc_sync.py --gate      # 문서 수치 ↔ 실물 4/4
python3 scripts/check_lang_boot.py --list      # 국·영문 20면 언어 부트
python3 scripts/gate_selftest.py               # 게이트 결함 주입 자기시험
python3 ../kofiu-harness/tests/test_doc_publish_gate.py   # 발행 게이트 회귀(형제 저장소 필요)
```

- `.doc` 생성기를 건드리면 `gateDoc(` 배선과 `harness/index.html` 의 `<script src="assets/publish-gate.js">` 를 함께 확인한다.
- 하네스 입력은 브라우저 밖으로 내보내지 않는다 — 네트워크 호출(`fetch` · `XMLHttpRequest` · `sendBeacon`)을 새로 넣지 않는다.
- 커밋 전 비밀키·개인정보를 확인한다. 공개해도 되는 값만 `.repo-guard-allow.json` 에 이유와 함께 적는다.
