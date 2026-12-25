---
name: verify
description: "kofiu-ai-lecture-2026 변경이 실제로 동작하는지 E2E로 확인한다. 정적 서버를 띄워 포털·하네스·publish-gate.js 응답을 실제로 받고, 문서 동기화·언어 부트·게이트 자기시험을 돌려 수치 목표와 비교한다. 테스트·타입 검사만으로 통과라고 말하지 않는다."
---

# verify — 실제로 돌려서 확인한다

변경을 끝냈다고 말하기 전에 이 스킬을 쓴다. 절차와 수치는 같은 폴더의 `verify.recipe.json` 에 있다.

## 규칙

1. 레시피의 `build` → `launch` → `checks` 순서대로 **실제로 실행**한다. 단위 테스트 · 타입 검사만으로 대신하지 않는다.
2. 한 번에 돌리려면: `python3 <툴킷>/skills/agentic-repo-standard/scripts/repo_standard.py run --project . --out out/ars/verify`
3. **건너뜀(skip)은 통과가 아니다.** 서버가 안 떴거나 확인을 못 했으면 FAIL 로 보고한다.
4. `budgets` 의 숫자 목표(예: `ready_ms`)를 넘으면 FAIL 이다. 못 잰 목표(`ci_p90_minutes`)는 «못 쟀다» 고 적고 통과로 세지 않는다.
5. 실패하면 고치고 `checks` 를 다시 돌린다. 결과는 `verify-report.json` 에 남는다.

## 이 저장소에서 확인하는 것

- 정적 서버를 띄워 `/index.html` · `/harness/index.html` · `/harness/assets/publish-gate.js` 가 200 인지 받는다.
- `scripts/verify_doc_sync.py --gate` — 문서 수치(장표 47 · 검색 234 · 프롬프트 12 · lang-boot 20면)가 실물과 같은지.
- `scripts/check_lang_boot.py --list` — 국·영문 면 20개 모두 언어 부트가 있는지.
- `scripts/gate_selftest.py` — 게이트가 결함 주입에서 실제로 멈추는지.
- `.doc` 생성기를 고쳤으면 `kofiu-harness/tests/test_doc_publish_gate.py` 도 함께 돌려 배선 5건과 JS 게이트를 확인한다.

## 수치 목표

`budgets` 는 레시피를 고칠 때만 바꾼다. 바꾸면 이유를 한 줄 적는다.
