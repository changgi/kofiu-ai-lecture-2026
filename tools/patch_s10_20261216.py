#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-16 장 삽입 — 「AI 에이전트 전쟁 — 글로벌 5 vs 한국 5」(10장).

09장(상시가동형 AI 에이전트 8종) 바로 뒤에 비교 장표 한 장을 넣고, 덱 안에서
장수에 따라 달라지는 것을 **한 번에** 다시 맞춘다.

  1. 새 장 삽입 (tools/fragments/s10.html — 덱 스타일 2열 카드 5+5)
  2. 쪽번호 NN / 32 → NN / 33 (장 번호 = 물리 순서, 섹션 표지는 쪽번호 없음)
  3. TK_REC — 10장 3분 삽입, 09장 5→4 · 19장 2→1 · 30장 3→2 로 합계 103분 유지
  4. 목차(toc-list)를 덱에서 다시 생성 · HUD·오버뷰·meta 의 32장 → 33장
  5. 섹션 꼬리말 장 범위(07–09 → 07–10 등) · 2부 문 노트의 '세 장' → '네 장'

    python3 tools/patch_s10_20261216.py            # 적용
    python3 tools/patch_s10_20261216.py --check    # 지금 33장인지 확인만
"""
from __future__ import annotations

import html as H
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
FRAG = ROOT / "tools" / "fragments" / "s10.html"

OLD_TOTAL = 32
NEW_TOTAL = 33
AT = 10                      # 새 장이 들어갈 쪽번호
SPLIT = '    </section><section class="slide sect" data-notes="3부의 문입니다'
SECT_HEAD = '<section class="slide sect" data-notes="3부의 문입니다'
TK_INSERT = 3                # 새 장 권장 분
TK_ADJUST = {8: 4, 18: 1, 29: 2}   # 0-based — 09장 5→4 · 19장 2→1 · 30장 3→2
SECT_FOOT = [
    ("장표 07–09 · 19분", "장표 07–10 · 19분"),
    ("장표 11–13 · 13분", "장표 12–14 · 13분"),
    ("장표 15–16 · 7분", "장표 16–17 · 7분"),
    ("장표 18–32 · 53분", "장표 19–33 · 53분"),
]
SECT_NOTE_OLD = "로컬 LLM·GPU 임대, 에이전트형 비서 7종으로 이어집니다. 세 장, 19분입니다."
SECT_NOTE_NEW = "로컬 LLM·GPU 임대, 상시가동형 에이전트 여덟 종, 그리고 글로벌 5 vs 한국 5 비교로 이어집니다. 네 장, 19분입니다."
# 09줸(8종 표) — 무지는 9월 미국 출시·**12.10 한국 정식 출시**임을 함께 적어 새 10장과 맞춘다.
MUSE_MARK = "Muse · Jolly"
MUSE_EM = "<em>META · 09월 · 12.10 한국"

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
    """쪽번호 = 그 장의 물리 순서. 섹션 표지(.sect)·다크 표지는 쪽번호가 없다."""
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

    frag = FRAG.read_text(encoding="utf-8").rstrip("\n")
    assert src.count(SPLIT) == 1, src.count(SPLIT)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    head, tail = src.split(SPLIT)
    src = head + "    </section>\n" + frag + "\n" + SECT_HEAD + tail   # 09장 닫고 새 장, 그 뒤 3부 표지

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
    src = src.replace("32장", f"{NEW_TOTAL}장")
    src = src.replace("01 / 32", f"01 / {NEW_TOTAL}").replace("1 / 32", f"1 / {NEW_TOTAL}")

    # 5) 섹션 꼬리말 · 2부 노트
    for a, b in SECT_FOOT:
        assert src.count(a) == 1, (a, src.count(a))  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
        src = src.replace(a, b)
    assert src.count(SECT_NOTE_OLD) == 1  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(SECT_NOTE_OLD, SECT_NOTE_NEW)
    assert src.count(MUSE_MARK) == 1  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    mi = src.index(MUSE_MARK)
    mj = src.index("</em>", mi)
    mk = src.rindex("<em>", mi, mj)
    src = src[:mk] + MUSE_EM + src[mj:]

    # 2) 쪽번호 재매김
    src = renumber(src, NEW_TOTAL)

    # 1·4) 목차 재생성
    titles = [slide_title(s) for s in SECT_RE.findall(src)]
    assert len(titles) == NEW_TOTAL and all(titles), titles  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = rebuild_toc(src, titles)

    DECK.write_text(src, encoding="utf-8")
    print(f"{DECK.relative_to(ROOT)} — {len(SECT_RE.findall(src))}장 · TK {sum(rec)}분 · "
          f"목차 {len(titles)}항목 · 새 장 「{titles[AT - 1]}」")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
