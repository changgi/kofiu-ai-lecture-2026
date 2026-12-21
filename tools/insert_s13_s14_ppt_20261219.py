#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이티브 PPTX 39장 — 13장 「개인 AI 워크벤치 — 도구를 조합하는 법」 · 14장 「다음 물결 — 화면 밖으로 나온 피지컬 AI」 두 장 삽입.

이미 37장으로 완성된 PPTX(assets/lecture/생성형AI_활용_역량_강화_전체강의안.pptx)를 열어
**두 장만** 네이티브 도형·텍스트로 새로 그리고 12장(포피 v1.0) 다음 자리에 끼워 넣는다.
`build_lecture_pptx.py` 의 도우미(rect·hairline·textbox·_head·add_ink_frame·set_notes)를 그대로 쓴다.

    python3 tools/insert_s13_s14_ppt_20261219.py            # 37장 → 39장
    python3 tools/insert_s13_s14_ppt_20261219.py --check    # 39장인지 확인만

· 쪽번호는 위치 기준으로 `/39` 로 다시 매기고, 발표자 노트는 덱 data-notes(39개)로 동기화한다.
· 좌표는 덱(.p13·.p14)의 판을 960×540pt 로 옮긴 것 — 1920px = 960pt.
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
TOTAL = 39
OLD_TOTAL = 37
AT = 13

INK, SOFT, LINE = B.INK, B.SOFT, "E2E8F0"
BLUE, BLUE_D, BLUE_T, BLUE_T2 = "2563EB", "1D4ED8", "EFF6FF", "DBEAFE"
TEAL, TEAL_D, TEAL_T, TEAL_T2 = "0D9488", "0F766E", "F0FDFA", "CCFBF1"
VIOLET, VIOLET_T = "6D28D9", "F5F3FF"
AMBER, AMBER_D, AMBER_T = "B45309", "7C2D12", "FFF7ED"
BODY, MUTED, SLATE = "334155", "64748B", "475569"

BREATH_LINE = ("[발화 호흡] 세로로 눌러 끊어 읽기 — / 짧은 여백(0.3초) · // 한 호흡(0.7초) · 핵심 어절은 눌러 또박또박 · 문장 끝은 내리고")

# ── 13장 개인 AI 워크벤치 ────────────────────────────────────────────────────
K13 = "MODULE 02 · PERSONAL AI WORKBENCH"
T13 = "개인 AI 워크벤치 — 도구를 조합하는 법"
S13 = "현업의 실제 세팅 — 비서 · 오케스트레이션 · 에이전트 브라우저 · 구독과 로컬을 층으로 쌓으면 내 업무용 AI 팀이 된다"
L13 = [
    ("01", "AI 비서 — 상시 조율", "메신저로 말 거는 앞문", BLUE_D,
     "헤르메스 · 피클 · 뮤즈 · 닷츠", "24시간 깨어 있어 말을 받아 일을 나눠 맡긴다 — 도구 창을 여러 개 띄우지 않는다"),
    ("02", "오케스트레이션 — 멀티 모델 묶기", "한 판에서 지휘", AMBER,
     "Orca · Paseo · Tailscale", "Orca에 Claude · GPT · Antigravity를 모두 연동 — 큰 작업은 Claude가 지휘. 가볍게 Paseo, 밖에서 붙을 땐 Tailscale"),
    ("03", "에이전트 브라우저", "내 로그인 그대로", VIOLET,
     "Aside Browser · ego lite", "내가 로그인해 둔 웹을 에이전트가 그대로 쓴다 — 결제·발송 같은 되돌릴 수 없는 일은 사람 승인"),
    ("04", "구독 + 로컬 LLM 하이브리드", "비용과 망분리를 둘 다", TEAL,
     "Claude · GPT · Antigravity · Suno · 힉스필드 · Typecast · Ollama · ComfyUI · Wan · QWEN · Fish Audio",
     "정액 구독은 늘 쓰는 범용·제작에, 민감한 자료와 반복 생성은 로컬로 — 같은 업무를 두 길로 나눠 쓴다"),
]
C13 = [
    ("① 앞문은 비서 하나", "“대화 창을 하나만 연다”", "피클·뮤즈·헤르메스 같은 비서에게 말을 걸면 알아서 알맞은 도구로 넘긴다 — 사람은 문 하나만 기억하면 된다"),
    ("② 판은 오케스트레이터 하나", "모델은 갈아 끼우고, 표는 남긴다", "Orca에 여러 모델을 꽂아 두고 작업마다 고른다 — “어디에 무엇을 맡기나”의 표가 도구보다 오래간다"),
    ("③ 갈아타도 남는 것", "스킬 · 하네스 · 메모리 표준", "앱 위에 세운 기능은 앱과 함께 사라진다 — 어디로 옮겨도 그대로 쓰는 자산이 진짜 실력이다"),
]
B13_B = "이 세팅의 유통기한도 한 달이 안 간다"
B13_P = ("특정 앱에 묶이지 않고 언제든 갈아탈 수 있게 — 스킬 · 하네스 · 메모리 표준을 잡아 두는 것이 진짜 경쟁력이다. "
         "도구는 바뀌고, 표준은 남는다")
