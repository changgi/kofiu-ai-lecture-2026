#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이티브 PPTX 35장 — 「온프레미스 Mac Studio — 1대에서 팀까지」(9장) 한 장 삽입.

이미 34장으로 완성된 PPTX(assets/lecture/생성형AI_활용_역량_강화_전체강의안.pptx)를 열어
**한 장만** 네이티브 도형·표로 새로 그리고 8장 다음 자리에 끼워 넣는다.
`build_lecture_pptx.py` 의 도우미(textbox·rect·hairline·_head·add_ink_frame·set_notes)를 그대로 쓴다.

    python3 tools/insert_s09_ppt_20261217.py            # 34장 → 35장
    python3 tools/insert_s09_ppt_20261217.py --check    # 35장인지 확인만

· 쪽번호는 위치 기준으로 `/35` 로 다시 매기고, 발표자 노트는 덱 data-notes(35개)로 동기화한다.
· 좌표는 덱(.p09m)의 판을 960×540pt 로 옮긴 것 — 위 3칸(1대·병목·N대) + 아래 비교표(구독형 vs 로컬+ANA).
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
TOTAL = 35
AT = 9
OLD_TOTAL = 34

INK, SOFT, LINE = B.INK, B.SOFT, "E2E8F0"
BLUE, BLUE_D, BLUE_T, BLUE_T2 = "2563EB", "1D4ED8", "EFF6FF", "DBEAFE"
AMBER, AMBER_T, AMBER_T2 = "B45309", "FFFBEB", "FDE68A"
TEAL, TEAL_D, TEAL_T, TEAL_T2 = "0D9488", "0F766E", "F0FDFA", "CCFBF1"
BODY, MUTED, SLATE = "334155", "64748B", "475569"

KICKER = "MODULE 02 · ON-PREMISE LOCAL LLM"
TITLE = "온프레미스 Mac Studio — 1대에서 팀까지"
SUB = "현업 512GB 워크스테이션 실험 사례 — 모델을 두 층으로 나눠 쓰고, 수요가 늘면 N대를 연결한다. 구독형과는 역할을 나눈다"

COLS = [
    ("1대 · 개인과 소규모 팀", "사서 바로 쓰는 구성", "512GB", BLUE, BLUE_D, BLUE_T, BLUE_T2, [
        ("01", "통합 메모리", "512GB · 1.2TB/s", "GPU 메모리를 따로 사지 않는다 — 500GB급 모델까지 한 대에서 실험"),
        ("02", "oMLX 추론 서버", "로컬 API", "OpenAI 호환 주소로 열면 사내 도구가 그대로 붙는다"),
        ("03", "Claude Code · OpenCode", "같은 모델 비교", "두 코딩 에이전트를 같은 모델에 붙여 도구와 모델의 기여를 갈라 본다"),
        ("04", "두 층 운용", "경량 상시 + 대형", "55GB급 경량은 늘 올려 두고, 대형은 SSD 오프로딩 — 최상위 상용 모델과는 격차"),
    ]),
    ("4명 동시 · 병목", "용량이 아니라 경합", "큐 관측", AMBER, AMBER, AMBER_T, AMBER_T2, [
        ("01", "메모리 대역폭", "나눠 쓴다", "512GB가 남아도 여러 세션이 같은 대역폭을 나눠 쓰면 느려진다"),
        ("02", "KV Cache", "세션마다 증가", "대화가 길수록 캐시가 메모리를 잠식 — 4명 × 서브에이전트 여러 개면 더 빠르다"),
        ("03", "Continuous Batching", "처리량 ↔ 대기", "묶어서 처리량을 올리는 대신 첫 응답은 늦어진다"),
        ("04", "프롬프트 · 큐 관측", "누가 무엇을", "DB 느려질 때 누가 어떤 쿼리를 돌리는지 찾던 일 — 이제는 프롬프트와 큐"),
    ]),
    ("N대 연결 · 기관", "점진 증설", "TB5 RDMA", TEAL, TEAL_D, TEAL_T, TEAL_T2, [
        ("01", "연결 방식", "macOS 26.2+ RDMA", "썬더볼트5로 직접 잇는다 — MLX 분산(jaccl)·exo가 한 모델로 묶는다"),
        ("02", "메모리 풀", "512GB × N", "한 대에 안 들어가는 초대형 모델을 나눠 상주 — SSD 오프로딩 없이 돌린 사례"),
        ("03", "노드 분산", "부서 · 팀별", "사람을 노드로 나누면 대역폭·KV Cache 경합이 줄고, 한 대가 멈춰도 선다"),
        ("04", "점진 증설", "1대 → N대", "전산실·냉각·수억 원 일시 투자 대신 검증한 만큼만 늘린다"),
    ]),
]

