#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-17 수치·동선 동기화 — 포털·영문판·쇼케이스·퀴즈·FAQ·하네스 면.

바뀐 것
  · 덱 33장 → **34장**(11장 포피 신설) : 장수·쪽수·PDF 이름·인쇄 본문 장수
  · kofiu-harness 검사 417 → **357** (오늘 `python3 scripts/run_all_tests.py` 실측 합계)
  · 통합 검색 인덱스 205 → **206** (장표 한 장이 늘어 장표 항목 +1)
  · 커리큘럼 모듈별 장 번호(02…31 → 새 번호)와 포피 장 추가
  · docs/mobile-csv.html · docs/onboarding.html 로 가는 링크를 포털·실습·하네스·README 에 연결

    python3 tools/sync_counts_20261217.py            # 적용
    python3 tools/sync_counts_20261217.py --check    # 남은 옛 수치만 보고(고치지 않음)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 파일별 (옛 문자열, 새 문자열, 기대 개수) — 기대 개수는 적용 전 등장 횟수
EDITS: dict[str, list[tuple[str, str, int | None]]] = {}

EDITS["index.html"] = [
    ("33장", "34장", None),
    ("33쪽", "34쪽", 2),
    ("화이트 본문 28장", "화이트 본문 29장", 1),
    ("화이트 본문 28 ·", "화이트 본문 29 ·", 1),
    ("전체강의안_33장.pdf", "전체강의안_34장.pdf", None),
    ("417/417", "357/357", None),
    ("테스트 417개", "테스트 357개", None),
    ("417 검사", "357 검사", None),
    ("<b>417</b>", "<b>357</b>", 1),
    ("통합 검색 인덱스 205항목", "통합 검색 인덱스 206항목", 1),
    ('<span class="val">205 항목</span>', '<span class="val">206 항목</span>', 1),
    ("장표 33 · 페이지 절 86 · 자료 11 · 도구·용어 75 · 2026-12-16",
     "장표 34 · 페이지 절 86 · 자료 11 · 도구·용어 75 · 2026-12-17", 1),
    ("assets/search-index.js?v=2026-12-12", "assets/search-index.js?v=2026-12-17", 1),
]

EDITS["en/index.html"] = [
    ("Korean keynote deck (33 slides)", "Korean keynote deck (34 slides)", 1),
    ("Slide 01 / 32 · clean modern light theme", "Slide 01 / 34 · clean modern light theme", 1),
    ('<b class="mono">32</b><span>slides in the keynote</span>', '<b class="mono">34</b><span>slides in the keynote</span>', 1),
    ('<b class="mono">417</b><span>regression checks passing</span>', '<b class="mono">357</b><span>regression checks passing</span>', 1),
    ("417 regression checks", "357 regression checks", 1),
    ('<span class="tag">Modules 01–02 · slides 02–06</span>', '<span class="tag">Modules 01–02 · slides 02–11</span>', 1),
    ('<span class="tag">Module 03 · slides 07–09</span>', '<span class="tag">Module 03 · slides 13–15</span>', 1),
    ('<span class="tag">Modules 04–05 · slides 10–24</span>', '<span class="tag">Modules 04–05 · slides 17–34</span>', 1),
]

EDITS["showcase.html"] = [
    ('data-frame="204항목"', 'data-frame="206항목"', 1),
    ("<h3>배포 — 검색 인덱스 204항목</h3>", "<h3>배포 — 검색 인덱스 206항목</h3>", 1),
    ('data-jump="204">204항목 · 배포', 'data-jump="206">206항목 · 배포', 1),
    ("assert index.check()          # 204항목 최신", "assert index.check()          # 206항목 최신", 1),
    ("인덱스 204항목 일치 · 한글 잔존 0", "인덱스 206항목 일치 · 한글 잔존 0", 1),
    ("slides 32 · runs 32 · OUT OF BOUNDS 0 · TEXT OVERFLOW 0 · 인덱스 204항목 일치",
     "slides 34 · runs 34 · OUT OF BOUNDS 0 · TEXT OVERFLOW 0 · 인덱스 206항목 일치", 1),
    ("31장", "34장", None),
    ("32장", "34장", None),
]

EDITS["quiz/index.html"] = [
    ("417/417", "357/357", None),
    ("417개", "357개", None),
]

EDITS["harness/index.html"] = [
    ("417/417", "357/357", None),
    ("417개 테스트", "357개 테스트", None),
    ("검사 417개", "검사 357개", None),
]

EDITS["harness/en_body.html"] = [
    ("417/417", "357/357", None),
]

EDITS["harness/visual-guide.html"] = [
    ("회귀 검사 417개", "회귀 검사 357개", 3),
]

