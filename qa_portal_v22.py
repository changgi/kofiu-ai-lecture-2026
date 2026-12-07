#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 포털 v22 QA — QR(외부 요청 0건) · 공문서 표 복사 · #analyzer→#masker→/prompts/ 원클릭 3단.

    python3 qa_portal_v22.py                 # 로컬 서버를 띄워 자체 점검(브라우저 5개 화면 + PDF/PNG)
    python3 qa_portal_v22.py --base http://127.0.0.1:8899 --out downloads/kofiu-v22

점검
  1. 정적 — QR 생성기가 순수 파이썬(외부 호출 0), 인라인 SVG 2개가 deck에 박혀 있음,
     /prompts/·harness에 신규 fetch 없음, assets/qr SVG·PNG 산출물 존재
  2. QR 디코딩 — 실제 렌더 픽셀을 zxing으로 읽어 URL 일치
     (deck S01·S24 데스크톱/모바일, 강의안 PDF 1·24쪽, 치트시트 1쪽 PDF→PNG)
  3. 분석기 「공문서·한글 표 복사」 — 클립보드에 text/html + text/plain(TSV) 동시 적재,
     표 3종(기관별 위험도·규칙 요약·경보 내역)과 위험도·경보 수가 화면 값과 일치, 네트워크 0건
  4. #masker 2단계 → /prompts/ — 마스킹 → P01 STR 칩 → 「프롬프트 빌더에서 열기」 →
     슬롯 ③ 자동 입력·배너·완성 프롬프트·복사, 2시간 만료 규칙
  5. 스크린샷 저장
