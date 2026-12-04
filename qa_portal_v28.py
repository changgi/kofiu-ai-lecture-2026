#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 포털 v28 QA — 🎙️ 현장 Q&A 15선 검색·송출 · 🛡️ 비식별화 전/후 비교.

    python3 qa_portal_v28.py                              # 로컬 서버를 띄워 자체 점검
    python3 qa_portal_v28.py --base http://127.0.0.1:8899 --out downloads/kofiu-v28

점검
  1. 정적 — Q&A 데이터 15문항 · 발표자 콘솔 배선 · 청중 창 오버레이 · 비식별화 패널 자산/마운트/훅
  2. 발표자 콘솔(1920) — 키워드 검색 · 갈래 필터 · 15초/60초 상세 · 복사 · 송출 상태
  3. 청중 창 송출 — BroadcastChannel로 공유 창에 카드가 뜨고, 내리기·Q 토글·새로고침 후 재송출
  4. 비식별화 전/후 — 분석 전 샘플(6종) ↔ 분석 후 실제 행(가명 코드·규칙 판정) · 원문 숨기기 · 0B
  5. 넘침·겹침 — 1920×1080 · 390×844 가로 넘침 0 · 카드 화면 안 · 콘솔 오류 0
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
OUT = Path(os.environ.get("WORKSPACE", ROOT.parents[1])) / "downloads" / "kofiu-v28"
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


def qa_data():
    src = (ROOT / "presenter" / "qa-data.js").read_text(encoding="utf-8")
    return json.loads(src[src.index("{"): src.rindex("}") + 1])


# ── 1. 정적 배선 ────────────────────────────────────────────────────────────
def static_checks():
    print("\n[1] 정적 — Q&A 15선 데이터 · 발표자 콘솔 · 청중 오버레이 · 비식별화 패널")
    pres = (ROOT / "presenter" / "index.html").read_text(encoding="utf-8")
    qa = (ROOT / "presenter" / "qa-data.js").read_text(encoding="utf-8")
    deck = (ROOT / "lecture_deck.html").read_text(encoding="utf-8")
    an = (ROOT / "harness" / "assets" / "analyzer.js").read_text(encoding="utf-8")
    pc = (ROOT / "harness" / "assets" / "pii-compare.js").read_text(encoding="utf-8")
    idx = (ROOT / "harness" / "index.html").read_text(encoding="utf-8")
    data = qa_data()

    check("Q&A 데이터 15문항", len(data["items"]) == 15, len(data["items"]))
    check("갈래 7종 · 문항마다 갈래 있음",
          len(data["cats"]) == 7 and all(it["cat"] in {c["k"] for c in data["cats"]} for it in data["items"]))
    check("15초·60초 답변 모두 있음", all(it["a15"].strip() and len(it["a60"]) >= 200 for it in data["items"]))
    check("참고 카드 3줄", all(len(it["card"]["b"]) == 3 for it in data["items"]))

    check("qa-data.js 스크립트 연결(deck-data 뒤)", pres.index('src="deck-data.js"') < pres.index('src="qa-data.js"'))
    check("Q&A 마크업(검색·갈래·목록·상세·송출)", all(f'id="{i}"' in pres for i in
          ("qaInput", "qaCats", "qaList", "qaDetail", "qa15" if False else "qaA15", "qaA60",
           "qaCast", "qaDrop", "qaCopy", "qaStatus", "qaBack")))
    check("키워드 검색 배선(/ 키 · Enter)", 'e.key === "/"' in pres and 'e.key === "Enter"' in pres)
    check("송출 메시지(qa · qa-clear)", 'type: "qa"' in pres and 'type: "qa-clear"' in pres)
    check("예상답변집 PDF 대체 경로", "KoFIU_현장_QnA_예상답변집.pdf" in pres)

    check("청중 창 오버레이 마크업", 'id="deckQa"' in deck and 'id="deckQaB"' in deck and 'id="deckQaClose"' in deck)
    check("청중 창 메시지 처리(qa/qa-clear)", "m.type==='qa'" in deck and "m.type==='qa-clear'" in deck)
    check("청중 창 Q 키 토글 · Esc 닫기", "e.key==='q'||e.key==='Q'" in deck and "KOFIU_DECK_QA" in deck)
    check("오버레이 CSS(.deck-qa) · 모바일 보정", ".deck-qa{" in deck and "@media(max-width:900px)" in deck)

    check("분석기 마운트(#anPiiMount)", 'id="anPiiMount"' in idx)
    check("pii-compare.js 가 masker.js 뒤",
          idx.index('<script src="assets/masker.js') < idx.index('<script src="assets/pii-compare.js'))
    check("분석 후 갱신 훅(analyzer → KOFIU_PII_COMPARE)", "KOFIU_PII_COMPARE" in an and "refresh()" in an)
    check("같은 마스킹 엔진(new Masker)", "new M.Masker" in pc and "maskCell" in pc)
    check("0B 모니터 실측값 사용", "KOFIU_0B" in pc and "snapshot" in pc)
    check("원문 숨기기(화면 공유 보호)", "pii-hide" in pc and "piihide" in pc)
    check("좁은 화면 한 줄 비교(.pii-mob)", ".pii-mob{" in pc and "piiMob" in pc)

    bad = re.findall(r"(?:fetch|XMLHttpRequest|sendBeacon)\(([^)\n]{0,60})", pc)
    ext = [b for b in bad if re.search(r"https?://", b)]
    check("비식별화 패널 외부 전송 코드 0건", not ext, ext[:2])
    bad2 = re.findall(r"(?:fetch|XMLHttpRequest|sendBeacon)\(([^)\n]{0,60})", qa)
    check("Q&A 데이터 외부 전송 0건", not bad2, bad2[:2])


