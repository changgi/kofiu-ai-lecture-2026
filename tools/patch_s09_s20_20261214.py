#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-14(2) 덱 보완 — 09장 재구성(상시가동형 8종) + 20장 신설(MCP·플러그인·스킬·커넥터 총정리) → 31장 → 32장.

    python3 tools/patch_s09_s20_20261214.py            # 제자리 갱신
    python3 tools/patch_s09_s20_20261214.py --check    # 이미 적용됐는지(32장·p09·p20) 확인

하는 일
 1) 쪽번호·HUD·목차 제목 등 31 표기를 32 로 (기존 20~31장은 21~32장으로 한 칸 밀기)
 2) 09장 섹션을 tools/fragments/s09.html 로 교체 — 카드 7종 → 마스터 비교 표 8종(캐릭터 아바타 포함)
 3) 19장 다음에 tools/fragments/s20.html 삽입 — 20장
 4) 목차(toc-list)를 실제 32장에서 다시 생성(기존 목록은 29장 기준으로 한 칸씩 어긋나 있었음)
 5) TK_REC(장표별 권장 분)에 20장 2분을 끼워 넣기
 6) MODULE 05 섹션 표지 꼬리말 '장표 18–31 · 51분' → '18–32 · 53분'
"""
from __future__ import annotations

import argparse
import html as H
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
FRAG09 = ROOT / "tools" / "fragments" / "s09.html"
FRAG20 = ROOT / "tools" / "fragments" / "s20.html"
TOTAL = 32
INSERT_MIN = 2          # 새 20장 권장 분
TITLE_RE = re.compile(r'<h[12][^>]*class="[^"]*"|<h1[^>]*>')


def split_sections(src: str) -> list[str]:
    """`<section class="slide…">` 덩어리로 자른다(앞머리 텍스트는 버린다)."""
    parts = re.split(r'(?=<section[^>]*class="slide)', src)
    return [p for p in parts if p.startswith("<section")]


def plain(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", H.unescape(s)).strip()


def section_title(chunk: str) -> str:
    m = re.search(r'<h1[^>]*>(.*?)</h1>', chunk, re.S)
    if not m:
        m = re.search(r'<h2[^>]*class="slide-h[^"]*"[^>]*>(.*?)</h2>', chunk, re.S)
    return plain(m.group(1)) if m else ""


def rebuild_toc(src: str, chunks: list[str]) -> str:
    items = []
    for k, ch in enumerate(chunks, start=1):
        t = section_title(ch) or f"{k:02d}장"
        items.append(f'<li><button type="button" data-goto="{k}"><span class="tn">{k:02d}</span>'
                     f'<span class="tt">{H.escape(t, quote=False)}</span></button></li>')
    ol = '<ol class="toc-list">' + "".join(items) + "</ol>"
    return re.sub(r'<ol class="toc-list">.*?</ol>', lambda _m: ol, src, count=1, flags=re.S)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    src = DECK.read_text(encoding="utf-8")
    chunks = split_sections(src)

    if a.check:
        n = len(chunks)
        ok = n == TOTAL and 'class="slide p09"' in src and 'class="slide p20"' in src
        print(f"sections {n} · p09 {'O' if 'class=\"slide p09\"' in src else 'X'} · "
              f"p20 {'O' if 'class=\"slide p20\"' in src else 'X'} · {'OK' if ok else 'NG'}")
        return 0 if ok else 1

    if len(chunks) != 31:
        print(f"[중단] 지금 {len(chunks)}장입니다 — 31장 상태에서만 적용합니다.")
        return 2

    # ── 1) 31 → 32 : 기존 쪽번호(20장 이후)를 한 칸 밀고 분모를 32로
    def bump_pg(m: re.Match) -> str:
        n = int(m.group(1))
        if n >= 20:
            n += 1
        return f'<span class="pg">{n:02d} / {TOTAL}</span>'

    src = re.sub(r'<span class="pg">(\d{2}) / 31</span>', bump_pg, src)
    src = src.replace('<span class="count">01 / 31</span>', '<span class="count">01 / 32</span>')
    src = src.replace('<b id="mnavCountText">1 / 31</b>', '<b id="mnavCountText">1 / 32</b>')
    src = src.replace("31 slides · 120 min · Q&amp;A", "32 slides · 120 min · Q&amp;A")
    src = src.replace("31장 전체 보기", "32장 전체 보기").replace("31장 목차", "32장 목차")
    src = src.replace("다크 섹션 표지 5장을 포함한 31장 웹 덱", "다크 섹션 표지 5장을 포함한 32장 웹 덱")
    src = src.replace("장표 18–31 · 51분", "장표 18–32 · 53분")

    # ── 2) 09장 교체
    chunks = split_sections(src)
    head, tail = src[: src.index(chunks[0])], src[src.index(chunks[-1]) + len(chunks[-1]):]
    old09 = chunks[8]
    assert "에이전트형 AI 비서 7종" in old09, "09장을 찾지 못했습니다"  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    chunks[8] = FRAG09.read_text(encoding="utf-8").strip()

    # ── 3) 19장 다음에 20장 삽입
    assert 'class="slide p19"' in chunks[18], "19장(p19)을 찾지 못했습니다"  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    chunks.insert(19, FRAG20.read_text(encoding="utf-8").strip())

    # ── 5) TK_REC — 20번째 자리에 2분
    m = re.search(r"const TK_REC=\[([0-9,\s]+)\]", src)
    rec = [int(x) for x in m.group(1).split(",")]
    assert len(rec) == 31, len(rec)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    rec.insert(19, 0)              # 새 20장 몫은 아래에서 정확히 넣는다
    rec[19] = INSERT_MIN
    newsrc = "const TK_REC=[" + ",".join(str(x) for x in rec) + "]"

    body = head + "".join(chunks) + tail
    body = re.sub(r"const TK_REC=\[[0-9,\s]+\]", lambda _m: newsrc, body, count=1)

    # ── 4) 목차 재생성
    body = rebuild_toc(body, chunks)

    DECK.write_text(body, encoding="utf-8")
    print(f"적용 완료 · 장 {len(chunks)}장 · TK_REC 합 {sum(rec)}분 · {DECK.stat().st_size / 1024:.0f}KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
