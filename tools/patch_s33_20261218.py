#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-18 장 삽입 — 「의도적 마찰 — AI는 멈추고, 사람은 설득한다」(33장).

32장(Z3 규정 반례) 뒤, 33장(ANA 스탠드얼론 패키지) 앞에 한 장을 넣고
장수에 따라 달라지는 것을 **한 번에** 다시 맞춘다.

  1. 새 장 삽입 (tools/fragments/s33.html — 카카오뱅크 AI-Safety 콜봇 · 우리 Voice AML Desk · 같은 원리 띠)
  2. 쪽번호 NN / 35 → NN / 36 (장 번호 = 물리 순서, 섹션 표지는 쪽번호 없음)
  3. TK_REC — 33장 3분 삽입, 05장 6→5 · 27장 6→5 · 32장 4→3 으로 합계 103분 유지
  4. 목차(toc-list)를 덱에서 다시 생성 · HUD·오버뷰·meta 의 35장 → 36장
  5. 섹션 꼬리말(21–35 · 53분 → 21–36 · 56분) · 실전 문 노트에 사례 한 항목
  6. 인쇄 쪽번호 분모(/ 30) → 비섹션 장 수(/ 31)

    python3 tools/patch_s33_20261218.py            # 적용
    python3 tools/patch_s33_20261218.py --check    # 지금 36장인지 확인만
"""
from __future__ import annotations

import html as H
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
FRAG = ROOT / "tools" / "fragments" / "s33.html"

OLD_TOTAL = 35
NEW_TOTAL = 36
AT = 33                                        # 새 장이 들어갈 쪽번호
SPLIT = '<section class="slide" data-notes="패키지로 묶었습니다'  # 33장(ANA 패키지) 앞에 넣는다
TK_INSERT = 3                                  # 새 장 권장 분
TK_ADJUST = {4: 5, 26: 5, 31: 3}               # 0-based — 05장 6→5 · 27장 6→5 · 32장 4→3
SECT_FOOT = [
    ("장표 21–35 · 53분", "장표 21–36 · 56분"),
]
SECT_NOTE_OLD = "금융정보분석원 전용 하네스, 6개 기관 실습, 배포 패키지, 퀴즈. 43분."
SECT_NOTE_NEW = ("금융정보분석원 전용 하네스, 6개 기관 실습, 금융권 실전 사례(의도적 마찰), 배포 패키지, 퀴즈. 43분.")
PRINT_OLD = 'content:counter(pgc,decimal-leading-zero) " / 30"'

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
    src = src.replace(SPLIT, frag + "\n\n" + SPLIT)

    # 3) TK_REC
    m = re.search(r"const TK_REC=\[([0-9,\s]+)\]", src)
    rec = [int(x) for x in m.group(1).split(",")]
    assert len(rec) == OLD_TOTAL, len(rec)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    before = sum(rec)
    for i, v in TK_ADJUST.items():
        assert rec[i] > v, (i, rec[i], v)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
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

    # 5) 섹션 꼬리말 · 실전 문 노트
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
