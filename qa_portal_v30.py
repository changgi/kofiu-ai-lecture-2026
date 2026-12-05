#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 포털 v30 QA — 🎬 30초 원클릭 자동 시연 · 📊 4대 심사기준 실측 근거 패널.

    python3 qa_portal_v30.py                              # 로컬 서버를 띄워 자체 점검
    python3 qa_portal_v30.py --base http://127.0.0.1:8899 --out downloads/kofiu-v30

점검
  1. 정적 — 무대 마크업·4단계 배선·심사기준 카드·바로가기·외부 전송 0건·스크립트 순서
  2. 자동 시연(1920) — 원클릭 → 4단계 실제 실행 → 30초 안 완주 · 실측값 · .doc 미리보기·내려받기
  3. 수동 조작 유지(1920) — 시연을 닫아도 분석기·마스킹·투어가 그대로 동작
  4. 심사기준 패널(1920 · 390) — 4카드 수치·바로가기 · 화면 폭 안
  5. 넘침·오류(390) — 실행 전/중/후 가로 넘침 0 · 무대 화면 안 · 콘솔 오류 0
"""
from __future__ import annotations

import asyncio
import functools
import json
import os
import re
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("WORKSPACE", ROOT.parents[1])) / "downloads" / "kofiu-v30"
ARGS = sys.argv[1:]
BASE = ARGS[ARGS.index("--base") + 1] if "--base" in ARGS else None
if "--out" in ARGS:
    OUT = Path(ARGS[ARGS.index("--out") + 1])

passed, failed = 0, []


def check(name, cond, detail=""):
    global passed
    if cond:
        passed += 1
        print(f"  ✓ {name}")
    else:
        failed.append(name)
        print(f"  ✗ {name}  {detail}")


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


# ── 1. 정적 ────────────────────────────────────────────────────────────────
def static_checks():
    print("\n[1] 정적 — 무대 마크업 · 4단계 배선 · 심사기준 카드 · 외부 전송 0건")
    idx = (ROOT / "harness" / "index.html").read_text(encoding="utf-8")
    sr = (ROOT / "harness" / "assets" / "showreel.js").read_text(encoding="utf-8")
    mis = (ROOT / "harness" / "assets" / "missions.js").read_text(encoding="utf-8")

    check("상단 시연 버튼 3곳 — 히어로·내비·심사기준", all(f'id="{i}"' in idx for i in
          ("srStart", "srStartNav", "srStartPanel")))
    check("버튼 문구 「🎬 30초 자동 시연」", idx.count("🎬 30초 자동 시연") >= 2)
    need = ("srStage", "srLive", "srTimer", "srBytes", "srReq", "srClose", "srSteps",
            "srStep1", "srStep2", "srStep3", "srStep4",
            "srVal1", "srVal2", "srVal3", "srVal4",
            "srPrev", "srPvName", "srPvSig", "srPvFrame", "srPvDl", "srFoot", "srAgain", "srBar")
    check("무대 마크업 23개 id", all(f'id="{i}"' in idx for i in need),
          [i for i in need if f'id="{i}"' not in idx])
    check("무대는 기본 숨김(hidden) · 닫기·다시 실행 버튼",
          'class="sr-stage" id="srStage" role="region" aria-label="30초 자동 시연" hidden' in idx
          and 'id="srClose"' in idx and 'id="srAgain" type="button" hidden' in idx)
    check("4단계 문구 — 로드·마스킹·경보·공문서",
          all(t in idx for t in ("6개 기관 엑셀 52건 로드", "0바이트 개인정보 마스킹",
                                 "R1~R13 23건 경보 탐지", "STR 공문서(.doc) 미리보기")))
    check("showreel.js 연결 — analyzer·masker·missions 뒤",
          idx.index('<script src="assets/showreel.js') > idx.index('<script src="assets/analyzer.js')
          and idx.index('<script src="assets/showreel.js') > idx.index('<script src="assets/masker.js')
          and idx.index('<script src="assets/showreel.js') > idx.index('<script src="assets/missions.js'))
    check("1.2초 스텝 간격 · 4단계 실행 함수", "MIN_STEP = 1200" in sr
          and all(f"function step{i}" in sr for i in (1, 2, 3, 4)))
    check("무대 실측값만 읽음 — #anSix·#mkSample·#mkRun·docReport",
          all(t in sr for t in ('el("anSix")', 'el("mkSample")', 'el("mkRun")', "docReport()")))
    bad = re.findall(r"(?:fetch|XMLHttpRequest|sendBeacon)\(\s*[\"']https?://", sr)
    check("시연 엔진 외부 전송 코드 0건", not bad, bad[:2])
    check("시연 중 미션 알림·도크 숨김(body.sr-on) · 미션 일시정지 배선",
          "body.sr-on .ms-dock{display:none}" in idx and "body.sr-on .ms-toast{display:none}" in idx
          and "pause: pause, resume: resume" in mis and "function pause()" in mis)
    check("wcag — 무대 role·aria-live·iframe sandbox",
          'role="region" aria-label="30초 자동 시연"' in idx and 'aria-live="polite"' in idx
          and 'id="srPvFrame" title="STR 공문서(.doc) 미리보기" sandbox' in idx)

    check("심사기준 섹션 — 히어로 아래(#criteria < #what)",
          'id="criteria"' in idx and idx.index('id="criteria"') < idx.index('id="what"'))
    check("심사기준 카드 4개", len(re.findall(r'<article class="crit-card">', idx)) == 4)
    check("4대 기준 이름 — 문제인식·구현·완성도·확산",
          all(f"<b>{k}</b>" in idx for k in ("문제인식", "구현", "완성도", "확산")))
    nums = ("1,084,143건", "0 B", "417/417", "0.31초", "13", "7", "3종 ZIP", "120분",
            "5종", "9건→3경보", "2만 건")
    check("실측 수치 표기", all(n in idx for n in nums), [n for n in nums if n not in idx])
    links = ('href="#analyzer"', 'href="#masker"', 'href="#missions"',
             'href="../presenter/"', 'href="#resources"', 'href="#anLens"',
             'href="docs-EXTENDING_FOR_YOUR_AGENCY.html"')
    check("바로가기 링크 — 분석기·마스킹·미션·큐시트·패키지·프리셋·확장 가이드",
          all(l in idx for l in links), [l for l in links if l not in idx])
    check("심사기준 섹션 안에 시연 시작 버튼", 'id="srStartPanel"' in idx
          and idx.index('id="srStartPanel"') < idx.index("<main>"))


# ── 2. 자동 시연 1920 ──────────────────────────────────────────────────────
async def showreel_1920(browser, base):
    print("\n[2] 자동 시연(1920) — 원클릭 → 4단계 실측 실행")
    ctx = await browser.new_context(viewport={"width": 1920, "height": 1080}, accept_downloads=True)
    page = await ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    await page.goto(f"{base}/harness/", wait_until="load")
    await page.wait_for_timeout(800)

    check("무대 처음엔 숨김", await page.eval_on_selector("#srStage", "e=>e.hidden"))
    check("히어로 버튼 라벨", "30초 자동 시연" in (await page.inner_text("#srStart")))
    await page.screenshot(path=str(OUT / "v30-hero-1920.png"))

    crit = await page.query_selector("#criteria")
    await crit.screenshot(path=str(OUT / "v30-criteria-1920.png"))
    cards = await page.eval_on_selector_all(".crit-card", "e=>e.length")
    check("심사기준 카드 4개 렌더", cards == 4, cards)
    inside = await page.evaluate("""() => Array.from(document.querySelectorAll('.crit-card')).every(e => {
        const r = e.getBoundingClientRect(); return r.left >= -1 && r.right <= innerWidth + 1; })""")
    check("심사기준 카드가 화면 폭 안(1920)", inside)

    t0 = time.time()
    await page.click("#srStart")
    await page.wait_for_timeout(300)
    check("원클릭 → 무대 표시", not await page.eval_on_selector("#srStage", "e=>e.hidden"))
    st = None
    for _ in range(140):
        await page.wait_for_timeout(250)
        st = await page.evaluate("window.KOFIU_SHOWREEL.state()")
        if st["finished"]:
            break
    dt = time.time() - t0
    check(f"4단계 완주 · 30초 이내({dt:.1f}초)", bool(st and st["finished"]) and dt <= 30, dt)
    check("단계별 완료 4/4", bool(st) and st["done"] == [True, True, True, True], st and st["done"])
    v = (st or {}).get("values", ["", "", "", ""])
    check("① 52건 · 6개 파일", "52건" in v[0] and "6개 파일" in v[0], v[0])
    check("② 마스킹 건수 · 외부 요청 0건", re.search(r"\d+건 치환", v[1]) and "외부 요청 0건" in v[1], v[1])
    check("③ 23경보 · 위험도 100 · R1b 조문", "23경보" in v[2] and "위험도 100" in v[2] and "R1b" in v[2], v[2])
    check("④ 공문서 KB · 실증 서명", "KB" in v[3] and "KOFIU-0B-" in v[3], v[3])
    check("무대 카운터 — 외부 전송 0 B", "0 B" in (await page.inner_text("#srBytes"))
          and "외부 요청 0건" in (await page.inner_text("#srReq")))
    check("타이머 표시", "s" in (await page.inner_text("#srTimer")))

    # 결과가 실제 화면 상태와 같은가
    an = await page.evaluate("(()=>{const s=KOFIU_ANALYZER.state();return {tx:s.tx.length, al:s.alerts.length, risk:s.risk.score}})()")
    mk = await page.evaluate("(()=>{const s=KOFIU_MASKER.state();return s.result?{total:s.result.total} : null})()")
    net = await page.evaluate("KOFIU_0B.snapshot().net")
    check("분석기 실제 상태 52건 · 23경보 · 위험도 100", an == {"tx": 52, "al": 23, "risk": 100}, an)
    check("마스킹 실제 결과 49건", bool(mk) and mk["total"] == 49, mk)
    check("0B 실측 — 외부 전송 0바이트 · 외부 요청 0건", net["bytes"] == 0 and net["ext"] == 0, net)
    check("R1b 근거 조문이 실제로 펼쳐짐", await page.evaluate("!!document.querySelector('#anAlerts .legal-row')"))

    check("④ 미리보기 패널 표시", not await page.eval_on_selector("#srPrev", "e=>e.hidden"))
    srcdoc = await page.evaluate("(()=>{const f=document.getElementById('srPvFrame');return (f.srcdoc||'').length})()")
    check(".doc 미리보기 본문 렌더(>4KB)", srcdoc > 4000, srcdoc)
    check("미리보기 파일명 표시", ".doc" in (await page.inner_text("#srPvName")),
          await page.inner_text("#srPvName"))
    check("내려받기 버튼 노출", await page.is_visible("#srPvDl"))

    await page.screenshot(path=str(OUT / "v30-stage-1920.png"))
    stage = await page.query_selector("#srStage")
    await stage.screenshot(path=str(OUT / "v30-stage-panel-1920.png"))

    async with page.expect_download() as dl:
        await page.click("#srPvDl")
    d = await dl.value
    check(".doc 내려받기 — 붙임 공문서", d.suggested_filename.endswith(".doc"), d.suggested_filename)

    ov = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("가로 넘침 0 (1920, 실행 후)", ov <= 0, ov)
    check("콘솔 오류 0 (1920)", not errs, errs[:3])

    # ── 3. 수동 조작 유지 ──
    print("\n[3] 수동 조작 유지 — 무대를 닫아도 원래 버튼이 그대로 동작")
    await page.click("#srClose")
    await page.wait_for_timeout(200)
    check("닫기 → 무대 숨김", await page.eval_on_selector("#srStage", "e=>e.hidden"))
    await page.click("#anReset")
    await page.wait_for_timeout(400)
    check("분석기 초기화", await page.evaluate("KOFIU_ANALYZER.state().tx.length") == 0)
    await page.click("#anSix")
    for _ in range(60):
        await page.wait_for_timeout(200)
        if await page.evaluate("(()=>{const s=KOFIU_ANALYZER.state();return s.tx.length===52&&s.alerts.length===23})()"):
            break
    check("수동 「6개 기관 통합 시연」 그대로 동작", await page.evaluate("KOFIU_ANALYZER.state().alerts.length") == 23)
    await page.click("#tourStart")
    await page.wait_for_timeout(500)
    check("1분 투어도 그대로 열림", not await page.eval_on_selector("#tourBar", "e=>e.hidden"))
    await page.click("#tourClose")
    check("콘솔 오류 0 (수동 조작)", not errs, errs[:3])
    await ctx.close()


# ── 4·5. 390 ──────────────────────────────────────────────────────────────
async def mobile_390(browser, base):
    print("\n[4] 심사기준 패널(390) — 1열 카드 · 화면 폭 안")
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    page = await ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    await page.goto(f"{base}/harness/#criteria", wait_until="load")
    await page.wait_for_timeout(700)
    cards = await page.evaluate("""() => Array.from(document.querySelectorAll('.crit-card')).map(e => {
        const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; })""")
    check("심사기준 카드 4개 · 화면 폭 안", len(cards) == 4
          and all(l >= -1 and r <= 391 for l, r in cards), cards)
    crit = await page.query_selector("#criteria")
    await crit.screenshot(path=str(OUT / "v30-criteria-390.png"))
    ov0 = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("가로 넘침 0 (390, 실행 전)", ov0 <= 0, ov0)

    print("\n[5] 자동 시연(390) — 무대 화면 안 · 넘침 0 · 4단계 완주")
    t0 = time.time()
    await page.click("#srStart")
    await page.wait_for_timeout(400)
    box = await page.evaluate("""() => { const r = document.getElementById('srStage').getBoundingClientRect();
        return {l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top),
                b: Math.round(r.bottom), w: innerWidth, h: innerHeight}; }""")
    check("무대가 화면 안(390)", box["l"] >= -1 and box["r"] <= box["w"] + 1 and box["b"] <= box["h"] + 1, box)
    ov1 = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("가로 넘침 0 (390, 실행 중)", ov1 <= 0, ov1)
    await page.screenshot(path=str(OUT / "v30-stage-run-390.png"))

    st = None
    for _ in range(140):
        await page.wait_for_timeout(250)
        st = await page.evaluate("window.KOFIU_SHOWREEL.state()")
        if st["finished"]:
            break
    dt = time.time() - t0
    check(f"4단계 완주(390) · 30초 이내({dt:.1f}초)", bool(st and st["finished"]) and dt <= 30, dt)
    check("단계별 완료 4/4 (390)", bool(st) and st["done"] == [True, True, True, True], st and st["done"])
    check("미리보기 표시(390)", bool(st and st["preview"]))
    rows = await page.evaluate("""() => Array.from(document.querySelectorAll('.sr-step')).map(e => {
        const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; })""")
    check("4단계 카드가 화면 폭 안(390)", all(l >= -1 and r <= 391 for l, r in rows), rows)
    ov2 = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("가로 넘침 0 (390, 실행 후)", ov2 <= 0, ov2)
    await page.screenshot(path=str(OUT / "v30-stage-390.png"))
    check("콘솔 오류 0 (390)", not errs, errs[:3])
    await ctx.close()


def serve():
    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def main():
    print("=" * 66)
    print(" KoFIU 포털 v30 QA — 🎬 30초 원클릭 자동 시연 · 📊 4대 심사기준 패널")
    print("=" * 66)
    prep_browser_libs()
    OUT.mkdir(parents=True, exist_ok=True)
    static_checks()
    from playwright.async_api import async_playwright
    srv, base = None, BASE
    if base is None:
        srv, base = serve()
    base = base.rstrip("/")

    async def run():
        async with async_playwright() as pw:
            browser = await pw.chromium.launch()
            await showreel_1920(browser, base)
            await mobile_390(browser, base)
            await browser.close()

    asyncio.run(run())
    if srv:
        srv.shutdown()
    print("\n" + "=" * 66)
    if failed:
        print(f"❌ 실패 {len(failed)}건 / 통과 {passed}건")
        for f in failed:
            print("   -", f)
        return 1
    print(f"✅ 전체 통과 — {passed}검사 · 산출물 {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
