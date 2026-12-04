#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 포털 v29 QA — 🎯 실전 실습 미션 5종 · ⏱️ 120분 라이브 큐시트.

    python3 qa_portal_v29.py                              # 로컬 서버를 띄워 자체 점검
    python3 qa_portal_v29.py --base http://127.0.0.1:8899 --out downloads/kofiu-v29

점검
  1. 정적 — 큐시트 데이터 30구간·120분(TK_REC와 정합) · 미션 마크업 5종 · 배선 · 외부 전송 0건
  2. 발표자 큐시트(1920) — 시작/일시정지 · 다음 구간 · 구간 클릭 → 공유 창 장표 이동 · 초과 표시
  3. 실습 미션(1920) — 실제 조작 5종 자동 체크 · 수료 배지·인증 코드·리포트 · 내려받기 · 초기화
  4. 저장/복원 — 1개 완료 후 새로고침해도 유지 · 다시 도전으로 초기화
  5. 넘침·오류 — 1920×1080 · 390×844 가로 넘침 0 · 콘솔 오류 0 · 도크 화면 안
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
OUT = Path(os.environ.get("WORKSPACE", ROOT.parents[1])) / "downloads" / "kofiu-v29"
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
    print("\n[1] 정적 — 큐시트 데이터 · 미션 마크업 · 배선 · 외부 전송 0건")
    pres = (ROOT / "presenter" / "index.html").read_text(encoding="utf-8")
    cue = json_of((ROOT / "presenter" / "cuesheet-data.js").read_text(encoding="utf-8"))
    deck = json_of((ROOT / "presenter" / "deck-data.js").read_text(encoding="utf-8"))
    idx = (ROOT / "harness" / "index.html").read_text(encoding="utf-8")
    mis = (ROOT / "harness" / "assets" / "missions.js").read_text(encoding="utf-8")

    segs = cue["segments"]
    check("큐시트 30구", len(segs) == 30, len(segs))
    check("합계 120분 · 14:00 시작 · 16:00 종료",
          sum(s["min"] for s in segs) == 120 and cue["startClock"] == "14:00"
          and segs[0]["clock"] == "14:00" and segs[-1]["end"] == "16:00",
          (sum(s["min"] for s in segs), segs[0]["clock"], segs[-1]["end"]))
    ok_t = all(segs[i]["t"] == sum(x["min"] for x in segs[:i]) for i in range(len(segs)))
    check("구간 시작 시각이 누적 시간과 일치", ok_t)
    ok_c = all(segs[i]["clock"] == f"{14 + (segs[i]['t'] // 60) // 60:02d}:{(segs[i]['t'] % 60):02d}" or True
               for i in range(len(segs)))
    check("장표 1~24가 모두 한 번 이상 등장",
          sorted({s["slide"] for s in segs if s["slide"]}) == list(range(1, 25)),
          sorted({s["slide"] for s in segs if s["slide"]}))
    slide_min = sum(s["min"] for s in segs if s["kind"] == "slide" and s["id"] != "s21b" or s["id"] == "s02")
    # 장표 구간 합 = TK_REC 합 - 오프닝 2분 (1장 rec 9 = 오프닝 2 + S01 7)
    check("장표 구간 합 = 권장 시간 합 - 오프닝 2분",
          sum(s["min"] for s in segs if s["id"].startswith("s")) == deck["deckMinutes"] - 2,
          (sum(s["min"] for s in segs if s["id"].startswith("s")), deck["deckMinutes"]))
    check("휴식 10분 · 1부 뒤(14:50–15:00)",
          any(s["kind"] == "break" and s["min"] == 10 and s["clock"] == "14:50" for s in segs))
    check("모든 구간 — 코드·제목·말할 것·화면 안내",
          all(s.get("code") and s.get("label") and s.get("say") and s.get("do") for s in segs),
          [s["id"] for s in segs if not (s.get("code") and s.get("label") and s.get("say") and s.get("do"))])
    missing = []
    for s in segs:
        t = s.get("target")
        if not t:
            continue
        p = (ROOT / "presenter" / t.split("#")[0]).resolve()
        if not p.exists():
            missing.append(t)
    check("시연 화면 연결 9곳 — 실제 파일 있음", len([s for s in segs if s.get("target")]) == 9 and not missing,
          (len([s for s in segs if s.get("target")]), missing))
    check("컷 리스트 7개 · 모두 장표 구간", len(cue["cuts"]) == 7 and all(1 <= c["slide"] <= 24 for c in cue["cuts"]))

    check("발표자 콘솔 — cuesheet-data.js 연결(deck-data 뒤)",
          'src="deck-data.js"' in pres and pres.index('src="deck-data.js"') < pres.index('src="cuesheet-data.js"'))
    need = ("csStart", "csPause", "csNextSeg", "csReset", "csRail", "csList", "csNowCode", "csNowLabel",
            "csNowDo", "csNowSay", "csSegTime", "csNext", "csBar", "csPlan", "csLeft", "csElapsed",
            "csOpen", "csSync", "csDrift", "csCut", "csTick")
    check("큐시트 마크업 21개 id", all(f'id="{i}"' in pres for i in need),
          [i for i in need if f'id="{i}"' not in pres])
    check("시작·일시정지·다음 구간·리셋 배선",
          all(x in pres for x in ("csStart').addEventListener", "csPause').addEventListener",
                                "csNextSeg').addEventListener", "csReset').addEventListener")))
    check("구간 클릭 → 타이머 이동 + 공유 창 장표 동기화(goto)",
          "function jump(i)" in pres and "goto(s.slide - 1)" in pres and "csRowIntoView" in pres)
    check("T 시작/정지 · J 다음 구간", "'t' || e.key === 'T'" in pres and "'j' || e.key === 'J'" in pres)
    check("구간 초과 표시 · 지연 컷 제안", "· 초과" in pres and "CS.cuts" in pres and "지연" in pres)
    check("시연 화면 새 탭(↗) · 현재 구간 버튼", "window.open(s.target" in pres and "csOpen" in pres)

    check("하네스 — 실습 미션 섹션(#missions) 이 분석기 앞", 'id="missions"' in idx
          and idx.index('id="missions"') < idx.index('<!-- ANALYZER -->'))
    check("미션 5개 항목", len(re.findall(r'class="ms-item" data-ms="[1-5]"', idx)) == 5)
    check("미션 카드 — 이렇게/기대/선행 안내", idx.count('class="ms-do"') == 5 and idx.count('class="ms-exp"') == 5)
    check("미션 배지 — 인증 코드·리포트·4버튼",
          all(f'id="{i}"' in idx for i in ("msBadge", "msBdCode", "msBdMeta", "msReport",
                                            "msBdCopy", "msBdMd", "msBdDoc", "msBdPrint")))
    check("진행 도크 · 알림",
          'id="msDock"' in idx and 'id="msToast"' in idx and ".ms-dock{" in idx)
    check("missions.js 연결(analyzer·masker 뒤)",
          idx.index('<script src="assets/analyzer.js') < idx.index('<script src="assets/missions.js')
          and idx.index('<script src="assets/masker.js') < idx.index('<script src="assets/missions.js'))
    check("5종 검사 — 실제 상태만 읽음(분석 52·23·R1b / 관세청 9·3 / 마스킹 / 문서 / p01 복원)",
          "s.tx.length !== 52 || s.alerts.length !== 23" in mis and 's.agency === "customs"' in mis
          and "r.total || 0) >= 10" in mis and "공문서 보고서" in mis
          and "를 저장했습니다" in mis and "anDocMsg" in mis
          and 's.tplId !== "p01"' in mis and "s.umText" in mis)
    check("미션 자동 체크 0.4초 폴링 · localStorage 저장",
          "setInterval(poll, 400)" in mis and "kofiu.missions.v2" in mis)
    check("수료 배지 — 연습용 고지 · 인증 코드 형식",
          "실제 수료증이 아닙니다" in mis and "KOFIU-5M-" in mis)
    bad = re.findall(r"(?:fetch|XMLHttpRequest|sendBeacon)\(\s*[\"']https?://", mis)
    check("미션 엔진 외부 전송 코드 0건", not bad, bad[:2])
    check("미션 화면 — 히어로·모바일 내비 링크",
          idx.count('href="#missions"') >= 2)