SRC13 = ("출처 · 2026-12-19 공유된 현업자(공대 출신 경영학 교수) 세팅 메모 · paseo.sh(Paseo, Apache-2.0) · aside.com(Aside) · "
         "ego lite(Citro Labs) · github.com/NousResearch/hermes-agent · github.com/stablyai/orca · tailscale.com · "
         "도구 버전·요금은 수시로 바뀌므로 설치 전 최신 값 확인")

# ── 14장 피지컬 AI ──────────────────────────────────────────────────────────
K14 = "MODULE 02 · PHYSICAL AI"
T14 = "다음 물결 — 화면 밖으로 나온 피지컬 AI"
S14 = "챗봇이 화면 속에 머문 시대가 지났다 — 일상과 현장에서 몸을 가진 AI가 사람을 만난다"
L14 = [
    ("01", "용산전자상가 · AI 바둑 로봇", "2026. 12. 포착", BLUE,
     "AI와 바둑을 두면 커피가 무료 — 어르신이 직접 한 판 두고 “이긴 것 같다”고 수군수군. 로봇이 손과 눈으로 바둑을 둔다"),
    ("02", "서울 디지털동행플라자 · 로봇 도슨트", "2023 ~ 2026 · 5곳", TEAL,
     "로봇 바둑 · 로봇 커피 · 로봇 도슨트가 어르신을 맞는다 — 은평·영등포에서 강동·도봉·동대문까지 다섯 센터"),
    ("03", "CES 2027 · 휴머노이드", "2027. 1. 6 ~ 9", AMBER_D,
     "삼성 · LG · 위로보틱스가 공장을 겨냥한다 — 손끝 50gf를 느끼고 2m 선반까지 손이 닿는다. 시연이 아니라 현장 투입"),
]
ST14 = [
    ("01 · 본다 — 센서", "카메라 · 라이다 · 촉각", "종이 위 글자가 아니라 진짜 사물을 본다 — 현장의 빛·거리·힘을 읽는다"),
    ("02 · 판단한다 — VLA", "시각-언어-행동 모델", "Gemini Robotics · NVIDIA GR00T가 언어를 움직임으로 바꾼다 — 먼저 생각하고 움직인다"),
    ("03 · 움직인다 — 몸", "손 · 팔 · 바퀴 · 관절", "실제로 물건을 옮긴다 — 화면 속 답과 달리 되돌릴 수 없다"),
]
WHY_K = "WHY NOW"
WHY_B = "챗봇 → 에이전트 → 피지컬 AI"
WHY_P = "화면 안에서 답하던 AI가 도구를 쓰고, 이제 몸을 얻어 현장으로 나온다 — 서울대도 12-16 휴머노이드 AI 로봇 센터를 열었다"
B14_K = "FIU · 공직의 눈높이"
B14_B = "로봇 도입이 아니라, 읽고 · 멈추고 · 남기는 것부터"
B14_P = "① 현장의 사진 · 문서 · 영상부터 읽히는 AI ② 되돌릴 수 없는 동작은 승인 경계 ③ 무엇을 했는지 기록으로 남기는 일(R1~R13)이 다음 시대의 연료다"
SRC14 = ("출처 · Threads @jinhongsindang(2026-12-19 · threads.com/@jinhongsindang/post/DhHGwd_iXjd) · 연합뉴스(2026-03-22) · "
         "서울Pn(2026-03-12) · 중앙일보(2026-12-06) · 이데일리(2026-12-14) · 서울대 공대(2026-12-17) · "
         "Google DeepMind 「Gemini Robotics 1.5」(2025-09-25) · NVIDIA 「GR00T 1.5」(2025-06-11) · 버전·일정은 발표 시점 기준")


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
             or re.search(r'<h2[^>]*>(.*?)</h2>', c, re.S))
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


