#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""장표 육안 확인용 스크린샷 — 덱의 N장을 1920×1080 PNG로 저장한다(검수·비교용).

    python3 tools/shot_slides.py 9,20
    python3 tools/shot_slides.py 9 --out work/before_09.png
"""
from __future__ import annotations

import argparse
import functools
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from check_deck import prep_browser_libs  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("slides", help="쉼표로 구분한 장 번호(1부터)")
    ap.add_argument("--out", default="", help="한 장만 뽑을 때 저장 경로")
    a = ap.parse_args()
    nums = [int(x) for x in a.slides.split(",") if x.strip()]

    prep_browser_libs()
    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg.goto(f"{base}/lecture_deck.html", wait_until="load")
        pg.wait_for_timeout(2200)
        for n in nums:
            pg.evaluate("(i)=>show(i)", n - 1)
            pg.wait_for_timeout(320)
            out = Path(a.out) if (a.out and len(nums) == 1) else ROOT / "work" / f"shot_{n:02d}.png"
            pg.screenshot(path=str(out))
            print(out)
        b.close()
    srv.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
