#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 포털 v31 QA — 🎓 특강 이수 확인서·실습 결과 요약서(.doc) · ⚡ 60초 핵심 퀴즈.

    python3 qa_portal_v31.py                              # 로컬 서버를 띄워 자체 점검
    python3 qa_portal_v31.py --base http://127.0.0.1:8899 --out downloads/kofiu-v31
    python3 qa_portal_v31.py --base https://kofiu.archives.ai.kr   # 라이브 점검

점검
  1. 정적 — 섹션 순서·id 배선·퀴즈 5문항 데이터·WordML 조판·외부 전송 코드 0건
  2. 퀴즈(1920) — 보기 클릭 → 즉시 채점·해설·정답 표시·재응답 차단·점수·저장/초기화
  3. 확인서(1920) — 소속·성명 → 미리보기 → .doc(WordML)·한글용 .doc 내려받기 → BOM·XML·A4·값 일치
  4. 미션 연동 — kofiu.missions.v2 상태를 읽어 완료 시각·근거·미완료 표기, 새로고침 유지
  5. 무전송 — 퀴즈·발급 동안 외부 요청 0건 (외부 전송 0B)
  6. 모바일(390) — 가로 넘침 0 · 옵션·입력·종이 미리보기 화면 폭 안 · 콘솔 오류 0
