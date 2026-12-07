#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""강의안 PDF(24쪽) 생성 — lecture_deck.html 을 Chromium 인쇄로 1920×1080 한 장 = 한 쪽으로 뜬다.

    python3 tools/build_lecture_pdf.py                  # assets/lecture/..._24장.pdf 갱신
    python3 tools/build_lecture_pdf.py --out x.pdf

- 덱의 @media print 규칙(@page 1920×1080)을 그대로 쓰므로 화면과 같은 배치가 나온다.
- 링크(1쪽 → 포털, 24쪽 → 퀴즈)와 인쇄 배경은 Chromium 이 그대로 옮긴다.
- 생성 뒤 쪽수·링크 수를 출력한다(검증용).
"""
from __future__ import annotations

import argparse
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안_24장.pdf"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--deck", default="lecture_deck.html")
    a = ap.parse_args()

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
        pg.emulate_media(media="print")
        pg.pdf(path=a.out, width="1920px", height="1080px", print_background=True,
               prefer_css_page_size=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        b.close()
    srv.shutdown()

    import pymupdf
    d = pymupdf.open(a.out)
    links = sum(len(p.get_links()) for p in d)
    print(f"{a.out} · {d.page_count}쪽 · 링크 {links}개 · {d[0].rect}")
    return 0 if d.page_count == 24 else 1


if __name__ == "__main__":
    raise SystemExit(main())
