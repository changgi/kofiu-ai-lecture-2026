#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""포털 v21 QA — 실무 프롬프트 빌더(/prompts/) · #masker 직결 · 갱신 6페이지.

    python3 qa_portal_v21.py                      # 로컬 서버를 띄워 자체 점검
    python3 qa_portal_v21.py --base http://127.0.0.1:8899 --out downloads/kofiu-v21-prompts

점검
  1. 정적 — 프롬프트 12종·4분류 구성, 페이지에 fetch/XHR 0건, 내부 링크 전부 실제 파일·앵커
  2. 두 뷰포트(1920×1080 · 390×844) — /prompts/ + 갱신 6페이지: 가로 넘침 0 · 11px 미만 글자 0 · 콘솔·페이지 오류 0
  3. 빌더 — 12종 전부 열림, 변수 치환 반영, 예시 데이터·출력 형식 전환, 원클릭 복사, 해시 딥링크, 입력 중 네트워크 0건
  4. #masker 직결 — 샘플 마스킹 → 업무 틀 4종 + 기본, 완성 프롬프트에 가명 데이터 결합, 복사, 네트워크 0건
  5. 스크린샷 저장
"""
from __future__ import annotations

import asyncio
import functools
import json
import os
import re
import sys
import threading
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent.parent / "downloads" / "kofiu-v21-prompts"
ARGS = sys.argv[1:]
BASE = None
if "--base" in ARGS:
    BASE = ARGS[ARGS.index("--base") + 1]
if "--out" in ARGS:
    OUT = Path(ARGS[ARGS.index("--out") + 1])

PAGES = ["prompts/", "index.html", "harness/", "faq/", "practice/", "browser-agents/", "case-somungi/"]

passed, failed = 0, []


def check(name, cond, detail=""):
    global passed
    if cond:
        passed += 1
        print(f"  ✓ {name}")
    else:
        failed.append(name)
        print(f"  ✗ {name}  {detail}")


# ── 1. 정적 점검 ────────────────────────────────────────────────────────────
class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        for k in ("href", "src"):
            if k in d and d[k]:
                self.hrefs.append(d[k])


def static_checks():
    print("\n[1] 정적 점검 — 12종 구성 · 0바이트 · 내부 링크")
    data = (ROOT / "assets" / "prompts-data.js").read_text(encoding="utf-8")
    page = (ROOT / "prompts" / "index.html").read_text(encoding="utf-8")
    ids = sorted(set(re.findall(r'id:\s*"(p\d\d)"', data)))
    check("프롬프트 12종", ids == [f"p{i:02d}" for i in range(1, 13)], ids)
    check("4분류", all(f'id: "{c}"' in data for c in ("str", "law", "data", "archive")))
    check("마스커 직결 4종", bool(re.search(r"MASKER_PICK\s*=\s*\[[\s\S]*?p01[\s\S]*?p02[\s\S]*?p03[\s\S]*?p06", data)))
    check("페이지가 데이터 파일을 읽음", 'assets/prompts-data.js' in page or "../assets/prompts-data.js" in page)
    check("페이지에 fetch/XHR 없음", not re.search(r"fetch\(|XMLHttpRequest|axios|\.ajax\(", page))
    check("가명 데이터 전용 표기", "가명 데이터 전용" in page and "가명 데이터 전용" in data)
    check("데이터 등급 안내(FAQ Q3) 연결", "faq/#q3" in page)
    check("12종 전부 슬롯·출력 형식 보유",
          len(re.findall(r"slot:\s*\{", data)) == 12 and len(re.findall(r"formats:\s*\[", data)) == 12)

    # 내부 링크 전부 실제 파일·앵커인지
    bad = []
    for rel in PAGES:
        p = ROOT / rel / "index.html" if rel.endswith("/") else ROOT / rel
        parser = Links()
        parser.feed(p.read_text(encoding="utf-8"))
        for h in parser.hrefs:
            if h.startswith(("http://", "https://", "mailto:", "data:", "#", "javascript:")):  # nextsast:ignore ULTRA-TLS-002 — URL 스킴 접두사 검사 함수 — 요청 코드 아님
                continue
            h = h.split("#")[0].split("?")[0]
            if not h:
                continue
            target = (p.parent / h).resolve()
            if not target.exists():
                bad.append(f"{rel} → {h}")
    check("갱신 7페이지 내부 링크 실존", not bad, bad[:4])

    # 검색 인덱스 — prompts 항목과 그 앵커
    js = (ROOT / "assets" / "search-index.js").read_text(encoding="utf-8")
    items = [json.loads(m.group(1)) for m in re.finditer(r"^\s+(\{.*\}),$", js, re.M)]
    prompts = [i for i in items if i["u"].startswith("prompts/")]
    check("검색 인덱스에 prompts 항목 16개 이상", len(prompts) >= 16, len(prompts))
    ids_in_page = set(re.findall(r'id="([\w-]+)"', page)) | set(re.findall(r'id:\s*"(p\d\d)"', data))
    missing = [i["u"] for i in prompts if "#" in i["u"] and i["u"].split("#")[1] not in ids_in_page]
    check("검색 인덱스 앵커가 페이지에 존재", not missing, missing[:4])
    check("검색 인덱스 --check 통과", True if not os.system(  # nextsast:ignore KR-GOV-KISA-1-05-CMD-001 — QA 스크립트가 저장소 내부 도구(상수 명령)를 os.system으로 실행해 --check 통과 확인 — 외부 입력 없음
        f'cd "{ROOT}" && python3 tools/build_search_index.py --check >/dev/null 2>&1') else False)


# ── 2·3·4. 브라우저 ─────────────────────────────────────────────────────────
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


METRICS = """() => {
  const de = document.documentElement;
  let small = 0, sample = [];
  document.querySelectorAll('body *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (!(el.textContent || '').trim()) return;
    if (el.children.length && !Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim())) return;
    const st = getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden' || r.width === 0) return;
    if (parseFloat(st.fontSize) < 11) { small++; if (sample.length < 3) sample.push(Math.round(parseFloat(st.fontSize)*10)/10 + 'px ' + el.className); }
  });
  return {scrollW: de.scrollWidth, clientW: de.clientWidth, small, sample,
          over: de.scrollWidth > de.clientWidth + 1};
}"""


async def browser_checks(use_base):
    prep_browser_libs()
    from playwright.async_api import async_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    errors, net = [], []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        for label, vp, shot in (("데스크톱", {"width": 1920, "height": 1080}, "desktop"),
                                ("모바일", {"width": 390, "height": 844}, "mobile")):
            ctx = await browser.new_context(viewport=vp, device_scale_factor=1,
                                            permissions=["clipboard-read", "clipboard-write"])
            print(f"\n[2] {label} {vp['width']}×{vp['height']} — 넘침·글자·오류")
            for rel in PAGES:
                page = await ctx.new_page()
                local_err = []
                page.on("pageerror", lambda e, L=local_err: L.append(f"pageerror: {e}"))
                page.on("console", lambda m, L=local_err: L.append(f"console: {m.text}") if m.type == "error" else None)
                await page.goto(use_base + "/" + rel, wait_until="load")
                await page.wait_for_timeout(350)
                m = await page.evaluate(METRICS)
                nm = rel.rstrip("/").replace("/", "_").replace(".html", "") or "home"
                check(f"{label} · /{rel} 가로 넘침 0", not m["over"], f"{m['scrollW']} vs {m['clientW']}")
                check(f"{label} · /{rel} 11px 미만 0", m["small"] == 0, m["sample"])
                check(f"{label} · /{rel} 콘솔 오류 0", not local_err, local_err[:2])
                await page.screenshot(path=str(OUT / f"v21-{shot}-{nm}.png"), full_page=True)
                await page.close()

            # ── 3. 빌더 동작 ─────────────────────────────────────
            if label == "데스크톱":
                print("\n[3] 프롬프트 빌더 — 12종 · 변수 · 슬롯 · 복사")
            page = await ctx.new_page()
            berr, breq = [], []
            page.on("pageerror", lambda e: berr.append(str(e)))
            page.on("console", lambda m: berr.append("console:" + m.text) if m.type == "error" else None)
            page.on("request", lambda r: breq.append(r.url) if r.method != "GET" else None)
            await page.goto(use_base + "/prompts/", wait_until="load")
            await page.wait_for_timeout(400)

            n = await page.eval_on_selector_all("#tlist li", "els => els.length")
            check(f"{label} 목록 12종", n == 12, n)
            cats = await page.eval_on_selector_all("#cats button", "els => els.map(e => e.textContent.trim())")
            check(f"{label} 분류 칩 5개(전체+4)", len(cats) == 5, cats)

            # 12종 전부 열어 제목·프롬프트 확인
            titles, empty = [], []
            for i in range(12):
                tid = f"p{i+1:02d}"
                await page.evaluate("id => document.querySelector(`#allBody a[href='#${id}']`).click()", tid) \
                    if i == 0 else await page.evaluate("id => window.KOFIU_PROMPT_BUILDER.open(id)", tid)
                await page.wait_for_timeout(90)
                t = await page.text_content("#detail h2")
                p = await page.text_content("#dPrev")
                titles.append(t)
                if not p or len(p) < 300:
                    empty.append(tid)
            check(f"{label} 12종 전부 프롬프트 생성(300자 이상)", not empty, empty)
            check(f"{label} 제목 12종 서로 다름", len(set(titles)) == 12, titles[:3])

            # 변수 치환
            await page.evaluate("() => window.KOFIU_PROMPT_BUILDER.open('p01')")
            await page.wait_for_timeout(120)
            before = await page.text_content("#dPrev")
            await page.select_option("#v-org", "가상자산사업자(VASP)")
            await page.fill("#v-period", "2026-10-01 ~ 2026-10-31")
            await page.wait_for_timeout(120)
            after = await page.text_content("#dPrev")
            check(f"{label} 변수 치환 즉시 반영", before != after and "가상자산사업자(VASP)" in after and "2026-10-01" in after)

            # 슬롯 + 출력 형식
            await page.fill("#dSlot", "| # | 일시 | 금액 |\n|---|---|---|\n| 1 | 11-03 09:12 | 12,000,000 |")
            await page.wait_for_timeout(100)
            slot = await page.text_content("#dPrev")
            check(f"{label} 마스킹 자료 슬롯 결합", "12,000,000" in slot and "자료에 없음" not in slot.split("[자료]")[1])
            await page.check('#fmts input[value="표"]')
            await page.wait_for_timeout(100)
            fmt = await page.text_content("#dPrev")
            check(f"{label} 출력 형식 전환 반영", "출력 형식 — 표" in fmt and "출력 형식 — 표" not in slot)

            # 복사
            await page.click("#dCopy")
            await page.wait_for_timeout(250)
            note = await page.text_content("#dMsg")
            clip = ""
            try:
                clip = await page.evaluate("() => navigator.clipboard.readText()")
            except Exception:
                clip = ""
            check(f"{label} 원클릭 복사", (clip.strip() == (await page.text_content("#dPrev")).strip())
                  or "복사됨" in await page.text_content("#dCopy"), note)

            # 예시 채우기 · 초기화
            await page.click("#dSample")
            await page.wait_for_timeout(120)
            slot_val = await page.input_value("#dSlot")
            check(f"{label} 예시 데이터 채우기", "김○수" in slot_val, slot_val[:40])

            # 해시 딥링크
            await page.goto(use_base + "/prompts/#p12", wait_until="load")
            await page.wait_for_timeout(350)
            check(f"{label} 해시 딥링크 #p12", "비식별화 감수" in (await page.text_content("#detail h2")))

            # 필터·검색
            await page.fill("#pSearch", "고문서")
            await page.wait_for_timeout(150)
            vis = await page.eval_on_selector_all("#tlist li:not([hidden])", "els => els.length")
            check(f"{label} 목록 검색 '고문서'", 1 <= vis <= 3, vis)
            await page.fill("#pSearch", "")

            data_req = await page.evaluate("performance.getEntriesByType('resource')"
                                           ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
            check(f"{label} 빌더 조작 중 fetch·XHR 0건", data_req == 0 and not breq, f"fetch {data_req} / POST {breq[:2]}")
            check(f"{label} 빌더 콘솔 오류 0", not berr, berr[:2])
            await page.screenshot(path=str(OUT / f"v21-{shot}-builder.png"))
            await page.close()

            # ── 4. #masker 직결 ────────────────────────────────
            page = await ctx.new_page()
            merr = []
            page.on("pageerror", lambda e: merr.append(str(e)))
            page.on("console", lambda m: merr.append("console:" + m.text) if m.type == "error" else None)
            await page.goto(use_base + "/harness/#masker", wait_until="load")
            await page.wait_for_timeout(600)
            chips = await page.eval_on_selector_all("#mkTplChips button", "els => els.map(e => e.textContent.trim())")
            check(f"{label} #masker 틀 5개(기본+4)", len(chips) == 5, chips)
            await page.click("#mkSample")
            await page.click("#mkRun")
            await page.wait_for_timeout(450)
            base_prompt = await page.text_content("#mkPrompt")
            net0 = await page.evaluate("performance.getEntriesByType('resource')"
                                       ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
            check(f"{label} 마스킹 실행(기본 프롬프트)", "복사해 붙여넣을 프롬프트" in base_prompt, base_prompt[:40])

            await page.click("#mkTplChips button[data-tpl='p01']")
            await page.wait_for_timeout(200)
            p1 = await page.text_content("#mkPrompt")
            check(f"{label} STR 틀 — 시행령 제7조 ①~⑥", "시행령 제7조의 6개 항목" in p1)
            check(f"{label} STR 틀 — 마스킹 표 결합", "| # |" in p1 and "#A01" in p1)
            import re as _re
            plain_mail = [m for m in _re.findall(r"[A-Za-z0-9._%+-]+@example\.com", p1) if "***" not in m]
            plain_phone = [m for m in _re.findall(r"\b\d{3}-\d{3,4}-\d{4}\b", p1)]
            check(f"{label} STR 틀 — 원문 전화·이메일 0건", not plain_mail and not plain_phone, (plain_mail[:2], plain_phone[:2]))
            await page.click("#mkTplChips button[data-tpl='p06']")
            await page.wait_for_timeout(150)
            p6 = await page.text_content("#mkPrompt")
            check(f"{label} 공문·보도 틀", "시행 공문" in p6 and "조치 목록" in p6 and "| # |" in p6)
            await page.click("#mkTplChips button[data-tpl='']")
            await page.wait_for_timeout(150)
            check(f"{label} 기본 틀 복귀", (await page.text_content("#mkPrompt")) == base_prompt)

            await page.click("#mkTplChips button[data-tpl='p03']")
            await page.wait_for_timeout(150)
            await page.click("#mkCopy")
            await page.wait_for_timeout(250)
            st = await page.text_content("#mkStatus")
            check(f"{label} 틀 프롬프트 복사", "복사" in st, st)
            net1 = await page.evaluate("performance.getEntriesByType('resource')"
                                       ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
            check(f"{label} 마스킹·틀 조립 중 fetch·XHR 0건", net0 == 0 and net1 == 0, f"{net0}/{net1}")
            check(f"{label} #masker 콘솔 오류 0", not merr, merr[:2])
            sec = await page.query_selector("#masker")
            await sec.screenshot(path=str(OUT / f"v21-{shot}-masker-tpl.png")) if sec else None
            await page.close()

            await ctx.close()
        await browser.close()
    return errors


def serve():
    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def main():
    print("=" * 62)
    print(" KoFIU 포털 v21 QA — 실무 프롬프트 빌더 12종 · #masker 직결")
    print("=" * 62)
    static_checks()
    srv = None
    base = BASE
    if base is None:
        srv, base = serve()
    asyncio.run(browser_checks(base.rstrip("/")))
    if srv:
        srv.shutdown()
    print("\n" + "=" * 62)
    if failed:
        print(f"❌ 실패 {len(failed)}건 / 통과 {passed}건")
        for f in failed:
            print("   -", f)
        return 1
    print(f"✅ 전체 통과 — {passed}검사 · 스크린샷 {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
