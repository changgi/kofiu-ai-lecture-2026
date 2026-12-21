#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이티브 PPTX 11장을 「글로벌 5 vs 한국 6 — 카카오 하츠」 판으로 다시 그린다 (2026-12-18).

37장 체제의 PPTX(`assets/lecture/생성형AI_활용_역량_강화_전체강의안.pptx`)를 열어
**11장만** 네이티브 도형으로 새로 그리고 같은 자리에 끼워 넣는다.
`insert_compare_ppt_20261216.py` 가 만든 10장 짜리(글로벌 5 vs 한국 5)를 대신한다.

  · 왼쪽 GLOBAL 5 — 그대로(카드 5장)
  · 오른쪽 KOREA 6 — 피클·에이닷올·톡톡박사·이음큐브·버드 + **카카오 「하츠」**(12.29 시범 서비스)
    · 카드 6장이 들어가도록 카드 높이를 58 → 47.6pt 로 줄였다(아래 끝선은 같다)
  · 아래 띠 — 12.15 하루 사용자(DAU) 와이즈앱·리테일: 피클 약 150만 · 뮤즈 57.7만 · 클로드 듀엣 13.5만
  · 출처 4줄(각 사 보도 + 12-17 카카오 「하츠」 보도 + DAU)
  · 발표자 노트는 덱 data-notes(37장)로 다시 동기화한다.

    python3 tools/patch_s11_haats_ppt_20261218.py            # 적용
    python3 tools/patch_s11_haats_ppt_20261218.py --check    # 11장이 새 판인지 확인만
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
AT = 11

INK, SOFT, LINE = B.INK, B.SOFT, "E3E8EF"
BLUE, BLUE_D, BLUE_T, BLUE_T2 = "2563EB", "1D4ED8", "EFF6FF", "DBEAFE"
TEAL, TEAL_D, TEAL_T, TEAL_T2 = "0D9488", "0F766E", "F0FDFA", "CCFBF1"
BODY, MUTED = "334155", "64748B"

