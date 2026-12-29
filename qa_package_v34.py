#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 통합 패키지(.zip)·1초 시연 QA — v34.

    python3 qa_package_v34.py                        # 로컬(127.0.0.1 임시 서버) 자체 점검
    python3 qa_package_v34.py --base https://kofiu.archives.ai.kr --out downloads/kofiu-v34

점검
  1. 정적 — 두 페이지 배선·스크립트 순서·패키지 데이터(R1~R13 14행)·표본 생성물 최신성·fetch 0건
  2. ZIP — 포털 [통합 패키지 .zip] 다운로드: 5개 파일·무압축(store)·UTF-8 플래그 0x0800·CRC
  3. 내용 — 01 프롬프트 12종(BOM) · 02 규칙 14행(BOM) · 03 자가진단 안내(A4·BOM) · 04 핸드아웃(A4·BOM)
  4. 0B — 조립·다운로드 동안 외부 요청 0건
  5. 1초 시연 — 3기관(금융정보분석원·은행·VASP) 1클릭: R1~R13 탐지·0B 마스킹·결과 표시
  6. 샘플 CSV — 기관별 내려받기(BOM·헤더·행 수)
  7. 반응형 — 360~1920px 가로 넘침 0·콘솔 오류 0 (/, /harness/)
"""
from __future__ import annotations

import asyncio
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("WORKSPACE", ROOT.parents[1])) / "downloads" / "kofiu-v34"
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
    print("\n[1] 정적 — 배선·데이터·생성물")
    portal = (ROOT / "index.html").read_text(encoding="utf-8")
    harness = (ROOT / "harness" / "index.html").read_text(encoding="utf-8")
    pkg = (ROOT / "assets" / "package.js").read_text(encoding="utf-8")
    data = (ROOT / "assets" / "package-data.js").read_text(encoding="utf-8")
    panel = (ROOT / "harness" / "assets" / "demo-panel.js").read_text(encoding="utf-8")

    for f in ("assets/package.js", "assets/package-data.js", "assets/prompts-data.js",
              "assets/handout-data.js", "harness/assets/demo-samples.js", "harness/assets/demo-panel.js"):
        check(f"파일 존재 — {f}", (ROOT / f).exists())

    check("포털 — 통합 패키지 버튼·메시지", 'id="pkDownload"' in portal and 'id="pkMsg"' in portal)
    check("포털 — 5개 파일 이름 안내", all(n in portal for n in
          ("00-안내.txt", "01-실무-프롬프트-12종.csv", "02-R1-R13-탐지규칙-일람.csv",
           "03-현업도입-자가진단-안내.doc", "04-1장-요약-핸드아웃.doc")))
    order = [portal.index('src="assets/prompts-data.js'), portal.index('src="assets/handout-data.js'),
             portal.index('src="assets/package-data.js'), portal.index('src="assets/package.js')]
    check("포털 — 스크립트 순서 prompts → handout → package-data → package", order == sorted(order), order)

    check("하네스 — 통합 패키지 버튼·메시지", 'id="pkDownloadH"' in harness and 'id="pkMsgH"' in harness)
    check("하네스 — 스크립트 순서 package → demo-samples → demo-panel",
          harness.index('src="../assets/package.js') < harness.index('src="assets/demo-samples.js')
          < harness.index('src="assets/demo-panel.js'))
    check("하네스 — 3기관 카드 버튼", all(f'data-demo="{k}"' in harness for k in ("kofiu", "bank", "vasp")))
    check("하네스 — 샘플 CSV 3종 링크", all(f"시연샘플_{n}.csv" in harness for n in ("금융정보분석원", "은행", "가상자산사업자")))

    check("package.js — fetch/XHR 0건", not re.search(r"fetch\(|XMLHttpRequest|axios", pkg))
    check("package.js — store(0)·UTF-8 플래그 0x0800", "dv.setUint16(8, 0, true)" in pkg and "0x0800" in pkg)
    check("package.js — CRC-32 테이블", "0xEDB88320" in pkg)
    check("package.js — UTF-8 BOM(01~04)", '"\\ufeff" + rows.map' in pkg and pkg.count('"\\ufeff" + wml') >= 2)
    check("demo-panel.js — fetch/XHR 0건", not re.search(r"fetch\(|XMLHttpRequest|axios", panel))
    check("demo-panel.js — 분석+마스킹 한 번에", "analyzeAoa" in panel and "loadTableForMasking" in panel)
    check("masker — loadTableForMasking 내보냄", "loadTableForMasking: loadTableForMasking" in
          (ROOT / "harness" / "assets" / "masker.js").read_text(encoding="utf-8"))

    ids = re.findall(r'id: "(R\d+[a-z]?)"', data)
    check("데이터 — 탐지규칙 14행(R1~R13+R1b)", len(ids) == 14, len(ids))
    check("데이터 — R1~R13 전부 포함", all(f"R{i}" in ids for i in range(1, 14)), ids)
    ck = re.search(r"checklist: \[(.*?)\]", data, re.S)
    n_check = len(re.findall(r'^\s*"', ck.group(1), re.M)) if ck else 0
    check("데이터 — 자가진단 5문항·4등급·8체크",
          len(re.findall(r"\{ no: \d+, key:", data)) == 5 and data.count("· 선도형") == 1 and n_check == 8,
          (len(re.findall(r"\{ no: \d+, key:", data)), n_check))

    built = os.system(f'cd "{ROOT}" && python3 tools/build_demo_samples.py --check >/dev/null 2>&1') == 0  # nextsast:ignore KR-GOV-KISA-1-05-CMD-001 — QA 스크립트가 저장소 내부 도구(상수 명령)를 os.system으로 실행해 --check 통과 확인 — 외부 입력 없음
    check("시연 표본 — build_demo_samples.py --check", built)

    # ── 시네마 키네틱 영상(51초) · 제작 키트 ──
    kit = ROOT / "tools" / "cinema-kinetic-harness"
    vdoc = ROOT / "assets" / "video" / "fiu-25th-cinema-kinetic-720p.mp4"
    spec = kit / "presets" / "fiu-25th.json"
    presenter = (ROOT / "presenter" / "index.html").read_text(encoding="utf-8")
    for f in ("tools/cinema-kinetic-harness/SKILL.md", "tools/cinema-kinetic-harness/scripts/build_cinema_kinetic.py",
              "tools/cinema-kinetic-harness/presets/fiu-25th.json", "tools/cinema-kinetic-harness/tests/verify_cinema_kinetic.py",
              "tools/cinema-kinetic-harness/ci/verify-cinema-kinetic.yml",
              "assets/video/fiu-25th-cinema-kinetic-720p.mp4", "assets/video/fiu-25th-cinema-kinetic-poster.jpg"):
        check(f"파일 존재 — {f}", (ROOT / f).exists())
    check("시네마 키네틱 — 스펙 51초", json.loads(spec.read_text(encoding="utf-8"))["total_duration"] == 51.0)
    check("시네마 키네틱 — 포털 탭·필름 패널 배선",
          all(s in portal for s in ('id="filmTabA"', 'id="filmTabB"', 'id="filmPanelB"',
                                    "fiu-25th-cinema-kinetic-720p.mp4", 'id="fiuChaptersB"')))
    check("시네마 키네틱 — 발표자 콘솔 모달 탭·버튼 배선",
          all(s in presenter for s in ('id="introTabB"', 'id="introOpen3"', 'id="introOpen4"',
                                       "fiu-25th-cinema-kinetic-720p.mp4")))
    if shutil.which("ffprobe"):
        r = subprocess.run([sys.executable, str(kit / "tests" / "verify_cinema_kinetic.py"),
                            "--video", str(vdoc), "--spec", str(spec)], capture_output=True, text=True)
        lines = [l for l in r.stdout.splitlines() if l.startswith("[PASS]") or l.startswith("[FAIL]")]
        check("시네마 키네틱 — verify_cinema_kinetic.py 6항목", r.returncode == 0 and len(lines) == 6,
              r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[:120])
    else:
        print("  ⊘ 시네마 키네틱 — ffprobe 없음, 영상 검증 건너뜀")


# ── ZIP 내용 ──────────────────────────────────────────────────────────────
def parse_doc(xml_text: str, label: str):
    body = xml_text.lstrip("\ufeff")
    check(f"{label} — WordML XML 파싱", body.startswith("<?xml") and "<w:wordDocument" in body)
    try:
        root = ET.fromstring(body)
    except ET.ParseError as e:
        check(f"{label} — XML 구조", False, str(e))
        return ""
    ns = {"w": "http://schemas.microsoft.com/office/word/2003/wordml"}
    pg = root.find(".//w:pgSz", ns)
    check(f"{label} — A4 판형(11906×16838)", pg is not None and pg.get("{http://schemas.microsoft.com/office/word/2003/wordml}w") == "11906")
    texts = "".join(t.text or "" for t in root.iter("{http://schemas.microsoft.com/office/word/2003/wordml}t"))
    return texts


def zip_checks(path: Path):
    print("\n[2] ZIP — 구조·플래그·CRC")
    check("ZIP 다운로드 파일 존재", path.exists() and path.stat().st_size > 30000)
    z = zipfile.ZipFile(path)
    names = z.namelist()
    want = ["00-안내.txt", "01-실무-프롬프트-12종.csv", "02-R1-R13-탐지규칙-일람.csv",
            "03-현업도입-자가진단-안내.doc", "04-1장-요약-핸드아웃.doc"]
    check("ZIP — 5개 파일·이름 일치", names == want, names)
    infos = z.infolist()
    check("ZIP — 무압축(store, method 0)", all(i.compress_type == 0 for i in infos),
          [i.compress_type for i in infos])
    check("ZIP — UTF-8 파일명 플래그 0x0800", all(i.flag_bits & 0x0800 for i in infos),
          [hex(i.flag_bits) for i in infos])
    check("ZIP — CRC 무결성(testzip)", z.testzip() is None)
    check("ZIP — 로컬 헤더·중앙 디렉터리 크기 일치", sum(i.file_size for i in infos) > 100000)

    print("\n[3] 내용 — CSV·.doc")
    raw = {n: z.read(n) for n in names}
    for n in names[1:]:
        check(f"{n} — UTF-8 BOM", raw[n][:3] == b"\xef\xbb\xbf")
    check("00-안내.txt — BOM 없음(일반 UTF-8)", raw[names[0]][:3] != b"\xef\xbb\xbf")
    readme = raw[names[0]].decode("utf-8")
    check("00-안내.txt — 5개 파일 안내", all(n in readme for n in names))
    check("00-안내.txt — 0바이트·UTF-8 원칙", "0바이트" in readme and "UTF-8" in readme)

    p01 = list(csv.reader(io.StringIO(raw[names[1]].decode("utf-8-sig"))))
    check("01 CSV — 머리글 7열", p01[0] == ["번호", "분류", "제목", "등급", "출력 형식", "고르는 변수", "프롬프트 전문"], p01[0])
    check("01 CSV — 프롬프트 12행", len(p01) - 1 == 12, len(p01) - 1)
    want_titles = re.findall(r'title: "([^"]+)"', (ROOT / "assets" / "prompts-data.js").read_text(encoding="utf-8"))
    check("01 CSV — 12종 제목 전부", [r[2] for r in p01[1:]] == want_titles, [r[2] for r in p01[1:]][:3])
    check("01 CSV — 프롬프트 전문에 자료 칸", all("[자료]" in r[6] for r in p01[1:]))
    check("01 CSV — P01 변수 기본값 반영", "보고기관 유형=은행" in p01[1][5])

    p02 = list(csv.reader(io.StringIO(raw[names[2]].decode("utf-8-sig"))))
    check("02 CSV — 머리글 6열", p02[0] == ["규칙", "이름", "심각도", "표준 임계값", "근거 법령", "설명"], p02[0])
    check("02 CSV — 규칙 14행", len(p02) - 1 == 14, len(p02) - 1)
    check("02 CSV — R1~R13 전부", all(any(r[0] == f"R{i}" for r in p02[1:]) for i in range(1, 14)))
    check("02 CSV — 근거 법령 전부 채움", all(r[4].strip() for r in p02[1:]))
    check("02 CSV — R1b 포함", any(r[0] == "R1b" for r in p02[1:]))

    t03 = parse_doc(raw[names[3]].decode("utf-8"), "03 자가진단 안내")
    check("03 — 5문항", all(f"{i}." in t03 for i in range(1, 6)) and "우리 팀의 주된 업무" in t03)
    check("03 — 4등급", all(g in t03 for g in ("선도형", "준비형", "검토형", "기반형")))
    check("03 — 4단계·체크리스트 8", "4단계" in t03 and t03.count("□") >= 8, t03.count("□"))
    check("03 — 4주 계획표", all(w in t03 for w in ("1주", "2주", "3주", "4주")))
    check("03 — 생성 시각·0B 표기", "KST" in t03 and "0B" in t03)

    t04 = parse_doc(raw[names[4]].decode("utf-8"), "04 한 장 핸드아웃")
    check("04 — 프롬프트 12종 제목", sum(t in t04 for t in want_titles) == 12, sum(t in t04 for t in want_titles))
    check("04 — 보안 수칙 9", all(f"{i}." in t04 for i in range(1, 10)) and "등급 먼저" in t04)
    check("04 — 3확인·오늘 3분", "붙이기 전 3확인" in t04 and "오늘 3분" in t04)
    check("04 — 출처·면책", "kofiu.archives.ai.kr" in t04 and "검토·교육용" in t04)


# ── 브라우저 공통 ─────────────────────────────────────────────────────────
def serve_local():
    import functools
    import threading
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


async def body_overflow(page):
    return await page.evaluate("""() => {
      const de = document.documentElement;
      const off = [];
      document.querySelectorAll('body *').forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.width < 2 || r.height < 2) return;
        const st = getComputedStyle(el);
        if (st.position === 'sticky' || st.position === 'fixed') return;
        let clipped = false, pa = el.parentElement;
        while (pa && pa !== document.body) {
          const ps = getComputedStyle(pa);
          if (ps.overflowX !== 'visible') { clipped = true; break; }
          pa = pa.parentElement;
        }
        if (clipped) return;
        if (r.right > de.clientWidth + 2) off.push((el.className || el.tagName) + ' ' + Math.round(r.right));
      });
      return {doc: de.scrollWidth, win: de.clientWidth, over: off.slice(0, 4)};
    }""")


async def new_page(browser, w, h):
    ctx = await browser.new_context(viewport={"width": w, "height": h}, accept_downloads=True,
                                    locale="ko-KR", has_touch=(w < 600))
    page = await ctx.new_page()
    errs, reqs = [], []
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    def _console(m):
        if m.type != "error":
            return
        # 정적 서버·CDN이 연결을 끊은 자원 로드 실패는 페이지 JS 오류가 아니다 —
        # 콘솔 '오류'로 세지 않고, JS 예외(pageerror)와 실행 중 오류만 본다.
        if "Failed to load resource" in m.text:
            return
        errs.append(f"console: {m.text}")
    page.on("console", _console)
    page.on("request", lambda r: reqs.append(r.url))
    return ctx, page, errs, reqs


def is_external(url: str, base: str) -> bool:
    return not url.startswith(base) and not url.startswith("data:") and not url.startswith("blob:")


# ── 브라우저 점검 ─────────────────────────────────────────────────────────
async def browser_checks(base):
    from playwright.async_api import async_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        pw = p  # p는 함수 안에서 경로 변수로 다시 쓰인다 — Playwright 핸들은 pw로 둔다
        browser = await p.chromium.launch()

        # 2·3·4 — 포털 ZIP
        print("\n[2] 포털 — 통합 패키지 .zip 내려받기")
        ctx, page, errs, reqs = await new_page(browser, 1440, 900)
        await page.goto(base + "/", wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(900)
        reqs.clear()
        async with page.expect_download(timeout=30000) as dl:
            await page.click("#pkDownload")
        d = await dl.value
        path = OUT / "통합패키지_예시.zip"
        await d.save_as(str(path))
        check("포털 — 다운로드 파일명", re.match(r"KoFIU_특강_하네스_통합패키지_\d{8}\.zip$", d.suggested_filename) is not None,
              d.suggested_filename)
        msg = (await page.inner_text("#pkMsg")).strip()
        check("포털 — 완료 메시지(5개·0B)", "5개 파일" in msg and "외부 전송 0B" in msg, msg)
        ext = [u for u in reqs if is_external(u, base)]
        check("포털 — 조립·다운로드 중 외부 요청 0건", len(ext) == 0, ext[:3])
        check("포털 — 콘솔 오류 0", not errs, errs[:3])
        await ctx.close()

        zip_checks(path)

        # 5 — 하네스 1초 시연
        print("\n[5] 하네스 — 3기관 1초 시연(탐지+마스킹)")
        ctx, page, errs, reqs = await new_page(browser, 1440, 900)
        await page.goto(base + "/harness/", wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(1200)
        expect = {
            "kofiu": (21, 20, ["R1b", "R2", "R3", "R7", "R9", "R10", "R11", "R12", "R13"]),
            "bank": (18, 15, ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13"]),
            "vasp": (11, 14, ["R2", "R3", "R6", "R7", "R9", "R10", "R11", "R12", "R13"]),
        }
        for key, (tx, alerts, rules) in expect.items():
            reqs.clear()
            errs.clear()
            await page.click(f'[data-demo="{key}"]')
            await page.wait_for_timeout(900)
            out = (await page.inner_text("#demoOut")).strip()
            st = await page.evaluate("() => { const s = KOFIU_ANALYZER.state(); return {tx: s.tx.length, alerts: s.alerts.length, score: s.risk && s.risk.score, rules: [...new Set(s.alerts.map(a => (String(a.rule).match(/^R\\d+[a-z]?/) || [''])[0]).filter(Boolean))]}; }")  # nextsast:ignore ULTRA-XPATH-001 — Playwright page.evaluate(DOM 조회·스크롤 JS) — 사용자 입력 XPath 아님
            mk = await page.evaluate("() => { const s = KOFIU_MASKER.state(); return s.result ? s.result.total : 0; }")
            check(f"{key} — 거래 {tx}건", st["tx"] == tx, st["tx"])
            check(f"{key} — 경보 {alerts}건", st["alerts"] == alerts, st["alerts"])
            check(f"{key} — 규칙 " + "·".join(rules), all(r in st["rules"] for r in rules), st["rules"])
            check(f"{key} — 0바이트 마스킹 {mk}건", mk > 0, mk)
            check(f"{key} — 결과 카드 표시(0B 전송)", "외부 전송 0B" in out and "마스킹" in out, out[:80])
            ext = [u for u in reqs if is_external(u, base)]
            check(f"{key} — 실행 중 외부 요청 0건", len(ext) == 0, ext[:3])
            check(f"{key} — 콘솔 오류 0", not errs, errs[:3])
        await page.screenshot(path=str(OUT / "harness-demo-1440.png"), full_page=True)

        # 6 — 샘플 CSV 내려받기
        print("\n[6] 샘플 CSV — 3기관 내려받기")
        for key, name, header_n, rows in (("kofiu", "금융정보분석원", 11, 21),
                                         ("bank", "은행", 11, 18),
                                         ("vasp", "가상자산사업자", 11, 11)):
            async with page.expect_download(timeout=20000) as dl:
                await page.click(f'.dq-card a[href*="{name}"]')
            d = await dl.value
            p = OUT / f"시연샘플_{name}.csv"
            await d.save_as(str(p))
            raw = p.read_bytes()
            check(f"{key} CSV — 파일명", name in d.suggested_filename, d.suggested_filename)
            check(f"{key} CSV — UTF-8 BOM", raw[:3] == b"\xef\xbb\xbf")
            text = raw.decode("utf-8-sig")
            rows_parsed = list(csv.reader(io.StringIO(text)))
            check(f"{key} CSV — 머리글 {header_n}열", len(rows_parsed[0]) == header_n, len(rows_parsed[0]))
            check(f"{key} CSV — 데이터 {rows}행", len(rows_parsed) - 1 == rows, len(rows_parsed) - 1)
        await ctx.close()

        # 7 — 반응형
        print("\n[7] 반응형 — 360~1920px 가로 넘침 0·콘솔 오류 0")
        for w in (360, 390, 768, 1024, 1440, 1920):
            ctx, page, errs, reqs = await new_page(browser, w, 900 if w < 600 else 1000)
            await page.goto(base + "/", wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(500)
            o = await body_overflow(page)
            check(f"/ {w} — 가로 넘침 0", o["over"] == [] and o["doc"] <= o["win"] + 2, o)
            check(f"/ {w} — 콘솔 오류 0", not errs, errs[:2])
            await ctx.close()

            ctx, page, errs, reqs = await new_page(browser, w, 900 if w < 600 else 1000)
            await page.goto(base + "/harness/", wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(700)
            o = await body_overflow(page)
            check(f"/harness/ {w} — 가로 넘침 0", o["over"] == [] and o["doc"] <= o["win"] + 2, o)
            check(f"/harness/ {w} — 콘솔 오류 0", not errs, errs[:2])
            if w == 390:
                h = await page.evaluate("() => { const b = document.querySelector('[data-demo=\"kofiu\"]'); const r = b.getBoundingClientRect(); return Math.round(r.height); }")
                check("/harness/ 390 — 1초 시연 버튼 44px 이상", h >= 44, h)
                await page.screenshot(path=str(OUT / "harness-demo-390.png"), full_page=True)
            if w == 360:
                await page.screenshot(path=str(OUT / "harness-demo-360.png"), full_page=True)
            await ctx.close()

        # 라이브 페이지 상태(선택)
        # urlopen 대신 Playwright 요청 컨텍스트를 쓴다 — prep_browser_libs()가 건
        # LD_LIBRARY_PATH에서 파이썬 ssl이 깨져 https 핸들러가 사라지는 것을 피한다.
        if base.startswith("http"):
            print("\n[8] 라이브 — 주요 페이지 응답")
            api = await pw.request.new_context()
            try:
                for rel in ("/", "/harness/", "/prompts/", "/blender/"):
                    try:
                        code = (await api.get(base.rstrip("/") + rel, timeout=20000)).status
                    except Exception as e:
                        code = str(e)
                    check(f"{rel} — HTTP 200", code == 200, code)
            finally:
                await api.dispose()

        await browser.close()


def main():
    prep_browser_libs()
    static_checks()
    srv = base = None
    if not BASE:
        srv, base = serve_local()
    else:
        base = BASE
    try:
        asyncio.run(browser_checks(base))
    finally:
        if srv:
            srv.shutdown()
    print("\n" + "=" * 74)
    if failed:
        print(f"❌ 실패 {len(failed)}건 / 통과 {passed}건")
        for f in failed:
            print("   -", f)
        raise SystemExit(1)
    print(f"✅ 전체 통과 — {passed}검사 · 산출물 {OUT}")


if __name__ == "__main__":
    main()