def build_s13(slide, notes_text: str):
    B.rect(slide, 0, 0, 960, 540, "FFFFFF")
    B._head(slide, K13, T13, S13)

    LX, LW, GAP = 55.0, 487.0, 22.0
    RX, RW = 55.0 + LW + GAP, 850.0 - LW - GAP

    # ── 왼쪽 헤더 ─────────────────────────────────────────────────────────
    runs(slide, LX, 127, LW, 12, [("4 LAYERS", 9, BLUE_D, True, 0.9), ("   한 사람의 AI 팀 — 위에서 아래로", 7.2, MUTED, False, 0)], line=1.2)
    B.textbox(slide, LX, 127, LW, 10, [("2026.12.19 공유 세팅", 6, "94A3B8", True, 0.3, 1.2)], align=PP_ALIGN.RIGHT)
    B.hairline(slide, LX, 140, LW, BLUE, 1.0)

    # ── 왼쪽 4층 행 ───────────────────────────────────────────────────────
    top0, bottom = 145.0, 423.0
    gap = 4.0
    rh = (bottom - top0 - gap * 3) / 4
    accents = [("2563EB", BLUE_T, BLUE_T2), (AMBER, AMBER_T, "FDE68A"), (VIOLET, VIOLET_T, "EDE9FE"), (TEAL, TEAL_T, TEAL_T2)]
    for i, (num, hd, side, acc, chips, desc) in enumerate(L13):
        y = top0 + i * (rh + gap)
        ac, tint, tint2 = accents[i]
        B.rect(slide, LX, y, LW, rh, "FFFFFF", LINE, radius=5.5, line_w=0.75)
        B.rect(slide, LX, y + 6, 1.5, rh - 12, ac)
        B.rect(slide, LX + 8, y + (rh - 18) / 2, 18, 18, tint, tint2, radius=4, line_w=0.6)
        B.textbox(slide, LX + 8, y + (rh - 18) / 2 + 4.6, 18, 10, [(num, 7.6, ac, True, 0, 1.1)], align=PP_ALIGN.CENTER)
        tx, tw = LX + 32, LW - 40
        runs(slide, tx, y + 6, tw, 13, [(hd, 11.5, INK, True, -0.35), ("   " + side, 6.2, MUTED, False, 0)], line=1.1)
        B.textbox(slide, tx, y + 20, tw, 9, [(chips, 6.4, ac, True, 0.1, 1.2)])
        B.textbox(slide, tx, y + 31, tw, 24, [(desc, 7.6, SLATE, False, 0, 1.28)])

    # ── 오른쪽 카드 3장 ───────────────────────────────────────────────────
    runs(slide, RX, 127, RW, 12, [("WHY IT WORKS", 9, TEAL_D, True, 0.9), ("   조합을 읽는 세 줄", 7.2, MUTED, False, 0)], line=1.2)
    B.hairline(slide, RX, 140, RW, TEAL, 1.0)
    top0 = 145.0
    gap = 5.0
    ch = (bottom - top0 - gap * 2) / 3
    for i, (k, hd, body) in enumerate(C13):
        y = top0 + i * (ch + gap)
        B.rect(slide, RX, y, RW, ch, "FCFDFE", LINE, radius=5.5, line_w=0.75)
        B.rect(slide, RX, y + 5, 2.0, ch - 10, TEAL)
        B.textbox(slide, RX + 11, y + 8, RW - 20, 9, [(k, 6.4, TEAL_D, True, 0.3, 1.2)])
        B.textbox(slide, RX + 11, y + 19, RW - 20, 14, [(hd, 10.4, INK, True, -0.3, 1.15)])
        B.textbox(slide, RX + 11, y + 36, RW - 20, 40, [(body, 7.4, SLATE, False, 0, 1.3)])

    # ── 아래 핵심 띠 ──────────────────────────────────────────────────────
    by, bh = 428.0, 46.0
    B.rect(slide, 55, by, 850, bh, TEAL_T, TEAL, radius=5.5, line_w=1.0)
    B.textbox(slide, 65, by + 6, 70, 9, [("THE POINT", 6.2, TEAL_D, True, 0.5, 1.2)])
    B.textbox(slide, 132, by + 5, 760, 13, [(B13_B, 10.2, INK, True, -0.3, 1.15)])
    B.textbox(slide, 65, by + 22, 825, 20, [(B13_P, 8.2, BODY, False, 0, 1.3)])
    B.textbox(slide, 55, 480, 850, 18, [(SRC13, 5.2, "94A3B8", False, 0, 1.3)])

    page_furniture(slide, AT)
    B.add_ink_frame(slide)
    B.set_notes(slide, notes_text)
    return slide


