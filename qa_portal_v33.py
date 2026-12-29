#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KoFIU 포털 v33 QA — 📘 실무 프롬프트 워크북 & Q&A 모범답안집(.doc).

    python3 qa_portal_v33.py                          # 로컬 라우트(kofiu.local)로 자체 점검
    python3 qa_portal_v33.py --base https://kofiu.archives.ai.kr --out downloads/kofiu-v33

점검
  1. 정적 — 절·배선·데이터(12종 표시·부서 6·난이도 3·주의 6·체크 8·Q&A 6)·WordML 조판·외부 전송 코드 0건
  2. 화면(1920) — 12장 카드·필터 칩·개수 표시·Q&A 21문항 표기
  3. 필터 — 부서 6종·난이도 3종 개수 실측, 조합(조사·검사 + 심화 = 1종), 전체 복귀
  4. 복사 — 카드 [전문 복사] = 빌더가 조립한 프롬프트와 같은 글자
  5. 워크북 .doc — BOM·XML 파싱·WordML 요소 순서·A4·프롬프트 12종 전문·Q&A 21문항·망분리 6·체크 8
  6. 필터 반영 — 입문만 골랐을 때 문서도 4종(프롬프트는 줄고 Q&A는 그대로 21문항)
  7. 한글용 .doc — BOM·HTML·A4 @page·같은 값
  8. 인쇄 미리보기 — 팝업에 같은 조판이 뜨고 A4로 인쇄 가능
  9. 무전송 — 조작·발급 동안 외부 요청 0건
 10. 모바일(390) — 가로 넘침 0·칩·버튼 44px·1열 카드·콘솔 오류 0
 11. 노트북 폭 — 1024~1600px 가로 넘침 0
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
OUT = Path(os.environ.get("WORKSPACE", ROOT.parents[1])) / "downloads" / "kofiu-v33"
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
    print("\n[1] 정적 — 절·배선·데이터·WordML 조판")
    page = (ROOT / "prompts" / "index.html").read_text(encoding="utf-8")
    data = (ROOT / "assets" / "workbook-data.js").read_text(encoding="utf-8")
    js = (ROOT / "assets" / "workbook.js").read_text(encoding="utf-8")
    prompts = (ROOT / "assets" / "prompts-data.js").read_text(encoding="utf-8")
    qa15 = (ROOT / "presenter" / "qa-data.js").read_text(encoding="utf-8")
    portal = (ROOT / "index.html").read_text(encoding="utf-8")

    ids = ("workbook", "wbDept", "wbLevel", "wbList", "wbCount", "wbDoc", "wbHwp", "wbPrint",
           "wbMsg", "wbScope", "wbAuthor", "wbDeptName", "wbQaN")
    check("절·요소 id 13종", all(f'id="{i}"' in page for i in ids),
          [i for i in ids if f'id="{i}"' not in page])
    check("절 순서 — 빌더 → 한눈에 → 워크북 → 복사 전 확인",
          page.index('id="builder"') < page.index('id="all"') < page.index('id="workbook"') < page.index('id="check"'))
    check("스크립트 순서 — prompts-data → qa-data → workbook-data → workbook",
          page.index('src="../assets/prompts-data.js') < page.index('src="../presenter/qa-data.js')
          < page.index('src="../assets/workbook-data.js') < page.index('src="../assets/workbook.js'))
    check("페이지에 fetch/XHR 없음", not re.search(r"fetch\(|XMLHttpRequest|axios|\.ajax\(", page + js))
    check("히어로에서 워크북으로 가는 링크", re.search(r'href="#workbook"', page) is not None)
    check("포털 자료실에 워크북 행", 'href="prompts/#workbook"' in portal and "프롬프트 워크북" in portal)

    check("데이터 — 12종 표시 항목", len(re.findall(r"^\s{4}p\d\d:\s*\{", data, re.M)) == 12,
          len(re.findall(r"^\s{4}p\d\d:\s*\{", data, re.M)))
    check("데이터 — 부서 7(전체+6)·난이도 4(전체+3)",
          all(f'k: "{k}"' in data for k in ("review", "invest", "law", "plan", "data", "archive"))
          and all(f'k: "{k}"' in data for k in ("intro", "work", "deep")))
    check("데이터 — 등급 3·망분리 6·체크리스트 8·Q&A 6",
          data.count('k: "G') == 3 and len(re.findall(r"^\s{4}\{\n\s{6}h: ", data, re.M)) == 6
          and len(re.findall(r"\{ no: \d, item:", data)) == 8
          and len(re.findall(r'no: "A\d"', data)) == 6,
          (data.count('k: "G'), len(re.findall(r"\{ no: \d, item:", data)), len(re.findall(r'no: "A\d"', data))))
    check("데이터가 가리키는 프롬프트가 실제 12종",
          sorted(re.findall(r"^\s{4}(p\d\d):\s*\{", data, re.M)) == sorted(set(re.findall(r'id: "(p\d\d)"', prompts))))
    check("워크북 — 부서·난이도 필터가 두 축을 모두 봄",
          "m.depts.indexOf(dept)" in data and "m.level !== level" in data)
    check("현장 Q&A 15선 파일 연결", "KOFIU_QA15" in qa15 and "window.KOFIU_QA15" in qa15)

    check("WordML — 선언·mso-application·A4 판형",
          'w:wordDocument xmlns:w="http://schemas.microsoft.com/office/word/2003/wordml"' in js
          and 'progid="Word.Document"' in js and "w:w='11906' w:h='16838'" in js)
    check(".doc — UTF-8 BOM 을 붙여 저장", '"\\ufeff" + wmlDoc' in js)
    check(".doc — MIME application/msword", 'application/msword;charset=utf-8' in js)
    check("문서 — 프롬프트 전문·Q&A·망분리·체크리스트 4부", js.count("body.push(head(") >= 4)
    check("문서 — 페이지 나눔 방지(keepNext)", "w:keepNext" in js)

    # 검색 인덱스
    ok = os.system(f'cd "{ROOT}" && python3 tools/build_search_index.py --check >/dev/null 2>&1') == 0  # nextsast:ignore KR-GOV-KISA-1-05-CMD-001 — QA 스크립트가 저장소 내부 도구(상수 명령)를 os.system으로 실행해 --check 통과 확인 — 외부 입력 없음
    check("검색 인덱스 --check 통과", ok)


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
        await route.fulfill(status=200, body=path.read_bytes(), headers={"Content-Type": ctype})

    await ctx.route("**/*", handler)


