#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""33장 「서비스 두 개」 도판 2장 생성 — 글자 카드 8개를 그림으로 바꾼다.

    python3 tools/make_s33_figures.py              # 두 장 + 실제 화면 크롭 생성
    python3 tools/make_s33_figures.py --check      # 파일이 있는지만 확인

만드는 것 (모두 assets/lecture/)
  · s33-case1.png    830×620 @2x — 카카오뱅크 콜봇의 서비스 흐름(3단) + 성과 2개
  · s33-case2.png    830×620 @2x — 우리 상담 데스크의 4단 + 실제 화면 + 한 줄
  · s33-desk-shot.png 실제 화면 크롭(시연 녹화 2026-12-18, 33분 24초 프레임)

도판은 HTML/CSS로 그리고 Chromium 으로 2배 해상도 PNG 로 떠서, 웹 덱·PPTX·PDF·PNG 미리보기가
모두 같은 파일을 쓴다(글자를 그림에 구워 넣어 폰트 대체로 깨지지 않게).
"""
from __future__ import annotations

import argparse
import functools
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from check_deck import prep_browser_libs  # noqa: E402

OUT = ROOT / "assets" / "lecture"
SHOT_SRC = Path.home() / "deliverables" / "twilio-voice-ai-20270125" / "demo-call-4" / "call4_desk_demo.mp4"
SHOT_FRAME = (55, 15, 1885, 892)          # 1920×1080 프레임에서 잘라 쓸 상자
SHOT_AT = 34.0                            # 초 — 질문·답변·조문 판정이 한 화면에 있는 지점

# ── 아이콘 (feather 계열, 24×24 stroke) ──────────────────────────────────────
ICO = {
    "scam": '<path d="M15.2 4.6a4.6 4.6 0 0 1 4.2 4.2"/><path d="M14.6 8.1a1.8 1.8 0 0 1 1.4 1.4"/>'
            '<path d="M20.5 16.4v2.7a1.8 1.8 0 0 1-1.96 1.8 17.8 17.8 0 0 1-7.77-2.76 17.5 17.5 0 0 1-5.4-5.4A17.8 17.8 0 0 1 2.6 5.06 1.8 1.8 0 0 1 4.39 3.1h2.7a1.8 1.8 0 0 1 1.8 1.55c.1.8.3 1.6.6 2.37a1.8 1.8 0 0 1-.4 1.9L7.95 10.06a15.6 15.6 0 0 0 5.4 5.4l1.14-1.14a1.8 1.8 0 0 1 1.9-.4c.77.3 1.57.5 2.37.6a1.8 1.8 0 0 1 1.55 1.88z"/>',
    "bolt": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.12 4.2 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.12.9.34 1.79.66 2.64a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.85.32 1.74.54 2.64.66A2 2 0 0 1 22 16.92z"/>'
            '<path d="M19.5 1.8 17 7.2h3.4L17.6 12"/>',
    "headset": '<path d="M3.5 17v-5a8.5 8.5 0 0 1 17 0v5"/>'
               '<path d="M21 18.5a2.5 2.5 0 0 1-2.5 2.5H17a1.6 1.6 0 0 1-1.6-1.6v-2.8A1.6 1.6 0 0 1 17 15h4z"/>'
               '<path d="M3 18.5A2.5 2.5 0 0 0 5.5 21H7a1.6 1.6 0 0 0 1.6-1.6v-2.8A1.6 1.6 0 0 0 7 15H3z"/>',
    "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.12 4.2 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.12.9.34 1.79.66 2.64a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.85.32 1.74.54 2.64.66A2 2 0 0 1 22 16.92z"/>',
    "law": '<path d="M3 4h5.5A3.5 3.5 0 0 1 12 7.5V21a3 3 0 0 0-3-3H3z"/>'
           '<path d="M21 4h-5.5A3.5 3.5 0 0 0 12 7.5V21a3 3 0 0 1 3-3h6z"/>'
           '<path d="M14.6 9.4h4.2M14.6 12.4h2.4"/>',
    "eyeoff": '<path d="M9.9 4.24A9.1 9.1 0 0 1 12 4c7 0 10.5 8 10.5 8a18.4 18.4 0 0 1-2.2 3.2"/>'
              '<path d="M6.1 6.1A18.4 18.4 0 0 0 1.5 12S5 20 12 20a9.1 9.1 0 0 0 4.1-.94"/>'
              '<path d="m2 2 20 20"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
    "handover": '<path d="M15.5 21v-1.8a4 4 0 0 0-4-4H5.8a4 4 0 0 0-4 4V21"/>'
                '<circle cx="8.7" cy="7.2" r="3.9"/><path d="m15.6 11.4 2.2 2.2 4-4"/>',
}

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{background:#fff;font-family:'Pretendard Variable',Pretendard,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;
  color:#0F172A;letter-spacing:-.012em;word-break:keep-all;-webkit-font-smoothing:antialiased}
.fig{width:830px;background:#fff;display:flex;flex-direction:column;padding:20px 0 12px}
.fig.a{height:608px}
.fig.b{height:608px}
.ico{display:flex;align-items:center;justify-content:center;flex:none}
.ico svg{width:100%;height:100%}

/* ── 왼쪽: 3단 흐름 ─────────────────────────────────────────── */
.steps{flex:none;display:grid;grid-template-columns:250px 40px 250px 40px 250px;align-items:stretch;height:330px}
.card{border:1px solid #E2E8F0;border-radius:20px;background:#fff;padding:40px 22px 20px;
  display:flex;flex-direction:column;justify-content:center;position:relative;
  box-shadow:0 1px 2px rgba(15,23,42,.04)}
.card .no{position:absolute;top:18px;left:22px;font-size:13px;font-weight:800;color:#2563EB;letter-spacing:.9px}
.card .tile{width:62px;height:62px;border-radius:19px;background:#EFF6FF;border:1px solid #DBEAFE;
  padding:15px;color:#2563EB;margin-top:12px}
.card h4{font-size:22px;font-weight:700;line-height:1.28;margin-top:15px}
.card p{font-size:16px;line-height:1.5;color:#475569;margin-top:8px}
.card p b{color:#0F172A;font-weight:700}
.arrow{display:flex;align-items:center;justify-content:center;color:#93C5FD}
.arrow svg{width:26px;height:26px}

/* ── 성과 두 칸 ─────────────────────────────────────────────── */
.stats{flex:none;margin-top:20px;height:226px;border:1px solid #DBEAFE;border-radius:20px;background:#F8FAFF;
  display:grid;grid-template-columns:1fr 1fr}
.stats>div{padding:24px 26px;display:flex;flex-direction:column;justify-content:center}
.stats>div+div{border-left:1px dashed #BFDBFE}
.stats .big{font-size:56px;font-weight:800;color:#1D4ED8;letter-spacing:-.045em;line-height:1;
  font-variant-numeric:tabular-nums}
.stats .lab{font-size:17px;font-weight:700;color:#0F172A;margin-top:12px}
.stats .sub{font-size:13px;color:#64748B;margin-top:4px}

/* ── 오른쪽: 4단 + 실제 화면 ─────────────────────────────────── */
.steps4{flex:none;display:grid;grid-template-columns:1fr 24px 1fr 24px 1fr 24px 1fr;height:130px;align-items:center;
  border:1px solid #E2E8F0;border-radius:18px;background:#F8FAFC;padding:12px 8px}
.s4{display:flex;flex-direction:column;align-items:center;text-align:center;gap:5px}
.s4 .tile{width:46px;height:46px;border-radius:14px;background:#F0FDFA;border:1px solid #CCFBF1;
  padding:11px;color:#0D9488}
.s4 b{font-size:16px;font-weight:700;line-height:1.2;margin-top:2px}
.s4 i{font-style:normal;font-size:12.5px;color:#64748B;line-height:1.25}
.s4 .no{font-size:11px;font-weight:800;color:#0F766E;letter-spacing:.8px}
.arrow2{display:flex;align-items:center;justify-content:center;color:#5EEAD4}
.arrow2 svg{width:20px;height:20px}

.shot{flex:none;margin-top:14px;border:1px solid #0B1220;border-radius:14px;overflow:hidden;background:#0B1220;
  box-shadow:0 10px 24px rgba(11,18,32,.16)}
.shot img{display:block;width:100%;height:auto}
.cap{flex:none;margin-top:10px;display:flex;align-items:baseline;gap:10px}
.cap .tag{flex:none;font-size:11.5px;font-weight:800;letter-spacing:.6px;color:#0F766E;
  background:#F0FDFA;border:1px solid #CCFBF1;border-radius:6px;padding:3px 8px}
.cap p{font-size:14.5px;line-height:1.45;color:#334155}
.cap p b{color:#0F172A;font-weight:700}
"""


