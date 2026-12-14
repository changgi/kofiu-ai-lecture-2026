#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""강의안 PDF 생성 — lecture_deck.html 을 Chromium 인쇄로 1920×1080 한 장 = 한 쪽으로 뜬다.

덱의 장 수를 그대로 세어 두 판을 만든다. 장을 늘리거나 줄여도 이 스크립트는 고치지 않는다.
  · 인쇄용 (기본)        — 덱의 @media print 규칙 그대로. 다크 섹션 표지는 종이에서 빠진다.
                           예) 31장 중 섹션 표지 5장을 빼면 26쪽 → ..._26장.pdf
  · 전체 (--with-sections) — 화면과 같은 전 장. 섹션 표지를 인쇄용으로 되살리고 쪽번호를 /전체 로.
                           예) 31장 → ..._31장.pdf

    python3 tools/build_lecture_pdf.py                       # assets/lecture/..._26장.pdf
    python3 tools/build_lecture_pdf.py --with-sections       # assets/lecture/..._31장.pdf

- 덱의 @media print 규칙(@page 1920×1080)을 그대로 쓰므로 화면과 같은 배치가 나온다.
- 링크(1쪽 → 포털, 마지막 쪽 → 퀴즈)와 인쇄 배경은 Chromium 이 그대로 옮긴다.
- 쪽번호 분모(`/ NN`)는 덱 CSS 가 아니라 여기서 장 수에 맞춰 덧입힌다 — 문서와 실제 쪽수가 어긋나지 않게.
- 생성 뒤 쪽수·링크 수를 출력하고, 기대 쪽수와 다르면 exit 1.
"""
from __future__ import annotations

import argparse
import sys
import functools
import re
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_deck import prep_browser_libs  # noqa: E402
LECTURE = ROOT / "assets" / "lecture"
BASE_NAME = "생성형AI_활용_역량_강화_전체강의안"
LIVE = "https://kofiu.archives.ai.kr"


def count_pages(deck: Path) -> tuple[int, int]:
    """덱 HTML 에서 (전체 장 수, 섹션 표지 수)를 센다."""
    html = deck.read_text(encoding="utf-8")
    total = len(re.findall(r"<section[^>]*class=\"[^\"]*\bslide\b", html))
    sect = len(re.findall(r"<section[^>]*class=\"[^\"]*\bsect\b", html))
    if total == 0:
        raise SystemExit(f"[실패] {deck} 에서 장(.slide)을 찾지 못했습니다")
    return total, sect


def out_path(with_sections: bool, total: int, sect: int) -> Path:
    pages = total if with_sections else total - sect
    return LECTURE / f"{BASE_NAME}_{pages}장.pdf"


def patch_css(with_sections: bool, total: int, sect: int) -> str:
    """쪽번호 분모를 실제 쪽 수로 — 덱 CSS 의 '/ 24' 같은 옛 숫자를 덮어쓴다."""
    pages = total if with_sections else total - sect
    rules = [f'.foot .pg::after{{content:counter(pgc,decimal-leading-zero) " / {pages}"!important}}']
    if with_sections:
        rules.insert(0, ".sect{display:flex!important}")
        rules.insert(1, ".slide{counter-increment:pgc}")   # 섹션 표지도 쪽번호를 먹는다
    else:
        rules.insert(0, ".sect{display:none!important}")
        rules.insert(1, ".slide:not(.sect){counter-increment:pgc}")
    return "@media print{" + "".join(rules) + "}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--with-sections", action="store_true",
                    help="전체 장 PDF(다크 섹션 표지 포함)")
    ap.add_argument("--deck", default="lecture_deck.html")
    a = ap.parse_args()

    deck = ROOT / a.deck
    total, sect = count_pages(deck)
    want = total if a.with_sections else total - sect
    out = Path(a.out) if a.out else out_path(a.with_sections, total, sect)

    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    prep_browser_libs()
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(f"{base}/{a.deck}", wait_until="load")
        pg.wait_for_timeout(2500)  # 웹폰트·이미지 안정화
        pg.add_style_tag(content=patch_css(a.with_sections, total, sect))
        pg.emulate_media(media="print")
        pg.wait_for_timeout(400)
        pg.pdf(path=str(out), width="1920px", height="1080px", print_background=True,
               prefer_css_page_size=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        b.close()
    srv.shutdown()

    import pymupdf
    d = pymupdf.open(out)
    # 상대 링크(quiz/ · ./ 등)는 인쇄용 임시 서버 주소로 굳는다 — 배포본에서는 라이브 주소로 되돌린다.
    # (2026-12-12: 29장 PDF의 「폰으로 실전 5문항 퀴즈」 링크가 http://127.0.0.1:포트/quiz/ 로 나가던 문제)
    fixed = 0
    for page in d:
        for lk in page.get_links():
            uri = lk.get("uri") or ""
            if uri.startswith(base + "/"):
                lk["uri"] = LIVE + uri[len(base):]
                try:
                    page.update_link(lk)
                    fixed += 1
                except Exception:
                    pass
    if fixed:
        tmp = out.with_suffix(out.suffix + ".tmp")
        d.save(tmp, garbage=3, deflate=True)
        d.close()
        tmp.replace(out)
        d = pymupdf.open(out)
    links = sum(len(p.get_links()) for p in d)
    print(f"{out} · {d.page_count}쪽 · 링크 {links}개 · {d[0].rect}"
          + (f" · 라이브 주소로 고친 링크 {fixed}개" if fixed else ""))
    if d.page_count != want:
        print(f"[실패] 기대 {want}쪽 · 실제 {d.page_count}쪽")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