TABLE_HEAD = ("비교 축", "구독형 · API (상용 클라우드)", "Mac Studio 로컬 + ANA")
TABLE = [
    ("비용 구조",
     "초기 0원 — 인원·서브에이전트가 늘면 월 구독·토큰비가 계속 는다",
     "초기 장비비(3,800만 원대) — 추가 토큰비 0원, 전기·운영만"),
    ("망분리 · 보안",
     "외부 API로 전송 — 개인정보·내부문서는 반출 제한이 먼저 걸린다",
     "외부 전송 0바이트 — ANA 스탠드얼론(KoFIU 하네스·R1~R13·0B 마스킹)이 이미 오프라인, oMLX를 사내 추론 백엔드로"),
    ("성능 · 운영",
     "프론티어 모델 즉시 · 운영 부담 0 — 모델·요금·정책이 바뀌면 그대로 따라간다",
     "1대→N대 점진 증설 · 대역폭·KV Cache 모니터링 필요 · 최상위 모델과 격차"),
]
TABLE_SUM = ("결론",
             "대체가 아니라 분업 — “월 토큰 얼마 아꼈나”가 아니라 “과제 1건 총비용(장비 감가 + 담당자 시간)”. "
             "망분리·반복 업무는 로컬(Mac Studio + ANA), 고난도 아키텍처·검증은 구독형/API. 보안이 우선인 기관은 N대 클러스터로 내재화")
