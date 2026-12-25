# 주간 유지보수 (WEEKLY_MAINTENANCE.md)

> 매주 한 번, 사람이 아니라 **에이전트가 돌려도 되는** 점검 목록. 결과는 숫자로 적는다(예: "95 → 88 KB").
> 규칙: 읽고 재는 것만 자동으로 한다. **커밋 · 푸시 · 배포 · 삭제는 사람의 승인 뒤에** 한다.
> 최종 갱신: 2026-12-25

## 체크리스트

- [ ] **죽은 코드(dead code)** — `harness/assets/*.js` 에서 어느 페이지도 `<script>` 로 부르지 않는 파일 · 아무도 부르지 않는 함수 개수 (기준: 0)
- [ ] **안 쓰는 의존성** — `assets/vendor/` 패키지 목록과 각 페이지의 실제 참조 수, CDN 링크 만료 여부
- [ ] **불안정 테스트(flaky)** — `gate_selftest.py` · `check_lang_boot.py` · `verify_doc_sync.py --gate` 를 3번 돌려 결과가 바뀌는 항목 표시
- [ ] **CI 시간** — `portal-check` 최근 10회 실행 시간(초)과 실패 횟수, 지난주 대비 증감
- [ ] **번들 · 저장소 용량** — 저장소 `.git` 크기, 1MB 넘는 파일 TOP 5, `deliverables/`·`downloads/` 증가분
- [ ] **문서 최신화** — README · `docs/PRODUCT.md` · `DESIGN.md` · `docs/SECURITY.md` 의 숫자(장표 47장 · 검색 234항목 · 프롬프트 12종 · 하네스 검사 527)가 실물과 같은가 (`verify_doc_sync.py --gate`)
- [ ] **의존성 · 보안** — GitHub Actions 의 취약점 경고, 노출된 비밀 키 0건(`repo_standard.py lint` RS-10), 외부 링크 `rel="noopener"` 누락 0건
- [ ] **남겨 둔 표시** — 추적 중인 파일의 TODO · FIXME · 임시 주석 개수와 늘어난 것
- [ ] **하네스 게이트 신선도** — `harness/assets/publish-gate.js` 와 4개 .doc 생성기의 `gateDoc(` 배선, `test_doc_publish_gate.py` 실패 0건
- [ ] **표준 점검** — `repo_standard.py lint` 100점 · `run` PASS, `verify-report.json` 의 못 잰 예산 목록 확인

## 보고 형식

| 항목 | 지난주 | 이번 주 | 조치(했나 / 사람이 정할 것) |
|---|---|---|---|
| 예: CI portal-check 초 | 34 | 17 | 정상 |
| 예: 저장소 용량 MB | 182 | 184 | 사람이 정할 것 |
