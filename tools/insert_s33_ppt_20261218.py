#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이티브 PPTX 36장 — 「의도적 마찰 — AI는 멈추고, 사람은 설득한다」(33장) 한 장 삽입.

이미 35장으로 완성된 PPTX(assets/lecture/생성형AI_활용_역량_강화_전체강의안.pptx)를 열어
**한 장만** 네이티브 도형·텍스트로 새로 그리고 32장(Z3) 다음 자리에 끼워 넣는다.
`build_lecture_pptx.py` 의 도우미(rect·hairline·textbox·_head·add_ink_frame·set_notes)를 그대로 쓴다.

    python3 tools/insert_s33_ppt_20261218.py            # 35장 → 36장
    python3 tools/insert_s33_ppt_20261218.py --check    # 36장인지 확인만

· 쪽번호는 위치 기준으로 `/36` 로 다시 매기고, 발표자 노트는 덱 data-notes(36개)로 동기화한다.
· 좌표는 덱(.p33)의 판을 960×540pt 로 옮긴 것 — 좌 카카오뱅크 4행 + 인용, 우 Voice AML Desk 4행 + 라이브 띠, 아래 같은 원리 띠.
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
TOTAL = 36
OLD_TOTAL = 35
AT = 33

INK, SOFT, LINE = B.INK, B.SOFT, "E2E8F0"
BLUE, BLUE_D, BLUE_T, BLUE_T2 = "2563EB", "1D4ED8", "EFF6FF", "DBEAFE"
TEAL, TEAL_D, TEAL_T, TEAL_T2 = "0D9488", "0F766E", "F0FDFA", "CCFBF1"
BODY, MUTED, SLATE = "334155", "64748B", "475569"

KICKER = "MODULE 05 · INTENTIONAL FRICTION"
TITLE = "의도적 마찰 — AI는 멈추고, 사람은 설득한다"
SUB = "카카오뱅크 「AI-Safety 콜봇」(2026. 9. 도입) · 우리가 만든 「Voice AML Desk」(Twilio, 라이브) — 같은 원리, 두 개의 방어선"

COLS = [
    ("CASE 1 · 카카오뱅크", "「AI-Safety 콜봇」 — 은행 실전", "2026. 9. 말 도입", BLUE, BLUE_D, BLUE_T, BLUE_T2, [
        ("01", "화면이 아니라 전화", "의도적 마찰",
         "사기범과 통화 중인 고객은 경고창을 보지도, 봐도 무시한다 → 전화라는 물리적 개입으로 통화 흐름을 끊고 판단 시간을 번다",
         "이체 도중 전화를 걸어 통화 흐름을 끊는다 — 경고문이 아니라 말소리로 개입"),
        ("02", "1~2초 · 24시간 동시 발신", "",
         "탐지 즉시 걸려온다 — 직원 배정·발신 대기 없이 탐지된 모든 고객에게 동시에. 직원 통화는 사람 수만큼만 된다",
         "늦은 밤·주말에도 같은 속도 — 직원 배정과 발신을 기다리던 시간이 사라진다"),
        ("03", "도입 한 달 성과", "",
         "약 10만 건 예방 안내(하루 평균 3,000건) · 의심 거래 이체취소율 전년 동기 대비 +54%",
         "9월 말 도입 → 10월 한 달 약 10만 건 · 하루 평균 3,000건 규모"),
        ("04", "AI는 ‘멈춤’, 사람은 ‘설득’", "",
         "AI는 첫 번째 방어선 — 설득이 아니라 멈춤. FDS 전담 직원은 고위험 고객의 목소리 톤·망설임을 듣고 설득하는 마지막 방어선",
         "고위험 고객은 FDS 모니터링 전담 직원이 직접 전화해 송금 이유와 본인 의사를 확인한다"),
    ]),
    ("CASE 2 · 우리가 만든 것", "「Voice AML Desk」 — 실시간 음성 준법 감독관", "TWILIO CONVERSATIONRELAY", TEAL, TEAL_D, TEAL_T, TEAL_T2, [
        ("01", "통화 한 통 90초", "PC 앞에 없을 때",
         "지점·소규모 VASP 담당자가 전화 받는 자리에서 1차 판단 — “현금 900만원씩 세 번, 보고해야 하나요?”",
         "브라우저 /simulator에서도 같은 에이전트와 대화 — 번호·로그인 없이"),
        ("02", "판정은 코드, 말은 모델", "",
         "CTR·STR·CDD·EDD·가상자산·외환·지급정지 결정론 판정 + 조문 인용(7개 법령 45개 조문). 근거가 없으면 기권한다",
         "같은 입력이면 같은 판정 — 심사·감사에서 ‘왜 이 판정인가’를 코드로 보여 준다"),
        ("03", "원문 무보관 0B", "양방향 마스킹",
         "주민번호·계좌·카드·전화·이메일·이름·주소를 발화·응답 양쪽에서 마스킹 — 원문은 저장하지 않는다",
         "마스킹 건수는 /stats에 개인정보 없이 집계 — 통화 원문은 어디에도 남기지 않는다"),
        ("04", "망설이면 멈춘다", "준법감시 인계",
         "“그냥 진행해도 되나요?”에는 처리하지 말라고 먼저 말하고, 근거만 정리해 준법감시 담당자에게 넘긴다",
         "AI는 근거만 정리하고 최종 판단·고객 응대는 준법감시 담당자 몫 — 카카오뱅크와 같은 구조"),
    ]),
]

