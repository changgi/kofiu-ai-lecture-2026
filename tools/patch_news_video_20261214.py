#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-14 2장 MBC 뉴스 영상 — PPTX 31장에 클릭 가능한 재생 배지와 출처 링크를 심는다.

덱(`lecture_deck.html`) 2장에 붙인 「▶ MBC 뉴스 영상 바로 보기 · 5분 54초」 칩을
네이티브 PPTX 에서는 둥근 사각형 배지 + `https://youtu.be/1Cdd0UKeVhA` 하이퍼링크로 옮긴다.
출처 줄의 `youtu.be/…` 도 링크로 바꾸고, 노트는 덱의 data-notes 와 같은 글로 맞춘다.

    python3 tools/patch_news_video_20261214.py            # 제자리 갱신(한 번만 심는다)
    python3 tools/patch_news_video_20261214.py --check    # 심겨 있는지만 확인
"""
from __future__ import annotations

import argparse
import copy
import html as H
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Pt  # noqa: E402

import build_lecture_pptx as B  # noqa: E402

PPTX = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx"
DECK = ROOT / "lecture_deck.html"
URL = "https://youtu.be/1Cdd0UKeVhA"
BADGE = "vid-badge"
TOTAL = 31
INK = "0B1020"
DIM = "A9B7CB"


def deck_notes() -> list[str]:
    src = DECK.read_text(encoding="utf-8")
    out = []
    for chunk in re.split(r'(?=<section[^>]*class="slide)', src):
        if not chunk.startswith("<section"):
            continue
        m = re.search(r'data-notes="(.*?)"', chunk, re.S)
        out.append(H.unescape(m.group(1)).strip() if m else "")
    return out


def by_name(slide, name):
    for sh in slide.shapes:
        if sh.name == name:
            return sh
    return None


def add_badge(slide):
    """오른쪽 위(요약 줄 높이)에 재생 배지 — 도형 전체가 유튜브 링크."""
    x, y, w, h = 652, 86, 253, 30
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(x), Pt(y), Pt(w), Pt(h))
    shp.name = BADGE
    shp.adjustments[0] = 0.5
    shp.fill.solid()
    shp.fill.fore_color.rgb = RGBColor.from_string(INK)
    shp.line.fill.background()
    shp.shadow.inherit = False
    tf = shp.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = Pt(2)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r1 = p.add_run()
    r1.text = "▶  MBC 뉴스 영상 바로 보기"
    r1.font.size = Pt(9)
    r1.font.bold = True
    r1.font.color.rgb = RGBColor.from_string("F8FAFC")
    r1.font.name = B.FONT
    r2 = p.add_run()
    r2.text = "   5분 54초"
    r2.font.size = Pt(7.5)
    r2.font.bold = False
    r2.font.color.rgb = RGBColor.from_string(DIM)
    r2.font.name = B.FONT
    shp.click_action.hyperlink.address = URL
    return shp


def link_source(slide):
    """출처 줄의 youtu.be 주소만 링크로 — 나머지 글자는 그대로."""
    box = by_name(slide, "TextBox 61")
    if box is None:
        return False
    p = box.text_frame.paragraphs[0]
    if not p.runs:
        return False
    run = p.runs[0]
    text = run.text
    token = "youtu.be/1Cdd0UKeVhA"  # nextsast:ignore ULTRA-AUTH-001 — YouTube 영상 ID를 담은 변수 이름 token — 자격 증명 아님
    i = text.find(token)
    if i < 0:
        return False
    before, after = text[:i], text[i + len(token):]
    rPr = run._r.find(
        "{http://schemas.openxmlformats.org/drawingml/2006/main}rPr")
    keep = copy.deepcopy(rPr) if rPr is not None else None
    p._p.remove(run._r)
    for chunk, linked in ((before, False), (token, True), (after, False)):
        if not chunk:
            continue
        r = p.add_run()
        r.text = chunk
        if keep is not None:
            r._r.insert(0, copy.deepcopy(keep))
        if linked:
            r.font.color.rgb = RGBColor.from_string("1D4ED8")
            r.font.underline = True
            r.hyperlink.address = URL
    return True


def sub_text(slide):
    """덱과 같은 문구로 — 길이는 배지가 말하므로 요약 줄에서 뺀다."""
    box = by_name(slide, "TextBox 4")
    if box is None:
        return False
    p = box.text_frame.paragraphs[0]
    want = "「쿠팡·네이버 시대의 종말 — AI 에이전트 패권 전쟁」 · 세 장면만 짚는다"
    if p.runs and p.runs[0].text != want:
        p.runs[0].text = want
        return True
    return False


def bounds(prs):
    W, H = prs.slide_width, prs.slide_height
    bad = []
    for k, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if sh.left is None:
                continue
            if sh.left < 0 or sh.top < 0 or sh.left + sh.width > W + 1000 or sh.top + sh.height > H + 1000:
                bad.append((k, sh.name))
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    prs = Presentation(str(PPTX))
    if len(prs.slides) != TOTAL:
        print(f"PPTX 가 {len(prs.slides)}장입니다 — {TOTAL}장이어야 합니다.", file=sys.stderr)
        return 2
    s = prs.slides[1]
    have = by_name(s, BADGE)

    if a.check:
        src = by_name(s, "TextBox 61")
        link = False
        if src and src.text_frame.paragraphs[0].runs:
            link = any(r.hyperlink.address for r in src.text_frame.paragraphs[0].runs)
        print(f"slides {len(prs.slides)} · 배지 {'있음' if have else '없음'} · 출처 링크 {'있음' if link else '없음'}")
        return 0 if (have and link) else 1

    if have:
        print("이미 심겨 있습니다 — 배지 " + have.name)
        return 0

    add_badge(s)
    link_source(s)
    sub_text(s)
    notes = deck_notes()
    if len(notes) == TOTAL and notes[1]:
        B.set_notes(s, notes[1])

    bad = bounds(prs)
    prs.save(str(PPTX))
    print(f"saved {PPTX.name} · {PPTX.stat().st_size:,}B · 도형 경계 이탈 {len(bad)}")
    for k, n in bad[:8]:
        print("  이탈", k, n)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
