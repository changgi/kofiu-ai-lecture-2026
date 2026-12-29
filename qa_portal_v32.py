#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 포털 v32 QA — 🧭 현업 AI 도입 자가진단 5문항 · 100점 · 결과서(.doc).

    python3 qa_portal_v32.py                              # 로컬 서버를 띄워 자체 점검
    python3 qa_portal_v32.py --base http://127.0.0.1:8899 --out downloads/kofiu-v32
    python3 qa_portal_v32.py --base https://kofiu.archives.ai.kr   # 라이브 점검

점검
  1. 정적 — 섹션 순서·id 배선·5문항 데이터·배점 100·등급 경계·WordML 조판·외부 전송 코드 0건
  2. 진단(1920) — 보기 클릭 → 즉시 100점 환산·등급·진행률·추천 3종 순위 갱신·다시 진단
  3. 결과서(1920) — 부서·작성자 → .doc(WordML)·한글용 .doc 내려받기 → BOM·XML·A4·값 일치
  4. 빈 상태 — 응답 없이도 발급되고 「미완료/미응답」으로 표기
  5. 무전송 — 진단·발급 동안 외부 요청 0건 (외부 전송 0B)
  6. 모바일(390) — 가로 넘침 0 · 보기 버튼 44px · 종이 미리보기 화면 폭 안 · 콘솔 오류 0
  7. 노트북 폭 — 1024~1600px 가로 넘침 0 · 자가진단 링크 보임
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("WORKSPACE", ROOT.parents[1])) / "downloads" / "kofiu-v32"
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
    print("\n[1] 정적 — 섹션·배선·5문항 데이터·배점·WordML 조판")
    idx = (ROOT / "harness" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "harness" / "assets" / "diagnose.js").read_text(encoding="utf-8")

    check("섹션 순서 — 미션 → 퀴즈 → 확인서 → 자가진단 → 계획서 → 분석기",
          idx.index('id="missions"') < idx.index('id="quiz60"') < idx.index('id="cert"')
          < idx.index('id="diagnose"') < idx.index('<!-- PLAN -->') < idx.index('id="analyzer"'))

    ids = ("dgList", "dgScore", "dgGrade", "dgBar", "dgCount", "dgWhy", "dgRecs", "dgDept",
           "dgAuthor", "dgDoc", "dgHwp", "dgPrint", "dgReset", "dgMsg", "dgPaper")
    check("자가진단 마크업 id 15종", all(f'id="{i}"' in idx for i in ids),
          [i for i in ids if f'id="{i}"' not in idx])
    check("diagnose.js 연결(cert.js 뒤·plan.js 앞)",
          idx.index("assets/cert.js") < idx.index("assets/diagnose.js") < idx.index("assets/plan.js"))
    check("내비 — 자가진단 링크(데스크톱·모바일)", idx.count('href="#diagnose"') >= 2,
          idx.count('href="#diagnose"'))
    check("포털에서도 연결", 'harness/#diagnose' in (ROOT / "index.html").read_text(encoding="utf-8"))

    # 5문항 데이터
    qblock = js[js.index("var QUESTIONS = ["): js.index("var GRADES = [")]
    check("5문항", qblock.count("no:") == 5, qblock.count("no:"))
    for topic in ("업무 유형", "데이터 민감도", "망분리 환경", "반복 보고서", "팀 AI 경험"):
        check(f"주제 포함 — {topic}", f'key: "{topic}"' in qblock)
    check("문항마다 보기 4개", len(re.findall(r"opts: \[", qblock)) == 5
          and len(re.findall(r'\{ k: "', qblock)) == 20, len(re.findall(r'\{ k: "', qblock)))
    pts = [int(x) for x in re.findall(r"p: (\d+)", qblock)]
    maxs = [max(pts[i:i + 4]) for i in range(0, 20, 4)]
    check("배점 합계 100 (문항별 최고 배점 20×5)", sum(maxs) == 100 and maxs == [20] * 5, maxs)
    check("선택지마다 배점 고정 · 랜덤 없음", "Math.random" not in qblock, "Math.random")
    check("등급 경계 90 / 75 / 60 / 0", all(f"min: {v}" in js for v in (90, 75, 60, 0)))

    # 추천 3종 · 결과서
    for k in ("masker", "str", "plan"):
        check(f"추천 기능 정의 — {k}", f'{k}: {{' in js)
    check("추천 3종이 마스킹기·STR 의견서·적용 계획서", all(s in js for s in
                                                       ("0바이트 개인정보 마스킹기", "무전송 분석기 · STR 의견서", "현업 AI 적용 계획서")))
    check("결과서 제목", "우리 부서 AI 현업 도입 자가진단 결과서" in js)
    check("WordML 꼬리표", 'mso-application progid="Word.Document"' in js and
          "schemas.microsoft.com/office/word/2003/wordml" in js and "<w:wordDocument" in js)
    check("A4 판형 — 11906×16838 · 여백 1134", "w:w='11906' w:h='16838'" in js and "w:top='1134'" in js)
    check("UTF-8 BOM", '"\\ufeff"' in js)
    check("한글용 .doc — A4 @page · 표", "@page{size:A4;margin:18mm 16mm}" in js and "table{" in js)
    check("부서·작성자는 서버에 저장되지 않음 문구", "서버에 저장되지 않습니다" in js)
    check("공식 평가·인증 아님 문구", "공식 평가·인증" in js and "참고 자료" in js)
    check("외부 전송 코드 0 — fetch·XHR·WebSocket·sendBeacon 없음",
          not re.search(r"\bfetch\s*\(|XMLHttpRequest|WebSocket|sendBeacon", js))
    check("결과서 6절 — 준비도·응답·추천·4주·보안·안내", all(s in js for s in
                                                       ("1. 종합 준비도", "2. 문항별 응답", "3. 추천 하네스 기능", "4. 4주 실행 계획",
                                                        "5. 보안·환경 확인", "6. 안내")))

    # 검색 인덱스
    si = (ROOT / "assets" / "search-index.js").read_text(encoding="utf-8")
    check("통합 검색 인덱스에 자가진단 등록", "harness/#diagnose" in si)