def svg(name: str) -> str:
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
            'stroke-linecap="round" stroke-linejoin="round">' + ICO[name] + "</svg>")


def arrow() -> str:
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
            'stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h13M13 6.5 19 12l-6 5.5"/></svg>')


FIG_A = f"""
<div class="fig a" id="fa">
  <div class="steps">
    <div class="card">
      <div class="no">01</div>
      <div class="ico tile">{svg('scam')}</div>
      <h4>사기범과<br>통화 중입니다</h4>
      <p>돈을 보내기 직전, 고객은 <b>화면 경고를 보지 못합니다.</b></p>
    </div>
    <div class="arrow">{arrow()}</div>
    <div class="card">
      <div class="no">02</div>
      <div class="ico tile">{svg('bolt')}</div>
      <h4>AI가 1~2초 만에<br>전화를 겁니다</h4>
      <p>사기범과의 통화가 끊기고, <b>생각할 시간</b>이 생깁니다.</p>
    </div>
    <div class="arrow">{arrow()}</div>
    <div class="card">
      <div class="no">03</div>
      <div class="ico tile">{svg('headset')}</div>
      <h4>직원이 이어받아<br>다시 설득합니다</h4>
      <p>끝까지 위험한 고객은 <b>전담 직원이 직접</b> 전화합니다.</p>
    </div>
  </div>
  <div class="stats">
    <div>
      <div class="big">약 10만 건</div>
      <div class="lab">도입 첫 달, 미리 안내한 건수</div>
      <div class="sub">하루 평균 3,000건 · 2026년 9월 말 도입</div>
    </div>
    <div>
      <div class="big">+54%</div>
      <div class="lab">의심 거래 이체 취소율</div>
      <div class="sub">1년 전 같은 기간보다 54% 늘었습니다</div>
    </div>
  </div>
</div>
"""

