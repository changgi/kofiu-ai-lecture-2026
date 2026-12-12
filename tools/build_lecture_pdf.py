#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""강의안 PDF 생성 — lecture_deck.html 을 Chromium 인쇄로 1920×1080 한 장 = 한 쪽으로 뜬다.

두 가지 판을 만든다.
  · 인쇄용 24쪽 (기본)  — 덱의 @media print 규칙 그대로. 다크 섹션 표지 5장은 종이에서 빠진다.
  · 전체 29쪽 (--with-sections) — 화면과 같은 29장. 섹션 표지를 인쇄용으로 되살리고 쪽번호를 /29 로.

    python3 tools/build_lecture_pdf.py                       # assets/lecture/..._24장.pdf
    python3 tools/build_lecture_pdf.py --with-sections       # assets/lecture/..._29장.pdf

- 덱의 @media print 규칙(@page 1920×1080)을 그대로 쓰므로 화면과 같은 배치가 나온다.
- 링크(1쪽 → 포털, 마지막 쪽 → 퀴즈)와 인쇄 배경은 Chromium 이 그대로 옮긴다.
- 생성 뒤 쪽수·링크 수를 출력하고, 기대 쪽수와 다르면 exit 1.
"""
from __future__ import annotations

import argparse
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안_24장.pdf"
OUT_29 = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안_29장.pdf"
LIVE = "https://kofiu.archives.ai.kr"

# 인쇄에서 섹션 표지를 되살리고 쪽번호를 화면과 같게(29) 만드는 덧입힘 CSS
WITH_SECTIONS_CSS = """
@media print{
  .sect{display:flex!important}
  .slide{counter-increment:pgc}
  .foot .pg::after{content:counter(pgc,decimal-leading-zero) " / 29"!important}
}
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--with-sections", action="store_true",
                    help="29장 전체 PDF(다크 섹션 표지 포함)")
    ap.add_argument("--deck", default="lecture_deck.html")
    a = ap.parse_args()

    out = Path(a.out) if a.out else (OUT_29 if a.with_sections else DEFAULT_OUT)
    want = 29 if a.with_sections else 24

    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(f"{base}/{a.deck}", wait_until="load")
        pg.wait_for_timeout(2500)  # 웹폰트·이미지 안정화
        if a.with_sections:
            pg.add_style_tag(content=WITH_SECTIONS_CSS)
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
    return 0 if d.page_count == want else 1


if __name__ == "__main__":
    raise SystemExit(main())