SOURCE = [
    "출처 · 현업 512GB 워크스테이션 실험 사례(2026-12, 공유 글) · Apple TN3205 「RDMA over Thunderbolt」(macOS 26.2) · MLX distributed(jaccl)·exo(RDMA over Thunderbolt 5)",
    "· Apple ML Research 「Local and Distributed Large LLM Inference with MLX and RDMA on Mac Studio」(2026-10-15) · ANA 스탠드얼론(kofiu-harness 패키지) · 표기: 금액·모델 규모는 사례·공개 자료 기준",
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


def build_s09(prs, notes_text: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])   # Blank
    B.rect(slide, 0, 0, 960, 540, getattr(B, "BODY_BG", "FFFFFF"))
    B._head(slide, KICKER, TITLE, SUB)

    # ── 위: 3칸 × 4행 ───────────────────────────────────────────────────
    cw, gap = 276.0, 11.0
    top, ch, cgap = 130.0, 50.0, 4.0
    for ci, (head, headsub, headtag, color, dark, tint, tint2, rows) in enumerate(COLS):
        x = 55 + (cw + gap) * ci
        runs(slide, x, top - 14, cw - 60, 10,
             [(head, 9.5, dark, True, 0.5), ("   " + headsub, 7, MUTED, False, 0)], line=1.15)
        B.textbox(slide, x + cw - 58, top - 14, 58, 9, [(headtag, 6, "94A3B8", True, 0.35, 1.2)],
                  align=PP_ALIGN.RIGHT)
        B.hairline(slide, x, top - 2, cw, color, 1.0)
        y = top + 4
        for num, title, code, desc in rows:
            B.rect(slide, x, y, cw, ch, "FFFFFF", LINE, radius=5, line_w=0.75)
            B.rect(slide, x, y + 8, 1.5, ch - 16, color)
            B.rect(slide, x + 9, y + 14, 15, 15, tint, tint2, radius=4, line_w=0.6)
            B.textbox(slide, x + 9, y + 18, 15, 9, [(num, 6, dark, True, 0, 1.05)], align=PP_ALIGN.CENTER)
            runs(slide, x + 30, y + 7, cw - 38, 20,
                 [(title, 9.5, INK, True, -0.3), ("   " + code, 6, dark, True, 0)], line=1.05)
            B.textbox(slide, x + 30, y + 23, cw - 38, 28, [(desc, 6.9, SLATE, False, 0, 1.3)])
            y += ch + cgap

    # ── 아래: 비교표 ────────────────────────────────────────────────────
    ty = 352.0
    rows_n = 1 + len(TABLE) + 1
    tbl_h = 18 + 22 + 26 + 22 + 30
    shape = slide.shapes.add_table(rows_n, 3, Pt(55), Pt(ty), Pt(850), Pt(tbl_h))
    tbl = shape.table
    tbl.first_row = True
    for i, w in enumerate((96, 377, 377)):
        tbl.columns[i].width = Pt(w)
    tbl.rows[0].height = Pt(18)
    for i, hh in zip(range(1, len(TABLE) + 1), (22, 26, 22)):
        tbl.rows[i].height = Pt(hh)
    tbl.rows[len(TABLE) + 1].height = Pt(30)

    def style(cell, text, *, size, color, bold, fill, border=LINE, align=PP_ALIGN.LEFT):
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor.from_string(fill)
        cell.margin_left = Pt(7)
        cell.margin_right = Pt(6)
        cell.margin_top = Pt(2)
        cell.margin_bottom = Pt(2)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        p.line_spacing = 1.15
        r = p.add_run()
        r.text = text
        f = r.font
        f.size = Pt(size)
        f.bold = bold
        f.color.rgb = RGBColor.from_string(color)
        f.name = B.FONT
        rPr = r._r.get_or_add_rPr()
        etree.SubElement(rPr, "{http://schemas.openxmlformats.org/drawingml/2006/main}ea").set("typeface", B.FONT_EA)

    for j, txt in enumerate(TABLE_HEAD):
        style(tbl.cell(0, j), txt, size=8.5, color=("5EEAD4" if j == 2 else ("94A3B8" if j == 0 else "FFFFFF")),
              bold=True, fill="0B1020")
    for i, (axis, left, right) in enumerate(TABLE, start=1):
        mid = (i == len(TABLE) // 2 + 1)   # 망분리·보안 줄은 두 줄이라 조금 높다
        style(tbl.cell(i, 0), axis, size=8, color=INK, bold=True, fill="F1F5F9")
        style(tbl.cell(i, 1), left, size=7.4 if mid else 7.7, color=BODY, bold=False, fill="FFFFFF")
        style(tbl.cell(i, 2), right, size=7.4 if mid else 7.7, color=BODY, bold=False, fill="FCFEFE")
    sr = len(TABLE) + 1
    style(tbl.cell(sr, 0), TABLE_SUM[0], size=8, color=BLUE_D, bold=True, fill="EFF6FF")
    style(tbl.cell(sr, 1), TABLE_SUM[1], size=7.9, color="1E3A8A", bold=False, fill="F8FBFF")
    tbl.cell(sr, 1).merge(tbl.cell(sr, 2))

    # 출처 3줄
    B.textbox(slide, 55, 474, 850, 22, [(s, 5.4, "94A3B8", False, 0, 1.35) for s in SOURCE])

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
    build_s09(prs, note_text(AT, notes, rec, titles))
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
    prs.core_properties.subject = f"금융정보분석원(FIU) 전직원 특강 · {TOTAL}장(다크 섹션 표지 5 + 화이트 본문 30)"
    prs.core_properties.keywords = f"FIU, 생성형 AI, 기록관리, 강의안, {TOTAL}장, Mac Studio, oMLX, ANA, RDMA"
    prs.save(str(PPTX))
    print(f"{PPTX.name} · {n}장 · {PPTX.stat().st_size / 1048576:.1f}MB · 장표 밖 도형 {len(bad)}")
    for b in bad:
        print("  !", b)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
