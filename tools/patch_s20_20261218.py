#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-18 장 삽입 — 「쉬기 전에 — 남은 23.5%는 어디에 쓰십니까」(20장).

19장(한자 어휘) 뒤, 20장(실전 — 만들고 돌려보기 섹션 표지) 앞에 '체감 시간' 화두 한 장을 넣고
장수·쪽번호·목차·TK_REC 에 따라 달라지는 것을 한 번에 다시 맞춘다.

  1. 새 장 삽입 (tools/fragments/s20.html — 쇼츠 캡처 2장 · 4→18→81 · 50:50 · 40세 76.5% · 화두 띠)
  2. 쪽번호 NN / 36 → NN / 37 (장 번호 = 물리 순서, 섹션 표지는 쪽번호 없음)
  3. TK_REC — 20장 2분 삽입, 01장 6→5 · 15장 5→4 로 합계 103분 유지
  4. 목차(toc-list) 를 덱에서 다시 생성 · HUD·오버뷰·meta 의 36장 → 37장
  5. 섹션 꼬리말 18–19·7분 → 18–20·9분 / 21–36·56분 → 22–37·56분 · 04부 노트
  6. 인쇄 쪽번호 분모(/ 31) → 비섹션 장 수(/ 32)
  7. 32장(무전송 분석기) 아래에 교보문고 「10만 권 주문 거절」 사례 박스 + 발표자 노트 한 문단
  8. 발표자 노트 패널에 세로 발화 호흡 지침 한 줄

    python3 tools/patch_s20_20261218.py            # 적용
    python3 tools/patch_s20_20261218.py --check    # 지금 37장인지 확인만
