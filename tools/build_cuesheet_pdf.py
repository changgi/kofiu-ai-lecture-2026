#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""120분 실강연 큐시트 PDF — presenter/cuesheet-data.js 하나에서 A4 문서를 뽑는다.

    python3 tools/build_cuesheet_pdf.py            # assets/docs/120분_강연_큐시트.pdf + 1쪽 미리보기
    python3 tools/build_cuesheet_pdf.py --check     # 구간 수·합계만 확인

원본은 tools/build_presenter.py 가 만든 cuesheet-data.js(구간·시각·말할 것·할 것)이고,
이 스크립트는 그것을 사람이 손에 들고 볼 A4로 조판만 한다. 숫자를 여기서 만들지 않는다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from check_deck import prep_browser_libs  # noqa: E402

CUE = ROOT / "presenter" / "cuesheet-data.js"
OUT = ROOT / "assets" / "docs" / "120분_강연_큐시트.pdf"
PREVIEW = ROOT / "assets" / "docs" / "preview" / "120분_강연_큐시트_001.png"
DECK = ROOT / "lecture_deck.html"

KIND_KO = {"open": "오프닝", "slide": "장표", "break": "휴식", "quiz": "퀴즈", "qa": "Q&A", "close": "마무리"}


def load() -> dict:
    src = CUE.read_text(encoding="utf-8")
    body = src[src.index("{"): src.rindex("}") + 1]
    return json.loads(body)


def deck_count() -> int:
    return len(re.findall(r'<section[^>]*class="slide', DECK.read_text(encoding="utf-8")))


def esc(s: str) -> str:
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def html_doc(data: dict, total: int) -> str:
    segs = data["segments"]
    deck_min = data.get("deckMinutes", 0)
    parts = []
    for s in segs:
        mins = s["min"]
        if s["kind"] == "break":
            parts.append(f'{s["clock"]}–{s["end"]}')
    clock_line = f'{segs[0]["clock"]}–{segs[-1]["end"]}'

    rows = []
    for s in segs:
        mins = s["min"]
        kind = KIND_KO.get(s["kind"], s["kind"])
        no = f'{s["slide"]:02d}' if s.get("slide") else "—"
        cls = "row break" if s["kind"] == "break" else "row"
        target = s.get("target") or ""
        do = esc(s.get("do", ""))
        if target:
            do += f' <code>{esc(target)}</code>'
        rows.append(
            f'<tr class="{cls}"><td class="t">{s["clock"]}–{s["end"]}</td>'
            f'<td class="c">{esc(s.get("code", ""))}</td><td class="n">{no}</td>'
            f'<td class="k">{kind}</td><td class="l"><b>{esc(s.get("label", ""))}</b></td>'
            f'<td class="say">{esc(s.get("say", ""))}</td><td class="do">{do}</td>'
            f'<td class="m">{mins}′</td></tr>')

    cuts = []
    for c in data.get("cuts", []):
        cuts.append(f'<tr><td class="n">{c["slide"]:02d}</td><td class="m">{c["min"]}′</td>'
                    f'<td>{esc(c["alt"])}</td></tr>')

    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">
<title>120분 실강연 큐시트 — FIU 2026-12-21</title>
<style>
@page {{ size: A4; margin: 16mm 14mm 16mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: 'Pretendard','Apple SD Gothic Neo','Malgun Gothic',sans-serif; color:#1E293B;
  font-size:10px; line-height:1.5; margin:0; word-break:keep-all; }}
