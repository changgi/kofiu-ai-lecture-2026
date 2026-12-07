#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 강의안 네이티브 PPTX 재빌드 — 웹 덱(lecture_deck.html)과 같은 29장 구조로.

웹 덱은 `다크 섹션 표지 5장 + 화이트 본문 24장 = 29장`인데, 네이티브 PPTX는 예전 24장 그대로여서
장수·쪽번호·명칭이 어긋나 있었다. 이 스크립트는

  1. 본문 24장(100% 네이티브 도형·텍스트·이미지)은 그대로 두고,
  2. `lecture_deck.html` 의 `.sect` 5장을 읽어 **다크 섹션 표지**를 사이사이에 끼워 넣고,
  3. 본문 쪽번호를 `/29` 로 다시 매기고, 명칭 `KoFIU` → `FIU` 로 맞추고,
  4. 발표자 노트를 덱의 `data-notes`(29장)로 동기화하고,
  5. 본문·표지에 덱과 같은 먹 테두리(2.5px, #0B1020)를 두른다.

    python3 tools/build_lecture_pptx.py                     # 제자리 갱신
    python3 tools/build_lecture_pptx.py --out x.pptx        # 다른 파일로
    python3 tools/build_lecture_pptx.py --check             # 지금 파일이 29장인지 확인만

섹션 표지 배경은 `tools/make_sect_bg.py` 가 만든 assets/lecture/sect-bg.png 를 쓴다.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Emu, Pt

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
PPTX = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx"
SECT_BG = ROOT / "assets" / "lecture" / "sect-bg.png"
COVER_BG = ROOT / "assets" / "lecture" / "cover-bg.png"

FONT = "Pretendard"
FONT_EA = "맑은 고딕"
INK = "0B1020"
WHITE = "FFFFFF"
KICK = "7486A0"
DESC = "9EADC2"
FOOT = "5F6E85"
RULE_DARK = "2E3444"
GOLD = "E8B24A"

# 본문 24장이 29장 덱에서 차지하는 쪽번호 (구 1..24 → 신 1..29)
BODY_PAGES = [1, 3, 4, 6, 7, 8, 10, 11, 12, 14, 15, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29]
# 새 섹션 표지가 들어갈 자리(신 쪽번호)
SECT_AT = [2, 5, 9, 13, 16]


# ── 덱 읽기 ────────────────────────────────────────────────────────────────
def read_sections() -> list[dict]:
    """lecture_deck.html 의 `.sect` 5장에서 번호·라벨·제목·설명·꼬리말·노트를 뽑는다."""
    src = DECK.read_text(encoding="utf-8")
    out = []
    for chunk in re.split(r'(?=<section[^>]*class="slide)', src):
        if not chunk.startswith("<section"):
            continue
        cls = re.match(r'<section[^>]*class="([^"]*)"', chunk).group(1)
        if "sect" not in cls.split():
            continue

        def g(pat, default=""):
            m = re.search(pat, chunk, re.S)
            return html.unescape(m.group(1)).strip() if m else default

        foot = re.search(r'class="sect-foot">(.*?)</div>', chunk, re.S)
        spans = re.findall(r"<span>(.*?)</span>", foot.group(1), re.S) if foot else []
        out.append(
            dict(
                no=g(r'class="sect-no">([^<]*)<'),
                kicker=g(r'class="sect-k">([^<]*)<'),
                title=g(r'class="slide-h sect-t">([^<]*)<'),
                desc=g(r'class="sect-s">([^<]*)<'),
                left=html.unescape(spans[0]).strip() if spans else "",
                right=html.unescape(spans[1]).strip() if len(spans) > 1 else "",
                notes=g(r'data-notes="(.*?)"'),
            )
        )
    return out


def read_notes() -> list[str]:
    """덱 29장의 data-notes 를 순서대로."""
    src = DECK.read_text(encoding="utf-8")
    notes = []
    for chunk in re.split(r'(?=<section[^>]*class="slide)', src):
        if not chunk.startswith("<section"):
            continue
        m = re.search(r'data-notes="(.*?)"', chunk, re.S)
        notes.append(html.unescape(m.group(1)).strip() if m else "")
    return notes


def read_minutes() -> list[int]:
    """덱의 TK_REC — 장표별 권장 분(29장)."""
    m = re.search(r"TK_REC=\[([0-9,\s]+)\]", DECK.read_text(encoding="utf-8"))
    return [int(x) for x in m.group(1).split(",")] if m else []


def read_titles() -> list[str]:
    """덱 29장의 장표 제목(h2.slide-h) — 노트 머리말용."""
    src = DECK.read_text(encoding="utf-8")
    out = []
    for chunk in re.split(r'(?=<section[^>]*class="slide)', src):
        if not chunk.startswith("<section"):
            continue
        m = re.search(r'<h1[^>]*>(.*?)</h1>', chunk, re.S) or re.search(r'<h2[^>]*>(.*?)</h2>', chunk, re.S)
        out.append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(m.group(1)))).strip() if m else "")
    return out


