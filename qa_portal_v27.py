#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 포털 v27 QA — 📄 공문서 보고서(.doc) 원클릭 · 🎯 1분 핵심 시연 투어.

    python3 qa_portal_v27.py                              # 로컬 서버를 띄워 자체 점검
    python3 qa_portal_v27.py --base http://127.0.0.1:8899 --out downloads/kofiu-v27

점검
  1. 정적 — 투어 3단계·히어로/툴바 버튼·바 마크업, .doc 내보내기 배선·공문서 서식 요소,
     스크립트 버전·순서, 설명문
  2. 🎯 1분 투어 — 버튼 한 번 → ① 52건·23경보·0B → ② 관세청 9·3 → 공정위 10·3 →
     ③ 비식별화·프롬프트, 마치기(소요 시간), Esc 닫기, ?tour=1 딥링크, 콘솔 오류 0
  3. 📄 .doc 내보내기 — 6개 기관(52·23·100) · 관세청(9·3·24) · 공정위(10·3·28) · 사용자 업로드(15·7)
     4개 시나리오: BOM·파일명·본문 수치·기관명·서식 요소·실증 서명 재현·전송 0B·표 6개 이상
  4. 넘침·겹침 — 1920×1080 · 390×844 가로 넘침 0 · 투어 바가 내비게이션과 겹치지 않음
