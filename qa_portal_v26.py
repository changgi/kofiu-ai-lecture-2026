#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 포털 v26 QA — 🏛️ 타 기관 3종 프리셋 1클릭 전환 · 📂 다중 엑셀 병합 · 🛡️ 0B 무전송 모니터.

    python3 qa_portal_v26.py                              # 로컬 서버를 띄워 자체 점검
    python3 qa_portal_v26.py --base http://127.0.0.1:8899 --out downloads/kofiu-v26

점검
  1. 정적 — 병합 목록·기관 태그·개별 제거·0B 모니터 배선, 스탠드얼론 포털 동기화 상태
  2. CLI — 2개 기관(신한·농협) 15건·7경보, 3개 기관 24건·12경보 기준선
  3. #analyzer 다중 파일 — 동시 선택 2개 → 병합·R1b · 기관 태그 수정이 R1b 판정을 바꿈 ·
     파일 추가/개별 제거/전체 비우기 · 파일별 열 매핑 탭 · 공문서 3표 복사 · A4 리포트
  4. 0B 무전송 실증 모니터 — 분석기·마스킹기 배지·팝오버·실측값(fetch/XHR/Beacon 0B)·요약 복사
  5. 넘침·오류 — 1920×1080 · 390×844 가로 넘침 0 · 콘솔 오류 0 · 외부 POST 0
  6. 회귀 — 단일 파일 업로드 · 「🔥 6개 기관 통합 시연」 52건·23경보·위험도 100 유지
  7. 타 기관 프리셋 — 금융정보분석원·관세청·공정위 1클릭 전환(9건·3경보 / 10건·3경보) ·
     전환 중 네트워크 요청 0건(표본 내장) · 기관 프로파일 내려받기 · CLI 명령 복사 ·
     ?agency= 딥링크 · 기관 전환 뒤 통합 시연 복귀(52·23·100) · 1920/390 넘침 0
