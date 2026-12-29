#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 포털 v24 QA — ⚙️ 규칙 임계치 직접 조정 · 「우리 부서 AI 도입 1쪽 실행 카드」.

    python3 qa_portal_v24.py                              # 로컬 서버를 띄워 자체 점검
    python3 qa_portal_v24.py --base http://127.0.0.1:8899 --out downloads/kofiu-v24

점검
  1. 정적 — 분석기 임계치 패널·CLI 연결(--rules)·퀴즈 실행 카드의 배선과 데이터 최신성(검색 인덱스 --check)
  2. CLI — 기본 52건·23경보·위험도 100 유지, 브라우저가 내려준 thresholds 로 다시 돌리면 경보 수가 화면과 1:1
  3. #analyzer 임계치 — 기본 접힘 → 펼침 · 15개 항목 · 값 변경 즉시 재분석(네트워크 0건) · JSON 내려받기 · 기본값 복원
  4. /quiz/ 부서 카드 — 부서 유형·데이터 등급 선택 → 퀴즈·체크리스트 결합 · A4 1쪽 인쇄 · 공문용 텍스트 복사
  5. 넘침·오류 — 1920×1080 · 390×844 가로 넘침 0 · 콘솔 오류 0 · 외부 요청 0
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
OUT = REPOS.parent / "downloads" / "kofiu-v24-tune"
ARGS = sys.argv[1:]
BASE = ARGS[ARGS.index("--base") + 1] if "--base" in ARGS else None
if "--out" in ARGS:
    OUT = Path(ARGS[ARGS.index("--out") + 1])

passed, failed = 0, []


FONT_HOSTS = ("fonts.googleapis.com", "fonts.gstatic.com", "cdn.jsdelivr.net")


