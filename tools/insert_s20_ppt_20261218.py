#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이티브 PPTX 37장 — 「쉬기 전에 — 남은 23.5%는 어디에 쓰십니까」(20장) 한 장 삽입.

이미 36장으로 완성된 PPTX(assets/lecture/생성형AI_활용_역량_강화_전체강의안.pptx)를 열어
**한 장만** 네이티브 도형·텍스트·그림으로 새로 그리고 19장(한자 어휘) 다음 자리에 끼워 넣는다.
`build_lecture_pptx.py` 의 도우미(rect·hairline·textbox·_head·add_ink_frame·set_notes)를 그대로 쓴다.

    python3 tools/insert_s20_ppt_20261218.py            # 36장 → 37장
    python3 tools/insert_s20_ppt_20261218.py --check    # 37장인지 확인만

· 쪽번호는 위치 기준으로 `/37` 로 다시 매기고, 발표자 노트는 덱 data-notes(37개)로 동기화한다.
· 노트 끝에는 세로 발화 호흡 지침 한 줄을 붙인다.
· 좌표는 덱(.pbr)의 판을 960×540pt 로 옮긴 것 — 좌 쇼츠 캡처 2장 + 영상 설명, 우 통계 3칸 · 체감 시계 · n분의 1 · 화두.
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
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN  # noqa: E402
from pptx.util import Pt  # noqa: E402
from lxml import etree  # noqa: E402

import build_lecture_pptx as B  # noqa: E402

PPTX = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx"
DECK = ROOT / "lecture_deck.html"
TOTAL = 37
OLD_TOTAL = 36
AT = 20

IMG1 = ROOT / "assets" / "lecture" / "breath-4-18-81.png"
IMG2 = ROOT / "assets" / "lecture" / "breath-40-765.png"

INK, SOFT, LINE = B.INK, B.SOFT, "E2E8F0"
BLUE, BLUE_D, BLUE_T, BLUE_T2 = "2563EB", "1D4ED8", "EFF6FF", "DBEAFE"
TEAL, TEAL_D, TEAL_T, TEAL_T2 = "0D9488", "0F766E", "F0FDFA", "CCFBF1"
AMBER, AMBER_D, AMBER_T = "B45309", "7C2D12", "FFF7ED"
BODY, MUTED, SLATE = "334155", "64748B", "475569"

KICKER = "INTERMISSION · 쉬는 시간 전 화두"
TITLE = "쉬기 전에 — 남은 23.5%는 어디에 쓰십니까"
SUB = "체감 시간은 나이에 반비례합니다 — 뇌는 반복을 압축하고, 반복 업무는 AI가 맡습니다"

STATS = [
    ("곱하기로 찾은 중앙", "4 → 18 → 81", "4×4.5=18 · 18×4.5=81 — √(4×81)=18", False),
    ("4~18세 14년 = 18~81세 63년", "50 : 50", "같은 체감 길이 — 고등학교를 졸업할 때까지와 그 뒤 63년", False),
    ("40세의 시점", "76.5%", "체감 인생은 이미 네 갈래 중 셋 — 남은 건 23.5%", True),
]
QUOTE = "“어릴 땐 모든 게 첫 경험이라 뇌가 빽빽하게 기억을 녹화하지만, 어른이 되면 반복되는 일상을 통째로 압축해 버립니다.”"
QUOTE_BY = "영상 설명 · 뇌정지 수학 「80세 인생의 진짜 절반은 40세가 아니라 18세」"
CALL_P = ("반복되는 일상은 뇌가 압축합니다. 단순 반복 실무는 AI에게 넘기고, "
          "남은 23.5%는 진짜 판단과 새로운 경험에 아껴 쓰십시오.")
BOXES = [
    ("AI에게 넘기는 반복", "정리·포맷   ·   요약·초안   ·   정형 보고·집계", False),
    ("나에게 남기는 23.5%", "판단   ·   설득·관계   ·   새로운 경험", True),
]
SOURCE = ("출처 · 유튜브 쇼츠 「80세 인생의 진짜 절반은 40세가 아니라 18세」 (뇌정지 수학, 57초) youtube.com/shorts/YkQ6V5YGBbI — "
          "48.7초·53.7초 장면 캡처 · 폴 자네(Paul Janet) 체감 시간 법칙(1877) · 4×4.5=18, 18×4.5=81 · "
          "n세의 1년=1/n은 설명을 위한 단순 모형(실증 법칙 아님)")