KICKER = "MODULE 02 · AGENTIC ASSISTANTS"
TITLE = "AI 에이전트 전쟁 — 글로벌 5 vs 한국 6"
SUB = "2026년 12월 17일 기준 — 열 개가 문을 열었고, 카카오 「하츠」가 29일 시범 서비스로 합류한다. 이제 승부는 기능이 아니라 승인과 기록이다"
STRIP_K = "12.15 하루 사용자"
STRIP = "피클 약 150만(이달 1일의 3배) · 뮤즈 57.7만 · 클로드 듀엣 13.5만 — 국내 6종 중 3종은 정부 ‘모두의 AI’ 무료"
SOURCE = [
    "출처 · 각 사 공식 발표·보도(2026.12.17 기준) — xAI(11.11) · OpenAI(12.3 플러스 개방·국내 8개 플랫폼) · Meta 한국 출시(12.10) · Anthropic(12.11, 150개국) · Google(12.14 발표·15일부터 무료) · SKT(12.14) · 카카오·KT(12.14–15) · NAVER(12.16) · 피클(10.14 베타) · 정부 ‘모두의 AI’(12.15)",
    "카카오 「하츠」 — 전자신문 2026-12-17(etnews.com/20261217000160) · 서울경제 2026-12-17 · 이데일리 2026-12-17 · 연합뉴스 2026-12-17: 이프카카오 26(10.13) 공개 · 명칭 변경 약관 12.29 적용 · 카카오 입장 “브랜드명 검토 중·CBT 일정 미정” · 별개 서비스 ‘톡톡박사’(12.15)",
    "향후 주문·선물·예약·송금 — 자체 모델 카나나-o 기반 · 메시지 전송·결제·송금은 이용자 최종 승인 · 별도 앱 없이 카톡 두 손가락으로 라이언 호출",
    "DAU — 와이즈앱·리테일 2026-12-15 국내 추정: 피클 1,504,543 · 뮤즈 576,829 · 클로드 듀엣 135,024 · 표기: 에이닷올 ‘A.ll’, 피클은 미국 법인(Pickle, Inc.)의 한국 우선 서비스 · 국내 제미나이 에이전트는 전화 대행·Google Pay 결제 제외",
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
    ("KA", "Kakao · 모두의 AI", "톡톡박사", "카톡 안에서", "전자증명서·KTX 예매 — 카카오 「하츠」와 별개 서비스", "12.15", "전 국민 무료"),
    ("KT", "KT · 모두의 AI", "이음큐브", "4개 접점", "지니TV·100번 전화·다음 포털·전용 앱에서 음성 대화", "12.15", "전 국민 무료"),
    ("N", "NAVER", "버드", "Bird", "쇼핑·예약·지도 자체 API — 결제는 최종 승인", "12.16", "무료·초대제"),
    ("H", "Kakao · 자체 모델 카나나-o", "하츠", "Hearts · 옛 카나나 스페이스", "두 손가락으로 라이언 호출 — 요약·답장·일정·검색, 주문·송금은 승인", "12.29", "시범 서비스"),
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


def build_s11(slide, notes_text: str):
    """기존 11장을 비우고 그 자리에 다시 그린다(파트 이름·순서를 그대로 둔다)."""
    B.clear_slide(slide)
    B.rect(slide, 0, 0, 960, 540, "FFFFFF")
    B._head(slide, KICKER, TITLE, SUB)

    col_w, gap = 412.0, 26.0
    cols = [
        (55.0, "GLOBAL 5", "한국에 들어온 빅테크", "2026.11–12", GLOBAL, 58.0, 4.0, BLUE, BLUE_D, BLUE_T, BLUE_T2),
        (55.0 + col_w + gap, "KOREA 6", "국내 채널에서 시작한 서비스", "2026.10–12", KOREA, 47.6, 4.0, TEAL, TEAL_D, TEAL_T, TEAL_T2),
    ]

    for x, label, desc, span, rows, card_h, card_gap, acc, acc_d, tint, tint2 in cols:
        runs(slide, x, 128, col_w - 66, 12,
             [(label, 9.5, acc_d, True, 0.9), ("   " + desc, 7.25, MUTED, False, 0)], line=1.2)
        B.textbox(slide, x + col_w - 66, 128, 66, 10, [(span, 6, "94A3B8", True, 0.35, 1.2)], align=PP_ALIGN.RIGHT)
        B.hairline(slide, x, 142, col_w, acc, 1.0)

        for i, (tile, co, name, alias, line, date, dsub) in enumerate(rows):
            y = 148.0 + i * (card_h + card_gap)
            B.rect(slide, x, y, col_w, card_h, "FFFFFF", "E2E8F0", radius=5.5, line_w=0.75)
            B.rect(slide, x, y + 7.0, 1.5, card_h - 14, acc)
            B.rect(slide, x + 11, y + (card_h - 30) / 2, 30, 30, tint, tint2, radius=6, line_w=0.75)
            B.textbox(slide, x + 11, y + (card_h - 30) / 2 + 6.5, 30, 16,
                      [(tile, 13 if len(tile) == 1 else 10.5, acc_d, True, -0.2, 1.1)], align=PP_ALIGN.CENTER)

            tx = x + 49
            if card_h >= 55:      # GLOBAL 5 — 원래 좌표
                B.textbox(slide, tx, y + 6.5, col_w - 120, 8, [(co, 6, "94A3B8", True, 0.58, 1.2)])
                runs(slide, tx, y + 14, col_w - 120, 20,
                     [(name, 13.5, INK, True, -0.47), ("  " + alias, 6.25, "94A3B8", True, 0)], line=1.05)
                B.textbox(slide, tx, y + 33, col_w - 116, 12, [(line, 8, BODY, False, 0, 1.25)])
                B.rect(slide, x + col_w - 62, y + 9, 0.5, card_h - 18, "E2E8F0")
                B.textbox(slide, x + col_w - 56, y + 13, 48, 15, [(date, 12, acc_d, True, -0.36, 1.05)], align=PP_ALIGN.RIGHT)
                B.textbox(slide, x + col_w - 56, y + 29, 48, 9, [(dsub, 6, MUTED, False, 0, 1.2)], align=PP_ALIGN.RIGHT)
            else:                 # KOREA 6 — 카드가 낮아진 만큼 안쪽 여백을 줄인다
                B.textbox(slide, tx, y + 3.6, col_w - 120, 8, [(co, 5.8, "94A3B8", True, 0.5, 1.15)])
                runs(slide, tx, y + 10.4, col_w - 120, 17,
                     [(name, 12.8, INK, True, -0.45), ("  " + alias, 6.0, "94A3B8", True, 0)], line=1.05)
                B.textbox(slide, tx, y + 25.8, col_w - 112, 12, [(line, 7.5, BODY, False, 0, 1.2)])
                B.rect(slide, x + col_w - 62, y + 7.5, 0.5, card_h - 15, "E2E8F0")
                B.textbox(slide, x + col_w - 56, y + 8.5, 48, 14, [(date, 11.5, acc_d, True, -0.36, 1.05)], align=PP_ALIGN.RIGHT)
                B.textbox(slide, x + col_w - 56, y + 24.0, 48, 9, [(dsub, 5.8, MUTED, False, 0, 1.15)], align=PP_ALIGN.RIGHT)

    # 핵심 띠 — 카드 6장이 늘어난 만큼 4pt 올려 출처 4줄 자리를 만든다
    B.rect(slide, 55, 456.5, 850, 26, "F8FAFC", LINE, radius=5, line_w=0.5)
    B.textbox(slide, 66, 462.5, 86, 12, [(STRIP_K, 7.5, TEAL_D, True, 0.2, 1.2)])
    B.textbox(slide, 154, 461, 745, 18, [(STRIP, 9.2, BODY, False, 0, 1.25)])

    # 출처 — 보도·DAU가 늘어 한 문단으로 흐르게 두고 5.0pt(꼬리말 앞에서 끝난다)
    B.textbox(slide, 55, 483.5, 850, 18, [(" ".join(SOURCE), 5.0, "94A3B8", False, 0, 1.15)])

    page_furniture(slide, AT)
    B.add_ink_frame(slide)
    B.set_notes(slide, notes_text)
    return slide


def is_new_slide(slide) -> bool:
    txt = " ".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame)
    return (TITLE in txt and "KOREA 6" in txt and "하츠" in txt and "12.15 하루 사용자" in txt)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    prs = Presentation(str(PPTX))
    ids = prs.slides._sldIdLst  # noqa: SLF001
    if len(ids) != TOTAL:
        print(f"PPTX가 {TOTAL}장이어야 합니다(현재 {len(ids)}장).", file=sys.stderr)
        return 2
    if AT - 1 >= len(prs.slides):
        print("11장을 찾지 못했습니다.", file=sys.stderr)
        return 3
    if a.check:
        ok = is_new_slide(prs.slides[AT - 1])
        print(f"slides {len(ids)} · 11장 {'새 판(글로벌 5 vs 한국 6 · 하츠)' if ok else '아직 옛 판'}")
        return 0 if ok else 1

    cur = prs.slides[AT - 1]
    cur_txt = " ".join(sh.text_frame.text for sh in cur.shapes if sh.has_text_frame)
    if "AI 에이전트 전쟁" not in cur_txt:
        print("11장이 「AI 에이전트 전쟁」 장이 아닙니다 — 중단합니다.", file=sys.stderr)
        return 3

    notes, rec, titles = deck_notes(), deck_rec(), deck_titles()
    if not (len(notes) == len(rec) == len(titles) == TOTAL):
        print(f"덱 데이터가 {len(notes)}·{len(rec)}·{len(titles)} — 모두 {TOTAL}이어야 합니다.", file=sys.stderr)
        return 4

    # 11장을 그 자리에서 비우고 다시 그린다 — 장 순서·파트 이름(slide11.xml)을 유지한다
    build_s11(prs.slides[AT - 1], note_text(AT, notes, rec, titles))

    for n in range(1, TOTAL + 1):
        B.set_notes(prs.slides[n - 1], note_text(n, notes, rec, titles))
    for n, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if sh.has_text_frame and re.fullmatch(r"\d\d / \d\d", sh.text_frame.text.strip()):
                sh.text_frame.paragraphs[0].runs[0].text = f"{n:02d} / {TOTAL}"

    prs.save(str(PPTX))
    print(f"{PPTX.name} · {len(ids)}장 · 11장 새 판({'OK' if is_new_slide(prs.slides[AT - 1]) else '확인 필요'}) · {PPTX.stat().st_size / 1048576:.1f}MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
