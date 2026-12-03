#!/usr/bin/env python3
"""무전송 분석기 v10 QA — 민감도 프리셋 · 노드/기관 필터 · 레이아웃 전수 점검.

사용: python3 harness/qa_analyzer_v10.py [base_url] [out_dir]
기본 base_url=http://127.0.0.1:8899, out_dir=downloads/kofiu-v7-preview
"""
import json
import sys
import time
from pathlib import Path

import os

from playwright.sync_api import sync_playwright

CHROME = os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell")

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8899"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "downloads/kofiu-v7-preview")
OUT.mkdir(parents=True, exist_ok=True)

CHECK = """
() => {
  const de = document.documentElement;
  const overflow = de.scrollWidth - de.clientWidth;
  const small = [];
  document.querySelectorAll('body *').forEach(el => {
    if (!el.offsetParent && el.tagName !== 'BODY') return;
    const s = getComputedStyle(el);
    if (s.display === 'none' || s.visibility === 'hidden') return;
    const fs = parseFloat(s.fontSize);
    if (fs && fs < 11) {
      const t = (el.textContent || '').trim().slice(0, 30);
      if (t) small.push({tag: el.tagName, cls: el.className && el.className.toString().slice(0,40), fs, t});
    }
  });
  return {overflow, small: small.slice(0, 40), smallCount: small.length,
    docW: de.scrollWidth, viewW: de.clientWidth};
}
"""


