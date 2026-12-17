#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-18 장수 표기 동기화 — 35장 → **36장** (전 표면)

33장 「의도적 마찰」을 넣어 덱이 36장이 됐다. 장수를 적어 둔 모든 표면을 한 번에 맞춘다.

    python3 tools/sync_slidecount_36_20261218.py            # 적용
    python3 tools/sync_slidecount_36_20261218.py --check    # 남은 옛 표기만 보고(고치지 않음)

· README 는 날짜별 기록(## 2026-12-18 ~ ## 실행) 안의 옛 값을 그대로 둔다.
· "30쪽"·"화이트 본문 30"은 인쇄용 PDF 분모(섹션 표지 5장 제외)라 31로 함께 올린다.
  ("30분"처럼 시간을 뜻하는 30은 건드리지 않는다 — 문자열을 통째로 맞춰 바꾼다.)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SIMPLE = [
    "index.html",
    "en/index.html",
    "faq/index.html",
    "quiz/index.html",
    "practice/index.html",
    "harness/index.html",
    "harness/en.html",
    "harness/en_body.html",
    "harness/visual-guide.html",
    "harness/docs-EXTENDING_FOR_YOUR_AGENCY.html",
    "browser-agents/index.html",
    "case-somungi/index.html",
    "showcase.html",
    "presenter/index.html",
    "llms.txt",
    "i18n.js",
    "docs/claims.json",
    "docs/fact-label/fact-label.json",
    "docs/fact-label/fact-label.md",
    "docs/fact-label/fact-label.embed.html",
    "assets/search-index.js",
    "tools/build_search_index.py",
    "README.md",
]

# (옛 표기, 새 표기) — 순서대로 적용. 위에서부터 겹치지 않게 잡았다.
PAIRS = [
    ("35장.pdf", "36장.pdf"),
    ("35장", "36장"),
    ("35쪽", "36쪽"),
    ("35 slides", "36 slides"),
    ("Slide 01 / 35", "Slide 01 / 36"),
    ("S01 / S35", "S01 / S36"),
    ("서른다섯 장", "서른여섯 장"),
    ("30장.pdf", "31장.pdf"),
    ("화이트 본문 30", "화이트 본문 31"),
    ("30 white body slides", "31 white body slides"),
    ("본문 30쪽", "본문 31쪽"),
    ("30쪽", "31쪽"),
]

README_HISTORY = ("## 2026-12-18", "## 실행 — OS별로 하나만")


def readme_regions(lines: list[str]):
    """README 를 (고쳐도 되는 구간, 날짜별 기록 구간) 으로 나눈 인덱스 집합."""
    inside, mutable = False, []
    for i, line in enumerate(lines):
        if line.startswith(README_HISTORY[0]):
            inside = True
        elif line.startswith(README_HISTORY[1]):
            inside = False
        mutable.append(not inside)
    return mutable


def main() -> int:
    check_only = "--check" in sys.argv
    total, problems = 0, []

    for name in SIMPLE:
        p = ROOT / name
        if not p.exists():
            problems.append(f"  ! {name} 없음")
            continue
        src = p.read_text(encoding="utf-8")
        lines = src.splitlines(keepends=True)
        mutable = readme_regions(lines) if name == "README.md" else [True] * len(lines)
        out, n = [], 0
        for line, ok in zip(lines, mutable):
            if ok:
                new = line
                for old, repl in PAIRS:
                    if old in new:
                        n += new.count(old)
                        new = new.replace(old, repl)
                out.append(new)
            else:
                out.append(line)
        text = "".join(out)
        if n:
            total += n
            if not check_only:
                p.write_text(text, encoding="utf-8")
            print(f"{name}: {n}곳")
        if check_only:
            live = "".join(l for l, ok in zip(text.splitlines(keepends=True), mutable) if ok)
            if "35장" in live or "35쪽" in live or "35 slides" in live:
                problems.append(f"  ! {name}: 남은 35 표기")

    print(f"\n합계 {total}곳 · 35장/35쪽/30쪽 → 36장/36쪽/31쪽{' (검사만)' if check_only else ''}")
    if problems:
        print("\n".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
