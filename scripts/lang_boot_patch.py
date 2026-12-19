#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lang_boot_patch.py — koFIU 포털 전 면에 `<head>` 인라인 언어 확정 스크립트를 심는다.

왜 필요한가
  한국어 본문이 먼저 그려지고 나서 영문으로 바뀌면 해외 방문자는 한 프레임 동안
  읽을 수 없는 화면을 본다. 그래서 **첫 페인트 전에** 언어를 확정한다.

모드
  stay        그 면이 이미 KO/EN 두 벌을 가진 경우 — 언어 속성만 확정한다(홈).
  redirect    한국어 전용 면 — 영문 접속이면 지정한 영문판으로 헤드에서 즉시 넘긴다.
  en          영문판 면 — 항상 영문, `?lang=ko` 면 지정한 한국어 면으로 돌려보낸다.

규칙(외부 요청 0건 — Intl·localStorage 만 쓴다)
  ① 주소 `?lang=ko|en`
  ② 저장값 `pickle-lang`(포털 공통) → `ls-lang:<경로 첫 칸>`
  ③ 자동: Asia/Seoul 이거나 브라우저 언어 ko* → 한국어, 그 외 → 영어
  검색·미리보기 봇은 항상 한국어(색인·공유 카드가 국문으로 유지된다).

사용
  python3 scripts/lang_boot_patch.py --check     # 어느 면에 어떤 모드가 필요한지
  python3 scripts/lang_boot_patch.py --write     # 실제 반영(멱등)