async def new_page(browser, base, w, h):
    ctx = await browser.new_context(viewport={"width": w, "height": h}, accept_downloads=True,
                                    locale="ko-KR", has_touch=(w < 600),
                                    permissions=["clipboard-read", "clipboard-write"])
    if base == LOCAL_HOST:
        await install_static_route(ctx)
    page = await ctx.new_page()
    errs, reqs = [], []
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    page.on("console", lambda m: errs.append(f"console: {m.text}") if m.type == "error" else None)
    page.on("request", lambda r: reqs.append(r.url))
    return ctx, page, errs, reqs


def serve_local():
    """127.0.0.1 실제 서버 — 클립보드·다운로드가 보안 컨텍스트에서 동작한다"""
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
        if (clipped) return;                       /* 가로 스크롤 컨테이너 안쪽은 문서 넘침이 아니다 */
        if (r.right > de.clientWidth + 2) off.push((el.className || el.tagName) + ' ' + Math.round(r.right));
      });
      return {doc: de.scrollWidth, win: de.clientWidth, over: off.slice(0, 4)};
    }""")


async def card_count(page):
    return await page.eval_on_selector_all("#wbList .wbcard", "els => els.length")


# ── 2·3. 화면·필터 ─────────────────────────────────────────────────────────
async def screen_checks(browser, base):
    print("\n[2] 화면(1920) — 12장 카드·필터 칩·개수 표시")
    ctx, page, errs, reqs = await new_page(browser, base, 1920, 1080)
    await page.goto(base + "/prompts/", wait_until="load")
    await page.wait_for_timeout(700)
    check("카드 12장", await card_count(page) == 12)
    check("부서 칩 7개(전체+6)", await page.eval_on_selector_all("#wbDept button", "e => e.length") == 7)
    check("난이도 칩 4개(전체+3)", await page.eval_on_selector_all("#wbLevel button", "e => e.length") == 4)
    cnt = (await page.locator("#wbCount").inner_text()).strip()
    check("개수 표시 — 「12종 표시 · 12종 전체」", cnt == "12종 표시 · 12종 전체", cnt)
    check("Q&A 문항 수 표기 21", (await page.locator("#wbQaN").inner_text()).strip() == "21")
    scope = await page.locator("#wbScope").inner_text()
    check("범위 안내 — 보이는 종수가 들어간다", "보이는 12종" in scope and "21문항" in scope, scope[:60])
    titles = await page.eval_on_selector_all("#wbList .wbcard h3", "e => e.map(x => x.textContent.trim())")
    check("카드 제목 12개 모두 채워짐", len(set(titles)) == 12 and all(titles), titles[:3])
    first = page.locator('#wbList .wbcard[data-id="p01"]')
    txt = await first.inner_text()
    check("카드 — 목적·넣는 것·나오는 것·등급·쓰는 법",
          all(k in txt for k in ("넣는 것", "나오는 것", "데이터 등급", "쓰는 법", "마스킹된 거래표")), txt[:80])
    check("카드마다 [전문 복사]·[빌더에서 변수 바꾸기]",
          await page.eval_on_selector_all('#wbList button[data-copy]', "e => e.length") == 12
          and await page.eval_on_selector_all('#wbList a[data-open]', "e => e.length") == 12)
    btn_counts = [await page.locator(f"#{i}").count() for i in ("wbDoc", "wbHwp", "wbPrint")]
    check("다운로드 버튼 3종", btn_counts == [1, 1, 1], btn_counts)
    check("버튼 라벨에 현재 종수", "12종" in (await page.locator("#wbDoc").inner_text())
          and "12종" in (await page.locator("#wbHwp").inner_text()))
    ov = await body_overflow(page)
    check("1920 가로 넘침 0", ov["doc"] <= ov["win"] + 1 and not ov["over"], ov)
    check("1920 콘솔 오류 0", not errs, errs[:3])

    print("\n[3] 필터 — 부서 6종·난이도 3종·조합")
    for k, n in (("review", 5), ("invest", 4), ("law", 3), ("plan", 3), ("data", 4), ("archive", 3)):
        await page.click(f'#wbDept button[data-dept="{k}"]')
        await page.wait_for_timeout(130)
        c = await card_count(page)
        check(f"부서 {k} → {n}종", c == n, c)
    await page.click('#wbDept button[data-dept="all"]')
    for k, n in (("intro", 4), ("work", 6), ("deep", 2)):
        await page.click(f'#wbLevel button[data-level="{k}"]')
        await page.wait_for_timeout(130)
        c = await card_count(page)
        check(f"난이도 {k} → {n}종", c == n, c)
    await page.click('#wbLevel button[data-level="all"]')
    await page.click('#wbDept button[data-dept="invest"]')
    await page.click('#wbLevel button[data-level="deep"]')
    await page.wait_for_timeout(150)
    c = await card_count(page)
    ids = await page.eval_on_selector_all("#wbList .wbcard", "e => e.map(x => x.dataset.id)")
    check("조사·검사 + 심화 → 1종(p08)", c == 1 and ids == ["p08"], ids)
    check("조합 개수 표시", "1종 표시" in (await page.locator("#wbCount").inner_text()))
    check("버튼 라벨도 1종으로", "1종" in (await page.locator("#wbDoc").inner_text()))
    await page.click('#wbDept button[data-dept="all"]')
    await page.click('#wbLevel button[data-level="all"]')
    await page.wait_for_timeout(150)
    check("전체 복귀 12종", await card_count(page) == 12)
    check("필터 조작 중 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()


# ── 4. 복사 ───────────────────────────────────────────────────────────────
async def copy_checks(browser, base):
    print("\n[4] 복사 — 카드 [전문 복사]")
    srv = None
    if base == LOCAL_HOST:
        srv, base = serve_local()          # 클립보드 API는 보안 컨텍스트(localhost)에서만 열린다
    ctx, page, errs, reqs = await new_page(browser, base, 1920, 1080)
    await page.goto(base + "/prompts/#workbook", wait_until="load")
    await page.wait_for_timeout(600)
    await page.click('#wbList button[data-copy="p01"]')
    await page.wait_for_timeout(300)
    clip = await page.evaluate("() => navigator.clipboard.readText()")
    built = await page.evaluate("() => window.KOFIU_PROMPTS.build('p01', window.KOFIU_PROMPTS.defaults(window.KOFIU_PROMPTS.byId('p01')), '', '보고서')")
    check("복사한 글자 = 빌더 조립본", clip.strip() == built.strip(), f"{len(clip)} vs {len(built)}")
    check("프롬프트가 300자 이상·시행령 제7조 포함", len(clip) > 300 and "시행령 제7조의 6개 항목" in clip)
    msg = await page.locator("#wbMsg").inner_text()
    check("복사 안내 문구", "Ctrl+V" in msg and "[자료]" in msg, msg[:60])
    check("복사 버튼 표시 전환", "복사됨" in (await page.locator('#wbList button[data-copy="p01"]').inner_text()))
    await page.click('#wbList button[data-copy="p12"]')
    await page.wait_for_timeout(250)
    clip2 = await page.evaluate("() => navigator.clipboard.readText()")
    check("다른 카드도 그 카드 프롬프트를 복사", clip2 != clip and "반출 가능" in clip2)
    check("복사 중 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()
    if srv:
        srv.shutdown()


# ── 5·6·7. 문서 ───────────────────────────────────────────────────────────
def wordml_order(text: str):
    bad = []
    for blk in re.findall(r"<w:pPr>(.*?)</w:pPr>", text, re.S):
        pos = [blk.find(k) for k in ("<w:keepNext", "<w:pBdr", "<w:spacing", "<w:ind", "<w:jc")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("pPr")
            break
    for blk in re.findall(r"<w:rPr>(.*?)</w:rPr>", text, re.S):
        pos = [blk.find(k) for k in ("<w:rFonts", "<w:b/>", "<w:i/>", "<w:color", "<w:sz ")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("rPr:" + blk[:60])
            break
    for blk in re.findall(r"<w:tcPr>(.*?)</w:tcPr>", text, re.S):
        pos = [blk.find(k) for k in ("<w:tcW", "<w:gridSpan", "<w:shd", "<w:vAlign")]
        pos = [x for x in pos if x >= 0]
        if pos != sorted(pos):
            bad.append("tcPr")
            break
    ok = not bad and len(re.findall(r"<w:pPr>", text)) > 100 and len(re.findall(r"<w:tcPr>", text)) > 60
    return ok, bad


def doc_info(raw: bytes) -> dict:
    info = {"bom": raw.startswith(b"\xef\xbb\xbf")}
    text = raw.decode("utf-8-sig")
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


PROMPT_TITLES = [
    "STR 심사요지서 초안", "자금흐름 요약", "타 기관 거래내역 비교", "법령 조문 발췌", "제재공시",
    "공문·회의록 요약", "열 매핑 점검", "규칙 검증 결과 리뷰", "수치 검산", "고문서 탈초", "기록물 기술", "비식별화 감수",
]


async def doc_checks(browser, base):
    print("\n[5] 워크북 .doc — BOM·A4·프롬프트 12종 전문·Q&A 21문항·망분리")
    ctx, page, errs, reqs = await new_page(browser, base, 1920, 1080)
    await page.goto(base + "/prompts/#workbook", wait_until="load")
    await page.wait_for_timeout(700)
    await page.fill("#wbAuthor", "김하나")
    await page.fill("#wbDeptName", "심사분석실 심사1팀")
    reqs.clear()
    async with page.expect_download(timeout=25000) as dl:
        await page.click("#wbDoc")
    f = await dl.value
    raw = Path(await f.path()).read_bytes()
    name = f.suggested_filename
    (OUT / name).write_bytes(raw)
    info = doc_info(raw)
    t = info["text"]
    check(".doc 파일명 — 워크북·성명·날짜", name.startswith("KoFIU_실무프롬프트_워크북Q&A_김하나_")
          and name.endswith(".doc"), name)
    check(".doc — UTF-8 BOM", info["bom"])
    check(".doc — XML 선언 · mso-application", info["xml_decl"] and info["mso"])
    check(".doc — WordprocessingML 본문 · A4 판형", info["wordml"] and info["a4"], info.get("err"))
    check(".doc — XML 파싱 성공(well-formed)", info.get("parse"), info.get("err"))
    check(".doc — 이중 인코딩 없음(&lt;w: 0건)", "&lt;w:" not in t and "&amp;lt;" not in t)
    check(".doc — 문단 700+ · 표 25개 이상", info.get("paras", 0) >= 700 and info.get("tables", 0) >= 25,
          (info.get("paras"), info.get("tables")))
    order_ok, order_bad = wordml_order(t)
    check(".doc — WordML 요소 순서(pPr·rPr·tcPr)", order_ok, order_bad)

    check(".doc 표지 — 제목·부제", "KoFIU 생성형 AI 실무 프롬프트 워크북" in t and "Q&amp;A 모범답안집" in t)
    check(".doc 표지 — 행사·일시", "2026-12-21 (월) 14:00–16:00" in t and "온나라 PC영상회의" in t)
    check(".doc 표지 — 문서번호 KF-AI-WB", re.search(r"KF-AI-WB-\d{8}-\d+", t) is not None)
    check(".doc 표지 — 작성자·부서 반영", "김하나" in t and "심사분석실 심사1팀" in t)
    check(".doc 표지 — 12종·Q&A 21문항 구성", "12종 (입문 4 · 실무 6 · 심화 2)" in t and "21문항" in t)

    missing = [x for x in PROMPT_TITLES if x not in t]
    check(".doc — 프롬프트 12종 제목 모두", not missing, missing)
    check(".doc — 프롬프트 전문 12편(‘당신은’ 12회)", t.count("당신은") == 12, t.count("당신은"))
    check(".doc — STR 6항목 문구", "시행령 제7조의 6개 항목" in t)
    check(".doc — 표 머리글 고정 문구", t.count("표 머리글 — 이 순서를 고정") >= 6, t.count("표 머리글 — 이 순서를 고정"))
    check(".doc — [자료] 자리 안내", "자료를 아직 붙이지 않았습니다" in t)
    check(".doc — 쓰는 법·주의 24줄(12×2)", t.count("쓰는 법  ") >= 12 and t.count("주의  ") >= 12,
          (t.count("쓰는 법  "), t.count("주의  ")))

    check(".doc — 망분리 주의사항 6", "망분리 주의사항 6" in t and t.count("망분리 주의") >= 1)
    check(".doc — 등급 3갈래(G1·G2·G3)", all(k in t for k in ("G1", "G2", "G3", "공개·일반", "사내 비공개", "개인정보·망분리")))
    check(".doc — 매핑표 금지 문구", "매핑표는 절대 함께 넣지 않습니다" in t)
    check(".doc — 0바이트·외부 전송 0B", "외부 전송 0B" in t)

    check(".doc — Q&A 21문항 제목", "예상 Q&amp;A 모범답안 21문항" in t)
    check(".doc — Q1~Q21 번호 21개", len(re.findall(r">Q\d+\. ", t)) == 21, len(re.findall(r">Q\d+\. ", t)))
    check(".doc — 15초·60초 답변 축", t.count(">15초  <") == 21 and t.count(">60초  <") == 21,
          (t.count(">15초  <"), t.count(">60초  <")))
    check(".doc — A묶음 6문항(프롬프트 사용)", all(q in t for q in
          ("프롬프트가 길어서 일부가 잘리거나 무시됩니다", "같은 프롬프트인데 답이 매번 다릅니다",
           "엑셀 표를 붙였더니", "AI가 조문·수치를 틀리게", "우리 부서 업무는 12종에 없습니다", "한글(.hwp) 문서로")))
    check(".doc — B묶음 현장 15선 첫·마지막", "망분리 PC인데 인터넷이 없습니다" in t and "직원들이 쓰려면 교육이 얼마나 필요합니까" in t)
    check(".doc — 근거 3줄 표기 21회", t.count(">근거  ") == 21, t.count(">근거  "))

    check(".doc — 체크리스트 8항목 표", "붙이기 전 체크리스트 8항목" in t and t.count(">□<") == 8, t.count(">□<"))
    check(".doc — 부록 출처·면책", "부록 — 출처·재현·면책" in t and "최종 판단과 보고 책임은 담당자·보고책임자" in t)
    check("발급 안내 문구", "워크북을 내려받았습니다" in await page.locator("#wbMsg").inner_text())
    ext = [u for u in reqs if not u.startswith(base) and not u.startswith(LOCAL_HOST)]
    check("발급 동안 외부 요청 0건", not ext, ext[:3])
    check("발급 중 콘솔 오류 0", not errs, errs[:3])

    # ── 6. 필터 반영 ──
    print("\n[6] 필터 반영 — 입문만 고르면 문서도 4종")
    await page.click('#wbLevel button[data-level="intro"]')
    await page.wait_for_timeout(200)
    async with page.expect_download(timeout=25000) as dl2:
        await page.click("#wbDoc")
    f2 = await dl2.value
    raw2 = Path(await f2.path()).read_bytes()
    (OUT / f2.suggested_filename).write_bytes(raw2)
    i2 = doc_info(raw2)
    t2 = i2["text"]
    check("문서 — 4종으로 줄어듦", "4종 (입문 4 · 실무 0 · 심화 0)" in t2, [x for x in PROMPT_TITLES if x in t2][:5])
    check("문서 — 입문 4편만 실림(‘당신은’ 4회)", t2.count("당신은") == 4, t2.count("당신은"))
    check("문서 — 줄어든 만큼 표도 줄어듦", i2["tables"] < info["tables"], (i2["tables"], info["tables"]))
    check("문서 — Q&A는 그대로 21문항", len(re.findall(r">Q\d+\. ", t2)) == 21)
    check("문서 — 파일명에 종수 없이 같은 규칙", f2.suggested_filename.endswith(".doc")
          and f2.suggested_filename.startswith("KoFIU_실무프롬프트_워크북Q&A"))
    await ctx.close()


# ── 7. 한글용 .doc ────────────────────────────────────────────────────────
async def hwp_checks(browser, base):
    print("\n[7] 한글용 .doc — BOM·HTML·A4 @page·같은 값")
    ctx, page, errs, reqs = await new_page(browser, base, 1920, 1080)
    await page.goto(base + "/prompts/#workbook", wait_until="load")
    await page.wait_for_timeout(600)
    await page.fill("#wbAuthor", "김하나")
    await page.fill("#wbDeptName", "심사분석실 심사1팀")
    async with page.expect_download(timeout=25000) as dl:
        await page.click("#wbHwp")
    f = await dl.value
    raw = Path(await f.path()).read_bytes()
    (OUT / f.suggested_filename).write_bytes(raw)
    h = raw.decode("utf-8-sig")
    check("한글용 — 파일명 _한글용.doc", f.suggested_filename.endswith("_한글용.doc"), f.suggested_filename)
    check("한글용 — UTF-8 BOM · DOCTYPE", raw.startswith(b"\xef\xbb\xbf") and "<!DOCTYPE html>" in h)
    check("한글용 — A4 @page", "@page{size:A4" in h)
    check("한글용 — 제목·부제", "KoFIU 생성형 AI 실무 프롬프트 워크북" in h and "Q&amp;A 모범답안집" in h)
    check("한글용 — 프롬프트 12편", h.count("<pre>") == 12, h.count("<pre>"))
    check("한글용 — Q&A 21문항", len(re.findall(r'class="q">Q\d+\. ', h)) == 21)
    check("한글용 — 작성자·부서", "김하나" in h and "심사분석실 심사1팀" in h)
    check("한글용 — 망분리·체크리스트", "망분리 주의사항 6" in h and h.count("<td class='chk'>□</td>") == 8)
    check("한글용 — 표 17개(표지·안내·등급·한눈에·12편·체크)", h.count("<table>") == 17, h.count("<table>"))
    check("한글용 — 콘솔 오류 0", not errs, errs[:3])

    print("\n[8] 인쇄 미리보기 — 팝업 · A4 PDF")
    async with ctx.expect_page() as pi:
        await page.click("#wbPrint")
    pop = await pi.value
    await pop.wait_for_timeout(900)
    title = await pop.title()
    body = await pop.evaluate("() => document.body.innerText")
    check("팝업 — 제목", "워크북" in title, title)
    check("팝업 — 본문에 프롬프트·Q&A", "프롬프트 전문" in body and "예상 Q&A 모범답안 21문항" in body, body[:60])
    await pop.pdf(path=str(OUT / "워크북_A4.pdf"), format="A4", print_background=True)
    pdf = (OUT / "워크북_A4.pdf").read_bytes()
    pages = pdf.count(b"/Type /Page") - pdf.count(b"/Type /Pages")
    check("A4 PDF — 10쪽 이상 · 40쪽 이하", 10 <= pages <= 40, pages)
    await pop.close()
    await ctx.close()


# ── 9·10·11. 무전송·모바일·노트북 ─────────────────────────────────────────
async def mobile_checks(browser, base):
    print("\n[10] 모바일(390×844) — 넘침 0 · 44px · 1열")
    ctx, page, errs, reqs = await new_page(browser, base, 390, 844)
    await page.goto(base + "/prompts/", wait_until="load")
    await page.wait_for_timeout(800)
    await page.locator("#workbook").scroll_into_view_if_needed()
    await page.wait_for_timeout(300)
    ov = await body_overflow(page)
    check("390 가로 넘침 0", ov["doc"] <= ov["win"] + 1 and not ov["over"], ov)
    cols = await page.evaluate("""() => {
      const b = document.querySelectorAll('#wbList .wbcard');
      if (b.length < 2) return {cols: 0};
      const y0 = Math.round(b[0].getBoundingClientRect().top);
      const y1 = Math.round(b[1].getBoundingClientRect().top);
      return {cols: y0 === y1 ? 2 : 1};
    }""")
    check("390 카드 1열", cols["cols"] == 1, cols)
    small = await page.evaluate("""() => {
      const bad = [];
      document.querySelectorAll('#workbook button, #workbook a[href], #workbook input').forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.width < 1 || r.height < 1) return;
        if (r.width < 44 || r.height < 44) bad.push([Math.round(r.width), Math.round(r.height), (el.textContent||el.value||'').trim().slice(0,12)]);
      });
      return bad.slice(0, 5);
    }""")
    check("390 — 필터·복사·발급 버튼 모두 44px 이상", not small, small)
    txt = await page.evaluate("""() => {
      const bad = [];
      document.querySelectorAll('#workbook *').forEach(el => {
        const r = el.getBoundingClientRect();
        if (!(el.textContent || '').trim()) return;
        if (el.children.length && !Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim())) return;
        const st = getComputedStyle(el);
        if (st.display === 'none' || st.visibility === 'hidden' || r.width === 0) return;
        if (parseFloat(st.fontSize) < 11) bad.push(Math.round(parseFloat(st.fontSize)*10)/10 + 'px ' + el.className);
      });
      return bad.slice(0, 5);
    }""")
    check("390 — 11px 미만 글자 0", not txt, txt)
    await page.mouse.wheel(0, 0)
    async with page.expect_download(timeout=25000) as dl:
        await page.click("#wbDoc")
    f = await dl.value
    raw = Path(await f.path()).read_bytes()
    check("390 — .doc 발급도 동작(BOM)", raw.startswith(b"\xef\xbb\xbf"), len(raw))
    check("390 콘솔 오류 0", not errs, errs[:3])
    await ctx.close()


async def laptop_checks(browser, base):
    print("\n[11] 노트북 폭 — 1024~1600px 가로 넘침 0")
    for w in (1600, 1440, 1280, 1024):
        ctx, page, errs, reqs = await new_page(browser, base, w, 900)
        await page.goto(base + "/prompts/", wait_until="load")
        await page.wait_for_timeout(450)
        ov = await body_overflow(page)
        check(f"{w} 가로 넘침 0", ov["doc"] <= ov["win"] + 1 and not ov["over"], ov)
        check(f"{w} 콘솔 오류 0", not errs, errs[:3])
        await ctx.close()


async def noexternal_checks(browser, base):
    print("\n[9] 무전송 — 조작·필터·복사 동안 외부 요청 0건")
    ctx, page, errs, reqs = await new_page(browser, base, 1920, 1080)
    await page.goto(base + "/prompts/#workbook", wait_until="load")
    await page.wait_for_timeout(700)
    reqs.clear()
    await page.click('#wbDept button[data-dept="archive"]')
    await page.wait_for_timeout(150)
    await page.click('#wbLevel button[data-level="deep"]')
    await page.wait_for_timeout(150)
    await page.click('#wbList button[data-copy]')
    await page.wait_for_timeout(300)
    ext = [u for u in reqs if not u.startswith(base) and not u.startswith(LOCAL_HOST)]
    check("필터·복사 중 외부 요청 0건", not ext, ext[:3])
    fetch_n = await page.evaluate("() => performance.getEntriesByType('resource')"
                                  ".filter(e => e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest').length")
    check("fetch·XHR 리소스 0건", fetch_n == 0, fetch_n)
    await ctx.close()


def main():
    print("=" * 74)
    print(" KoFIU 포털 v33 QA — 📘 실무 프롬프트 워크북 & Q&A 모범답안집(.doc)")
    print("=" * 74)
    prep_browser_libs()
    OUT.mkdir(parents=True, exist_ok=True)
    static_checks()
    from playwright.async_api import async_playwright
    base = (BASE or LOCAL_HOST).rstrip("/")

    async def run():
        async with async_playwright() as pw:
            browser = await pw.chromium.launch()
            await screen_checks(browser, base)
            await copy_checks(browser, base)
            await doc_checks(browser, base)
            await hwp_checks(browser, base)
            await noexternal_checks(browser, base)
            await laptop_checks(browser, base)
            await mobile_checks(browser, base)
            await browser.close()

    asyncio.run(run())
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
