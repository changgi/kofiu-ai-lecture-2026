#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lecture_deck.html 표지(S01)·정리와 퀴즈(S24)에 인라인 SVG QR을 넣는다.

외부 CDN·API 호출 0건: QR은 tools/make_qr.py(순수 파이썬 인코더)가 만든 path를
그대로 <svg>로 박아 넣는다. 스크립트를 여러 번 돌려도 같은 결과(멱등)다.

  S01 — 표지 오른쪽 CONTENTS 카드 하단(포털 안내 영역) → https://kofiu.archives.ai.kr/
  S24 — 정리와 퀴즈의 폰 퀴즈 링크 옆                    → https://kofiu.archives.ai.kr/quiz/

사용:
    python3 tools/embed_qr_deck.py            # 반영
    python3 tools/embed_qr_deck.py --check    # 반영 여부만 확인(0=반영됨)
    python3 tools/embed_qr_deck.py --revert   # 넣었던 블록을 걷어내고 원형 복원
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_qr as qr  # noqa: E402

DECK = HERE.parent / "lecture_deck.html"

CSS = """
/* ── QR — 외부 요청 0건 인라인 SVG(tools/make_qr.py). 인쇄·PDF에서도 벡터로 살아 있다 ── */
.qr-card{display:flex;align-items:center;gap:13px;border:1px solid var(--line);border-radius:12px;
  background:#fff;padding:9px 15px 9px 9px;box-shadow:0 12px 26px -22px rgba(15,23,42,.5)}
.qr-card .qr{display:block;flex:none;border-radius:5px}
.qr-card .ql b{display:block;font-size:15px;font-weight:700;color:var(--ink);line-height:1.3}
.qr-card .ql span{display:block;font-size:12.5px;color:var(--muted);margin-top:3px;line-height:1.4}
.qr-card .ql code{font-family:var(--mono);font-size:12px;color:var(--blue-d);letter-spacing:0}
.qr-card .ql em{display:inline-block;font-style:normal;margin-top:5px;font-size:11.5px;font-weight:700;
  color:var(--teal-d);background:var(--teal-t);border:1px solid var(--teal-t2);border-radius:20px;padding:1px 8px}
.ag-qr{display:flex;align-items:center;gap:14px;margin-top:16px;padding-top:14px;border-top:1px solid var(--line)}
.ag-qr .ql{min-width:0}
.ag-qr .ql b{display:block;font-size:15.5px;font-weight:700;color:var(--ink);line-height:1.32}
.ag-qr .ql span{display:block;font-size:12.5px;color:var(--muted);margin-top:3px}
.ag-qr .ql code{font-family:var(--mono);font-size:12.5px;color:var(--blue-d)}
.ag-qr .ql em{display:inline-block;font-style:normal;margin-top:6px;font-size:11.5px;font-weight:700;
  color:var(--teal-d);background:var(--teal-t);border:1px solid var(--teal-t2);border-radius:20px;padding:1px 8px}
.quiz-cta{display:flex;align-items:center;justify-content:flex-start;gap:18px;margin-top:14px;width:100%;flex-wrap:wrap}
.quiz-cta .qlink{margin-top:0}
@media (max-width:900px){
  .ag-qr{gap:10px}
  .ag-qr .qr{width:96px;height:96px}
  .quiz-cta{justify-content:flex-start;gap:12px}
  .quiz-cta .qr-card .ql{display:none}
}
"""

S01_OLD_TAIL = '          <span class="ag-f">24 slides · 120 min · Q&amp;A</span>'
S01_NEW_TAIL = f"""          <!-- QR:S01 — 포털 안내 영역 · https://kofiu.archives.ai.kr/ (인라인 SVG, 외부 요청 0건) -->
          <div class="ag-qr" role="group" aria-label="포털 QR코드">
            {qr.svg_inline(qr.PORTAL, px=118, cls="qr", title="kofiu.archives.ai.kr")}
            <div class="ql"><b>오늘 자료 전부,<br>폰으로 바로</b>
              <span>24 slides · 120 min · Q&amp;A</span>
              <code>kofiu.archives.ai.kr</code>
              <em>카메라로 스캔</em></div>
          </div>
          <!-- /QR:S01 -->"""

S24_OLD = '            <a class="qlink" href="quiz/">📱 폰으로 실전 5문항 퀴즈 · 내 업무 체크리스트 →</a>'
S24_NEW = f"""            <!-- QR:S24 — 정리와 퀴즈 · https://kofiu.archives.ai.kr/quiz/ (인라인 SVG, 외부 요청 0건) -->
            <div class="quiz-cta">
              <a class="qlink" href="quiz/">📱 폰으로 실전 5문항 퀴즈 · 내 업무 체크리스트 →</a>
              <div class="qr-card" role="group" aria-label="실전 퀴즈 QR코드">
                {qr.svg_inline(qr.QUIZ, px=112, cls="qr", title="kofiu.archives.ai.kr/quiz/")}
                <div class="ql"><b>폰 카메라로<br>퀴즈 열기</b>
                  <code>kofiu.archives.ai.kr/quiz/</code>
                  <em>지금 바로 5문항</em></div>
              </div>
            </div>
            <!-- /QR:S24 -->"""


def build(html: str) -> str:
    if "QR:S01" not in html:
        if S01_OLD_TAIL not in html:
            raise SystemExit("S01 앵커(ag-f)를 찾지 못했습니다 — lecture_deck.html 구조 확인 필요")
        html = html.replace(S01_OLD_TAIL, S01_NEW_TAIL, 1)
    if "QR:S24" not in html:
        if S24_OLD not in html:
            raise SystemExit("S24 앵커(qlink)를 찾지 못했습니다")
        html = html.replace(S24_OLD, S24_NEW, 1)
    if ".qr-card{" not in html:
        if "@media print{" not in html:
            raise SystemExit("CSS 앵커(@media print)를 찾지 못했습니다")
        html = html.replace("@media print{", CSS.strip() + "\n\n@media print{", 1)
    return html


def revert(html: str) -> str:
    html = re.sub(r"[ \t]*<!-- QR:S01.*?/QR:S01 -->\n", S01_OLD_TAIL + "\n", html, flags=re.S)
    html = re.sub(r"[ \t]*<!-- QR:S24.*?/QR:S24 -->\n?", S24_OLD + "\n", html, flags=re.S)
    html = html.replace(CSS.strip() + "\n\n", "")
    return html


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--revert", action="store_true")
    args = ap.parse_args()
    html = DECK.read_text(encoding="utf-8")
    if args.check:
        ok = html.count("data-qr=") >= 2 and ".qr-card{" in html and "QR:S01" in html
        print("QR 반영:", "OK" if ok else "없음", "· data-qr:", html.count("data-qr="))
        return 0 if ok else 1
    new = revert(html) if args.revert else build(html)
    if new == html:
        print("변경 없음")
        return 0
    DECK.write_text(new, encoding="utf-8")
    print(f"{'원형 복원' if args.revert else '반영'} 완료 · data-qr {new.count('data-qr=')}개 · {len(new):,}자")
    return 0


if __name__ == "__main__":
    sys.exit(main())
