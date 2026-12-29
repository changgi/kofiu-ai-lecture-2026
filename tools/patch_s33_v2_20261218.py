#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""33장을 「구조 설명」에서 「서비스 설명 + 그림」으로 갈아 끼운다 (2026-12-18 밤).

앞선 판(33장 「의도적 마찰 — AI는 멈추고, 사람은 설득한다」)은 텍스트 카드 8개로 기술 구조를
설명해, 기술자가 아닌 FIU 전 직원에게는 읽히지 않았다. 이 판은 같은 자리에

  · 카카오뱅크 AI-Safety 콜봇 = **은행이 고객을 지키는 서비스** (3단 흐름 그림 + 성과 2개)
  · 우리 음성 자금세탁방지 상담 데스크 = **실무자를 돕는 서비스** (4단 + 실제 화면 + 한 줄)

을 그림으로 놓는다. 원본은 `tools/fragments/s33.html`(새 판)이고, 이 스크립트는 덱의 33번째
`<section>` 을 그 조각으로 **자리에서 갈아 끼운다**(장수·쪽번호·목차·TK_REC 는 건드리지 않는다).

    python3 tools/patch_s33_v2_20261218.py            # 적용
    python3 tools/patch_s33_v2_20261218.py --check     # 이미 새 판인지 확인만
"""
from __future__ import annotations

import html as H
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
FRAG = ROOT / "tools" / "fragments" / "s33.html"
AT = 33

OLD_TITLE = "의도적 마찰 — AI는 멈추고, 사람은 설득한다"
NEW_TITLE = "은행은 고객을, 우리는 담당자를 지킵니다"
SEC_RE = re.compile(r'<section class="slide[^"]*"[^>]*>.*?</section>', re.S)


def rebuild_toc(src: str) -> str:
    titles = []
    for sec in SEC_RE.findall(src):
        m = re.search(r"<h1[^>]*>(.*?)</h1>", sec, re.S) or re.search(r"<h2[^>]*>(.*?)</h2>", sec, re.S)
        titles.append(re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip() if m else "")
    items = "".join(
        f'<li><button type="button" data-goto="{i + 1}"><span class="tn">{i + 1:02d}</span>'
        f'<span class="tt">{H.escape(t)}</span></button></li>' for i, t in enumerate(titles))
    out, n = re.subn(r'<ol class="toc-list">.*?</ol>', lambda _: f'<ol class="toc-list">{items}</ol>', src, flags=re.S)
    assert n == 1, n  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    return out


def main() -> int:
    src = DECK.read_text(encoding="utf-8")
    spans = [m.span() for m in SEC_RE.finditer(src)]
    if len(spans) != 36:
        print(f"덱이 36장이어야 합니다(지금 {len(spans)}장).", file=sys.stderr)
        return 2
    a, b = spans[AT - 1]
    cur = src[a:b]
    if "--check" in sys.argv:
        ok = f"<h2 class=\"slide-h\">{NEW_TITLE}</h2>" in cur and "s33-case1.png" in cur
        print(f"33장 · {'새 판(서비스 도판)' if ok else '아직 옛 판'}")
        return 0 if ok else 1
    if NEW_TITLE not in cur and OLD_TITLE not in cur:
        print("33장에서 옛 제목도 새 제목도 찾지 못했습니다 — 자리를 확인하세요.", file=sys.stderr)
        return 3

    frag = FRAG.read_text(encoding="utf-8").strip()
    assert frag.startswith("<section"), frag[:40]  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = rebuild_toc(src[:a] + frag + src[b:])
    DECK.write_text(src, encoding="utf-8")
    n = len(SEC_RE.findall(src))
    print(f"{DECK.relative_to(ROOT)} — {n}장 · 33장 «{NEW_TITLE}» · 도판 "
          f"{'s33-case1.png' in src and 's33-case2.png' in src}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