def note_header(n: int, mins: list[int], titles: list[str], sec: dict | None = None) -> str:
    if sec is not None:
        return f"[장 {n:02d}/29 · 섹션 표지 · {sec['right']}] {sec['title']}"
    m = mins[n - 1] if 0 < n <= len(mins) else 0
    head = f"[장 {n:02d}/29 · 권장 {m}분] " if m else f"[장 {n:02d}/29] "
    return head + (titles[n - 1] if 0 < n <= len(titles) else "")


# ── 그리기 도우미 ───────────────────────────────────────────────────────────
def textbox(slide, left, top, width, height, lines, *, align=PP_ALIGN.LEFT):
    """lines: [(text, size_pt, color, bold, spacing_pt, line_pct), ...] — 문단 하나씩."""
    box = slide.shapes.add_textbox(Pt(left), Pt(top), Pt(width), Pt(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for k, (text, size, color, bold, spc, line_pct) in enumerate(lines):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_pct
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        r = p.add_run()
        r.text = text
        f = r.font
        f.size = Pt(size)
        f.bold = bold
        f.color.rgb = RGBColor.from_string(color)
        f.name = FONT
        rPr = r._r.get_or_add_rPr()
        rPr.set("spc", str(int(round(spc * 100))))
        etree.SubElement(rPr, "{http://schemas.openxmlformats.org/drawingml/2006/main}ea").set("typeface", FONT_EA)
    return box


def hairline(slide, left, top, width, color, weight=0.5):
    ln = slide.shapes.add_connector(1, Pt(left), Pt(top), Pt(left + width), Pt(top))
    ln.line.color.rgb = RGBColor.from_string(color)
    ln.line.width = Pt(weight)
    return ln


def add_section_slide(prs, sec: dict):
    """다크 섹션 표지 한 장 — 덱 `.sect` 의 좌표·크기를 pt 로 옮긴다(1920px = 960pt)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank

    # 1) 배경(radial 두 겹) — 그림을 맨 먼저 넣어 뒤로 보낸다
    slide.shapes.add_picture(str(SECT_BG), 0, 0, width=Emu(12192000), height=Emu(6858000))

    # 2) 맨 위 금색 띠 (top:0, height:6px = 3pt)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Emu(12192000), Pt(3))
    bar.fill.solid()
    bar.fill.fore_color.rgb = RGBColor.from_string(GOLD)
    bar.line.fill.background()
    bar.shadow.inherit = False

    left, width = 59.0, 960 - 59 * 2

    # 3) 큰 번호 — 132px=66pt, line-height .9
    textbox(slide, left, 141.0, 300, 70, [(sec["no"], 66, WHITE, True, -4.6, 0.9)])

    # 4) 모듈 라벨 — 14px=7pt, letter-spacing 4.2px=2.1pt
    textbox(slide, left, 212.0, width, 12, [(sec["kicker"], 7, KICK, True, 2.1, 1.0)])

    # 5) 제목 — 92px=46pt, letter-spacing -.05em=-2.3pt, line 1.06
    textbox(slide, left, 224.0, width, 56, [(sec["title"], 46, WHITE, True, -2.3, 1.06)])

    # 6) 한 줄 설명 — 27px=13.5pt, line 1.5
    textbox(slide, left, 282.0, 650, 46, [(sec["desc"], 13.5, DESC, False, 0, 1.5)])

    # 7) 꼬리말 — bottom 54px=27pt, border-top 뒤 padding-top 18px=9pt, 13px=6.5pt
    hairline(slide, left, 495.5, width, RULE_DARK, 0.5)
    textbox(slide, left, 504.0, width - 150, 12, [(sec["left"], 6.5, FOOT, False, 0.4, 1.2)])
    textbox(slide, left + width - 200, 504.0, 200, 12, [(sec["right"], 6.5, FOOT, False, 0.4, 1.2)],
            align=PP_ALIGN.RIGHT)
    return slide


def add_ink_frame(slide):
    """덱 `.slide::before` — 2.5px(1.25pt) #0B1020 테두리."""
    frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Emu(12192000), Emu(6858000))
    frame.fill.background()
    frame.line.color.rgb = RGBColor.from_string(INK)
    frame.line.width = Pt(1.25)
    frame.shadow.inherit = False
    frame.name = "ink-frame"


def set_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


# ── 본문 손보기 ─────────────────────────────────────────────────────────────
def retitle_body(slide, new_no: int, notes_text: str):
    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        t = sh.text_frame.text
        if re.fullmatch(r"\d\d / 24", t.strip()):
            r = sh.text_frame.paragraphs[0].runs[0]
            r.text = f"{new_no:02d} / 29"
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                if "KoFIU" in r.text:
                    r.text = r.text.replace("금융정보분석원(KoFIU)", "금융정보분석원(FIU)").replace("KoFIU", "FIU")
    if notes_text:
        set_notes(slide, notes_text)


def fix_cover_meta(slide):
    """표지 — '24 slides' → '29 slides', 남은 KoFIU 표기 정리."""
    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                if "24 slides" in r.text:
                    r.text = r.text.replace("24 slides", "29 slides")
                if "KoFIU" in r.text:
                    r.text = r.text.replace("금융정보분석원(KoFIU)", "금융정보분석원(FIU)").replace("KoFIU", "FIU")


def rect(slide, left, top, width, height, fill, line=None, radius=0.0, line_w=0.5):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Pt(left), Pt(top), Pt(width), Pt(height))
    if radius:
        shp.adjustments[0] = min(0.5, radius / min(width, height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = RGBColor.from_string(fill)
    if line:
        shp.line.color.rgb = RGBColor.from_string(line)
        shp.line.width = Pt(line_w)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def read_cover() -> dict:
    """덱 표지(.cover)의 문구·구조를 그대로 뽑는다."""
    src = DECK.read_text(encoding="utf-8")
    chunk = re.search(r'<section class="slide cover".*?</section>', src, re.S).group(0)

    def one(pat, default=""):
        m = re.search(pat, chunk, re.S)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(m.group(1)))).strip() if m else default

    i = chunk.find('class="ag-qr"')
    j = chunk.find("</aside>", i) if i >= 0 else -1
    qr_src = chunk[i:j] if i >= 0 and j > i else chunk

    def qr_one(pat, default=""):
        m = re.search(pat, qr_src, re.S)
        return html.unescape(m.group(1)).strip() if m else default

    h1_html = re.search(r"<h1>(.*?)</h1>", chunk, re.S).group(1)
    h1 = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(x))).strip()
          for x in re.split(r"<br\s*/?>", h1_html)]

    metas = []
    for row in re.findall(r'<div class="mrow">(.*?)</div>', chunk, re.S):
        parts = re.findall(r'<span class="ml">(.*?)</span>|<b>(.*?)</b>|<span class="mn">(.*?)</span>', row, re.S)
        vals = []
        for a, b, c in parts:
            vals.append(html.unescape(a or b or c).strip())
        if len(vals) >= 3:
            metas.append(vals[:3])

    items = []
    for li in re.findall(r'<li><span class="no">(.*?)</span><div><b>(.*?)</b><em>(.*?)</em></div></li>', chunk, re.S):
        items.append([html.unescape(x).strip() for x in li])

    return dict(
        program=one(r'class="kick">(.*?)<span class="date"'),
        date=one(r'class="date">(.*?)</span>'),
        h1=h1,
        sub=one(r'<p class="sub">(.*?)</p>'),
        metas=metas,
        items=items,
        qr_head=qr_one(r'class="ql"><b>(.*?)</b>').replace("<br>", "\n").replace("<br/>", "\n"),
        qr_meta=qr_one(r'</b>\s*<span>(.*?)</span>'),
        qr_url=qr_one(r'<code>(.*?)</code>'),
        qr_hint=qr_one(r'<em>(.*?)</em>'),
        foot=one(r'class="foot"><span class="mark"></span>(.*?)<span class="pg"'),
    )