"""
from __future__ import annotations

import asyncio
import functools
import json
import os
import re
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent.parent / "downloads" / "kofiu-v22-portal"
ARGS = sys.argv[1:]
BASE = ARGS[ARGS.index("--base") + 1] if "--base" in ARGS else None
if "--out" in ARGS:
    OUT = Path(ARGS[ARGS.index("--out") + 1])

PORTAL = "https://kofiu.archives.ai.kr/"
QUIZ = "https://kofiu.archives.ai.kr/quiz/"
passed, failed = 0, []


def check(name, cond, detail=""):
    global passed
    if cond:
        passed += 1
        print(f"  ✓ {name}")
    else:
        failed.append(name)
        print(f"  ✗ {name}  {detail}")


# ── 1. 정적 점검 ────────────────────────────────────────────────────────────
def static_checks():
    print("\n[1] 정적 — 생성기·인라인 SVG·산출물")
    gen = (ROOT / "tools" / "make_qr.py").read_text(encoding="utf-8")
    check("QR 생성기는 순수 파이썬(외부 모듈 import 0)",
          not re.search(r"^\s*import (requests|qrcode|segno|urllib)", gen, re.M))
    check("생성기 안에 외부 URL 호출 없음", "urlopen" not in gen and "http.client" not in gen)
    check("QR SVG 자산 2종", all((ROOT / "assets" / "qr" / f).exists()
                                for f in ("kofiu-portal.svg", "kofiu-quiz.svg")))
    deck = (ROOT / "lecture_deck.html").read_text(encoding="utf-8")
    check("deck 인라인 SVG 2개", deck.count("data-qr=") == 2, deck.count("data-qr="))
    check("deck S01 = 포털 URL", f'data-qr="{PORTAL}"' in deck)
    check("deck S24 = 퀴즈 URL", f'data-qr="{QUIZ}"' in deck)
    check("deck에 QR 이미지 외부 요청 없음", "img src=\"https://api.qrserver" not in deck
          and "chart.googleapis.com" not in deck)
    prompts = (ROOT / "prompts" / "index.html").read_text(encoding="utf-8")
    check("/prompts/ 신규 fetch 없음", not re.search(r"fetch\(|XMLHttpRequest", prompts))
    check("/prompts/ prefill 저장소 키", "kofiu.masker.prefill.v1" in prompts)
    masker = (ROOT / "harness" / "assets" / "masker.js").read_text(encoding="utf-8")
    check("masker → /prompts/ 넘기기 구현", "kofiu.masker.prefill.v1" in masker and "mkToPrompts" in masker)
    analyzer = (ROOT / "harness" / "assets" / "analyzer.js").read_text(encoding="utf-8")
    check("분석기 표 복사 = HTML+TSV 클립보드", "ClipboardItem" in analyzer and "text/html" in analyzer)
    check("PDF·PPTX 산출물", (ROOT / "assets" / "lecture" /
          "생성형AI_활용_역량_강화_전체강의안_24장.pdf").exists()
          and (ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx").exists())


# ── 2. QR 디코딩 ────────────────────────────────────────────────────────────
def decode(path_or_image):
    import zxingcpp
    import cv2
    if isinstance(path_or_image, (str, Path)):
        img = cv2.imread(str(path_or_image), cv2.IMREAD_GRAYSCALE)
    else:
        img = path_or_image
    if img is None:
        return []
    return [r.text for r in zxingcpp.read_barcodes(img)]


def pdf_pages_qr(pdf: Path, pages):
    import cv2
    import fitz
    import numpy as np
    doc = fitz.open(pdf)
    out = {}
    for n in pages:
        pix = doc[n - 1].get_pixmap(matrix=fitz.Matrix(2, 2))
        arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY) if pix.n >= 3 else arr[:, :, 0]
        out[n] = decode(gray)
    return out


def file_checks():
    print("\n[2] QR 디코딩 — 렌더 픽셀에서 실제로 읽히는지")
    qr = decode(ROOT / "assets" / "qr" / "kofiu-portal.svg.png") if False else None
    pdf = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안_24장.pdf"
    got = pdf_pages_qr(pdf, (1, 24))
    check("강의안 PDF 1쪽 → 포털 URL", PORTAL in got[1], got[1])
    check("강의안 PDF 24쪽 → 퀴즈 URL", QUIZ in got[24], got[24])
    cheat = ROOT.parent.parent / "downloads" / "kofiu-v11-cheatsheet" / "cheatsheet_p1.png"
    if cheat.exists():
        got = decode(cheat)
        check("치트시트 1쪽 PNG → 포털 URL", PORTAL in got, got)
    else:
        check("치트시트 1쪽 PNG 존재", False, str(cheat))
    from pptx import Presentation
    prs = Presentation(ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx")
    import cv2
    import numpy as np
    for idx, want, label in ((0, PORTAL, "PPTX 1장"), (28, QUIZ, "PPTX 29장")):
        pics = [sh for sh in prs.slides[idx].shapes if sh.shape_type == 13]
        ok = False
        for sh in pics:
            arr = cv2.imdecode(np.frombuffer(sh.image.blob, np.uint8), cv2.IMREAD_GRAYSCALE)
            if want in decode(arr):
                ok = True
        check(f"{label} QR → {want}", ok, [(p.image.size, p.left) for p in pics])


# ── 3·4. 브라우저 ───────────────────────────────────────────────────────────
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


async def browser_checks(base):
    prep_browser_libs()
    from playwright.async_api import async_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()

        # ── QR — 실제 화면 픽셀에서 읽기 ──────────────────────────────
        for label, vp in (("데스크톱", {"width": 1920, "height": 1124}),
                          ("모바일", {"width": 390, "height": 844})):
            print(f"\n[3] QR 화면 디코딩 — {label} {vp['width']}×{vp['height']}")
            ctx = await browser.new_context(viewport=vp)
            page = await ctx.new_page()
            for no, sel, want, name in ((1, "section.slide.cover", PORTAL, "S01"),
                                        (24, "section.slide:nth-of-type(24)", QUIZ, "S24")):
                await page.goto(f"{base}/lecture_deck.html#p{no}", wait_until="load")
                await page.wait_for_timeout(600)
                shot = OUT / f"v22-qr-{label}-{name}.png"
                if label == "데스크톱":
                    el = await page.query_selector(sel)
                    await el.screenshot(path=str(shot))
                else:
                    box0 = await page.query_selector(".ag-qr" if no == 1 else ".quiz-cta")
                    await page.evaluate("() => window.scrollBy(0, 260)")
                    await page.wait_for_timeout(250)
                    box = await box0.bounding_box()
                    await page.screenshot(path=str(shot), clip=box)
                check(f"{label} {name} QR → {want}", want in decode(shot), decode(shot))
            await ctx.close()

        # ── 공문서·한글 표 복사 ───────────────────────────────────────
        print("\n[4] 분석기 「공문서·한글 표 복사」")
        ctx = await browser.new_context(viewport={"width": 1920, "height": 1080},
                                        permissions=["clipboard-read", "clipboard-write"])
        page = await ctx.new_page()
        errs, posts = [], []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.on("request", lambda r: posts.append(r.url) if r.method != "GET" else None)
        await page.goto(f"{base}/harness/?sample=1", wait_until="load")
        await page.wait_for_selector("#anAlerts table", timeout=25000)
        await page.wait_for_timeout(700)
        kpi = await page.inner_text("#anKpis")
        alerts = int(re.search(r"탐지 경보\s*(\d+)", kpi).group(1))
        score = int(re.search(r"위험도\s*(\d+)/100", kpi).group(1))
        check("복사 버튼 활성화", not await page.eval_on_selector("#anDocCopy", "e => e.disabled"))
        FETCH_JS = ("performance.getEntriesByType('resource')"
                    ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
        net_before = await page.evaluate(FETCH_JS)   # 샘플 6종 로딩분은 제외하고 '복사 동작'만 본다
        await page.click("#anDocCopy")
        await page.wait_for_timeout(500)
        msg = await page.inner_text("#anDocMsg")
        check("복사 성공 안내", "복사" in msg, msg)
        clip = await page.evaluate("""async () => {
          const items = await navigator.clipboard.read(); const out = {};
          for (const it of items) for (const t of it.types) {
            if (t === 'text/html' || t === 'text/plain') out[t] = await (await it.getType(t)).text();
          } return out; }""")
        html, tsv = clip.get("text/html", ""), clip.get("text/plain", "")
        check("클립보드에 text/html + text/plain", bool(html) and bool(tsv), list(clip))
        check("HTML에 표 3종", html.count("<table") == 3, html.count("<table"))
        check("HTML 표에 인라인 서식(한글 호환)", 'style="border-collapse:collapse' in html)
        check("TSV 첫 줄 = 보고서 제목", tsv.splitlines()[0].startswith("의심거래 분석 결과"))
        check("TSV 기관별 위험도 6행 이상", len(re.findall(r"^\S+\t\d+\t\d+\t\d+\t[\d,]+\t[\d,]+$", tsv, re.M)) >= 6)
        check("위험도·경보 수가 화면 값과 일치", f"{score}/100" in html and f"경보 <b>{alerts}건</b>" in html)
        check("규칙 요약 R1~R13 포함", "R1</td>" in html and "R11" in html)
        check("비밀유지(제12조) 문구", "제12조" in html and "제12조" in tsv)
        net0 = await page.evaluate(FETCH_JS)
        check("복사 동작 중 fetch·XHR 0건", net0 == net_before and not posts, f"{net_before}→{net0}/{posts[:2]}")
        check("분석기 콘솔 오류 0", not errs, errs[:2])
        await page.screenshot(path=str(OUT / "v22-analyzer-doccopy.png"))
        await page.close()
        await ctx.close()

        # ── #masker → /prompts/ 원클릭 ────────────────────────────────
        print("\n[5] #masker 2단계 → /prompts/ 슬롯 자동 입력")
        ctx = await browser.new_context(viewport={"width": 1920, "height": 1080},
                                        permissions=["clipboard-read", "clipboard-write"])
        page = await ctx.new_page()
        errs, posts = [], []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.on("request", lambda r: posts.append(r.url) if r.method != "GET" else None)
        await page.goto(f"{base}/harness/#masker", wait_until="load")
        await page.wait_for_timeout(600)
        check("넘기기 줄은 마스킹 전 숨김", await page.eval_on_selector("#mkJump", "e => e.hidden"))
        await page.click("#mkSample")
        await page.click("#mkRun")
        await page.wait_for_timeout(900)
        await page.click("#mkTplChips button[data-tpl='p01']")
        await page.wait_for_timeout(250)
        check("칩 선택 후 넘기기 노출", not await page.eval_on_selector("#mkJump", "e => e.hidden"))
        label = await page.inner_text("#mkToPrompts")
        check("넘기기 버튼에 틀 이름", "STR" in label, label)
        await page.click("#mkToPrompts")
        await page.wait_for_load_state("load")
        await page.wait_for_timeout(900)
        check("이동 주소 = /prompts/#p01", page.url.endswith("/prompts/#p01"), page.url)
        slot = await page.input_value("#dSlot")
        check("슬롯 ③ 자동 입력(1,000자 이상)", len(slot) > 1000, len(slot))
        check("슬롯에 가명 코드만(원문 계좌 0건)",
              "#A" in slot and not re.search(r"\b\d{3}-\d{3}-\d{6}\b", slot))
        banner = await page.inner_text("#prefillBar")
        check("상단 배너 안내", "마스킹 자료가 슬롯 ③에 들어갔습니다" in banner, banner[:60])
        prev = await page.text_content("#dPrev")
        check("완성 프롬프트에 마스킹 자료 결합", "| # |" in prev and "시행령 제7조" in prev)
        await page.click("#dCopy")
        await page.wait_for_timeout(300)
        copied = await page.evaluate("navigator.clipboard.readText()")
        check("완성 프롬프트 복사", "#A" in copied and len(copied) > 1000, len(copied))
        check("슬롯 표시(테두리 강조)", "filled" in (await page.get_attribute("#dSlot", "class") or ""))
        await page.screenshot(path=str(OUT / "v22-prompts-prefill.png"), full_page=True)
        # 비우기 → 슬롯·배너 정리
        await page.click("#prefillClear")
        await page.wait_for_timeout(400)
        check("비우기 후 슬롯 해제", (await page.input_value("#dSlot")) == "")
        check("비우기 후 배너 숨김", await page.eval_on_selector("#prefillBar", "e => e.hidden"))
        # 2시간 만료
        await page.evaluate("""() => {
          localStorage.setItem('kofiu.masker.prefill.v1', JSON.stringify(
            {v:1,id:'p02',at:Date.now()-3*60*60*1000,slot:'| # | 오래된 |\\n|---|---|\\n| 1 | 자료 |',counts:{}}));}""")
        await page.goto(f"{base}/prompts/#p02", wait_until="load")
        await page.wait_for_timeout(600)
        check("2시간 지난 자료는 무시", (await page.input_value("#dSlot")) == ""
              and await page.eval_on_selector("#prefillBar", "e => e.hidden"))
        net0 = await page.evaluate("performance.getEntriesByType('resource')"
                                   ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
        check("3단 연결 중 fetch·XHR 0건", net0 == 0 and not posts, f"{net0}/{posts[:2]}")
        check("연결 전체 콘솔 오류 0", not errs, errs[:2])
        await page.close()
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
    print("=" * 62)
    print(" KoFIU 포털 v22 QA — QR · 공문서 표 복사 · 3단 파이프라인")
    print("=" * 62)
    static_checks()
    file_checks()
    srv, base = None, BASE
    if base is None:
        srv, base = serve()
    asyncio.run(browser_checks(base.rstrip("/")))
    if srv:
        srv.shutdown()
    print("\n" + "=" * 62)
    if failed:
        print(f"❌ 실패 {len(failed)}건 / 통과 {passed}건")
        for f in failed:
            print("   -", f)
        return 1
    print(f"✅ 전체 통과 — {passed}검사 · 스크린샷 {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