def build_s14(slide, notes_text: str):
    B.rect(slide, 0, 0, 960, 540, "FFFFFF")
    B._head(slide, K14, T14, S14)

    LX, LW, GAP = 55.0, 470.0, 22.0
    RX, RW = 55.0 + LW + GAP, 850.0 - LW - GAP

    # ── 왼쪽 현장 세 장면 ─────────────────────────────────────────────────
    runs(slide, LX, 127, LW, 12, [("ON SITE", 9, BLUE_D, True, 0.9), ("   현장에서 먼저 만나는 세 장면", 7.2, MUTED, False, 0)], line=1.2)
    B.textbox(slide, LX + LW - 70, 127, 70, 10, [("2024 → 2027", 6, "94A3B8", True, 0.3, 1.2)], align=PP_ALIGN.RIGHT)
    B.hairline(slide, LX, 140, LW, BLUE, 1.0)
    top0, bottom, gap = 145.0, 423.0, 6.0
    rh = (bottom - top0 - gap * 2) / 3
    acs = [BLUE, TEAL, AMBER]
    for i, (num, hd, when, ac, desc) in enumerate(L14):
        y = top0 + i * (rh + gap)
        B.rect(slide, LX, y, LW, rh, "FFFFFF", LINE, radius=5.5, line_w=0.75)
        B.rect(slide, LX, y + 6, 1.5, rh - 12, ac)
        B.rect(slide, LX + 8, y + (rh - 18) / 2, 18, 19, "F1F5F9", "CBD5E1", radius=4, line_w=0.6)
        B.textbox(slide, LX + 8, y + (rh - 18) / 2 + 4.6, 18, 10, [(num, 7.6, ac, True, 0, 1.1)], align=PP_ALIGN.CENTER)
        tx, tw = LX + 32, LW - 40
        runs(slide, tx, y + 8, tw - 78, 14, [(hd, 11.2, INK, True, -0.35)], line=1.1)
        B.textbox(slide, tx + tw - 82, y + 9, 82, 9, [(when, 6.0, MUTED, True, 0.2, 1.2)], align=PP_ALIGN.RIGHT)
        B.textbox(slide, tx, y + 24, tw, 40, [(desc, 7.8, SLATE, False, 0, 1.3)])

    # ── 오른쪽 — 본다·판단한다·움직인다 ──────────────────────────────────
    runs(slide, RX, 127, RW, 12, [("WHAT'S DIFFERENT", 9, TEAL_D, True, 0.9), ("   화면 속 AI와 무엇이 다른가", 7.2, MUTED, False, 0)], line=1.2)
    B.hairline(slide, RX, 140, RW, TEAL, 1.0)
    top0, gap = 145.0, 5.0
    step_h = 66.0
    for i, (k, hd, body) in enumerate(ST14):
        y = top0 + i * (step_h + gap)
        B.rect(slide, RX, y, RW, step_h, "FCFDFE", LINE, radius=5.5, line_w=0.75)
        B.rect(slide, RX, y + 5, 2.0, step_h - 10, TEAL)
        B.textbox(slide, RX + 11, y + 6, RW - 20, 9, [(k, 6.4, TEAL_D, True, 0.3, 1.2)])
        B.textbox(slide, RX + 11, y + 17, RW - 20, 13, [(hd, 9.8, INK, True, -0.3, 1.15)])
        B.textbox(slide, RX + 11, y + 32, RW - 20, 28, [(body, 7.2, SLATE, False, 0, 1.3)])

    # WHY NOW
    wy = top0 + 3 * (step_h + gap) + 3
    wh = 423.0 - wy
    B.rect(slide, RX, wy, RW, wh, BLUE_T, BLUE_T2, radius=5.5, line_w=0.8)
    B.textbox(slide, RX + 10, wy + 5, RW - 20, 9, [(WHY_K, 6.2, BLUE_D, True, 0.5, 1.2)])
    B.textbox(slide, RX + 10, wy + 15, RW - 20, 12, [(WHY_B, 9.4, INK, True, -0.3, 1.15)])
    B.textbox(slide, RX + 10, wy + 29, RW - 20, 24, [(WHY_P, 6.6, BODY, False, 0, 1.3)])

    # ── 아래 FIU 띠 ──────────────────────────────────────────────────────
    by, bh = 428.0, 46.0
    B.rect(slide, 55, by, 850, bh, TEAL_T, TEAL, radius=5.5, line_w=1.0)
    B.textbox(slide, 65, by + 6, 120, 9, [(B14_K, 6.2, TEAL_D, True, 0.5, 1.2)])
    B.textbox(slide, 65, by + 16, 830, 13, [(B14_B, 10.2, INK, True, -0.3, 1.15)])
    B.textbox(slide, 65, by + 31, 830, 12, [(B14_P, 7.6, BODY, False, 0, 1.25)])
    B.textbox(slide, 55, 480, 850, 18, [(SRC14, 5.2, "94A3B8", False, 0, 1.3)])

    page_furniture(slide, AT + 1)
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
    s13 = prs.slides.add_slide(prs.slide_layouts[6])
    build_s13(s13, note_text(AT, notes, rec, titles))
    s14 = prs.slides.add_slide(prs.slide_layouts[6])
    build_s14(s14, note_text(AT + 1, notes, rec, titles))
    all_now = list(ids)
    id13, id14 = all_now[-2], all_now[-1]
    desired = old[: AT - 1] + [id13, id14] + old[AT - 1:]
    assert len(desired) == TOTAL, len(desired)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
    for e in list(ids):
        ids.remove(e)
    for e in desired:
        ids.append(e)

    for n in range(1, TOTAL + 1):
        B.set_notes(prs.slides[n - 1], note_text(n, notes, rec, titles))
    n = renumber(prs)

    bad = audit(prs, AT - 1) + audit(prs, AT)
    prs.core_properties.subject = f"금융정보분석원(FIU) 전직원 특강 · {TOTAL}장(다크 섹션 표지 5 + 화이트 본문 34)"
    prs.core_properties.keywords = ("FIU, 생성형 AI, 기록관리, 강의안, 39장, 개인 AI 워크벤치, 피지컬 AI, 오케스트레이션, "
                                    "에이전트 브라우저, 세로 발화 호흡")
    prs.save(str(PPTX))
    print(f"{PPTX.name} · {n}장 · {PPTX.stat().st_size / 1048576:.1f}MB · 장표 밖 도형 {len(bad)}")
    for b in bad:
        print("  !", b)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