# ── 2. 발표자 콘솔 ─────────────────────────────────────────────────────────
async def presenter_checks(browser, base):
    print("\n[2] 발표자 콘솔 — 키워드 검색 · 갈래 · 15초/60초 · 송출 상태 (1920)")
    ctx = await browser.new_context(viewport={"width": 1920, "height": 1080}, permissions=["clipboard-read", "clipboard-write"])
    page = await ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    await page.goto(f"{base}/presenter/", wait_until="load")
    await page.wait_for_timeout(700)

    check("Q&A 카드 노출", await page.is_visible(".qa-card"))
    check("목록 15문항", await page.eval_on_selector_all(".qa-item", "e=>e.length") == 15)
    check("갈래 칩 8개(전체+7)", await page.eval_on_selector_all("#qaCats button", "e=>e.length") == 8)

    await page.fill("#qaInput", "망분리")
    await page.wait_for_timeout(200)
    n1 = await page.eval_on_selector_all(".qa-item", "e=>e.length")
    check("키워드 '망분리' → 결과 좁힘", 1 <= n1 < 15, n1)
    check("검색어 하이라이트(mark)", await page.eval_on_selector_all(".qa-item mark", "e=>e.length") >= 1)

    await page.fill("#qaInput", "")
    await page.click('#qaCats button[data-cat="law"]')
    await page.wait_for_timeout(200)
    n2 = await page.eval_on_selector_all(".qa-item", "e=>e.length")
    check("갈래 '7대 금융법' → 2문항", n2 == 2, n2)

    await page.click('#qaCats button[data-cat="all"]')
    await page.fill("#qaInput", "0바이트")
    await page.press("#qaInput", "Enter")
    await page.wait_for_timeout(300)
    check("Enter → 상세 열림", not await page.eval_on_selector("#qaDetail", "e=>e.hidden"))
    check("상세 — 목록·갈래 숨김", await page.eval_on_selector("#qaList", "e=>getComputedStyle(e).display==='none'"))
    q = await page.inner_text("#qaQ")
    a15 = await page.inner_text("#qaA15")
    a60 = await page.inner_text("#qaA60")
    check("상세 — 질문·15초·60초 문장", "0바이트" in q and len(a15) > 20 and len(a60) > 100, (len(a15), len(a60)))
    check("상세 — 근거 칩 2개 이상", await page.eval_on_selector_all("#qaEv span", "e=>e.length") >= 2)

    await page.click("#qaCopy")
    await page.wait_for_timeout(400)
    check("답변 복사(버튼 피드백)", "복사" in (await page.inner_text("#qaCopy")))
    clip = ""
    try:
        clip = await page.evaluate("navigator.clipboard.readText()")
    except Exception:
        clip = ""
    check("클립보드에 질문+답변", ("15초" in clip) or ("60초" in clip), clip[:40])

    await page.click("#qaCast")
    await page.wait_for_timeout(300)
    st = await page.inner_text("#qaStatus")
    check("송출 상태 표시", "송출 중" in st, st)
    check("내리기 버튼 활성", not await page.eval_on_selector("#qaDrop", "e=>e.disabled"))
    await page.screenshot(path=str(OUT / "v28-presenter-1920.png"))
    card = await page.query_selector(".qa-card")
    await card.screenshot(path=str(OUT / "v28-qa-detail-1920.png"))
    check("콘솔 오류 0", not errs, errs[:2])

    await page.click("#qaDrop")
    await page.wait_for_timeout(250)
    check("내리기 → 상태 초기화", "송출 중" not in (await page.inner_text("#qaStatus")))
    await ctx.close()


