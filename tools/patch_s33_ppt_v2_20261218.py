#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이티브 PPTX 33장을 「서비스 도판」 판으로 다시 그린다 (2026-12-18 밤).

앞선 33장(글자 카드 8개)을 지우고, 웹 덱과 **같은 그림 두 장**(assets/lecture/s33-case1.png ·
s33-case2.png)을 넣어 다시 조판한다. 좌표는 덱의 실측 상자(1920×1080)를 960×540pt 로 옮긴 것.

    python3 tools/patch_s33_ppt_v2_20261218.py            # 제자리 갱신
    python3 tools/patch_s33_ppt_v2_20261218.py --check     # 36장·그림 2장이 들어갔는지 확인만

· 발표자 노트는 덱 data-notes 로 다시 동기화하고, 쪽번호는 그대로 36장 기준.
· 저장 전에 장표(960×540) 밖으로 나간 도형을 세어 0이 아니면 exit 1.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from lxml import etree  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN  # noqa: E402
from pptx.util import Pt  # noqa: E402

import build_lecture_pptx as B  # noqa: E402

PPTX = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx"
DECK = ROOT / "lecture_deck.html"
IMG1 = ROOT / "assets" / "lecture" / "s33-case1.png"
IMG2 = ROOT / "assets" / "lecture" / "s33-case2.png"
TOTAL = 36
AT = 33

INK, SOFT, LINE = "0F172A", "64748B", "E2E8F0"
BLUE, BLUE_D, BLUE_T, BLUE_T2 = "2563EB", "1D4ED8", "EFF6FF", "DBEAFE"
TEAL, TEAL_D, TEAL_T, TEAL_T2 = "0D9488", "0F766E", "F0FDFA", "CCFBF1"
SLATE = "334155"

KICKER = "MODULE 05 · SERVICE STORY"
VENUE = "2026. 12. 21. 14:00 · 온나라 PC 영상회의"
TITLE = "은행은 고객을, 우리는 담당자를 지킵니다"
SUB = "카카오뱅크 「AI-Safety 콜봇」과 우리가 만든 「음성 자금세탁방지 상담 데스크」 — 같은 원리, 두 개의 서비스"

CH = [
    ("CASE 1 · 카카오뱅크", "「AI-Safety 콜봇」 — 은행이 고객을 지키는 서비스", "2026. 9. 도입",
     BLUE_D, BLUE, IMG1),
    ("CASE 2 · 우리가 만든 것", "「음성 자금세탁방지 상담 데스크」 — 실무자를 돕는 서비스", "VOICE AML DESK · LIVE",
     TEAL_D, TEAL, IMG2),
]
CAP = ("왜 전화인가", "사기범과 통화하는 동안에는 화면을 볼 수 없기 때문입니다.")
LIVE = ("지금 걸어 볼 수 있습니다", "+1 650-252-2401", "웹 화면에서 체험")  # nextsast:ignore ULTRA-PII-KR-005 — 강의 소개 문구 속 미국 전화번호(+1 650-252-2401) — 계좌번호 아님
BAND = ("핵심", [("AI가 위험 앞에서 한 번 ", "0F172A", False), ("멈춰 세우고", "1D4ED8", True),
                (", 최종 판단과 설득은 ", "0F172A", False), ("사람", "1D4ED8", True), ("이 맡습니다", "0F172A", False)])
SOURCE = ("출처 · 인사이트코리아 「[인터뷰] 카뱅 최경옥 매니저」 2026-11-30(idxno=260067) · 카카오뱅크 공개 자료 2026-12 — 수치는 보도·당사 공개값"
          " · 우리 서비스 시연 화면 2026-12-18(twilio-voice-law-agent.onrender.com) · 근거 법령 7종·조문 45개")

# 덱 실측 상자(1920×1080px) → pt(÷2)
X, W = 36.0, 888.0
CW = 434.0
XL = 36.0
XR = 490.0
Y_CH, H_CH = 102.3, 14.5
Y_FIG = 121.3
H_FIG = 317.9
Y_CAP, H_CAP = 444.7, 16.5
Y_LIVE, H_LIVE = 439.2, 22.0
Y_BAND, H_BAND = 466.0, 25.5
Y_SRC = 496.5
Y_FOOT = 505.5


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
    return (head + title + ("\n\n" + body if body else "")).strip()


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
    for text, size, color, bold in parts:
        r = p.add_run()
        r.text = text
        f = r.font
        f.size = Pt(size)
        f.bold = bold
        f.color.rgb = RGBColor.from_string(color)
        f.name = B.FONT
        rPr = r._r.get_or_add_rPr()
        etree.SubElement(rPr, "{http://schemas.openxmlformats.org/drawingml/2006/main}ea").set("typeface", B.FONT_EA)
    return box


def page_furniture(slide, no: int):
    B.hairline(slide, X, Y_FOOT, W, LINE, 0.75)
    B.rect(slide, X, Y_FOOT + 7, 8, 1.5, "9A7418")
    B.textbox(slide, X + 16, Y_FOOT + 4, 620, 12,
              [("금융정보분석원(FIU) 전직원 특강 · FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화", 8, SOFT, False, 0, 1.3)])
    B.textbox(slide, X + W - 115, Y_FOOT + 4, 115, 12, [(f"{no:02d} / {TOTAL}", 8, SOFT, True, 0, 1.3)],
              align=PP_ALIGN.RIGHT)


