#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""11장(「AI 에이전트 전쟁」)에 카카오 「하츠」와 12.15 DAU를 넣는다 (2026-12-18).

2026-12-17 보도(전자신문·서울경제·이데일리·연합뉴스)로 확인된 사실을 반영한다.

  · 카카오 「하츠」 — 예고명 「카나나 스페이스」에서 변경. 12월 29일 사전 신청자 대상
    시범 서비스(CBT), 내년 1분기 정식 출시 목표. 카카오 공식 입장은 “브랜드명 ‘하츠’
    검토 중·CBT 일정 미정”. 별도 앱 없이 카카오톡 화면을 두 손가락으로 쓸어 ‘라이언’
    호출 → 메시지 요약·답장, 일정 관리, 웹 검색. 향후 주문·선물·예약·송금(카나나-o 기반,
    메시지 전송·결제·송금은 이용자 최종 승인). 정부 모두의 AI ‘톡톡박사’(12.15)와 별개.
  · 12월 15일 하루 사용자(와이즈앱·리테일) — 피클 1,504,543 · 뮤즈 576,829 · 클로드 듀엣 135,024.

하는 일
  1. 덱의 11번째 `<section>` 을 `tools/fragments/s11_haats_20261218.html` 로 자리에서 갈아 끼운다
     (장수 37·쪽번호·TK_REC 는 그대로 — 제목이 ‘글로벌 5 vs 한국 6’으로 바뀐다).
  2. 목차(toc-list) 를 덱 제목에서 다시 만든다.
  3. 02부 섹션 표지의 한 줄 설명·노트에 남은 ‘글로벌 5 vs 한국 5’를 ‘글로벌 5 vs 한국 6’으로 맞춘다.

    python3 tools/patch_s11_haats_20261218.py            # 적용
    python3 tools/patch_s11_haats_20261218.py --check     # 이미 새 판인지 확인만
"""
from __future__ import annotations

import html as H
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
FRAG = ROOT / "tools" / "fragments" / "s11_haats_20261218.html"
AT = 11
TOTAL = 37

OLD_TITLE = "AI 에이전트 전쟁 — 글로벌 5 vs 한국 5"
NEW_TITLE = "AI 에이전트 전쟁 — 글로벌 5 vs 한국 6"
SEC_RE = re.compile(r'<section class="slide[^"]*"[^>]*>.*?</section>', re.S)


def rebuild_toc(src: str) -> str:
    titles = []
    for sec in SEC_RE.findall(src):
        m = re.search(r"<h1[^>]*>(.*?)</h1>", sec, re.S) or re.search(r"<h2[^>]*>(.*?)</h2>", sec, re.S)
        titles.append(re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip() if m else "")
    items = "".join(
        f'<li><button type="button" data-goto="{i + 1}"><span class="tn">{i + 1:02d}</span>'
        f'<span class="tt">{H.escape(t)}</span></button></li>' for i, t in enumerate(titles))
    out, n = re.subn(r'<ol class="toc-list">.*?</ol>', lambda _: f'<ol class="toc-list">{items}</ol>', src, flags=re.S)
    assert n == 1, n  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    return out


def main() -> int:
    src = DECK.read_text(encoding="utf-8")
    spans = [m.span() for m in SEC_RE.finditer(src)]
    if len(spans) != TOTAL:
        print(f"덱이 {TOTAL}장이어야 합니다(지금 {len(spans)}장).", file=sys.stderr)
        return 2
    a, b = spans[AT - 1]
    cur = src[a:b]
    if "--check" in sys.argv:
        ok = (NEW_TITLE in cur and "<b>KOREA 6</b>" in cur and "<b>하츠</b>" in cur
              and "12.15 DAU" in cur and "한국 5" not in src)
        print(f"11장 · {'새 판(카카오 하츠·KOREA 6)' if ok else '아직 옛 판'}")
        return 0 if ok else 1
    if OLD_TITLE not in cur and NEW_TITLE not in cur:
        print("11장에서 옛 제목도 새 제목도 찾지 못했습니다 — 자리를 확인하세요.", file=sys.stderr)
        return 3

    frag = FRAG.read_text(encoding="utf-8").strip()
    assert frag.startswith("<section"), frag[:40]  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    out = src[:a] + frag + src[b:]
    # 02부 섹션 표지 — 남은 ‘글로벌 5 vs 한국 5’ 표기 정정
    out = out.replace("글로벌 5 vs 한국 5", "글로벌 5 vs 한국 6")
    out = rebuild_toc(out)
    DECK.write_text(out, encoding="utf-8")
    n = len(SEC_RE.findall(out))
    print(f"{DECK.relative_to(ROOT)} — {n}장 · 11장 «{NEW_TITLE}» · 하츠 {'<b>하츠</b>' in out} · 한국 5 남음 {out.count('한국 5')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
