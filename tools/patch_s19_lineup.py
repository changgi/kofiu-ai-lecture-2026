#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""19장(실무에서 바로 쓰는 추천 라인업) 네이티브 PPTX 패치 — 2026-12-14 갱신분.

`lecture_deck.html` 19장을 **실측 인기 도구 12종 + 목적별 테크트리 3종**으로 바꾸면서,
31장 네이티브 PPTX 의 19장만 같은 내용·같은 서식(먹 테두리·흰 카드·한 가지 파랑)으로 다시 그린다.
다른 30장은 손대지 않는다. 좌표 단위는 pt(960×540) — 덱 HTML 의 px ÷ 2.

    python3 tools/patch_s19_lineup.py              # 제자리 갱신
    python3 tools/patch_s19_lineup.py --check       # 19장이 새 구성인지 확인만(exit 1 = 옛 구성)
    python3 tools/patch_s19_lineup.py --dry-run     # 저장 없이 도형 수·경계만 검사
    python3 tools/patch_s19_lineup.py --path x.pptx # 다른 파일에 적용

19장에서 유지하는 것: 킥커(0) · 일시(1) · 제목(2) · 부제(3) · 가는 선(4) · 바닥글(85~88) · 먹 테두리(89).
다시 그리는 것: 층 4개 헤더·카드 12장·목적별 테크트리 3줄·배치 원칙 띠·출처 줄.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Pt

ROOT = Path(__file__).resolve().parent.parent
PPTX = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx"

FONT = "Pretendard"
FONT_EA = "맑은 고딕"
INK = "0F172A"
MUTED = "64748B"
SOFT = "94A3B8"
HAIR = "E2E8F0"
WHITE = "FFFFFF"
BLUE = "1E40AF"
STRIP_BG = "F7F9FC"
STRIP_LINE = "E2E7EF"
STRIP_INK = "0B1020"
STRIP_TEXT_INK = "1B2434"
END_BG = "F3F7FE"
END_LINE = "C2D2EF"
END_INK = "14306B"
ROW_BG = "FCFDFF"

S19 = 18  # 0-based

LAYERS = [
    dict(x=55.0, c="6D28D9", tag="SKILLS", key="스킬", em="판단 매뉴얼 · 설치 수",
         items=[("find-skills", "에이전트가 필요한 스킬을 찾아 설치", "480만"),
                ("agent-browser", "웹 열고 클릭·입력·수집 자동화", "202만"),
                ("문서 스킬 4종", "docx·xlsx·pptx·pdf — 공문·표", "98만")]),
    dict(x=270.5, c="B45309", tag="CONNECTORS", key="커넥터", em="인증 파이프 · Claude 순위",
         items=[("Google Workspace", "Gmail·Drive·Sheets·Calendar", "1·2·3위"),
                ("Slack · Notion", "대화·문서를 그대로 연결", "5·6위"),
                ("Microsoft 365", "Outlook·Teams·OneDrive", "상위 10")]),
    dict(x=486.0, c="0D9488", tag="PLUGINS", key="플러그인", em="전용 부품 · Claude 설치",
         items=[("Superpowers", "계획 → 구현 → 검증을 강제", "101만"),
                ("Code Review", "문서·코드를 여러 관점에서 검토", "44만"),
                ("Canva · Figma", "보고서·발표자료 디자인", "4·7위")]),
    dict(x=701.5, c="BE123C", tag="MCP", key="MCP 서버", em="표준 포트 · 주간 다운로드",
         items=[("Playwright MCP", "★4.1만 · 브라우저를 직접 조작", "주 1,256만"),
                ("Chrome DevTools MCP", "★6.3만 · 화면·콘솔·성능 검사", "주 352만"),
                ("Context7 MCP", "★6.6만 · 라이브러리 최신 문서", "주 166만")]),
]