# ── 3. 청중 창 송출 ────────────────────────────────────────────────────────
async def cast_checks(browser, base):
    print("\n[3] 청중 창 송출 — 공유 창에 카드 · 내리기 · Q 토글 · 새로고침 후 재송출")
    ctx = await browser.new_context(viewport={"width": 1920, "height": 1080})
    deck = await ctx.new_page()
    derr = []
    deck.on("pageerror", lambda e: derr.append(str(e)))
    deck.on("console", lambda m: derr.append("console:" + m.text) if m.type == "error" else None)
    await deck.goto(f"{base}/lecture_deck.html#p24", wait_until="load")
    await deck.wait_for_timeout(800)

    pres = await ctx.new_page()
    perr = []
    pres.on("pageerror", lambda e: perr.append(str(e)))
    pres.on("console", lambda m: perr.append("console:" + m.text) if m.type == "error" else None)
    await pres.goto(f"{base}/presenter/", wait_until="load")
    await pres.wait_for_timeout(900)

    check("청중 창 카드 기본 숨김", await deck.eval_on_selector("#deckQa", "e=>e.hidden"))

    await pres.fill("#qaInput", "비용")
    await pres.press("#qaInput", "Enter")
    await pres.wait_for_timeout(250)
    qtxt = await pres.inner_text("#qaQ")
    await pres.click("#qaCast")
    await deck.wait_for_timeout(600)

    check("송출 → 청중 창 카드 표시", not await deck.eval_on_selector("#deckQa", "e=>e.hidden"))
    check("카드 질문 일치", (await deck.inner_text("#deckQaQ")) == qtxt, (await deck.inner_text("#deckQaQ"))[:30])
    check("카드 3줄", await deck.eval_on_selector_all("#deckQaB li", "e=>e.length") == 3)
    check("카드 갈래 표시", "도입" in (await deck.inner_text("#deckQaCat")))
    geo = await deck.evaluate("""() => { const b=document.getElementById('deckQa').getBoundingClientRect();
        return {r:b.right, b:b.bottom, w:innerWidth, h:innerHeight}; }""")
    check("카드가 화면 안(1920)", geo["r"] <= geo["w"] + 1 and geo["b"] <= geo["h"] + 1 and geo["r"] > 0, geo)
    await deck.screenshot(path=str(OUT / "v28-deck-cast-1920.png"))

    await deck.click("#deckQaClose")
    await deck.wait_for_timeout(200)
    check("✕ → 카드 닫힘", await deck.eval_on_selector("#deckQa", "e=>e.hidden"))
    await deck.keyboard.press("q")
    await deck.wait_for_timeout(250)
    check("Q 키 → 다시 보기", not await deck.eval_on_selector("#deckQa", "e=>e.hidden"))
    await deck.keyboard.press("Escape")
    await deck.wait_for_timeout(200)
    check("Esc → 닫힘", await deck.eval_on_selector("#deckQa", "e=>e.hidden"))

    # 새로고침으로 공유 창을 다시 열어도, 발표자 콘솔이 송출 중이면 카드가 다시 뜬다
    await deck.reload(wait_until="load")
    await deck.wait_for_timeout(2500)
    check("새로고침 후 자동 재송출", not await deck.eval_on_selector("#deckQa", "e=>e.hidden"))

    # 장표 이동과 카드는 서로를 방해하지 않는다(공유 창이 마지막 장이라 '이전'으로 확인)
    start_n = (await deck.inner_text(".hud .count")).split("/")[0].strip()
    await pres.click("#prevBtn")
    await deck.wait_for_timeout(500)
    check("장표 동기화 유지(카드와 무관)",
          (await deck.inner_text(".hud .count")).split("/")[0].strip() != start_n)
    check("장표를 넘겨도 카드 유지", not await deck.eval_on_selector("#deckQa", "e=>e.hidden"))

    await pres.click("#qaDrop")
    await deck.wait_for_timeout(500)
    check("내리기 → 청중 창 카드 사라짐", await deck.eval_on_selector("#deckQa", "e=>e.hidden"))
    check("청중 창 콘솔 오류 0", not derr, derr[:2])
    check("발표자 콘솔 콘솔 오류 0", not perr, perr[:2])
    await ctx.close()


