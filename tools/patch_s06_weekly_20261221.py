#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-21 — 6장 「이번 주 AI 업데이트 13선」 신설 (40장 → 41장).

  · tools/fragments/s06_weekly_ai_13.html 을 5장(4대 Agent Tool) 뒤, 2부 문(구 6장) 앞에 삽입
  · 쪽번호 NN / 41 재매김 · TK_REC — 4장 5→4 · 5장 4→3 · 신설 6장 2분 (합계 103분 유지)
  · 섹션 꼬리말: 1부 04–06·14분 그 외 +1 · 인쇄 분모 /36
  · 목차 재생성 · HUD·오버뷰·meta 40장 → 41장 · og:image?v=41

    python3 tools/patch_s06_weekly_20261221.py
"""
from __future__ import annotations

import html as H
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
FRAG = ROOT / "tools" / "fragments" / "s06_weekly_ai_13.html"

OLD_TOTAL, NEW_TOTAL = 40, 41
SPLIT = '<section class="slide sect" data-notes="2부의 문입니다'
SECT_RE = re.compile(r'<section class="slide[^\"]*"[^>]*>(.*?)</section>', re.S)
PG_RE = re.compile(r'(<span class="pg">)\s*\d+\s*/\s*\d+(\s*</span>)')

SECT_FOOT = [
    ("장표 04–05 · 12분", "장표 04–06 · 14분"),
    ("장표 07–14 · 21분", "장표 08–15 · 21분"),
    ("장표 16–18 · 13분", "장표 17–19 · 13분"),
    ("장표 20–22 · 9분", "장표 21–23 · 9분"),
    ("장표 25–40 · 55분", "장표 26–41 · 55분"),
]


def slide_title(sec: str) -> str:
    m = re.search(r"<h1[^>]*>(.*?)</h1>", sec, re.S) or re.search(r"<h2[^>]*>(.*?)</h2>", sec, re.S)
    if not m:
        return ""
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip()


def rebuild_toc(src: str, titles: list[str]) -> str:
    items = "".join(
        f'<li><button type="button" data-goto="{i + 1}"><span class="tn">{i + 1:02d}</span>'
        f'<span class="tt">{H.escape(t)}</span></button></li>'
        for i, t in enumerate(titles)
    )
    new, n = re.subn(r'<ol class="toc-list">.*?</ol>', lambda _: f'<ol class="toc-list">{items}</ol>', src, flags=re.S)
    assert n == 1, f"toc-list 를 {n}개 찾음"  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    return new


def renumber(src: str, total: int) -> tuple[str, int]:
    n = 0

    def rep(m: re.Match) -> str:
        nonlocal n
        n += 1
        return PG_RE.sub(rf"\g<1>{n:02d} / {total}\g<2>", m.group(0))

    out = SECT_RE.sub(rep, src)
    return out, n


def main() -> int:
    src = DECK.read_text(encoding="utf-8")
    if len(SECT_RE.findall(src)) != OLD_TOTAL:
        print(f"기준 덱이 {OLD_TOTAL}장이어야 합니다(현재 {len(SECT_RE.findall(src))}장).", file=sys.stderr)
        return 2

    frag = FRAG.read_text(encoding="utf-8").strip("\n")
    assert src.count(SPLIT) == 1, src.count(SPLIT)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(SPLIT, frag + "\n\n    " + SPLIT, 1)

    # TK_REC
    m = re.search(r"const TK_REC=\[([0-9,\s]+)\]", src)
    rec = [int(x) for x in m.group(1).split(",")]
    assert len(rec) == OLD_TOTAL, len(rec)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    before = sum(rec)
    assert rec[3] == 5 and rec[4] == 4, (rec[3], rec[4])  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    rec[3] = 4
    rec[4] = 3
    rec = rec[:5] + [2] + rec[5:]
    assert len(rec) == NEW_TOTAL and sum(rec) == before, (len(rec), sum(rec), before)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src[: m.start()] + "const TK_REC=[" + ",".join(str(x) for x in rec) + "]" + src[m.end():]

    # count words
    src = src.replace(f"{OLD_TOTAL}장", f"{NEW_TOTAL}장")
    src = src.replace(f"01 / {OLD_TOTAL}", f"01 / {NEW_TOTAL}").replace(f"1 / {OLD_TOTAL}", f"1 / {NEW_TOTAL}")
    src = src.replace("?v=40", "?v=41")

    # print counter
    non_sect = NEW_TOTAL - len(re.findall(r'<section class="slide sect', src))
    assert non_sect == 36, non_sect  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    old_print = 'content:counter(pgc,decimal-leading-zero) " / 35"'
    assert src.count(old_print) == 1, src.count(old_print)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(old_print, f'content:counter(pgc,decimal-leading-zero) " / {non_sect}"')

    # section foots
    for a, b in SECT_FOOT:
        assert src.count(a) == 1, (a, src.count(a))  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
        src = src.replace(a, b)

    src, n = renumber(src, NEW_TOTAL)
    assert n == NEW_TOTAL, n  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    titles = [slide_title(s) for s in SECT_RE.findall(src)]
    assert len(titles) == NEW_TOTAL and all(titles)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = rebuild_toc(src, titles)

    DECK.write_text(src, encoding="utf-8")
    print(f"{DECK.relative_to(ROOT)} — {len(SECT_RE.findall(src))}장 · TK {sum(rec)}분 · 목차 {len(titles)}항목 · "
          f"6장 「{titles[5]}」 · 32장 「{titles[31]}」")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