def run(pw, width, height, tag):
    browser = pw.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
    page = browser.new_page(viewport={"width": width, "height": height},
                            device_scale_factor=1)
    errors, logs = [], []
    page.on("console", lambda m: (errors.append(m.text) if m.type == "error" else logs.append(m.text)))
    page.on("pageerror", lambda e: errors.append("PAGEERROR: " + str(e)))

    page.goto(BASE + "/harness/index.html", wait_until="networkidle")
    page.wait_for_selector("#anPresets .an-preset")
    preset_initial = page.eval_on_selector_all("#anPresets .an-preset", "els => els.map(e => e.innerText.replace(/\\n/g,' | '))")

    # ---- 샘플 6종 원클릭 분석
    page.click("#anSample")
    page.wait_for_function("document.querySelectorAll('#anAlerts tbody tr').length > 0", timeout=20000)
    time.sleep(0.6)
    base = page.evaluate("""() => {
      const st = window.KOFIU_ANALYZER.state();
      const kpi = [...document.querySelectorAll('#anKpis .an-kpi')].map(k => k.innerText.replace(/\\n/g,' '));
      const presets = [...document.querySelectorAll('#anPresets .an-preset')].map(b => b.innerText.replace(/\\n/g,' | ') + (b.classList.contains('on') ? ' [ON]' : ''));
      return {tx: st.tx.length, alerts: st.alerts.length, risk: st.risk.score, files: st.files.length,
        rows: document.querySelectorAll('#anAlerts tbody tr').length, kpi, presets,
        nodes: document.querySelectorAll('#anGraph [data-node]').length,
        banks: [...document.querySelectorAll('#anBars [data-bank]')].map(b => b.innerText.replace(/\\n/g,' '))};
    }""")
    r = {"tag": tag, "viewport": [width, height], "standard": base, "preset_initial": preset_initial}

    page.screenshot(path=str(OUT / f"analyzer-{tag}-01-standard.png"), full_page=False)
    page.locator("#analyzer").screenshot(path=str(OUT / f"analyzer-{tag}-02-section-standard.png"))

    # ---- 프리셋 전환: 정밀 → 광역 → 표준
    seq = {}
    for key in ("precise", "wide", "standard"):
        page.click(f'#anPresets [data-preset="{key}"]')
        time.sleep(0.5)
        seq[key] = page.evaluate("""() => {
          const st = window.KOFIU_ANALYZER.state();
          return {alerts: st.alerts.length, risk: st.risk.score,
            rows: document.querySelectorAll('#anAlerts tbody tr').length,
            on: document.querySelector('#anPresets .an-preset.on')?.dataset.preset,
            kpi2: document.querySelectorAll('#anKpis .an-kpi')[1]?.innerText.replace(/\\n/g,' '),
            ruleHits: [...document.querySelectorAll('#anRuleBar .an-rcol b')].map(b=>b.innerText).join(',')};
        }""")
        if key == "wide":
            page.locator("#analyzer").screenshot(path=str(OUT / f"analyzer-{tag}-03-preset-wide.png"))
    r["presets"] = seq

    # ---- 기관 행 클릭 필터
    page.click('#anBars [data-bank]:not([disabled])')
    time.sleep(0.4)
    r["bank_click"] = page.evaluate("""() => {
      const st = window.KOFIU_ANALYZER.state();
      return {sel: st.selFilter && {k: st.selFilter.key, label: st.selFilter.label},
        rows: document.querySelectorAll('#anAlerts tbody tr').length,
        chip: document.querySelector('#anAlerts .an-selchip')?.innerText.replace(/\\n/g,' '),
        bankRows: [...document.querySelectorAll('#anAlerts tbody tr')].every(tr => tr.children.length > 1 && tr.children[3].innerText === st.selFilter.bank)};
    }""")
    page.locator("#anAlerts").screenshot(path=str(OUT / f"analyzer-{tag}-04-bank-filter.png"))
    page.click("#anAlerts .an-selchip button")
    time.sleep(0.3)
    r["bank_clear"] = page.evaluate("""() => ({sel: window.KOFIU_ANALYZER.state().selFilter,
      rows: document.querySelectorAll('#anAlerts tbody tr').length,
      chip: !!document.querySelector('#anAlerts .an-selchip')})""")

    # ---- SVG 노드 클릭 필터 (현금 인출 노드 우선)
    node_sel = page.evaluate("""() => {
      const g = document.querySelector('#anGraph [data-node].cash') || document.querySelector('#anGraph [data-node]');
      return g ? g.getAttribute('aria-label') : null;
    }""")
    if node_sel:
        page.evaluate("""() => {
          const g = document.querySelector('#anGraph [data-node].cash') || document.querySelector('#anGraph [data-node]');
          g.dispatchEvent(new MouseEvent('click', {bubbles: true}));
        }""")
        time.sleep(0.4)
        r["node_click"] = page.evaluate("""() => {
          const st = window.KOFIU_ANALYZER.state();
          return {label: st.selFilter && st.selFilter.label,
            rows: document.querySelectorAll('#anAlerts tbody tr').length,
            chip: document.querySelector('#anAlerts .an-selchip')?.innerText.replace(/\\n/g,' '),
            nodeSel: document.querySelectorAll('#anGraph .gn.sel').length,
            rules: [...document.querySelectorAll('#anAlerts tbody tr td:nth-child(3)')].map(td=>td.innerText)};
        }""")
        page.locator("#analyzer").screenshot(path=str(OUT / f"analyzer-{tag}-05-node-filter.png"))
        # 다시 눌러 해제
        page.evaluate("""() => {
          const g = document.querySelector('#anGraph [data-node].sel');
          g.dispatchEvent(new MouseEvent('click', {bubbles: true}));
        }""")
        time.sleep(0.3)
        r["node_toggle_off"] = page.evaluate("""() => ({sel: window.KOFIU_ANALYZER.state().selFilter,
          rows: document.querySelectorAll('#anAlerts tbody tr').length})""")

    # ---- 레이아웃 점검
    page.evaluate("window.scrollTo(0,0)")
    r["layout"] = page.evaluate(CHECK)
    # 섹션 단위 overflow
    r["section_overflow"] = page.evaluate("""() => {
      const out = [];
      document.querySelectorAll('#analyzer .an-cols, #analyzer .an-presets, #analyzer #anGraph, #analyzer .an-card, #anBars').forEach(el => {
        if (el.scrollWidth - el.clientWidth > 1) out.push({cls: el.className.toString().slice(0,40), sw: el.scrollWidth, cw: el.clientWidth});
      });
      return out;
    }""")

    full = page.evaluate("document.body.scrollHeight")
    page.screenshot(path=str(OUT / f"analyzer-{tag}-06-full.png"), full_page=False)
    r["page_height"] = full
    r["console_errors"] = errors
    browser.close()
    return r


with sync_playwright() as pw:
    results = [run(pw, 1920, 1080, "desktop"), run(pw, 390, 844, "mobile")]
print(json.dumps(results, ensure_ascii=False, indent=2))