def build_s33(slide, notes_text: str):
    B.clear_slide(slide)
    B.rect(slide, 0, 0, 960, 540, "FFFFFF")

    # 머리말
    B.textbox(slide, X, 20.5, 600, 9, [(KICKER, 8, BLUE, True, 1.2, 1.25)])
    B.textbox(slide, X + W - 240, 20.5, 240, 9, [(VENUE, 7.5, SOFT, False, 0, 1.25)], align=PP_ALIGN.RIGHT)
    B.textbox(slide, X, 29.5, W, 33, [(TITLE, 25, INK, True, -0.95, 1.15)])
    B.textbox(slide, X, 70.5, 812, 22, [(SUB, 11.5, SOFT, False, -0.1, 1.35)])

    # 두 열 — 열 머리 · 그림
    for k, (head, sub, tag, dark, accent, img) in enumerate(CH):
        x = XL if k == 0 else XR
        runs(slide, x, Y_CH, CW - 72, 9, [(head, 8.5, dark, True), ("   " + sub, 7.0, SOFT, False)], line=1.15)
        B.textbox(slide, x + CW - 68, Y_CH, 68, 8, [(tag, 5.8, "94A3B8", True, 0.3, 1.2)], align=PP_ALIGN.RIGHT)
        B.hairline(slide, x, Y_CH + H_CH - 1.0, CW, accent, 1.0)
        slide.shapes.add_picture(str(img), Pt(x), Pt(Y_FIG), width=Pt(CW), height=Pt(H_FIG))

    # 왼쪽 캡션
    runs(slide, XL, Y_CAP + 1, CW, 12,
         [("왜 전화인가   ", 6.0, BLUE_D, True), (CAP[1], 7.4, SLATE, False)], line=1.3)

    # 오른쪽 라이브 띠
    B.rect(slide, XR, Y_LIVE, CW, H_LIVE, TEAL_T, TEAL, radius=5, line_w=0.9)
    runs(slide, XR + 12, Y_LIVE + 5.5, CW - 24, 8,
         [(LIVE[0] + "   ", 6.2, TEAL_D, True), (LIVE[1], 9.6, INK, True)], line=1.1)
    runs(slide, XR + 12, Y_LIVE + 14.4, CW - 24, 7, [(LIVE[2], 6.6, TEAL_D, True)], line=1.1)

    # 핵심 띠
    B.rect(slide, X, Y_BAND, W, H_BAND, "F8FAFF", BLUE_T2, radius=6, line_w=0.75)
    B.rect(slide, X, Y_BAND, 2.0, H_BAND, BLUE)
    B.textbox(slide, X + 12, Y_BAND + 8.5, 40, 9, [(BAND[0], 6.2, BLUE_D, True, 0.9, 1.3)])
    runs(slide, X + 52, Y_BAND + 5.5, W - 66, 15, [(t, 9.8, c, b) for t, c, b in BAND[1]], line=1.3)

    # 출처
    B.textbox(slide, X, Y_SRC, W, 8, [(SOURCE, 5.2, "94A3B8", False, 0, 1.3)])

    page_furniture(slide, AT)
    B.set_notes(slide, notes_text)


def audit(prs, idx: int) -> list[str]:
    bad = []
    for sh in prs.slides[idx].shapes:
        try:
            l, t, w, h = sh.left.pt, sh.top.pt, sh.width.pt, sh.height.pt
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
    n = len(prs.slides._sldIdLst)  # noqa: SLF001
    if a.check:
        pics = sum(1 for sh in prs.slides[AT - 1].shapes if sh.shape_type == 13)
        print(f"slides {n} · 33장 그림 {pics}장 · {'OK' if n == TOTAL and pics >= 2 else '아직 새 판 아님'}")
        return 0 if n == TOTAL and pics >= 2 else 1
    if n != TOTAL:
        print(f"PPTX 가 {TOTAL}장이어야 합니다(지금 {n}장).", file=sys.stderr)
        return 2

    notes, rec, titles = deck_notes(), deck_rec(), deck_titles()
    if not (len(notes) == len(rec) == len(titles) == TOTAL):
        print(f"덱 데이터 {len(notes)}·{len(rec)}·{len(titles)} — 모두 {TOTAL}이어야 합니다.", file=sys.stderr)
        return 3

    build_s33(prs.slides[AT - 1], note_text(AT, notes, rec, titles))
    for i in range(1, TOTAL + 1):
        B.set_notes(prs.slides[i - 1], note_text(i, notes, rec, titles))
    # 먹 테두리(이미 있으면 중복 방지)
    has_frame = any(sh.name == "ink-frame" for sh in prs.slides[AT - 1].shapes)
    if not has_frame:
        B.add_ink_frame(prs.slides[AT - 1])

    bad = audit(prs, AT - 1)
    prs.core_properties.keywords = (f"FIU, 생성형 AI, 기록관리, 강의안, {TOTAL}장, "
                                    "서비스 사례, AI-Safety 콜봇, 음성 자금세탁방지 상담 데스크")
    prs.save(str(PPTX))
    print(f"{PPTX.name} · {n}장 · {PPTX.stat().st_size / 1048576:.1f}MB · 장표 밖 도형 {len(bad)}")
    for b in bad:
        print("  !", b)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
