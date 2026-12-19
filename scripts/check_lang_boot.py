#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_lang_boot.py — 공개 HTML 면마다 첫 페인트 전 언어 확정 스크립트가 있는지 검사한다.

왜: 새 면을 하나 추가하고 `lang-boot` 을 빠뜨리면, 그 면만 해외 방문자에게 국문으로 열린다.
    점수(design-17)는 100점이어도 발행 게이트(en_switch)에서만 드러나는 결함이라 CI에서 먼저 막는다.

  python3 scripts/check_lang_boot.py          # 0이면 전 면 정상
  python3 scripts/check_lang_boot.py --list   # 면별 상태 표

검사
  ① <head> 안에 <script id="lang-boot"> 가 정확히 1개
  ② 스크립트가 <meta charset> 보다 먼저 실행된다(첫 페인트 전 확정)
  ③ 자동 판별 규칙(Asia/Seoul 또는 ko*)과 봇 가드가 들어 있다
  ④ 영문판이 없는 면은 영문 접속을 /en/ 으로 넘긴다(또는 자기 영문판이 있다)
"""
from __future__ import annotations

import argparse
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

# 공개 면에서 제외: 조각 파일·생성물
EXCLUDE = {
    "harness/en_body.html",                 # en.html 이 조각으로 부르는 본문
    "assets/qr/qr-inline.html",             # QR 인쇄용 조각
    "docs/fact-label/fact-label.embed.html",  # 다른 면에 붙이도록 만든 <section> 조각 — <head> 가 없어 스스로 언어를 정할 수 없다(붙는 면의 lang 을 따른다)
    "harness/docs-EXTENDING_FOR_YOUR_AGENCY.html",  # EXTENDING 문서에서 생성되는 오프라인 문서
}

BOT_GUARD = re.compile(r"bot\|crawl\|spider", re.I)
AUTO_RULE = re.compile(r"Asia/Seoul")


def public_pages() -> list[str]:
    out = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in {".git", "node_modules", "downloads", ".github", "tools", "work", "__pycache__"}]
        for f in files:
            if not f.endswith(".html"):
                continue
            rel = os.path.relpath(os.path.join(base, f), ROOT).replace(os.sep, "/")
            if rel in EXCLUDE:
                continue
            out.append(rel)
    return sorted(out)


def check(rel: str) -> tuple[bool, list[str]]:
    path = os.path.join(ROOT, rel)
    html = open(path, encoding="utf-8", errors="replace").read()
    notes = []
    ok = True

    boots = re.findall(r'<script id="lang-boot">(.*?)</script>', html, re.S)
    if len(boots) != 1:
        return False, [f'lang-boot {len(boots)}개']
    body = boots[0]

    # ② <head> 안에서 <body> 앞(파싱을 막고 실행 → 첫 페인트 전 확정)
    i_boot = html.find('<script id="lang-boot">')
    i_body = html.lower().find("<body")
    i_head_end = html.lower().find("</head>")
    if i_body != -1 and i_boot > i_body:
        ok = False
        notes.append("lang-boot 이 body 뒤")
    if i_head_end != -1 and i_boot > i_head_end:
        ok = False
        notes.append("lang-boot 이 head 밖")

    # 면의 성격을 먼저 정한다 — 영문판 / 자체 오버레이(홈) / 국문 전용
    compact = re.sub(r"\s+", "", body)
    is_en_page = ('setAttribute(\'lang\',\'en\')' in compact or 'setAttribute("lang","en")' in compact)
    has_overlay = "i18n.js" in html
    has_target = (("/en/" in body and "?from=" in body) or ("en.html?lang=en" in body))

    if is_en_page:
        # ④ 영문판은 ?lang=ko 로 원래 국문 면으로 돌려보내야 한다
        if "?lang=ko" not in body and "'ko'" not in body:
            ok = False
            notes.append("?lang=ko 복귀 없음")
    else:
        # ③ 국문 면은 자동 판별·봇 가드가 필요하다
        if not AUTO_RULE.search(body):
            ok = False
            notes.append("자동 판별(Asia/Seoul) 없음")
        if not BOT_GUARD.search(body):
            ok = False
            notes.append("봇 가드 없음")
        # ④ 영문 접속 처리 — 자체 오버레이(홈) 또는 영문판으로 이동
        if not (has_overlay or has_target):
            ok = False
            notes.append("영문 접속 처리 없음(/en/ 이동 또는 자체 영문 오버레이)")
    return ok, notes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--list", action="store_true", help="면별 상태 표")
    args = ap.parse_args(argv)

    pages = public_pages()
    bad = []
    for rel in pages:
        ok, notes = check(rel)
        if args.list or not ok:
            print(f"  {'✓' if ok else '✗'} {rel:34s} {' · '.join(notes)}")
        if not ok:
            bad.append(rel)
    print(f"\nlang-boot 검사 — 면 {len(pages)}개 · 실패 {len(bad)}")
    if bad:
        print("  고치기: python3 scripts/lang_boot_patch.py --write")
        print("  새 면:  scripts/lang_boot_patch.py 의 PAGES 에 경로를 추가한 뒤 --write")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
