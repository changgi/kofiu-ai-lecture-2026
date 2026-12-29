#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# nextsast:ignore-file ULTRA-PII-KR-001, ULTRA-PII-KR-004, ULTRA-PII-KR-005 — 데모·테스트용 가상 개인정보 샘플(홍길동·880304-2345678 등)만 담은 데이터 파일
"""qa_disident.py — 📄 개인정보 비식별 처리 확인서(.doc) 생성기 검증

    python3 tools/qa_disident.py                       # 로컬 서버를 띄워 자체 점검
    python3 tools/qa_disident.py --base https://kofiu.archives.ai.kr --out downloads/kofiu-disident

점검
  1. 배선 — #mkDocBox · 입력 4개 · 버튼 3개 · assets/disident.js · masker.js?v=6
  2. 두 뷰포트(1920×1080 / 390×844): 가로 넘침 0 · 콘솔·페이지 오류 0 · 마스킹 전 발급 차단
  3. 가상 민감정보 샘플 마스킹 → 항목별 건수 합계 = 총 건수 · KPI 일치 · 발급 활성화
  4. 확인서 .doc — UTF-8 BOM · WordML 파싱 · 표 6개 · 표 폭 합 9638 · 6개 절 문구
  5. 확인서 .doc — 항목 6종 + 사업자등록번호 참고 · 건수 일치 · 처리 일시(KST) · 담당자·확인자
  6. 확인서 .doc — 원문 개인정보 0건(샘플 원문 7종 부재) · 0바이트 실측 문구
  7. 규칙을 빼고 다시 마스킹 → 문서의 적용/미선택·건수가 따라 바뀜
  8. 한글용 .doc · 인쇄/PDF 팝업 · 생성 중 fetch·XHR 0건 · 브라우저 시간대와 무관한 KST 표기
  9. A4 PDF 조판 산출물(보고용) · 스크린샷 저장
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

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent.parent / "downloads" / "kofiu-disident"
ARGS = sys.argv[1:]
BASE = None
if "--base" in ARGS:
    BASE = ARGS[ARGS.index("--base") + 1].rstrip("/")
if "--out" in ARGS:
    OUT = Path(ARGS[ARGS.index("--out") + 1])

passed, failed = 0, []

# 샘플(가상_민감정보_샘플.csv)의 원문 — 확인서에 이 값이 하나라도 있으면 실패
SAMPLE_PII = ["홍길동", "김가상", "박정연", "김민수", "응우옌", "최민서", "정하람",
              "900101-1234567", "880304-2345678", "950712-4567890", "910203-1234567",  # nextsast:ignore ULTRA-PII-KR-001 — 테스트·데모용 가상 데이터(홍길동·880304-2345678 등 명백한 샘플) — 실데이터 아님
              "110-552-778811", "110-245-889901", "1002-333-444555",  # nextsast:ignore ULTRA-PII-KR-005 — 테스트·데모용 가상 데이터(홍길동·880304-2345678 등 명백한 샘플) — 실데이터 아님
              "010-1234-5678", "010-9876-5432", "hong.gildong@example.com", "kim.gasang@example.com",  # nextsast:ignore ULTRA-PII-KR-004 — 테스트·데모용 가상 데이터(홍길동·880304-2345678 등 명백한 샘플) — 실데이터 아님
              "park.jy@example.com", "1234-5678-9012-3456", "5678-1234-5678-9012"]
SECTIONS = ["개인정보 비식별 처리 확인서", "1. 처리 개요", "2. 대상 자료 및 처리 결과",
            "3. 항목별 탐지·치환 건수", "4. 원문 비전송(0바이트) 확인", "5. 확인 사항", "6. 유의사항",
            "담당자", "확인자", "(KST)", "사업자등록번호", "성명", "주민등록번호", "계좌번호",
            "전화번호", "이메일", "카드번호", "☑", "□"]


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
    for base in (os.environ.get("KOFIU_BROWSER_LIBS"), os.path.expanduser("~/.libs"), "/workspace/.libs",
                 "/workspace/.libs/chromerun"):
        if not base or not os.path.isdir(base):
            continue
        for sub in ("", "sys", "nspr", "nss"):
            p = os.path.join(base, sub, "usr", "lib", "x86_64-linux-gnu") if sub else base
            if os.path.isdir(p):
                parts.append(p)
    if parts:
        os.environ["LD_LIBRARY_PATH"] = ":".join(parts + [os.environ.get("LD_LIBRARY_PATH", "")])


def serve():
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


METRICS = """() => {
  const de = document.documentElement, over = [];
  document.querySelectorAll('#masker *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 1 || r.left < -1)) {
      if (over.length < 4) over.push((el.className || el.tagName).toString().slice(0, 40));
    }
  });
  return {scrollW: de.scrollWidth, clientW: de.clientWidth, over: over};
}"""

W = "{http://schemas.microsoft.com/office/word/2003/wordml}"


def doc_checks(raw: bytes, label: str, counts: dict, total: int, author: str, reviewer: str):
    check(f"{label} UTF-8 BOM", raw[:3] == b"\xef\xbb\xbf", raw[:6])
    try:
        root = ET.fromstring(raw)
        ok = True
    except Exception as e:  # noqa: BLE001
        root, ok = None, False
        check(f"{label} WordML 파싱", False, e)
    if not ok:
        return ""
    check(f"{label} WordML 파싱", True)
    widths, n = [], 0
    for t in root.iter(W + "tbl"):
        n += 1
        widths.append(sum(int(c.get(W + "w")) for c in t.iter(W + "gridCol")))
    check(f"{label} 표 6개", n == 6, n)
    check(f"{label} 표 폭 합 9638", all(w == 9638 for w in widths), widths)
    text = "".join(root.itertext())
    missing = [s for s in SECTIONS if s not in text]
    check(f"{label} 6개 절·핵심 문구 {len(SECTIONS)}종", not missing, missing)
    check(f"{label} 합계 {total}건 표기", f"{total:,}" in text or str(total) in text, total)
    for key, name in (("name", "성명"), ("rrn", "주민등록번호"), ("acct", "계좌번호"),
                      ("phone", "전화번호(연락처)"), ("email", "이메일"), ("card", "카드번호")):
        check(f"{label} {name} {counts.get(key, 0)}건 표기", str(counts.get(key, 0)) in text, counts.get(key))
    check(f"{label} 처리 일시 KST 형식", re.search(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \(KST\)", text) is not None)
    check(f"{label} 담당자·확인자 이름", author in text and reviewer in text, f"{author}/{reviewer}")
    check(f"{label} 확인 코드", re.search(r"확인 코드 [0-9A-F]{8}-[0-9A-F]{4}", text) is not None)
    check(f"{label} 문서번호 KF-PII", re.search(r"KF-PII-\d{8}-[0-9A-F]{4}", text) is not None)
    check(f"{label} 원문 비전송 0바이트 문구", "0바이트" in text and "performance API" in text)
    leaks = [p for p in SAMPLE_PII if p in text]
    check(f"{label} 원문 개인정보 0건", not leaks, leaks[:3])
    return text


async def run(base):
    prep_browser_libs()
    from playwright.async_api import async_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    errors, posts = [], []
    codes, first_doc = {}, None

    # ── 1. 배선(정적) ────────────────────────────────────────────────────────
    html = (ROOT / "harness" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "harness" / "assets" / "disident.js").read_text(encoding="utf-8")
    mk = (ROOT / "harness" / "assets" / "masker.js").read_text(encoding="utf-8")
    check("index.html — 확인서 블록 #mkDocBox", 'id="mkDocBox"' in html)
    check("index.html — 입력 4개", all(f'id="{i}"' in html for i in
          ("mkDocDept", "mkDocAuthor", "mkDocReviewer", "mkDocPurpose")))
    check("index.html — 버튼 3개", all(f'id="{i}"' in html for i in ("mkDocWml", "mkDocHwp", "mkDocPrint")))
    check("index.html — 스크립트 배선(disident.js)", "assets/disident.js?v=" in html)
    check("index.html — masker.js?v=6", re.search(r"assets/masker\.js\?v=6", html) is not None)
    check("masker.js — 확인서에 규칙·일시를 넘김",
          "state.result.rules = rules" in mk and "state.result.at = Date.now()" in mk)
    check("masker.js — 결과 변경 알림(kofiu:masker-state)", "kofiu:masker-state" in mk and "announce()" in mk)
    for needle in ("글자", "WordprocessingML", "UTF-8 BOM", "개인정보 비식별 처리 확인서", "사업자등록번호",
                   "0바이트", "담당자", "확인자", "Asia/Seoul", "localStorage"):
        check(f"disident.js 문구 «{needle}»", needle in js)

    # ── 2. 브라우저 ──────────────────────────────────────────────────────────
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        for label, vp, shot in (("데스크톱", {"width": 1920, "height": 1080}, "desktop"),
                                ("모바일", {"width": 390, "height": 844}, "mobile")):
            ctx = await browser.new_context(viewport=vp, device_scale_factor=1, accept_downloads=True)
            page = await ctx.new_page()
            page.on("pageerror", lambda e: errors.append(f"{label} pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"{label} console: {m.text}") if m.type == "error" else None)
            page.on("request", lambda r: posts.append(r.url) if r.method not in ("GET", "HEAD") else None)
            await page.goto(base + "/harness/#masker", wait_until="load")
            await page.wait_for_timeout(700)
            await page.evaluate("() => { const y = document.getElementById('masker').getBoundingClientRect().top"
                                " + window.scrollY; window.scrollTo({top: y, behavior: 'instant'}); }")
            await page.wait_for_timeout(800)

            check(f"{label} 확인서 모듈 로드", await page.evaluate("!!window.KOFIU_DISIDENT"))
            check(f"{label} 마스킹 전 3버튼 차단",
                  await page.evaluate("['mkDocWml','mkDocHwp','mkDocPrint'].every(i => document.getElementById(i).disabled)"))
            await page.click("#mkSample")
            await page.wait_for_timeout(250)
            check(f"{label} 마스킹 전 발급 차단(안내)", await page.evaluate("window.KOFIU_DISIDENT.issueWml() === null"))
            await page.click("#mkRun")
            await page.wait_for_timeout(700)

            st = await page.evaluate("window.KOFIU_DISIDENT.data()")
            check(f"{label} 마스킹 총 건수 > 0", st["total"] > 0, st["total"])
            check(f"{label} 항목별 건수 합계 = 총 건수", sum(st["counts"].values()) == st["total"],
                  f"{st['counts']} vs {st['total']}")
            kpi = await page.evaluate("""() => [...document.querySelectorAll('#mkKpis .mk-kpi b')].map(b => b.textContent)""")
            check(f"{label} KPI 7칸(총계+6항목)", len(kpi) == 7, kpi)
            check(f"{label} 확인서 3버튼 활성화",
                  await page.evaluate("['mkDocWml','mkDocHwp','mkDocPrint'].every(i => !document.getElementById(i).disabled)"))
            note = await page.inner_text("#mkDocNote")
            check(f"{label} 발급 준비 안내", "발급 준비" in note and "KF-PII-" in note and "(KST)" in note, note[:80])
            check(f"{label} 문서에 원문 없음 안내", "원문은 문서에 들어가지 않습니다" in note)

            await page.fill("#mkDocDept", "심사분석과")
            await page.fill("#mkDocAuthor", "이수행")
            await page.fill("#mkDocReviewer", "박검토")
            await page.wait_for_timeout(120)
            check(f"{label} 입력값 유지(localStorage)",
                  await page.evaluate("!!localStorage.getItem('kofiu.disident.form.v1')"))

            m = await page.evaluate(METRICS)
            check(f"{label} 가로 넘침 0", m["scrollW"] <= m["clientW"] + 1, f"{m['scrollW']} vs {m['clientW']} {m['over']}")
            await page.locator("#mkDocBox").screenshot(path=str(OUT / f"docbox-{shot}.png"))
            await page.locator("#masker").screenshot(path=str(OUT / f"masker-{shot}.png"))

            # .doc 내려받기
            net_before = await page.evaluate("performance.getEntriesByType('resource')"
                                            ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
            async with page.expect_download(timeout=25000) as dl_info:
                await page.click("#mkDocWml")
            dl = await dl_info.value
            fname = dl.suggested_filename
            path = OUT / f"확인서-{shot}.doc"
            await dl.save_as(str(path))
            raw = path.read_bytes()
            check(f"{label} .doc 파일명·확장자", fname.endswith(".doc") and "개인정보비식별처리확인서" in fname, fname)
            check(f"{label} .doc 크기 > 20KB", len(raw) > 20000, len(raw))
            text = doc_checks(raw, f"{label} .doc", st["counts"], st["total"], "이수행", "박검토")
            codes[label] = st["code"]
            if first_doc is None:
                first_doc = text
            net_after = await page.evaluate("performance.getEntriesByType('resource')"
                                           ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
            check(f"{label} 생성 중 fetch·XHR 0건", net_after == net_before, f"{net_before}→{net_after}")

            # 한글용 .doc
            async with page.expect_download(timeout=25000) as dl2_info:
                await page.click("#mkDocHwp")
            dl2 = await dl2_info.value
            hp = OUT / f"확인서-{shot}-한글용.doc"
            await dl2.save_as(str(hp))
            hraw = hp.read_bytes()
            htxt = hraw.decode("utf-8-sig", "replace")
            check(f"{label} 한글용 .doc BOM", hraw[:3] == b"\xef\xbb\xbf")
            check(f"{label} 한글용 .doc HTML·charset", "<html" in htxt and "charset='utf-8'" in htxt)
            check(f"{label} 한글용 .doc 필수 절", all(x in htxt for x in ("처리 개요", "항목별 탐지·치환 건수",
                                                                   "원문 비전송(0바이트) 확인", "확인 사항", "유의사항")))
            check(f"{label} 한글용 .doc 원문 개인정보 0건", not [p for p in SAMPLE_PII if p in htxt])

            # 인쇄/PDF 팝업
            try:
                async with page.expect_popup(timeout=8000) as pop_info:
                    await page.click("#mkDocPrint")
                pop = await pop_info.value
                await pop.wait_for_timeout(400)
                ptext = await pop.evaluate("document.body ? document.body.innerText : ''")
                check(f"{label} 인쇄/PDF 팝업 문서", "개인정보 비식별 처리 확인서" in ptext and "유의사항" in ptext, ptext[:60])
                if label == "데스크톱":
                    await pop.pdf(path=str(OUT / "확인서-A4.pdf"), format="A4", print_background=True)
                await pop.close()
            except Exception as e:  # noqa: BLE001
                check(f"{label} 인쇄/PDF 팝업 문서", False, e)

            # 규칙 하나를 빼고 다시 마스킹 → 문서 반영
            if label == "데스크톱":
                await page.click('#mkRules input[value="name"]')
                await page.wait_for_timeout(80)
                await page.click("#mkRun")
                await page.wait_for_timeout(600)
                st2 = await page.evaluate("window.KOFIU_DISIDENT.data()")
                check("규칙 제외 — 성명 미선택 반영", "name" not in st2["rules"], st2["rules"])
                h2 = await page.evaluate("window.KOFIU_DISIDENT.bodyHtml()")
                check("규칙 제외 — 문서에 미선택·— 표기", "미선택" in h2 and "성명" in h2)
                check("규칙 제외 — 총 건수 감소", st2["total"] < st["total"], f"{st['total']}→{st2['total']}")
                await page.click('#mkRules input[value="name"]')
                await page.wait_for_timeout(80)
                await page.click("#mkRun")
                await page.wait_for_timeout(600)
                st3 = await page.evaluate("window.KOFIU_DISIDENT.data()")
                check("규칙 복원 — 같은 입력이면 같은 확인 코드", st3["code"] == st["code"], f"{st3['code']} vs {st['code']}")

                # 텍스트 붙여넣기 경로
                await page.click("#mkReset")
                await page.wait_for_timeout(200)
                check("초기화 — 발급 다시 차단",
                      await page.evaluate("document.getElementById('mkDocWml').disabled"))
                await page.fill("#mkPaste", "성명: 홍길동\n계좌 110-552-778811\n연락처 010-1234-5678")  # nextsast:ignore ULTRA-PII-KR-005, ULTRA-PII-KR-004 — 테스트·데모용 가상 데이터(홍길동·880304-2345678 등 명백한 샘플) — 실데이터 아님
                await page.click("#mkPasteRun")
                await page.wait_for_timeout(250)
                await page.click("#mkRun")
                await page.wait_for_timeout(500)
                stt = await page.evaluate("window.KOFIU_DISIDENT.data()")
                check("텍스트 경로 — 확인서 발급 가능", stt["has"] and stt["kind"] == "text" and stt["total"] > 0,
                      f"{stt['kind']} {stt['total']}")
                h3 = await page.evaluate("window.KOFIU_DISIDENT.bodyHtml()")
                check("텍스트 경로 — 문서에 줄 수·텍스트 표기", "줄 (자유 텍스트)" in h3)

            await ctx.close()

        check("두 뷰포트 확인 코드 동일(같은 원자료·같은 규칙)", codes.get("데스크톱") == codes.get("모바일"), codes)

        # 브라우저 시간대와 무관하게 처리 일시는 KST — 뉴욕 시간대로 열어 실제 KST와 대조
        ctx = await browser.new_context(viewport={"width": 1280, "height": 900}, timezone_id="America/New_York")
        page = await ctx.new_page()
        await page.goto(base + "/harness/#masker", wait_until="load")
        await page.wait_for_timeout(600)
        await page.click("#mkSample")
        await page.wait_for_timeout(200)
        await page.click("#mkRun")
        await page.wait_for_timeout(500)
        stamp = await page.evaluate("window.KOFIU_DISIDENT.kst(window.KOFIU_DISIDENT.data().at)")
        tz = await page.evaluate("Intl.DateTimeFormat().resolvedOptions().timeZone")
        want = (datetime.now(timezone(timedelta(hours=9)))).strftime("%Y-%m-%d %H")
        check("브라우저 시간대(뉴욕)에서도 처리 일시 KST", stamp.startswith(want) and stamp.endswith("(KST)"),
              f"{tz} → {stamp} (KST 기준 {want})")
        h = await page.evaluate("window.KOFIU_DISIDENT.bodyHtml()")
        check("뉴욕 브라우저 — 문서 본문도 KST", "(KST)" in h and "America/New_York" not in h)
        await ctx.close()

        # 섹션 상단 뷰포트 캡처
        ctx = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await ctx.new_page()
        await page.goto(base + "/harness/#masker", wait_until="load")
        await page.wait_for_timeout(700)
        await page.click("#mkSample")
        await page.wait_for_timeout(250)
        await page.click("#mkRun")
        await page.wait_for_timeout(600)
        await page.locator("#mkDocBox").scroll_into_view_if_needed()
        await page.wait_for_timeout(300)
        await page.screenshot(path=str(OUT / "확인서-데스크톱-뷰포트.png"))
        await ctx.close()
        await browser.close()

    check("콘솔·페이지 오류 0", not errors, errors[:4])
    check("POST·PUT 요청 0건", not posts, posts[:3])


def main():
    global BASE
    httpd = None
    if not BASE:
        httpd, BASE = serve()
    print(f"KoFIU 개인정보 비식별 처리 확인서 QA — {BASE}")
    try:
        asyncio.run(run(BASE))
    finally:
        if httpd:
            httpd.shutdown()
    print(f"\n검사 {passed + len(failed)}개 · 통과 {passed} · 실패 {len(failed)}")
    if failed:
        print("실패:", ", ".join(failed[:10]))
        return 1
    print(f"산출물: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
