#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""장표 미리보기 24장 생성 — lecture_deck.html 각 장을 1920×1080 PNG로 떠서 assets/lecture/slide_NN.png 로 저장.

    python3 tools/build_slide_previews.py           # 24장 전부
    python3 tools/build_slide_previews.py --only 17,22,23

발표자 콘솔(/presenter/)의 오프라인 비상 화면과 포털 미리보기가 이 PNG를 쓴다.
"""
from __future__ import annotations

import argparse
import sys
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_deck import prep_browser_libs  # noqa: E402
OUT = ROOT / "assets" / "lecture"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    only = {int(x) for x in a.only.split(",") if x.strip()} if a.only else None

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
        pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg.goto(f"{base}/lecture_deck.html", wait_until="load")
        pg.wait_for_timeout(2500)
        n = pg.evaluate("document.querySelectorAll('.slide').length")
        done = 0
        for k in range(1, n + 1):
            if only and k not in only:
                continue
            pg.evaluate("(i)=>show(i)", k - 1)
            pg.wait_for_timeout(220)
            pg.screenshot(path=str(OUT / f"slide_{k:02d}.png"))
            done += 1
        b.close()
    srv.shutdown()
    print(f"slides {n} · saved {done} → {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