.runninghead {{ display:flex; justify-content:space-between; font-size:8px; color:#94A3B8;
  border-bottom:1px solid #E2E8F0; padding-bottom:5px; margin-bottom:14px; }}
.cover {{ border:1px solid #E2E8F0; border-top:4px solid #B08B2E; border-radius:3px;
  padding:16px 18px 14px; background:#FCFDFF; }}
.cover .k {{ font-size:8.5px; letter-spacing:1.6px; font-weight:800; color:#B08B2E; }}
.cover h1 {{ font-size:26px; margin:6px 0 4px; letter-spacing:-.03em; color:#0F172A; }}
.cover .sub {{ font-size:11.5px; color:#475569; margin:0 0 12px; }}
.meta {{ display:grid; grid-template-columns:repeat(3,1fr); gap:6px 18px; border-top:1px solid #E2E8F0; padding-top:10px; }}
.meta div {{ font-size:9px; color:#64748B; }}
.meta b {{ color:#0F172A; font-size:9.5px; display:block; margin-top:1px; }}
h2 {{ font-size:13px; margin:18px 0 7px; color:#0F172A; border-left:3px solid #1D4ED8; padding-left:8px; }}
.note {{ background:#F8FAFC; border:1px solid #E2E8F0; border-radius:3px; padding:9px 12px; font-size:9px; color:#475569; }}
.note b {{ color:#0F172A; }}
table {{ width:100%; border-collapse:collapse; margin-top:2px; }}
th {{ font-size:8px; font-weight:800; letter-spacing:.4px; color:#64748B; text-align:left;
  border-bottom:1.5px solid #CBD5E1; padding:5px 4px; background:#F8FAFC; }}
td {{ font-size:9px; border-bottom:1px solid #EDF1F6; padding:5px 4px; vertical-align:top; color:#334155; }}
td.t {{ white-space:nowrap; font-variant-numeric:tabular-nums; color:#1D4ED8; font-weight:700; font-size:8.5px; }}
td.c {{ white-space:nowrap; font-weight:800; font-size:8px; color:#0F172A; letter-spacing:.3px; }}
td.n {{ text-align:center; color:#64748B; font-variant-numeric:tabular-nums; font-size:8.5px; }}
td.k {{ white-space:nowrap; font-size:8px; color:#64748B; }}
td.l b {{ font-size:9.5px; color:#0F172A; }}
td.say {{ color:#1E293B; }}
td.do {{ color:#475569; font-size:8.5px; }}
td.do code {{ font-family:'D2Coding',ui-monospace,Menlo,monospace; font-size:8px; color:#1D4ED8; background:#F2F6FE; padding:0 3px; border-radius:2px; }}
td.m {{ text-align:right; white-space:nowrap; font-variant-numeric:tabular-nums; font-weight:700; color:#0F172A; }}
tr.break td {{ background:#FFFBEB; }}
thead {{ display:table-header-group; }}
tr {{ page-break-inside:avoid; }}
.legend {{ font-size:8.5px; color:#94A3B8; margin-top:6px; }}
.foot {{ position:fixed; bottom:10mm; left:14mm; right:14mm; display:flex; justify-content:space-between;
  font-size:8px; color:#94A3B8; border-top:1px solid #E2E8F0; padding-top:4px; }}
</style></head><body>
<div class="cover">
  <div class="k">FIU · 2026 전직원 기록물관리 기본 교육 · 운영 문서</div>
  <h1>120분 실강연 큐시트</h1>
  <p class="sub">「FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화」 — 기록에서 금융으로, 그리고 실습까지</p>
  <div class="meta">
    <div>일시<b>2026-12-21(월) {clock_line}</b></div>
    <div>대상·방식<b>전 직원 · 온나라 PC 영상회의</b></div>
    <div>강사<b>송창기 연구사 · 국가기록원</b></div>
    <div>장표<b>lecture_deck.html {total}장</b></div>
    <div>구간<b>{len(segs)}개 · 장표 권장 {deck_min}분</b></div>
    <div>휴식<b>{next((s["clock"] + "–" + s["end"] for s in segs if s["kind"] == "break"), "—")} (10분)</b></div>
  </div>
</div>

<h2>오늘의 흐름</h2>
<div class="note">
  <b>장표 권장 시간의 합은 {deck_min}분</b>이고, 나머지는 오프닝·휴식·퀴즈·Q&amp;A로 채워 120분이 됩니다.
  이 큐시트의 시각은 <b>14:00 정각 시작</b>을 기준으로 계산되어 있으니, 늦게 시작하면 <b>밀린 만큼만</b> 뒤로 밀어 쓰십시오.
  구간을 눌러 이동하는 라이브 큐시트는 발표자 콘솔(<code>presenter/</code>)에 있습니다.
</div>

<h2>구간별 진행표</h2>
<table>
<thead><tr><th style="width:54px">시각</th><th style="width:32px">코드</th><th style="width:20px">장</th>
<th style="width:30px">종류</th><th style="width:118px">구간</th><th>말할 것 — 한 줄</th><th style="width:168px">할 것</th><th style="width:22px">분</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<p class="legend">분 합계 {sum(s['min'] for s in segs)}분 · 휴식 구간은 노란 바탕</p>

<h2>밀릴 때 버릴 구간 (컷 제안)</h2>
<table><thead><tr><th style="width:34px">장</th><th style="width:34px">분</th><th>대신 할 말</th></tr></thead>
<tbody>{''.join(cuts)}</tbody></table>
</body></html>"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    data = load()
    total = deck_count()
    seg_min = sum(s["min"] for s in data["segments"])
    print(f"구간 {len(data['segments'])}개 · 합계 {seg_min}분 · 장표 {total}장")
    if a.check:
        return 0 if seg_min == 120 and total >= 30 else 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    html_path = ROOT / "work" / "cuesheet.html"
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html_doc(data, total), encoding="utf-8")

    prep_browser_libs()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 794, "height": 1123})
        pg.goto(html_path.as_uri(), wait_until="load")
        pg.wait_for_timeout(700)
        pg.pdf(path=str(OUT), format="A4", print_background=True,
               display_header_footer=True,
               header_template=(
                   '<div style="width:100%;font-size:7.5px;color:#94A3B8;padding:0 14mm;'
                   'font-family:Pretendard,sans-serif;display:flex;justify-content:space-between;">'
                   '<span>120분 실강연 큐시트 · KoFIU 2026-12-21</span>'
                   f'<span>장표 {total}장 · 구간 {len(data["segments"])}개 · 합계 {data["total"]}분</span></div>'),
               footer_template=(
                   '<div style="width:100%;font-size:7.5px;color:#94A3B8;padding:0 14mm;'
                   'font-family:Pretendard,sans-serif;display:flex;justify-content:space-between;'
                   'border-top:0.5px solid #E2E8F0;padding-top:3px;">'
                   f'<span>송창기 · 국가기록원 기록관리교육센터 · {total}장(2026-12-14) 기준</span>'
                   '<span>kofiu.archives.ai.kr · <span class="pageNumber"></span>/<span class="totalPages"></span></span></div>'),
               margin={"top": "16mm", "bottom": "16mm", "left": "14mm", "right": "14mm"})
        b.close()

    import pymupdf
    d = pymupdf.open(OUT)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    d[0].get_pixmap(dpi=110).save(str(PREVIEW))
    print(f"{OUT.relative_to(ROOT)} · {d.page_count}쪽 · {OUT.stat().st_size:,}B · 미리보기 {PREVIEW.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
