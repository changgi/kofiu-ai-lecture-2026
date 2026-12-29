#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이티브 PPTX 34장 — 「포피(Poppy) v1.0」(11장) 한 장 삽입.

이미 33장으로 완성된 PPTX(assets/lecture/생성형AI_활용_역량_강화_전체강의안.pptx)를 열어
**한 장만** 네이티브 도형으로 새로 그리고 10장 다음 자리에 끼워 넣는다.
`build_lecture_pptx.py` 의 도우미(textbox·rect·hairline·_head·add_ink_frame)를 그대로 쓴다.

    python3 tools/insert_poppy_ppt_20261217.py            # 33장 → 34장
    python3 tools/insert_poppy_ppt_20261217.py --check    # 34장인지 확인만

· 쪽번호는 위치 기준으로 `/34` 로 다시 매기고, 발표자 노트는 덱 data-notes(34개)로 동기화한다.
· 좌표는 덱(.p11)의 판을 960×540pt 로 옮긴 것 — 왼쪽 5 빌딩블록 + 승인 띠, 오른쪽 FIU 관점 3장 + 타임라인.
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
TOTAL = 34
AT = 11
OLD_TOTAL = 33

INK, SOFT, LINE = B.INK, B.SOFT, "E2E8F0"
BLUE, BLUE_D, BLUE_T, BLUE_T2 = "2563EB", "1D4ED8", "EFF6FF", "DBEAFE"
TEAL, TEAL_D, TEAL_T, TEAL_T2 = "0D9488", "0F766E", "F0FDFA", "CCFBF1"
BODY, MUTED, SLATE = "334155", "64748B", "475569"

KICKER = "MODULE 02 · AGENTIC ASSISTANTS"
TITLE = "포피(Poppy) v1.0 — 에이전트가 기업의 문을 여는 표준"
SUB = "2026-11-13 정식 1.0 — 비밀번호를 넘기지 않고, 승인된 범위 안에서만. 12월 16일 피클, 17일 국내 20여 개사가 설계 파트너로 합류"

BLOCKS = [
    ("01", "탐색 (Discovery)", "/.well-known/poppy.json",
     "기업이 자기 도메인에 파일 하나를 올린다 — 허용하는 업무 범위와 로그인 방식을 그 자리에서 공개한다"),
    ("02", "세션 (Sessions)", "전자서명 · Poppy-Session JWT",
     "요청마다 에이전트가 서명해 신원을 밝힌다 — 기업은 누구를 대신한 요청인지 안다"),
    ("03", "로그인 (Sign-in)", "OAuth 최소권한",
     "고객은 기업 페이지에서 직접 로그인한다 — 에이전트는 비밀번호를 보지 못하고 승인된 범위의 토큰만 받는다"),
    ("04", "연속성 (Continuity)", "하나의 토큰",
     "웹사이트·API·기업 자체 에이전트까지 같은 인증으로 이어 간다 — 채널이 바뀌어도 다시 하지 않는다"),
    ("05", "채널 (Channels)", "연동 방식은 기업이 고른다",
     "웹으로 붙을지, API로 붙을지, 자사 에이전트로 붙을지 — 기업이 자기 환경에 맞춰 정한다"),
]
CARDS = [
    ("① 자동 실행이 아니라 승인 경계", "“어디서 사람이 멈추는가”를 규격으로",
     "법령·내규가 정한 자리는 Operation Approvals로 남긴다 — 자동화의 정도가 아니라 통제의 위치를 정하는 표준이다"),
    ("② 최소권한이 기본값", "비밀번호 미전달 + 기업이 범위를 정한다",
     "기업이 허용 업무를 먼저 공개하고, 고객이 그 안에서 승인한다 — 도구 권한을 좁히는 일이 표준의 전제다"),
    ("③ 설계 파트너 참여 ≠ 서비스 개방", "카카오뱅크가 그은 선",
     "합류 발표 당일 “외부 AI 에이전트에 금융서비스를 개방하는 것은 아니다” — 표준 논의 참여와 실제 개통은 별개다"),
]
TIMELINE = [("10.06", "시에라·메타\n최초 공개", BLUE_D), ("11.13", "정식\nv1.0 발표", BLUE_D),
            ("12.16", "피클\n설계 파트너", BLUE_D), ("12.17", "국내 20여 개사\n합류", TEAL_D)]
SOURCE = [
    "출처 · Sierra 「포피 in Korea」·poppy-in-korea(2026-12-17) · personalagentprotocol.org 스펙 1.0(2026-11-14 발행)·Operations 확장 v3",
    "· ZDNet Korea(2026-12-17) · 국내 참여: BC카드·카카오뱅크·카카오페이손해보험·한화손해보험·메리츠화재·라이나생명·대한항공·쏘카·LG유플러스·BGF리테일(CU) 등 20여 곳",
    "· 표기: 설계 파트너 합류는 서비스 개통이 아니며, 금액·조건은 기업이 정한다",
]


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
    """한 문단에 여러 런 — 제목(굵게) + 코드 칩(작게)을 한 줄에."""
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


