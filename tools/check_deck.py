#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""웹 덱 기하 검사 — 장표 밖으로 나간 요소(OUT OF BOUNDS)와 잘린 글자(TEXT OVERFLOW).

    python3 tools/check_deck.py                 # 24장 전부 · 1920×1080
    python3 tools/check_deck.py --size 1440x900
    python3 tools/check_deck.py --json out.json

각 장표를 실제로 띄워 장표 상자(.slide)와 자식 요소의 경계를 비교한다.
장식용 전면 배경(inset:0)은 경계와 같으므로 넘침으로 세지 않고, 2px 여유를 둔다.
글자 잘림은 overflow가 hidden/clip인 요소에서 scrollHeight/scrollWidth가 2px 넘게 큰 경우로 본다
(변환 축소에서 생기는 1~2px 반올림은 잘림으로 세지 않는다).

출력 마지막 줄: `slides 24 · runs 24 · OUT OF BOUNDS 0 · TEXT OVERFLOW 0`
"""
from __future__ import annotations

import argparse
import functools
import json
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent.parent / "work" / "deck-geometry.json"


def prep_browser_libs():
    parts = []
    for base in (os.environ.get("KOFIU_BROWSER_LIBS"), os.path.expanduser("~/.libs"), "/workspace/.libs"):
        if not base or not os.path.isdir(base):
            continue
        for sub in ("sys", "nspr", "nss"):
            p = os.path.join(base, sub, "usr", "lib", "x86_64-linux-gnu")
            if os.path.isdir(p):
                parts.append(p)
    if parts:
        os.environ["LD_LIBRARY_PATH"] = ":".join(parts + [os.environ.get("LD_LIBRARY_PATH", "")])


PROBE = r"""
() => {
  const s = document.querySelector('.slide.active');
  if (!s) return null;
  const sb = s.getBoundingClientRect();
  const bad = [], cut = [];
  const SKIP = /(hud|mnav|notes|toast|tk|ov|toc)/;
  s.querySelectorAll('*').forEach((el) => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
    if (cs.position === 'fixed') return;
    if (SKIP.test(el.className && el.className.baseVal !== undefined ? el.className.baseVal : (el.className || ''))) return;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return;
    const over = Math.max(sb.left - r.left, r.right - sb.right, sb.top - r.top, r.bottom - sb.bottom);
    if (over > 2) {
      bad.push({ tag: el.tagName.toLowerCase(), cls: String(el.className || '').slice(0, 40),
                 over: Math.round(over), txt: (el.textContent || '').trim().slice(0, 40) });
    }
    const hid = cs.overflowY === 'hidden' || cs.overflowY === 'clip' || cs.overflow === 'hidden';
    if (hid && (el.scrollHeight > el.clientHeight + 2 || el.scrollWidth > el.clientWidth + 2)) {
      cut.push({ tag: el.tagName.toLowerCase(), cls: String(el.className || '').slice(0, 40),
                 dh: el.scrollHeight - el.clientHeight, dw: el.scrollWidth - el.clientWidth,
                 txt: (el.textContent || '').trim().slice(0, 40) });
    }
  });
  return { box: [Math.round(sb.width), Math.round(sb.height)], bad, cut,
           n: document.querySelectorAll('.slide').length };
}
"""


def serve():
    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


async def run(base: str, w: int, h: int):
    prep_browser_libs()
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={"width": w, "height": h})
        p = await ctx.new_page()
        await p.goto(f"{base}/lecture_deck.html", wait_until="load")
        await p.wait_for_timeout(500)
        n = await p.evaluate("document.querySelectorAll('.slide').length")
        bad, cut, runs = [], [], 0
        for k in range(1, n + 1):
            await p.evaluate("(k)=>show(k-1)", k)
            await p.wait_for_timeout(90)
            r = await p.evaluate(PROBE)
            runs += 1
            for x in r["bad"]:
                bad.append(dict(slide=k, **x))
            for x in r["cut"]:
                cut.append(dict(slide=k, **x))
        await b.close()
        return n, runs, bad, cut


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--json", default=str(OUT))
    a = ap.parse_args()
    w, h = (int(x) for x in a.size.lower().split("x"))
    srv, base = serve()
    import asyncio
    n, runs, bad, cut = asyncio.run(run(base, w, h))
    srv.shutdown()
    for x in bad[:12]:
        print(f"  OUT  S{x['slide']:02d} {x['tag']}.{x['cls']} +{x['over']}px  {x['txt']}")
    for x in cut[:12]:
        print(f"  CUT  S{x['slide']:02d} {x['tag']}.{x['cls']} {x['dh']}/{x['dw']}px  {x['txt']}")
    Path(a.json).parent.mkdir(parents=True, exist_ok=True)
    Path(a.json).write_text(json.dumps({"size": a.size, "slides": n, "runs": runs,
                                        "out_of_bounds": bad, "text_overflow": cut},
                                       ensure_ascii=False, indent=1), encoding="utf-8")
    line = f"slides {n} · runs {runs} · OUT OF BOUNDS {len(bad)} · TEXT OVERFLOW {len(cut)}"
    print(line)
    return 0 if not bad and not cut else 1


if __name__ == "__main__":
    raise SystemExit(main())