"""
from __future__ import annotations

import asyncio
import functools
import json
import os
import re
import sys
import threading
import time
import xml.etree.ElementTree as ET
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("WORKSPACE", ROOT.parents[1])) / "downloads" / "kofiu-v31"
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


def json_of(js: str) -> dict:
    return json.loads(js[js.index("{"): js.rindex("}") + 1])


# ── 1. 정적 ────────────────────────────────────────────────────────────────
def static_checks():
    print("\n[1] 정적 — 섹션·배선·퀴즈 데이터·WordML 조판")
    idx = (ROOT / "harness" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "harness" / "assets" / "cert.js").read_text(encoding="utf-8")

    check("섹션 순서 — 미션 → 60초 퀴즈 → 확인서 → 분석기",
          idx.index('id="missions"') < idx.index('id="quiz60"') < idx.index('id="cert"') < idx.index('<!-- ANALYZER -->'))
    check("퀴즈 마크업 id 6종", all(f'id="{i}"' in idx for i in
                                ("q60Count", "q60Bar", "q60Score", "q60Msg", "q60List", "q60Reset")),
          [i for i in ("q60Count", "q60Bar", "q60Score", "q60Msg", "q60List", "q60Reset") if f'id="{i}"' not in idx])
    check("확인서 마크업 id 9종", all(f'id="{i}"' in idx for i in
                                 ("ctDept", "ctName", "ctState", "ctPaper", "certDoc", "certHwp", "certPrint",
                                  "ctMsg", "ctReady")),
          [i for i in ("ctDept", "ctName", "ctState", "ctPaper", "certDoc", "certHwp", "certPrint", "ctMsg", "ctReady")
           if f'id="{i}"' not in idx])
    check("cert.js 연결(missions.js 뒤·showreel.js 앞)",
          idx.index("assets/missions.js") < idx.index("assets/cert.js") < idx.index("assets/showreel.js"))
    check("내비 — 60초 퀴즈·확인서 링크", 'href="#quiz60"' in idx and 'href="#cert"' in idx)
    check("미션 배지 → 확인서 바로가기", 'href="#cert"' in idx[idx.index("msBdPrint"): idx.index("msBdPrint") + 400])

    # 퀴즈 데이터
    qblock = js[js.index("var QUIZ = ["): js.index("/* ─────────────────────────────── 상태")]
    check("퀴즈 5문항", qblock.count("no:") == 5, qblock.count("no:"))
    for topic in ("망분리", "0바이트", "R1~R13", "특금법 조문", "결재 전 검증"):
        check(f"주제 포함 — {topic}", f'key: "{topic}"' in qblock)
    ob = re.findall(r"opts: \[(.*?)\n      \],", qblock, re.S)
    counts = [len([x for x in re.split(r'"\s*,\s*\n\s*"', o) if x.strip()]) for o in ob]
    check("문항마다 보기 3개", len(ob) == 5 and all(c == 3 for c in counts), counts)
    check("정답이 한 번호에 몰리지 않음", len(set(re.findall(r"a: (\d)", qblock))) >= 3,
          re.findall(r"a: (\d)", qblock))
    check("해설 5개 · 바로 해보기 링크", qblock.count("why:") == 5 and qblock.count("links:") == 5)

    # WordML 조판
    check("WordML 꼬리표", 'mso-application progid="Word.Document"' in js and
          "schemas.microsoft.com/office/word/2003/wordml" in js and "<w:wordDocument" in js)
    check("A4 판형 — 11906×16838 · 여백 1134", "w:w='11906' w:h='16838'" in js and "w:top='1134'" in js)
    check("UTF-8 BOM", '\\ufeff' in js)
    check("한글용 .doc — A4 @page · 표", "@page{size:A4;margin:18mm 16mm}" in js and "table{" in js)
    check("연습용 표기 · 공식 수료증 아님", "연습용" in js and "공식 수료증이 아닙니다" in js)
    check("소속·성명은 서버로 보내지 않음 문구", "서버에 저장되지 않습니다" in js)
    check("미션 상태 키(kofiu.missions.v2)를 읽는다", '"kofiu.missions.v2"' in js)
    check("외부 전송 코드 0 — fetch·XHR·WebSocket·sendBeacon 없음",
          not re.search(r"\bfetch\s*\(|XMLHttpRequest|WebSocket|sendBeacon", js))
    check("확인서에 미션 근거·퀴즈 결과·보안 3절", all(k in js for k in
                                                    ("확인 근거(자동 측정값)", "자가진단", "보안·환경 확인")))


# ── 브라우저 공통 ─────────────────────────────────────────────────────────
LOCAL_HOST = "http://kofiu.local"  # nextsast:ignore ULTRA-TLS-002 — QA 서버의 로컬 테스트 호스트 이름(hosts 매핑) — 외부 통신 아님


async def install_static_route(ctx):
    """로컬 점검용 — 작은 HTTP 서버 대신 디스크 파일을 그대로 응답한다(스레드 고갈·소켓 끊김 없음)."""
    import mimetypes

    async def handler(route):
        url = route.request.url
        if not url.startswith(LOCAL_HOST):
            await route.continue_()
            return
        rel = url[len(LOCAL_HOST):].split("?")[0].split("#")[0].lstrip("/")
        path = (ROOT / rel)
        if path.is_dir():
            path = path / "index.html"
        if not path.exists():
            await route.fulfill(status=404, body="not found")
            return
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript",):
            ctype += "; charset=utf-8"
        data = path.read_bytes()
        rng = route.request.headers.get("range")
        if rng and rng.startswith("bytes="):
            try:
                a, b = rng[6:].split("-")
                start = int(a or 0)
                end = int(b) if b else len(data) - 1
                end = min(end, len(data) - 1)
                await route.fulfill(status=206, body=data[start:end + 1], headers={
                    "Content-Type": ctype, "Accept-Ranges": "bytes",
                    "Content-Range": f"bytes {start}-{end}/{len(data)}"})
                return
            except Exception:
                pass
        await route.fulfill(status=200, body=data, headers={"Content-Type": ctype, "Accept-Ranges": "bytes"})

    await ctx.route("**/*", handler)


async def new_page(browser, base, w, h):
    ctx = await browser.new_context(viewport={"width": w, "height": h}, accept_downloads=True,
                                    locale="ko-KR", has_touch=(w < 600))
    if base == LOCAL_HOST:
        await install_static_route(ctx)
    page = await ctx.new_page()
    errs = []
    def on_console(m):
        # 로컬 점검 서버의 소켓 오류(ERR_EMPTY_RESPONSE)는 페이지 결함이 아니므로 제외한다
        if m.type == "error" and "ERR_EMPTY_RESPONSE" not in m.text:
            errs.append(m.text)
    page.on("console", on_console)
    page.on("pageerror", lambda e: errs.append(str(e)))
    reqs = []

    def on_req(r):
        if r.url.startswith("http"):
            reqs.append(r.url)
    page.on("request", on_req)
    await page.goto(base + "/harness/", wait_until="load")
    await page.wait_for_timeout(1500)
    reqs.clear()          # 첫 로드의 폰트 CDN 은 제외 — 이후 조작에서 외부 요청이 있는지만 본다
    return ctx, page, errs, reqs


async def safe_reload(page, tries=4):
    for i in range(tries):
        try:
            await safe_reload(page)
            return True
        except Exception:  # 로컬 점검 서버 소켓이 끊기는 경우 재시도
            await page.wait_for_timeout(500)
    try:
        await page.goto(page.url, wait_until="domcontentloaded")
        return True
    except Exception:
        return False


async def body_overflow(page):
    return await page.evaluate("""() => {
      const d = document.documentElement, b = document.body;
      const over = [...document.querySelectorAll('#quiz60 *, #cert *')].filter(el => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && (r.right > innerWidth + 1.5 || r.left < -1.5);
      }).slice(0, 6).map(el => (el.id || el.className || el.tagName).toString().slice(0, 40));
      return { doc: Math.max(d.scrollWidth, b.scrollWidth), win: innerWidth, over };
    }""")


# ── 2. 퀴즈 ───────────────────────────────────────────────────────────────
async def quiz_checks(browser, base):
    print("\n[2] 퀴즈(1920) — 즉시 채점·해설·점수·저장/초기화")
    ctx, page, errs, reqs = await new_page(browser, base, 1920, 1080)
    await page.evaluate("() => { try { localStorage.clear(); } catch(e){} }")
    await safe_reload(page)
    await page.wait_for_timeout(900)

    arts = page.locator("#q60List .q60")
    check("퀴즈 카드 5개", await arts.count() == 5, await arts.count())
    check("카드마다 보기 3개", await page.locator("#q60List .q60-opt").count() == 15,
          await page.locator("#q60List .q60-opt").count())
    check("시작 전 안내", "약 60초" in await page.locator("#q60Msg").inner_text())

    # Q1 정답(2번)
    await page.locator('#q60List .q60[data-q="1"] .q60-opt[data-i="2"]').click()
    await page.wait_for_timeout(250)
    fb1 = page.locator('#q60List .q60[data-q="1"] .q60-fb')
    check("Q1 정답 — 해설 즉시 표시", await fb1.is_visible() and "정답입니다" in await fb1.inner_text())
    check("Q1 해설 — 망분리 근거", "물리적 경계" in await fb1.inner_text())
    check("Q1 보기 재응답 차단", await page.locator('#q60List .q60[data-q="1"] .q60-opt').first.is_disabled())
    check("정답 보기에 .right 표시", "right" in (await page.locator('#q60List .q60[data-q="1"] .q60-opt[data-i="2"]').get_attribute("class")))
    check("진행 1/5", "1 / 5" in await page.locator("#q60Count").inner_text())

    # Q2 오답(1번, 정답 3번)
    await page.locator('#q60List .q60[data-q="2"] .q60-opt[data-i="1"]').click()
    await page.wait_for_timeout(250)
    fb2 = await page.locator('#q60List .q60[data-q="2"] .q60-fb').inner_text()
    check("Q2 오답 — 정답 번호 안내", "정답은 3번" in fb2)
    check("Q2 오답 카드 표시(.ng)", "ng" in (await page.locator('#q60List .q60[data-q="2"]').get_attribute("class")))
    check("점수 1 / 5", "1 / 5" in await page.locator("#q60Score").inner_text())

    # Q3~Q5 정답
    await page.locator('#q60List .q60[data-q="3"] .q60-opt[data-i="1"]').click()
    await page.locator('#q60List .q60[data-q="4"] .q60-opt[data-i="2"]').click()
    await page.locator('#q60List .q60[data-q="5"] .q60-opt[data-i="3"]').click()
    await page.wait_for_timeout(300)
    check("5문항 응답 완료", "5 / 5" in await page.locator("#q60Count").inner_text())
    check("4 / 5 정답 · 복습 안내", "4 / 5" in await page.locator("#q60Score").inner_text()
          and "한 문항" in await page.locator("#q60Msg").inner_text())

    saved = json_of(await page.evaluate("() => JSON.stringify(window.KOFIU_CERT.quizState())"))
    check("결과 저장 — localStorage(kofiu.quiz60.v1) + API", saved["answered"] == 5 and saved["correct"] == 4,
          saved)
    check("새로고침 유지", await page.evaluate(
        "() => { const v = JSON.parse(localStorage.getItem('kofiu.quiz60.v1')||'{}'); return Object.keys(v).length; }") == 5)

    await page.screenshot(path=str(OUT / "01_quiz_answered_1920.png"), full_page=False)

    # 처음부터 다시 풀기
    await page.locator("#q60Reset").click()
    await page.wait_for_timeout(250)
    check("초기화 — 0/5 · 해설 접힘", "0 / 5" in await page.locator("#q60Score").inner_text()
          and not await page.locator('#q60List .q60[data-q="1"] .q60-fb').is_visible())
    check("초기화 — 저장값 삭제", await page.evaluate(
        "() => Object.keys(JSON.parse(localStorage.getItem('kofiu.quiz60.v1')||'{}')).length") == 0)

    # 5/5 만점 메시지
    for q, i in ((1, 2), (2, 3), (3, 1), (4, 2), (5, 3)):
        await page.locator(f'#q60List .q60[data-q="{q}"] .q60-opt[data-i="{i}"]').click()
    await page.wait_for_timeout(300)
    check("5 / 5 — 실무 준비 완료 문구", "5 / 5" in await page.locator("#q60Score").inner_text()
          and "실무 준비 완료" in await page.locator("#q60Msg").inner_text())

    ov = await body_overflow(page)
    check("1920 가로 넘침 0", ov["doc"] <= ov["win"] + 1 and not ov["over"], ov)
    check("1920 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()
    return errs


# ── 3·4. 확인서 ───────────────────────────────────────────────────────────
def wordml_order(text: str):
    """WordML 은 자식 요소 순서가 규격이다 — 순서가 틀리면 워드가 '읽을 수 없음'으로 거부한다."""
    bad = []
    ppr = re.findall(r"<w:pPr>(.*?)</w:pPr>", text, re.S)
    for b in ppr:
        pos = [b.find(k) for k in ("<w:pBdr", "<w:spacing", "<w:jc")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("pPr")
            break
    rpr = re.findall(r"<w:rPr>(.*?)</w:rPr>", text, re.S)
    for b in rpr:
        pos = [b.find(k) for k in ("<w:rFonts", "<w:b/>", "<w:i/>", "<w:color", "<w:sz ")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("rPr:" + b[:60])
            break
    tcpr = re.findall(r"<w:tcPr>(.*?)</w:tcPr>", text, re.S)
    for b in tcpr:
        pos = [b.find(k) for k in ("<w:tcW", "<w:gridSpan", "<w:shd", "<w:vAlign")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("tcPr")
            break
    ok = not bad and len(ppr) > 20 and len(rpr) > 20 and len(tcpr) > 30
    return ok, (bad, len(ppr), len(rpr), len(tcpr))


def doc_checks(xml_bytes: bytes, tag: str) -> dict:
    info = {}
    info["bom"] = xml_bytes.startswith(b"\xef\xbb\xbf")
    text = xml_bytes.decode("utf-8-sig")
    info["text"] = text
    info["xml_decl"] = text.lstrip().startswith("<?xml")
    info["mso"] = 'progid="Word.Document"' in text
    info["wordml"] = "<w:wordDocument" in text and "w:body" in text
    info["a4"] = "w:w='11906' w:h='16838'" in text
    try:
        root = ET.fromstring(text.encode("utf-8"))
        info["parse"] = True
        info["root"] = root.tag
        info["paras"] = len(root.findall(".//{http://schemas.microsoft.com/office/word/2003/wordml}p"))
        info["tables"] = len(root.findall(".//{http://schemas.microsoft.com/office/word/2003/wordml}tbl"))
    except Exception as e:  # noqa: BLE001
        info["parse"] = False
        info["err"] = str(e)
    return info


async def cert_checks(browser, base):
    print("\n[3] 확인서(1920) — 입력 → 미리보기 → .doc(WordML)·한글용 .doc")
    ctx, page, errs, reqs = await new_page(browser, base, 1920, 1080)
    await page.evaluate("""() => { try {
        localStorage.clear();
        localStorage.setItem('kofiu.quiz60.v1', JSON.stringify({1:{pick:2,ok:true,at:Date.now()},
          2:{pick:3,ok:true,at:Date.now()},3:{pick:1,ok:true,at:Date.now()},
          4:{pick:2,ok:true,at:Date.now()},5:{pick:3,ok:true,at:Date.now()}}));
      } catch(e){} }""")
    await safe_reload(page)
    await page.wait_for_timeout(900)
    # 미션 2개 완료 상태를 심어 교차 모듈 연동을 확인
    await page.evaluate("""() => { try {
        localStorage.setItem('kofiu.missions.v2', JSON.stringify({ done: {
          1:{at:Date.now()-300000, ev:'마스킹 49건 · 12ms · 실행 중 네트워크 0건 · 외부 전송 0B'},
          3:{at:Date.now()-120000, ev:'관세청 9건 · 3경보 · 외부 전송 0B'} },
          startedAt: Date.now()-600000, completedAt: 0, code:'C1205-QA7K' }));
      } catch(e){} }""")
    await safe_reload(page)
    await page.wait_for_timeout(1200)
    reqs.clear()

    st = await page.locator("#ctState").inner_text()
    check("상태 — 실습 2 / 5 · 퀴즈 5 / 5", "2 / 5" in st and "5 / 5" in st, st)
    check("상태 — 외부 전송 0 B", "0 B" in st)
    check("상태 — 발급 코드 표시", "C1205-QA7K" in st)

    await page.locator("#ctDept").fill("기획조정실 기록물관리팀")
    await page.locator("#ctName").fill("김하나")
    await page.wait_for_timeout(300)
    paper = await page.locator("#ctPaper").inner_text()
    check("미리보기 — 소속·성명 인쇄", "기획조정실 기록물관리팀" in paper and "김하나" in paper)
    check("미리보기 — 미션 완료 근거·미완료", "마스킹 49건" in paper and "관세청 9건" in paper and "미완료" in paper)
    check("미리보기 — 퀴즈 ○/✕", "○" in paper and "5 / 5 정답" in paper)
    check("미리보기 — 연습용·공식 수료증 아님", "연습용" in paper and "공식 수료증이 아닙니다" in paper)
    await page.locator("#cert").scroll_into_view_if_needed()
    await page.wait_for_timeout(400)
    await page.screenshot(path=str(OUT / "02_cert_1920.png"), full_page=False)

    # WordML .doc 내려받기
    async with page.expect_download(timeout=15000) as dl:
        await page.locator("#certDoc").click()
    d = await dl.value
    p = await d.path()
    xml_bytes = Path(p).read_bytes()
    name = d.suggested_filename
    (OUT / name).write_bytes(xml_bytes)
    info = doc_checks(xml_bytes, "wml")
    check(".doc 파일명 — 확인서·날짜", name.startswith("KoFIU_특강_이수확인서_김하나_") and name.endswith(".doc"), name)
    check(".doc — UTF-8 BOM", info["bom"])
    check(".doc — XML 선언 · mso-application", info["xml_decl"] and info["mso"])
    check(".doc — WordprocessingML 본문·A4 판형", info["wordml"] and info["a4"], info.get("err"))
    check(".doc — XML 파싱 성공(well-formed)", info.get("parse"), info.get("err"))
    check(".doc — 이중 인코딩 없음(&lt;w: 0건)", "&lt;w:" not in info["text"] and "&amp;lt;" not in info["text"])
    check(".doc — 문단·표 구조", info.get("paras", 0) >= 30 and info.get("tables", 0) == 5,
          (info.get("paras"), info.get("tables")))
    text = info["text"]
    for needle in ("특강 이수 확인서 · 실습 결과 요약서", "기획조정실 기록물관리팀", "김하나",
                   "실습 미션 5종 — 2 / 5 완료", "마스킹 49건", "60초 핵심 퀴즈", "5 / 5 정답",
                   "보안·환경 확인", "공식 수료증이 아닙니다", "C1205-QA7K"):
        check(f".doc 포함 — {needle}", needle in text)
    order_ok, order_detail = wordml_order(text)
    check(".doc — WordML 요소 순서 규격(pPr·rPr·tcPr)", order_ok, order_detail)
    check(".doc — 제목에 (연습용) 표기", "실습 결과 요약서 (연습용)" in text)
    check(".doc — 미완료 3건 표기", text.count("미완료") >= 3, text.count("미완료"))
    check(".doc — 퀴즈 정답 5행 ○", text.count("○ 정답") == 5, text.count("○ 정답"))
    check(".doc — 발급 안내 문구(ctMsg)", "확인서를 내려받았습니다" in await page.locator("#ctMsg").inner_text())

    # 한글용 .doc
    async with page.expect_download(timeout=15000) as dl2:
        await page.locator("#certHwp").click()
    d2 = await dl2.value
    p2 = await d2.path()
    hb = Path(p2).read_bytes()
    (OUT / d2.suggested_filename).write_bytes(hb)
    ht = hb.decode("utf-8-sig")
    check("한글용 .doc — BOM · HTML · A4 @page", hb.startswith(b"\xef\xbb\xbf") and "<!DOCTYPE html>" in ht
          and "@page{size:A4" in ht)
    check("한글용 .doc — 같은 값(소속·미션·퀴즈)", all(k in ht for k in
                                               ("기획조정실 기록물관리팀", "김하나", "마스킹 49건", "5 / 5 정답")))
    check("한글용 .doc — 표 5개", ht.count("<table") == 5, ht.count("<table"))

    # 입력값 유지(localStorage) — 새로고침 뒤에도 남는다
    await safe_reload(page)
    await page.wait_for_timeout(1200)
    reqs.clear()
    check("새로고침 뒤 소속·성명 유지", await page.locator("#ctDept").input_value() == "기획조정실 기록물관리팀"
          and await page.locator("#ctName").input_value() == "김하나")

    # 무전송 — 페이지 로드 이후 외부 요청 0건
    ext = [u for u in reqs if not u.startswith(base)]
    check("발 급·조작 중 외부 요청 0건", not ext, ext[:3])
    ov = await body_overflow(page)
    check("1920 가로 넘침 0", ov["doc"] <= ov["win"] + 1 and not ov["over"], ov)
    check("확인서 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()


# ── 5. 미션 연동(빈 상태) ────────────────────────────────────────────────
async def empty_state_checks(browser, base):
    print("\n[4] 빈 상태 — 기록 없이도 발급되고, 미완료/미응답으로 표기")
    ctx, page, errs, _ = await new_page(browser, base, 1440, 900)
    await page.evaluate("() => { try { localStorage.clear(); } catch(e){} }")
    await safe_reload(page)
    await page.wait_for_timeout(800)
    st = await page.locator("#ctState").inner_text()
    check("빈 상태 — 실습 0 / 5", "0 / 5" in st, st)
    check("빈 상태 — 안내 문구", "미완료" in await page.locator("#ctReady").inner_text())
    data = json_of(await page.evaluate("() => JSON.stringify(window.KOFIU_CERT.data())"))
    xml_preview = await page.evaluate("() => window.KOFIU_CERT.wordml()")
    check("API — 미션 5행·퀴즈 5행", len(data["missions"]) == 5 and len(data["quiz"]) == 5)
    check("API — 성명 미기재 기본값", data["name"] == "")
    code2 = json_of(await page.evaluate("() => JSON.stringify(window.KOFIU_CERT.data())"))["code"]
    check("발급 코드 — 다시 읽어도 같음(하루 고정)", data["code"] == code2, (data["code"], code2))
    check("발급 코드 — 미리보기와 .doc이 같은 코드", data["code"] in xml_preview)
    # 저장소를 못 쓰는 환경(차단·사생활 모드)에서도 이 탭 안에서는 코드가 고정돼야 한다
    await page.evaluate("() => { try { localStorage.removeItem('kofiu.cert.code.v1'); } catch(e){} }")
    c3 = json_of(await page.evaluate("() => JSON.stringify(window.KOFIU_CERT.data())"))["code"]
    c4 = json_of(await page.evaluate("() => JSON.stringify(window.KOFIU_CERT.data())"))["code"]
    check("발급 코드 — 저장소가 비어도 탭 안에서 고정", c3 == c4, (c3, c4))
    xml = await page.evaluate("() => window.KOFIU_CERT.wordml()")
    check("빈 상태 .doc — 미기재·미응답·0 B", "미기재" in xml and "미응답" in xml and "0 B" in xml)
    check("빈 상태 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()


# ── 6. 모바일 ────────────────────────────────────────────────────────────
async def mobile_checks(browser, base):
    print("\n[6] 모바일(390×844) — 넘침 0 · 조작 가능 · 오류 0")
    ctx, page, errs, _ = await new_page(browser, base, 390, 844)
    await page.evaluate("() => { try { localStorage.clear(); } catch(e){} }")
    await safe_reload(page)
    await page.wait_for_timeout(900)

    await page.locator("#quiz60").scroll_into_view_if_needed()
    await page.wait_for_timeout(300)
    box = await page.locator('#q60List .q60[data-q="1"] .q60-opt[data-i="2"]').bounding_box()
    navq = await page.evaluate("""() => {
      const q = [...document.querySelectorAll('.mnav a')].find(a => a.getAttribute('href') === '#quiz60');
      const c = [...document.querySelectorAll('.mnav a')].find(a => a.getAttribute('href') === '#cert');
      const vis = el => el && el.getBoundingClientRect().left >= 0 && el.getBoundingClientRect().right <= innerWidth + 1;
      return {quiz: vis(q), cert: vis(c)};
    }""")
    check("390 — 모바일 메뉴에 퀴즈·확인서가 첫 화면에 보임", navq["quiz"] and navq["cert"], navq)
    check("390 — 보기 버튼이 화면 폭 안", box and box["x"] >= 0 and box["x"] + box["width"] <= 391,
          box)
    await page.locator('#q60List .q60[data-q="1"] .q60-opt[data-i="2"]').tap()
    await page.wait_for_timeout(250)
    check("390 — 탭으로 채점·해설", "정답입니다" in await page.locator('#q60List .q60[data-q="1"] .q60-fb').inner_text())
    await page.screenshot(path=str(OUT / "03_quiz_390.png"), full_page=False)

    await page.locator("#cert").scroll_into_view_if_needed()
    await page.wait_for_timeout(300)
    await page.locator("#ctDept").fill("기획조정실")
    await page.wait_for_timeout(250)
    await page.screenshot(path=str(OUT / "04_cert_390.png"), full_page=False)
    ov = await body_overflow(page)
    check("390 가로 넘침 0", ov["doc"] <= 391 and not ov["over"], ov)
    pv = await page.evaluate("""() => { const p = document.getElementById('ctPaper');
      return { cw: p.clientWidth, sw: p.scrollWidth }; }""")
    check("390 — 종이 미리보기 가로 스크롤 0", pv["sw"] <= pv["cw"] + 1, pv)
    ib = await page.locator("#certDoc").bounding_box()
    check("390 — 발급 버튼 화면 폭 안", ib and ib["x"] >= 0 and ib["x"] + ib["width"] <= 391, ib)
    check("390 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()


async def responsive_checks(browser, base):
    print("\n[5] 노트북 폭 — 내비가 넘치지 않고 퀴즈·확인서로 갈 수 있다")
    ctx, page, errs, _ = await new_page(browser, base, 1600, 900)
    for w in (1600, 1440, 1280, 1080, 1024):
        errs.clear()
        await page.set_viewport_size({"width": w, "height": 900})
        await page.wait_for_timeout(350)
        ov = await page.evaluate("() => ({docW: document.documentElement.scrollWidth, win: innerWidth})")
        check(f"{w} 가로 넘침 0", ov["docW"] <= ov["win"] + 1, ov)
        link = await page.evaluate("""() => {
          const vis = el => el && el.getBoundingClientRect().width > 0;
          const q = [...document.querySelectorAll('a[href="#quiz60"], a[href="#cert"]')].filter(vis);
          return {n: q.length, nav: getComputedStyle(document.querySelector('nav.links')).display};
        }""")
        check(f"{w} 퀴즈·확인서 링크 보임({link['nav']})", link["n"] >= 1, link)
        check(f"{w} 콘솔 오류 0", not errs, errs[:2])
    await ctx.close()


def main():
    print("=" * 68)
    print(" KoFIU 포털 v31 QA — 🎓 이수 확인서(.doc) · ⚡ 60초 핵심 퀴즈")
    print("=" * 68)
    prep_browser_libs()
    OUT.mkdir(parents=True, exist_ok=True)
    static_checks()
    from playwright.async_api import async_playwright
    base = (BASE or LOCAL_HOST).rstrip("/")

    async def run():
        async with async_playwright() as pw:
            browser = await pw.chromium.launch()
            await quiz_checks(browser, base)
            await cert_checks(browser, base)
            await empty_state_checks(browser, base)
            await responsive_checks(browser, base)
            await mobile_checks(browser, base)
            await browser.close()

    asyncio.run(run())
    print("\n" + "=" * 68)
    if failed:
        print(f"❌ 실패 {len(failed)}건 / 통과 {passed}건")
        for f in failed:
            print("   -", f)
        return 1
    print(f"✅ 전체 통과 — {passed}검사 · 산출물 {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