"""
from __future__ import annotations

import html as H
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
FRAG = ROOT / "tools" / "fragments" / "intermission.html"

OLD_TOTAL = 36
NEW_TOTAL = 37
AT = 20                                             # 새 장이 들어갈 쪽번호
SPLIT = '<section class="slide sect" data-notes="가장 긴 구간입니다'   # 05부 섹션 표지(구 20장) 앞
TK_INSERT = 2
TK_ADJUST = {0: 5, 14: 4}                           # 0-based — 01장 6→5 · 15장 5→4

SECT_FOOT = [
    ("장표 18–19 · 7분", "장표 18–20 · 9분"),
    ("장표 21–36 · 56분", "장표 22–37 · 56분"),
]
SECT_NOTE_OLD = "한자 뜻풀이로 해제합니다. 7분."
SECT_NOTE_NEW = "한자 뜻풀이로 해제한 뒤, 체감 시간 화두 한 장으로 쉬는 시간을 엽니다. 9분."
PRINT_OLD = 'content:counter(pgc,decimal-leading-zero) " / 31"'

SECT_RE = re.compile(r'<section class="slide[^"]*"[^>]*>(.*?)</section>', re.S)
PG_RE = re.compile(r'(<span class="pg">)\s*\d+\s*/\s*\d+(\s*</span>)')

# ── 32장(구 31장) 무전송 분석기 — 교보문고 사례 박스 ─────────────────────────
CASE_ANCHOR = '<div class="strip"><span>실습 포인트</span>'
CASE_CSS = """      <style>
      .p31 .casebox{display:flex;align-items:center;gap:14px;margin-top:12px;border:1px solid #FDE68A;
        border-left:4px solid #B45309;border-radius:10px;background:#FFFBEB;padding:9px 18px 9px 15px;flex:none}
      .p31 .casebox .ck{flex:none;font-size:12px;font-weight:800;letter-spacing:.4px;color:#B45309;line-height:1.35;white-space:nowrap}
      .p31 .casebox p{font-size:14px;line-height:1.45;color:#3F2D0B;min-width:0}
      .p31 .casebox p b{font-weight:700;color:#7C2D12}
      .p31 .casebox .cc{flex:none;margin-left:auto;font-size:12.5px;font-weight:800;color:#B45309;white-space:nowrap}
      @media (max-width:1200px){
        .p31 .casebox{flex-wrap:wrap;gap:4px 12px}
        .p31 .casebox .cc{margin-left:0;white-space:normal}
        .p31 .casebox p{font-size:12.5px}
      }
      </style>
"""
CASE_HTML = """<div class="casebox">
          <span class="ck">사례 · 교보문고<br>「10만 권」 주문 거절</span>
          <p>미국·영국 등 해외 업체 약 10곳이 <b>분야 불문 한국어 책 10만 종을 1종 1권씩</b> 주문 — 최종 납품처와 목적을 밝히지 않아 <b>“AI 학습에 활용될 가능성을 배제하기 어렵다”</b>며 거래 중단</p>
          <span class="cc">목적이 확인되지 않으면, 내보내지 않는다</span>
        </div>
        """
CASE_NOTE_OLD = "R1b(30분 내 7회 644만)는 한 기관이 아니라 신한과 농협을 합쳐야 잡히는 복수기관 연계 경보입니다."
CASE_NOTE_NEW = (CASE_NOTE_OLD + " 맨 아래 사례 박스는 2026년 10월 교보문고가 미국·영국 등 해외 업체 약 10곳의 한국어 책 10만 종 주문을 "
                 "최종 납품처와 목적을 밝히지 않아 거절한 일입니다 — AI 학습에 활용될 가능성을 배제하기 어렵다고 판단했습니다. "
                 "우리 자료도 반출하기 전에 ‘어디로, 무엇에 쓰는가’를 먼저 묻는다는 한 줄로 닫습니다.")
CASE_SRC_OLD = "<p class=\"source\">출처 · practice/ 샘플 6종(가상 데이터) · harness/ 엑셀 분석기 · 02_실무_사용법_매뉴얼</p>"
CASE_SRC_NEW = ("<p class=\"source\">출처 · practice/ 샘플 6종(가상 데이터) · harness/ 엑셀 분석기 · 02_실무_사용법_매뉴얼 · "
                "사례: 중앙일보 2026-10-14 · 한겨레 2026-10-15 · TJB 쇼츠 2026-10-23(youtube.com/shorts/vZGX4t49_jU)</p>")

NOTES_BREATH = ('<div class="notes-breath" style="margin-top:12px;padding:10px 14px;border:1px solid #334155;border-radius:10px;'
                'background:#111C2E;color:#CBD5E1;font-size:13px;line-height:1.6">'
                '<b style="color:#E8B24A;letter-spacing:.5px">세로 발화 호흡</b> — 말을 가로로 흘리지 말고 세로로 눌러 끊어 읽습니다. '
                '<b style="color:#F8FAFC">/</b> 짧은 여백(0.3초) · <b style="color:#F8FAFC">//</b> 한 호흡(0.7초) · '
                '핵심 어절은 눌러 또박또박 · 문장 끝은 내리고 마지막 음절까지</div>')


def slide_title(sec: str) -> str:
    m = re.search(r"<h1[^>]*>(.*?)</h1>", sec, re.S) or re.search(r"<h2[^>]*>(.*?)</h2>", sec, re.S)
    if not m:
        return ""
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip()


def rebuild_toc(src: str, titles: list[str]) -> str:
    items = "".join(
        f'<li><button type="button" data-goto="{i + 1}"><span class="tn">{i + 1:02d}</span>'
        f'<span class="tt">{H.escape(t)}</span></button></li>'
        for i, t in enumerate(titles)
    )
    new, n = re.subn(r'<ol class="toc-list">.*?</ol>', lambda _: f'<ol class="toc-list">{items}</ol>', src, flags=re.S)
    assert n == 1, f"toc-list 를 {n}개 찾음"  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    return new


def renumber(src: str, total: int) -> str:
    n = 0

    def rep(m: re.Match) -> str:
        nonlocal n
        n += 1
        return PG_RE.sub(rf"\g<1>{n:02d} / {total}\g<2>", m.group(0))

    out = SECT_RE.sub(rep, src)
    assert n == total, n  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    return out


def patch_case_box(src: str) -> str:
    """구 31장(무전송 분석기) 안에 교보문고 사례 박스 + CSS + 노트 한 문단."""
    key = '<section class="slide" data-notes="지난 장이'
    assert src.count(key) == 1, src.count(key)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    s = src.find(key)
    e = src.find("</section>", s) + len("</section>")
    sec = src[s:e]
    assert sec.count(CASE_ANCHOR) == 1, sec.count(CASE_ANCHOR)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    # <section class="slide" ...> → class 에 p31 추가(사례 상자 스코프)
    assert sec.startswith('<section class="slide" '), sec[:80]  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    sec = sec.replace('<section class="slide" ', '<section class="slide p31" ', 1)
    # CSS — <div class="content"> 앞
    assert sec.count('<div class="content">') == 1  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    sec = sec.replace('<div class="content">', CASE_CSS + '      <div class="content">', 1)
    # 사례 박스 — strip 앞
    sec = sec.replace(CASE_ANCHOR, CASE_HTML + CASE_ANCHOR, 1)
    # 노트 · 출처
    assert sec.count(CASE_NOTE_OLD) == 1  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    sec = sec.replace(CASE_NOTE_OLD, CASE_NOTE_NEW, 1)
    assert sec.count(CASE_SRC_OLD) == 1, sec.count(CASE_SRC_OLD)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    sec = sec.replace(CASE_SRC_OLD, CASE_SRC_NEW, 1)
    return src[:s] + sec + src[e:]


def main() -> int:
    src = DECK.read_text(encoding="utf-8")
    n_now = len(SECT_RE.findall(src))
    if "--check" in sys.argv:
        ok = n_now == NEW_TOTAL
        print(f"slides {n_now} · {'OK' if ok else f'아직 {NEW_TOTAL}장이 아님'}")
        return 0 if ok else 1
    if n_now != OLD_TOTAL:
        print(f"기준 덱이 {OLD_TOTAL}장이어야 합니다(현재 {n_now}장).", file=sys.stderr)
        return 2

    # 7·8) 사례 박스 · 노트 패널 호흡 지침 (장 번호와 무관하게 먼저)
    src = patch_case_box(src)
    assert src.count("<p></p></aside>") == 1  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace("<p></p></aside>", "<p></p>" + NOTES_BREATH + "</aside>", 1)

    # 1) 새 장 삽입
    frag = FRAG.read_text(encoding="utf-8").strip("\n")
    assert src.count(SPLIT) == 1, src.count(SPLIT)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(SPLIT, frag + "\n\n    " + SPLIT, 1)

    # 3) TK_REC
    m = re.search(r"const TK_REC=\[([0-9,\s]+)\]", src)
    rec = [int(x) for x in m.group(1).split(",")]
    assert len(rec) == OLD_TOTAL, len(rec)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    before = sum(rec)
    for i, v in TK_ADJUST.items():
        assert rec[i] > v, (i, rec[i], v)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
        rec[i] = v
    rec.insert(AT - 1, TK_INSERT)
    assert len(rec) == NEW_TOTAL and sum(rec) == before, (len(rec), sum(rec), before)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src[: m.start()] + "const TK_REC=[" + ",".join(str(x) for x in rec) + "]" + src[m.end():]

    # 4) 장수 표기 — HUD·오버뷰·목차 머리·meta
    src = src.replace(f"{OLD_TOTAL}장", f"{NEW_TOTAL}장")
    src = src.replace(f"01 / {OLD_TOTAL}", f"01 / {NEW_TOTAL}").replace(f"1 / {OLD_TOTAL}", f"1 / {NEW_TOTAL}")

    # 6) 인쇄 쪽번호 분모
    non_sect = NEW_TOTAL - len(re.findall(r'<section class="slide sect', src))
    assert non_sect == 32, non_sect  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    assert src.count(PRINT_OLD) == 1, src.count(PRINT_OLD)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(PRINT_OLD, f'content:counter(pgc,decimal-leading-zero) " / {non_sect}"')

    # 5) 섹션 꼬리말 · 04부 노트
    for a, b in SECT_FOOT:
        assert src.count(a) == 1, (a, src.count(a))  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
        src = src.replace(a, b)
    assert src.count(SECT_NOTE_OLD) == 1, src.count(SECT_NOTE_OLD)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(SECT_NOTE_OLD, SECT_NOTE_NEW)

    # 5b) MCP 주소 장표의 낡은 장 번호 — 19·20장 → 23·24장 (구 22·23장이 새 번호 23·24장)
    old_ref = "19장은 “가장 많이 쓰는 것”, 20장은 “오늘 소개한 사이트가 열어 둔 문”"
    new_ref = "23장은 “가장 많이 쓰는 것”, 24장은 “오늘 소개한 사이트가 열어 둔 문”"
    assert src.count(old_ref) == 1, src.count(old_ref)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = src.replace(old_ref, new_ref)

    # 2) 쪽번호 재매김
    src = renumber(src, NEW_TOTAL)

    # 1·4) 목차 재생성
    titles = [slide_title(s) for s in SECT_RE.findall(src)]
    assert len(titles) == NEW_TOTAL and all(titles), titles  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    src = rebuild_toc(src, titles)

    DECK.write_text(src, encoding="utf-8")
    print(f"{DECK.relative_to(ROOT)} — {len(SECT_RE.findall(src))}장 · TK {sum(rec)}분 · "
          f"목차 {len(titles)}항목 · 비섹션 {non_sect}장 · 새 장 「{titles[AT - 1]}」")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
