#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""발표자 콘솔 데이터 생성기 — presenter/deck-data.js

`lecture_deck.html` 한 파일이 발표자 노트·장표 제목·권장 시간의 유일한 원본이다.
덱의 `data-notes`·`<h1>`·`TK_REC` 를 읽어 콘솔이 쓰는 데이터 파일을 만든다.
(콘솔 화면 `presenter/index.html` 은 사람이 쓰고, 이 스크립트는 데이터만 만진다.)

    python3 tools/build_presenter.py           # 생성
    python3 tools/build_presenter.py --check    # 저장본과 같은지 확인(다르면 exit 1)

덱의 발표자 노트를 고쳤다면 이 스크립트를 다시 돌린다. qa_portal_v23.py 가
`--check` 로 최신 여부를 검사한다.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
OUT = ROOT / "presenter" / "deck-data.js"

SECTION_RE = re.compile(r'<section class="slide[^"]*"(.*?)>(.*?)</section>', re.S)
NOTES_RE = re.compile(r'data-notes="(.*?)"', re.S)
H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
TK_RE = re.compile(r"const TK_REC=\[([0-9,\s]+)\]")
TAG_RE = re.compile(r"<[^>]+>")


def plain(s: str) -> str:
    # 태그는 공백으로 바꾼다 — `<b>AI</b>활용` 같은 경계에서 낱말이 붙지 않게.
    s = TAG_RE.sub(" ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def build() -> str:
    deck = DECK.read_text(encoding="utf-8")
    m = TK_RE.search(deck)
    rec = [int(x) for x in m.group(1).split(",") if x.strip()] if m else []
    slides = []
    for i, (attrs, body) in enumerate(SECTION_RE.findall(deck)):
        nm = NOTES_RE.search(attrs)
        notes = plain(nm.group(1)) if nm else ""
        h1 = H1_RE.search(body)
        title = plain(h1.group(1)) if h1 else ""
        slides.append({"n": i + 1, "title": title, "notes": notes,
                       "rec": rec[i] if i < len(rec) else 0})
    total = sum(s["rec"] for s in slides)
    data = {"total": 120, "deckMinutes": total, "count": len(slides),
            "source": "lecture_deck.html", "slides": slides}
    body = json.dumps(data, ensure_ascii=False, indent=1)
    return (
        "/* 자동 생성 — tools/build_presenter.py\n"
        "   원본: lecture_deck.html (data-notes · h1 · TK_REC)  ·  직접 고치지 말고 재생성하세요.\n"
        f"   장표 {len(slides)}장 · 권장 시간 합계 {total}분 */\n"
        f"window.KOFIU_DECK_DATA={body};\n"
    )


def main() -> int:
    js = build()
    if "--check" in sys.argv:
        cur = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        if cur == js:
            n = len(json.loads(re.search(r"window\.KOFIU_DECK_DATA=(.*);\s*$", js, re.S).group(1))["slides"])
            print(f"OK — presenter/deck-data.js 최신 (장표 {n}장)")
            return 0
        print("STALE — presenter/deck-data.js 가 lecture_deck.html 과 다릅니다. "
              "python3 tools/build_presenter.py 로 재생성하세요.")
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(js, encoding="utf-8")
    data = json.loads(re.search(r"window\.KOFIU_DECK_DATA=(.*);\s*$", js, re.S).group(1))
    empty = [s["n"] for s in data["slides"] if not s["notes"]]
    print(f"wrote {OUT.relative_to(ROOT)} — 장표 {data['count']}장 · "
          f"노트 {sum(len(s['notes']) for s in data['slides']):,}자 · 권장 {data['deckMinutes']}분")
    if empty:
        print(f"경고: 발표자 노트가 빈 장표 {empty}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