TRACKS = [
    dict(c="1D4ED8", no="01", goal="문서·보고서·엑셀", sub="회의록·공문·표를 30분에",
         steps=[("문서 스킬 4종", "서식·표 그대로"),
                ("Drive·Sheets 커넥터", "원본에 인증만"),
                ("데이터 분석 · Code Interpreter", "10만 행 집계·차트"),
                ("결재용 보고서", "근거·표·각주")]),
    dict(c="B45309", no="02", goal="자료 조사·팩트체크", sub="출처 있는 조사 보고서",
         steps=[("find-skills · agent-browser", "웹 수집을 자동화"),
                ("심층 리서치(Deep Research)", "계획 → 수집 → 인용"),
                ("Playwright MCP", "로그인·검색 반복"),
                ("출처 붙은 요약", "원문 대조")]),
    dict(c="0D9488", no="03", goal="업무 도구·대시보드", sub="엑셀 반복을 앱으로",
         steps=[("frontend-design · humanizer", "AI 티 없는 화면·문장"),
                ("GitHub · Notion 커넥터", "버전·문서 연결"),
                ("GitHub · Chrome DevTools MCP", "빌드·검수 자동"),
                ("사내 앱·MCP 배포", "Vercel · kofiu-harness")]),
]

SUB = "지금 가장 많이 설치된 네 층 — 그리고 목적별로 붙이는 순서 세 줄"
STRIP_LABEL = "배치 원칙"
STRIP_TEXT = ("스킬은 판단 · 커넥터는 인증 · 플러그인은 기능 · MCP는 표준 — "
              "붙이는 순서도 늘 같다: 절차 → 인증 → 표준 → 실행")
SOURCE = ("출처 · 스킬 skills.sh(2026.12.14) · 커넥터 스토어 순위 Agent Ready(2026.12) · "
          "플러그인 Claude 마켓 설치 수(2026.12.10) · MCP 주간 다운로드·★ mcpmorning(2026.12.13) · "
          "숫자는 설치·다운로드 기준이지 사람 수가 아님 · 우리 하네스: /harness/")

LEFT, RIGHT = 55.0, 905.0
W = RIGHT - LEFT
COL_W = 203.5
ITEM_TOP = (155.0, 202.0, 249.0)
ITEM_H = 44.0
CHIP_W = 60.0
TREE_HEAD_Y = 302.0
ROW_Y = (316.0, 350.5, 385.0)
ROW_H = 31.5
STRIP_Y, STRIP_H = 425.0, 28.0
SRC_Y = 459.0


def box(slide, left, top, width, height, text, size, color, bold=False, *,
        align=PP_ALIGN.LEFT, spacing=0.0):
    tb = slide.shapes.add_textbox(Pt(left), Pt(top), Pt(width), Pt(height))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    r = p.add_run()
    r.text = text
    f = r.font
    f.size = Pt(size)
    f.bold = bold
    f.color.rgb = RGBColor.from_string(color)
    f.name = FONT
    rPr = r._r.get_or_add_rPr()  # noqa: SLF001
    rPr.set("spc", str(int(round(spacing * 100))))
    rPr.append(rPr.makeelement(
        "{http://schemas.openxmlformats.org/drawingml/2006/main}ea", {"typeface": FONT_EA}))
    return tb


def shape(slide, kind, left, top, width, height, fill=None, line=None, line_w=0.5):
    s = slide.shapes.add_shape(kind, Pt(left), Pt(top), Pt(width), Pt(height))
    s.shadow.inherit = False
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = RGBColor.from_string(fill)
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = RGBColor.from_string(line)
        s.line.width = Pt(line_w)
    if s.has_text_frame:
        tf = s.text_frame
        tf.word_wrap = False
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    return s


def badge(slide, left, top, d, color, text):
    s = shape(slide, MSO_SHAPE.OVAL, left, top, d, d, fill=WHITE, line=color, line_w=0.75)
    p = s.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.size = Pt(5.75)
    r.font.bold = True
    r.font.color.rgb = RGBColor.from_string(color)
    r.font.name = FONT
    return s


def draw_header(slide, x, layer):
    c = layer["c"]
    shape(slide, MSO_SHAPE.RECTANGLE, x, 123.0, COL_W, 2.0, fill=c)
    box(slide, x, 127.5, 90.0, 8.0, layer["tag"], 5.75, c, True, spacing=0.6)
    box(slide, x, 136.0, 90.0, 12.0, layer["key"], 10.0, INK, True)
    box(slide, x, 141.0, COL_W, 9.0, layer["em"], 6.25, MUTED, False, align=PP_ALIGN.RIGHT)