BREATH_LINE = "[발화 호흡] 세로로 눌러 끊어 읽기 — / 짧은 여백(0.3초) · // 한 호흡(0.7초) · 핵심 어절은 눌러 또박또박 · 문장 끝은 내리고"


def _chunks() -> list[str]:
    src = DECK.read_text(encoding="utf-8")
    return [c for c in re.split(r'(?=<section[^>]*class="slide)', src) if c.startswith("<section")]


def deck_notes() -> list[str]:
    out = []
    for c in _chunks():
        m = re.search(r'data-notes="(.*?)"', c, re.S)
        out.append(html.unescape(m.group(1)).strip() if m else "")
    return out


def deck_rec() -> list[int]:
    m = re.search(r"const TK_REC=\[([0-9,\s]+)\]", DECK.read_text(encoding="utf-8"))
    return [int(x) for x in m.group(1).split(",")] if m else []


def deck_titles() -> list[str]:
    out = []
    for c in _chunks():
        m = (re.search(r"<h1[^>]*>(.*?)</h1>", c, re.S)
             or re.search(r'<h2[^>]*class="slide-h[^"]*"[^>]*>(.*?)</h2>', c, re.S))
        out.append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(m.group(1)))).strip() if m else "")
    return out


def note_text(n: int, notes, rec, titles) -> str:
    mins = rec[n - 1] if 0 < n <= len(rec) else 0
    head = f"[장 {n:02d}/{TOTAL} · 권장 {mins}분] " if mins else f"[장 {n:02d}/{TOTAL}] "
    body = notes[n - 1] if 0 < n <= len(notes) else ""
    title = titles[n - 1] if 0 < n <= len(titles) else ""
    return (head + title + ("\n\n" + body if body else "") + "\n\n" + BREATH_LINE).strip()


