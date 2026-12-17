#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이티브 PPTX 37장 — 20장(쉬기 전에) 위치 정정 + 섹션 표지 꼬리말·쪽번호를 덱과 동기화.

배포본 `생성형AI_활용_역량_강화_전체강의안.pptx` 는 `insert_s20_ppt_20261218.py` 로 20장을
19장 다음에 끼워 37장이 되었지만, 저장된 파일에서는 그 장이 **맨 뒤(37장)** 에 남아 있고
섹션 표지 5장의 「장표 X–Y · N분」 꼬리말도 옛 장수 기준 그대로였다.
이 스크립트는 그 둘만 고친다 — 내용·도형·노트는 건드리지 않는다.

    python3 tools/fix_pptx_order_20261218.py --out work/check.pptx   # 사본에 적용해 확인
    python3 tools/fix_pptx_order_20261218.py --check                 # 현재 상태만 점검
    python3 tools/fix_pptx_order_20261218.py                         # 제자리 정정
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from pptx import Presentation  # noqa: E402

import build_lecture_pptx as B  # noqa: E402

PPTX = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx"
TOTAL = 37
INTERMISSION_AT = 20
KICKER = "INTERMISSION"


def find_intermission(prs) -> int:
    """0-기준 인덱스. 'INTERMISSION' kicker 를 가진 장을 찾는다."""
    for i, slide in enumerate(prs.slides):
        for sh in slide.shapes:
            if sh.has_text_frame and KICKER in sh.text_frame.text.upper():
                return i
    raise SystemExit("INTERMISSION 장을 찾지 못했습니다.")


def sect_foots() -> list[str]:
    secs = B.read_sections()
    if len(secs) != 5:
        raise SystemExit(f"덱에서 섹션 표지를 5장 읽어야 합니다(현재 {len(secs)}).")
    return [s["right"].strip() for s in secs]


def divider_foot_runs(prs) -> list[tuple]:
    out = []
    for i, slide in enumerate(prs.slides):
        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    if "장표 " in r.text:
                        out.append((i, sh, r))
    return out


def renumber(prs) -> int:
    n = 0
    for slide in prs.slides:
        n += 1
        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            if re.fullmatch(r"\d\d / \d\d", sh.text_frame.text.strip()):
                sh.text_frame.paragraphs[0].runs[0].text = f"{n:02d} / {TOTAL}"
    return n


def report(prs, label: str) -> None:
    print(f"--- {label}: {len(prs.slides)}장")
    idx = find_intermission(prs)
    print(f"    INTERMISSION 위치: {idx + 1}장 (원하는 값 {INTERMISSION_AT})")
    for i, sh, r in divider_foot_runs(prs):
        print(f"    {i + 1}장 꼬리말: {r.text}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    prs = Presentation(str(PPTX))
    if a.check:
        report(prs, "현재")
        print("    덱 꼬리말:", sect_foots())
        return 0

    if len(prs.slides) != TOTAL:
        print(f"37장이어야 합니다(현재 {len(prs.slides)}).", file=sys.stderr)
        return 2

    ids = prs.slides._sldIdLst  # noqa: SLF001
    elems = list(ids)
    cur = find_intermission(prs)
    if cur != INTERMISSION_AT - 1:
        want = [e for e in elems if e is not elems[cur]]
        want.insert(INTERMISSION_AT - 1, elems[cur])
        for e in list(ids):
            ids.remove(e)
        for e in want:
            ids.append(e)

    foots = sect_foots()
    runs = divider_foot_runs(prs)
    if len(runs) != 5:
        print(f"섹션 표지 꼬리말이 5개여야 합니다(현재 {len(runs)}).", file=sys.stderr)
        return 3
    for (_, _, r), foot in zip(runs, foots):
        r.text = foot

    n = renumber(prs)
    out = Path(a.out) if a.out else PPTX
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
    print(f"저장: {out} · {n}장 · {out.stat().st_size / 1048576:.1f}MB")
    report(Presentation(str(out)), "결과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
