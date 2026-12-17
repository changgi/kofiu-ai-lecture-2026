#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PPTX 안의 옛 수치(417)와 발표자 노트를 덱 기준으로 다시 맞춘다.

2026-12-17 — kofiu-harness 검사 수 실측이 417 → 357 로 바뀌었고, 덱 발표자 노트도 함께 고쳤다.
이 스크립트는 **이미 완성된 34장 PPTX**를 열어
  1. 모든 도형의 런 텍스트에서 `417` → `357` 로 바꾸고,
  2. 발표자 노트를 `lecture_deck.html` 의 data-notes·TK_REC 로 다시 채운다(장 번호 34 기준).

    python3 tools/patch_ppt_357_20261217.py            # 적용
    python3 tools/patch_ppt_357_20261217.py --check    # 417 이 남아 있는지만 확인
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from pptx import Presentation  # noqa: E402

PPTX = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx"
DECK = ROOT / "lecture_deck.html"
TOTAL = 34


def _chunks() -> list[str]:
    src = DECK.read_text(encoding="utf-8")
    return [c for c in re.split(r'(?=<section[^>]*class="slide)', src) if c.startswith("<section")]


def deck_data():
    notes, titles = [], []
    for c in _chunks():
        m = re.search(r'data-notes="(.*?)"', c, re.S)
        notes.append(html.unescape(m.group(1)).strip() if m else "")
        t = (re.search(r"<h1[^>]*>(.*?)</h1>", c, re.S)
             or re.search(r'<h2[^>]*class="slide-h[^"]*"[^>]*>(.*?)</h2>', c, re.S))
        titles.append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(t.group(1)))).strip() if t else "")
    m = re.search(r"const TK_REC=\[([0-9,\s]+)\]", DECK.read_text(encoding="utf-8"))
    rec = [int(x) for x in m.group(1).split(",")] if m else []
    return notes, titles, rec


def note_text(n: int, notes, rec, titles) -> str:
    mins = rec[n - 1] if 0 < n <= len(rec) else 0
    head = f"[장 {n:02d}/{TOTAL} · 권장 {mins}분] " if mins else f"[장 {n:02d}/{TOTAL}] "
    return (head + (titles[n - 1] if n < len(titles) else "")
            + ("\n\n" + notes[n - 1] if n - 1 < len(notes) and notes[n - 1] else "")).strip()


def replace_in_runs(prs) -> int:
    n = 0
    for slide in prs.slides:
        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    if "417" in r.text:
                        r.text = r.text.replace("417", "357")
                        n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    prs = Presentation(str(PPTX))
    left = sum(1 for s in prs.slides for sh in s.shapes
               if sh.has_text_frame and "417" in sh.text_frame.text)
    left += sum(1 for s in prs.slides if "417" in s.notes_slide.notes_text_frame.text)
    if a.check:
        print(f"slides {len(prs.slides._sldIdLst)} · 417 남은 곳 {left}")
        return 0 if left == 0 else 1

    if len(prs.slides._sldIdLst) != TOTAL:
        print(f"PPTX가 {TOTAL}장이어야 합니다(현재 {len(prs.slides._sldIdLst)}장).", file=sys.stderr)
        return 2

    n = replace_in_runs(prs)
    notes, titles, rec = deck_data()
    synced = 0
    for i in range(1, TOTAL + 1):
        txt = note_text(i, notes, rec, titles)
        if txt:
            prs.slides[i - 1].notes_slide.notes_text_frame.text = txt
            synced += 1
    prs.save(str(PPTX))
    print(f"{PPTX.name} · 런 교체 {n}개 · 노트 동기화 {synced}장 · 417 남은 곳 "
          f"{sum(1 for s in prs.slides for sh in s.shapes if sh.has_text_frame and '417' in sh.text_frame.text)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