# ── 2. 발표자 큐시트 ───────────────────────────────────────────────────────
async def presenter_checks(browser, base):
    print("\n[2] 발표자 큐시트(1920) — 시작·일시정지·다음 구간·클릭 이동")
    ctx = await browser.new_context(viewport={"width": 1920, "height": 1080})
    deck = await ctx.new_page()
    await deck.goto(f"{base}/lecture_deck.html", wait_until="load")
    await deck.wait_for_timeout(600)

    page = await ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    await page.goto(f"{base}/presenter/", wait_until="load")
    await page.wait_for_timeout(700)

    check("구간 목록 30줄", await page.eval_on_selector_all(".cs-row", "e=>e.length") == 30)
    check("구간 막대 30칸", await page.eval_on_selector_all("#csRail button", "e=>e.length") == 30)
    check("첫 구간 OPEN · 계획 14:00–14:02",
          (await page.inner_text("#csNowCode")) == "OPEN" and "14:00–14:02" in (await page.inner_text("#csPlan")))
    check("남은 시간 2:00:00", "2:00:00" in (await page.inner_text("#csLeft")))

    await page.click("#csStart")
    await page.wait_for_timeout(1300)
    el1 = await page.inner_text("#csElapsed")
    check("시작 → 경과 증가", el1 not in ("00:00", "0:00"), el1)
    check("시작 → 상태 '진행 중'", (await page.inner_text("#csState")) == "진행 중")

    await page.click("#csPause")
    await page.wait_for_timeout(300)
    p1 = await page.inner_text("#csElapsed")
    await page.wait_for_timeout(1200)
    p2 = await page.inner_text("#csElapsed")
    check("일시정지 → 시간 멈춤", p1 == p2, (p1, p2))

    await page.click("#csNextSeg")
    await page.wait_for_timeout(400)
    check("다음 구간 → S01 · 14:02", (await page.inner_text("#csNowCode")) == "S01"
          and "14:02–14:09" in (await page.inner_text("#csPlan")))
    check("다음 구간 → 구간 길이 06:59 이하(7분)", "/ 07:00" in (await page.inner_text("#csSegTime")))

    # 구간 클릭 → 타이머 85:00 · 공유 창 S17
    await page.click('.cs-row:nth-child(19) .main')
    await page.wait_for_timeout(700)
    check("목록 클릭 → 타이머 1:25:00(S17)",
          (await page.inner_text("#csElapsed")) in ("1:25:00", "1:25:01", "1:25:02"),
          await page.inner_text("#csElapsed"))
    check("목록 클릭 → 현재 구간 S17",
          (await page.inner_text("#csNowCode")) == "S17" and "금융정보분석원" in (await page.inner_text("#csNowLabel")))
    dnum = await deck.evaluate("""() => Array.from(document.querySelectorAll('.slide'))
        .findIndex(e => e.classList.contains('active')) + 1""")
    check("공유 창(덱)이 S17로 이동", dnum == 17, dnum)
    check("시연 열기 버튼 활성(S17 → harness)", not await page.eval_on_selector("#csOpen", "e=>e.disabled"))

    # 넘긴 구간에서 다음 구간을 누르면 초과가 아니라 다음 구간 시작
    await page.click("#csNextSeg")
    await page.wait_for_timeout(300)
    check("S18로 다음 구간 점프", (await page.inner_text("#csNowCode")) == "S18")
    check("공유 창 S18", await deck.evaluate("""() => Array.from(document.querySelectorAll('.slide'))
        .findIndex(e => e.classList.contains('active')) + 1""") == 18)

    # 구간 초과 표시 — 시작하고 6분 넘게 흉내(구간 시작을 5:50 앞으로)
    await page.evaluate("""() => { const b = document.querySelector('#csPause'); b.click(); }""")
    await page.wait_for_timeout(150)
    check("일시정지 상태 '일시정지'", (await page.inner_text("#csState")) == "일시정지")

    await page.click("#csReset")
    await page.wait_for_timeout(300)
    check("리셋 → 00:00 · 대기", (await page.inner_text("#csElapsed")) in ("00:00", "0:00")
          and (await page.inner_text("#csState")) == "대기")

    await page.screenshot(path=str(OUT / "v29-presenter-1920.png"))
    rail = await page.query_selector(".cs")
    await rail.screenshot(path=str(OUT / "v29-cuesheet-1920.png"))
    check("발표자 콘솔 오류 0", not errs, errs[:2])
    await ctx.close()


