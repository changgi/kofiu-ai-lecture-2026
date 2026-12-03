#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""포털 v20 QA — 통합 검색 · 1분 도구 추천기 · 레이아웃 (데스크톱 1920×1080 / 모바일 390×844).

    python3 qa_portal_v20.py                     # 로컬 서버를 띄워 자체 점검
    python3 qa_portal_v20.py --base http://127.0.0.1:8899 --out downloads/kofiu-v20-search-recommender

점검
  1. 정적 인덱스(assets/search-index.js)의 모든 이동 주소가 실제 파일·앵커로 존재
  2. 두 뷰포트: 가로 넘침 0 · 11px 미만 글자 0 · 콘솔·페이지 오류 0
  3. 검색: Ctrl+K·/ 단축키, 즉시 필터, 결과 링크 정확성, Esc 닫기, 입력 중 네트워크 요청 0건
  4. 추천기: 3×3×2 = 18조합 전부 제목·주의·바로가기 생성, 네트워크 요청 0건
  5. 스크린샷 저장
"""
from __future__ import annotations

import functools
import json
import os
import re
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent.parent / "downloads" / "kofiu-v20-search-recommender"
ARGS = sys.argv[1:]
BASE = None
if "--base" in ARGS:
    BASE = ARGS[ARGS.index("--base") + 1]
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


# ── 1. 정적 인덱스 링크 검증 (브라우저 없이) ────────────────────────────────
def check_index_links():
    js = (ROOT / "assets" / "search-index.js").read_text(encoding="utf-8")
    items = [json.loads(m.group(1)) for m in re.finditer(r"^\s+(\{.*\}),$", js, re.M)]
    check("인덱스 항목 100개 이상", len(items) >= 100, len(items))
    cats = {}
    for it in items:
        cats[it["c"]] = cats.get(it["c"], 0) + 1
    check("장표 24개", cats.get("slide") == 24, cats)
    check("도구·용어 40개 이상", cats.get("term", 0) >= 40, cats.get("term"))
    check("PDF·ZIP 자료 포함", cats.get("doc", 0) >= 5, cats.get("doc"))

    bad, checked = [], 0
    for it in items:
        u = it["u"]
        path, _, frag = u.partition("#")
        if not path:                                  # 같은 페이지 앵커 (#course 등)
            path = "index.html"
        target = ROOT / path
        if target.is_dir() or path.endswith('/'):
            target = target / 'index.html'
        if not target.is_file():
            bad.append(f"{u} (파일 없음)")
            continue
        checked += 1
        if frag:
            html = target.read_text(encoding="utf-8", errors="ignore")
            if re.fullmatch(r"p\d+", frag) and target.name == "lecture_deck.html":   # 웹 덱은 JS 해시 라우팅
                n = int(frag[1:])
                if not (1 <= n <= html.count('class="slide')):
                    bad.append(f"{u} (장표 번호 범위 밖)")
                continue
            if re.fullmatch(r"p\d+", frag) and target.name == "index.html" and target.parent.name == "prompts":
                # 실무 프롬프트 빌더도 JS 해시 라우팅 — 데이터 파일의 템플릿 id로 확인
                pdata = (ROOT / "assets" / "prompts-data.js").read_text(encoding="utf-8", errors="ignore")
                if f'id: "{frag}"' not in pdata:
                    bad.append(f"{u} (템플릿 id 없음)")
                continue
            if f'id="{frag}"' not in html and f"id='{frag}'" not in html:
                bad.append(f"{u} (앵커 없음)")
    check(f"인덱스 이동 주소 {checked}개 전부 실제 파일·앵커", not bad, bad[:5])
    return len(items)


# ── 2. 브라우저 점검 ────────────────────────────────────────────────────────
METRICS = """() => {
  const de = document.documentElement;
  let small = 0, smallSample = [];
  document.querySelectorAll('body *').forEach(el => {
    if (!el.offsetParent && getComputedStyle(el).position !== 'fixed') return;
    const st = getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) return;
    const own = Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) return;
    const fs = parseFloat(st.fontSize);
    if (fs && fs < 11) { small++; if (smallSample.length < 4) smallSample.push((el.textContent||'').trim().slice(0,24) + ' @' + fs); }
  });
  let over = [];
  document.querySelectorAll('body *').forEach(el => {
    const r = el.getBoundingClientRect();
    const st = getComputedStyle(el);
    if (r.width > 0 && st.position !== 'fixed' && (r.right > de.clientWidth + 1 || r.left < -1)) {
      if (over.length < 4) over.push((el.className || el.tagName).toString().slice(0, 40));
    }
  });
  return { scrollW: de.scrollWidth, clientW: de.clientWidth, small: small, smallSample: smallSample, over: over };
}"""


def prep_browser_libs():
    """샌드박스에 미리 풀린 브라우저 의존 라이브러리 경로를 잡는다."""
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


async def run_browser(use_base):
    prep_browser_libs()
    from playwright.async_api import async_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    errors, net = [], []

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        for label, vp, shot in (("데스크톱", {"width": 1920, "height": 1080}, "desktop"),
                                ("모바일", {"width": 390, "height": 844}, "mobile")):
            ctx = await browser.new_context(viewport=vp, device_scale_factor=1)
            page = await ctx.new_page()
            page.on("pageerror", lambda e: errors.append(f"{label} pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"{label} console: {m.text}") if m.type == "error" else None)
            await page.goto(use_base + "/index.html", wait_until="load")
            await page.wait_for_timeout(500)

            m = await page.evaluate(METRICS)
            check(f"{label} 가로 넘침 0", m["scrollW"] <= m["clientW"] + 1, f"{m['scrollW']} vs {m['clientW']} {m['over']}")
            check(f"{label} 11px 미만 글자 0", m["small"] == 0, m["smallSample"])
            await page.screenshot(path=str(OUT / f"v20-{shot}-top.png"))

            # ── 검색 ─────────────────────────────────────────────
            net.clear()
            page.on("request", lambda r: net.append(r.url) if r.method != "GET" else None)
            await page.evaluate("window.__dataReq0 = performance.getEntriesByType('resource')"
                                ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
            if label == "모바일":
                await page.click("#searchBtn")
            else:
                await page.keyboard.press("Control+k")
            await page.wait_for_timeout(250)
            opened = await page.evaluate("document.getElementById('searchPanel').classList.contains('open')")
            check(f"{label} 단축키로 검색 열림", opened)
            focused = await page.evaluate("document.activeElement && document.activeElement.id")
            check(f"{label} 입력창 포커스", focused == "siteSearch", focused)
            idle = await page.evaluate("(() => { const c = document.getElementById('spChips');"
                                       " return {hidden: c.hidden, display: getComputedStyle(c).display,"
                                       " buttons: c.querySelectorAll('button').length} })()")
            check(f"{label} 빈 입력 → 자주 찾는 검색어 노출", idle["buttons"] >= 6 and idle["display"] != "none", idle)
            await page.screenshot(path=str(OUT / f"v20-{shot}-search-idle.png"))

            await page.fill("#siteSearch", "마스킹")
            await page.wait_for_timeout(220)
            res = await page.evaluate("""() => ({
              heads: [...document.querySelectorAll('#spList a')].slice(0,4).map(a => ({
                 badge: a.querySelector('.sp-badge').innerText, title: a.querySelector('.sp-t').innerText,
                 href: a.getAttribute('href')})),
              count: document.getElementById('spCount').innerText,
              chipsHidden: document.getElementById('spChips').hidden})""")
            check(f"{label} '마스킹' 즉시 결과", len(res["heads"]) >= 2, res["count"])
            check(f"{label} 결과에 #masker 이동 링크", any("harness/#masker" in h["href"] for h in res["heads"]), res["heads"][:2])
            check(f"{label} 결과 개수 표시", "결과" in res["count"], res["count"])
            check(f"{label} 결과 표시 중 검색어 칩 숨김", res["chipsHidden"], res["count"])
            await page.screenshot(path=str(OUT / f"v20-{shot}-search.png"))

            await page.fill("#siteSearch", "브라우저 유즈")
            await page.wait_for_timeout(200)
            s18 = await page.evaluate("""() => [...document.querySelectorAll('#spList a')]
                 .map(a => ({b: a.querySelector('.sp-badge').innerText, h: a.getAttribute('href'), t: a.querySelector('.sp-t').innerText}))""")
            check(f"{label} '브라우저 유즈' → S18 장표 포함",
                  any(x["b"] == "S18" and "lecture_deck.html#p18" in x["h"] for x in s18), s18[:3])

            await page.fill("#siteSearch", "zzz없는말")
            await page.wait_for_timeout(180)
            empty = await page.evaluate("(() => { const e=document.getElementById('spEmpty'); return {shown: !e.hidden, text: e.innerText.slice(0,40)} })()")
            check(f"{label} 없는 말 → 빈 결과 안내", empty["shown"], empty)

            await page.keyboard.press("Escape")
            await page.wait_for_timeout(150)
            closed = await page.evaluate("!document.getElementById('searchPanel').classList.contains('open')")
            check(f"{label} Esc로 닫힘", closed)
            data_req = await page.evaluate("performance.getEntriesByType('resource')"
                                           ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
            check(f"{label} 검색 중 fetch·XHR 0건", data_req == 0 and len(net) == 0, f"fetch {data_req} / POST {net[:2]}")

            # '/' 단축키 (입력창 밖에서)
            if label == "데스크톱":
                await page.keyboard.press("Escape")
                await page.click("h1")
                await page.keyboard.press("/")
                await page.wait_for_timeout(150)
                ok = await page.evaluate("document.activeElement && document.activeElement.id === 'siteSearch'"
                                          " && document.getElementById('searchPanel').classList.contains('open')")
                check("'/' 단축키로 검색 열림", ok)
                await page.keyboard.press("Escape")

                # 검색 결과 클릭 → 실제 이동
                await page.keyboard.press("Control+k")
                await page.fill("#siteSearch", "무전송 분석기")
                await page.wait_for_timeout(200)
                href = await page.evaluate("document.querySelector('#spList a').getAttribute('href')")
                await page.click("#spList a", no_wait_after=True)
                try:
                    await page.wait_for_url("**/harness/**", timeout=8000)
                    moved = True
                except Exception:
                    moved = False
                check("결과 클릭 → 하네스 페이지 이동", moved, href)
                await page.goto(use_base + "/index.html", wait_until="load")
                await page.wait_for_timeout(400)

            # ── 추천기 ───────────────────────────────────────────
            net.clear()
            await page.evaluate("window.__dataReq1 = performance.getEntriesByType('resource')"
                                ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
            combos = []
            for sec in ("public", "internal", "isolated"):
                for job in ("doc", "xls", "web"):
                    for env in ("nocode", "cli"):
                        await page.evaluate("""([s,j,e]) => {
                          document.querySelector(`input[name=fsec][value=${s}]`).click();
                          document.querySelector(`input[name=fjob][value=${j}]`).click();
                          document.querySelector(`input[name=fenv][value=${e}]`).click();
                        }""", [sec, job, env])
                        r = await page.evaluate("""() => ({
                          title: (document.querySelector('#fOut h3')||{}).innerText || '',
                          steps: document.querySelectorAll('#fOut .f-step').length,
                          warns: document.querySelectorAll('#fOut .f-warn li').length,
                          links: document.querySelectorAll('#fOut .f-links a').length,
                          primary: (document.querySelector('#fOut .f-links a.primary')||{}).getAttribute
                                     ? document.querySelector('#fOut .f-links a.primary').getAttribute('href') : ''})""")
                        combos.append({"sec": sec, "job": job, "env": env, **r})
            bad = [c for c in combos if not c["title"] or c["steps"] < 3 or c["warns"] < 2 or c["links"] < 3]
            check("18조합 전부 제목·단계·주의·바로가기 생성", len(combos) == 18 and not bad, bad[:2])
            titles = {c["title"] for c in combos}
            check("조합별 제목 구분(중복 없음)", len(titles) >= 16, len(titles))
            data_req2 = await page.evaluate("performance.getEntriesByType('resource')"
                                            ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
            check("추천기 조작 중 fetch·XHR 0건", data_req2 == 0 and len(net) == 0, f"fetch {data_req2} / POST {net[:2]}")

            # 대표 조합으로 스크린샷 (개인정보·망분리 × 엑셀 × 노코드)
            await page.evaluate("""() => {
              document.querySelector('input[name=fsec][value=isolated]').click();
              document.querySelector('input[name=fjob][value=xls]').click();
              document.querySelector('input[name=fenv][value=nocode]').click();
              document.getElementById('tool-finder').scrollIntoView();
            }""")
            await page.wait_for_timeout(400)
            await page.locator("#tool-finder").screenshot(path=str(OUT / f"v20-{shot}-finder.png"))
            finder_box = await page.evaluate("""() => { const r = document.querySelector('.f-grid').getBoundingClientRect();
                return {w: Math.round(r.width), h: Math.round(r.height)} }""")
            check(f"{label} 추천기 카드 렌더", finder_box["w"] > 200 and finder_box["h"] > 200, finder_box)
            await ctx.close()

        await browser.close()
    check("콘솔·페이지 오류 0건", not errors, errors[:3])


def main():
    n = check_index_links()
    global BASE
    httpd = None
    if not BASE:
        class Quiet(SimpleHTTPRequestHandler):
            def log_message(self, *a, **k):
                pass

        handler = functools.partial(Quiet, directory=str(ROOT))
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        BASE = f"http://127.0.0.1:{httpd.server_address[1]}"
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

    import asyncio
    asyncio.run(run_browser(BASE))
    if httpd:
        httpd.shutdown()

    print()
    if failed:
        print(f"❌ 실패 {len(failed)} / 통과 {passed} — {failed}")
        return 1
    print(f"✅ 포털 v20 QA 통과 (인덱스 {n}항목 · 검사 {passed}개)")
    print(f"   스크린샷: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
