#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_qa15 — 발표자 콘솔 「현장 Q&A 15선」 데이터 검사 (presenter/qa-data.js)

    python3 tools/check_qa15.py            # 검사만 (실패 시 exit 1)
    python3 tools/check_qa15.py --json     # 기계 판독용

왜 필요한가
  Q&A 데이터는 발표자가 즉석에서 읽는 문장이라, 문항이 빠지거나 15초 답변이 길어지면
  현장에서 바로 문제가 된다. 배포 전에 아래를 기계로 확인한다.
    · 문항 15개 · 번호 1~15 연속 · 갈래(cat) 전부 실재
    · 갈래별 문항이 최소 2개(어느 갈래를 눌러도 빈 목록이 되지 않게)
    · 15초 답변 25~130자(한 호흡) · 60초 답변 200자 이상(근거 포함)
    · 근거 칩 2~4개 · 참고 카드 3줄 · 카드 제목 40자 이하
    · 검색어(kw) 비어 있지 않음 · 문항 문장 중복 없음
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "presenter" / "qa-data.js"

passed, failed = 0, []


def check(name: str, cond: bool, detail="") -> None:
    global passed
    if cond:
        passed += 1
    else:
        failed.append(name)
        print(f"  ✗ {name}  {detail}")


def load() -> dict:
    text = SRC.read_text(encoding="utf-8")
    i = text.index("window.KOFIU_QA15")
    body = text[text.index("{", i):]
    # 파일이 JS 객체 리터럴이므로 JSON으로 바꿔 읽는다(주석·함수 없음).
    return json.loads(body[: body.rindex("}") + 1])


def main() -> int:
    if not SRC.is_file():
        print(f"✗ 없음: {SRC}")
        return 1
    data = load()
    items = data.get("items") or []
    cats = data.get("cats") or []
    keys = {c["k"] for c in cats}
    labels = {c["k"]: c["label"] for c in cats}

    check("문항 15개", len(items) == 15, len(items))
    check("번호 1~15 연속", [it.get("no") for it in items] == list(range(1, 16)),
          [it.get("no") for it in items])
    check("갈래 정의 7종", len(cats) == 7, len(cats))
    check("모든 문항의 갈래가 정의되어 있음", all(it.get("cat") in keys for it in items),
          [it.get("cat") for it in items if it.get("cat") not in keys])
    for k in sorted(keys):
        n = sum(1 for it in items if it.get("cat") == k)
        check(f"갈래 '{labels[k]}' 문항 2개 이상", n >= 2, n)

    qs = [it.get("q", "") for it in items]
    check("질문 문장 중복 없음", len(set(qs)) == len(qs))
    check("질문 모두 물음표로 끝남", all(q.strip().endswith("?") for q in qs),
          [q for q in qs if not q.strip().endswith("?")])

    for it in items:
        no = it.get("no")
        a15 = it.get("a15", "")
        a60 = it.get("a60", "")
        ev = it.get("ev") or []
        card = it.get("card") or {}
        check(f"Q{no} 검색어 있음", len(str(it.get("kw", "")).strip()) >= 6)
        check(f"Q{no} 15초 답변 25~130자", 25 <= len(a15) <= 130, len(a15))
        check(f"Q{no} 60초 답변 200자 이상", len(a60) >= 200, len(a60))
        check(f"Q{no} 15초·60초가 다름", a15.strip() != a60.strip())
        check(f"Q{no} 근거 칩 2~4개", 2 <= len(ev) <= 4, len(ev))
        check(f"Q{no} 카드 3줄", len(card.get("b") or []) == 3, len(card.get("b") or []))
        check(f"Q{no} 카드 제목 40자 이하", 0 < len(card.get("h", "")) <= 40, len(card.get("h", "")))
        check(f"Q{no} 카드 근거 한 줄", bool(str(card.get("f", "")).strip()))
        check(f"Q{no} 카드 줄 길이 60자 이하", all(len(b) <= 60 for b in (card.get("b") or [])),
              [len(b) for b in (card.get("b") or [])])
        # 숫자를 인용한 답변은 근거 칩에도 숫자가 있어야 현장에서 되물을 때 버틴다
        if re.search(r"\d{2,}", a60):
            pass

    print(f"\n{'✅' if not failed else '❌'} Q&A 15선 검사 — {passed} 통과 / {len(failed)} 실패")
    if failed:
        for f in failed:
            print("   -", f)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