FIG_B = f"""
<div class="fig b" id="fb">
  <div class="steps4">
    <div class="s4"><span class="no">01</span><div class="ico tile">{svg('phone')}</div>
      <b>전화 한 통</b><i>PC 앞이 아니어도</i></div>
    <div class="arrow2">{arrow()}</div>
    <div class="s4"><span class="no">02</span><div class="ico tile">{svg('law')}</div>
      <b>법 조문 근거</b><i>법령 7개 · 조문 45개</i></div>
    <div class="arrow2">{arrow()}</div>
    <div class="s4"><span class="no">03</span><div class="ico tile">{svg('eyeoff')}</div>
      <b>개인정보 가림</b><i>주민·계좌 자동</i></div>
    <div class="arrow2">{arrow()}</div>
    <div class="s4"><span class="no">04</span><div class="ico tile">{svg('handover')}</div>
      <b>담당자 인계</b><i>애매하면 멈춤</i></div>
  </div>
  <div class="shot"><img src="/assets/lecture/s33-desk-shot.png" alt="음성 자금세탁방지 상담 데스크 실제 화면"></div>
  <div class="cap">
    <span class="tag">실제 화면</span>
    <p>“천이백만 원어치 코인을 현금화해서 해외로 보내는데 보고 대상인가요?” —
      <b>판정과 근거 조문이 그 자리에서</b> 나옵니다.</p>
  </div>
</div>
"""

PAGE = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">
<link rel="stylesheet" href="/assets/fonts/fonts.css"><style>{CSS}</style></head>
<body>{FIG_A}{FIG_B}</body></html>"""


def crop_shot(dst: Path) -> None:
    """시연 녹화에서 한 프레임을 잘라 실제 화면 PNG 로."""
    import subprocess
    import tempfile

    from PIL import Image

    with tempfile.TemporaryDirectory() as td:
        raw = Path(td) / "f.png"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{SHOT_AT}", "-i", str(SHOT_SRC),
                        "-frames:v", "1", str(raw)], check=True)
        im = Image.open(raw).convert("RGB")
        im.crop(SHOT_FRAME).save(dst, optimize=True)


def render() -> None:
    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    tmp = ROOT / ".tmp-s33"
    tmp.mkdir(exist_ok=True)
    (tmp / "fig.html").write_text(PAGE, encoding="utf-8")

    prep_browser_libs()
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        pg = b.new_page(viewport={"width": 900, "height": 1400}, device_scale_factor=2)
        pg.goto(f"{base}/.tmp-s33/fig.html", wait_until="load")
        pg.wait_for_timeout(900)
        for fid, name in (("fa", "s33-case1.png"), ("fb", "s33-case2.png")):
            el = pg.query_selector(f"#{fid}")
            assert el, fid  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
            el.screenshot(path=str(OUT / name))
            print(f"  {name} · {el.bounding_box()}")
        b.close()
    srv.shutdown()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    want = [OUT / "s33-case1.png", OUT / "s33-case2.png", OUT / "s33-desk-shot.png"]
    if a.check:
        miss = [p.name for p in want if not p.exists()]
        print("있음" if not miss else f"없음: {', '.join(miss)}")
        return 0 if not miss else 1

    OUT.mkdir(parents=True, exist_ok=True)
    crop_shot(OUT / "s33-desk-shot.png")
    print(f"  s33-desk-shot.png · {SHOT_FRAME[2] - SHOT_FRAME[0]}×{SHOT_FRAME[3] - SHOT_FRAME[1]}")
    render()
    for p in want:
        from PIL import Image

        print(f"  {p.relative_to(ROOT)} · {Image.open(p).size} · {p.stat().st_size / 1024:.0f}KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
