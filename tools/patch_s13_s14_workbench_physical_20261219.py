#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-19 장 삽입 — 13장 「개인 AI 워크벤치 — 도구를 조합하는 법」 · 14장 「다음 물결 — 화면 밖으로 나온 피지컬 AI」.

12장(포피 v1.0) 뒤, 13장(3부 섹션 표지) 앞에 두 장을 넣어 37장 → **39장**으로 맞춘다.

  1. 새 장 두 장 삽입 (tools/fragments/s13_workbench.html · s14_physical_ai.html)
  2. 쪽번호 NN / 37 → NN / 39
  3. TK_REC — 13·14장 2분 + 2분, 5장 5→4 · 8장 4→3 · 9장 3→2 · (구 27 → 새 29) 4→3 으로 합계 103분 유지
  4. 목차(toc-list) 재생성 · HUD·오버뷰·meta 37장 → 39장
  5. 섹션 꼬리말 — 2부 07–14·21분 · 3부 16–18·13분 · 4부 20–22·9분 · 5부 24–39·55분
  6. 2부 문 노트에 새 두 장 예고 · 3부 문 노트 '13분' 유지
  7. 인쇄 쪽번호 분모(/ 32 → / 34)
  8. MCP 장표의 낡은 장 번호 참조 정정 — 「25장은 가장 많이 쓰는 것, 26장은 …」
  9. og:image 캐시 갱신 ?v=37 → ?v=39 · meta description 37장 → 39장

    python3 tools/patch_s13_s14_workbench_physical_20261219.py            # 적용
    python3 tools/patch_s13_s14_workbench_physical_20261219.py --check    # 지금 39장인지 확인만
