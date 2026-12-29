#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이티브 PPTX 33장 — 「AI 에이전트 전쟁 — 글로벌 5 vs 한국 5」 한 장 삽입(10장).

이미 32장으로 완성된 PPTX(assets/lecture/생성형AI_활용_역량_강화_전체강의안.pptx)를 열어
**한 장만** 네이티브 도형으로 새로 그리고 09장 다음 자리에 끼워 넣는다.
`build_lecture_pptx.py` 의 도우미(textbox·rect·hairline·_head·add_ink_frame)를 그대로 쓴다.

    python3 tools/insert_compare_ppt_20261216.py            # 32장 → 33장
    python3 tools/insert_compare_ppt_20261216.py --check    # 33장인지 확인만

· 쪽번호는 위치 기준으로 `/33` 으로 다시 매기고, 발표자 노트는 덱 data-notes(33개)로 동기화한다.
· 카드 좌표는 덱(.p10)의 판을 960×540pt 로 옮긴 것 — 2열 × 카드 5장, 로열 블루/에메랄드 틸.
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
TOTAL = 33
AT = 10            # 새 장 쪽번호
OLD_TOTAL = 32

INK, SOFT, LINE = B.INK, B.SOFT, "E3E8EF"
BLUE, BLUE_D, BLUE_T, BLUE_T2 = "2563EB", "1D4ED8", "EFF6FF", "DBEAFE"
TEAL, TEAL_D, TEAL_T, TEAL_T2 = "0D9488", "0F766E", "F0FDFA", "CCFBF1"
BODY, MUTED = "334155", "64748B"

KICKER = "MODULE 02 · AGENTIC ASSISTANTS"
TITLE = "AI 에이전트 전쟁 — 글로벌 5 vs 한국 5"
SUB = "2026년 12월, 한국 출시 기준 — 같은 두 달에 열 개가 문을 열었다. 이제 승부는 기능이 아니라 승인과 기록이다"
STRIP_K = "핵심"
STRIP = "국내 5종 중 3종은 정부 ‘모두의 AI’로 전 국민 무료 — 도입 판단은 기능 수가 아니라 승인·기록 통제에서 갈린다"
SOURCE = [
    "출처 · 각 사 공식 발표·보도(2026.12.16 기준) — xAI grok.com/news/grok-bot-1-0(11.11) · OpenAI 보도(12.3 플러스 개방·국내 8개 플랫폼) · Meta 한국 출시(12.10) ·",
    "Anthropic(12.11, 한국 포함 150개국) · Google blog.google(12.14 발표·15일부터 순차 무료) · SKT 뉴스룸(12.14) · 카카오·KT(12.14–15) · NAVER(12.16) · 피클(10.14 국내 초대제 베타)",
    "· 정부 ‘모두의 AI’ 15일 10시 개시 · 표기: 에이닷올은 ‘A.ll’, 피클은 미국 법인(Pickle, Inc.)의 한국 우선 서비스 · 국내 제미나이 에이전트는 전화 대행·Google Pay 결제 제외",
]

GLOBAL = [
    ("X", "xAI · SpaceXSI", "Grok Bot", "그록봇", "상시 클라우드 컴퓨터에서 앱·웹에 로그인해 끝까지 처리", "11.11", "정식 1.0"),
    ("O", "OpenAI", "Dots", "닷츠", "ChatGPT 안 전용 컴퓨터 — 국내 8개 플랫폼 장바구니까지", "12.03", "플러스 개방"),
    ("M", "Meta", "Muse", "뮤즈", "자체 가상 PC로 예약·구매 — 인스타·왓츠앱 DM까지", "12.10", "국내 무료"),
    ("A", "Anthropic", "Claude Duet", "클로드 듀엣", "밤사이 메일·일정을 읽고 아침 브리핑과 보고서 초안", "12.11", "150개국"),
    ("G", "Google", "Gemini Agent", "제미나이 에이전트", "Gmail·캘린더 연결만으로 아침 브리핑·예약까지", "12.15", "국내 무료"),
]
KOREA = [
    ("P", "Pickle, Inc. · 미국 법인", "피클", "Pickle", "전화 대행·예약·주문 — 회사 번호로 대신 건다", "10.14", "국내 베타"),
    ("S", "SKT · 모두의 AI", "에이닷올", "A.ll", "1532-1000 전화·문자로 — 내 번호로 대신 걸기", "12.15", "전 국민 무료"),
    ("KA", "Kakao · 모두의 AI", "톡톡박사", "카톡 안에서", "KTX 예매·전자증명서·한글 문서 편집까지", "12.15", "전 국민 무료"),
    ("KT", "KT · 모두의 AI", "이음큐브", "4개 접점", "지니TV·100번 전화·다음 포털·전용 앱에서 음성 대화", "12.15", "전 국민 무료"),
    ("N", "NAVER", "버드", "Bird", "쇼핑·예약·지도 자체 API — 결제는 최종 승인", "12.16", "무료·초대제"),
]


# ── 덱 읽기 ────────────────────────────────────────────────────────────────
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
        m = re.search(r"<h1[^>]*>(.*?)</h1>", c, re.S) or re.search(r'<h2[^>]*class="slide-h[^"]*"[^>]*>(.*?)</h2>', c, re.S)
        out.append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(m.group(1)))).strip() if m else "")
    return out


def note_text(n: int, notes, rec, titles) -> str:
    mins = rec[n - 1] if 0 < n <= len(rec) else 0
    head = f"[장 {n:02d}/{TOTAL} · 권장 {mins}분] " if mins else f"[장 {n:02d}/{TOTAL}] "
    body = notes[n - 1] if 0 < n <= len(notes) else ""
    title = titles[n - 1] if 0 < n <= len(titles) else ""
    return (head + title + ("\n\n" + body if body else "")).strip()