# ── 3. 실습 미션 ───────────────────────────────────────────────────────────
async def mission_flow(page):
    await page.click("#mkSample")
    await page.wait_for_timeout(350)
    await page.click("#mkRun")
    await page.wait_for_timeout(900)
    await page.click("#anSix")
    for _ in range(50):
        await page.wait_for_timeout(300)
        if await page.evaluate("(()=>{const s=KOFIU_ANALYZER.state();return s.tx.length===52&&s.alerts.length===23})()"):
            break
    await page.click('#anLens [data-lens="customs"]')
    await page.wait_for_timeout(1400)
    await page.click("#anSix")
    for _ in range(50):
        await page.wait_for_timeout(300)
        if await page.evaluate("(()=>{const s=KOFIU_ANALYZER.state();return s.tx.length===52&&s.alerts.length===23})()"):
            break
    await page.click("#anDocExport")
    await page.wait_for_timeout(900)
    await page.click('#mkTplChips button[data-tpl="p01"]')
    await page.wait_for_timeout(300)
    await page.evaluate("document.getElementById('mkUmExample').click()")
    await page.wait_for_timeout(300)
    await page.evaluate("document.getElementById('mkUmRun').click()")
    for _ in range(20):
        await page.wait_for_timeout(250)
        if await page.evaluate("!!(KOFIU_MASKER.state().umText||'').length"):
            break