"""
from __future__ import annotations

import html as H
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
FRAG13 = ROOT / "tools" / "fragments" / "s13_workbench.html"
FRAG14 = ROOT / "tools" / "fragments" / "s14_physical_ai.html"

OLD_TOTAL = 37
NEW_TOTAL = 39
AT = 13                                            # 새 13·14장이 들어갈 자리(구 13장 앞)
SPLIT = '<section class="slide sect" data-notes="3부의 문입니다'   # 03부 섹션 표지(구 13장)

# 구 TK_REC(37장) → 새 TK_REC(39장)
TK_OLD_DROP = {4: 1, 7: 1, 8: 1}                   # 0-based — 5장·8장·9장 각 -1분
TK_INSERT = [2, 2]                                 # 새 13·14장 2분씩
TK_OLD_DROP_AFTER = {14: 1}                        # tail(구 13장~) 기준 index 14 = 구 27장 → 새 29장 4→3분

SECT_FOOT = [
    ("장표 07–12 · 19분", "장표 07–14 · 21분"),
    ("장표 14–16 · 13분", "장표 16–18 · 13분"),
    ("장표 18–20 · 9분", "장표 20–22 · 9분"),
    ("장표 22–37 · 56분", "장표 24–39 · 55분"),
]
SECT_NOTE_OLD = "그리고 에이전트가 기업의 문을 여는 표준(포피 v1.0)까지 이어집니다. 여섯 장, 19분입니다."
SECT_NOTE_NEW = ("에이전트가 기업의 문을 여는 표준(포피 v1.0), 그리고 현업의 실제 세팅을 묶은 개인 AI 워크벤치와 "
                 "화면 밖으로 나온 피지컬 AI까지 이어집니다. 여덟 장, 21분입니다.")
PRINT_OLD = 'content:counter(pgc,decimal-leading-zero) " / 32"'

OLD_REF = "23장은 “가장 많이 쓰는 것”, 24장은 “오늘 소개한 사이트가 열어 둔 문”"
NEW_REF = "25장은 “가장 많이 쓰는 것”, 26장은 “오늘 소개한 사이트가 열어 둔 문”"
OLD_NOTE_REF = "22장이 '지금 가장 많이 설치된 것' 순위였다면"
NEW_NOTE_REF = "25장이 '지금 가장 많이 설치된 것' 순위였다면"

SECT_RE = re.compile(r'<section class="slide[^"]*"[^>]*>(.*?)</section>', re.S)
PG_RE = re.compile(r'(<span class="pg">)\s*\d+\s*/\s*\d+(\s*</span>)')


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
    assert n == 1, f"toc-list 를 {n}개 찾음"  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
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
        ok = n_now == NEW_TOTAL
        print(f"slides {n_now} · {'OK' if ok else f'아직 {NEW_TOTAL}장이 아님'}")
        return 0 if ok else 1
    if n_now != OLD_TOTAL:
        print(f"기준 덱이 {OLD_TOTAL}장이어야 합니다(현재 {n_now}장).", file=sys.stderr)
        return 2

    # 8) 참조 정정 (장 번호와 무관하게 먼저)
    assert src.count(OLD_REF) == 1, src.count(OLD_REF)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
    src = src.replace(OLD_REF, NEW_REF)
    assert src.count(OLD_NOTE_REF) == 1, src.count(OLD_NOTE_REF)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
    src = src.replace(OLD_NOTE_REF, NEW_NOTE_REF)

    # 1) 새 장 두 장 삽입
    f13 = FRAG13.read_text(encoding="utf-8").strip("\n")
    f14 = FRAG14.read_text(encoding="utf-8").strip("\n")
    assert src.count(SPLIT) == 1, src.count(SPLIT)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
    src = src.replace(SPLIT, f13 + "\n\n    " + f14 + "\n\n    " + SPLIT, 1)

    # 3) TK_REC
    m = re.search(r"const TK_REC=\[([0-9,\s]+)\]", src)
    old = [int(x) for x in m.group(1).split(",")]
    assert len(old) == OLD_TOTAL, len(old)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
    before = sum(old)
    head, tail = old[:12], old[12:]
    for i, d in TK_OLD_DROP.items():
        assert head[i] > d, (i, head[i])  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
        head[i] -= d
    for i, d in TK_OLD_DROP_AFTER.items():
        assert tail[i] > d, (i, tail[i])  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
        tail[i] -= d
    rec = head + TK_INSERT + tail
    assert len(rec) == NEW_TOTAL and sum(rec) == before, (len(rec), sum(rec), before)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
    src = src[: m.start()] + "const TK_REC=[" + ",".join(str(x) for x in rec) + "]" + src[m.end():]

    # 4) 장수 표기
    src = src.replace(f"{OLD_TOTAL}장", f"{NEW_TOTAL}장")
    src = src.replace(f"01 / {OLD_TOTAL}", f"01 / {NEW_TOTAL}").replace(f"1 / {OLD_TOTAL}", f"1 / {NEW_TOTAL}")
    src = src.replace("?v=37", "?v=39")

    # 7) 인쇄 쪽번호 분모
    non_sect = NEW_TOTAL - len(re.findall(r'<section class="slide sect', src))
    assert non_sect == 34, non_sect  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
    assert src.count(PRINT_OLD) == 1, src.count(PRINT_OLD)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
    src = src.replace(PRINT_OLD, f'content:counter(pgc,decimal-leading-zero) " / {non_sect}"')

    # 5) 섹션 꼬리말 · 2부 문 노트
    for a, b in SECT_FOOT:
        assert src.count(a) == 1, (a, src.count(a))  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
        src = src.replace(a, b)
    assert src.count(SECT_NOTE_OLD) == 1, src.count(SECT_NOTE_OLD)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
    src = src.replace(SECT_NOTE_OLD, SECT_NOTE_NEW)

    # 2) 쪽번호 재매김
    src, n = renumber(src, NEW_TOTAL)
    assert n == NEW_TOTAL, n  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)

    # 6) 목차 재생성
    titles = [slide_title(s) for s in SECT_RE.findall(src)]
    assert len(titles) == NEW_TOTAL and all(titles), titles  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치 도구의 패치 전제 확인(보안 검증 아님)
    src = rebuild_toc(src, titles)

    DECK.write_text(src, encoding="utf-8")
    print(f"{DECK.relative_to(ROOT)} — {len(SECT_RE.findall(src))}장 · TK {sum(rec)}분 · 목차 {len(titles)}항목 · "
          f"비섹션 {non_sect}장 · 새 13장 「{titles[AT - 1]}」 · 14장 「{titles[AT]}」")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