"""
from __future__ import annotations

import asyncio
import functools
import os
import re
import sys
import threading
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("WORKSPACE", ROOT.parents[1])) / "downloads" / "kofiu-v27"
ARGS = sys.argv[1:]
BASE = ARGS[ARGS.index("--base") + 1] if "--base" in ARGS else None
if "--out" in ARGS:
    OUT = Path(ARGS[ARGS.index("--out") + 1])

P2 = ROOT / "practice" / "샘플2_신한은행_2026-11.xlsx"
P3 = ROOT / "practice" / "샘플3_농협_2026-11.xlsx"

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
    print("\n[1] 정적 — 투어 마크업 · .doc 내보내기 배선 · 공문서 서식")
    html = (ROOT / "harness" / "index.html").read_text(encoding="utf-8")
    an = (ROOT / "harness" / "assets" / "analyzer.js").read_text(encoding="utf-8")
    tour = (ROOT / "harness" / "assets" / "tour.js")
    tj = tour.read_text(encoding="utf-8") if tour.is_file() else ""

    check("투어 자산(tour.js) 존재", tour.is_file())
    check("히어로 투어 버튼(🎯 1분 핵심 시연 투어)", 'id="tourStart"' in html and "🎯 1분 핵심 시연 투어" in html)
    check("툴바(내비) 투어 칩", 'id="tourStartNav"' in html and "🎯 1분 투어" in html)
    check("투어 바 마크업(3단계 · 진행 · 닫기)", all(f'id="{i}"' in html for i in
          ("tourBar", "tourNo", "tourTitle", "tourWhy", "tourLive", "tourNext", "tourPrev", "tourClose", "tourProg")))
    check("투어 바 기본 숨김·접근성 라벨", re.search(r'id="tourBar"[^>]*role="region"[^>]*aria-label="1분 핵심 시연 투어"[^>]*hidden', html) is not None)
    check("투어 3단계 정의", tj.count('no: "') == 3 and "STEPS" in tj)
    check("① 6개 기관 병합 실행(#anSix)", "function step1()" in tj and 'el("anSix")' in tj and "btn.click()" in tj)
    check("② 기관 프리셋 1클릭(#anLens)", 'data-lens="customs"' in tj and "switchAgency" in tj and 'data-lens="' in tj)
    check("③ PII 비식별화(#mkSample → #mkRun)", 'el("mkSample")' in tj and 'el("mkRun")' in tj)
    check("③ 프롬프트 직결 안내·복사", '#mkPrompt' in tj and 'el("mkCopy")' in tj)
    check("Esc 닫기 · ←/→ 이동", 'e.key === "Escape"' in tj and '"ArrowRight"' in tj)
    check("?tour=1 딥링크", "tour=1" in tj)
    check("소요 시간 표시(1분 약속)", "총 \" + sec + \"초" in tj or "총 " in tj and "초" in tj)
    check("투어 스크립트 마지막 로드(analyzer·masker 뒤)",
          (lambda a, m, t: a > 0 and m > 0 and t > 0 and a < m < t)(
              html.find("assets/analyzer.js?v="), html.find("assets/masker.js?v="), html.find("assets/tour.js?v=")))
    check("analyzer 버전 갱신(v21 이상)", re.search(r"assets/analyzer\.js\?v=(\d+)", html) is not None
          and int(re.search(r"assets/analyzer\.js\?v=(\d+)", html).group(1)) >= 21)

    check("「📄 공문서 보고서(.doc) 저장」 버튼", 'id="anDocExport"' in html and "공문서 보고서(.doc) 저장" in html)
    check("버튼이 「공문서·한글 표 복사」 바로 옆(같은 사이드 카드)", html.index('id="anDocCopy"') < html.index('id="anDocExport"') < html.index('id="anCsv"'))
    check("설명문 — 공문서 서식·0B 서명", "0B 무전송 실증 서명" in html and "결재란" in html)
    check("6개 기관·기관 프리셋 결과 띠에도 .doc 버튼", 'data-six="docx"' in an and 'data-ag="docx"' in an)
    check("docReport()·exportDocReport() 구현·공개", "function docReport()" in an and "function exportDocReport()" in an
          and "docReport, exportDocReport" in an)
    check("공문서 제목 상수", 'DOC_TITLE = "[붙임] AI 기반 거래·규정 자동 탐지 분석 보고서"' in an)
    check("공문서 서식 요소(문서번호·수신·제목·결재)", all(s in an for s in ("문서번호", "수신", "제목", "결재")))
    check("분석 개요 항목(기관명·분석 일시·건수·경보·위험도)", all(s in an for s in
          ("기관명(분석 대상)", "분석 일시", "분석 건수", "탐지 경보", "종합 위험도")))
    check("적발 규칙 요약 · 핵심 이상거래 · 기관별 위험도", all(s in an for s in
          ("적발 규칙 요약", "핵심 이상거래", "기관별 위험도", "조치 및 유의 사항")))
    check("0B 실증 서명(로컬 해시·재현)", 'KOFIU-0B-' in an and "function docHash(" in an and "같은 서명" in an)
    check("0B 모니터 실측값 사용(snapshot)", "KOFIU_0B.snapshot" in an)
    check("UTF-8 BOM + application/msword", '"\\ufeff" + html' in an and '"application/msword;charset=utf-8"' in an)
    check("Word 호환 머리(WordDocument·@page A4)", "w:WordDocument" in an and "@page{size:A4" in an)
    check("파일명 규칙(붙임_…_YYYYMMDD_HHMM.doc)", "붙임_AI기반_거래규정_자동탐지_분석보고서_" in an and ".doc`" in an)
    check("분석 시각 기록(STATE.analyzedAt)", "STATE.analyzedAt = new Date()" in an)


# ── 2. 투어 ────────────────────────────────────────────────────────────────
async def tour_checks(browser, base):
    print("\n[2] 🎯 1분 핵심 시연 투어")
    ctx = await browser.new_context(viewport={"width": 1920, "height": 1080})
    page = await ctx.new_page()
    errs, ext = [], []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    await page.goto(f"{base}/harness/", wait_until="load")
    await page.wait_for_timeout(700)
    page.on("request", lambda r: ext.append(r.url) if not r.url.startswith(base) else None)

    check("투어 바 기본 숨김", await page.eval_on_selector("#tourBar", "e=>e.hidden"))
    check("히어로 버튼 노출", await page.is_visible("#tourStart"))
    box_nav = await page.eval_on_selector("header.nav", "e=>e.getBoundingClientRect().bottom")
    await page.click("#tourStart")
    await page.wait_for_timeout(500)
    check("버튼 한 번 → 투어 바 열림", not await page.eval_on_selector("#tourBar", "e=>e.hidden"))
    check("1단계 표시", (await page.inner_text("#tourNo")).strip() == "1")
    box_bar = await page.eval_on_selector("#tourBar", "e=>e.getBoundingClientRect().top")
    check("투어 바가 내비게이션과 겹치지 않음", box_bar >= box_nav - 1, (box_bar, box_nav))

    # ① 6개 기관
    await page.wait_for_function("() => { const s=window.KOFIU_ANALYZER.state(); return s.tx.length===52 && s.alerts.length===23; }", timeout=25000)
    await page.wait_for_timeout(600)
    live1 = await page.inner_text("#tourLive")
    st = await page.evaluate("() => { const s=window.KOFIU_ANALYZER.state(); return {tx:s.tx.length, al:s.alerts.length, sc:s.risk&&s.risk.score, ms:s.elapsed}; }")
    check("① 52건 · 23경보 · 위험도 100", st["tx"] == 52 and st["al"] == 23 and st["sc"] == 100, st)
    check("① 실시간 수치(건·경보·ms·0B)", all(s in live1 for s in ("52건", "23경보", "위험도 100", "ms", "0B")), live1)
    check("① 결과 배너로 이동(6개 기관 배너)", "6개 기관 병합 분석 완료" in (await page.inner_text("#anSixOut")))
    prog1 = await page.eval_on_selector("#tourProg", "e=>{const t=getComputedStyle(e).transform; if(!t||t==='none')return 0; const m=t.match(/matrix\\(([-\\d.]+),/); return m?parseFloat(m[1]):0;}")
    check("진행 바 표시", prog1 > 0, prog1)

    # ② 관세청 → 공정위
    await page.click("#tourNext")
    await page.wait_for_function("() => window.KOFIU_ANALYZER.state().agency === 'customs'", timeout=18000)
    await page.wait_for_timeout(500)
    live2 = await page.inner_text("#tourLive")
    st2 = await page.evaluate("() => { const s=window.KOFIU_ANALYZER.state(); return {tx:s.tx.length, al:s.alerts.length, sc:s.risk&&s.risk.score, ag:s.agency}; }")
    check("② 관세청 9건 · 3경보 · 위험도 24", st2["tx"] == 9 and st2["al"] == 3 and st2["sc"] == 24 and st2["ag"] == "customs", st2)
    check("② 실시간 수치 표시", "관세청 9건" in live2 and "3경보" in live2, live2)
    check("② 「공정위도 1클릭」 보조 버튼", await page.is_visible("#tourAlt") and "공정위" in (await page.inner_text("#tourAlt")))
    await page.click("#tourAlt")
    await page.wait_for_function("() => window.KOFIU_ANALYZER.state().agency === 'ftc'", timeout=18000)
    await page.wait_for_timeout(500)
    st3 = await page.evaluate("() => { const s=window.KOFIU_ANALYZER.state(); return {tx:s.tx.length, al:s.alerts.length, sc:s.risk&&s.risk.score}; }")
    check("② 공정위 10건 · 3경보 · 위험도 28", st3["tx"] == 10 and st3["al"] == 3 and st3["sc"] == 28, st3)

    # ③ 마스킹 → 프롬프트
    await page.click("#tourNext")
    await page.wait_for_function("() => { const c=document.getElementById('mkCopy'); return c && !c.disabled; }", timeout=25000)
    await page.wait_for_timeout(600)
    mk = await page.evaluate("() => { const s=window.KOFIU_MASKER.state(); return {total:s.result&&s.result.total, prompt:(document.getElementById('mkPrompt').textContent||'').slice(0,80)}; }")
    check("③ 비식별화 실행(마스킹 건수 > 0)", (mk["total"] or 0) > 0, mk["total"])
    check("③ 프롬프트 조립(복사 가능 상태)", "클라우드 AI" in mk["prompt"] or "요청" in mk["prompt"], mk["prompt"][:60])
    live3 = await page.inner_text("#tourLive")
    check("③ 실시간 수치(비식별화·프롬프트)", "비식별화" in live3 and "프롬프트" in live3, live3)

    # 마치기
    await page.click("#tourNext")
    await page.wait_for_timeout(400)
    fin = await page.inner_text("#tourLive")
    check("완료 — 총 소요 시간 표시", "총" in fin and "초" in fin and "클릭 3번" in fin, fin)
    check("완료 — 다시 시작 버튼", "다시 시작" in (await page.inner_text("#tourNext")))
    check("완료 — .doc 바로 받기", "보고서(.doc)" in (await page.inner_text("#tourAlt")))
    check("완료 — 진행 바 100%", round(await page.eval_on_selector("#tourProg", "e=>{const t=getComputedStyle(e).transform; if(!t||t==='none')return 0; const m=t.match(/matrix\\(([-\\d.]+),/); return m?parseFloat(m[1]):0;}"), 3) >= 0.999)
    await page.screenshot(path=str(OUT / "v27-tour-finish-1920.png"))

    await page.keyboard.press("Escape")
    await page.wait_for_timeout(300)
    check("Esc → 투어 닫기", await page.eval_on_selector("#tourBar", "e=>e.hidden"))

    await page.goto(f"{base}/harness/?tour=1", wait_until="load")
    await page.wait_for_timeout(2200)
    check("?tour=1 딥링크 자동 시작", not await page.eval_on_selector("#tourBar", "e=>e.hidden"))
    await page.evaluate("window.KOFIU_TOUR.close()")
    ext_net = [u for u in ext if all(h not in u for h in ("fonts.googleapis.com", "fonts.gstatic.com", "cdn.jsdelivr.net"))]
    check("투어 중 외부 요청 0건(폰트 CDN 제외)", not ext_net, ext_net[:2])
    check("투어 콘솔 오류 0", not errs, errs[:2])
    await ctx.close()


# ── 3. .doc 내보내기 ───────────────────────────────────────────────────────
class _TagAudit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = 0
        self.stack = []
        self.bad = []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables += 1
        if tag not in ("meta", "br", "img", "link", "hr", "input"):
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in ("meta", "br", "img", "link", "hr", "input"):
            return
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.bad.append(self.stack.pop())
            if self.stack:
                self.stack.pop()
        else:
            self.bad.append("stray:" + tag)


async def doc_checks(browser, base):
    print("\n[3] 📄 공문서 보고서(.doc) — 4개 시나리오")
    ctx = await browser.new_context(viewport={"width": 1920, "height": 1080}, accept_downloads=True)
    page = await ctx.new_page()
    errs, reqs = [], []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    await page.goto(f"{base}/harness/#analyzer", wait_until="load")
    await page.wait_for_timeout(600)

    async def export(tag):
        reqs.clear()
        async with page.expect_download() as dl:
            await page.click("#anDocExport")
        d = await dl.value
        path = OUT / f"v27-doc-{tag}.doc"
        await d.save_as(str(path))
        raw = path.read_bytes()
        return d.suggested_filename, raw, path

    def audit(raw, label, must):
        ok = True
        if not raw.startswith(b"\xef\xbb\xbf"):
            check(f"{label} — UTF-8 BOM", False, raw[:3])
            ok = False
        else:
            check(f"{label} — UTF-8 BOM", True)
        txt = raw.decode("utf-8-sig")
        p = _TagAudit()
        p.feed(txt)
        check(f"{label} — HTML 태그 균형", not p.bad and not p.stack, (p.bad[:3], p.stack[:3]))
        check(f"{label} — Word 서식 머리(@page A4·WordDocument)", "@page" in txt and "w:WordDocument" in txt and "Word.Document" in txt)
        check(f"{label} — 표 {p.tables}개(6개 이상)", p.tables >= 6, p.tables)
        missing = [m for m in must if m not in txt]
        check(f"{label} — 본문 필수 항목", not missing, missing)
        return txt

    # 시나리오 1 — 6개 기관 통합 시연
    await page.click("#anSix")
    await page.wait_for_function("() => window.KOFIU_ANALYZER.state().tx.length===52", timeout=25000)
    await page.wait_for_timeout(500)
    name, raw, path = await export("six")
    check("6개 기관 — 파일명 .doc", name.endswith(".doc") and name.startswith("붙임_AI기반_거래규정_자동탐지_분석보고서_"), name)
    txt = audit(raw, "6개 기관", ["[붙임] AI 기반 거래·규정 자동 탐지 분석 보고서", "52건", "23건", "위험도 100",
                                  "R1b", "0B 무전송 실증 서명", "특정금융정보법 제12조", "결재", "문서번호"])
    check("6개 기관 — 6개 은행명", all(b in txt for b in ("국민은행", "신한은행", "농협은행", "신협")), "")
    check("6개 기관 — 기관명 요약(6곳)", "6개 기관" in txt or "외 5곳" in txt, "")
    check("6개 기관 — 실증 서명 형식", re.search(r"KOFIU-0B-[0-9A-F]{8}", txt) is not None, "")
    check("6개 기관 — 외부 전송 0 B", re.search(r"외부 API 전송.*?<b>0 B</b>", txt, re.S) is not None, "")
    check("6개 기관 — 다운로드 중 네트워크 요청 0건", not reqs, reqs[:2])
    sig1 = re.search(r"KOFIU-0B-[0-9A-F]{8}", txt).group(0)
    # 같은 결과로 다시 저장 → 같은 서명(재현성)
    await page.wait_for_timeout(1200)
    n2, raw2, _ = await export("six-again")
    txt2 = raw2.decode("utf-8-sig")
    sig2 = re.search(r"KOFIU-0B-[0-9A-F]{8}", txt2).group(0)
    check("실증 서명 재현(같은 결과 → 같은 서명)", sig1 == sig2, (sig1, sig2))
    await page.screenshot(path=str(OUT / "v27-doc-message-1920.png"))

    # 시나리오 2 — 관세청
    await page.evaluate("window.KOFIU_LENSES.select('customs')")
    await page.wait_for_function("() => window.KOFIU_ANALYZER.state().agency==='customs'", timeout=20000)
    await page.wait_for_timeout(500)
    name, raw, _ = await export("customs")
    audit(raw, "관세청", ["관세청", "9건", "3건", "위험도 24", "외국환거래법", "0B 무전송 실증 서명"])

    # 시나리오 3 — 공정위
    await page.evaluate("window.KOFIU_LENSES.select('ftc')")
    await page.wait_for_function("() => window.KOFIU_ANALYZER.state().agency==='ftc'", timeout=20000)
    await page.wait_for_timeout(500)
    name, raw, _ = await export("ftc")
    audit(raw, "공정위", ["공정거래위원회", "10건", "3건", "위험도 28", "0B 무전송 실증 서명"])

    # 시나리오 4 — 사용자 업로드(신한·농협)
    await page.click("#anMergeClear") if await page.eval_on_selector("#anFiles .an-file", "e=>!!e") else None
    await page.wait_for_timeout(300)
    await page.set_input_files("#anFile", [str(P2), str(P3)])
    await page.wait_for_function("() => window.KOFIU_ANALYZER.state().tx.length===15", timeout=25000)
    await page.wait_for_timeout(600)
    check("업로드 — 버튼 활성", not await page.eval_on_selector("#anDocExport", "e=>e.disabled"))
    name, raw, _ = await export("upload")
    txt = audit(raw, "사용자 업로드", ["신한은행", "농협은행", "15건", "7건", "0B 무전송 실증 서명"])
    check("업로드 — 파일명 2개 기재", "샘플2_신한은행" in txt and "샘플3_농협" in txt, "")
    check("업로드 — 기관 2곳 표기", "2개 기관" in txt, "")
    check("내보내기 콘솔 오류 0", not errs, errs[:2])
    await ctx.close()


# ── 4. 넘침·겹침 ───────────────────────────────────────────────────────────
async def layout_checks(browser, base):
    print("\n[4] 넘침·겹침 — 1920 · 390")
    for w, h in ((1920, 1080), (390, 844)):
        ctx = await browser.new_context(viewport={"width": w, "height": h})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        await page.goto(f"{base}/harness/", wait_until="load")
        await page.wait_for_timeout(600)
        ov = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"가로 넘침 0 ({w}) — 투어 닫힘", ov <= 0, ov)
        await page.evaluate("window.KOFIU_TOUR.open()")
        await page.wait_for_timeout(400)
        ov2 = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"가로 넘침 0 ({w}) — 투어 열림", ov2 <= 0, ov2)
        geo = await page.evaluate("""() => {
          const b = document.getElementById('tourBar').getBoundingClientRect();
          const n = document.querySelector('header.nav').getBoundingClientRect();
          return {bt:b.top, bb:b.bottom, nl:n.top, nb:n.bottom, ih:innerHeight, iw:innerWidth,
                  overflowX: b.right > innerWidth + 1 || b.left < -1};
        }""")
        check(f"투어 바 화면 안({w})", not geo["overflowX"] and geo["bt"] >= 0 and geo["bb"] <= geo["ih"] + 1, geo)
        check(f"투어 바·내비 겹침 0 ({w})", not (geo["bt"] < geo["nb"] and geo["bb"] > geo["nl"]), geo)
        await page.screenshot(path=str(OUT / f"v27-tour-{w}.png"))
        await page.evaluate("window.KOFIU_TOUR.close()")
        await page.wait_for_timeout(300)
        check(f"콘솔 오류 0 ({w})", not errs, errs[:2])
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
    print(" KoFIU 포털 v27 QA — 📄 공문서 보고서(.doc) · 🎯 1분 핵심 시연 투어")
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
            await tour_checks(browser, base)
            await doc_checks(browser, base)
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