# ── 4. 비식별화 전/후 ──────────────────────────────────────────────────────
async def pii_checks(browser, base):
    print("\n[4] 비식별화 전/후 — 분석 전 샘플 ↔ 분석 후 실제 행 · 원문 숨기기 · 0B")
    ctx = await browser.new_context(viewport={"width": 1920, "height": 1080})
    page = await ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    await page.goto(f"{base}/harness/#analyzer", wait_until="load")
    await page.wait_for_timeout(900)

    check("패널 마운트", await page.is_visible("#anPiiCompare"))
    check("분석 전 — 가상 샘플 안내", "가상 샘플" in (await page.inner_text("#piiSub")))
    kpi = await page.inner_text("#piiKpi")
    check("분석 전 — 6종 KPI(주민·전화·카드 포함)",
          all(t in kpi for t in ("성명", "계좌", "주민등록번호", "전화", "이메일", "카드")), kpi[:80])
    check("분석 전 — 6행", await page.eval_on_selector_all("#piiTw tbody tr", "e=>e.length") == 6)
    check("분석 전 — 외부 전송 0B 표시", "외부 전송" in kpi and "0 B" in kpi)
    row1 = await page.inner_text("#piiTw tbody tr")
    check("분석 전 — 원문에 실제 값(홍길동·주민번호)", "홍길동" in row1 and "900101" in row1, row1[:60])
    check("분석 전 — 처리 결과에 가명 코드", re.search(r"#[A-Z]?\d{2}", row1) is not None, row1[:80])
    panel = await page.query_selector("#anPiiCompare")
    await panel.screenshot(path=str(OUT / "v28-pii-sample-1920.png"))

    await page.click("#anSix")
    await page.wait_for_function("() => window.KOFIU_ANALYZER.state().tx.length===52", timeout=30000)
    await page.wait_for_timeout(700)
    kpi2 = await page.inner_text("#piiKpi")
    check("분석 후 — 실제 자료 안내", "실제 행" in (await page.inner_text("#piiSub")))
    check("분석 후 — KPI 성명·계좌", "성명" in kpi2 and "계좌" in kpi2, kpi2[:60])
    rows = await page.eval_on_selector_all("#piiTw tbody tr", "e=>e.length")
    check("분석 후 — 6행 표시", rows == 6, rows)
    body = await page.inner_text("#piiTw tbody")
    check("분석 후 — 기관·가명 코드", ("KB국민은행" in body or "신한은행" in body) and re.search(r"#A\d{2}", body), body[:80])
    check("분석 후 — 규칙 판정(R1~R13)", re.search(r"R\d{1,2}b?", body) is not None)
    check("분석 후 — 법인명은 유지 표기", "유지" in body)
    panel = await page.query_selector("#anPiiCompare")
    await panel.screenshot(path=str(OUT / "v28-pii-analyzed-1920.png"))

    await page.click("#piiHide")
    await page.wait_for_timeout(250)
    check("원문 숨기기 — 클래스 적용", await page.eval_on_selector("#anPiiCompare", "e=>e.classList.contains('pii-hide')"))
    check("원문 숨기기 — 버튼 라벨 전환", "보이기" in (await page.inner_text("#piiHide")))
    hid = await page.evaluate("localStorage.getItem('kofiu.analyzer.piihide')")
    check("원문 숨기기 — 이 브라우저에 기억", hid == "1", hid)
    check("원문 숨기기 — 흐림 처리(blur)", await page.evaluate(
        "getComputedStyle(document.querySelector('#piiTw .orig')).filter.indexOf('blur') >= 0"))
    await page.click("#piiHide")
    await page.wait_for_timeout(200)
    check("원문 다시 보이기", not await page.eval_on_selector("#anPiiCompare", "e=>e.classList.contains('pii-hide')"))

    # 분석기 초기화 → 패널도 미리보기로 되돌아간다
    await page.click("#anReset")
    await page.wait_for_timeout(600)
    check("초기화 → 샘플 미리보기 복귀", "가상 샘플" in (await page.inner_text("#piiSub")))
    check("콘솔 오류 0", not errs, errs[:2])
    await ctx.close()