def draw_cards(slide, layer):
    x, c = layer["x"], layer["c"]
    for i, (title, desc, chip) in enumerate(layer["items"]):
        top = ITEM_TOP[i]
        shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, top, COL_W, ITEM_H, fill=WHITE, line=HAIR)
        shape(slide, MSO_SHAPE.RECTANGLE, x + 0.2, top + 4.0, 1.5, ITEM_H - 8.0, fill=c)
        box(slide, x + 9.0, top + 5.0, COL_W - 9.0 - CHIP_W - 4.0, 11.0, title, 8.25, INK, True)
        box(slide, x + 9.0, top + 23.0, COL_W - 9.0 - 4.0, 10.0, desc, 7.0, MUTED)
        box(slide, x + COL_W - CHIP_W - 6.0, top + 5.5, CHIP_W, 10.0, chip, 5.75, c, True,
            align=PP_ALIGN.RIGHT)


def draw_track_head(slide):
    box(slide, LEFT, TREE_HEAD_Y, 70.0, 9.0, "PURPOSE TRACKS", 5.75, BLUE, True, spacing=0.6)
    box(slide, LEFT + 66.0, TREE_HEAD_Y - 2.0, 200.0, 13.0, "목적별 테크트리 3종", 9.75, INK, True)
    box(slide, LEFT + 300.0, TREE_HEAD_Y + 1.0, W - 300.0, 9.0,
        "맡길 일을 고르면 붙일 것이 정해집니다 — 왼쪽부터 이 순서로", 6.75, MUTED, False,
        align=PP_ALIGN.RIGHT)


def draw_track(slide, y, trk):
    c = trk["c"]
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, LEFT, y, W, ROW_H, fill=WHITE, line=HAIR)
    shape(slide, MSO_SHAPE.RECTANGLE, LEFT + 0.2, y + 2.0, 1.5, ROW_H - 4.0, fill=c)
    badge(slide, LEFT + 6.5, y + (ROW_H - 12.5) / 2, 12.5, c, trk["no"])
    box(slide, LEFT + 24.0, y + 6.0, 118.0, 10.0, trk["goal"], 8.0, INK, True)
    box(slide, LEFT + 24.0, y + 17.5, 118.0, 9.0, trk["sub"], 6.25, MUTED)

    path_x = LEFT + 155.0
    path_w = W - 160.0            # 690
    node_w = (path_w - 3 * 6.0 - 6 * 2.5) / 4
    for i, (title, desc) in enumerate(trk["steps"]):
        nx = path_x + i * (node_w + 8.5)
        end = i == len(trk["steps"]) - 1
        shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, nx, y + 3.5, node_w, 24.5,
              fill=END_BG if end else ROW_BG, line=END_LINE if end else HAIR)
        box(slide, nx + 4.5, y + 6.5, node_w - 8.0, 9.0, title, 7.25,
            END_INK if end else INK, True)
        box(slide, nx + 4.5, y + 15.5, node_w - 8.0, 8.0, desc, 6.0, MUTED)
        if not end:
            box(slide, nx + node_w + 1.5, y + 12.0, 5.0, 8.0, "→", 6.0, "B9C3D3", False,
                align=PP_ALIGN.CENTER)


def draw_strip(slide):
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, LEFT, STRIP_Y, W, STRIP_H, fill=STRIP_BG,
          line=STRIP_LINE)
    shape(slide, MSO_SHAPE.RECTANGLE, LEFT + 0.2, STRIP_Y + 2.0, 1.5, STRIP_H - 4.0,
          fill=STRIP_INK)
    box(slide, LEFT + 12.0, STRIP_Y + 8.5, 48.0, 10.0, STRIP_LABEL, 6.5, STRIP_INK, True,
        spacing=0.3)
    box(slide, LEFT + 54.5, STRIP_Y + 7.0, W - 66.0, 12.0, STRIP_TEXT, 10.25, STRIP_TEXT_INK)


# ── 발표자 노트 동기화(31장 전체) ──────────────────────────────────────────
def deck_notes() -> list[tuple[int, bool, str, str, int]]:
    """덱에서 (장번호, 섹션표지여부, 제목, 노트, 권장분) 목록을 읽는다."""
    import html as _html
    import re
    src = (ROOT / "lecture_deck.html").read_text(encoding="utf-8")
    rec = re.search(r"const TK_REC=\[([0-9,\s]+)\]", src)
    mins = [int(x) for x in rec.group(1).split(",")] if rec else []
    out = []
    for i, chunk in enumerate(c for c in re.split(r'(?=<section[^>]*class="slide)', src)
                              if c.startswith("<section")):
        notes = re.search(r'data-notes="(.*?)"', chunk, re.S)
        title = (re.search(r"<h1[^>]*>(.*?)</h1>", chunk, re.S)
                 or re.search(r"<h2[^>]*>(.*?)</h2>", chunk, re.S))
        head = re.search(r'class="sect-foot">(.*?)</div>', chunk, re.S)
        spans = re.findall(r"<span>(.*?)</span>", head.group(1), re.S) if head else []
        clean = lambda t: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", _html.unescape(t))).strip()
        out.append((i + 1,
                    'class="slide sect' in chunk[:120] or " sect" in chunk[:80],
                    clean(title.group(1)) if title else "",
                    _html.unescape(notes.group(1)).strip() if notes else "",
                    mins[i] if i < len(mins) else 0))
    return out