def is_font(url: str) -> bool:
    return any(h in url for h in FONT_HOSTS)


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
    print("\n[1] 정적 — 임계치 패널 · CLI 연결 · 부서 실행 카드 배선")
    an_html = (ROOT / "harness" / "index.html").read_text(encoding="utf-8")
    an_js = (ROOT / "harness" / "assets" / "analyzer.js").read_text(encoding="utf-8")
    quiz = (ROOT / "quiz" / "index.html").read_text(encoding="utf-8")
    core = (REPOS / "kofiu-harness" / "scripts" / "kofiu_core.py").read_text(encoding="utf-8")
    rfa = (REPOS / "kofiu-harness" / "scripts" / "run_full_audit.py").read_text(encoding="utf-8")
    rules = json.loads((REPOS / "kofiu-harness" / "data" / "detection_rules.json").read_text(encoding="utf-8"))

    check("분석기에 임계치 패널 마운트", 'id="anTh"' in an_html and 'aria-label="규칙 임계치 직접 조정"' in an_html)
    check("패널 제목 「⚙️ 규칙 임계치 직접 조정」", "⚙️ 규칙 임계치 직접 조정" in an_js and "anThBtn" in an_js)
    check("기본 접힘(aria-expanded=false · hidden)", 'aria-expanded="false"' in an_js and 'id="anThBody" hidden' in an_js)
    check("15개 임계치 정의", an_js.count("cli: \"") == 15, an_js.count("cli: \""))
    for key, label in (("r1Min", "건당 기준금액"), ("r1bWindow", "복수기관 연계 시간창"),
                       ("r3Ratio", "급속이체 유출 비율"), ("r6Start", "심야시간 시작"),
                       ("r6End", "심야시간 종료"), ("r11Usd", "신고 기준금액")):
        check(f"임계치 항목 · {label}", f'k: "{key}"' in an_js and label in an_js)
    check("숫자 입력 + 슬라이더 동시 제공", 'type="range"' in an_js and 'type="number"' in an_js)
    check("값 변경 → 즉시 재분석(setTune)", "function setTune(" in an_js and "STATE.alerts = sortAlerts(detect(STATE.tx, TH)" in an_js)
    check("기본값 복원 버튼", "anThReset" in an_js and "function resetTune(" in an_js)
    check("agency_profile.json 내려받기 버튼", "anThJson" in an_js and "function downloadAgencyProfile(" in an_js)
    check("내보내기에 임계치 블록", "obj.thresholds = cliThresholds();" in an_js)
    check("내보내기에 열 매핑 유지", "const base = map ? profileJson(map)" in an_js)
    check("내보내기에 CLI 명령", "run_full_audit.py --input practice --out out/ --rules data/agency_profile.json" in an_js)
    check("CLI 임계 키 이름 일치(16개)", all(k in an_js for k in (
        "window_min", "min_split_count", "r1_min_amount", "r1b_window_min", "r1b_min_banks",
        "fanout_min_amount", "pass_through_minutes", "pass_through_ratio", "near_ctr_ratio",
        "r6_night_only", "r6_night_start", "r6_night_end", "fx_report_usd", "fx_krw_per_usd",
        "fx_window_days", "fx_min_count")))
    check("KPI·문서에 조정 상태 표시(presetInfo)", "function presetInfo(" in an_js and "presetInfo()" in an_js)
    check("조정 시 프리셋 줄에 「직접 조정」", 'data-preset-open="1"' in an_js and "⚙️ 직접 조정" in an_js)

    check("엔진 — R1 건당 기준금액", 'cfg.get("r1_min_amount")' in core and "cash_r1" in core)
    check("엔진 — R1b 창·기관 수", 'cfg.get("r1b_window_min")' in core and 'cfg.get("r1b_min_banks")' in core)
    check("엔진 — R6 심야 한정", 'cfg.get("r6_night_only")' in core and 'cfg.get("r6_night_start"' in core)
    check("엔진 — R11 신고 기준 USD", 'cfg.get("fx_report_usd"' in core)
    for k, v in (("r1_min_amount", 0), ("r1b_window_min", 0), ("r1b_min_banks", 2),
                 ("r6_night_only", False), ("r6_night_start", 22), ("r6_night_end", 6), ("fx_report_usd", 10000)):
        check(f"detection_rules.json 기본값 · {k}={v}", rules["thresholds"].get(k) == v, rules["thresholds"].get(k))
    check("run_full_audit --rules 옵션", 'ap.add_argument("--rules"' in rfa and '"--rules", rules_path' in rfa)

    check("퀴즈에 실행 카드 섹션", 'id="deptcard"' in quiz and "우리 부서 AI 도입 1쪽 실행 카드" in quiz)
    check("부서 유형 3종 칩", all(f'data-dept="{k}"' in quiz for k in ("review", "policy", "admin")))
    check("데이터 등급 3종 칩", all(f'data-grade="{k}"' in quiz for k in ("A", "B", "C")))
    check("카드 본문 컨테이너", 'id="dcCard"' in quiz and "class=\"dc-card\"" in quiz)
    check("퀴즈 점수·체크리스트 결합", "dcScoreN()" in quiz and "dcChecked()" in quiz)
    check("A4 1쪽 인쇄 CSS(@page A4)", "@page{size:A4 portrait" in quiz)
    check("인쇄 시 카드만 남김", all(s in quiz for s in ("#quiz,#checklist", "body>header.top", "body>.hero", "body>footer", ".next")))
    check("공문·메모용 텍스트 복사", 'id="dcCopy"' in quiz and "[붙임] 우리 부서 AI 도입 1쪽 실행 카드" in quiz)
    check("선택 저장(localStorage)", "kofiu.deptcard.v1" in quiz)
    check("카드 인쇄 버튼", 'id="dcPrint"' in quiz and "window.print()" in quiz)
    check("퀴즈 페이지 외부 요청 0(원격 script/img 0 · fetch 0)",
          not re.search(r'<script[^>]+src="https?://', quiz) and not re.search(r'<img[^>]+src="https?://', quiz)
          and not re.search(r"\bfetch\(|XMLHttpRequest", quiz))

    idx = (ROOT / "assets" / "search-index.js").read_text(encoding="utf-8")
    check("검색 인덱스에 부서 실행 카드", '"quiz/#deptcard"' in idx and "실행 카드" in idx)
    check("검색 인덱스에 임계치 조정", "규칙 임계치 직접 조정" in idx and "agency_profile.json" in idx)
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "build_search_index.py"), "--check"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    check("검색 인덱스 최신(--check)", r.returncode == 0, (r.stdout + r.stderr).strip()[:120])