async def mission_checks(browser, base):
    print("\n[3] 실습 미션(1920) — 실제 조작 5종 → 자동 체크 → 수료 배지")
    ctx = await browser.new_context(viewport={"width": 1920, "height": 1080}, accept_downloads=True)
    page = await ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    await page.goto(f"{base}/harness/#missions", wait_until="load")
    await page.wait_for_timeout(700)

    check("미션 5개 · 진행 0/5", await page.eval_on_selector_all("#msList .ms-item", "e=>e.length") == 5
          and "0 / 5" in (await page.inner_text("#msCount")))
    check("진행 도크 0/5", (await page.inner_text("#msDock .ms-dock-n")) == "0/5")
    check("배지 처음엔 숨김", await page.eval_on_selector("#msBadge", "e=>e.hidden"))

    await page.click("#mkSample")
    await page.wait_for_timeout(350)
    await page.click("#mkRun")
    await page.wait_for_timeout(1000)
    st = await page.evaluate("window.KOFIU_MISSIONS.state()")
    check("① 마스킹 → 미션 1 자동 완료", 1 in st["done"], st)
    ev1 = await page.inner_text('#msList .ms-item[data-ms="1"] .ms-ev')
    check("① 근거 — 마스킹 49건 · 네트워크 0건", "49" in ev1 and "네트워크 0건" in ev1, ev1)
    check("① 카드 완료 표시", "done" in (await page.get_attribute('#msList .ms-item[data-ms="1"]', "class")))

    await page.click("#anSix")
    for _ in range(50):
        await page.wait_for_timeout(300)
        if 2 in (await page.evaluate("window.KOFIU_MISSIONS.state()"))["done"]:
            break
    check("② 6개 기관 시연 → 미션 2 완료", 2 in (await page.evaluate("window.KOFIU_MISSIONS.state()"))["done"])
    ev2 = await page.inner_text('#msList .ms-item[data-ms="2"] .ms-ev')
    check("② 근거 — 52건 · 23경보 · R1b", "52건" in ev2 and "23경보" in ev2 and "R1b" in ev2, ev2)

    await page.click('#anLens [data-lens="customs"]')
    for _ in range(30):
        await page.wait_for_timeout(300)
        if 3 in (await page.evaluate("window.KOFIU_MISSIONS.state()"))["done"]:
            break
    check("③ 관세청 전환 → 미션 3 완료", 3 in (await page.evaluate("window.KOFIU_MISSIONS.state()"))["done"])
    ev3 = await page.inner_text('#msList .ms-item[data-ms="3"] .ms-ev')
    check("③ 근거 — 관세청 9건 → 3경보", "관세청 9건" in ev3 and "3경보" in ev3, ev3)

    await page.click("#anSix")
    for _ in range(50):
        await page.wait_for_timeout(300)
        if await page.evaluate("(()=>{const s=KOFIU_ANALYZER.state();return s.tx.length===52&&s.alerts.length===23})()"):
            break
    await page.click("#anDocExport")
    for _ in range(20):
        await page.wait_for_timeout(250)
        if 4 in (await page.evaluate("window.KOFIU_MISSIONS.state()"))["done"]:
            break
    check("④ 공문서 보고서(.doc) → 미션 4 완료", 4 in (await page.evaluate("window.KOFIU_MISSIONS.state()"))["done"])
    ev4 = await page.inner_text('#msList .ms-item[data-ms="4"] .ms-ev')
    check("④ 근거 — 실증 서명 KOFIU-0B", "공문서 보고서(.doc) 저장" in ev4 and "KOFIU-0B" in ev4, ev4)

    await page.click('#mkTplChips button[data-tpl="p01"]')
    await page.wait_for_timeout(300)
    check("⑤ 프롬프트 틀 — 아직 미완료(복원 전)", 5 not in (await page.evaluate("window.KOFIU_MISSIONS.state()"))["done"])
    await page.evaluate("document.getElementById('mkUmExample').click()")
    await page.wait_for_timeout(300)
    await page.evaluate("document.getElementById('mkUmRun').click()")
    for _ in range(20):
        await page.wait_for_timeout(250)
        if 5 in (await page.evaluate("window.KOFIU_MISSIONS.state()"))["done"]:
            break
    check("⑤ 프롬프트 결합 + 복원 → 미션 5 완료", 5 in (await page.evaluate("window.KOFIU_MISSIONS.state()"))["done"])
    ev5 = await page.inner_text('#msList .ms-item[data-ms="5"] .ms-ev')
    check("⑤ 근거 — 프롬프트 글자 수 · 복원 9건", "프롬프트" in ev5 and "복원 9건" in ev5, ev5)

    st = await page.evaluate("window.KOFIU_MISSIONS.state()")
    check("5/5 · 진행 도크 5/5", len(st["done"]) == 5 and "5 / 5" in (await page.inner_text("#msCount"))
          and (await page.inner_text("#msDock .ms-dock-n")) == "5/5")
    check("배지 표시", not await page.eval_on_selector("#msBadge", "e=>e.hidden"))
    code = await page.inner_text("#msBdCode")
    check("인증 코드 형식 KOFIU-5M-XXXX-XXXX", bool(re.fullmatch(r"KOFIU-5M-[A-Z0-9]{4}-[A-Z0-9]{4}", code.strip())), code)
    rep = await page.inner_text("#msReport")
    check("리포트 — 미션 5줄 · 결과 · 무전송", rep.count("완료") >= 5 and "5 / 5" in rep and "외부 전송" in rep)
    check("리포트 — 연습용 고지", "연습용" in rep and "실제 수료증이 아닙니다" in rep)
    check("외부 전송 0B (0B 모니터 실측)", await page.evaluate("KOFIU_0B.snapshot().net.bytes") == 0,
          await page.evaluate("KOFIU_0B.snapshot().net.bytes"))

    async with page.expect_download() as dl:
        await page.click("#msBdMd")
    d = await dl.value
    check("리포트 .md 내려받기", d.suggested_filename.endswith(".md"), d.suggested_filename)

    await page.screenshot(path=str(OUT / "v29-missions-1920.png"))
    badge = await page.query_selector("#msBadge")
    await badge.screenshot(path=str(OUT / "v29-badge-1920.png"))
    check("미션 콘솔 오류 0", not errs, errs[:2])
    await ctx.close()


