#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-17 (3) 하네스 검사 수 통일 — 357 / 417 → **516**.

왜 516인가
  `kofiu-harness` 최신 main(`394f227`, 2026-12-17)와 `kofiu-ai-lecture-2026`를 나란히 두고
  `python3 scripts/run_all_tests.py --fast` 를 그대로 돌린 값이다.

      46 + 41 + 37 + 28 + 121 + 46 + 26 + 47 + 17 + 14 + 55 + 38 = 516  (suite 12종 · 실패 0 · 건너뜀 0)
      `--fast --edge` 까지 돌리면 516 + 171 = 687

  357은 캠코 프리셋(+38) 이전 값, 417은 그 전 값이라 둘 다 지금 실측이 아니다.
  (`kofiu-harness` `scripts/doc_sync_facts.json` 도 526·357·417을 stale 로 잡는다.)

    python3 tools/sync_counts_516_20261217.py            # 적용
    python3 tools/sync_counts_516_20261217.py --check    # 남은 옛 수치만 보고(고치지 않음)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NUM = re.compile(r"(?<![0-9])(357|417)(?![0-9])")
NEW = "516"

# 357 · 417 이 전부 '하네스 검사 수'인 파일 — 통째로 바꾼다. 값은 적용 전 등장 횟수.
SIMPLE: dict[str, int] = {
    "index.html": 13,
    "en/index.html": 2,
    "faq/index.html": 10,          # 합계 줄(1곳)은 아래 특수 규칙이 먼저 바꾼다
    "quiz/index.html": 10,
    "harness/index.html": 7,
    "harness/en.html": 4,
    "harness/en_body.html": 4,
    "harness/visual-guide.html": 5,
    "harness/docs-EXTENDING_FOR_YOUR_AGENCY.html": 0,   # 아래 특수 규칙이 전부 처리
    "lecture_deck.html": 8,
    "presenter/deck-data.js": 3,
    "presenter/qa-data.js": 7,
    "i18n.js": 18,
    "docs/claims.json": 3,
    "docs/fact-label/fact-label.json": 6,
    "docs/fact-label/fact-label.md": 3,
    "docs/fact-label/fact-label.embed.html": 3,
    "assets/search-index.js": 9,
    "assets/video/kofiu-hualong.srt": 2,
    "tools/cinema-kinetic-harness/presets/kofiu-hualong.json": 2,
    "agency-presets/kofiu.json": 1,
    "harness/assets/agency-presets.js": 1,
    "qa_portal_v30.py": 2,
    "tools/build_search_index.py": 7,
}

# FAQ 검사 구성 표 — 스위트 12종 실측으로 다시 적는다.
FAQ_OLD = """              <tr><td><code>test_expectations.py</code></td><td class="num">46</td><td>기관별 정규화·날짜 6형식·금액 표기·기준선</td></tr>
              <tr><td><code>test_rules_r9_r13.py</code></td><td class="num">41</td><td>R9~R13 임계·경계값</td></tr>
              <tr><td><code>test_run_full_audit.py</code></td><td class="num">37</td><td>산출물 형식·요약 수치·리포트·CLI 자기검증</td></tr>
              <tr><td><code>test_mask_pii.py</code></td><td class="num">121</td><td>개인정보 마스킹 6유형·가명 일관성·누출 0건·<b> 역복원 왕복</b>(경계·긴 토큰 우선)·<b>엑셀 다중 시트 왕복</b></td></tr>
              <tr><td><code>test_windows_compat.py</code></td><td class="num">26</td><td>Windows 네이티브 경로·UTF-8 콘솔·줄바꿈</td></tr>
              <tr><td><code>test_benchmark_pii.py</code></td><td class="num">17</td><td>마스킹 정밀도·재현율·과잉 가림 실측</td></tr>
              <tr><td><code>test_local_llm.py</code></td><td class="num">14</td><td>망분리 로컬 sLLM 연결·원격 거부</td></tr>
              <tr><td><code>test_doc_publish_gate.py</code></td><td class="num">55</td><td>발행 게이트 — 교정·교열·AI투·문서 서식·조판</td></tr>"""

