#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-21 — 새 공식 제목·소주제 반영 + 31장 「kofiu-harness 탐지 규칙 R1~R13 한눈에 보기」 신설 (39장 → 40장).

  1. 공식 제목 변경 — FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화 → FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화
     · 표지 h1(78px) · 소주제 2줄 + 각주 · 44개 꼬리말 · meta
  2. 31장 신설 (tools/fragments/s31_rules_r13.html) — 옛 31장(에이전트에 브라우저를…) 앞에 삽입
  3. 쪽번호 NN / 39 → NN / 40, 비섹션 35장(인쇄 카운터 / 35)
  4. TK_REC — 30장 5→4분 · 31장(신설) 2분 · 구 34장 6→5분 (합계 103분 유지)
  5. 목차(toc-list) 재생성 · HUD·오버뷰·TOC 머리말 39장 → 40장
  6. 5부 섹션 꼬리말 「장표 24–39 · 55분」 → 「장표 25–40 · 55분」
  7. og:image 캐시 ?v=39 → ?v=40 · meta description 39장 → 40장

    python3 tools/patch_s31_rules_r13_20261221.py            # 적용
    python3 tools/patch_s31_rules_r13_20261221.py --check    # 지금 40장인지 확인만
"""
from __future__ import annotations

import html as H
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
FRAG = ROOT / "tools" / "fragments" / "s31_rules_r13.html"

OLD_TOTAL = 39
NEW_TOTAL = 40
OLD_TITLE = "생성형 인공지능(AI) 활용 역량 강화"
NEW_TITLE = "FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화"

SPLIT = '<section class="slide" data-notes="브라우저를 붙이는 일은 도구 선택이 아니라 권한 선택입니다.'
SECT_RE = re.compile(r'<section class="slide[^\"]*"[^>]*>(.*?)</section>', re.S)
PG_RE = re.compile(r'(<span class="pg">)\s*\d+\s*/\s*\d+(\s*</span>)')

COVER_H1_OLD = "<h1>생성형 인공지능(AI)<br>활용 역량 강화</h1>"
COVER_H1_NEW = "<h1>FIU 맞춤형 생성형 인공지능(AI)<br>활용 역량 강화</h1>"
COVER_SUB_OLD = '<p class="sub">공직 실무자를 위한 생성형 AI 기초 활용법과 금융·기록 분석 쉽게 따라하기</p>'
COVER_SUB_NEW = (
    '<p class="sub">생성형 인공지능(AI) 에이전트(Claude, ChatGPT, Gemini) 및 최신 AI 비서(에이전틱) 도구 소개<br>'
    'AI 하네스 기반 FIU 데이터* 분석기 제작 및 활용 시연 등</p>\n'
    '          <p class="subnote">* FIU 홈페이지 게시 제재 공시, 법령, 자금세탁방지 연차보고서 정보 활용</p>'
)
COVER_STYLE = (
    '<style>.cover h1{font-size:78px}.cover .subnote{font-size:14.5px;line-height:1.6;'
    'color:#8494AC;margin-top:10px;max-width:900px;letter-spacing:0}</style>\n      '
)


def slide_title(sec: str) -> str:
    m = re.search(r"<h1[^>]*>(.*?)</h1>", sec, re.S) or re.search(r"<h2[^>]*>(.*?)</h2>", sec, re.S)
    if not m:
        return ""
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip()


def rebuild_toc(src: str, titles: list[str]) -> str:
    items = "".join(
        f'<li><button type="button" data-goto="{i + 1}"><span class="tn">{i + 1:02d}</span>'
        f'<span class="tt">{H.escape(t)}</span></button></li>'
        for i, t in enumerate(titles)
    )
    new, n = re.subn(r'<ol class="toc-list">.*?</ol>', lambda _: f'<ol class="toc-list">{items}</ol>', src, flags=re.S)
    assert n == 1, f"toc-list 를 {n}개 찾음"  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    return new


def renumber(src: str, total: int) -> tuple[str, int]:
    n = 0

    def rep(m: re.Match) -> str:
        nonlocal n
        n += 1
        return PG_RE.sub(rf"\g<1>{n:02d} / {total}\g<2>", m.group(0))

    out = SECT_RE.sub(rep, src)
    return out, n


def main() -> int:
    src = DECK.read_text(encoding="utf-8")
    n_now = len(SECT_RE.findall(src))
    if "--check" in sys.argv:
        ok = n_now == NEW_TOTAL and "FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화" in src
        print(f"slides {n_now} · {'OK' if ok else '아직 반영 전'}")
        return 0 if ok else 1
    if n_now != OLD_TOTAL:
        print(f"기준 덱이 {OLD_TOTAL}장이어야 합니다(현재 {n_now}장).", file=sys.stderr)
        return 2

    # 1) 제목 변경
    assert src.count(OLD_TITLE) > 10, src.count(OLD_TITLE)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(OLD_TITLE, NEW_TITLE)
    assert src.count(COVER_H1_OLD) == 1, src.count(COVER_H1_OLD)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(COVER_H1_OLD, COVER_H1_NEW)
    assert src.count(COVER_SUB_OLD) == 1, src.count(COVER_SUB_OLD)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(COVER_SUB_OLD, COVER_SUB_NEW)
    cover_anchor = '<div class="topline"></div>'
    assert src.count(cover_anchor) == 1  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(cover_anchor, cover_anchor + "\n      " + COVER_STYLE, 1)

    # 2) 새 31장 삽입
    frag = FRAG.read_text(encoding="utf-8").strip("\n")
    assert src.count(SPLIT) == 1, src.count(SPLIT)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(SPLIT, frag + "\n\n    " + SPLIT, 1)

    # 4) TK_REC
    m = re.search(r"const TK_REC=\[([0-9,\s]+)\]", src)
    old = [int(x) for x in m.group(1).split(",")]
    assert len(old) == OLD_TOTAL, len(old)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    before = sum(old)
    rec = list(old)
    assert rec[29] == 5 and rec[33] == 6, (rec[29], rec[33])  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    rec[29] = 4          # 30장 kofiu-harness 소개 5→4분
    rec[33] = 5          # 구 34장 6개 기관 실습 6→5분
    rec = rec[:30] + [2] + rec[30:]   # 신설 31장 2분
    assert len(rec) == NEW_TOTAL and sum(rec) == before, (len(rec), sum(rec), before)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src[: m.start()] + "const TK_REC=[" + ",".join(str(x) for x in rec) + "]" + src[m.end():]

    # 5) 장수 표기
    src = src.replace(f"{OLD_TOTAL}장", f"{NEW_TOTAL}장")
    src = src.replace(f"01 / {OLD_TOTAL}", f"01 / {NEW_TOTAL}").replace(f"1 / {OLD_TOTAL}", f"1 / {NEW_TOTAL}")
    src = src.replace("?v=39", "?v=40")

    # 3) 인쇄 쪽번호 분모
    non_sect = NEW_TOTAL - len(re.findall(r'<section class="slide sect', src))
    assert non_sect == 35, non_sect  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    old_print = 'content:counter(pgc,decimal-leading-zero) " / 34"'
    assert src.count(old_print) == 1, src.count(old_print)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(old_print, f'content:counter(pgc,decimal-leading-zero) " / {non_sect}"')

    # 6) 섹션 꼬리말
    a, b = "장표 24–39 · 55분", "장표 25–40 · 55분"
    assert src.count(a) == 1, (a, src.count(a))  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(a, b)

    # 3) 쪽번호 재매김
    src, n = renumber(src, NEW_TOTAL)
    assert n == NEW_TOTAL, n  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님

    # 5) 목차 재생성
    titles = [slide_title(s).replace("\n", " ") for s in SECT_RE.findall(src)]
    assert len(titles) == NEW_TOTAL and all(titles), titles  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = rebuild_toc(src, titles)

    DECK.write_text(src, encoding="utf-8")
    print(f"{DECK.relative_to(ROOT)} — {len(SECT_RE.findall(src))}장 · TK {sum(rec)}분 · 목차 {len(titles)}항목 · "
          f"비섹션 {non_sect}장 · 31장 「{titles[30]}」")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
