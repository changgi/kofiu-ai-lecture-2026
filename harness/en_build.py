#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build harness/en.html — the English edition of this page.

The Korean page keeps all of its interactive demos; this English edition is a static
companion that reuses the same stylesheet so both look like one product. The body copy
lives in en_body.html and the CSS is copied from index.html at build time, so the two
pages cannot drift apart in type, colour or spacing.

usage:  python3 en_build.py            (writes en.html next to this file)
"""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
KO = (HERE / 'index.html').read_text(encoding='utf-8')
BODY = (HERE / 'en_body.html').read_text(encoding='utf-8')

styles = re.findall(r'<style[^>]*>(.*?)</style>', KO, re.S)
css = '\n'.join(styles)

EXTRA = """
/* KO | EN pill — same control as the rest of the suite */
.ls{--ls-line:rgba(255,255,255,.30);--ls-hover:rgba(255,255,255,.12);--ls-on:rgba(255,255,255,.18);
  --ls-ink:#f5f7fa;color:var(--ls-ink);display:inline-flex;align-items:center;padding:2px;
  border:1px solid var(--ls-line);border-radius:999px;position:fixed;left:12px;
  bottom:calc(12px + env(safe-area-inset-bottom));z-index:2147483000;background:rgba(10,16,28,.86);
  -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);box-shadow:0 6px 22px rgba(0,0,0,.35);
  font:800 12px/1 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;letter-spacing:.04em;
  box-sizing:border-box}
.ls a{display:inline-flex;align-items:center;justify-content:center;min-width:44px;min-height:44px;
  padding:0 10px;border-radius:999px;color:var(--ls-ink);text-decoration:none}
.ls a:hover{background:var(--ls-hover)}
.ls a:focus-visible{outline:2px solid currentColor;outline-offset:2px}
.ls a[aria-current="true"]{background:var(--ls-on);text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:2px}
.ls-sep{width:1px;height:14px;background:var(--ls-line)}
.ls .ls-d{display:contents}
.ls .ls-m{display:none}
@media (max-width:640px){.ls .ls-d{display:none}.ls .ls-m{display:inline-flex}}
@media print{.ls{display:none}}

/* English copy runs longer than Korean: keep the cards fluid at 390px */
html,body{overflow-x:clip}
.crit-grid{grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr))}
.crit-card,.crit-card>*{min-width:0}
.crit-card header{flex-wrap:wrap;row-gap:4px}
.crit-card header i{white-space:normal;min-width:0}
.crit-card ul{min-width:0;overflow-wrap:anywhere}
.crit-card p,.crit-card li{overflow-wrap:anywhere}

details>summary{list-style:none}
details>summary::-webkit-details-marker{display:none}
details>summary::before{content:"▸ ";color:var(--gold)}
details[open]>summary::before{content:"▾ "}
"""

HEAD = """<!DOCTYPE html>
<html lang="en" data-lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<link rel="icon" type="image/png" sizes="180x180" href="../apple-touch-icon.png">
<link rel="apple-touch-icon" sizes="180x180" href="../apple-touch-icon.png">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#070B14">
<title>FIU practice harness — an AI workbench for the Financial Intelligence Unit</title>
<meta name="description" content="An AML harness for the Financial Intelligence Unit: merge six institutions' spreadsheets, detect R1–R13, cite seven statutes and draft the official letter, with zero bytes leaving the PC.">
<link rel="canonical" href="https://kofiu.archives.ai.kr/harness/en.html">
<meta property="og:type" content="website">
<meta property="og:url" content="https://kofiu.archives.ai.kr/harness/en.html">
<meta property="og:image" content="https://kofiu.archives.ai.kr/assets/og/og-1200x630.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="FIU practice harness — 2026 Financial Intelligence Unit training">
<meta property="og:title" content="FIU practice harness — Excel overtime is over">
<meta property="og:description" content="Four agents, five skills, 13 rules and 7 statutes. Six institutions' files in 0.31 seconds, with zero bytes sent.">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="FIU practice harness — Excel overtime is over">
<meta name="twitter:description" content="Four agents, five skills, 13 rules and 7 statutes. Six institutions' files in 0.31 seconds, with zero bytes sent.">
<meta name="twitter:image" content="https://kofiu.archives.ai.kr/assets/og/og-1200x630.png">
<link rel="alternate" hreflang="ko" href="https://kofiu.archives.ai.kr/harness/">
<link rel="alternate" hreflang="en" href="https://kofiu.archives.ai.kr/harness/en.html">
<link rel="stylesheet" href="../assets/fonts/fonts.css">
<link rel="stylesheet" href="guard.css">
<style>
__CSS__
__EXTRA__
</style>
<script>
/* remember the reader's choice; the Korean page reads the same key */
document.addEventListener('click', function (ev) {
  var a = ev.target.closest ? ev.target.closest('[data-set-lang]') : null;
  if (a) { try { localStorage.setItem('pickle-lang', a.getAttribute('data-set-lang')); } catch (e) {} }
});
</script>
<script src="https://changgi.archives.ai.kr/hub/hub-nav.js" data-group="g2" defer></script>
</head>
<body>
__BODY__
</body>
</html>
"""

html = (HEAD.replace('__CSS__', css).replace('__EXTRA__', EXTRA).replace('__BODY__', BODY))
(HERE / 'en.html').write_text(html, encoding='utf-8')
print('en.html written:', len(html), 'bytes ·', len(styles), 'style blocks')
