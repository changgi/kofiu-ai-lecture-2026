#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-17 장 삽입(2차) — 「온프레미스 Mac Studio — 1대에서 팀까지」(9장).

8장(로컬 LLM 구축과 GPU 임대) 바로 뒤, 9장(상시가동형 에이전트 8종) 앞에 한 장을 넣고
장수에 따라 달라지는 것을 **한 번에** 다시 맞춘다.

  1. 새 장 삽입 (tools/fragments/s09.html — 1대 스택 · 4명 병목 · N대 연결 · 하단 판단 공식)
  2. 쪽번호 NN / 34 → NN / 35 (장 번호 = 물리 순서, 섹션 표지는 쪽번호 없음)
  3. TK_REC — 9장 3분 삽입, 07장 5→4 · 08장 6→4 로 합계 103분 유지
  4. 목차(toc-list)를 덱에서 다시 생성 · HUD·오버뷰·meta 의 34장 → 35장
  5. 섹션 꼬리말 장 범위(07–11 → 07–12 · 13–15 → 14–16 …) · 2부 문 노트의 '다섯 장' → '여섯 장'
  6. 인쇄 쪽번호 분모(/ 29) → 비섹션 장 수(/ 30)

    python3 tools/patch_s09_20261217.py            # 적용
    python3 tools/patch_s09_20261217.py --check    # 지금 35장인지 확인만
"""
from __future__ import annotations

import html as H
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
FRAG = ROOT / "tools" / "fragments" / "s09.html"

OLD_TOTAL = 34
NEW_TOTAL = 35
AT = 9                                   # 새 장이 들어갈 쪽번호
SPLIT = '<section class="slide p09" data-notes='   # 9장(상시가동형 8종) 앞에 넣는다
TK_INSERT = 3                            # 새 장 권장 분
TK_ADJUST = {6: 4, 7: 4}                 # 0-based — 07장 5→4 · 08장 6→4 (새 장 3분)
SECT_FOOT = [
    ("장표 07–11 · 19분", "장표 07–12 · 19분"),
    ("장표 13–15 · 13분", "장표 14–16 · 13분"),
    ("장표 17–18 · 7분", "장표 18–19 · 7분"),
    ("장표 20–34 · 53분", "장표 21–35 · 53분"),
]
SECT_NOTE_OLD = ("로컬 LLM·GPU 임대, 상시가동형 에이전트 여덟 종, 글로벌 5 vs 한국 5 비교, 그리고 에이전트가 기업의 문을 "
                 "여는 표준(포피 v1.0)까지 이어집니다. 다섯 장, 19분입니다.")
SECT_NOTE_NEW = ("로컬 LLM·GPU 임대, 온프레미스 Mac Studio 팀 활용(1대·N대 연결), 상시가동형 에이전트 여덟 종, "
                 "글로벌 5 vs 한국 5 비교, 그리고 에이전트가 기업의 문을 여는 표준(포피 v1.0)까지 이어집니다. "
                 "여섯 장, 19분입니다.")
PRINT_OLD = 'content:counter(pgc,decimal-leading-zero) " / 29"'

SECT_RE = re.compile(r'<section class="slide[^"]*"[^>]*>(.*?)</section>', re.S)
PG_RE = re.compile(r'(<span class="pg">)\s*\d+\s*/\s*\d+(\s*</span>)')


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


def renumber(src: str, total: int) -> str:
    """쪽번호 = 그 장의 물리 순서. 섹션 표지(.sect)는 쪽번호가 없다."""
    n = 0

    def rep(m: re.Match) -> str:
        nonlocal n
        n += 1
        return PG_RE.sub(rf"\g<1>{n:02d} / {total}\g<2>", m.group(0))

    out = SECT_RE.sub(rep, src)
    assert n == total, n  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    return out


def main() -> int:
    src = DECK.read_text(encoding="utf-8")
    n_now = len(SECT_RE.findall(src))
    if "--check" in sys.argv:
        ok = n_now == NEW_TOTAL
        print(f"slides {n_now} · {'OK' if ok else f'아직 {NEW_TOTAL}장이 아님'}")
        return 0 if ok else 1
    if n_now != OLD_TOTAL:
        print(f"기준 덱이 {OLD_TOTAL}장이어야 합니다(현재 {n_now}장).", file=sys.stderr)
        return 2

    frag = FRAG.read_text(encoding="utf-8").strip("\n")
    assert src.count(SPLIT) == 1, src.count(SPLIT)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(SPLIT, frag + "\n    " + SPLIT)

    # 3) TK_REC
    m = re.search(r"const TK_REC=\[([0-9,\s]+)\]", src)
    rec = [int(x) for x in m.group(1).split(",")]
    assert len(rec) == OLD_TOTAL, len(rec)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    before = sum(rec)
    for i, v in TK_ADJUST.items():
        rec[i] = v
    rec.insert(AT - 1, TK_INSERT)
    assert len(rec) == NEW_TOTAL and sum(rec) == before, (len(rec), sum(rec), before)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src[: m.start()] + "const TK_REC=[" + ",".join(str(x) for x in rec) + "]" + src[m.end():]

    # 4) 장수 표기 — HUD·오버뷰·목차 머리·meta
    src = src.replace(f"{OLD_TOTAL}장", f"{NEW_TOTAL}장")
    src = src.replace(f"01 / {OLD_TOTAL}", f"01 / {NEW_TOTAL}").replace(f"1 / {OLD_TOTAL}", f"1 / {NEW_TOTAL}")

    # 6) 인쇄 쪽번호 분모 — 섹션 표지를 뺀 장 수
    non_sect = NEW_TOTAL - len(re.findall(r'<section class="slide sect', src))
    assert src.count(PRINT_OLD) == 1, src.count(PRINT_OLD)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(PRINT_OLD, f'content:counter(pgc,decimal-leading-zero) " / {non_sect}"')

    # 5) 섹션 꼬리말 · 2부 노트
    for a, b in SECT_FOOT:
        assert src.count(a) == 1, (a, src.count(a))  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
        src = src.replace(a, b)
    assert src.count(SECT_NOTE_OLD) == 1, src.count(SECT_NOTE_OLD)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(SECT_NOTE_OLD, SECT_NOTE_NEW)

    # 2) 쪽번호 재매김
    src = renumber(src, NEW_TOTAL)

    # 1·4) 목차 재생성
    titles = [slide_title(s) for s in SECT_RE.findall(src)]
    assert len(titles) == NEW_TOTAL and all(titles), titles  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = rebuild_toc(src, titles)

    DECK.write_text(src, encoding="utf-8")
    print(f"{DECK.relative_to(ROOT)} — {len(SECT_RE.findall(src))}장 · TK {sum(rec)}분 · "
          f"목차 {len(titles)}항목 · 비섹션 {non_sect}장 · 새 장 「{titles[AT - 1]}」")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