# ── 5. 넘침·겹침 ───────────────────────────────────────────────────────────
async def layout_checks(browser, base):
    print("\n[5] 넘침·겹침 — 1920 · 390 (발표자 · 분석기 · 공유 창)")
    for w, h in ((1920, 1080), (390, 844)):
        # 발표자 콘솔 + Q&A 카드 열림
        ctx = await browser.new_context(viewport={"width": w, "height": h})
        p = await ctx.new_page()
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        await p.goto(f"{base}/presenter/", wait_until="load")
        await p.wait_for_timeout(600)
        ov = await p.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"발표자 가로 넘침 0 ({w})", ov <= 0, ov)
        await p.fill("#qaInput", "오탐")
        await p.press("#qaInput", "Enter")
        await p.wait_for_timeout(250)
        ov2 = await p.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"발표자 가로 넘침 0 — 상세 열림 ({w})", ov2 <= 0, ov2)
        card = await p.query_selector(".qa-card")
        await card.screenshot(path=str(OUT / f"v28-qa-card-{w}.png"))
        check(f"발표자 콘솔 오류 0 ({w})", not errs, errs[:2])
        await ctx.close()

        # 분석기 + 비식별화 패널
        ctx = await browser.new_context(viewport={"width": w, "height": h})
        a = await ctx.new_page()
        aerrs = []
        a.on("pageerror", lambda e: aerrs.append(str(e)))
        a.on("console", lambda m: aerrs.append("console:" + m.text) if m.type == "error" else None)
        await a.goto(f"{base}/harness/#analyzer", wait_until="load")
        await a.wait_for_timeout(700)
        aov = await a.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"분석기 가로 넘침 0 ({w})", aov <= 0, aov)
        el = await a.query_selector("#anPiiCompare")
        await el.screenshot(path=str(OUT / f"v28-pii-{w}.png"))
        check(f"분석기 콘솔 오류 0 ({w})", not aerrs, aerrs[:2])
        await ctx.close()

        # 공유 창 + 카드
        ctx = await browser.new_context(viewport={"width": w, "height": h})
        d = await ctx.new_page()
        derrs = []
        d.on("pageerror", lambda e: derrs.append(str(e)))
        d.on("console", lambda m: derrs.append("console:" + m.text) if m.type == "error" else None)
        await d.goto(f"{base}/lecture_deck.html#p24", wait_until="load")
        await d.wait_for_timeout(700)
        await d.evaluate("""qa => window.KOFIU_DECK_QA.show(qa)""",
                         {"no": 5, "catLabel": "개인정보 비식별화", "q": "이름만 지우면 비식별화입니까?",
                          "card": {"h": "이름만 지우면 부족합니다 — 여섯 종류를 함께",
                                   "b": ["성명·계좌·주민번호·전화·이메일·카드",
                                         "표시 + 가명 코드 (같은 사람 = 같은 코드)",
                                         "법인명은 업무상 유지"],
                                   "f": "화면에서 원문 ↔ 처리 결과를 나란히 확인"}})
        await d.wait_for_timeout(300)
        dov = await d.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"공유 창 가로 넘침 0 — 카드 ({w})", dov <= 0, dov)
        g = await d.evaluate("""() => { const b=document.getElementById('deckQa').getBoundingClientRect();
            return {l:b.left, r:b.right, t:b.top, b2:b.bottom, w:innerWidth, h:innerHeight}; }""")
        check(f"카드 화면 안 ({w})", g["l"] >= -1 and g["r"] <= g["w"] + 1 and g["t"] >= -1 and g["b2"] <= g["h"] + 1, g)
        await d.screenshot(path=str(OUT / f"v28-deck-cast-{w}.png"))
        check(f"공유 창 콘솔 오류 0 ({w})", not derrs, derrs[:2])
        await ctx.close()


def serve():
    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def main():
    print("=" * 64)
    print(" KoFIU 포털 v28 QA — 🎙️ 현장 Q&A 15선 · 🛡️ 비식별화 전/후 비교")
    print("=" * 64)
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
            await presenter_checks(browser, base)
            await cast_checks(browser, base)
            await pii_checks(browser, base)
            await layout_checks(browser, base)
            await browser.close()

    asyncio.run(run())
    if srv:
        srv.shutdown()
    print("\n" + "=" * 64)
    if failed:
        print(f"❌ 실패 {len(failed)}건 / 통과 {passed}건")
        for f in failed:
            print("   -", f)
        return 1
    print(f"✅ 전체 통과 — {passed}검사 · 산출물 {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
