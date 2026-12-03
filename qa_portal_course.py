#!/usr/bin/env python3
"""통합 포털 3단계 체험 코스 QA — 데스크톱·모바일 레이아웃 + 체험 링크 동작."""
import json
import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8899"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "downloads/kofiu-v7-preview")
OUT.mkdir(parents=True, exist_ok=True)
CHROME = os.path.expanduser(
    "~/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell")

CHECK = """
() => {
  const de = document.documentElement;
  const small = [];
  document.querySelectorAll('body *').forEach(el => {
    if (!el.offsetParent) return;
    const s = getComputedStyle(el);
    if (s.display === 'none' || s.visibility === 'hidden') return;
    const fs = parseFloat(s.fontSize);
    if (fs && fs < 11) {
      const t = (el.textContent || '').trim().slice(0, 30);
      if (t) small.push({tag: el.tagName, cls: (el.className||'').toString().slice(0,40), fs, t});
    }
  });
  return {overflow: de.scrollWidth - de.clientWidth, docW: de.scrollWidth, viewW: de.clientWidth,
    smallCount: small.length, small: small.slice(0, 30)};
}
"""


def run(pw, width, height, tag):
    b = pw.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
    page = b.new_page(viewport={"width": width, "height": height})
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append("PAGEERROR: " + str(e)))
    page.goto(BASE + "/index.html", wait_until="networkidle")
    page.wait_for_selector("#course .cstep")
    r = {"tag": tag, "viewport": [width, height]}

    r["course"] = page.evaluate("""() => ({
      steps: [...document.querySelectorAll('.cstep')].map(s => ({
        step: s.dataset.step,
        time: s.querySelector('.ctime').innerText,
        title: s.querySelector('h3').innerText.replace(/\\n/g,' '),
        links: [...s.querySelectorAll('.cactions a')].map(a => a.getAttribute('href')),
        done: s.querySelector('.cdone').innerText})),
      nav: !!document.querySelector('nav.main a[href="#course"]'),
      geom: (() => { const el = document.querySelector('#course'); const rect = el.getBoundingClientRect();
        return {w: Math.round(rect.width)}; })()
    })""")

    page.locator("#course").scroll_into_view_if_needed()
    time.sleep(0.3)
    page.locator("#course").screenshot(path=str(OUT / f"portal-{tag}-course.png"))
    page.screenshot(path=str(OUT / f"portal-{tag}-full.png"))

    r["layout_top"] = page.evaluate(CHECK)

    # 진행 표시 토글
    page.click('.cstep[data-step="1"] .cdone')
    page.click('.cstep[data-step="2"] .cdone')
    time.sleep(0.2)
    r["progress"] = page.evaluate("""() => ({done: document.getElementById('courseDone').innerText,
      width: document.getElementById('courseFill').style.width,
      valuenow: document.getElementById('courseBar').getAttribute('aria-valuenow'),
      doneSteps: [...document.querySelectorAll('.cstep.done')].map(s=>s.dataset.step)})""")
    page.locator("#course").screenshot(path=str(OUT / f"portal-{tag}-course-progress.png"))
    page.click("#courseReset")
    time.sleep(0.2)
    r["progress_reset"] = page.evaluate("() => document.getElementById('courseDone').innerText")

    # STEP 2 링크 → 분석기 자동 분석
    href = page.evaluate("document.querySelector('.cstep[data-step=\"2\"] .clink.primary').getAttribute('href')")
    page.goto(BASE + "/" + href.lstrip("./"), wait_until="networkidle")
    try:
        page.wait_for_function("document.querySelectorAll('#anAlerts tbody tr').length > 3", timeout=20000)
        auto = page.evaluate("""() => ({alerts: document.querySelectorAll('#anAlerts tbody tr').length,
           kpi: document.querySelector('#anKpis .an-kpi b')?.innerText, hash: location.hash})""")
    except Exception as e:
        auto = {"error": str(e)[:200], "hash": page.evaluate("location.hash")}
    r["step2_auto"] = auto
    page.screenshot(path=str(OUT / f"portal-{tag}-step2-open.png"))

    r["console_errors"] = errors
    b.close()
    return r


with sync_playwright() as pw:
    print(json.dumps([run(pw, 1920, 1080, "desktop"), run(pw, 390, 844, "mobile")],
                     ensure_ascii=False, indent=2))
