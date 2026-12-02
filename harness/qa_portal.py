#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 하네스 웹 포털 라이브 QA — 데스크톱·모바일, 상호작용, CLS, 응답성."""
import json, time
from playwright.sync_api import sync_playwright

URL = "https://changgi.github.io/kofiu-ai-lecture-2026/harness/"
OUT = "/workspace/browser"
res = {"console_errors": [], "checks": {}}


def check(name, ok, detail=""):
    res["checks"][name] = {"ok": bool(ok), "detail": detail}
    print(("  ✓ " if ok else "  ✗ ") + name + (f"  {detail}" if detail else ""))


with sync_playwright() as p:
    b = p.chromium.launch()
    for label, w, h in [("desktop", 1440, 900), ("mobile", 390, 844)]:
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
        page = ctx.new_page()
        page.add_init_script("""
          window.__cls=0;
          new PerformanceObserver(l=>{for(const e of l.getEntries()){if(!e.hadRecentInput)window.__cls+=e.value}}).observe({type:'layout-shift',buffered:true});
        """)
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(URL, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(800)

        # overflow / CLS
        sw = page.evaluate("document.documentElement.scrollWidth")
        iw = page.evaluate("window.innerWidth")
        cls = page.evaluate("window.__cls")
        check(f"{label} 가로 오버플로 없음", sw <= iw + 1, f"scrollWidth={sw} innerWidth={iw}")
        check(f"{label} CLS < 0.1", cls < 0.1, f"CLS={cls:.4f}")

        # 성능
        nav = page.evaluate("(()=>{const n=performance.getEntriesByType('navigation')[0];return {dcl:n.domContentLoadedEventEnd,load:n.loadEventEnd}})()")
        check(f"{label} DOMContentLoaded < 2.5s", nav["dcl"] < 2500, f"{nav['dcl']:.0f}ms")

        # 탭 전환 — 인페이지 핸들러 지연과 클릭→표시 지연을 분리 측정
        handler = page.evaluate("""() => {
          const t=performance.now();
          document.querySelectorAll('#tabs .tab')[1].click();
          return performance.now()-t;
        }""")
        check(f"{label} 탭 핸들러 < 10ms", handler < 10, f"{handler:.1f}ms")
        t0 = time.perf_counter()
        page.click("text=02. CTR 회피")
        page.wait_for_selector("text=CTR은 0건, 그러나 보고 대상", state="visible", timeout=2000)
        dt = (time.perf_counter() - t0) * 1000
        check(f"{label} 클릭→표시 < 250ms", dt < 250, f"{dt:.0f}ms")

        # 법령 검색
        page.fill("#lawSearch", "제한대상자")
        page.wait_for_timeout(60)
        n = page.locator(".law-item").count()
        check(f"{label} 법령 검색 결과", n >= 1, f"{n}건")
        page.click(".law-item >> nth=0")
        check(f"{label} 조문 상세 표시", page.locator(".law-view h4").count() == 1)

        # 시뮬레이터
        page.click("text=ATM 쪼개기")
        page.click("#simRun")
        page.wait_for_timeout(80)
        out = page.inner_text("#simOut")
        check(f"{label} 시뮬레이터 응답", "6,440,000" in out or "CRITICAL" in out, out[:40].replace("\n", " "))
        sim_ms = page.evaluate("""() => {const t=performance.now(); document.getElementById('simRun').click(); return performance.now()-t;}""")
        check(f"{label} 시뮬레이터 핸들러 < 20ms", sim_ms < 20, f"{sim_ms:.1f}ms")

        # 취약점·방어 매트릭스
        rows = page.locator("#matrix .mx tbody tr").count()
        check(f"{label} 취약점 매트릭스 7행", rows == 7, f"{rows}행")
        check(f"{label} 다개년 추이 카드 3장", page.locator("#matrix .tr-card").count() == 3)
        page.fill("#lawSearch", "가상자산")
        page.wait_for_timeout(80)
        nv = page.locator(".law-item").count()
        check(f"{label} 연관법령 검색(가상자산)", nv >= 3, f"{nv}건")
        page.fill("#lawSearch", "대포통장")
        page.wait_for_timeout(80)
        nt = page.locator(".law-item").count()
        check(f"{label} 연관법령 검색(대포통장)", nt >= 2, f"{nt}건")
        page.fill("#lawSearch", "제한대상자")
        page.wait_for_timeout(80)

        # 내부통제 시나리오 + 감사 시뮬레이터
        page.click("text=06. 내부통제 자체감사")
        page.wait_for_timeout(120)
        p6 = page.inner_text("#sc5")
        check(f"{label} 내부통제 시나리오 표시", "CTR 46일" in p6, p6[:30].replace("\n", " "))
        page.fill("#simText", "CTR 보고대장에서 30일 넘긴 건과 CDD 주소 누락을 감사해줘")
        page.click("#simRun")
        page.wait_for_timeout(80)
        out2 = page.inner_text("#simOut")
        check(f"{label} 감사 시뮬레이터 응답", "R12" in out2 and "최장 지연 46일" in out2, out2[:40].replace("\n", " "))
        page.fill("#simText", "가상계좌로 받은 돈을 1시간 안에 간편송금으로 나눠 보냈어")
        page.click("#simRun")
        page.wait_for_timeout(80)
        out3 = page.inner_text("#simOut")
        check(f"{label} R9 시뮬레이터 응답", "R9" in out3, out3[:40].replace("\n", " "))

        # 카드뉴스 슬라이더
        page.click("#next")
        page.wait_for_timeout(120)
        tf = page.evaluate("getComputedStyle(document.getElementById('track')).transform")
        check(f"{label} 카드뉴스 슬라이드", tf != "none" and "matrix" in tf, tf[:38])

        # 에이전트 모달
        page.click("#agentGrid .card >> nth=0")
        page.wait_for_timeout(80)
        check(f"{label} 에이전트 모달", page.locator("#modal.on").count() == 1)
        page.keyboard.press("Escape")

        # 영상
        v = page.evaluate("(()=>{const v=document.getElementById('demoVideo');return v?{d:v.duration,rs:v.readyState}:null})()")
        check(f"{label} 시연 영상 로드", bool(v) and v["rs"] >= 1 and (v["d"] or 0) > 10, str(v))

        # 외부 리소스 상태
        for name, u in [("zip", URL + "kofiu-harness.zip"), ("mp4", URL + "kofiu_harness_demo.mp4"),
                        ("card1", URL + "assets/card_1.png"), ("guide", URL + "KOFIU_HARNESS_GUIDE.md")]:
            r = page.request.get(u)
            check(f"{label} {name} 200", r.status == 200, str(r.status))

        page.screenshot(path=f"{OUT}/qa-{label}.png", full_page=(label == "mobile"))
        res["console_errors"] += [f"{label}: {e}" for e in errs]
        check(f"{label} 콘솔 에러 없음", not errs, "; ".join(errs[:2]))
        ctx.close()
    b.close()

print("\n결과:", sum(1 for c in res["checks"].values() if c["ok"]), "/", len(res["checks"]))
json.dump(res, open("/workspace/browser/qa-report.json", "w"), ensure_ascii=False, indent=1)
bad = [k for k, v in res["checks"].items() if not v["ok"]]
if bad:
    print("실패:", ", ".join(bad))