def clear_slide(slide):
    tree = slide.shapes._spTree  # noqa: SLF001
    for el in list(tree):
        tag = etree.QName(el).localname
        if tag in ("sp", "pic", "cxnSp", "grpSp", "graphicFrame"):
            tree.remove(el)


def build_cover(slide, cov: dict, qr_blob: bytes, bg: Path):
    """웹 표지(.cover) 그대로 — 다크 네이비, 흰 제목, 골드 번호, 아젠다 카드."""
    clear_slide(slide)
    slide.shapes.add_picture(str(bg), 0, 0, width=Emu(12192000), height=Emu(6858000))

    # 킥커 · 날짜 (top 96px = 48pt)
    textbox(slide, 55, 47, 700, 14, [(cov["program"], 7.5, "7C8CA4", True, 1.6, 1.3)])
    textbox(slide, 760, 47, 145, 14, [(cov["date"], 9, "8C99AE", False, 0, 1.3)], align=PP_ALIGN.RIGHT)

    # 제목 (top 314px = 157pt, 98px = 49pt, line 1.16, 자간 -.045em)
    textbox(slide, 36, 150, 560, 120, [(line, 49, WHITE, True, -2.2, 1.16) for line in cov["h1"]])
    # 부제 (top 581px, 25px = 12.5pt, line 1.6)
    textbox(slide, 36, 288, 450, 44, [(cov["sub"], 12.5, "A9B6C9", False, -0.08, 1.6)])

    # 메타 3행 — y 681.3 / 754.3 / 827.3 px, 아래 마감선 901px
    for k, (ml, b, mn) in enumerate(cov["metas"][:3]):
        y = 340.65 + k * 36.5
        hairline(slide, 36, y, 450, RULE_DARK, 0.5)
        textbox(slide, 36, y + 16, 58, 12, [(ml, 7, "7C8AA0", True, 0.7, 1.3)])
        textbox(slide, 94, y + 11.5, 240, 16, [(b, 11.5, WHITE, True, -0.08, 1.3)])
        textbox(slide, 334, y + 15.5, 152, 12, [(mn, 7.5, "94A3B8", False, -0.08, 1.3)])
    hairline(slide, 36, 450.5, 450, RULE_DARK, 0.5)

    # 아젠다 카드 (1248,314 · 600×675 px)
    rect(slide, 624, 157, 300, 337.5, "171C2B", "333B4A", radius=7, line_w=0.75)
    textbox(slide, 644.5, 173, 200, 10, [("CONTENTS", 6, "8494AC", True, 1.1, 1.3)])
    textbox(slide, 644.5, 183.5, 240, 14, [("오늘의 다섯 모듈", 10.5, WHITE, True, -0.3, 1.3)])

    top = 415.0 / 2  # 첫 li 경계선 207.5pt
    for k, (no, title, desc) in enumerate(cov["items"][:5]):
        yb = top + k * 38.0
        hairline(slide, 644.5, yb, 259, "262B39", 0.5)
        textbox(slide, 644.5, yb + 7.0, 20, 12, [(no, 7.5, GOLD, True, -0.08, 1.3)])
        textbox(slide, 661.85, yb + 6.5, 240, 12, [(title, 10.5, "F8FAFC", True, -0.08, 1.3)])
        textbox(slide, 661.85, yb + 21.0, 240, 22, [(desc, 7.5, "9AA8BD", False, -0.08, 1.3)])

    # QR 블록 (경계선 829px = 414.5pt)
    hairline(slide, 644.5, 414.5, 259, RULE_DARK, 0.5)
    slide.shapes.add_picture(__import__("io").BytesIO(qr_blob), Pt(644.5), Pt(422), width=Pt(56), height=Pt(56))
    textbox(slide, 708.5, 420, 195, 26, [(line, 7.75, WHITE, True, -0.08, 1.32) for line in cov["qr_head"].split("\n")])
    textbox(slide, 708.5, 444.5, 195, 10, [(cov["qr_meta"], 6.25, "94A3B8", False, -0.08, 1.3)])
    textbox(slide, 708.5, 454.0, 195, 10, [(cov["qr_url"], 6.0, "B9C6D8", False, 0, 1.3)])
    textbox(slide, 708.5, 463.5, 195, 10, [(cov["qr_hint"], 5.75, "CBD5E1", True, 0, 1.3)])

    # 꼬리말 (경계선 1034px = 517pt)
    hairline(slide, 36, 517, 888, RULE_DARK, 0.5)
    mark = rect(slide, 36, 526.5, 8, 1.5, GOLD)
    textbox(slide, 52, 524.5, 620, 12, [(cov["foot"], 6.5, "7C8CA4", False, 0, 1.3)])
    textbox(slide, 780, 524.5, 144, 12, [("01 / 29", 6.5, "7C8CA4", True, 0, 1.3)], align=PP_ALIGN.RIGHT)
    return mark


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(PPTX))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    prs = Presentation(str(PPTX))
    total = len(prs.slides.__iter__.__self__._sldIdLst)  # noqa: SLF001 — 단순 장수
    total = len(prs.slides._sldIdLst)  # noqa: SLF001
    if a.check:
        ok = total == 29
        print(f"slides {total} · {'OK' if ok else '아직 29장이 아님'}")
        return 0 if ok else 1

    if total != 24:
        print(f"본문 기준본은 24장이어야 합니다(현재 {total}장). 이미 재빌드된 파일인지 확인하세요.", file=sys.stderr)
        return 2

    sections = read_sections()
    notes = read_notes()
    titles = read_titles()
    mins = read_minutes()
    if len(sections) != 5 or len(notes) != 29:
        print(f"덱에서 섹션 {len(sections)}개·노트 {len(notes)}개를 읽었습니다 — 5·29 여야 합니다.", file=sys.stderr)
        return 3

    sect_by_page = {SECT_AT[k]: sections[k] for k in range(5)}

    def full_note(n: int) -> str:
        body = notes[n - 1]
        head = note_header(n, mins, titles, sect_by_page.get(n))
        return f"{head}\n\n{body}" if body else head

    sldIdLst = prs.slides._sldIdLst  # noqa: SLF001
    old = list(sldIdLst)

    # 표지·본문 먼저 손보기(추가 전 = 24장 상태)
    qr_blob = next(sh.image.blob for sh in prs.slides[0].shapes
                   if sh.shape_type == MSO_SHAPE_TYPE.PICTURE)
    build_cover(prs.slides[0], read_cover(), qr_blob, COVER_BG)
    for k, sid in enumerate(old):
        slide = prs.slides[k]
        retitle_body(slide, BODY_PAGES[k], full_note(BODY_PAGES[k]))

    # 섹션 표지 5장 추가(끝에 붙는다)
    for sec in sections:
        add_section_slide(prs, sec)
    new = list(sldIdLst)[len(old):]

    # 순서 재조합 — O1 · N1 · O2 O3 · N2 · O4 O5 O6 · N3 · O7 O8 O9 · N4 · O10 O11 · N5 · O12..O24
    desired = ([old[0], new[0]] + old[1:3] + [new[1]] + old[3:6] + [new[2]]
               + old[6:9] + [new[3]] + old[9:11] + [new[4]] + old[11:])
    assert len(desired) == 29, len(desired)
    for e in list(sldIdLst):
        sldIdLst.remove(e)
    for e in desired:
        sldIdLst.append(e)

    # 섹션 표지 노트 + 먹 테두리 + 최종 장 번호 확인
    for k, sec in enumerate(sections):
        set_notes(prs.slides[SECT_AT[k] - 1], full_note(SECT_AT[k]))
    for slide in prs.slides:
        add_ink_frame(slide)

    prs.core_properties.title = "생성형 인공지능(AI) 활용 역량 강화 — 2026 FIU 전직원 기록물관리 기본 교육"
    prs.core_properties.subject = "금융정보분석원(FIU) 전직원 특강 · 29장(다크 섹션 표지 5 + 화이트 본문 24)"
    prs.core_properties.keywords = "FIU, 생성형 AI, 기록관리, 강의안, 29장"
    prs.core_properties.author = "송창기"

    out = Path(a.out)
    prs.save(str(out))
    print(f"{out} · 29장 · {out.stat().st_size / 1048576:.1f}MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
