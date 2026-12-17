#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-18 하네스 검사 수 — 516 → **527** (전 표면 · 실측)

왜 527인가
  캠코(한국자산관리공사) 프리셋을 브라우저↔CLI 교차검증(`test_browser_cli_parity.py`)에 넣어
  그 스위트가 28 → 32검사가 됐다. 같은 환경에서 통합 테스트를 그대로 돌린 값이다.

      46 + 41 + 37 + 32 + 121 + 46 + 26 + 47 + 17 + 14 + 58 + 42 = 527  (suite 12종 · 실패 0 · 건너뜀 0)
      `--fast --edge` 까지 돌리면 527 + 171 = 698
      자산(강의 저장소)이 없는 깨끗한 클론은 402 (브라우저·프리셋 3개 suite SKIP)

  516 은 12-17 값이고, 그 안의 55·38 은 58(발행 게이트)·42(캠코) 로 늘어난 실측과 어긋나 있었다.

    python3 tools/sync_counts_527_20261218.py            # 적용
    python3 tools/sync_counts_527_20261218.py --check    # 남은 옛 수치만 보고(고치지 않음)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NUM = re.compile(r"(?<![0-9])(516|687)(?![0-9])")
NEW = {"516": "527", "687": "698"}

# 516 · 687 이 전부 '하네스 검사 수'인 파일 — 통째로 바꾼다.
SIMPLE = [
    "index.html",
    "en/index.html",
    "faq/index.html",
    "quiz/index.html",
    "harness/index.html",
    "harness/en.html",
    "harness/en_body.html",
    "harness/visual-guide.html",
    "harness/docs-EXTENDING_FOR_YOUR_AGENCY.html",
    "lecture_deck.html",
    "presenter/deck-data.js",
    "presenter/qa-data.js",
    "i18n.js",
    "docs/claims.json",
    "docs/fact-label/fact-label.json",
    "docs/fact-label/fact-label.md",
    "docs/fact-label/fact-label.embed.html",
    "assets/search-index.js",
    "tools/build_search_index.py",
    "qa_portal_v30.py",
]

# README.md — 날짜별 기록(2026-12-17 (3))은 그때 값 그대로 둔다.
README_HISTORY = ("## 2026-12-17 (3)", "## 2026-12-17 (2)")

# 구조가 있는 자리 — 합계 줄·표 행은 숫자를 따로 맞춘다.
SPECIAL = [
    ("faq/index.html",
     ("46+41+37+28+121+46+26+47+17+14+55+38 = 516",
      "46+41+37+32+121+46+26+47+17+14+58+42 = 527")),
    ("faq/index.html",
     ('<tr><td><code>test_browser_cli_parity.py</code></td><td class="num">28</td>',
      '<tr><td><code>test_browser_cli_parity.py</code></td><td class="num">32</td>')),
    ("faq/index.html",
     ('<tr><td><code>test_doc_publish_gate.py</code></td><td class="num">55</td>',
      '<tr><td><code>test_doc_publish_gate.py</code></td><td class="num">58</td>')),
    ("faq/index.html",
     ('<tr><td><code>test_agency_presets_kamco.py</code></td><td class="num">38</td>',
      '<tr><td><code>test_agency_presets_kamco.py</code></td><td class="num">42</td>')),
    ("harness/docs-EXTENDING_FOR_YOUR_AGENCY.html",
     ("브라우저↔CLI 28 +", "브라우저↔CLI 32 +")),
    ("harness/docs-EXTENDING_FOR_YOUR_AGENCY.html",
     ("발행 게이트 55 + 공공기관 프리셋 38)", "발행 게이트 58 + 공공기관 프리셋 42)")),
    ("harness/index.html",
     ("브라우저↔CLI 교차검증 28 ·", "브라우저↔CLI 교차검증 32 ·")),
    ("README.md",
     ("46 + 41 + 37 + 28 + 121 + 46 + 26 + 47 + 17 + 14 + 55 + 38 = **516**",
      "46 + 41 + 37 + 32 + 121 + 46 + 26 + 47 + 17 + 14 + 58 + 42 = **527**")),
]


def swap(text: str) -> tuple[str, int]:
    n = 0

    def rep(m):
        nonlocal n
        n += 1
        return NEW[m.group(1)]

    return NUM.sub(rep, text), n


def fix(path: Path, check_only: bool) -> int:
    src = path.read_text(encoding="utf-8")
    lines = src.splitlines(keepends=True)
    out, n, inside = [], 0, False
    for line in lines:
        if path.name == "README.md":
            if line.startswith(README_HISTORY[0]):
                inside = True
            elif line.startswith(README_HISTORY[1]):
                inside = False
        if inside:
            out.append(line)
            continue
        new, c = swap(line)
        out.append(new)
        n += c
    text = "".join(out)
    if not check_only and text != src:
        path.write_text(text, encoding="utf-8")
    return n


def main() -> int:
    check_only = "--check" in sys.argv
    problems = []

    for name, (old, new) in SPECIAL:
        p = ROOT / name
        src = p.read_text(encoding="utf-8")
        if old in src:
            if not check_only:
                p.write_text(src.replace(old, new), encoding="utf-8")
            print(f"{name}: 구조 1곳")
        else:
            problems.append(f"  ! {name}: 「{old[:56]}…」 를 찾지 못함")

    total = 0
    for name in SIMPLE + ["README.md"]:
        p = ROOT / name
        if not p.exists():
            problems.append(f"  ! {name} 없음")
            continue
        n = fix(p, check_only)
        total += n
        print(f"{name}: {n}곳")

    print(f"\n합계 {total}곳 · 516→527 / 687→698")
    if problems:
        print("\n확인 필요:")
        problems and print("\n".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