def runs(slide, left, top, width, height, parts, *, align=PP_ALIGN.LEFT, line=1.1):
    box = slide.shapes.add_textbox(Pt(left), Pt(top), Pt(width), Pt(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    for text, size, color, bold, spc in parts:
        r = p.add_run()
        r.text = text
        f = r.font
        f.size = Pt(size)
        f.bold = bold
        f.color.rgb = RGBColor.from_string(color)
        f.name = B.FONT
        rPr = r._r.get_or_add_rPr()
        rPr.set("spc", str(int(round(spc * 100))))
        etree.SubElement(rPr, "{http://schemas.openxmlformats.org/drawingml/2006/main}ea").set("typeface", B.FONT_EA)
    return box


def page_furniture(slide, no: int):
    B.hairline(slide, 55, 508, 850, LINE, 0.75)
    B.rect(slide, 55, 515, 8, 1.5, "9A7418")
    B.textbox(slide, 71, 512, 620, 12,
              [("금융정보분석원(FIU) 전직원 특강 · FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화", 8, SOFT, False, 0, 1.3)])
    B.textbox(slide, 790, 512, 115, 12, [(f"{no:02d} / {TOTAL}", 8, SOFT, True, 0, 1.3)], align=PP_ALIGN.RIGHT)


def build_s20(prs, notes_text: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])   # Blank
    B.rect(slide, 0, 0, 960, 540, getattr(B, "BODY_BG", "FFFFFF"))
    B._head(slide, KICKER, TITLE, SUB)

    # ── 왼쪽 — 쇼츠 캡처 2장 ─────────────────────────────────────────────
    iw, ih, ix1, ix2, iy = 151.0, 267.0, 55.0, 214.0, 136.0
    for x, img, tag, cap in (
        (ix1, IMG1, "장면 1 · 48.7초", "4세 → 18세 → 81세. 14년과 63년 — 체감은 50 대 50"),
        (ix2, IMG2, "장면 2 · 53.7초", "40세엔 이미 76.5%. 18세 50% · 30세 67% · 40세 76.5% 경과"),
    ):
        runs(slide, x, 127, iw, 8, [(tag, 6.2, BLUE_D, True, 0.2)], line=1.1)
        slide.shapes.add_picture(str(img), Pt(x), Pt(iy), width=Pt(iw), height=Pt(ih))
        B.textbox(slide, x, iy + ih + 4, iw, 18, [(cap, 6.2, SLATE, False, 0, 1.35)])

    # 왼쪽 아래 — 영상 설명 인용
    qy, qh = 430.0, 44.0
    B.rect(slide, 55, qy, 310, qh, "F8FAFC", LINE, radius=4, line_w=0.75)
    B.rect(slide, 55, qy + 6, 2.0, qh - 12, "64748B")
    B.textbox(slide, 63, qy + 5, 296, 24, [(QUOTE, 6.8, BODY, False, 0, 1.35)])
    B.textbox(slide, 63, qy + 30, 296, 10, [(QUOTE_BY, 5.4, MUTED, True, 0.1, 1.2)])

    # ── 오른쪽 — 통계 3칸 ────────────────────────────────────────────────
    rx, rw = 381.0, 524.0
    gap = 6.0
    cw = (rw - gap * 2) / 3
    sy, sh = 134.0, 56.0
    for k, (sk, big, sub, hot) in enumerate(STATS):
        x = rx + (cw + gap) * k
        B.rect(slide, x, sy, cw, sh, AMBER_T if hot else "F8FAFC", "FED7AA" if hot else LINE, radius=5, line_w=0.75)
        runs(slide, x + 8, sy + 5, cw - 16, 9, [(sk, 6.2, AMBER if hot else BLUE, True, 0.2)], line=1.15)
        runs(slide, x + 8, sy + 15, cw - 16, 20, [(big, 18.5, AMBER if hot else INK, True, -0.6)], line=1.05)
        B.textbox(slide, x + 8, sy + 37, cw - 16, 16, [(sub, 6.0, AMBER_D if hot else MUTED, False, 0, 1.3)])

    # ── 체감 시계 ────────────────────────────────────────────────────────
    ky, kh = 196.0, 62.0
    B.rect(slide, rx, ky, rw, kh, "FFFFFF", LINE, radius=5, line_w=0.75)
    runs(slide, rx + 9, ky + 7, 120, 10, [("체감 시계", 8.0, INK, True, -0.2)], line=1.1)
    B.textbox(slide, rx + 170, ky + 8, rw - 179, 9,
              [("n살의 1년 = 1/n · 쌓이면 로그(ln) — ln(40/4) ÷ ln(81/4) = 76.5%", 5.9, MUTED, False, 0, 1.2)],
              align=PP_ALIGN.RIGHT)
    bx, by, bw, bh = rx + 9, ky + 30, rw - 18, 9.0
    B.rect(slide, bx, by, bw, bh, BLUE_T, "BFDBFE", radius=3, line_w=0.75)
    B.rect(slide, bx, by, bw * 0.765, bh, "F59E0B", radius=0)
    B.rect(slide, bx + bw * 0.765, by, bw * 0.235, bh, BLUE_T2, radius=0)
    marks = [(0.0, "4세", "0%", "start"), (0.5, "18세", "50%", "mid"), (0.67, "30세", "67%", "mid"),
             (0.765, "40세", "76.5%", "mid"), (1.0, "81세", "100%", "end")]
    for frac, lab, pct, kind in marks:
        mx = bx + bw * frac
        now = lab == "40세"
        B.hairline(slide, mx, by - 2, 0.01, AMBER if now else "475569", 1.0)
        tw = 44
        if kind == "start":
            tx, al = mx, PP_ALIGN.LEFT
        elif kind == "end":
            tx, al = mx - tw, PP_ALIGN.RIGHT
        else:
            tx, al = mx - tw / 2, PP_ALIGN.CENTER
        B.textbox(slide, tx, by - 12, tw, 9, [(lab, 6.4, AMBER if now else INK, True, 0, 1.1)], align=al)
        B.textbox(slide, tx, by + bh + 3, tw, 9, [(pct, 6.0, AMBER if now else MUTED, True, 0, 1.1)], align=al)

    # ── 같은 1년, 체감은 n분의 1 ──────────────────────────────────────────
    fy, fh = 266.0, 22.0
    B.rect(slide, rx, fy, rw, fh, "FFFFFF", LINE, radius=5, line_w=0.75)
    B.textbox(slide, rx + 9, fy + 6, rw - 18, 10,
              [("같은 1년, 체감은 n분의 1    5세 1/5  →  20세 1/20  →  50세 1/50    ·    5살의 1년이 50살의 1년보다 10배 깁니다",
                6.4, SLATE, False, 0, 1.2)])

    # ── 화두 상자 ────────────────────────────────────────────────────────
    cy, ch = 296.0, 171.0
    B.rect(slide, rx, cy, rw, ch, "F8FAFF", BLUE_T2, radius=6, line_w=0.9)
    B.rect(slide, rx, cy, 3.0, ch, BLUE)
    B.rect(slide, rx + 8, cy + (ch - 30) / 2, 12, 30, BLUE_T, "BFDBFE", radius=3, line_w=0.6)
    B.textbox(slide, rx + 8, cy + (ch - 30) / 2 + 4, 12, 26,
              [("화\n두", 5.6, BLUE_D, True, 0, 1.15)], align=PP_ALIGN.CENTER)
    B.textbox(slide, rx + 26, cy + 12, rw - 38, 46, [(CALL_P, 11.0, INK, True, -0.2, 1.45)])
    bw2 = (rw - 38 - gap) / 2
    for k, (head, txt, mine) in enumerate(BOXES):
        x = rx + 26 + (bw2 + gap) * k
        B.rect(slide, x, cy + 82, bw2, 52, TEAL_T if mine else BLUE_T, TEAL_T2 if mine else "BFDBFE", radius=5, line_w=0.75)
        B.textbox(slide, x + 9, cy + 90, bw2 - 18, 10, [(head, 7.0, TEAL_D if mine else BLUE_D, True, 0.2, 1.2)])
        B.textbox(slide, x + 9, cy + 106, bw2 - 18, 20, [(txt, 7.2, "115E59" if mine else "1E3A8A", False, 0, 1.3)])

    # ── 출처 ─────────────────────────────────────────────────────────────
    B.textbox(slide, 55, 480, 850, 18, [(SOURCE, 5.3, "94A3B8", False, 0, 1.35)])

    page_furniture(slide, AT)
    B.add_ink_frame(slide)
    B.set_notes(slide, notes_text)
    return slide


def renumber(prs):
    n = 0
    for slide in prs.slides:
        n += 1
        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            if re.fullmatch(r"\d\d / \d\d", sh.text_frame.text.strip()):
                sh.text_frame.paragraphs[0].runs[0].text = f"{n:02d} / {TOTAL}"
    return n


def audit(prs, idx: int) -> list[str]:
    bad = []
    slide = prs.slides[idx]
    for sh in slide.shapes:
        try:
            l, t = sh.left.pt, sh.top.pt
            w, h = sh.width.pt, sh.height.pt
        except TypeError:
            continue
        if l < -0.5 or t < -0.5 or l + w > 960.5 or t + h > 540.5:
            bad.append(f"{sh.shape_type} {sh.name} ({l:.1f},{t:.1f},{w:.1f},{h:.1f})")
    return bad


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
    if len(ids) != OLD_TOTAL:
        print(f"기준본이 {OLD_TOTAL}장이어야 합니다(현재 {len(ids)}장).", file=sys.stderr)
        return 2

    notes, rec, titles = deck_notes(), deck_rec(), deck_titles()
    if not (len(notes) == len(rec) == len(titles) == TOTAL):
        print(f"덱 데이터가 {len(notes)}·{len(rec)}·{len(titles)} — 모두 {TOTAL}이어야 합니다.", file=sys.stderr)
        return 3

    old = list(ids)
    build_s20(prs, note_text(AT, notes, rec, titles))
    new_id = list(ids)[-1]
    desired = old[: AT - 1] + [new_id] + old[AT - 1:]
    assert len(desired) == TOTAL, len(desired)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    for e in list(ids):
        ids.remove(e)
    for e in desired:
        ids.append(e)

    for n in range(1, TOTAL + 1):
        B.set_notes(prs.slides[n - 1], note_text(n, notes, rec, titles))
    n = renumber(prs)

    bad = audit(prs, AT - 1)
    prs.core_properties.subject = f"금융정보분석원(FIU) 전직원 특강 · {TOTAL}장(다크 섹션 표지 5 + 화이트 본문 32)"
    prs.core_properties.keywords = f"FIU, 생성형 AI, 기록관리, 강의안, {TOTAL}장, 체감 시간, 폴 자네, 세로 발화 호흡, 교보문고"
    prs.save(str(PPTX))
    print(f"{PPTX.name} · {n}장 · {PPTX.stat().st_size / 1048576:.1f}MB · 장표 밖 도형 {len(bad)}")
    for b in bad:
        print("  !", b)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