EDITS["i18n.js"] = [
    ("417/417", "357/357", None),
    ("테스트 417개", "테스트 357개", None),
    ("417개", "357개", None),
    ("417 검사", "357 검사", None),
    ("회귀 417", "회귀 357", None),
    ("검사 417개", "검사 357개", None),
]

# FAQ — 검사 구성 표를 오늘 실측(스위트 8종 합 357)으로 다시 적는다
FAQ_OLD_ROWS = """              <tr><td><code>test_expectations.py</code></td><td class="num">46</td><td>기관별 정규화·날짜 6형식·금액 표기·기준선</td></tr>
              <tr><td><code>test_rules_r9_r13.py</code></td><td class="num">41</td><td>R9~R13 임계·경계값</td></tr>
              <tr><td><code>test_run_full_audit.py</code></td><td class="num">37</td><td>산출물 형식·요약 수치·리포트·CLI 자기검증</td></tr>
              <tr><td><code>test_browser_cli_parity.py</code></td><td class="num">20</td><td>브라우저 ↔ CLI 경보 1:1 · 가상 생성기</td></tr>
              <tr><td><code>test_mask_pii.py</code></td><td class="num">121</td><td>개인정보 마스킹 6유형·가명 일관성·누출 0건·<b> 역복원 왕복</b>(경계·긴 토큰 우선)·<b>엑셀 다중 시트 왕복</b></td></tr>
              <tr><td><code>test_masker_parity.py</code></td><td class="num">46</td><td>브라우저 ↔ CLI 마스킹·역복원 1:1 · 엑셀 다운로드 · <b>#masker↔#analyzer 직결</b> · 0바이트</td></tr>"""
FAQ_NEW_ROWS = """              <tr><td><code>test_expectations.py</code></td><td class="num">46</td><td>기관별 정규화·날짜 6형식·금액 표기·기준선</td></tr>
              <tr><td><code>test_rules_r9_r13.py</code></td><td class="num">41</td><td>R9~R13 임계·경계값</td></tr>
              <tr><td><code>test_run_full_audit.py</code></td><td class="num">37</td><td>산출물 형식·요약 수치·리포트·CLI 자기검증</td></tr>
              <tr><td><code>test_mask_pii.py</code></td><td class="num">121</td><td>개인정보 마스킹 6유형·가명 일관성·누출 0건·<b> 역복원 왕복</b>(경계·긴 토큰 우선)·<b>엑셀 다중 시트 왕복</b></td></tr>
              <tr><td><code>test_windows_compat.py</code></td><td class="num">26</td><td>Windows 네이티브 경로·UTF-8 콘솔·줄바꿈</td></tr>
              <tr><td><code>test_benchmark_pii.py</code></td><td class="num">17</td><td>마스킹 정밀도·재현율·과잉 가림 실측</td></tr>
              <tr><td><code>test_local_llm.py</code></td><td class="num">14</td><td>망분리 로컬 sLLM 연결·원격 거부</td></tr>
              <tr><td><code>test_doc_publish_gate.py</code></td><td class="num">55</td><td>발행 게이트 — 교정·교열·AI투·문서 서식·조판</td></tr>"""
EDITS["faq/index.html"] = [
    (FAQ_OLD_ROWS, FAQ_NEW_ROWS, 1),
    ("46+41+37+28+121+46+51+47 = 417", "46+41+37+121+26+17+14+55 = 357", 1),
    ("417개", "357개", None),
    ("417 검사", "357 검사", None),
    ("검사 417", "검사 357", None),
]


def apply(path: Path, rules, check_only: bool) -> list[str]:
    src = path.read_text(encoding="utf-8")
    out = src
    notes = []
    for old, new, want in rules:
        n = out.count(old)
        if want is not None and n != want:
            notes.append(f"  ! {path.name}: 「{old[:40]}」 {n}회 (기대 {want})")
        if old in new:
            out = out.replace(old, new)
        elif n:
            out = out.replace(old, new)
    if not check_only and out != src:
        path.write_text(out, encoding="utf-8")
    return notes


def main() -> int:
    check_only = "--check" in sys.argv
    total = 0
    for name, rules in EDITS.items():
        p = ROOT / name
        if not p.exists():
            print(f"  - {name} 없음")
            continue
        notes = apply(p, rules, check_only)
        before = p.read_text(encoding="utf-8")
        total += len(notes)
        print(f"{name}: {'검사' if check_only else '적용'}")
        for n in notes:
            print(n)
    # 적용 뒤 남은 옛 표기
    print("\n--- 남은 417 / 204 / 33장 (사람이 확인할 자리)")
    for name in EDITS:
        p = ROOT / name
        if not p.exists():
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"\b417\b|\b204항목\b|33장|/ 32\b", line):
                print(f"  {name}:{i}: {line.strip()[:130]}")
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