def build_s11(prs, notes_text: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])   # Blank
    B.rect(slide, 0, 0, 960, 540, getattr(B, "BODY_BG", "FFFFFF"))
    B._head(slide, KICKER, TITLE, SUB)

    # ── 왼쪽: 5 빌딩블록 ────────────────────────────────────────────────
    lx, lw = 55.0, 520.0
    runs(slide, lx, 126, lw - 90, 12,
         [("5 BUILDING BLOCKS", 9, BLUE_D, True, 0.9), ("   기업이 공개하고, 에이전트가 따른다", 7, MUTED, False, 0)], line=1.2)
    B.textbox(slide, lx + lw - 90, 126, 90, 10, [("SPEC 1.0 · 2026.11.14", 6, "94A3B8", True, 0.35, 1.2)],
              align=PP_ALIGN.RIGHT)
    B.hairline(slide, lx, 139, lw, BLUE, 1.0)

    y = 146.0
    h, gap = 47.0, 4.0
    for num, name, code, desc in BLOCKS:
        B.rect(slide, lx, y, lw, h, "FFFFFF", LINE, radius=5, line_w=0.75)
        B.rect(slide, lx, y + 7, 1.5, h - 14, BLUE)
        B.rect(slide, lx + 9, y + 15, 17, 17, BLUE_T, BLUE_T2, radius=4.5, line_w=0.6)
        B.textbox(slide, lx + 9, y + 19.5, 17, 10, [(num, 7, BLUE_D, True, 0, 1.1)], align=PP_ALIGN.CENTER)
        runs(slide, lx + 33, y + 8, lw - 45, 14,
             [(name, 11, INK, True, -0.4), ("   " + code, 6.25, BLUE_D, True, 0)], line=1.05)
        B.textbox(slide, lx + 33, y + 24, lw - 45, 20, [(desc, 7.2, SLATE, False, 0, 1.3)])
        y += h + gap

    # 승인 띠
    by = y + 2
    B.rect(slide, lx, by, lw, 46, TEAL_T, TEAL, radius=5, line_w=1.0)
    runs(slide, lx + 10, by + 7, lw - 20, 12,
         [("OPERATION APPROVALS", 6.5, TEAL_D, True, 0.8), ("   되돌리기 어려운 실행은 사람이 마지막에 멈춘다", 9, INK, True, -0.3)],
         line=1.1)
    B.textbox(slide, lx + 10, by + 21, lw - 20, 22,
              [("기업이 정확한 조건(금액·날짜·대상)을 terms로 내밀고 실행을 멈춘다 → 사용자가 승인 → 같은 요청을 승인과 함께 다시 보낸다.",
                6.8, BODY, False, 0, 1.3),
               ("승인은 그 개정판 하나에만 유효하고, 같은 승인으로 두 번 실행되지 않는다", 6.8, BODY, True, 0, 1.3)])

    # ── 오른쪽: FIU 관점 + 타임라인 ─────────────────────────────────────
    rx, rw = 592.0, 313.0
    runs(slide, rx, 126, rw, 12,
         [("FIU · 금융권 관점", 9, TEAL_D, True, 0.6), ("   표준을 읽는 세 줄", 7, MUTED, False, 0)], line=1.2)
    B.hairline(slide, rx, 139, rw, TEAL, 1.0)

    y = 146.0
    ch, cgap = 78.0, 5.0
    for tag, head, desc in CARDS:
        B.rect(slide, rx, y, rw, ch, "FCFDFE", LINE, radius=5, line_w=0.75)
        B.rect(slide, rx, y + 9, 1.8, ch - 18, TEAL)
        B.textbox(slide, rx + 10, y + 8, rw - 20, 9, [(tag, 6.5, TEAL_D, True, 0.2, 1.2)])
        B.textbox(slide, rx + 10, y + 19, rw - 20, 13, [(head, 9, INK, True, -0.3, 1.15)])
        B.textbox(slide, rx + 10, y + 34, rw - 20, 38, [(desc, 6.8, SLATE, False, 0, 1.32)])
        y += ch + cgap

    # 타임라인
    ty = y + 4
    B.hairline(slide, rx, ty, rw, LINE, 0.5)
    seg = rw / len(TIMELINE)
    for i, (date, label, color) in enumerate(TIMELINE):
        cx = rx + seg * i
        B.textbox(slide, cx, ty + 6, seg, 12, [(date, 9.5, color, True, -0.2, 1.05)], align=PP_ALIGN.CENTER)
        B.textbox(slide, cx, ty + 19, seg, 18, [(label, 6, MUTED, False, 0, 1.3)], align=PP_ALIGN.CENTER)

    # 출처 3줄
    B.textbox(slide, 55, 476, 850, 26, [(s, 5.6, "94A3B8", False, 0, 1.35) for s in SOURCE])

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
    """장표 밖으로 나간 도형·빈 노트 확인(렌더러가 없는 환경에서의 최소 검증)."""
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
    build_s11(prs, note_text(AT, notes, rec, titles))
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
    prs.core_properties.subject = f"금융정보분석원(FIU) 전직원 특강 · {TOTAL}장(다크 섹션 표지 5 + 화이트 본문 29)"
    prs.core_properties.keywords = f"FIU, 생성형 AI, 기록관리, 강의안, {TOTAL}장, Poppy, 포피"
    prs.save(str(PPTX))
    print(f"{PPTX.name} · {n}장 · {PPTX.stat().st_size / 1048576:.1f}MB · 장표 밖 도형 {len(bad)}")
    for b in bad:
        print("  !", b)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