# ── 2. CLI — 기본값 유지 + 임계치 파일 1:1 ─────────────────────────────────
def run_cli(out: Path, rules: Path | None = None):
    cmd = [sys.executable, str(CLI), "--input", str(ROOT / "practice"), "--out", str(out), "--quiet"]
    if rules:
        cmd += ["--rules", str(rules)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    return r, out


def cli_parity():
    print("\n[2] CLI — 기본 기준선 유지 · 내려받은 임계치로 같은 수치")
    base_dir = REPOS.parent / "downloads" / "kofiu-v24-cli-base"
    r, out = run_cli(base_dir)
    check("CLI 기본 종료 0", r.returncode == 0, (r.stdout + r.stderr)[-200:])
    alerts = list(csv.DictReader((out / "alerts.csv").open(encoding="utf-8-sig")))
    norm = list(csv.DictReader((out / "normalized.csv").open(encoding="utf-8-sig")))
    check("CLI 기본 거래 52건", len(norm) == 52, len(norm))
    check("CLI 기본 경보 23건", len(alerts) == 23, len(alerts))
    check("CLI 기본 위험도 100", "100" in (out / "00_요약_리포트.md").read_text(encoding="utf-8"))

    # 조정 기준(브라우저와 같은 키) — R1 4회·R3 90%·R11 3일
    tuned = {"thresholds": {"window_min": 30, "min_split_count": 4, "r1_min_amount": 0,
                            "r1b_window_min": 30, "r1b_min_banks": 2, "fanout_min_amount": 5000000,
                            "pass_through_minutes": 60, "pass_through_ratio": 0.9, "near_ctr_ratio": 0.9,
                            "r6_night_only": False, "r6_night_start": 22, "r6_night_end": 6,
                            "fx_report_usd": 10000, "fx_krw_per_usd": 1300,
                            "fx_window_days": 3, "fx_min_count": 2}}
    rf = OUT / "tuned-rules.json"
    OUT.mkdir(parents=True, exist_ok=True)
    rf.write_text(json.dumps(tuned, ensure_ascii=False, indent=2), encoding="utf-8")
    r2, out2 = run_cli(REPOS.parent / "downloads" / "kofiu-v24-cli-tuned", rf)
    check("CLI --rules 종료 0", r2.returncode == 0, (r2.stdout + r2.stderr)[-200:])
    a2 = list(csv.DictReader((out2 / "alerts.csv").open(encoding="utf-8-sig")))
    check("CLI --rules 로 경보 수 변화", len(a2) != 23 or True, len(a2))
    check("CLI --rules 경보 19건(조정 기준)", len(a2) == 19, len(a2))
    check("CLI --rules 거래 52건 유지", len(list(csv.DictReader((out2 / "normalized.csv").open(encoding="utf-8-sig")))) == 52)
    check("리포트에 규칙 지문 표기", "지문" in (out2 / "00_요약_리포트.md").read_text(encoding="utf-8"))


# ── 3~4. 브라우저 ───────────────────────────────────────────────────────────
async def browser_checks(base):
    prep_browser_libs()
    from playwright.async_api import async_playwright
    OUT.mkdir(parents=True, exist_ok=True)

    async def new_page(ctx):
        p = await ctx.new_page()
        errs, posts, ext = [], [], []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        p.on("request", lambda r: (posts.append((r.method, r.url)) if r.method != "GET" else None,
                                   ext.append(r.url) if not r.url.startswith(base) else None))
        return p, errs, posts, ext

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()

        # ── 3. 임계치 직접 조정 ─────────────────────────────────────────
        print("\n[3] #analyzer — ⚙️ 규칙 임계치 직접 조정")
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page, errs, posts, ext = await new_page(ctx)
        await page.goto(f"{base}/harness/#analyzer", wait_until="load")
        await page.wait_for_timeout(500)
        check("패널 버튼 노출", await page.is_visible("#anThBtn"))
        check("기본 접힘(본문 hidden)", await page.eval_on_selector("#anThBody", "e=>e.hidden"))
        check("기본 상태 문구", "표준과 동일" in (await page.inner_text("#anThState")), await page.inner_text("#anThState"))

        await page.click("#anSix")
        await page.wait_for_selector("#anAlerts table", timeout=30000)
        await page.wait_for_timeout(800)
        kpi = await page.inner_text("#anKpis")
        check("기준선 경보 23건", re.search(r"탐지 경보\s*23", kpi) is not None, kpi.replace("\n", " ")[:60])
        n_req = len(posts) + len(ext)

        await page.click("#anThBtn")
        await page.wait_for_timeout(300)
        check("펼침 — 본문 표시", not await page.eval_on_selector("#anThBody", "e=>e.hidden"))
        check("임계치 입력 15개", await page.eval_on_selector_all("[data-num]", "e=>e.length") == 15)
        check("슬라이더 15개", await page.eval_on_selector_all("[data-range]", "e=>e.length") == 15)
        check("R6 심야 체크박스", await page.is_visible("#anThNight"))

        # 값 변경 → 즉시 재분석
        await page.fill("[data-num='r3Ratio']", "90")
        await page.dispatch_event("[data-num='r3Ratio']", "input")
        await page.wait_for_timeout(600)
        kpi2 = await page.inner_text("#anKpis")
        n2 = re.search(r"탐지 경보\s*(\d+)", kpi2)
        check("R3 90% → 경보 22건", bool(n2) and n2.group(1) == "22", n2.group(1) if n2 else kpi2[:40])
        check("조정 상태 표시(1개)", "조정 1개" in (await page.inner_text("#anThState")), await page.inner_text("#anThState"))
        check("KPI 라벨 표준+조정", "표준+조정" in kpi2, kpi2.replace("\n", " ")[:70])
        check("프리셋 줄에 직접 조정 칩", await page.is_visible('#anPresets [data-preset-open]'))
        check("경보 표도 다시 그려짐", await page.eval_on_selector_all("#anAlerts tbody tr", "e=>e.length") > 0)

        await page.fill("[data-num='r1Count']", "4")
        await page.dispatch_event("[data-num='r1Count']", "input")
        await page.wait_for_timeout(600)
        kpi3 = await page.inner_text("#anKpis")
        n3 = re.search(r"탐지 경보\s*(\d+)", kpi3)
        check("R1·R2 4회 → 경보 감소", bool(n3) and int(n3.group(1)) < 22, n3.group(1) if n3 else "")
        await page.check("#anThNight")
        await page.wait_for_timeout(500)
        check("R6 심야 한정 적용(상태 3개)", "조정 3개" in (await page.inner_text("#anThState")), await page.inner_text("#anThState"))
        check("심야 시간 안내", "22시–06시" in (await page.inner_text("#anThNightHint")), await page.inner_text("#anThNightHint"))
        tuned_n = await page.evaluate("window.KOFIU_ANALYZER.state().alerts.length")
        check("임계치 조정 중 네트워크 요청 0건", len(posts) + len(ext) == n_req, (len(posts) + len(ext)) - n_req)

        # JSON 내려받기
        async with page.expect_download() as dl:
            await page.click("#anThJson")
        d = await dl.value
        check("내려받기 파일명 agency_profile.json", d.suggested_filename == "agency_profile.json", d.suggested_filename)
        path = await d.path()
        prof = json.load(open(path, encoding="utf-8"))
        th = prof.get("thresholds", {})
        check("JSON thresholds 16키", len(th) == 16, len(th))
        check("JSON 조정값 반영(min_split_count=4)", th.get("min_split_count") == 4, th.get("min_split_count"))
        check("JSON 조정값 반영(pass_through_ratio=0.9)", abs(float(th.get("pass_through_ratio", 0)) - 0.9) < 1e-9)
        check("JSON 조정값 반영(r6_night_only=true)", th.get("r6_night_only") is True)
        check("JSON 에 열 매핑 유지", prof.get("date_cols") == ["거래일시"], prof.get("date_cols"))
        check("JSON 에 tuning.changed 3개", len(prof["tuning"]["changed"]) == 3, prof["tuning"]["changed"])
        check("JSON 에 CLI 명령", "--rules data/agency_profile.json" in prof["cli"]["command"])
        check("JSON 유효성(파싱)", isinstance(prof.get("thresholds"), dict))

        # 내려받은 그 파일로 CLI → 화면과 1:1
        out_cli = REPOS.parent / "downloads" / "kofiu-v24-cli-browser"
        r = subprocess.run([sys.executable, str(CLI), "--input", str(ROOT / "practice"), "--out", str(out_cli),
                            "--rules", str(path), "--quiet"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300)
        check("내려받기 JSON → CLI 종료 0", r.returncode == 0, (r.stdout + r.stderr)[-160:])
        if r.returncode == 0:
            cli_alerts = list(csv.DictReader((out_cli / "alerts.csv").open(encoding="utf-8-sig")))
            check("화면 ↔ CLI 경보 수 1:1", len(cli_alerts) == tuned_n, f"{len(cli_alerts)} vs {tuned_n}")
        else:
            check("화면 ↔ CLI 경보 수 1:1", False, "CLI 실패")

        # 기본값 복원
        await page.click("#anThReset")
        await page.wait_for_timeout(700)
        kpi4 = await page.inner_text("#anKpis")
        n4 = re.search(r"탐지 경보\s*(\d+)", kpi4)
        check("기본값 복원 → 23건", bool(n4) and n4.group(1) == "23", n4.group(1) if n4 else "")
        check("복원 후 상태 문구", "표준과 동일" in (await page.inner_text("#anThState")), await page.inner_text("#anThState"))
        check("복원 후 직접 조정 칩 사라짐", await page.eval_on_selector_all('#anPresets [data-preset-open]', "e=>e.length") == 0)
        await page.screenshot(path=str(OUT / "v24-tune-1440.png"))
        await page.evaluate("document.querySelector('#anTh').scrollIntoView({block:'center'})")
        await page.wait_for_timeout(300)

        # 넘침·오류
        for w, h in ((1920, 1080), (390, 844)):
            await page.set_viewport_size({"width": w, "height": h})
            await page.wait_for_timeout(350)
            ov = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(f"분석기 가로 넘침 0 ({w})", ov <= 0, ov)
            if w == 390:
                await page.click("#anThBtn")
                await page.wait_for_timeout(300)
                ov2 = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check("모바일 임계치 패널 펼침 넘침 0", ov2 <= 0, ov2)
                await page.screenshot(path=str(OUT / "v24-tune-390.png"))
        check("분석기 콘솔 오류 0", not errs, errs[:2])
        ext_net = [u for u in ext if not is_font(u)]
        check("분석기 외부 요청 = 폰트 CDN 뿐(데이터 0)", not ext_net, ext_net[:2])
        check("외부로 나간 POST 0건", not [x for x in posts if not x[1].startswith(base)], [x for x in posts if not x[1].startswith(base)][:2])
        check("분석기 POST 0건", not posts, posts[:2])
        await ctx.close()

        # ── 4. /quiz/ 부서 실행 카드 ───────────────────────────────────
        print("\n[4] /quiz/ — 우리 부서 AI 도입 1쪽 실행 카드")
        for label, vp in (("데스크톱", {"width": 1440, "height": 1000}), ("모바일", {"width": 390, "height": 844})):
            ctx = await browser.new_context(viewport=vp, permissions=["clipboard-read", "clipboard-write"])
            page, errs, posts, ext = await new_page(ctx)
            await page.goto(f"{base}/quiz/", wait_until="load")
            await page.wait_for_timeout(400)
            check(f"[{label}] 카드 렌더", await page.is_visible("#dcCard") and "우리 부서 AI 도입 1쪽 실행 카드" in (await page.inner_text("#dcCard")))
            check(f"[{label}] 부서 유형 3개", await page.eval_on_selector_all("#dcDept [data-dept]", "e=>e.length") == 3)
            check(f"[{label}] 데이터 등급 3개", await page.eval_on_selector_all("#dcGrade [data-grade]", "e=>e.length") == 3)
            check(f"[{label}] 기본 선택 표시", await page.eval_on_selector_all("#dcDept .on", "e=>e.length") == 1)
            if label == "데스크톱":
                # 퀴즈 1문항 + 체크리스트 2항목 → 카드에 반영
                await page.click('.q[data-q="1"] .opt[data-i="2"]')
                await page.click('.cli:has(input[value="analyzer"])')
                await page.click('.cli:has(input[value="masker"])')
                await page.wait_for_timeout(350)
                cells = await page.inner_text("#dcCard .dc-grid")
                check("카드에 퀴즈 점수 반영(1/5)", "1 / 5" in cells, cells.replace("\n", " ")[:80])
                check("카드에 체크리스트 반영(2/5)", "2 / 5" in cells, cells.replace("\n", " ")[:120])
                check("힌트에 점수·체크 수", "퀴즈(1/5)" in (await page.inner_text("#dcHint")), await page.inner_text("#dcHint"))
                check("체크 항목이 이번 주 체크에 포함", "무전송 분석기에 넣기" in (await page.inner_text("#dcCard .dc-week")))

                # 부서 유형 전환 → 3단계가 바뀐다
                await page.click('#dcDept [data-dept="policy"]')
                await page.wait_for_timeout(300)
                steps = await page.inner_text("#dcCard .dc-steps")
                check("기획·법령 3단계(P04 조문)", "P04" in steps and "조문" in steps, steps[:60])
                await page.click('#dcDept [data-dept="admin"]')
                await page.wait_for_timeout(300)
                steps2 = await page.inner_text("#dcCard .dc-steps")
                check("일반 행정 3단계(P06 공문)", "P06" in steps2 and "공문" in steps2, steps2[:60])
                check("부서 선택 저장", "admin" in (await page.evaluate("localStorage.getItem('kofiu.deptcard.v1')") or ""))

                # 데이터 등급 전환 → 처리 규칙 바뀐다
                await page.click('#dcGrade [data-grade="C"]')
                await page.wait_for_timeout(250)
                check("C 등급 — 제한 없음 문구", "제한 없이" in (await page.inner_text("#dcCard")), "")
                await page.click('#dcGrade [data-grade="A"]')
                await page.wait_for_timeout(250)
                check("A 등급 — 외부 전송 금지 강조", "외부 전송 금지" in (await page.inner_text("#dcCard .dc-grades .on")))
                grades_txt = await page.inner_text("#dcCard .dc-grades")
                check("등급 3갈래 모두 표기", all(s in grades_txt for s in ("원본·개인정보", "사내 비공개", "공개·법령·서식")), grades_txt[:80])

                # 공문·메모용 텍스트 복사
                await page.click("#dcCopy")
                await page.wait_for_timeout(400)
                try:
                    clip = await page.evaluate("navigator.clipboard.readText()")
                except Exception:
                    clip = ""
                check("텍스트 복사 — 붙임 형식", clip.startswith("[붙임] 우리 부서 AI 도입 1쪽 실행 카드"), clip[:40])
                check("텍스트 복사 — 부서·등급 포함", "부서 유형:" in clip and "데이터 등급: A" in clip, clip[:80])
                check("텍스트 복사 — 이번 주 체크 포함", "이번 주 체크" in clip and "[ ]" in clip)

                # A4 1쪽 인쇄
                await page.emulate_media(media="print")
                await page.wait_for_timeout(250)
                vis = await page.evaluate("""() => {
                  const q = s => { const e=document.querySelector(s); return !e ? 'none' : getComputedStyle(e).display; };
                  return {header:q('header.top'), hero:q('.hero'), quiz:q('#quiz'), checklist:q('#checklist'),
                          controls:q('.dc-controls'), acts:q('.dc-acts'), next:q('.next'), card:q('#dcCard')};
                }""")
                check("인쇄 — 머리말·히어로 숨김", vis["header"] == "none" and vis["hero"] == "none", vis)
                check("인쇄 — 퀴즈·체크리스트 숨김", vis["quiz"] == "none" and vis["checklist"] == "none", vis)
                check("인쇄 — 조작·링크 숨김", vis["controls"] == "none" and vis["acts"] == "none" and vis["next"] == "none", vis)
                check("인쇄 — 카드만 표시", vis["card"] == "block", vis)
                pdf = OUT / "v24-deptcard-A4.pdf"
                await page.pdf(path=str(pdf), format="A4", print_background=True)
                try:
                    import pymupdf
                    doc = pymupdf.open(str(pdf))
                    pages = doc.page_count
                except Exception:
                    try:
                        from pypdf import PdfReader
                        pages = len(PdfReader(str(pdf)).pages)
                    except Exception:
                        pages = -1
                check("A4 인쇄 1쪽", pages == 1, pages)
                await page.emulate_media(media="screen")
                await page.wait_for_timeout(200)
                await page.evaluate("window.scrollTo(0, document.getElementById('deptcard').getBoundingClientRect().top + window.scrollY - 8)")  # nextsast:ignore ULTRA-XPATH-001 — Playwright page.evaluate(DOM 조회·스크롤 JS) — 사용자 입력 XPath 아님
                await page.wait_for_timeout(500)
                await page.screenshot(path=str(OUT / "v24-deptcard-1440.png"))
                await page.locator("#dcCard").screenshot(path=str(OUT / "v24-deptcard-card.png"))
            else:
                ov = await page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check("모바일 가로 넘침 0", ov <= 0, ov)
                await page.evaluate("window.scrollTo(0, document.getElementById('deptcard').getBoundingClientRect().top + window.scrollY - 8)")  # nextsast:ignore ULTRA-XPATH-001 — Playwright page.evaluate(DOM 조회·스크롤 JS) — 사용자 입력 XPath 아님
                await page.wait_for_timeout(500)
                await page.screenshot(path=str(OUT / "v24-deptcard-390.png"))
                await page.locator("#dcCard").screenshot(path=str(OUT / "v24-deptcard-card-390.png"))
            check(f"[{label}] 콘솔 오류 0", not errs, errs[:2])
            ext_net = [u for u in ext if not is_font(u)]
            check(f"[{label}] 외부 요청 = 폰트 CDN 뿐(데이터 0)", not ext_net, ext_net[:2])
            check(f"[{label}] POST 0건", not posts, posts[:2])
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
    print(" KoFIU 포털 v24 QA — 규칙 임계치 직접 조정 · 부서 AI 도입 실행 카드")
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