def sync_notes(prs) -> int:
    rows = deck_notes()
    if len(rows) != len(prs.slides._sldIdLst):  # noqa: SLF001
        print(f"덱 {len(rows)}장 · PPTX {len(prs.slides._sldIdLst)}장 — 노트 동기화 건너뜀",  # noqa: SLF001
              file=sys.stderr)
        return 0
    n = 0
    for slide, (no, sect, title, notes, mins) in zip(prs.slides, rows):
        if sect:
            head = f"[장 {no:02d}/31 · 섹션 표지] {title}"
        else:
            head = f"[장 {no:02d}/31 · 권장 {mins}분] {title}" if mins else f"[장 {no:02d}/31] {title}"
        text = f"{head}\n\n{notes}" if notes else head
        tf = slide.notes_slide.notes_text_frame
        if tf.text != text:
            tf.text = text
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--path", default=str(PPTX))
    ap.add_argument("--notes", action="store_true", help="발표자 노트 31장을 덱과 동기화")
    a = ap.parse_args()
    path = Path(a.path)

    prs = Presentation(str(path))
    if len(prs.slides._sldIdLst) != 31:  # noqa: SLF001
        print(f"31장 덱이 아닙니다({len(prs.slides._sldIdLst)}장).", file=sys.stderr)  # noqa: SLF001
        return 2
    slide = prs.slides[S19]
    texts = [s.text_frame.text for s in slide.shapes if s.has_text_frame]
    fresh = any("목적별 테크트리 3종" in t for t in texts)
    if a.check:
        print(f"19장 · {'새 구성(테크트리 3종)' if fresh else '옛 구성'}")
        return 0 if fresh else 1
    if a.notes:
        n = sync_notes(prs)
        if a.dry_run:
            print(f"노트 동기화 대상 {n}장 (저장 안 함)")
            return 0
        prs.save(str(path))
        print(f"saved {path.name} · 발표자 노트 {n}장 갱신")
        return 0
    if fresh:
        print("이미 새 구성입니다 — 다시 그리지 않습니다.")
        return 0

    sh = slide.shapes
    # 부제 갱신(3) → 나머지 본문(5~84) 삭제 → 새로 그리기
    sh[3].text_frame.paragraphs[0].runs[0].text = SUB
    for i in range(84, 4, -1):
        el = sh[i]._element  # noqa: SLF001
        el.getparent().remove(el)

    for layer in LAYERS:
        draw_header(slide, layer["x"], layer)
        draw_cards(slide, layer)
    draw_track_head(slide)
    for y, trk in zip(ROW_Y, TRACKS):
        draw_track(slide, y, trk)
    draw_strip(slide)
    box(slide, LEFT, SRC_Y, W, 10.0, SOURCE, 6.25, SOFT)

    # 경계 검사 — 모든 도형이 55..905 · 0..540 안에 있는지
    bad = []
    for s in slide.shapes:
        try:
            l, t = s.left.pt, s.top.pt
            r, b = l + s.width.pt, t + s.height.pt
        except TypeError:
            continue
        if r - l >= 955 and b - t >= 535:      # 전면 먹 테두리(0,0,960,540)는 넘침이 아니다
            continue
        if l < LEFT - 0.5 or r > RIGHT + 0.5 or t < 0 or b > 540:
            bad.append((round(l, 1), round(t, 1), round(r, 1), round(b, 1),
                        (s.text_frame.text[:24] if s.has_text_frame else s.shape_type)))
    print(f"19장 도형 {len(slide.shapes)}개 · 경계 밖 {len(bad)}개")
    for row in bad[:10]:
        print("  ", row)
    if a.dry_run:
        return 0
    prs.save(str(path))
    print(f"saved {path.name} · 19장 재구성(테크트리 3종)")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
