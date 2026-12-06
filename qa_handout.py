#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qa_handout.py — 🖨 「KoFIU AI 실무 프롬프트 12종 · 보안 수칙 1장 요약 핸드아웃(.doc)」 검증

    python3 qa_handout.py                                  # 로컬 서버를 띄워 자체 점검
    python3 qa_handout.py --base https://kofiu.archives.ai.kr --out downloads/kofiu-handout

점검
  1. 정적 — 절·id·스크립트 배선(#handout · assets/handout.js) · fetch/XHR 0건 · WordML 조판 상수
  2. 데이터 — 보안 수칙 9 · 확인 3 · 오늘 3분 3 · 출처 2 · 프롬프트 12종 연결
  3. 화면(1920) — 미리보기 12행·수칙 9·버튼 3·가로 넘침 0·콘솔 오류 0
  4. .doc — UTF-8 BOM · XML 파싱 · A4(11906×16838) · 표 4 · 표 폭 합 10546 · 12종 제목 전부
  5. .doc — 보안 수칙 9·3확인·오늘 3분·문서번호(KF-AI-HO)·생성 시각 KST
  6. .doc — WordML 요소 순서(pPr·rPr·tcPr) · keepNext
  7. 한글용 .doc — BOM · DOCTYPE · @page A4 · 같은 값
  8. 인쇄 미리보기 — 팝업 본문 · A4 PDF **1장**
  9. 무전송 — 생성·인쇄 동안 외부 요청 0건 · fetch/XHR 0건
 10. KST — 브라우저 시간대(뉴욕)와 무관하게 같은 KST 시각을 적는다
 11. 모바일(390) — 넘침 0 · 핸드아웃 버튼·입력 44px 이상 · 콘솔 오류 0
 12. 폭 360·768·1024·1280 — 가로 넘침 0
"""
from __future__ import annotations

import asyncio
import functools
import os
import re
import sys
import threading
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("WORKSPACE", ROOT.parents[1])) / "downloads" / "kofiu-handout"
ARGS = sys.argv[1:]
BASE = ARGS[ARGS.index("--base") + 1].rstrip("/") if "--base" in ARGS else None
if "--out" in ARGS:
    OUT = Path(ARGS[ARGS.index("--out") + 1])

KST = timezone(timedelta(hours=9))
W = "{http://schemas.microsoft.com/office/word/2003/wordml}"
TITLES = ["STR 심사요지서 초안", "자금흐름 요약", "타 기관 거래내역 비교", "법령 조문 발췌", "제재공시",
          "공문·회의록 요약", "열 매핑 점검", "규칙 검증 결과 리뷰", "수치 검산", "고문서 탈초", "기록물 기술", "비식별화 감수"]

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
        for sub in ("sys", "nspr", "nss", ""):
            p = os.path.join(base, sub, "usr/lib/x86_64-linux-gnu") if sub else base
            if os.path.isdir(p):
                parts.append(p)
    if parts:
        os.environ["LD_LIBRARY_PATH"] = ":".join(parts + [os.environ.get("LD_LIBRARY_PATH", "")])


def serve():
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


def wordml_order(text: str):
    bad = []
    for blk in re.findall(r"<w:pPr>(.*?)</w:pPr>", text, re.S):
        pos = [blk.find(k) for k in ("<w:keepNext", "<w:pBdr", "<w:spacing", "<w:ind", "<w:jc")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("pPr")
    for blk in re.findall(r"<w:rPr>(.*?)</w:rPr>", text, re.S):
        pos = [blk.find(k) for k in ("<w:rFonts", "<w:b/>", "<w:i/>", "<w:color", "<w:sz ")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("rPr")
    for blk in re.findall(r"<w:tcPr>(.*?)</w:tcPr>", text, re.S):
        pos = [blk.find(k) for k in ("<w:tcW", "<w:gridSpan", "<w:shd", "<w:vAlign")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("tcPr")
    return not bad, bad


def doc_info(raw: bytes) -> dict:
    info = {"bom": raw.startswith(b"\xef\xbb\xbf"), "size": len(raw)}
    text = raw.decode("utf-8-sig")
    info["text"] = text
    info["xml_decl"] = text.lstrip().startswith("<?xml")
    info["mso"] = 'progid="Word.Document"' in text
    info["a4"] = "w:w='11906' w:h='16838'" in text
    try:
        root = ET.fromstring(text.encode("utf-8"))
        info["parse"] = True
        info["paras"] = len(root.findall(".//" + W + "p"))
        info["tables"] = len(root.findall(".//" + W + "tbl"))
        info["widths"] = [sum(int(c.get(W + "w")) for c in t.iter(W + "gridCol"))
                          for t in root.iter(W + "tbl")]
        info["plain"] = "".join(root.itertext())
    except Exception as exc:  # noqa: BLE001
        info["parse"] = False
        info["err"] = str(exc)
    return info


# ── 1·2. 정적 ──────────────────────────────────────────────────────────────
def static_checks():
    print("\n[1] 정적 — 절·배선·조판 상수")
    page = (ROOT / "prompts" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "assets" / "handout.js").read_text(encoding="utf-8")
    data = (ROOT / "assets" / "handout-data.js").read_text(encoding="utf-8")
    prompts = (ROOT / "assets" / "prompts-data.js").read_text(encoding="utf-8")

    ids = ("handout", "hoRows", "hoRules", "hoDoc", "hoHwp", "hoPrint", "hoMsg", "hoName", "hoDept", "hoFootL")
    check("절·요소 id 10종", all(f'id="{i}"' in page for i in ids),
          [i for i in ids if f'id="{i}"' not in page])
    check("절 순서 — 워크북 → 핸드아웃 → 복사 전 확인",
          page.index('id="workbook"') < page.index('id="handout"') < page.index('id="check"'))
    check("스크립트 배선 — workbook.js 다음 handout-data → handout",
          page.index('src="../assets/workbook.js') < page.index('src="../assets/handout-data.js')
          < page.index('src="../assets/handout.js'))
    check("기존 배선 유지 — prompts-data → qa-data → workbook-data → workbook",
          page.index('src="../assets/prompts-data.js') < page.index('src="../presenter/qa-data.js')
          < page.index('src="../assets/workbook-data.js') < page.index('src="../assets/workbook.js'))
    check("fetch/XHR 없음", not re.search(r"fetch\(|XMLHttpRequest|axios|\.ajax\(", page + js + data))
    check("히어로·확인 절에서 핸드아웃 연결", page.count('href="#handout"') >= 3, page.count('href="#handout"'))

    check("WordML — 선언·mso-application", 'progid="Word.Document"' in js and "wordml" in js)
    check("A4 판형 11906×16838", "w:w='11906' w:h='16838'" in js)
    check("UTF-8 BOM 을 붙여 저장", '"\\ufeff" + wmlDoc' in js and '"\\ufeff" + htmlDoc' in js)
    check("MIME application/msword", "application/msword;charset=utf-8" in js)
    check("KST 보정 함수", "getTimezoneOffset() * 60000 + 9 * 3600000" in js)
    check("문서번호 접두 KF-AI-HO", "KF-AI-HO-" in js)
    check("파일명 — 핸드아웃·성명·KST시각", "KoFIU_실무프롬프트12_보안수칙_핸드아웃" in js)
    check("표 3종(12종·수칙·확인) 그리드 폭 합 10546",
          "var G1 = [560, 3080, 2950, 3956]" in js and sum([560, 3080, 2950, 3956]) == 10546)
    check("프롬프트 본문은 prompts-data 에서만 온다", "PD.templates" in js and "build(" not in js)

    print("\n[2] 데이터 — 수칙 9 · 확인 3 · 오늘 3분 3")
    rules_block = data.split("rules: [")[1].split("],")[0] if "rules: [" in data else ""
    checks_block = data.split("checks: [")[1].split("],")[0] if "checks: [" in data else ""
    check("보안 수칙 9", len(re.findall(r"\{ n: \d, h: ", rules_block)) == 9,
          len(re.findall(r"\{ n: \d, h: ", rules_block)))
    check("붙이기 전 3확인", len(re.findall(r"\{ n: \d, h: ", checks_block)) == 3,
          len(re.findall(r"\{ n: \d, h: ", checks_block)))
    check("오늘 3분 3", data.count('h: "지운다"') == 1 and data.count('h: "쓴다"') == 1 and data.count('h: "확인한다"') == 1)
    check("출처 2줄", data.count("https://kofiu.archives.ai.kr/prompts/") >= 2)
    check("프롬프트 12종 연결(데이터 중복 없음)", prompts.count("T.push({") == 12, prompts.count("T.push({")),
    check("검색 인덱스에 핸드아웃 절", "prompts/#handout" in (ROOT / "tools" / "build_search_index.py").read_text(encoding="utf-8"))


# ── 브라우저 ───────────────────────────────────────────────────────────────
async def new_page(browser, base, w, hgt, tz=None):
    ctx = await browser.new_context(viewport={"width": w, "height": hgt}, locale="ko-KR",
                                    timezone_id=tz, accept_downloads=True)
    page = await ctx.new_page()
    errs, reqs = [], []

    def on_console(msg):
        if msg.type == "error":
            errs.append(msg.text[:160])

    page.on("console", on_console)
    page.on("pageerror", lambda e: errs.append(str(e)[:160]))
    page.on("request", lambda r: reqs.append(r.url))
    return ctx, page, errs, reqs


OVERFLOW_JS = """() => {
  const de = document.documentElement;
  const over = [];
  document.querySelectorAll('#handout *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 1 || r.left < -1)) {
      if (over.length < 4) over.push((el.className || el.tagName).toString().slice(0, 40));
    }
  });
  return {scrollW: de.scrollWidth, clientW: de.clientWidth, over};
}"""


async def screen_checks(browser, base):
    print("\n[3] 화면(1920) — 미리보기 12행 · 수칙 9 · 버튼 3")
    ctx, page, errs, reqs = await new_page(browser, base, 1920, 1080)
    await page.goto(base + "/prompts/#handout", wait_until="load")
    await page.wait_for_timeout(900)
    check("미리보기 12행", await page.eval_on_selector_all("#hoRows .horow", "e => e.length") == 12)
    check("미리보기 수칙 9", await page.eval_on_selector_all("#hoRules div", "e => e.length") == 9)
    check("버튼 3종(#hoDoc·#hoHwp·#hoPrint)",
          [await page.locator("#" + i).count() for i in ("hoDoc", "hoHwp", "hoPrint")] == [1, 1, 1])
    check("입력 2종(성명·부서)", [await page.locator("#" + i).count() for i in ("hoName", "hoDept")] == [1, 1])
    first = await page.locator("#hoRows .horow").first.inner_text()
    check("첫 행 — P01·제목·형식", "P01" in first and "STR 심사요지서 초안" in first and "보고서" in first, first[:60])
    ov = await page.evaluate(OVERFLOW_JS)
    check("1920 가로 넘침 0", ov["scrollW"] <= ov["clientW"] + 1 and not ov["over"], ov)
    check("1920 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()


async def doc_checks(browser, base):
    print("\n[4] .doc — BOM·A4·표 4·12종 제목")
    ctx, page, errs, reqs = await new_page(browser, base, 1440, 900)
    await page.goto(base + "/prompts/#handout", wait_until="load")
    await page.wait_for_timeout(800)
    await page.fill("#hoName", "김하나")
    await page.fill("#hoDept", "심사분석실 심사1팀")
    reqs.clear()
    async with page.expect_download(timeout=25000) as dl:
        await page.click("#hoDoc")
    f = await dl.value
    raw = Path(await f.path()).read_bytes()
    name = f.suggested_filename
    (OUT / name).write_bytes(raw)
    info = doc_info(raw)
    t = info.get("text", "")
    check(".doc 파일명 — 핸드아웃·성명·KST시각", name.startswith("KoFIU_실무프롬프트12_보안수칙_핸드아웃_김하나_")
          and name.endswith(".doc"), name)
    check(".doc — UTF-8 BOM", info["bom"])
    check(".doc — XML 선언 · mso-application", info["xml_decl"] and info["mso"])
    check(".doc — WordML 파싱", info.get("parse"), info.get("err"))
    if info.get("parse"):
        check(".doc — A4 11906×16838", info["a4"])
        check(".doc — 표 4개(12종·수칙·확인·시작)", info["tables"] == 4, info["tables"])
        check(".doc — 표 폭 합 10546", all(w == 10546 for w in info["widths"]), info["widths"])
        check(".doc — 문단 40개 이상", info["paras"] >= 40, info["paras"])
        plain = info["plain"]
        missing = [x for x in TITLES if x not in plain]
        check(".doc — 프롬프트 12종 제목 전부", not missing, missing)
        check(".doc — 보안 수칙 9", all(k in plain for k in ("등급 먼저", "원문 0건", "매핑표 반입 금지",
                                                          "등급에 맞는 곳", "마스킹 ≠ 반출 허가", "AI 답은 초안",
                                                          "책임은 담당자", "흔적 남기기", "0바이트 확인")))
        check(".doc — 3확인·오늘 3분", all(k in plain for k in ("원문 0건인지", "검수할 사람이 있는지", "지운다", "확인한다")))
        check(".doc — 문서번호 KF-AI-HO", re.search(r"KF-AI-HO-\d{8}-\d{4}", plain) is not None)
        check(".doc — 생성 시각 KST 표기", "KST" in plain and "생성" in plain)
        check(".doc — 작성자·부서 반영", "김하나" in plain and "심사분석실 심사1팀" in plain)
        check(".doc — 0B 문구", "외부 전송 0B" in plain)
        check(".doc — 원본 거래·개인정보 없음", "김○수" not in plain and "12,000,000" not in plain)
        ok, bad = wordml_order(t)
        check(".doc — WordML 요소 순서(pPr·rPr·tcPr)", ok, bad)
        check(".doc — keepNext(제목·표 머리글 분리 방지)", "<w:keepNext/>" in t)
    ext = [u for u in reqs if not u.startswith(base) and not u.startswith("data:")]
    check(".doc — 생성 중 외부 요청 0건", not ext, ext[:3])
    check(".doc — 콘솔 오류 0", not errs, errs[:3])

    print("\n[5] 한글용 .doc")
    reqs.clear()
    async with page.expect_download(timeout=25000) as dl2:
        await page.click("#hoHwp")
    f2 = await dl2.value
    raw2 = Path(await f2.path()).read_bytes()
    (OUT / f2.suggested_filename).write_bytes(raw2)
    h = raw2.decode("utf-8-sig")
    check("한글용 — 파일명 _한글용.doc", f2.suggested_filename.endswith("_한글용.doc"))
    check("한글용 — UTF-8 BOM · DOCTYPE", raw2.startswith(b"\xef\xbb\xbf") and "<!DOCTYPE html>" in h)
    check("한글용 — @page A4", "@page{size:A4" in h)
    check("한글용 — 12종 제목 전부", all(x in h for x in TITLES))
    check("한글용 — 수칙 9·KST", h.count("—") >= 12 and "KST" in h)

    print("\n[6] 인쇄 미리보기 — A4 PDF 1장")
    async with ctx.expect_page() as pop_info:
        await page.click("#hoPrint")
    pop = await pop_info.value
    await pop.wait_for_load_state("load")
    await pop.wait_for_timeout(700)
    check("팝업 — 제목", "1장 요약" in (await pop.title()), await pop.title())
    body = await pop.evaluate("() => document.body.innerText")
    check("팝업 — 본문에 12종·수칙·문서번호", "실무 프롬프트 12종" in body and "AI 보안 수칙 9" in body and "KF-AI-HO-" in body, body[:60])
    await pop.pdf(path=str(OUT / "핸드아웃_A4.pdf"), format="A4", print_background=True, prefer_css_page_size=True)
    pdf = (OUT / "핸드아웃_A4.pdf").read_bytes()
    pages = pdf.count(b"/Type /Page") - pdf.count(b"/Type /Pages")
    check("A4 PDF — 정확히 1장", pages == 1, pages)
    await pop.close()
    await ctx.close()


async def tz_checks(browser, base):
    print("\n[7] KST — 브라우저 시간대와 무관")
    ctx, page, errs, reqs = await new_page(browser, base, 1280, 900, tz="America/New_York")
    await page.goto(base + "/prompts/#handout", wait_until="load")
    await page.wait_for_timeout(700)
    xml = await page.evaluate("() => window.KOFIU_HANDOUT_UI.doc()")
    m = re.search(r"생성 (\d{4}-\d{2}-\d{2})\([월화수목금토일]\) (\d{2}):(\d{2}) KST", xml)
    now_kst = datetime.now(KST)
    ok = bool(m)
    if ok:
        got = datetime.strptime(f"{m.group(1)} {m.group(2)}:{m.group(3)}", "%Y-%m-%d %H:%M").replace(tzinfo=KST)
        ok = abs((got - now_kst).total_seconds()) <= 300
    check("뉴욕 시간대에서도 KST 시각으로 기록", ok, m.group(0) if m else "미검출")
    check("KST — 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()


async def mobile_checks(browser, base):
    print("\n[8] 모바일(390) — 넘침 0 · 44px")
    ctx, page, errs, reqs = await new_page(browser, base, 390, 844)
    await page.goto(base + "/prompts/#handout", wait_until="load")
    await page.wait_for_timeout(800)
    ov = await page.evaluate(OVERFLOW_JS)
    check("390 가로 넘침 0", ov["scrollW"] <= ov["clientW"] + 1 and not ov["over"], ov)
    small = await page.evaluate("""() => {
      const bad = [];
      document.querySelectorAll('#handout button, #handout a[href], #handout input').forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.width < 1 || r.height < 1) return;
        if (r.width < 44 || r.height < 44) bad.push([Math.round(r.width), Math.round(r.height), (el.textContent||el.value||'').trim().slice(0,14)]);
      });
      return bad.slice(0, 5);
    }""")
    check("390 — 핸드아웃 버튼·입력 44px 이상", not small, small)
    rows = await page.evaluate("""() => {
      const b = document.querySelectorAll('#hoRows .horow');
      return {n: b.length, overflowX: document.querySelector('#hoRows').scrollWidth - document.querySelector('#hoRows').clientWidth};
    }""")
    check("390 — 미리보기 12행이 안쪽에서 넘치지 않음", rows["n"] == 12 and rows["overflowX"] <= 1, rows)
    check("390 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()

    print("\n[9] 폭 360·768·1024·1280 — 가로 넘침 0")
    ctx, page, errs, reqs = await new_page(browser, base, 360, 800)
    await page.goto(base + "/prompts/#handout", wait_until="load")
    await page.wait_for_timeout(600)
    for w, hgt in ((360, 800), (768, 1024), (1024, 900), (1280, 900)):
        await page.set_viewport_size({"width": w, "height": hgt})
        await page.wait_for_timeout(450)
        ov = await page.evaluate(OVERFLOW_JS)
        check(f"{w} 가로 넘침 0", ov["scrollW"] <= ov["clientW"] + 1 and not ov["over"], ov)
    await ctx.close()


def main():
    print("=" * 74)
    print(" KoFIU 1장 요약 핸드아웃(.doc) QA — 프롬프트 12종 + AI 보안 수칙")
    print("=" * 74)
    prep_browser_libs()
    OUT.mkdir(parents=True, exist_ok=True)
    static_checks()
    from playwright.async_api import async_playwright
    if BASE:
        base = BASE
        runner = None
    else:
        runner, base = serve()

    async def run():
        async with async_playwright() as pw:
            browser = await pw.chromium.launch()
            try:
                for phase in (screen_checks, doc_checks, tz_checks, mobile_checks):
                    await phase(browser, base)
                    await asyncio.sleep(0.4)
            finally:
                await browser.close()

    asyncio.run(run())
    if runner:
        runner.shutdown()
    print("\n" + "=" * 74)
    if failed:
        print(f"❌ 실패 {len(failed)}건 / 통과 {passed}건")
        for f in failed:
            print("   -", f)
        return 1
    print(f"✅ 전체 통과 — {passed}검사 · 산출물 {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
