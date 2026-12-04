#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 포털 v23 QA — 발표자 콘솔(듀얼 창 0바이트 동기화) · #analyzer 6개 기관 통합 시연.

    python3 qa_portal_v23.py                              # 로컬 서버를 띄워 자체 점검
    python3 qa_portal_v23.py --base http://127.0.0.1:8899 --out downloads/kofiu-v23

점검
  1. 정적 — 콘솔·덱·분석기·검색 인덱스의 배선(버튼·단축키·채널 이름·폴백)과 데이터 최신성
  2. CLI 1:1 — run_full_audit.py 를 실제로 돌려 52건·23경보·R1b 가 화면 기대값과 같은지
  3. 동기화 — 덱 → 콘솔, 콘솔 → 덱, 장표 점프, 노트·글자 크기, 120분 큐시트 타이머, 런처 링크
  4. 폴백 — BroadcastChannel 을 지운 창에서도 localStorage 이벤트로 같은 이동
  5. #analyzer — 「6개 기관 통합 시연」 1클릭 → 52·23·100·R1b·자금 흐름 SVG, 기관별 1클릭
  6. 넘침·오류 — 1920×1080 · 390×844 가로 넘침 0 · 콘솔 오류 0 · POST 0건
"""
from __future__ import annotations

import asyncio
import csv
import functools
import json
import os
import re
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPOS = ROOT.parent
CLI = REPOS / "kofiu-harness" / "scripts" / "run_full_audit.py"
OUT = REPOS.parent / "downloads" / "kofiu-v23-presenter"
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


# ── 1. 정적 배선 ────────────────────────────────────────────────────────────
def static_checks():
    print("\n[1] 정적 — 콘솔 · 덱 · 분석기 · 검색 인덱스 배선")
    deck = (ROOT / "lecture_deck.html").read_text(encoding="utf-8")
    pres = (ROOT / "presenter" / "index.html").read_text(encoding="utf-8")
    data = (ROOT / "presenter" / "deck-data.js").read_text(encoding="utf-8")
    an_html = (ROOT / "harness" / "index.html").read_text(encoding="utf-8")
    an_js = (ROOT / "harness" / "assets" / "analyzer.js").read_text(encoding="utf-8")

    check("덱에 발표자 콘솔 버튼", 'id="presBtn"' in deck and "발표자 콘솔" in deck)
    check("덱 버튼에 P 단축키 표기", re.search(r'id="presBtn"[^>]*>.*?<kbd>P</kbd>', deck, re.S) is not None)
    check("덱 P 키 핸들러", "e.key==='p'||e.key==='P'" in deck and "openPresenter()" in deck)
    check("덱 채널 이름 = kofiu-deck-sync", "kofiu-deck-sync" in deck and "new BroadcastChannel(DECK_CH)" in deck)
    check("덱 localStorage 폴백", "localStorage.setItem(DECK_CH" in deck and "addEventListener('storage'" in deck)
    check("덱 → 콘솔 상태 전송(show)", "deckBroadcast();" in deck)
    check("콘솔이 콘솔 창을 열 수 있음(presenter/)", "'presenter/'" in deck)

    check("콘솔 파일 존재", (ROOT / "presenter" / "index.html").is_file())
    check("콘솔 데이터 파일 존재", (ROOT / "presenter" / "deck-data.js").is_file())
    check("콘솔 채널 이름 동일", "kofiu-deck-sync" in pres and "new BroadcastChannel(CH)" in pres)
    check("콘솔 localStorage 폴백", "addEventListener('storage'" in pres)
    check("콘솔 이전/다음 버튼", 'id="prevBtn"' in pres and 'id="nextBtn"' in pres)
    check("콘솔 장표 점프 select", 'id="jumpSel"' in pres)
    check("콘솔 발표자 노트 A-/A+", 'id="fsDown"' in pres and 'id="fsUp"' in pres)
    check("콘솔 120분 큐시트 4버튼", all(f'id="{i}"' in pres for i in ("csStart", "csPause", "csNextSeg", "csReset")))
    for href, label in (("../harness/#analyzer", "분석기"), ("../harness/#masker", "마스킹"),
                        ("../prompts/", "프롬프트"), ("../quiz/", "퀴즈"),
                        ("../harness/visual-guide.html", "시각 가이드")):
        check(f"런처 · {label}", f'href="{href}"' in pres and 'target="_blank"' in pres)
    check("콘솔 외부 요청 없음(fetch/XHR/원격 src 0)",
          not re.search(r"fetch\(|XMLHttpRequest", pres)
          and not re.search(r'(?:src|href)="https?://', pres))
    check("콘솔 모바일 대응(≤900px 단일 열)", "max-width:900px" in pres)

    n_notes = len(re.findall(r'<section class="slide', deck))
    n_data = len(re.findall(r'"notes":', data))
    check(f"콘솔 데이터 장표 {n_notes}장", n_data == n_notes, f"{n_data} vs {n_notes}")
    check("콘솔 데이터 = 덱 노트(비어 있지 않음)", data.count('"notes": ""') == 0)
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "build_presenter.py"), "--check"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    check("콘솔 데이터 최신(생성기 --check)", r.returncode == 0, (r.stdout + r.stderr).strip()[:120])

    check("분석기 통합 시연 버튼", 'id="anSix"' in an_html and "6개 기관 통합 시연" in an_html)
    check("버튼 라벨에 52건 → 23경보 · R1b", "52건 → 23경보 · R1b" in an_html)
    check("기관별 1클릭 6개", len(re.findall(r'data-sample="\d"', an_html)) == 6)
    check("분석기 1클릭 핸들러", "loadSixDemo" in an_js and 'addEventListener("click", (e) => { e.stopPropagation(); loadSixDemo(); })' in an_js
          or "loadSixDemo()" in an_js)
    check("기대값 52·23·100 고정", 'SIX_EXPECT = { tx: 52, alerts: 23, score: 100 }' in an_js)
    check("R1b 행 강조", 'tr.r1b td' in an_html and '/^R1b/i.test(String(a.rule))' in an_js)
    check("결과 배너에 CLI 1:1 문구", "run_full_audit.py와 1:1 일치" in an_js)
    check("기존 샘플 버튼 유지", 'id="anSample"' in an_html and "샘플 6종 원클릭" in an_html)

    idx = (ROOT / "assets" / "search-index.js").read_text(encoding="utf-8")
    check("검색 인덱스에 발표자 콘솔", '"presenter/"' in idx and "발표자 콘솔" in idx)
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "build_search_index.py"), "--check"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    check("검색 인덱스 최신(--check)", r.returncode == 0, (r.stdout + r.stderr).strip()[:120])


# ── 2. CLI 1:1 ──────────────────────────────────────────────────────────────
def cli_parity():
    print("\n[2] Python CLI 1:1 — run_full_audit.py 로 같은 수치가 나오는지")
    if not CLI.is_file():
        check("CLI 실행", False, f"{CLI} 없음")
        return
    out = REPOS.parent / "downloads" / "kofiu-v23-cli"
    r = subprocess.run([sys.executable, str(CLI), "--input", str(ROOT / "practice"),
                        "--out", str(out), "--quiet"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    check("CLI 종료 코드 0", r.returncode == 0, (r.stdout + r.stderr)[-200:])
    alerts = list(csv.DictReader((out / "alerts.csv").open(encoding="utf-8-sig")))
    norm = list(csv.DictReader((out / "normalized.csv").open(encoding="utf-8-sig")))
    check("CLI 거래 52건", len(norm) == 52, len(norm))
    check("CLI 경보 23건", len(alerts) == 23, len(alerts))
    check("CLI R1b CRITICAL 포함", any(a["rule"].startswith("R1b") and a["severity"] == "CRITICAL" for a in alerts))
    rep = (out / "00_요약_리포트.md").read_text(encoding="utf-8") if (out / "00_요약_리포트.md").is_file() else ""
    check("CLI 위험도 100", "100" in rep and "위험도" in rep)


# ── 3~5. 브라우저 ───────────────────────────────────────────────────────────
async def browser_checks(base):
    prep_browser_libs()
    from playwright.async_api import async_playwright
    OUT.mkdir(parents=True, exist_ok=True)

    async def new_page(ctx):
        p = await ctx.new_page()
        errs, posts = [], []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        p.on("request", lambda r: posts.append(r.url) if r.method != "GET" else None)
        return p, errs, posts

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()

        # ── 3. 콘솔 ↔ 덱 동기화 ─────────────────────────────────────────
        print("\n[3] 발표자 콘솔 — 덱 ↔ 콘솔 양방향 동기화")
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
        deck, derr, dpost = await new_page(ctx)
        await deck.goto(f"{base}/lecture_deck.html", wait_until="load")
        await deck.wait_for_timeout(300)
        check("덱 우상단에 발표자 콘솔 버튼 노출", await deck.is_visible("#presBtn"))
        box_p = await deck.eval_on_selector("#presBtn", "e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]}")
        box_o = await deck.eval_on_selector("#ovTopBtn", "e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]}")
        check("콘솔 버튼과 전체 보기가 겹치지 않음", box_p[0] + box_p[2] < box_o[0] + 1 and box_p[1] == box_o[1], f"{box_p} / {box_o}")
        async with ctx.expect_page(timeout=6000) as pinfo:
            await deck.keyboard.press("p")
        popen = await pinfo.value
        await popen.wait_for_load_state("load")
        check("P 키 → 발표자 콘솔 새 창", popen.url.rstrip("/").endswith("/presenter"), popen.url)
        check("새 창 제목 = 발표자 콘솔", "발표자 콘솔" in (await popen.title()), await popen.title())
        await popen.close()

        pres, perr, ppost = await new_page(ctx)
        await pres.goto(f"{base}/presenter/", wait_until="load")
        await pres.wait_for_timeout(1200)
        check("콘솔이 덱과 연결됨", "동기화" in (await pres.inner_text("#pcStatText")), await pres.inner_text("#pcStatText"))
        check("현재 장표 S01", (await pres.inner_text("#nowNo")) == "S01", await pres.inner_text("#nowNo"))
        check("다음 장표 미리보기 S02", "S02" in (await pres.inner_text("#nextRec")), await pres.inner_text("#nextRec"))

        await deck.keyboard.press("ArrowRight")
        await deck.keyboard.press("ArrowRight")
        await pres.wait_for_timeout(450)
        check("덱 → 콘솔(2장 넘김 → S03)", (await pres.inner_text("#nowNo")) == "S03", await pres.inner_text("#nowNo"))
        check("콘솔 선택 상자도 S03", (await pres.input_value("#jumpSel")) == "3", await pres.input_value("#jumpSel"))

        await pres.click("#nextBtn")
        await pres.wait_for_timeout(450)
        check("콘솔 → 덱(다음 → 04 / 24)", (await deck.inner_text(".hud .count")).strip() == "04 / 24",
              await deck.inner_text(".hud .count"))
        await pres.select_option("#jumpSel", "17")
        await pres.wait_for_timeout(450)
        check("콘솔 장표 점프 → 덱 17", (await deck.inner_text(".hud .count")).strip() == "17 / 24",
              await deck.inner_text(".hud .count"))
        check("콘솔 현재 장표 제목", "하네스" in (await pres.inner_text("#nowTitle")), await pres.inner_text("#nowTitle"))
        await deck.keyboard.press("ArrowLeft")
        await pres.wait_for_timeout(400)
        check("덱에서 뒤로 → 콘솔 S16", (await pres.inner_text("#nowNo")) == "S16", await pres.inner_text("#nowNo"))

        # 발표자 노트
        check("노트 24장 전체", await pres.eval_on_selector_all("#notesList .nt", "e=>e.length") == 24)
        check("지금 장표 노트 강조", await pres.eval_on_selector("#notesList .nt.on", "e=>e.dataset.n") == "16")
        cur_txt = await pres.eval_on_selector("#notesList .nt.on p", "e=>e.textContent.length")
        check("노트 본문 100자 이상", cur_txt > 100, cur_txt)
        size0 = await pres.eval_on_selector("#notesList .nt.on p", "e=>parseFloat(getComputedStyle(e).fontSize)")
        await pres.click("#fsUp")
        await pres.click("#fsUp")
        await pres.wait_for_timeout(150)
        size1 = await pres.eval_on_selector("#notesList .nt.on p", "e=>parseFloat(getComputedStyle(e).fontSize)")
        check("A+ 로 노트 글자 커짐", size1 > size0, f"{size0}→{size1}")
        await pres.click("#fsDown")
        size2 = await pres.eval_on_selector("#notesList .nt.on p", "e=>parseFloat(getComputedStyle(e).fontSize)")
        check("A- 로 노트 글자 작아짐", size2 < size1, f"{size1}→{size2}")

        # 120분 라이브 큐시트 타이머 (v29 에서 타임키퍼 → 큐시트)
        await pres.click("#csStart")
        await pres.wait_for_timeout(1300)
        el = await pres.inner_text("#csElapsed")
        check("큐시트 타이머 시작", el not in ("00:00", "") and "진행" in (await pres.inner_text("#csState")), el)
        check("현재 구간 권장 시간 표시", "분" in (await pres.inner_text("#csNowMin")), await pres.inner_text("#csNowMin"))
        await pres.click("#csPause")
        paused = await pres.inner_text("#csElapsed")
        await pres.wait_for_timeout(700)
        check("일시정지하면 멈춤", (await pres.inner_text("#csElapsed")) == paused, paused)
        await pres.click("#csNextSeg")
        await pres.wait_for_timeout(300)
        check("다음 구간 점프 → S01", (await pres.inner_text("#csNowCode")) == "S01")
        await pres.click("#csReset")
        await pres.wait_for_timeout(200)
        check("리셋 → 00:00", (await pres.inner_text("#csElapsed")) == "00:00")
        check("남은 시간 120분 기준", "2:00:00" in (await pres.inner_text("#csLeft")),
              await pres.inner_text("#csLeft"))

        # 런처 링크
        hrefs = await pres.eval_on_selector_all(".launch a", "els=>els.map(e=>[e.getAttribute('href'),e.target])")
        check("런처 6개 · 모두 새 탭", len(hrefs) >= 5 and all(t == "_blank" for _, t in hrefs), hrefs)
        check("런처에 6개 기관 분석기", any(h.endswith("harness/#analyzer") for h, _ in hrefs))
        check("런처에 마스킹·프롬프트·퀴즈·시각가이드",
              all(any(h.endswith(s) for h, _ in hrefs) for s in ("harness/#masker", "prompts/", "quiz/", "visual-guide.html")))

        check("콘솔 오류 0", not perr, perr[:2])
        check("덱 오류 0", not derr, derr[:2])
        check("동기화 중 POST 0건", not dpost and not ppost, (dpost + ppost)[:2])
        await pres.screenshot(path=str(OUT / "v23-presenter-1440.png"))

        # 넘침 검사(콘솔·덱)
        for w, h in ((1920, 1080), (390, 844)):
            await pres.set_viewport_size({"width": w, "height": h})
            await deck.set_viewport_size({"width": w, "height": h})
            await pres.wait_for_timeout(350)
            op = await pres.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            od = await deck.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(f"콘솔 가로 넘침 0 ({w})", op <= 0, op)
            check(f"덱 가로 넘침 0 ({w})", od <= 0, od)
        await pres.set_viewport_size({"width": 390, "height": 844})
        await pres.screenshot(path=str(OUT / "v23-presenter-390.png"), full_page=False)
        await ctx.close()

        # ── 4. BroadcastChannel 없는 창 = localStorage 폴백 ─────────────
        print("\n[4] 폴백 — BroadcastChannel 없는 환경(localStorage storage 이벤트)")
        ctx = await browser.new_context(viewport={"width": 1280, "height": 860})
        await ctx.add_init_script(
            "try{Object.defineProperty(window,'BroadcastChannel',{value:undefined,configurable:true});}catch(e){}")
        deck2, derr2, _ = await new_page(ctx)
        await deck2.goto(f"{base}/lecture_deck.html", wait_until="load")
        pres2, perr2, _ = await new_page(ctx)
        await pres2.goto(f"{base}/presenter/", wait_until="load")
        await pres2.wait_for_timeout(500)
        check("폴백 환경 — BroadcastChannel 없음",
              await pres2.evaluate("typeof BroadcastChannel") == "undefined"
              and await deck2.evaluate("typeof BroadcastChannel") == "undefined")
        check("폴백 연결 표시", "동기화" in (await pres2.inner_text("#pcStatText"))
              or "localStorage" in (await pres2.inner_text("#pcStatText")),
              await pres2.inner_text("#pcStatText"))
        await deck2.keyboard.press("ArrowRight")
        await pres2.wait_for_timeout(500)
        check("폴백: 덱 → 콘솔 S02", (await pres2.inner_text("#nowNo")) == "S02", await pres2.inner_text("#nowNo"))
        await pres2.click("#nextBtn")
        await pres2.wait_for_timeout(500)
        check("폴백: 콘솔 → 덱 03 / 24", (await deck2.inner_text(".hud .count")).strip() == "03 / 24",
              await deck2.inner_text(".hud .count"))
        check("폴백 중 오류 0", not derr2 and not perr2, (derr2 + perr2)[:2])
        await ctx.close()

        # ── 5. #analyzer 6개 기관 통합 시연 ────────────────────────────
        print("\n[5] #analyzer — 「6개 기관 통합 시연」 1클릭")
        for label, vp in (("데스크톱", {"width": 1920, "height": 1080}), ("모바일", {"width": 390, "height": 844})):
            ctx = await browser.new_context(viewport=vp)
            page, errs, posts = await new_page(ctx)
            await page.goto(f"{base}/harness/#analyzer", wait_until="load")
            await page.wait_for_timeout(700)
            check(f"[{label}] 통합 시연 버튼 노출", await page.is_visible("#anSix"))
            check(f"[{label}] 기관별 버튼 6개", await page.eval_on_selector_all("#anSixList [data-sample]", "e=>e.length") == 6)
            await page.click("#anSix")
            await page.wait_for_selector("#anAlerts table", timeout=30000)
            await page.wait_for_timeout(900)
            kpi = await page.inner_text("#anKpis")
            tx = re.search(r"분석 거래\s*(\d+)", kpi)
            al = re.search(r"탐지 경보\s*(\d+)", kpi)
            sc = re.search(r"위험도\s*(\d+)/100", kpi)
            check(f"[{label}] 거래 52건", bool(tx) and tx.group(1) == "52", tx.group(1) if tx else kpi[:40])
            check(f"[{label}] 경보 23건", bool(al) and al.group(1) == "23", al.group(1) if al else "")
            check(f"[{label}] 위험도 100", bool(sc) and sc.group(1) == "100", sc.group(1) if sc else "")
            banner = await page.inner_text("#anSixOut")
            check(f"[{label}] 결과 배너 1:1 일치", "1:1 일치" in banner and "52건" in banner, banner[:80])
            check(f"[{label}] 배너에 R1b CRITICAL", "R1b CRITICAL" in banner and "6,440,000" in banner, banner[:120])
            rows = await page.eval_on_selector_all("tr.r1b", "els=>els.map(e=>e.innerText)")
            check(f"[{label}] R1b 경보 행 강조", len(rows) == 1 and "R1b_INTERBANK_ATM_RELAY" in rows[0], rows[:1])
            nodes = await page.eval_on_selector_all("#anGraph svg *", "e=>e.length")
            check(f"[{label}] 자금 흐름 SVG 렌더", nodes > 20, nodes)
            if label == "데스크톱":
                await page.click("#anSixOut [data-six='graph']")
                await page.wait_for_timeout(500)
                check("R1b 자금 흐름 보기 → SVG 강조", "flash" in (await page.get_attribute("#anGraph", "class") or ""))
                await page.screenshot(path=str(OUT / "v23-analyzer-six-1920.png"))
            else:
                await page.evaluate("window.scrollTo(0,document.body.scrollHeight*0.18)")
                await page.wait_for_timeout(250)
                box = await page.query_selector("#anSixOut")
                await box.screenshot(path=str(OUT / "v23-analyzer-banner-390.png"))
                ov = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check("모바일 분석기 가로 넘침 0", ov <= 0, ov)
            check(f"[{label}] 분석기 오류 0", not errs, errs[:2])
            check(f"[{label}] 분석기 POST 0건", not posts, posts[:2])
            await ctx.close()

        # 기관별 1클릭
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
        page, errs, _ = await new_page(ctx)
        await page.goto(f"{base}/harness/#analyzer", wait_until="load")
        await page.wait_for_timeout(600)
        await page.click("#anSixList [data-sample='1']")
        await page.wait_for_selector("#anAlerts table", timeout=20000)
        await page.wait_for_timeout(600)
        kpi = await page.inner_text("#anKpis")
        files = await page.eval_on_selector_all("#anFiles .an-file", "e=>e.length")
        check("기관별 1클릭 = 신한 1개 파일만", files == 1, files)
        check("기관별 1클릭 결과 표시", "탐지 경보" in kpi, kpi[:40])
        check("기관별 1클릭 후 배너 숨김", await page.eval_on_selector("#anSixOut", "e=>e.hidden"))
        check("기관별 1클릭 오류 0", not errs, errs[:2])
        await ctx.close()
        await browser.close()


def serve():
    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def main():
    print("=" * 64)
    print(" KoFIU 포털 v23 QA — 발표자 콘솔 · 6개 기관 통합 시연")
    print("=" * 64)
    static_checks()
    cli_parity()
    srv, base = None, BASE
    if base is None:
        srv, base = serve()
    asyncio.run(browser_checks(base.rstrip("/")))
    if srv:
        srv.shutdown()
    print("\n" + "=" * 64)
    if failed:
        print(f"❌ 실패 {len(failed)}건 / 통과 {passed}건")
        for f in failed:
            print("   -", f)
        return 1
    print(f"✅ 전체 통과 — {passed}검사 · 스크린샷 {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