FAQ_NEW = """              <tr><td><code>test_expectations.py</code></td><td class="num">46</td><td>기관별 정규화·날짜 6형식·금액 표기·기준선</td></tr>
              <tr><td><code>test_rules_r9_r13.py</code></td><td class="num">41</td><td>R9~R13 임계·경계값</td></tr>
              <tr><td><code>test_run_full_audit.py</code></td><td class="num">37</td><td>산출물 형식·요약 수치·리포트·CLI 자기검증</td></tr>
              <tr><td><code>test_browser_cli_parity.py</code></td><td class="num">28</td><td>브라우저 ↔ CLI 경보 1:1 · 가상 생성기</td></tr>
              <tr><td><code>test_mask_pii.py</code></td><td class="num">121</td><td>개인정보 마스킹 6유형·가명 일관성·누출 0건·<b> 역복원 왕복</b>(경계·긴 토큰 우선)·<b>엑셀 다중 시트 왕복</b></td></tr>
              <tr><td><code>test_masker_parity.py</code></td><td class="num">46</td><td>브라우저 ↔ CLI 마스킹·역복원 1:1 · 엑셀 다운로드 · <b>#masker↔#analyzer 직결</b> · 0바이트</td></tr>
              <tr><td><code>test_windows_compat.py</code></td><td class="num">26</td><td>Windows 네이티브 경로·UTF-8 콘솔·줄바꿈</td></tr>
              <tr><td><code>test_agency_presets.py</code></td><td class="num">47</td><td>타 기관 프리셋 3종(관세청·공정위·기준선)</td></tr>
              <tr><td><code>test_benchmark_pii.py</code></td><td class="num">17</td><td>마스킹 정밀도·재현율·과잉 가림 실측</td></tr>
              <tr><td><code>test_local_llm.py</code></td><td class="num">14</td><td>망분리 로컬 sLLM 연결·원격 거부</td></tr>
              <tr><td><code>test_doc_publish_gate.py</code></td><td class="num">55</td><td>발행 게이트 — 교정·교열·AI투·문서 서식·조판</td></tr>
              <tr><td><code>test_agency_presets_kamco.py</code></td><td class="num">38</td><td>공공기관 프리셋(한국자산관리공사 · 국유재산·압류재산)</td></tr>"""

# 확장 가이드 — 날짜가 붙은 이력 줄과 푸터
EXT_OLD_BREAKDOWN = ("<em>작성 2026-12-03 · kofiu-harness v1.5 · 검사 417개(6개 기관 46 + R9~R13 41 + 원커맨드 CLI 37 + "
                     "브라우저↔CLI 20 + PII 마스킹 121(엑셀 왕복 포함) + 마스킹 교차검증 46 + 실습 미션·v31 확인서 36)</em>")
EXT_NEW_BREAKDOWN = ("<em>작성 2026-12-03 · 갱신 2026-12-17 · 검사 516개(6개 기관 46 + R9~R13 41 + 원커맨드 CLI 37 + "
                     "브라우저↔CLI 28 + PII 마스킹 121 + 마스킹 교차검증 46 + Windows 26 + 타 기관 프리셋 47 + "
                     "실측 벤치마크 17 + 로컬 sLLM 14 + 발행 게이트 55 + 공공기관 프리셋 38)</em>")

README_OLD_LINE162 = ("- **수치 동기화(실측)** — `kofiu-harness` `python3 scripts/run_all_tests.py` = **357개**(스위트 8종: 46·41·37·121·26·17·14·55, 0 실패). "
                      "포털·덱 퀴즈·FAQ·하네스·영문판·i18n 사전의 `417` 표기를 357로 바꾸고, FAQ 검사 구성 표도 실측 스위트로 다시 적었습니다. "
                      "`--edge`까지 돌리면 **528개**(+171 엣지 스트레스). (`--verify` 단독은 122개 — 종전과 같습니다.)")