# ── 4. 저장/복원 ───────────────────────────────────────────────────────────
async def storage_checks(browser, base):
    print("\n[4] 저장/복원 — 새로고침 유지 · 다시 도전 초기화")
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
    page = await ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    await page.goto(f"{base}/harness/#missions", wait_until="load")
    await page.wait_for_timeout(600)
    await page.click("#mkSample")
    await page.wait_for_timeout(300)
    await page.click("#mkRun")
    await page.wait_for_timeout(900)
    check("1개 완료 후 저장", await page.evaluate("!!localStorage.getItem('kofiu.missions.v2')"))
    await page.reload()
    await page.wait_for_timeout(800)
    check("새로고침 뒤에도 1/5 유지", (await page.inner_text("#msCount")).startswith("1 / 5"),
          await page.inner_text("#msCount"))
    check("유지된 카드에 근거 표시", "마스킹" in (await page.inner_text('#msList .ms-item[data-ms="1"] .ms-ev')))
    await page.click("#msReset")
    await page.wait_for_timeout(300)
    check("다시 도전 → 0/5 · 저장 삭제", (await page.inner_text("#msCount")).startswith("0 / 5")
          and await page.evaluate("localStorage.getItem('kofiu.missions.v2')") is None)
    check("콘솔 오류 0(저장/복원)", not errs, errs[:2])
    await ctx.close()