# ── 그리기 도우미 ───────────────────────────────────────────────────────────
def runs(slide, left, top, width, height, parts, *, align=PP_ALIGN.LEFT, line=1.1):
    """한 문단에 여러 런 — 이름(bold 13.5) + 영문·한글 별칭(6.25)을 한 줄에."""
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


def build_s10(prs, notes_text: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])   # Blank
    B.rect(slide, 0, 0, 960, 540, B.BODY_BG if hasattr(B, "BODY_BG") else "FFFFFF")
    B._head(slide, KICKER, TITLE, SUB)

    col_w, gap = 412.0, 26.0
    cols = [(55.0, "GLOBAL 5", "한국에 들어온 빅테크", "2026.11–12", GLOBAL, BLUE, BLUE_D, BLUE_T, BLUE_T2),
            (55.0 + col_w + gap, "KOREA 5", "국내 채널에서 시작한 서비스", "2026.10–12", KOREA, TEAL, TEAL_D, TEAL_T, TEAL_T2)]

    card_top, card_h, card_gap = 148.0, 58.0, 4.0
    for x, label, desc, span, rows, acc, acc_d, tint, tint2 in cols:
        # 열 머리 — 라벨 + 설명 + 기간, 아래 2px 헤어라인(로열 블루 / 에메랄드 틸)
        runs(slide, x, 128, col_w - 66, 12,
             [(label, 9.5, acc_d, True, 0.9), ("   " + desc, 7.25, MUTED, False, 0)], line=1.2)
        B.textbox(slide, x + col_w - 66, 128, 66, 10, [(span, 6, "94A3B8", True, 0.35, 1.2)], align=PP_ALIGN.RIGHT)
        B.hairline(slide, x, 142, col_w, acc, 1.0)

        for i, (tile, co, name, alias, line, date, dsub) in enumerate(rows):
            y = card_top + i * (card_h + card_gap)
            B.rect(slide, x, y, col_w, card_h, "FFFFFF", "E2E8F0", radius=5.5, line_w=0.75)
            B.rect(slide, x, y + 7.5, 1.5, card_h - 15, acc)
            B.rect(slide, x + 11, y + 14, 30, 30, tint, tint2, radius=6, line_w=0.75)
            B.textbox(slide, x + 11, y + 21, 30, 16, [(tile, 13 if len(tile) == 1 else 10.5, acc_d, True, -0.2, 1.1)],
                      align=PP_ALIGN.CENTER)

            tx = x + 49
            B.textbox(slide, tx, y + 6.5, col_w - 120, 8, [(co, 6, "94A3B8", True, 0.58, 1.2)])
            runs(slide, tx, y + 14, col_w - 120, 20,
                 [(name, 13.5, INK, True, -0.47), ("  " + alias, 6.25, "94A3B8", True, 0)], line=1.05)
            B.textbox(slide, tx, y + 33, col_w - 116, 12, [(line, 8, BODY, False, 0, 1.25)])

            # 날짜 — 왼쪽 세로 헤어라인 + 오른쪽 정렬
            B.rect(slide, x + col_w - 62, y + 9, 0.5, card_h - 18, "E2E8F0")
            B.textbox(slide, x + col_w - 56, y + 13, 48, 15, [(date, 12, acc_d, True, -0.36, 1.05)], align=PP_ALIGN.RIGHT)
            B.textbox(slide, x + col_w - 56, y + 29, 48, 9, [(dsub, 6, MUTED, False, 0, 1.2)], align=PP_ALIGN.RIGHT)

    # 핵심 띠
    B.rect(slide, 55, 462, 850, 26, "F8FAFC", LINE, radius=5, line_w=0.5)
    B.textbox(slide, 66, 468, 30, 12, [(STRIP_K, 7.5, TEAL_D, True, 0.3, 1.2)])
    B.textbox(slide, 98, 466.5, 800, 18, [(STRIP, 9.5, BODY, False, 0, 1.25)])

    # 출처 3줄
    B.textbox(slide, 55, 490, 850, 18, [(s, 6, "94A3B8", False, 0, 1.35) for s in SOURCE])

    page_furniture(slide, AT)
    B.add_ink_frame(slide)
    B.set_notes(slide, notes_text)
    return slide


def patch_s09_muse(prs):
    """09장 8종 표 — 뮤즈 벤더 줄에 12.10 한국 정식 출시를 함께 적어 새 10장과 맞춘다."""
    for sh in prs.slides[8].shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() == "META · 2026.09":
            sh.text_frame.paragraphs[0].runs[0].text = "META · 09월 · 12.10 한국"
            return True
    return False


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
    build_s10(prs, note_text(AT, notes, rec, titles))
    new_id = list(ids)[-1]
    desired = old[: AT - 1] + [new_id] + old[AT - 1:]
    assert len(desired) == TOTAL, len(desired)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    for e in list(ids):
        ids.remove(e)
    for e in desired:
        ids.append(e)

    for n in range(1, TOTAL + 1):
        B.set_notes(prs.slides[n - 1], note_text(n, notes, rec, titles))
    if not patch_s09_muse(prs):
        print("경고: 09장 뮤즈 벤더 줄을 찾지 못했습니다.", file=sys.stderr)
    n = renumber(prs)

    prs.core_properties.subject = f"금융정보분석원(FIU) 전직원 특강 · {TOTAL}장(다크 섹션 표지 5 + 화이트 본문 28)"
    prs.core_properties.keywords = f"FIU, 생성형 AI, 기록관리, 강의안, {TOTAL}장"
    prs.save(str(PPTX))
    print(f"{PPTX.name} · {n}장 · {PPTX.stat().st_size / 1048576:.1f}MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