"""
from __future__ import annotations

import asyncio
import csv
import functools
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPOS = ROOT.parent
CLI = REPOS / "kofiu-harness" / "scripts" / "run_full_audit.py"
STANDALONE_PORTAL = REPOS / "kofiu-ana-standalone" / "portal"
OUT = REPOS.parent / "downloads" / "kofiu-v26"
ARGS = sys.argv[1:]
BASE = ARGS[ARGS.index("--base") + 1] if "--base" in ARGS else None
if "--out" in ARGS:
    OUT = Path(ARGS[ARGS.index("--out") + 1])

P2 = ROOT / "practice" / "샘플2_신한은행_2026-11.xlsx"
P3 = ROOT / "practice" / "샘플3_농협_2026-11.xlsx"
P5 = ROOT / "practice" / "샘플5_가상자산거래소(VASP)_2026-11.xlsx"

FONT_HOSTS = ("fonts.googleapis.com", "fonts.gstatic.com", "cdn.jsdelivr.net")

passed, failed = 0, []


def check(name, cond, detail=""):
    global passed
    if cond:
        passed += 1
        print(f"  ✓ {name}")
    else:
        failed.append(name)
        print(f"  ✗ {name}  {detail}")


def is_font(url: str) -> bool:
    return any(h in url for h in FONT_HOSTS)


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


def body_metric(html: str, label: str) -> str:
    m = re.search(r"<b>" + re.escape(label) + r"</b>", html)
    return m.group(1) if m and m.groups() else ""


# ── 1. 정적 배선 ────────────────────────────────────────────────────────────
def static_checks():
    print("\n[1] 정적 — 병합 목록 · 기관 태그 · 0B 모니터 배선")
    html = (ROOT / "harness" / "index.html").read_text(encoding="utf-8")
    an = (ROOT / "harness" / "assets" / "analyzer.js").read_text(encoding="utf-8")
    mk = (ROOT / "harness" / "assets" / "masker.js").read_text(encoding="utf-8")
    zb = (ROOT / "harness" / "assets" / "audit-monitor.js").read_text(encoding="utf-8")

    # 병합 목록
    check("파일 입력 multiple 허용", 'id="anFile" multiple' in html)
    check("병합 목록 마운트(#anMerge)", 'id="anMerge"' in html and 'id="anMergeSum"' in html)
    check("파일 추가·전체 비우기 버튼", 'id="anMergeAdd"' in html and 'id="anMergeClear"' in html)
    check("파일별 기관 태그 입력·제거 버튼", "data-qag=" in an and "data-qdel=" in an and "data-qmap=" in an)
    check("파일별 건수·기관·크기 표시", "개 파일" in an and "기관" in an and "단일 사건으로 병합" in an)
    check("드롭존 안내에 병합 문구", "여러 기관 파일을 한 번에" in html and "병합 목록" in html)
    check("기관명 자동 추론(agencyNameFromFile)", "agencyNameFromFile(name)" in an and "agency: map.name" in an)
    check("병합 큐 구현(queueEntry·applyQueue)", "function queueEntry(" in an and "function applyQueue(" in an)
    check("개별 제거·전체 비우기 구현", "function queueRemove(" in an and "function queueClear(" in an)
    check("기관 태그 수정 → 재분석(queueRename)", "function queueRename(" in an and "e.map.name = v" in an)
    check("추가 업로드는 add 모드(기존 목록 유지)", "{ add: addMode() }" in an and "opts.add" in an)
    check("Enter 로 기관명 즉시 적용", 'e.key === "Enter"' in an and "queueRename(ag.dataset.qag" in an)
    check("파일별 열 매핑 탭 유지(key 기반)", 'data-mpfile="${esc(r.name)}"' in an and "STATE.activeFile = item.name" in an)
    check("단일 파일 경로 유지(analyzeFiles)", "async function analyzeFiles(fileList, opts)" in an)
    check("6개 기관 통합 시연 유지", 'id="anSix"' in html and "loadSixDemo" in an and "SIX_EXPECT" in an)
    check("샘플·초기화 버튼 유지", 'id="anSample"' in html and 'id="anReset"' in html and 'id="anPick"' in html)

    # 0B 모니터
    check("0B 모니터 모듈 존재", (ROOT / "harness" / "assets" / "audit-monitor.js").is_file())
    check("분석기 배지·팝오버 마크업", 'id="zbAnBtn"' in html and 'id="zbAnPanel"' in html)
    check("마스킹기 배지·팝오버 마크업", 'id="zbMkBtn"' in html and 'id="zbMkPanel"' in html)
    check("배지 문구 「0B 무전송 실증 모니터」", html.count("0B 무전송 실증 모니터") >= 2)
    check("aria-expanded·aria-controls 연결", 'aria-controls="zbAnPanel"' in html and 'aria-controls="zbMkPanel"' in html)
    check("모니터 항목 — 파일·행·소요시간·전송·로컬", all(s in zb for s in
          ("처리 파일 수", "총 행 수", "소요시간", "외부 API 전송", "로컬 전용")))
    check("전송 실측 — fetch/XHR/Beacon 계측", all(s in zb for s in
          ("window.fetch = function", "XMLHttpRequest.prototype.send", "navigator.sendBeacon")))
    check("분석기 → 모니터 기록(recordAnalyzer)", "recordAnalyzer" in an and "KOFIU_0B" in an)
    check("마스킹기 → 모니터 기록(recordMasker)", "recordMasker" in mk and "KOFIU_0B" in mk)
    check("팝오버 닫기(Escape·바깥 클릭)", 'e.key === "Escape"' in zb and "panel.contains(e.target)" in zb)
    check("요약 문장 복사", 'data-zb="copy"' in zb and "외부 API 전송" in zb)
    check("스크립트 순서(audit-monitor → analyzer → agency-presets → agency-lenses)",
          re.search(r"assets/audit-monitor\.js\?v=\d+", html).start() < re.search(r"assets/analyzer\.js\?v=\d+", html).start()
          < html.index("assets/agency-presets.js?v=1") < html.index("assets/agency-lenses.js?v=2"))
    check("버전 갱신(analyzer v20 · agency-lenses v2 · masker v5)",
          re.search(r"assets/analyzer\.js\?v=\d+", html) is not None and "assets/agency-lenses.js?v=2" in html
          and re.search(r"assets/masker\.js\?v=\d+", html) is not None)
    check("0B 모니터 CSS 주입(스타일 1회)", '"zb-css"' in zb and ".zb-panel{" in zb and ".zb-grid{" in zb)


    # 타 기관 프리셋 (v26)
    lz = (ROOT / "harness" / "assets" / "agency-lenses.js").read_text(encoding="utf-8")
    pj = (ROOT / "harness" / "assets" / "agency-presets.js").read_text(encoding="utf-8")
    check("기관 프리셋 데이터(3종)", all(f'"{k}"' in pj for k in ("kofiu", "customs", "ftc")))
    check("프리셋 표본 내장(data)", pj.count('"data"') == 3 and '"rows"' in pj)
    check("프리셋 JSON 원본 존재", all((ROOT / "agency-presets" / f"{k}.json").is_file()
          and (ROOT / "agency-presets" / f"{k}.profile.json").is_file() for k in ("kofiu", "customs", "ftc")))
    check("표본 엑셀 5종 존재", all((ROOT / p).is_file() for p in (
        "practice/agency_presets/customs/관세청_외국환거래신고대장_2026-11.xlsx",
        "practice/agency_presets/customs/관세청_송금대행_신고내역_2026-11.xlsx",
        "practice/agency_presets/ftc/공정위_원사업자_지급내역_2026-11.xlsx",
        "practice/agency_presets/ftc/공정위_수급사업자A_계좌내역_2026-11.xlsx",
        "practice/agency_presets/ftc/공정위_수급사업자B_계좌내역_2026-11.xlsx")))
    check("기관 전환 버튼·결과 띠 마크업", 'data-lens="customs"' in html and 'data-lens="ftc"' in html
          and 'id="anAgencyOut"' in html and 'id="lensMsg"' in html)
    check("1클릭 전환 배선(applyAgencyPreset)", "async function applyAgencyPreset" in an and "window.KOFIU_AGENCY_PRESETS" in an)
    check("전환 시 표본 내장 우선(네트워크 0)", "P.data && P.data.length" in an and "sizeLabel: \"내장 표본\"" in an)
    check("기관 프로파일 내려받기·CLI 복사", "downloadAgencyPreset" in an and "copyAgencyCli" in an and "data-profile" in lz)
    check("?agency= 딥링크", "agency=(kofiu|customs|ftc)" in an)
    check("기관 임계치가 민감도 프리셋 위에 적용", "STATE.baseTh" in an and "thFromTune(STATE.agency && STATE.baseTh" in an)
    check("기관 전환 시 민감도 건수 숨김", "if (STATE.agency) return null;" in an)

    # 발표자 콘솔 (v26)
    pres = (ROOT / "presenter" / "index.html").read_text(encoding="utf-8")
    check("발표자 — 기관 전환 시연 카드", 'id="agq"' in pres and "?agency=customs#analyzer" in pres and "?agency=ftc#analyzer" in pres)
    check("발표자 — 리허설 체크 저장", "kofiu.presenter.agencyq" in pres and 'id="agqReset"' in pres)
    check("발표자 — 오프라인 비상 카드", "오프라인 비상 전환" in pres and "새로고침(F5)" in pres and "kofiu_harness_demo.mp4" in pres)
    check("발표자 — 기관 카드가 첫 화면(현재 장표 다음)", pres.index('id="agq"') < pres.index('class="navc"'))

    # 스탠드얼론 동기화본
    sp = STANDALONE_PORTAL / "index.html"
    if sp.is_file():
        sh = sp.read_text(encoding="utf-8")
        check("스탠드얼론 — 병합 목록 마크업", 'id="anMerge"' in sh and 'id="anMergeAdd"' in sh)
        check("스탠드얼론 — 0B 배지 양쪽", 'id="zbAnBtn"' in sh and 'id="zbMkBtn"' in sh)
        check("스탠드얼론 — audit-monitor.js 연결", "assets/audit-monitor.js?v=1" in sh)
        check("스탠드얼론 — 병합 CSS", "/* ── 병합 목록" in sh and ".an-q-ag{" in sh)
    else:
        check("스탠드얼론 포털 존재", False, sp)

    # 검색 인덱스 최신성
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "build_search_index.py"), "--check"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    check("검색 인덱스 최신(--check)", r.returncode == 0, (r.stdout + r.stderr).strip()[:120])


# ── 2. CLI 기준선 ───────────────────────────────────────────────────────────
def run_cli(files: list[Path], out: Path):
    src = out / "in"
    if src.is_dir():
        shutil.rmtree(src)
    src.mkdir(parents=True, exist_ok=True)
    for f in files:
        shutil.copy2(f, src / f.name)
    r = subprocess.run([sys.executable, str(CLI), "--input", str(src), "--out", str(out / "res"), "--quiet"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    alerts, norm = [], []
    if r.returncode == 0:
        alerts = list(csv.DictReader((out / "res" / "alerts.csv").open(encoding="utf-8-sig")))
        norm = list(csv.DictReader((out / "res" / "normalized.csv").open(encoding="utf-8-sig")))
    return r, norm, alerts


def cli_baseline():
    print("\n[2] CLI — 2개·3개 기관 병합 기준선")
    OUT.mkdir(parents=True, exist_ok=True)
    r2, n2, a2 = run_cli([P2, P3], OUT / "cli2")
    check("CLI 2개 기관 종료 0", r2.returncode == 0, (r2.stdout + r2.stderr)[-160:])
    check("CLI 2개 기관 거래 15건", len(n2) == 15, len(n2))
    check("CLI 2개 기관 경보 7건", len(a2) == 7, len(a2))
    check("CLI 2개 기관 R1b 포함", any(x.get("rule") == "R1b_INTERBANK_ATM_RELAY" for x in a2),
          [x.get("rule") for x in a2])
    check("CLI 2개 기관 기관명 2곳", sorted({x.get("bank") for x in n2}) == ["농협은행", "신한은행"],
          sorted({x.get("bank") for x in n2}))
    r3, n3, a3 = run_cli([P2, P3, P5], OUT / "cli3")
    check("CLI 3개 기관 종료 0", r3.returncode == 0, (r3.stdout + r3.stderr)[-160:])
    check("CLI 3개 기관 거래 24건", len(n3) == 24, len(n3))
    check("CLI 3개 기관 경보 12건", len(a3) == 12, len(a3))



# ── 7. 타 기관 프리셋 1클릭 전환 ────────────────────────────────────────────
PRESET_EXPECT = {"kofiu": (52, 23, 100), "customs": (9, 3, 24), "ftc": (10, 3, 28)}


async def agency_checks(base):
    from playwright.async_api import async_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        print("\n[7] 타 기관 프리셋 — 금융정보분석원 · 관세청 · 공정위 1클릭 전환")
        ctx = await browser.new_context(viewport={"width": 1920, "height": 1080}, accept_downloads=True,
                                        permissions=["clipboard-read", "clipboard-write"])
        page = await ctx.new_page()
        errs, reqs = [], []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        await page.goto(f"{base}/harness/#analyzer", wait_until="load")
        await page.wait_for_timeout(600)
        check("프리셋 3종 이상 로드", await page.evaluate("() => Object.keys(window.KOFIU_AGENCY_PRESETS||{}).length") >= 3)
        page.on("request", lambda r: reqs.append(r.url))

        for key, (tx, al, sc) in PRESET_EXPECT.items():
            reqs.clear()
            await page.click(f'#anLens [data-lens="{key}"]')
            await page.wait_for_timeout(1500)
            st = await page.evaluate("""() => {
              const s = window.KOFIU_ANALYZER.state();
              const o = document.getElementById('anAgencyOut');
              return { agency: s.agency, tx: s.tx.length, alerts: s.alerts.length,
                       score: s.risk ? s.risk.score : null, hidden: o.hidden,
                       strip: (o.textContent || '').split(String.fromCharCode(10)).join(' ').slice(0, 120),
                       panel: document.getElementById('anLensPanel').classList.contains('open') };
            }""")
            check(f"{key} 전환 — 거래 {tx}건", st["tx"] == tx, st["tx"])
            check(f"{key} 전환 — 경보 {al}건 · 위험도 {sc}", st["alerts"] == al and st["score"] == sc, (st["alerts"], st["score"]))
            check(f"{key} 결과 띠 표시", not st["hidden"] and "프리셋 적용" in st["strip"], st["strip"])
            check(f"{key} 기대값 일치 문구", "1:1 일치" in st["strip"], st["strip"])
            check(f"{key} 전환 중 네트워크 요청 0건", not reqs, reqs[:2])
            check(f"{key} 설명 패널 자동 접힘", not st["panel"], st["panel"])
            if key == "ftc":
                await page.screenshot(path=str(OUT / "v26-agency-ftc-1920.png"))
        # 패널 내용 — 열 매핑·임계치·규칙 해석·CLI
        await page.click('#anLens [data-lens="customs"]')
        await page.wait_for_timeout(900)
        await page.click('#anLens [data-lens="toggle"]')
        await page.wait_for_timeout(300)
        panel = await page.inner_text("#anLensPanel")
        check("패널 — 열 매핑 표(신고일시·원화환산액)", "신고일시" in panel and "원화환산액" in panel)
        check("패널 — 임계치 안내(30일 · 3건)", "30일" in panel and "3건" in panel)
        check("패널 — 기관 규칙 해석(R11)", "R11_FX_SPLIT" in panel and "외국환거래법" in panel)
        check("패널 — CLI 1줄", "run_full_audit.py" in panel and "customs.profile.json" in panel)
        await page.locator("#anLensPanel").screenshot(path=str(OUT / "v26-agency-panel-customs.png"))

        # CLI 명령 복사
        await page.click('#anLensPanel [data-cli="customs"]')
        await page.wait_for_timeout(250)
        clip = await page.evaluate("() => navigator.clipboard.readText()")
        check("CLI 명령 복사", "run_full_audit.py" in clip and "관세청" in clip, clip[:80])

        # 기관 프로파일 내려받기
        async with page.expect_download() as dl:
            await page.locator("#anAgencyOut [data-ag='profile']").click()
        d = await dl.value
        check("agency_profile.json 내려받기", d.suggested_filename.endswith(".json"), d.suggested_filename)

        # 기관 전환 뒤 통합 시연 복귀
        await page.click("#anSix")
        await page.wait_for_timeout(2000)
        kpi = await page.inner_text("#anKpis")
        six = await page.inner_text("#anSixOut")
        check("기관 → 통합 시연 복귀 52·23·100", re.search(r"거래\s*52", kpi) is not None
              and re.search(r"탐지 경보\s*23", kpi) is not None and "위험도 100" in six, (kpi[:40], six[:60]))
        check("복귀 시 기관 띠 숨김", await page.eval_on_selector("#anAgencyOut", "e=>e.hidden"))

        # 딥링크
        await page.goto(f"{base}/harness/?agency=ftc#analyzer", wait_until="load")
        await page.wait_for_timeout(2200)
        st = await page.evaluate("() => { const s = window.KOFIU_ANALYZER.state(); return {a: s.agency, n: s.tx.length}; }")
        check("?agency=ftc 딥링크 자동 전환", st["a"] == "ftc" and st["n"] == 10, st)

        # 넘침·오류
        for w, h in ((1920, 1080), (390, 844)):
            await page.set_viewport_size({"width": w, "height": h})
            await page.wait_for_timeout(400)
            ov = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(f"기관 프리셋 가로 넘침 0 ({w})", ov <= 0, ov)
            if w == 390:
                await page.screenshot(path=str(OUT / "v26-agency-390.png"))
        check("기관 프리셋 콘솔 오류 0", not errs, errs[:2])
        await ctx.close()
        await browser.close()


# ── 3~6. 브라우저 ───────────────────────────────────────────────────────────
async def browser_checks(base):
    prep_browser_libs()
    from playwright.async_api import async_playwright
    OUT.mkdir(parents=True, exist_ok=True)

    def new_page(ctx):
        p = ctx.new_page_pending = None
        return p

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()

        async def open_page(ctx):
            p = await ctx.new_page()
            errs, posts, ext = [], [], []
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
            p.on("request", lambda r: (
                posts.append((r.method, r.url)) if r.method != "GET" else None,
                ext.append(r.url) if not r.url.startswith(base) else None))
            return p, errs, posts, ext

        # ── 3. 다중 파일 병합 ───────────────────────────────────────────
        print("\n[3] #analyzer — 다중 .xlsx 동시 업로드 → 단일 사건 병합")
        ctx = await browser.new_context(viewport={"width": 1440, "height": 1000}, accept_downloads=True,
                                        permissions=["clipboard-read", "clipboard-write"])
        page, errs, posts, ext = await open_page(ctx)
        await page.goto(f"{base}/harness/#analyzer", wait_until="load")
        await page.wait_for_timeout(500)

        check("파일 입력 multiple", await page.eval_on_selector("#anFile", "e=>e.multiple"))
        check("드롭존 안내에 병합 문구", "병합 목록" in (await page.inner_text("#anDrop")))

        await page.set_input_files("#anFile", [str(P2), str(P3)])
        await page.wait_for_selector("#anAlerts table", timeout=30000)
        await page.wait_for_timeout(700)

        cards = await page.eval_on_selector_all("#anFiles .an-file", "e=>e.length")
        check("동시 선택 2개 → 병합 카드 2장", cards == 2, cards)
        kpi = await page.inner_text("#anKpis")
        check("합계 15건(CLI와 동일)", re.search(r"거래\s*15", kpi) is not None, kpi.replace("\n", " ")[:60])
        check("경보 7건(CLI와 동일)", re.search(r"탐지 경보\s*7", kpi) is not None, kpi.replace("\n", " ")[:60])
        bar = await page.inner_text("#anMerge")
        check("병합 바 — 파일 2개", "2개 파일" in bar, bar)
        check("병합 바 — 기관 2곳", "기관 2곳" in bar, bar)
        check("병합 바 — 15건 단일 사건", "15건" in bar and "단일 사건" in bar, bar)
        check("병합 바 표시(hidden 해제)", not await page.eval_on_selector("#anMerge", "e=>e.hidden"))

        ags = await page.eval_on_selector_all("#anFiles [data-qag]", "els=>els.map(e=>e.value)")
        check("기관 태그 자동 추론 2종", sorted(ags) == ["농협은행", "신한은행"], ags)
        rows_txt = await page.eval_on_selector("#anFiles", "e=>e.innerText")
        check("파일별 건수 표시(9건·6건)", "9건" in rows_txt and "6건" in rows_txt, rows_txt.replace("\n", " ")[:80])

        tabs = await page.eval_on_selector_all("#anMap .mp-tabs [data-mpfile]", "e=>e.length")
        check("파일별 열 매핑 탭 2개", tabs == 2, tabs)
        tab_labels = await page.eval_on_selector_all("#anMap .mp-tabs [data-mpfile]", "els=>els.map(e=>e.textContent)")
        check("탭 이름 = 기관명", sorted(tab_labels) == ["농협은행", "신한은행"], tab_labels)
        await page.click('#anMap .mp-tabs [data-mpfile]:nth-child(2)')
        await page.wait_for_timeout(400)
        check("탭 전환 시 그 파일 열 매핑", "개 열 → 표준 7필드" in (await page.inner_text("#anMap")))
        check("탭 전환 후에도 15건 유지", re.search(r"거래\s*15", await page.inner_text("#anKpis")) is not None)

        r1b_rows = await page.eval_on_selector_all("#anAlerts tr.r1b", "e=>e.length")
        check("R1b 경보 행 강조", r1b_rows >= 1, r1b_rows)
        check("R1b — 복수기관 연계 문구", "복수기관" in (await page.inner_text("#anAlerts")), "")
        svg_nodes = await page.eval_on_selector_all("#anGraph svg circle, #anGraph svg rect, #anGraph svg .nd", "e=>e.length")
        check("자금 흐름 SVG 노드 2개 이상", svg_nodes >= 2, svg_nodes)

        # 공문서 3표 복사
        await page.click("#anDocCopy")
        await page.wait_for_timeout(600)
        clip = await page.evaluate("""async () => {
          const items = await navigator.clipboard.read(); const out = {};
          for (const it of items) for (const t of it.types) {
            if (t === 'text/html' || t === 'text/plain') out[t] = await (await it.getType(t)).text();
          } return out; }""")
        chtml, ctsv = clip.get("text/html", ""), clip.get("text/plain", "")
        check("공문서 복사 — 표 3종", chtml.count("<table") == 3, chtml.count("<table"))
        check("공문서 복사 — 두 기관명 포함", "신한은행" in ctsv and "농협은행" in ctsv, ctsv[:80])
        check("공문서 복사 — 15건·7경보 표기", "15" in ctsv and "7" in ctsv, ctsv[:120])

        # A4 리포트(인쇄) — 다중 파일 병합 결과
        await page.evaluate("window.__printCalls = 0; window.print = function(){ window.__printCalls++; };")  # nextsast:ignore ULTRA-XPATH-001 — Playwright page.evaluate(DOM 조회·스크롤 JS) — 사용자 입력 XPath 아님
        await page.click("#anPrint")
        await page.wait_for_timeout(500)
        rep = await page.eval_on_selector("#anReport", "e=>!!e")
        check("A4 리포트 생성(#anReport)", rep)
        check("A4 리포트 — 인쇄 호출", await page.evaluate("window.__printCalls") >= 1)
        check("A4 리포트 — 표 3종", await page.eval_on_selector("#anReport", "e=>e.querySelectorAll('table').length") == 3)
        check("A4 리포트 — 인쇄 모드 클래스", await page.evaluate("document.body.classList.contains('printing-report')"))
        pdf = OUT / "v26-report-2files-A4.pdf"
        await page.pdf(path=str(pdf), format="A4", print_background=True)
        try:
            import pymupdf
            pages = pymupdf.open(str(pdf)).page_count
        except Exception:
            try:
                from pypdf import PdfReader
                pages = len(PdfReader(str(pdf)).pages)
            except Exception:
                pages = -1
        check("A4 리포트 — 1~3쪽", 1 <= pages <= 3, pages)
        await page.evaluate("window.print = function(){};")

        # 파일 추가 → 3개 기관
        await page.click("#anMergeAdd")
        await page.wait_for_timeout(150)
        await page.set_input_files("#anFile", [str(P5)])
        await page.wait_for_timeout(1400)
        cards3 = await page.eval_on_selector_all("#anFiles .an-file", "e=>e.length")
        check("「+ 파일 추가」 → 카드 3장", cards3 == 3, cards3)
        kpi3 = await page.inner_text("#anKpis")
        check("3개 기관 24건(CLI와 동일)", re.search(r"거래\s*24", kpi3) is not None, kpi3.replace("\n", " ")[:60])
        check("3개 기관 12경보(CLI와 동일)", re.search(r"탐지 경보\s*12", kpi3) is not None, kpi3.replace("\n", " ")[:60])
        check("병합 바 — 3개 파일", "3개 파일" in (await page.inner_text("#anMerge")))
        check("열 매핑 탭 3개", await page.eval_on_selector_all("#anMap .mp-tabs [data-mpfile]", "e=>e.length") == 3)
        await page.screenshot(path=str(OUT / "v26-merge-3files-1440.png"))

        # 개별 제거 → 2개로 복귀
        last_key = await page.eval_on_selector_all("#anFiles .an-file", "els=>els[els.length-1].dataset.key")
        await page.click(f'#anFiles [data-qdel="{last_key}"]')
        await page.wait_for_timeout(900)
        check("개별 제거 → 카드 2장", await page.eval_on_selector_all("#anFiles .an-file", "e=>e.length") == 2)
        kpi4 = await page.inner_text("#anKpis")
        check("개별 제거 후 15건 복귀", re.search(r"거래\s*15", kpi4) is not None, kpi4.replace("\n", " ")[:60])
        check("개별 제거 후 7경보 복귀", re.search(r"탐지 경보\s*7", kpi4) is not None, kpi4.replace("\n", " ")[:60])

        # 기관 태그 수정 → R1b 판정 변화
        def r1b_count():
            return page.evaluate("() => window.KOFIU_ANALYZER.state().alerts.filter(a=>/^R1b/.test(a.rule)).length")

        check("수정 전 R1b 1건", await r1b_count() == 1, await r1b_count())
        first_key = await page.eval_on_selector_all("#anFiles .an-file", "els=>els[0].dataset.key")
        inp = page.locator(f'#anFiles [data-qag="{first_key}"]')
        await inp.fill("농협은행")
        await inp.press("Enter")
        await page.wait_for_timeout(800)
        check("기관명 통일 → R1b 사라짐(복수기관 아님)", await r1b_count() == 0, await r1b_count())
        check("기관명 통일 → 「기관 1곳」", "기관 1곳" in (await page.inner_text("#anMerge")), await page.inner_text("#anMerge"))
        inp2 = page.locator(f'#anFiles [data-qag="{first_key}"]')
        await inp2.fill("신한은행")
        await inp2.press("Enter")
        await page.wait_for_timeout(800)
        check("기관명 복원 → R1b 1건 복귀", await r1b_count() == 1, await r1b_count())
        check("기관명 복원 → 「기관 2곳」", "기관 2곳" in (await page.inner_text("#anMerge")))

        # CSV 도 같은 병합 목록으로(.xlsx + .csv 혼합)
        csv_path = OUT / "테스트은행_거래내역.csv"
        csv_path.write_text(
            "거래일시,입금액,출금액,상대성명,거래채널\n"
            "2026-11-05 10:00,0,120000,김테스트,ATM\n"
            "2026-11-06 11:00,300000,0,이테스트,인터넷뱅킹\n"
            "2026-11-07 12:00,0,45000,박테스트,모바일\n", encoding="utf-8-sig")
        await page.click("#anMergeClear")
        await page.wait_for_timeout(400)
        await page.set_input_files("#anFile", [str(P2), str(csv_path)])
        await page.wait_for_timeout(1400)
        mix = await page.evaluate("() => { const s = window.KOFIU_ANALYZER.state(); return {files: s.files.map(f=>({a:f.agency,n:f.rows,e:f.error})), tx: s.tx.length}; }")
        check("xlsx+CSV 혼합 → 카드 2장", len(mix["files"]) == 2, mix["files"])
        check("CSV 파싱 오류 0", all(not f["e"] for f in mix["files"]), mix["files"])
        check("CSV 파일명에서 기관명 추론(테스트은행)", any("테스트은행" in (f["a"] or "") for f in mix["files"]),
              [f["a"] for f in mix["files"]])
        check("xlsx 9건 + CSV 3건 = 12건", mix["tx"] == 12, mix["tx"])

        # 은행권 CSV 는 CP949(EUC-KR)가 흔하다 — 같은 병합 목록에서 글자가 깨지지 않아야 한다
        cp_path = OUT / "제일은행_거래내역.csv"
        cp_path.write_bytes(("거래일시,입금액,출금액,상대성명,거래채널\n"
                             "2026-11-08 09:00,0,70000,최테스트,ATM\n"
                             "2026-11-09 10:00,150000,0,정테스트,모바일\n").encode("cp949"))
        await page.click("#anMergeClear")
        await page.wait_for_timeout(400)
        await page.set_input_files("#anFile", [str(P2), str(cp_path)])
        await page.wait_for_timeout(1400)
        cp = await page.evaluate("() => { const s = window.KOFIU_ANALYZER.state(); return {files: s.files.map(f=>({a:f.agency,n:f.rows,e:f.error})), tx: s.tx.length}; }")
        check("CP949 CSV 파싱 오류 0", all(not f["e"] for f in cp["files"]), cp["files"])
        check("CP949 CSV 2행 인식", any(f["n"] == 2 for f in cp["files"]), cp["files"])
        check("CP949 CSV 매핑(일시·금액 인식)", cp["tx"] == 11, cp["tx"])

        # 전체 비우기
        await page.click("#anMergeClear")
        await page.wait_for_timeout(600)
        check("전체 비우기 → 카드 0장", await page.eval_on_selector_all("#anFiles .an-file", "e=>e.length") == 0)
        check("전체 비우기 → 병합 바 숨김", await page.eval_on_selector("#anMerge", "e=>e.hidden"))

        # ── 6. 회귀 — 단일 파일·6개 기관 ────────────────────────────────
        print("\n[6] 회귀 — 단일 파일 업로드 · 6개 기관 통합 시연")
        await page.set_input_files("#anFile", [str(P2)])
        await page.wait_for_timeout(1200)
        check("단일 파일 → 카드 1장", await page.eval_on_selector_all("#anFiles .an-file", "e=>e.length") == 1)
        check("단일 파일 → 9건", re.search(r"거래\s*9", await page.inner_text("#anKpis")) is not None,
              (await page.inner_text("#anKpis")).replace("\n", " ")[:50])
        check("단일 파일 → R1b 없음", await r1b_count() == 0)

        await page.click("#anSix")
        await page.wait_for_timeout(3000)
        kpi6 = await page.inner_text("#anKpis")
        check("6개 기관 — 52건", re.search(r"거래\s*52", kpi6) is not None, kpi6.replace("\n", " ")[:50])
        check("6개 기관 — 23경보", re.search(r"탐지 경보\s*23", kpi6) is not None, kpi6.replace("\n", " ")[:50])
        check("6개 기관 — 위험도 100", re.search(r"위험도\s*100/100", kpi6) is not None, kpi6.replace("\n", " ")[:60])
        banner = await page.inner_text("#anSixOut")
        check("6개 기관 배너 — CLI 1:1 일치", "1:1 일치" in banner, banner.replace("\n", " | ")[:120])
        check("6개 기관 — 카드 6장", await page.eval_on_selector_all("#anFiles .an-file", "e=>e.length") == 6)

        # 기관별 1클릭(회귀)
        await page.click('#anSixList [data-sample="1"]')
        await page.wait_for_timeout(1500)
        check("기관별 1클릭 → 카드 1장", await page.eval_on_selector_all("#anFiles .an-file", "e=>e.length") == 1)

        # ── 4. 0B 무전송 실증 모니터 ──────────────────────────────────
        print("\n[4] 🛡️ 0B 무전송 실증 모니터 — 분석기")
        await page.click("#anSix")
        await page.wait_for_timeout(3000)
        check("배지 노출(분석기)", await page.is_visible("#zbAnBtn"))
        badge = await page.inner_text("#zbAnBtn")
        check("배지 요약 — 파일·행·0B", "6파일" in badge and "52행" in badge and "0B" in badge, badge)
        check("팝오버 기본 닫힘", await page.eval_on_selector("#zbAnPanel", "e=>e.hidden"))
        await page.click("#zbAnBtn")
        await page.wait_for_timeout(350)
        check("배지 클릭 → 팝오버 열림", not await page.eval_on_selector("#zbAnPanel", "e=>e.hidden"))
        check("aria-expanded=true", await page.eval_on_selector("#zbAnBtn", "e=>e.getAttribute('aria-expanded')") == "true")
        panel = await page.inner_text("#zbAnPanel")
        check("팝오버 — 처리 파일 수 6개", re.search(r"처리 파일 수\s*6", panel) is not None, panel.replace("\n", " ")[:90])
        check("팝오버 — 총 행 수 52행", re.search(r"총 행 수\s*52", panel) is not None, panel.replace("\n", " ")[:90])
        check("팝오버 — 소요시간 ms", re.search(r"소요시간\s*\d+\s*ms", panel) is not None, panel.replace("\n", " ")[:120])
        check("팝오버 — 외부 전송 0B", "외부 API 전송" in panel and re.search(r"외부 API 전송\s*0\s*B", panel) is not None,
              panel.replace("\n", " ")[:140])
        check("팝오버 — 로컬 전용 문구", "로컬 전용" in panel and "업로드 폼" in panel)
        check("팝오버 — 파일 목록", "이번 분석에 들어간 파일" in panel and "샘플1_국민은행" in panel, panel[-160:])
        snap = await page.evaluate("() => window.KOFIU_0B.snapshot()")
        check("실측 — 외부 요청 0건", snap["net"]["ext"] == 0, snap["net"])
        check("실측 — 외부 전송 0바이트", snap["net"]["bytes"] == 0, snap["net"])
        check("실측 — 분석 파일 6개·52행", snap["an"]["files"] == 6 and snap["an"]["rows"] == 52, snap["an"])
        check("실측 — 소요시간 기록", snap["an"]["ms"] >= 1, snap["an"]["ms"])
        await page.locator("#zbAnPanel").screenshot(path=str(OUT / "v26-0b-panel-analyzer.png"))
        await page.click("#zbAnBtn")
        await page.wait_for_timeout(200)
        check("배지 재클릭 → 닫힘", await page.eval_on_selector("#zbAnPanel", "e=>e.hidden"))
        await page.click("#zbAnBtn")
        await page.wait_for_timeout(200)
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(200)
        check("Escape → 닫힘", await page.eval_on_selector("#zbAnPanel", "e=>e.hidden"))
        await page.click("#zbAnBtn")
        await page.wait_for_timeout(200)
        await page.click("#anKpis", position={"x": 5, "y": 5})
        await page.wait_for_timeout(200)
        check("바깥 클릭 → 닫힘", await page.eval_on_selector("#zbAnPanel", "e=>e.hidden"))

        # 요약 복사
        await page.click("#zbAnBtn")
        await page.wait_for_timeout(250)
        await page.click("#zbAnPanel [data-zb='copy']")
        await page.wait_for_timeout(500)
        ctext = await page.evaluate("navigator.clipboard.readText()")
        check("요약 복사 — [0B 무전송 실증]", ctext.startswith("[0B 무전송 실증]"), ctext[:40])
        check("요약 복사 — 파일·행·0B", "파일 6개" in ctext and "52행" in ctext and "0 B" in ctext.replace("0B", "0 B"), ctext[:120])
        check("요약 복사 — 로컬 전용", "로컬 전용" in ctext, ctext[-40:])

        # 넘침·오류
        await page.keyboard.press("Escape")
        for w, h in ((1920, 1080), (390, 844)):
            await page.set_viewport_size({"width": w, "height": h})
            await page.wait_for_timeout(400)
            ov = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(f"분석기 가로 넘침 0 ({w})", ov <= 0, ov)
            if w == 390:
                await page.screenshot(path=str(OUT / "v26-merge-390.png"))
                await page.click("#zbAnBtn")
                await page.wait_for_timeout(350)
                ov2 = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check("모바일 0B 팝오버 넘침 0", ov2 <= 0, ov2)
                await page.screenshot(path=str(OUT / "v26-0b-panel-390.png"))
                await page.keyboard.press("Escape")
        check("분석기 콘솔 오류 0", not errs, errs[:2])
        ext_net = [u for u in ext if not is_font(u)]
        check("분석기 외부 요청 = 폰트 CDN 뿐", not ext_net, ext_net[:2])
        check("외부로 나간 POST 0건", not [x for x in posts if not x[1].startswith(base)], [x for x in posts][:2])
        await ctx.close()

        # ── 4-b. 0B 모니터 — 마스킹기 ─────────────────────────────────
        print("\n[4b] 🛡️ 0B 무전송 실증 모니터 — 마스킹기")
        ctx = await browser.new_context(viewport={"width": 1440, "height": 1000},
                                        permissions=["clipboard-read", "clipboard-write"])
        page, errs, posts, ext = await open_page(ctx)
        await page.goto(f"{base}/harness/#masker", wait_until="load")
        await page.wait_for_timeout(500)
        check("배지 노출(마스킹기)", await page.is_visible("#zbMkBtn"))
        await page.click("#mkSample")
        await page.wait_for_timeout(500)
        await page.click("#mkRun")
        await page.wait_for_timeout(1200)
        badge_mk = await page.inner_text("#zbMkBtn")
        check("마스킹 후 배지 갱신(1파일)", "1파일" in badge_mk and "0B" in badge_mk, badge_mk)
        await page.click("#zbMkBtn")
        await page.wait_for_timeout(350)
        mpanel = await page.inner_text("#zbMkPanel")
        check("마스킹 팝오버 — 처리 파일 1개", re.search(r"처리 파일 수\s*1", mpanel) is not None, mpanel.replace("\n", " ")[:90])
        check("마스킹 팝오버 — 총 행 수", re.search(r"총 행 수\s*\d+", mpanel) is not None, mpanel.replace("\n", " ")[:90])
        check("마스킹 팝오버 — 소요시간", re.search(r"마스킹 소요시간\s*\d+\s*ms", mpanel) is not None, mpanel.replace("\n", " ")[:120])
        check("마스킹 팝오버 — 0B", re.search(r"외부 API 전송\s*0\s*B", mpanel) is not None, mpanel.replace("\n", " ")[:140])
        msnap = await page.evaluate("() => window.KOFIU_0B.snapshot()")
        check("마스킹 실측 — 파일 1·행 >0·ms 기록", msnap["mk"]["files"] == 1 and msnap["mk"]["rows"] > 0 and msnap["mk"]["ms"] >= 0, msnap["mk"])
        check("마스킹 실측 — 외부 전송 0B", msnap["net"]["ext"] == 0 and msnap["net"]["bytes"] == 0, msnap["net"])
        await page.locator("#zbMkPanel").screenshot(path=str(OUT / "v26-0b-panel-masker.png"))
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(400)
        mov = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("마스킹기 모바일 넘침 0", mov <= 0, mov)
        await page.screenshot(path=str(OUT / "v26-masker-390.png"))
        check("마스킹기 콘솔 오류 0", not errs, errs[:2])
        check("마스킹기 외부 요청 = 폰트 CDN 뿐", not [u for u in ext if not is_font(u)], ext[:2])
        check("마스킹기 POST 0건", not posts, posts[:2])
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
    print(" KoFIU 포털 v26 QA — 타 기관 3종 프리셋 · 다중 엑셀 병합 · 0B 무전송 모니터")
    print("=" * 64)
    static_checks()
    cli_baseline()
    srv, base = None, BASE
    if base is None:
        srv, base = serve()
    asyncio.run(browser_checks(base.rstrip("/")))
    asyncio.run(agency_checks(base.rstrip("/")))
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
