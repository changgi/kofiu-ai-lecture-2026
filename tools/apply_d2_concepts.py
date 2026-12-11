#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이티브 PPTX 제자리 갱신 — NAVER D2(2026.12.08) 워크플로·하네스·도구 개념 반영.

웹 덱(lecture_deck.html)은 D2 개념 띠를 새로 넣었지만, 네이티브 PPTX는 29장 기준본에서
장을 새로 만들지 않고 **같은 상자 안의 글자**를 덱과 같은 내용으로 바꾼다(기하는 그대로).

  · 20장(HARNESS) — 하단 띠 태그·두 줄·출처를 D2 개념(워크플로 vs 에이전트 ·
    얇아지는 절차/두꺼워지는 통제 · 에이전틱 워크플로)으로 교체
  · 12·17·22장 — 출처 줄에 D2 인용 추가
  · 29장 전체 발표자 노트를 덱 `data-notes` 로 다시 동기화(장 번호 머리말 포함)

    python3 tools/apply_d2_concepts.py            # 제자리 갱신
    python3 tools/apply_d2_concepts.py --check     # D2 문구가 들어갔는지만 확인
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from build_lecture_pptx import (  # noqa: E402
    SECT_AT, PPTX, note_header, read_minutes, read_notes, read_sections, read_titles, set_notes,
)

D2 = "NAVER D2(2026.12.08)"

# 20장 하단 띠 — 태그 · 본문 1 · 본문 2 (웹 덱 .fh-band 와 같은 문장)
BAND_TAG = "D2 · FREEHAND 2026.12"
BAND_L1 = ("워크플로 vs 에이전트 — 순서를 코드가 정하면 워크플로, 모델이 정하면 에이전트 · "
           "얇아지는 건 절차, 두꺼워지는 건 통제(권한·승인·분류기)")
BAND_L2 = ("우리 선택: 파이프라인은 코드로 잠그고 판단 구간만 모델에 — 에이전틱 워크플로 · "
           "FREEHAND 약한 모델엔 목발 +5.1~6.7 / 프런티어엔 감옥 11/11 · −49%")
BAND_SRC = ("출처 · revfactory.github.io/harness · github.com/revfactory/harness-100 · "
            f"Freehand(MSRA, 2026.12 · arXiv:2612.02442) · 하네스 정의·구성 요소: {D2}")

# 출처 줄에 D2 인용을 덧붙일 장 — (쪽번호, (바꿀 문구, 새 문구))
SOURCE_REPLACE = {
    22: (" · 도해: harness/visual-guide.html", " · 에이전틱 워크플로: NAVER D2(2026.12.08)"),
}
# 출처 줄 끝에 덧붙일 장
SOURCE_ADD = {
    12: f" · 워크플로·에이전트·하네스 개념: {D2}",
    17: f" · 도구·MCP/A2A 구분: {D2}",
}


def fit(text: str, size_pt: float, box_w_pt: float) -> float:
    """대략 폭 — 한글·기호는 1.0em, 라틴·숫자·공백은 0.55em 로 본다."""
    w = 0.0
    for ch in text:
        w += size_pt * (0.55 if ch.isascii() else 1.0)
    return round(w / box_w_pt, 3)


def set_line(shape, text: str, size_pt: float | None = None) -> None:
    """첫 문단의 첫 런 글자만 바꾼다(서식 유지). 런이 여럿이면 첫 런으로 합친다."""
    tf = shape.text_frame
    p = tf.paragraphs[0]
    runs = p.runs
    if not runs:
        r = p.add_run()
        r.text = text
    else:
        runs[0].text = text
        for extra in runs[1:]:
            extra._r.getparent().remove(extra._r)
    if size_pt is not None:
        _ = size_pt


def shape_by_name(slide, name: str):
    for sh in slide.shapes:
        if sh.name == name:
            return sh
    raise KeyError(f"{name} 없음")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    prs = Presentation(str(PPTX))
    if len(prs.slides) != 29:
        print(f"29장 기준본이어야 합니다(현재 {len(prs.slides)}장).", file=sys.stderr)
        return 2

    if a.check:
        t = [sh.text_frame.text for sh in prs.slides[19].shapes if sh.has_text_frame]
        ok = any(BAND_TAG in x for x in t) and any("에이전틱 워크플로" in x for x in t)
        print(f"슬라이드20 D2 문구 {'있음' if ok else '없음'} · 노트 {len(prs.slides)}장")
        return 0 if ok else 1

    # ── 20장 하단 띠 ────────────────────────────────────────────────────────
    s20 = prs.slides[19]
    band = {
        "TextBox 39": (BAND_TAG, 5.5, 100.0),
        "TextBox 40": (BAND_L1, 6.5, 723.0),
        "TextBox 41": (BAND_L2, 6.25, 827.0),
        "TextBox 42": (BAND_SRC, 6.75, 850.0),
    }
    for name, (text, size, w) in band.items():
        sh = shape_by_name(s20, name)
        set_line(sh, text)
        ratio = fit(text, size, w)
        flag = "  ← 넘칠 수 있음" if ratio > 0.97 else ""
        print(f"  S20 {name:11s} {len(text):3d}자  폭추정 {ratio:.2f}{flag}")

    # ── 출처 줄 ────────────────────────────────────────────────────────────
    for page, (old, new) in SOURCE_REPLACE.items():
        slide = prs.slides[page - 1]
        for sh in slide.shapes:
            if sh.has_text_frame and sh.text_frame.text.startswith("출처 ·"):
                base = sh.text_frame.paragraphs[0].runs[0].text
                if old in base:
                    set_line(sh, base.replace(old, new))
                    print(f"  S{page:02d} 출처 치환 — {len(base.replace(old, new))}자")
                break

    for page, add in SOURCE_ADD.items():
        slide = prs.slides[page - 1]
        src = None
        for sh in slide.shapes:
            if sh.has_text_frame and sh.text_frame.text.startswith("출처 ·"):
                src = sh
                break
        if src is None:
            print(f"  S{page:02d} 출처 상자를 찾지 못했습니다.", file=sys.stderr)
            continue
        base = src.text_frame.paragraphs[0].runs[0].text
        if D2 in base:
            base = base.split(" · 워크플로")[0].split(" · 도구·")[0]
        set_line(src, base.rstrip() + add)
        print(f"  S{page:02d} 출처 갱신 — {len(base.rstrip() + add)}자")

    # ── 노트 29장 동기화 ───────────────────────────────────────────────────
    sections = read_sections()
    notes = read_notes()
    titles = read_titles()
    mins = read_minutes()
    if len(sections) != 5 or len(notes) != 29:
        print(f"덱 읽기 실패 — 섹션 {len(sections)} · 노트 {len(notes)}", file=sys.stderr)
        return 3
    sect_by_page = {SECT_AT[k]: sections[k] for k in range(5)}
    for n in range(1, 30):
        head = note_header(n, mins, titles, sect_by_page.get(n))
        body = notes[n - 1]
        set_notes(prs.slides[n - 1], f"{head}\n\n{body}" if body else head)

    prs.core_properties.keywords = "FIU, 생성형 AI, 기록관리, 강의안, 29장, 워크플로, 에이전트, 하네스, MCP, A2A, NAVER D2"
    prs.save(str(PPTX))
    print(f"{PPTX.name} · {len(prs.slides)}장 · {PPTX.stat().st_size / 1048576:.1f}MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