README_NEW_LINE162 = ("- **수치 동기화(실측)** — `kofiu-harness` `python3 scripts/run_all_tests.py` = **357개**(스위트 8종: 46·41·37·121·26·17·14·55, 0 실패). "
                      "포털·덱 퀴즈·FAQ·하네스·영문판·i18n 사전의 `417` 표기를 357로 바꾸고, FAQ 검사 구성 표도 실측 스위트로 다시 적었습니다. "
                      "`--edge`까지 돌리면 **528개**(+171 엣지 스트레스). (`--verify` 단독은 122개 — 종전과 같습니다.)\n"
                      "  → 같은 날 (3)에서 **516개**로 다시 맞췄습니다(캠코 프리셋 38검사 포함 · 스위트 12종 · `--edge` 687). 아래 「2026-12-17 (3)」 참조.")

SPECIAL: dict[str, list[tuple[str, str, int]]] = {
    "faq/index.html": [
        (FAQ_OLD, FAQ_NEW, 1),
        ("46+41+37+121+26+17+14+55 = 357", "46+41+37+28+121+46+26+47+17+14+55+38 = 516", 1),
    ],
    "harness/docs-EXTENDING_FOR_YOUR_AGENCY.html": [
        (EXT_OLD_BREAKDOWN, EXT_NEW_BREAKDOWN, 1),
        ("2026-12-11 갱신(검사 417개)", "2026-12-17 갱신(검사 516개)", 1),
        ("기관 프로파일·탐지 규칙·표본 교체, 검사 417개.", "기관 프로파일·탐지 규칙·표본 교체, 검사 516개.", 1),
        ("경보 23건 · 위험도 100 · 검사 417개 통과</strong>", "경보 23건 · 위험도 100 · 검사 516개 통과</strong>", 1),
    ],
    "README.md": [
        (README_OLD_LINE162, README_NEW_LINE162, 1),
    ],
}


def fix_numbers(path: Path, want: int | None, check_only: bool) -> tuple[int, str | None]:
    src = path.read_text(encoding="utf-8")
    out, n = NUM.subn(NEW, src)
    note = None
    if want is not None and n != want:
        note = f"  ! {path}: {n}곳 (기대 {want})"
    if not check_only and out != src:
        path.write_text(out, encoding="utf-8")
    return n, note


def apply_special(name: str, rules, check_only: bool) -> list[str]:
    p = ROOT / name
    src = p.read_text(encoding="utf-8")
    out = src
    notes = []
    for old, new, want in rules:
        n = out.count(old)
        if n != want:
            notes.append(f"  ! {name}: 「{old[:48]}…」 {n}곳 (기대 {want})")
        out = out.replace(old, new)
    if not check_only and out != src:
        p.write_text(out, encoding="utf-8")
    return notes


def main() -> int:
    check_only = "--check" in sys.argv
    problems: list[str] = []
    total = 0

    # 구조가 있는 자리(표·합계 줄·날짜 이력)를 먼저 바꾸고, 그다음 남은 숫자를 일괄 치환한다.
    for name, rules in SPECIAL.items():
        p = ROOT / name
        if not p.exists():
            print(f"  - {name} 없음")
            continue
        notes = apply_special(name, rules, check_only)
        problems += notes
        print(f"{name}: 특수 규칙 {len(rules)}개")

    for name in SIMPLE:
        p = ROOT / name
        if not p.exists():
            print(f"  - {name} 없음")
            continue
        n, note = fix_numbers(p, SIMPLE[name], check_only)
        total += n
        if note:
            problems.append(note)
        print(f"{name}: {n}곳")

    print("\n--- 남은 357 / 417 (맥락 확인 필요)")
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or p.suffix not in {".html", ".py", ".md", ".js", ".json", ".txt", ".srt", ".xml"}:
            continue
        s = str(p)
        if "/node_modules/" in s or "/.git/" in s or "/assets/vendor/" in s:
            continue
        try:
            t = p.read_text(encoding="utf-8")
        except Exception:
            continue
        for i, line in enumerate(t.splitlines(), 1):
            if NUM.search(line):
                print(f"  {p.relative_to(ROOT)}:{i}: {line.strip()[:120]}")

    if problems:
        print("\n기대 개수와 다른 자리:")
        for n in problems:
            print(n)
    return 1 if problems and not check_only else 0


if __name__ == "__main__":
    raise SystemExit(main())
