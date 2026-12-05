#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qa_plan.py — 📝 현업 AI 적용 계획서(.doc) 생성기 검증

    python3 tools/qa_plan.py                       # 로컬 서버를 띄워 자체 점검
    python3 tools/qa_plan.py --base https://kofiu.archives.ai.kr --out downloads/kofiu-plan-live

점검
  1. 섹션·내비·스크립트 배선 (#plan · assets/plan.js)
  2. 두 뷰포트(1920×1080 / 390×844): 가로 넘침 0 · 콘솔·페이지 오류 0
  3. 부서 5종 전환 → 추천 조합·적용 목표·4주 계획이 문서에 반영
  4. 데이터 등급 A/B/C → 체크리스트 문구가 등급에 맞게 바뀜
  5. 프롬프트 4개 상한 · 과제 0건이면 발급 차단
  6. .doc 내려받기 → UTF-8 BOM · WordML 파싱 · 표 폭 합 9638 · 필수 6개 절
  7. 한글용 .doc → BOM · HTML · 필수 절
  8. 생성 중 fetch·XHR·POST 0건 (0바이트)
  9. 스크린샷 저장
"""
from __future__ import annotations

import asyncio
import functools
import os
import re
import sys
import threading
import xml.etree.ElementTree as ET
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent.parent / "downloads" / "kofiu-plan"
ARGS = sys.argv[1:]
BASE = None
if "--base" in ARGS:
    BASE = ARGS[ARGS.index("--base") + 1].rstrip("/")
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
    for base in (os.environ.get("KOFIU_BROWSER_LIBS"), os.path.expanduser("~/.libs"), "/workspace/.libs",
                 "/workspace/.libs/chromerun"):
        if not base or not os.path.isdir(base):
            continue
        for sub in ("", "sys", "nspr", "nss"):
            p = os.path.join(base, sub, "usr", "lib", "x86_64-linux-gnu") if sub else base
            if os.path.isdir(p):
                parts.append(p)
    if parts:
        os.environ["LD_LIBRARY_PATH"] = ":".join(parts + [os.environ.get("LD_LIBRARY_PATH", "")])


def serve():
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


METRICS = """() => {
  const de = document.documentElement;
  const over = [];
  document.querySelectorAll('#plan *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 1 || r.left < -1)) {
      if (over.length < 4) over.push((el.className || el.tagName).toString().slice(0, 40));
    }
  });
  return {scrollW: de.scrollWidth, clientW: de.clientWidth, over: over};
}"""

W = "{http://schemas.microsoft.com/office/word/2003/wordml}"


def doc_checks(raw: bytes, label: str):
    check(f"{label} UTF-8 BOM", raw[:3] == b"\xef\xbb\xbf", raw[:6])
    try:
        root = ET.fromstring(raw)
        ok = True
    except Exception as e:  # noqa: BLE001
        root, ok = None, False
        check(f"{label} WordML 파싱", False, e)
    if not ok:
        return
    check(f"{label} WordML 파싱", True)
    tables = root.iter(W + "tbl")
    widths, n = [], 0
    for t in tables:
        n += 1
        cols = [int(c.get(W + "w")) for c in t.iter(W + "gridCol")]
        widths.append(sum(cols))
    check(f"{label} 표 6개 이상", n >= 6, n)
    check(f"{label} 표 폭 합 9638", all(w == 9638 for w in widths), widths)
    text = "".join(root.itertext())
    for needle in ("현업 AI 적용 계획서", "1. 적용 목표", "2. 우선 적용 과제", "3. 보안 준수 체크리스트",
                   "4. 4주 실행 계획", "5. 성과 측정", "6. 유의사항", "망분리", "원문 외부 미전송",
                   "개인정보 마스킹", "UTF-8 BOM"):
        check(f"{label} 문구 «{needle}»", needle in text)


async def run(base):
    prep_browser_libs()
    from playwright.async_api import async_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    errors, posts = [], []

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        for label, vp, shot in (("데스크톱", {"width": 1920, "height": 1080}, "desktop"),
                                ("모바일", {"width": 390, "height": 844}, "mobile")):
            ctx = await browser.new_context(viewport=vp, device_scale_factor=1, accept_downloads=True)
            page = await ctx.new_page()
            page.on("pageerror", lambda e: errors.append(f"{label} pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"{label} console: {m.text}") if m.type == "error" else None)
            page.on("request", lambda r: posts.append(r.url) if r.method not in ("GET", "HEAD") else None)
            await page.goto(base + "/harness/", wait_until="load")
            await page.wait_for_timeout(700)

            await page.evaluate("() => { const y = document.getElementById('plan').getBoundingClientRect().top"
                                " + window.scrollY; window.scrollTo({top: y, behavior: 'instant'}); }")
            await page.wait_for_timeout(900)
            vis = await page.evaluate("parseFloat(getComputedStyle(document.querySelector('.pl-form')).opacity)")
            check(f"{label} 폼 표시(스크롤 후)", vis >= 0.9, vis)
            await page.evaluate("document.querySelector('.pl-paperwrap').scrollIntoView({behavior: 'instant'})")
            await page.wait_for_timeout(900)
            pvis = await page.evaluate("parseFloat(getComputedStyle(document.querySelector('.pl-paperwrap')).opacity)")
            check(f"{label} 미리보기 표시(스크롤 후)", pvis >= 0.9, pvis)

            check(f"{label} 섹션 #plan", await page.locator("#plan").count() == 1)
            counts = await page.evaluate("""() => ({
              dept: document.querySelectorAll('#plDept [data-dept]').length,
              grade: document.querySelectorAll('#plGrade [data-grade]').length,
              flows: document.querySelectorAll('#plFlows [data-flow]').length,
              prompts: document.querySelectorAll('#plPrompts [data-prompt]').length})""")
            check(f"{label} 부서 5·등급 3·흐름 3·프롬프트 12", counts["dept"] == 5 and counts["grade"] == 3
                  and counts["flows"] == 3 and counts["prompts"] == 12, counts)

            m = await page.evaluate(METRICS)
            check(f"{label} 가로 넘침 0", m["scrollW"] <= m["clientW"] + 1, f"{m['scrollW']} vs {m['clientW']} {m['over']}")
            prev = await page.inner_text("#plPaper")
            check(f"{label} 미리보기 기본 문서", "현업 AI 적용 계획서" in prev and "4주 실행 계획" in prev)
            await page.locator("#plan").screenshot(path=str(OUT / f"plan-{shot}.png"))

            # ── 부서 5종 전환 ──────────────────────────────────────
            dept_ok = True
            for key, label_kr in (("review", "심사분석"), ("policy", "기획·조정"), ("legal", "법무·규제"),
                                  ("it", "정보화·데이터"), ("admin", "일반행정")):
                await page.click(f'#plDept [data-dept="{key}"]')
                await page.wait_for_timeout(80)
                body = await page.inner_text("#plPaper")
                n_tasks = await page.evaluate("window.KOFIU_PLAN.data().tasks.length")
                one = label_kr in body and "4주 실행 계획" in body and n_tasks >= 2
                dept_ok = dept_ok and one
                if not one:
                    check(f"{label} 부서 {key} 전환", False, f"tasks={n_tasks}")
            check(f"{label} 부서 5종 전환 → 추천 조합·문서 반영", dept_ok)

            # ── 등급 3종 ──────────────────────────────────────────
            g_ok = True
            for gkey, needle in (("A", "클라우드 AI로 전송하지 않습니다"),
                                 ("B", "마스킹과 부서 승인"),
                                 ("C", "출처와 시행일")):
                await page.click(f'#plGrade [data-grade="{gkey}"]')
                await page.wait_for_timeout(60)
                body = await page.inner_text("#plPaper")
                g_ok = g_ok and needle in body
            check(f"{label} 등급 A/B/C → 체크리스트 문구 전환", g_ok)

            # ── 프롬프트 4개 상한 ────────────────────────────────
            await page.click('#plDept [data-dept="policy"]')
            await page.wait_for_timeout(80)
            current = await page.evaluate("window.KOFIU_PLAN.state().prompts")
            prompts = await page.evaluate("""() => [...document.querySelectorAll('#plPrompts [data-prompt]')].map(b => b.dataset.prompt)""")
            for p in prompts:
                if p in current:
                    continue
                await page.click(f'#plPrompts [data-prompt="{p}"]')
                await page.wait_for_timeout(40)
            sel = await page.evaluate("window.KOFIU_PLAN.state().prompts.length")
            warned = await page.evaluate("document.getElementById('plMsg').classList.contains('warn')")
            check(f"{label} 프롬프트 4개 상한 · 안내", sel == 4 and warned, f"sel={sel} warn={warned}")

            # ── 과제 0건이면 발급 차단 ───────────────────────────
            await page.evaluate("""() => {
              document.querySelectorAll('#plFlows [data-flow][aria-pressed=true]').forEach(b => b.click());
              document.querySelectorAll('#plPrompts [data-prompt][aria-pressed=true]').forEach(b => b.click());
            }""")
            await page.wait_for_timeout(80)
            empty = await page.evaluate("window.KOFIU_PLAN.data().tasks.length")
            blocked = await page.evaluate("window.KOFIU_PLAN.issueWml() === null")
            check(f"{label} 과제 0건 → 발급 차단", empty == 0 and blocked, f"tasks={empty} blocked={blocked}")

            # ── 원래 조합으로 되돌리고 .doc 내려받기 ─────────────
            await page.click('#plDept [data-dept="review"]')
            await page.wait_for_timeout(100)
            await page.fill("#plDeptName", "심사분석과")
            await page.fill("#plAuthor", "홍길동")

            net_before = await page.evaluate("performance.getEntriesByType('resource')"
                                             ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
            async with page.expect_download(timeout=20000) as dl_info:
                await page.click("#plDoc")
            dl = await dl_info.value
            fname = dl.suggested_filename
            path = OUT / f"plan-{shot}.doc"
            await dl.save_as(str(path))
            raw = path.read_bytes()
            check(f"{label} .doc 파일명·확장자", fname.endswith(".doc") and "현업AI적용계획서" in fname, fname)
            doc_checks(raw, f"{label} .doc")
            net_after = await page.evaluate("performance.getEntriesByType('resource')"
                                            ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
            check(f"{label} 생성 중 fetch·XHR 0건", net_after == net_before, f"{net_before}→{net_after}")

            # ── 한글용 .doc ──────────────────────────────────────
            async with page.expect_download(timeout=20000) as dl2_info:
                await page.click("#plHwp")
            dl2 = await dl2_info.value
            hp = OUT / f"plan-{shot}-hwp.doc"
            await dl2.save_as(str(hp))
            hraw = hp.read_bytes()
            htxt = hraw.decode("utf-8-sig", "replace")
            check(f"{label} 한글용 .doc BOM", hraw[:3] == b"\xef\xbb\xbf")
            check(f"{label} 한글용 .doc HTML·charset", "<html" in htxt and "charset='utf-8'" in htxt)
            check(f"{label} 한글용 .doc 필수 절", all(x in htxt for x in ("적용 목표", "보안 준수 체크리스트", "4주 실행 계획", "망분리")))

            if label == "모바일":
                await page.locator("#plan").screenshot(path=str(OUT / f"plan-{shot}-full.png"))
            await ctx.close()

        # 데스크톱 섹션 상단 뷰포트 캡처(보고용)
        ctx = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await ctx.new_page()
        await page.goto(base + "/harness/#plan", wait_until="load")
        await page.wait_for_timeout(900)
        await page.evaluate("document.getElementById('plan').scrollIntoView()")
        await page.wait_for_timeout(400)
        await page.screenshot(path=str(OUT / "plan-desktop-viewport.png"))
        await ctx.close()
        await browser.close()

    check("콘솔·페이지 오류 0", not errors, errors[:4])
    check("POST·PUT 요청 0건", not posts, posts[:3])


def main():
    global BASE
    httpd = None
    if not BASE:
        httpd, BASE = serve()
    print(f"KoFIU 현업 AI 적용 계획서 QA — {BASE}")
    try:
        asyncio.run(run(BASE))
    finally:
        if httpd:
            httpd.shutdown()
    print(f"\n검사 {passed + len(failed)}개 · 통과 {passed} · 실패 {len(failed)}")
    if failed:
        print("실패:", ", ".join(failed[:10]))
        return 1
    print(f"산출물: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
