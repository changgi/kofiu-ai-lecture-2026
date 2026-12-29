#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-14 두 장 삽입 — MBC 뉴스 브리지(2장) · Z3 법령 검증(28장).

이미 29장으로 맞춰 둔 네이티브 PPTX(본문 24 + 다크 섹션 표지 5)에 **두 장만** 끼워 넣고
쪽번호를 `/31` 로 다시 매긴다. `build_lecture_pptx.py` 는 24장 기준본에서 섹션 표지를 새로
만들지만, 이 스크립트는 **이미 완성된 29장**을 그대로 두고 두 장을 더한다(디자인 손실 0).

    python3 tools/insert_slides_20261214.py            # 제자리 갱신(29장 → 31장)
    python3 tools/insert_slides_20261214.py --check    # 지금 31장인지 확인만
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from pptx import Presentation  # noqa: E402
from pptx.enum.text import PP_ALIGN  # noqa: E402

import build_lecture_pptx as B  # noqa: E402

PPTX = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx"
DECK = ROOT / "lecture_deck.html"
TOTAL = 31


def deck_notes() -> list[str]:
    src = DECK.read_text(encoding="utf-8")
    import html as h
    notes = []
    for chunk in re.split(r'(?=<section[^>]*class="slide)', src):
        if not chunk.startswith("<section"):
            continue
        m = re.search(r'data-notes="(.*?)"', chunk, re.S)
        notes.append(h.unescape(m.group(1)).strip() if m else "")
    return notes


def renumber(prs):
    """쪽번호를 위치 기준으로 다시 매긴다 — 섹션 표지·다크 장은 쪽번호가 없다."""
    n = 0
    for slide in prs.slides:
        n += 1
        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            t = sh.text_frame.text.strip()
            if re.fullmatch(r"\d\d / (\d\d)", t):
                sh.text_frame.paragraphs[0].runs[0].text = f"{n:02d} / {TOTAL}"
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    prs = Presentation(str(PPTX))
    ids = prs.slides._sldIdLst  # noqa: SLF001
    if a.check:
        ok = len(ids) == TOTAL
        print(f"slides {len(ids)} · {'OK' if ok else f'아직 {TOTAL}장이 아님'}")
        return 0 if ok else 1
    if len(ids) != 29:
        print(f"기준본이 29장이어야 합니다(현재 {len(ids)}장).", file=sys.stderr)
        return 2

    notes = deck_notes()
    if len(notes) != TOTAL:
        print(f"덱 노트가 {len(notes)}개입니다 — {TOTAL}개여야 합니다.", file=sys.stderr)
        return 3

    old = list(ids)
    B.add_news_slide(prs, notes[1])           # 2장
    news = list(ids)[-1]
    B.add_z3_slide(prs, notes[27])            # 28장
    z3 = list(ids)[-1]

    # 1 · 표지 · NEWS · 섹션1 · 본문 … · 무전송 분석기(26) · Z3(28) · 나머지
    desired = [old[0], news] + old[1:26] + [z3] + old[26:]
    assert len(desired) == TOTAL, len(desired)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    for e in list(ids):
        ids.remove(e)
    for e in desired:
        ids.append(e)

    for slide in prs.slides:      # 먹 테두리(새 두 장도 덱과 같은 2.5px)
        names = {sh.name for sh in slide.shapes}
        if "ink-frame" not in names:
            B.add_ink_frame(slide)

    n = renumber(prs)
    prs.core_properties.subject = "금융정보분석원(FIU) 전직원 특강 · 31장(다크 섹션 표지 5 + 화이트 본문 26)"
    prs.save(str(PPTX))
    print(f"{PPTX.relative_to(ROOT)} · {n}장 · {PPTX.stat().st_size / 1048576:.1f}MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