"""
from __future__ import annotations

import argparse
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

NEW_EN = "'/en/?from='+encodeURIComponent(location.pathname)"
HARNESS_EN = "'en.html?lang=en'"
HARNESS_KO = "'/harness/?lang=ko'"

# 면 경로 → (모드, 대상)
PAGES = {
    "index.html": ("stay", None),
    "en/index.html": ("en", "(from||'/')+'?lang=ko'"),
    "harness/index.html": ("redirect", HARNESS_EN),
    "harness/en.html": ("en", HARNESS_KO),
    "presenter/index.html": ("redirect", NEW_EN),
    "quiz/index.html": ("redirect", NEW_EN),
    "prompts/index.html": ("redirect", NEW_EN),
    "practice/index.html": ("redirect", NEW_EN),
    "case-somungi/index.html": ("redirect", NEW_EN),
    "faq/index.html": ("redirect", NEW_EN),
    "browser-agents/index.html": ("redirect", NEW_EN),
    "agent-stack/index.html": ("redirect", "'/en/agent-stack/?from='+encodeURIComponent(location.pathname)"),
    "en/agent-stack/index.html": ("en", "'/agent-stack/?lang=ko'"),
    "blender/index.html": ("redirect", NEW_EN),
    "lecture_deck.html": ("redirect", NEW_EN),
    "harness/visual-guide.html": ("redirect", NEW_EN),
    "harness/semantic-diff.html": ("redirect", HARNESS_EN),
    "showcase.html": ("redirect", NEW_EN),
    "docs/onboarding.html": ("redirect", NEW_EN),
    "docs/mobile-csv.html": ("redirect", NEW_EN),
}

BOT = (
    "bot|crawl|spider|slurp|preview|facebookexternalhit|kakaotalk|naver|daum|"
    "twitterbot|linkedinbot|telegrambot|whatsapp|slackbot|discordbot|embedly|quora"
)

DETECT = (
    "var K=['pickle-lang','ls-lang:'+(location.pathname.split('/')[1]||'root')],"
    "m=location.search.match(/[?&]lang=(en|ko)\\b/),q=m?m[1]:'',s='';"
    "try{for(var i=0;i<K.length;i++){var v=(localStorage.getItem(K[i])||'').toLowerCase();if(v==='en'||v==='ko'){s=v;break}}}catch(e){}"
    "var bot=/BOTS/i.test(navigator.userAgent||'');"
    "var L=bot?'ko':(q||s||(function(){try{var tz=Intl.DateTimeFormat().resolvedOptions().timeZone||'',"
    "nl=((navigator.languages&&navigator.languages[0])||navigator.language||'').toLowerCase();"
    "if(tz==='Asia/Seoul'||nl.indexOf('ko')===0)return 'ko'}catch(e){}return 'en'})());"
).replace("BOTS", BOT)

STAY = (
    "/* KO/EN — 접속 환경(시간대+브라우저 언어) 자동 판별, 그리기 전에 정한다. "
    "번역이 붙기 전 한국어가 한 프레임 보이지 않게 data-i18n-ready 로 본문을 잠근다. */\n"
    "(function(){try{var r=document.documentElement;" + DETECT +
    "r.setAttribute('lang',L);r.setAttribute('data-lang',L);"
    "if(L==='ko'){r.setAttribute('data-i18n-ready','1')}"
    "else{setTimeout(function(){if(!r.hasAttribute('data-i18n-ready'))r.setAttribute('data-i18n-ready','1')},2500)}"
    "if(!q&&L==='en'){try{var u=new URL(location.href);u.searchParams.set('lang',L);"
    "history.replaceState(null,'',u.pathname+(u.search||'')+u.hash);}catch(e){}}"
    "}catch(e){}})();"
)

REDIRECT = (
    "/* KO/EN — 영문 접속이면 첫 페인트 전에 영문판으로 넘긴다(국문은 그대로). */\n"
    "(function(){try{var r=document.documentElement;" + DETECT +
    "r.setAttribute('lang',L);r.setAttribute('data-lang',L);"
    "if(L==='en'){location.replace(TARGET)}"
    "}catch(e){}})();"
)

EN = (
    "/* KO/EN — English edition. `?lang=ko` always returns to the Korean page it came from. */\n"
    "(function(){try{var r=document.documentElement;r.setAttribute('lang','en');r.setAttribute('data-lang','en');"
    "var m=location.search.match(/[?&]lang=(ko|en)\\b/),q=m?m[1]:'';"
    "function safe(p){if(!p)return'';try{var d=decodeURIComponent(p);"
    "if(d.charAt(0)!=='/'||d.charAt(1)==='/'||d.indexOf('://')>-1||d.indexOf('/en')===0)return'';return d}catch(e){return''}}"
    "var from=safe((location.search.match(/[?&]from=([^&]+)/)||[])[1]||'');"
    "if(q==='ko'){try{localStorage.setItem('pickle-lang','ko')}catch(e){}location.replace(TARGET);return}"
    "if(q==='en'){try{localStorage.setItem('pickle-lang','en')}catch(e){}}"
    "}catch(e){}})();"
)

SCRIPT_RE = re.compile(r'[ \t]*<script id="lang-boot">.*?</script>\s*\n', re.S)


def script_tag(mode: str, target: str | None) -> str:
    if mode == "stay":
        body = STAY
    elif mode == "redirect":
        body = REDIRECT.replace("TARGET", target or NEW_EN)
    else:
        body = EN.replace("TARGET", target or "(from||'/')+'?lang=ko'")
    return '<script id="lang-boot">' + body + "</script>\n"


def patch(path: str, mode: str, target: str | None, write: bool) -> bool:
    full = os.path.join(ROOT, path)
    with open(full, encoding="utf-8") as fh:
        html = fh.read()
    tag = script_tag(mode, target)
    if SCRIPT_RE.search(html):
        new = SCRIPT_RE.sub(lambda _m: tag, html, count=1)
    else:
        new = html.replace("<head>\n", "<head>\n" + tag, 1) if "<head>\n" in html else html.replace("<head>", "<head>\n" + tag, 1)
    changed = new != html
    if changed and write:
        with open(full, "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
    return changed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="파일에 반영(없으면 검사만)")
    ap.add_argument("--check", action="store_true", help="현재 상태만 출력")
    ap.add_argument("--strict", action="store_true", help="--check 와 함께: 반영이 필요한 파일이 있으면 exit 1 (CI)")
    args = ap.parse_args(argv)
    write = args.write and not args.check
    missing = 0
    pending = []
    for path, (mode, target) in PAGES.items():
        if not os.path.exists(os.path.join(ROOT, path)):
            print(f"  ! 없음: {path}")
            missing += 1
            continue
        changed = patch(path, mode, target, write)
        if changed:
            pending.append(path)
        flag = "기록" if (changed and write) else ("필요" if changed else "같음")
        print(f"  {flag}  {path:34s} mode={mode}")
    print(f"\n{'반영 완료' if write else '검사 완료'} · 대상 {len(PAGES)} · 없음 {missing} · 반영 필요 {len(pending)}")
    if missing:
        return 1
    if args.strict and pending:
        print("  --strict: 반영이 필요한 파일이 있습니다 → python3 scripts/lang_boot_patch.py --write")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