QUOTE = "“화면 안의 경고만으로는 사기범의 통제에서 고객을 꺼내기 어렵다는 것이 저희가 본 가장 큰 한계였습니다. 그래서 화면 밖에서 전화라는 물리적인 개입을 더했습니다.”"
QUOTE_BY = "최경옥 카카오뱅크 금융사기예방팀 매니저 · 인사이트코리아 인터뷰(2026-11-30)"
LIVE = ("지금 걸어 볼 수 있습니다", "+1 650-252-2401", "번호 없이 /simulator", "실시간 판정 /desk")  # nextsast:ignore ULTRA-PII-KR-005 — 강의 소개 문구 속 미국 전화번호(+1 650-252-2401) — 계좌번호 아님
BAND = ("같은 원리", "AI는 첫 번째 방어선에서 멈추고 검증하고, 사람은 마지막 방어선에서 설득하고 판단한다")
SOURCE = [
    "출처 · 인사이트코리아 「[인터뷰] 카뱅 최경옥 매니저」 2026-11-30(idxno=260067) · 카카오뱅크 LinkedIn 2026-12 — 수치는 보도·당사 공개값",
    "· 우리 서비스 twilio-voice-law-agent.onrender.com(/simulator·/desk) · 근거 법령 KoFIU 지식베이스 7종·조문 45개",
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


def build_s33(prs, notes_text: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])   # Blank
    B.rect(slide, 0, 0, 960, 540, getattr(B, "BODY_BG", "FFFFFF"))
    B._head(slide, KICKER, TITLE, SUB)

    cw, gap = 405.0, 40.0
    card_h, card_gap = 58.0, 5.0
    top = 150.0
    for ci, (head, headsub, headtag, color, dark, tint, tint2, rows) in enumerate(COLS):
        x = 55 + (cw + gap) * ci
        runs(slide, x, 132, cw, 10, [(head, 9, dark, True, 0.9), ("   " + headsub, 7, MUTED, False, 0)], line=1.15)
        B.textbox(slide, x + cw - 106, 132, 106, 9, [(headtag, 5.6, "94A3B8", True, 0.3, 1.2)],
                  align=PP_ALIGN.RIGHT)
        B.hairline(slide, x, 144, cw, color, 1.0)
        y = top
        for num, title, code, main, detail in rows:
            B.rect(slide, x, y, cw, card_h, "FFFFFF", LINE, radius=5, line_w=0.75)
            B.rect(slide, x, y + 8, 1.5, card_h - 16, color)
            B.rect(slide, x + 9, y + 12, 15, 15, tint, tint2, radius=4, line_w=0.6)
            B.textbox(slide, x + 9, y + 16, 15, 9, [(num, 6, dark, True, 0, 1.05)], align=PP_ALIGN.CENTER)
            parts = [(title, 9.5, INK, True, -0.3)]
            if code:
                parts.append(("   " + code, 6, dark, True, 0))
            runs(slide, x + 30, y + 6, cw - 40, 13, parts, line=1.05)
            B.textbox(slide, x + 30, y + 20, cw - 40, 22, [(main, 6.8, SLATE, False, 0, 1.3)])
            B.textbox(slide, x + 30, y + 43, cw - 40, 11, [(detail, 6.1, "7C8AA0", False, 0, 1.2)])
            y += card_h + card_gap

    # ── 좌: 인용 / 우: 라이브 ─────────────────────────────────────────────
    qy = top + 4 * card_h + 3 * card_gap + 8          # 150 + 232 + 15 + 8 = 405
    B.rect(slide, 55, qy, cw, 38, "F8FAFF", BLUE_T2, radius=5, line_w=0.75)
    B.rect(slide, 55, qy + 7, 1.8, 24, BLUE)
    B.textbox(slide, 63, qy + 5, cw - 16, 22, [(QUOTE, 6.6, BODY, False, 0, 1.32)])
    B.textbox(slide, 63, qy + 27, cw - 16, 9, [(QUOTE_BY, 5.6, MUTED, True, 0.2, 1.2)])

    lx = 55 + cw + gap
    B.rect(slide, lx, qy, cw, 38, TEAL_T, TEAL_T2, radius=5, line_w=0.9)
    runs(slide, lx + 12, qy + 7, cw - 24, 11,
         [(LIVE[0], 6.2, TEAL_D, True, 0.7), ("   " + LIVE[1], 11, INK, True, -0.2)], line=1.1)
    runs(slide, lx + 12, qy + 22, cw - 24, 10,
         [(LIVE[2], 6.4, TEAL_D, True, 0), ("  ·  ", 6.4, "94A3B8", False, 0),
          (LIVE[3], 6.4, TEAL_D, True, 0)], line=1.1)

    # ── 아래: 같은 원리 띠 ────────────────────────────────────────────────
    by = qy + 44
    B.rect(slide, 55, by, 850, 28, "F8FAFF", BLUE_T2, radius=6, line_w=0.75)
    B.rect(slide, 55, by, 3, 28, BLUE)
    B.textbox(slide, 68, by + 9, 52, 11, [(BAND[0], 6.4, BLUE_D, True, 0.9, 1.3)])
    B.textbox(slide, 122, by + 5, 770, 20,
              [(BAND[1], 9.6, "22304A", True, -0.2, 1.3)])

    B.textbox(slide, 55, by + 34, 850, 20, [(s, 5.4, "94A3B8", False, 0, 1.35) for s in SOURCE])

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
    """장표 밖으로 나간 도형 확인(렌더러가 없는 환경에서의 최소 검증)."""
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
    build_s33(prs, note_text(AT, notes, rec, titles))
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
    prs.core_properties.subject = f"금융정보분석원(FIU) 전직원 특강 · {TOTAL}장(다크 섹션 표지 5 + 화이트 본문 31)"
    prs.core_properties.keywords = f"FIU, 생성형 AI, 기록관리, 강의안, {TOTAL}장, 의도적 마찰, AI-Safety 콜봇, Voice AML Desk"
    prs.save(str(PPTX))
    print(f"{PPTX.name} · {n}장 · {PPTX.stat().st_size / 1048576:.1f}MB · 장표 밖 도형 {len(bad)}")
    for b in bad:
        print("  !", b)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