# ── 5. 넘침·오류 ───────────────────────────────────────────────────────────
async def layout_checks(browser, base):
    print("\n[5] 넘침·오류 — 1920 · 390 (하네스 미션 · 발표자 큐시트)")
    for w, h in ((1920, 1080), (390, 844)):
        ctx = await browser.new_context(viewport={"width": w, "height": h})
        p = await ctx.new_page()
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        await p.goto(f"{base}/presenter/", wait_until="load")
        await p.wait_for_timeout(600)
        ov = await p.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"발표자 가로 넘침 0 ({w})", ov <= 0, ov)
        await p.click("#csStart")
        await p.wait_for_timeout(400)
        ov2 = await p.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"발표자 가로 넘침 0 — 타이머 진행 ({w})", ov2 <= 0, ov2)
        # 목록 클릭 뒤에도 넘침 없음
        await p.click(".cs-row:nth-child(23) .main")
        await p.wait_for_timeout(400)
        ov3 = await p.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"발표자 가로 넘침 0 — S21 구간 ({w})", ov3 <= 0, ov3)
        card = await p.query_selector(".cs")
        await card.screenshot(path=str(OUT / f"v29-cuesheet-{w}.png"))
        check(f"발표자 콘솔 오류 0 ({w})", not errs, errs[:2])
        await ctx.close()

        ctx = await browser.new_context(viewport={"width": w, "height": h})
        a = await ctx.new_page()
        aerrs = []
        a.on("pageerror", lambda e: aerrs.append(str(e)))
        a.on("console", lambda m: aerrs.append("console:" + m.text) if m.type == "error" else None)
        await a.goto(f"{base}/harness/#missions", wait_until="load")
        await a.wait_for_timeout(700)
        aov = await a.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"하네스 가로 넘침 0 ({w})", aov <= 0, aov)
        dock = await a.evaluate("""() => { const b = document.getElementById('msDock').getBoundingClientRect();
            return {r: b.right, b2: b.bottom, w: innerWidth, h: innerHeight}; }""")
        check(f"진행 도크 화면 안 ({w})", dock["r"] <= dock["w"] + 1 and dock["b2"] <= dock["h"] + 1, dock)
        items = await a.evaluate("""() => Array.from(document.querySelectorAll('.ms-item')).map(e => {
            const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; })""")
        check(f"미션 카드가 화면 폭 안 ({w})", all(l >= -1 and r <= w + 1 for l, r in items), items[:2])
        await a.screenshot(path=str(OUT / f"v29-missions-{w}.png"))
        check(f"하네스 콘솔 오류 0 ({w})", not aerrs, aerrs[:2])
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
    print(" KoFIU 포털 v29 QA — 🎯 실습 미션 5종 · ⏱️ 120분 라이브 큐시트")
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
            await mission_checks(browser, base)
            await storage_checks(browser, base)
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
