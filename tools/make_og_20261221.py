#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OG 공유 카드(1200×630) 재생성 — 2026-12-21 새 제목·소주제·40장 반영.

    python3 tools/make_og_20261221.py
"""
from __future__ import annotations

import functools
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "og" / "og-1200x630.png"
TMP = ROOT / "work" / "og_card_20261221.html"

HTML = """<!doctype html><html lang="ko"><head><meta charset="utf-8">
<link rel="stylesheet" href="/assets/fonts/fonts.css">
<style>
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1200px;height:630px;overflow:hidden;background:#0B1226;
  font-family:'Pretendard Variable',Pretendard,'Apple SD Gothic Neo',sans-serif;letter-spacing:-.02em}
.card{position:relative;width:1200px;height:630px;padding:58px 64px;
  background:radial-gradient(60% 70% at 92% 6%,rgba(37,99,235,.38),rgba(11,18,38,0) 62%),
             radial-gradient(50% 55% at 4% 102%,rgba(232,178,74,.14),rgba(11,18,38,0) 60%),#0B1226;color:#F4F7FB}
.top{display:flex;justify-content:space-between;font-size:15px;font-weight:700;letter-spacing:3px;color:#7C8CA4}
.top .d{letter-spacing:0;font-weight:500;font-size:16px;color:#93A1B8}
.pill{position:absolute;right:64px;top:100px;border-radius:999px;background:#E8B24A;color:#1B1404;
  font-size:14px;font-weight:800;padding:7px 18px}
.kick{margin-top:86px;display:flex;align-items:center;gap:12px;font-size:17px;font-weight:700;color:#8DA2C0}
.kick i{display:inline-block;width:28px;height:3px;background:#E8B24A;border-radius:2px}
h1{margin-top:14px;font-size:74px;line-height:1.14;font-weight:800;letter-spacing:-.05em}
h1 em{font-style:normal;color:#6EA8FF}
.sub{margin-top:18px;font-size:20px;color:#A9B6C9;line-height:1.55;font-weight:500}
.sub b{color:#D7E0EE;font-weight:700}
.note{margin-top:6px;font-size:14px;color:#7F8EA6}
.bottom{position:absolute;left:64px;right:64px;bottom:40px;display:flex;align-items:flex-end;gap:54px;
  border-top:1px solid rgba(255,255,255,.14);padding-top:20px}
.k{font-size:12px;letter-spacing:1.6px;color:#8494AC;font-weight:700}
.v{font-size:17px;font-weight:700;color:#F1F5FB;margin-top:5px}
.url{margin-left:auto;font-size:19px;font-weight:800;color:#E8B24A;letter-spacing:0}
</style></head><body>
<div class="card">
  <div class="top"><span>2026 FIU RECORDS MANAGEMENT PROGRAM</span><span class="d">2026. 12. 21.(월)</span></div>
  <span class="pill">설립 25주년</span>
  <div class="kick"><i></i>금융정보분석원(FIU) 전직원 특강</div>
  <h1>FIU 맞춤형 생성형<br>인공지능<em>(AI)</em> 활용 역량 강화</h1>
  <p class="sub"><b>AI 에이전트(Claude·ChatGPT·Gemini) · 최신 에이전틱 도구</b> — AI 하네스 기반 FIU 데이터 분석기 제작·시연</p>
  <p class="note">* FIU 홈페이지 게시 제재 공시 · 법령 · 자금세탁방지 연차보고서 정보 활용 · 40장 · 120분</p>
  <div class="bottom">
    <div><div class="k">일시</div><div class="v">14:00–16:00</div></div>
    <div><div class="k">방식</div><div class="v">온나라 PC 영상회의</div></div>
    <div><div class="k">강사</div><div class="v">송창기 · 국가기록원</div></div>
    <div class="url">kofiu.archives.ai.kr</div>
  </div>
</div></body></html>"""


def main() -> int:
    TMP.parent.mkdir(parents=True, exist_ok=True)
    TMP.write_text(HTML, encoding="utf-8")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from check_deck import prep_browser_libs

    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    prep_browser_libs()
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        pg.goto(f"{base}/work/og_card_20261221.html", wait_until="load")
        pg.wait_for_timeout(1500)
        pg.screenshot(path=str(OUT))
        b.close()
    srv.shutdown()
    print("saved", OUT.relative_to(ROOT), OUT.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