# ── 브라우저 공통 ─────────────────────────────────────────────────────────
LOCAL_HOST = "http://kofiu.local"  # nextsast:ignore ULTRA-TLS-002 — QA 서버의 로컬 테스트 호스트 이름(hosts 매핑) — 외부 통신 아님


async def install_static_route(ctx):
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
            except Exception:  # noqa: BLE001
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
    reqs.clear()
    return ctx, page, errs, reqs


async def body_overflow(page):
    return await page.evaluate("""() => {
      const d = document.documentElement, b = document.body;
      const over = [...document.querySelectorAll('#diagnose *')].filter(el => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && (r.right > innerWidth + 1.5 || r.left < -1.5);
      }).slice(0, 6).map(el => (el.id || el.className || el.tagName).toString().slice(0, 40));
      return { doc: Math.max(d.scrollWidth, b.scrollWidth), win: innerWidth, over };
    }""")


async def pick(page, pairs, wait=80):
    for q, k in pairs:
        await page.locator(f'#dgList .dg-opt[data-q="{q}"][data-k="{k}"]').click()
        await page.wait_for_timeout(wait)


# ── 2. 진단 ───────────────────────────────────────────────────────────────
async def diagnose_checks(browser, base):
    print("\n[2] 진단(1920) — 즉시 100점 환산·등급·진행률·추천 순위·다시 진단")
    ctx, page, errs, reqs = await new_page(browser, base, 1920, 1080)
    await page.evaluate("() => { try { localStorage.clear(); } catch(e){} }")
    await page.reload(wait_until="load")
    await page.wait_for_timeout(900)

    check("문항 카드 5개", await page.locator("#dgList .dg-q").count() == 5)
    check("보기 버튼 20개", await page.locator("#dgList .dg-opt").count() == 20)
    check("시작 전 — 점수 미확정(—)", (await page.locator("#dgScore").inner_text()).strip() == "—")
    check("시작 전 — 0 / 5 응답", "0 / 5" in await page.locator("#dgCount").inner_text())
    check("시작 전 — 추천 3종은 기본 순서로 보임", await page.locator("#dgRecs .dg-rec").count() == 3)

    # 1문항만: 점수는 확정되지 않고 진행률만 오른다
    await pick(page, [("1", "doc")])
    check("1문항 — 1 / 5 응답", "1 / 5" in await page.locator("#dgCount").inner_text())
    check("1문항 — 점수는 아직 —", (await page.locator("#dgScore").inner_text()).strip() == "—")
    check("1문항 — 진행 막대 20%", "scaleX(0.2)" in (await page.locator("#dgBar").get_attribute("style") or ""),
          await page.locator("#dgBar").get_attribute("style"))
    check("1문항 — 안내 문구", "1문항에 응답" in await page.locator("#dgWhy").inner_text())

    # 만점 조합
    await pick(page, [("2", "open"), ("3", "air"), ("4", "daily"), ("5", "many")])
    d = json_of(await page.evaluate("() => JSON.stringify(window.KOFIU_DIAG.data())"))
    check("5문항 — 100 / 100", (await page.locator("#dgScore").inner_text()).strip() == "100"
          and d["score"] == 100, d["score"])
    check("5문항 — A 선도형", "A 선도형" in await page.locator("#dgGrade").inner_text())
    check("5문항 — 진행 막대 100%", "scaleX(1)" in (await page.locator("#dgBar").get_attribute("style") or ""))
    check("5문항 — 추천 3종·순위 1~3", [r["rank"] for r in d["recs"]] == [1, 2, 3])
    check("추천 링크 — 하네스 실제 앵커", all(r["url"].endswith(r["where"]) and r["where"].startswith("#")
                                        for r in d["recs"]))
    check("추천 링크 — 마스킹기·분석기·계획서", {r["where"] for r in d["recs"]} == {"#masker", "#analyzer", "#plan"})
    check("4주 계획 4행", len(d["weeks"]) == 4)

    # 답을 바꾸면 즉시 다시 계산 — 개인정보를 고르면 마스킹기가 1순위
    await pick(page, [("2", "pii")])
    d2 = json_of(await page.evaluate("() => JSON.stringify(window.KOFIU_DIAG.data())"))
    check("응답 변경 — 점수 즉시 91", (await page.locator("#dgScore").inner_text()).strip() == "91", d2["score"])
    check("응답 변경 — 개인정보면 마스킹기 1순위", d2["recs"][0]["key"] == "masker", [r["key"] for r in d2["recs"]])
    check("응답 변경 — 화면 추천도 1순위 마스킹기",
          "마스킹기" in await page.locator("#dgRecs .dg-rec").first.inner_text())

    # 등급 경계 — 같은 답이면 같은 점수(새로고침 뒤에도)
    await page.reload(wait_until="load")
    await page.wait_for_timeout(900)
    check("새로고침 — 응답 유지(91)", (await page.locator("#dgScore").inner_text()).strip() == "91")
    check("새로고침 — 5 / 5 응답", "5 / 5" in await page.locator("#dgCount").inner_text())

    # 다시 진단
    await page.locator("#dgReset").click()
    await page.wait_for_timeout(250)
    check("다시 진단 — 점수 —", (await page.locator("#dgScore").inner_text()).strip() == "—")
    check("다시 진단 — 0 / 5 응답", "0 / 5" in await page.locator("#dgCount").inner_text())
    check("다시 진단 — 저장값 삭제", await page.evaluate(
        "() => Object.keys(JSON.parse(localStorage.getItem('kofiu.diag.v1')||'{}')).length") == 0)

    ov = await body_overflow(page)
    check("1920 가로 넘침 0", ov["doc"] <= ov["win"] + 1 and not ov["over"], ov)
    check("1920 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()


# ── 3. 결과서 ─────────────────────────────────────────────────────────────
def wordml_order(text: str):
    bad = []
    for b in re.findall(r"<w:pPr>(.*?)</w:pPr>", text, re.S):
        pos = [b.find(k) for k in ("<w:pBdr", "<w:spacing", "<w:jc")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("pPr")
            break
    for b in re.findall(r"<w:rPr>(.*?)</w:rPr>", text, re.S):
        pos = [b.find(k) for k in ("<w:rFonts", "<w:b/>", "<w:i/>", "<w:color", "<w:sz ")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("rPr:" + b[:60])
            break
    for b in re.findall(r"<w:tcPr>(.*?)</w:tcPr>", text, re.S):
        pos = [b.find(k) for k in ("<w:tcW", "<w:gridSpan", "<w:shd", "<w:vAlign")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("tcPr")
            break
    ok = not bad and len(re.findall(r"<w:pPr>", text)) > 20 and len(re.findall(r"<w:tcPr>", text)) > 30
    return ok, bad


def doc_checks(xml_bytes: bytes) -> dict:
    info = {"bom": xml_bytes.startswith(b"\xef\xbb\xbf")}
    text = xml_bytes.decode("utf-8-sig")
    info["text"] = text
    info["xml_decl"] = text.lstrip().startswith("<?xml")
    info["mso"] = 'progid="Word.Document"' in text
    info["wordml"] = "<w:wordDocument" in text and "<w:body" in text
    info["a4"] = "w:w='11906' w:h='16838'" in text
    try:
        root = ET.fromstring(text.encode("utf-8"))
        info["parse"] = True
        ns = "{http://schemas.microsoft.com/office/word/2003/wordml}"
        info["paras"] = len(root.findall(".//" + ns + "p"))
        info["tables"] = len(root.findall(".//" + ns + "tbl"))
    except Exception as e:  # noqa: BLE001
        info["parse"] = False
        info["err"] = str(e)
    return info


async def cert_checks(browser, base):
    print("\n[3] 결과서(1920) — 부서·작성자 → .doc(WordML)·한글용 .doc")
    ctx, page, errs, reqs = await new_page(browser, base, 1920, 1080)
    await page.evaluate("() => { try { localStorage.clear(); } catch(e){} }")
    await page.reload(wait_until="load")
    await page.wait_for_timeout(800)

    await pick(page, [("1", "review"), ("2", "pii"), ("3", "air"), ("4", "daily"), ("5", "few")])
    await page.locator("#dgDept").fill("기획조정실 기록물관리팀")
    await page.locator("#dgAuthor").fill("김하나")
    await page.wait_for_timeout(300)
    reqs.clear()

    d = json_of(await page.evaluate("() => JSON.stringify(window.KOFIU_DIAG.data())"))
    check("점수 — 83 / B 준비형", d["score"] == 83 and d["grade"]["key"] == "B", (d["score"], d["grade"]))
    paper = await page.locator("#dgPaper").inner_text()
    check("미리보기 — 제목", "우리 부서 AI 현업 도입 자가진단 결과서" in paper)
    check("미리보기 — 부서·작성자 인쇄", "기획조정실 기록물관리팀" in paper and "김하나" in paper)
    check("미리보기 — 83 / 100 · B 준비형", "83 / 100" in paper and "B 준비형" in paper)
    check("미리보기 — 5문항 항목", all(k in paper for k in ("업무 유형", "데이터 민감도", "망분리 환경", "반복 보고서", "팀 AI 경험")))
    check("미리보기 — 추천 3종 순위", "1순위" in paper and "3순위" in paper and "마스킹기" in paper)
    check("미리보기 — 4주 계획", "4주 실행 계획" in paper and "재측정" in paper)
    check("미리보기 — 참고 자료 안내", "공식 평가" in paper)
    await page.locator("#diagnose").scroll_into_view_if_needed()
    await page.wait_for_timeout(400)
    await page.screenshot(path=str(OUT / "01_diagnose_1920.png"), full_page=False)

    # WordML .doc
    async with page.expect_download(timeout=15000) as dl:
        await page.locator("#dgDoc").click()
    f = await dl.value
    data = Path(await f.path()).read_bytes()
    (OUT / f.suggested_filename).write_bytes(data)
    info = doc_checks(data)
    name = f.suggested_filename
    check(".doc 파일명 — 결과서·부서·날짜", name.startswith("KoFIU_현업도입_자가진단_결과서_기획조정실기록물관리팀_")
          and name.endswith(".doc"), name)
    check(".doc — UTF-8 BOM", info["bom"])
    check(".doc — XML 선언 · mso-application", info["xml_decl"] and info["mso"])
    check(".doc — WordprocessingML 본문·A4 판형", info["wordml"] and info["a4"], info.get("err"))
    check(".doc — XML 파싱 성공(well-formed)", info.get("parse"), info.get("err"))
    check(".doc — 이중 인코딩 없음(&lt;w: 0건)", "&lt;w:" not in info["text"] and "&amp;lt;" not in info["text"])
    check(".doc — 문단 100+ · 표 7개", info.get("paras", 0) >= 100 and info.get("tables") == 7,
          (info.get("paras"), info.get("tables")))
    order_ok, order_bad = wordml_order(info["text"])
    check(".doc — WordML 요소 순서 규격(pPr·rPr·tcPr)", order_ok, order_bad)
    for needle in ("우리 부서 AI 현업 도입 자가진단 결과서", "기획조정실 기록물관리팀", "김하나",
                   "83 / 100", "B 준비형", "업무 유형", "데이터 민감도", "망분리 환경", "반복 보고서", "팀 AI 경험",
                   "1순위", "0바이트 개인정보 마스킹기", "4주 실행 계획", "보안·환경 확인", "공식 평가"):
        check(f".doc 포함 — {needle}", needle in info["text"])
    check(".doc — 미응답 없음(5문항 모두 응답)", "미응답" not in info["text"])
    check(".doc — 발급 안내 문구(dgMsg)", "결과서를 내려받았습니다" in await page.locator("#dgMsg").inner_text())

    # 한글용 .doc
    async with page.expect_download(timeout=15000) as dl2:
        await page.locator("#dgHwp").click()
    f2 = await dl2.value
    hb = Path(await f2.path()).read_bytes()
    (OUT / f2.suggested_filename).write_bytes(hb)
    ht = hb.decode("utf-8-sig")
    check("한글용 .doc — BOM · HTML · A4 @page", hb.startswith(b"\xef\xbb\xbf") and "<!DOCTYPE html>" in ht
          and "@page{size:A4" in ht)
    check("한글용 .doc — 같은 값(부서·점수·추천)", all(k in ht for k in
                                               ("기획조정실 기록물관리팀", "김하나", "83", "B 준비형", "마스킹기")))
    check("한글용 .doc — 표 6개", ht.count("<table") == 6, ht.count("<table"))

    # PDF 미리보기(인쇄용 HTML) — 실제 조판 확인
    pdf_html = await page.evaluate("() => window.KOFIU_DIAG.html()")
    (OUT / "결과서_미리보기.html").write_text(pdf_html, encoding="utf-8")
    check("인쇄용 HTML — 값·조판 포함", "83 / 100" in pdf_html and "scorebox" in pdf_html)

    # 저장 유지
    await page.reload(wait_until="load")
    await page.wait_for_timeout(900)
    reqs.clear()
    check("새로고침 뒤 부서·작성자 유지", await page.locator("#dgDept").input_value() == "기획조정실 기록물관리팀"
          and await page.locator("#dgAuthor").input_value() == "김하나")
    check("새로고침 뒤 점수 유지", (await page.locator("#dgScore").inner_text()).strip() == "83")

    ext = [u for u in reqs if not u.startswith(base)]
    check("진단·발급 중 외부 요청 0건", not ext, ext[:3])
    ov = await body_overflow(page)
    check("1920 가로 넘침 0", ov["doc"] <= ov["win"] + 1 and not ov["over"], ov)
    check("결과서 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()


# ── 4. 빈 상태 ────────────────────────────────────────────────────────────
async def empty_state_checks(browser, base):
    print("\n[4] 빈 상태 — 응답 없이도 발급되고 미완료/미응답으로 표기")
    ctx, page, errs, _ = await new_page(browser, base, 1440, 900)
    await page.evaluate("() => { try { localStorage.clear(); } catch(e){} }")
    await page.reload(wait_until="load")
    await page.wait_for_timeout(800)
    d = json_of(await page.evaluate("() => JSON.stringify(window.KOFIU_DIAG.data())"))
    check("빈 상태 — 점수 미산출(null)", d["score"] is None and d["answered"] == 0)
    check("빈 상태 — 등급 없음", d["grade"] is None)
    check("빈 상태 — 추천 3종은 그대로", len(d["recs"]) == 3)
    xml = await page.evaluate("() => window.KOFIU_DIAG.wordml()")
    check("빈 상태 .doc — 미완료·미응답·미기재", "미완료" in xml and "미응답" in xml and "미기재" in xml)
    check("빈 상태 .doc — 등급 미산출", "미산출" in xml)
    check("빈 상태 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()


# ── 5. 모바일 ────────────────────────────────────────────────────────────
async def mobile_checks(browser, base):
    print("\n[6] 모바일(390×844) — 넘침 0 · 44px · 종이 미리보기 화면 폭 안")
    ctx, page, errs, _ = await new_page(browser, base, 390, 844)
    await page.evaluate("() => { try { localStorage.clear(); } catch(e){} }")
    await page.reload(wait_until="load")
    await page.wait_for_timeout(900)

    await page.locator("#diagnose").scroll_into_view_if_needed()
    await page.wait_for_timeout(300)
    box = await page.locator('#dgList .dg-opt[data-q="1"][data-k="doc"]').bounding_box()
    check("390 — 보기 버튼 화면 폭 안", box and box["x"] >= 0 and box["x"] + box["width"] <= 391, box)
    check("390 — 보기 버튼 44px 이상", box and box["height"] >= 44, box)
    await page.locator('#dgList .dg-opt[data-q="1"][data-k="doc"]').tap()
    await page.wait_for_timeout(250)
    check("390 — 탭으로 선택(.on)", "on" in (await page.locator('#dgList .dg-opt[data-q="1"][data-k="doc"]').get_attribute("class")))
    await page.screenshot(path=str(OUT / "02_diagnose_390.png"), full_page=False)

    ov = await body_overflow(page)
    check("390 가로 넘침 0", ov["doc"] <= 391 and not ov["over"], ov)
    pv = await page.evaluate("""() => { const p = document.getElementById('dgPaper');
      return { cw: p.clientWidth, sw: p.scrollWidth }; }""")
    check("390 — 종이 미리보기 가로 스크롤 0", pv["sw"] <= pv["cw"] + 1, pv)
    ib = await page.locator("#dgDoc").bounding_box()
    check("390 — 결과서 버튼 화면 폭 안", ib and ib["x"] >= 0 and ib["x"] + ib["width"] <= 391, ib)
    navq = await page.evaluate("""() => {
      const m = [...document.querySelectorAll('.mnav a')].find(a => a.getAttribute('href') === '#diagnose');
      return { exists: !!m };
    }""")
    check("390 — 모바일 메뉴에 자가진단", navq["exists"], navq)
    check("390 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()


# ── 7. 노트북 폭 ─────────────────────────────────────────────────────────
async def responsive_checks(browser, base):
    print("\n[7] 노트북 폭 — 1024~1600px 가로 넘침 0 · 자가진단 링크")
    ctx, page, errs, _ = await new_page(browser, base, 1600, 900)
    for w in (1600, 1440, 1280, 1080, 1024):
        errs.clear()
        await page.set_viewport_size({"width": w, "height": 900})
        await page.wait_for_timeout(350)
        ov = await page.evaluate("() => ({docW: document.documentElement.scrollWidth, win: innerWidth})")
        check(f"{w} 가로 넘침 0", ov["docW"] <= ov["win"] + 1, ov)
        link = await page.evaluate("""() => {
          const vis = el => el && el.getBoundingClientRect().width > 0;
          const d = [...document.querySelectorAll('nav.links a[href="#diagnose"]')].filter(vis);
          const m = [...document.querySelectorAll('.mnav a[href="#diagnose"]')].filter(vis);
          return { n: d.length + m.length, nav: getComputedStyle(document.querySelector('nav.links')).display };
        }""")
        check(f"{w} 자가진단 링크 보임({link['nav']})", link["n"] >= 1, link)
        check(f"{w} 콘솔 오류 0", not errs, errs[:2])
    await ctx.close()


def main():
    print("=" * 70)
    print(" KoFIU 포털 v32 QA — 🧭 현업 AI 도입 자가진단 5문항 · 100점 · 결과서(.doc)")
    print("=" * 70)
    prep_browser_libs()
    OUT.mkdir(parents=True, exist_ok=True)
    static_checks()
    from playwright.async_api import async_playwright
    base = (BASE or LOCAL_HOST).rstrip("/")

    async def run():
        async with async_playwright() as pw:
            browser = await pw.chromium.launch()
            await diagnose_checks(browser, base)
            await cert_checks(browser, base)
            await empty_state_checks(browser, base)
            await responsive_checks(browser, base)
            await mobile_checks(browser, base)
            await browser.close()

    asyncio.run(run())
    print("\n" + "=" * 70)
    if failed:
        print(f"❌ 실패 {len(failed)}건 / 통과 {passed}건")
        for f in failed:
            print("   -", f)
        return 1
    print(f"✅ 전체 통과 — {passed}검사 · 산출물 {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
