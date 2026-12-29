#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""장표 하나를 1920×1080 PNG 로 찍는다 — 육안 확인(겹침·잘림·넘침)용.

    python3 tools/shot_slide.py 11                  # 이 장만
    python3 tools/shot_slide.py 11 10 12            # 여러 장
    python3 tools/shot_slide.py 11 --outdir deliverables/kofiu-poppy-20261217

해시 이동(#p11)으로 그 장을 띄우고, 1920×1080 뷰포트에서 .slide.active 상자를 그대로 캡처한다.
"""
from __future__ import annotations

import argparse
import functools
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_deck import prep_browser_libs  # noqa: E402


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("slides", nargs="+", type=int)
    ap.add_argument("--outdir", default="deliverables/kofiu-poppy-20261217")
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()

    prep_browser_libs()
    outdir = ROOT / a.outdir
    outdir.mkdir(parents=True, exist_ok=True)

    from playwright.sync_api import sync_playwright

    srv = serve()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--force-color-profile=srgb", "--font-render-hinting=none"])
            pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=a.scale)
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            # 장표만 정확히 1920×1080 으로 — 하단 크롬(hud·deck-foot)과 축소 변환을 걷어낸다
            HIDE = (".hud,.deck-foot,.ov,.mnav,.tk,.ovtop,.deck-qa{display:none!important}"
                    ".viewport{inset:0!important}"
                    ".deck{transform:none!important;left:0!important;top:0!important}")
            for n in a.slides:
                pg.goto(f"{base}/lecture_deck.html#p{n}", wait_until="load")
                pg.add_style_tag(content=HIDE)
                pg.wait_for_timeout(1400)
                el = pg.query_selector(".slide.active")
                if not el:
                    print(f"[실패] {n}장이 활성화되지 않았습니다", file=sys.stderr)
                    return 2
                path = outdir / f"slide_{n:02d}.png"
                el.screenshot(path=str(path), scale="css")
                print(f"{path.relative_to(ROOT)}  ·  {el.evaluate('e=>e.className')}")  # nextsast:ignore NONTECHTEAM-PII-LOG — 슬라이드 캡처 도구가 상대 경로·className만 출력 — 개인정보 없음
            if errs:
                print("콘솔 오류:", errs[:5], file=sys.stderr)
            b.close()
    finally:
        srv.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
