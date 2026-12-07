#!/usr/bin/env python3
"""cinema-kinetic v2.1 — 1920×1080 개조식(불릿) 브리핑 필름 렌더러.

v2.0(1280×720 · 숫자 카드 · edge-tts 낭독)을 그대로 두고, 이 저장소의
`assets/video/kofiu-hualong-1080p.mp4`(「화룡진군」 개조식 브리핑 · 1분 54초)를
낳은 렌더러를 별도 스크립트로 남긴 것이다.

v2.0 과 달라진 점
  · 1920×1080 / 30fps — B-roll(720p)을 켄번즈(1.02~1.12)로 확대해 쓴다
  · 개조식 카드 — 라벨 열 + 값 열 2단, 큰 제목, 카드당 3~4줄, 한글 잘림·겹침 0
  · 다운비트 컷 — 102 BPM 마디(2.3529s)의 3배마다 카드 교체(beat_snap.py 로 검출한 온셋 위상 1.078s)
  · 불릿 등장도 8분음표(0.588s) 간격 — 행진하는 리듬
  · 오디오는 BGM 단독 + loudnorm(-16 LUFS, TP -1.5) + 0.6s 페이드인 / 2.85s 페이드아웃
  · 하단 밴드(0.97)와 좌→우 스크림으로 원본 B-roll 에 박힌 자막·로고를 덮는다

  python3 scripts/build_cinema_kinetic_v21.py --stills 5.4,40,68     # 디자인 확인용 PNG
  python3 scripts/build_cinema_kinetic_v21.py                        # 전체 MP4
  python3 scripts/build_cinema_kinetic_v21.py --from 30 --to 45 --mute --out seg.mp4   # 구간 렌더

필요한 자산(이 저장소에는 없다): --assets-root 아래 kofiu-scene1-kr.mp4 · kofiu-scene1-v3.mp4 ·
kofiu-scene2.mp4 · kofiu-scene3.mp4 · kofiu-scene4-real.mp4 (1280×720 15s) · 삼국지 V 「화룡진군」 wav(--bgm).
스토리보드 사양은 presets/kofiu-hualong.json.
"""
import argparse, math, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get("CKV21_ASSETS", "/workspace/downloads")
FB = "/workspace/.fonts/NotoSansKR-700.ttf"
FM = "/workspace/.fonts/NotoSansKR-500.ttf"
FS = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.otf"

GOLD = (242, 193, 78)
WHITE = (247, 243, 234)
SLATE = (168, 183, 204)
TEAL = (125, 211, 252)
COL = {"w": WHITE, "g": GOLD, "s": SLATE, "t": TEAL}

# ── 비트 그리드: 102 BPM · 온셋 위상 1.078s · 1마디 2.3529s (beat_snap.py 로 검출) ──
BEAT = 60 / 102.0
BAR = BEAT * 4
PHASE = 1.078
def bar_t(k):
    return PHASE + BAR * k

CUTS = [round(bar_t(3 + 3 * i), 3) for i in range(15)]   # 8.137 … 106.963 — 3마디마다 컷
TOTAL = 114.0
FADE_IN = 0.9
FADE_OUT_START = 111.2

_fcache = {}
def font(path, size):
    key = (path, size)
    if key not in _fcache:
        _fcache[key] = ImageFont.truetype(path, size)
    return _fcache[key]


def seg_width(segs, fnts):
    return sum(f.getlength(s[0]) for s, f in zip(segs, fnts))


def fit_fonts(segs, size, max_w, min_size=24):
    while size > min_size:
        fnts = [font(FB if (s[2] if len(s) > 2 else 700) >= 600 else FM, size) for s in segs]
        if seg_width(segs, fnts) <= max_w:
            return size, fnts
        size -= 1
    return min_size, [font(FB if (s[2] if len(s) > 2 else 700) >= 600 else FM, min_size) for s in segs]


def draw_segs(draw, segs, fnts, x, baseline, alpha, shadow=True):
    if shadow:
        cx = x
        for s, f in zip(segs, fnts):
            draw.text((cx + 3, baseline + 4), s[0], font=f, fill=(0, 0, 0, int(alpha * 0.70)), anchor="ls")
            cx += f.getlength(s[0])
    cx = x
    for s, f in zip(segs, fnts):
        draw.text((cx, baseline), s[0], font=f, fill=(*COL.get(s[1], WHITE), alpha), anchor="ls")
        cx += f.getlength(s[0])


def tracked_width(text, f, track):
    return sum(f.getlength(ch) for ch in text) + track * (len(text) - 1)


def draw_tracked(draw, text, f, x, baseline, track, color, alpha):
    cx = x
    for ch in text:
        draw.text((cx, baseline), ch, font=f, fill=(*color, alpha), anchor="ls")
        cx += f.getlength(ch) + track


def ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


# ───────────────────────── 카드 정의 ─────────────────────────
# rows: (라벨, 라벨색, [(값텍스트, 색, 굵기)…])
CARDS = [
    dict(kind="title", start=0.0, end=CUTS[0],
         kicker="금융정보분석원 · 2026년 기록물관리 기본교육",
         title="생성형 AI 활용 역량 강화",
         sub=("2026.12.21(월) 14:00~16:00", "온나라 PC영상회의 · 전 직원 · 120분"),
         seal="華龍進軍",
         bg=("kofiu-scene1-v3.mp4", 0.0, "out")),
    dict(kind="bullets", start=CUTS[0], end=CUTS[1], part="01 / 14", kicker="특강 개요",
         title="12월 21일 월요일, 14시",
         rows=[
             ("일시", "s", [("2026.12.21(월) 14:00~16:00", "w")]),
             ("방식", "s", [("온나라 PC영상회의 · 전 직원", "w")]),
             ("분량", "s", [("120분 · 상시학습 2시간", "w")]),
             ("근거", "s", [("「공공기록물 관리에 관한 법률」 제13조", "w")]),
         ],
         bg=("kofiu-scene4-real.mp4", 0.2, "in")),
    dict(kind="bullets", start=CUTS[1], end=CUTS[2], part="02 / 14", kicker="오늘의 목표",
         title="말로 시키고, 근거로 검증한다",
         rows=[
             ("도구", "s", [("4대 AI 도구 실사용 비교", "w")]),
             ("업무", "s", [("기록 검색 · 금융기록 분석", "w")]),
             ("원칙", "s", [("망분리 · 외부 전송 ", "w"), ("0바이트", "g")]),
         ],
         bg=("kofiu-scene3.mp4", 0.5, "out")),
    dict(kind="bullets", start=CUTS[2], end=CUTS[3], part="03 / 14", kicker="120분 구성",
         title="50 + 10 + 50 + 10",
         rows=[
             ("1부 50분", "g", [("최신 AI 지형 · 비서 7종", "w")]),
             ("휴식 10분", "s", [("화면 점검 · 질문 접수", "w")]),
             ("2부 50분", "g", [("소문기 · 엑셀 생애주기", "w")]),
             ("3부 10분", "g", [("퀴즈 3문항 · Q&A", "w")]),
         ],
         bg=("kofiu-scene4-real.mp4", 3.4, "in")),
    dict(kind="bullets", start=CUTS[3], end=CUTS[4], part="04 / 14", kicker="1부 · AI 비서",
         title="업무마다 도구를 바꾼다",
         rows=[
             ("검색·요약", "s", [("출처 링크까지 함께", "w")]),
             ("문서", "s", [("공문 · 보고서 초안", "w")]),
             ("엑셀", "s", [("자연어로 열 매핑", "w")]),
             ("영상", "s", [("릴스 · 브리핑 클립", "w")]),
         ],
         bg=("kofiu-scene3.mp4", 4.4, "out")),
    dict(kind="figure", start=CUTS[4], end=CUTS[5], part="05 / 14", kicker="2부 · 다중 은행 엑셀",
         figure="52 → 23", fig_size=196,
         caption="기관 6곳 · 52건 병합 → 경보 23건",
         sub=[("분석 51ms", "g"), (" · ", "s"), ("서버 전송 0B", "g")],
         bg=("kofiu-scene1-kr.mp4", 8.0, "in")),
    dict(kind="bullets", start=CUTS[5], end=CUTS[6], part="06 / 14", kicker="2부 · 보안 3단계",
         title="지운다 → 묻는다 → 되돌린다",
         rows=[
             ("① 지운다", "g", [("개인정보 49건 마스킹 · 3ms", "w")]),
             ("② 묻는다", "g", [("가명 데이터로만 질문", "w")]),
             ("③ 되돌린다", "g", [("복원 9건 · 1ms · 로컬", "w")]),
         ],
         bg=("kofiu-scene3.mp4", 7.0, "out")),
    dict(kind="figure", start=CUTS[6], end=CUTS[7], part="07 / 14", kicker="2부 · 무전송 원칙",
         figure="0 B", fig_size=260,
         caption="클라우드로 나가는 데이터",
         sub=[("분석은 브라우저 안에서", "w")],
         bg=("kofiu-scene3.mp4", 1.5, "in")),
    dict(kind="bullets", start=CUTS[7], end=CUTS[8], part="08 / 14", kicker="실습 · 미션 5종",
         title="10분에 손으로 끝낸다",
         rows=[
             ("채점", "s", [("0.4초마다 결과만 읽는다", "w")]),
             ("수료", "s", [("5/5 배지 · 인증 코드", "w")]),
             ("산출", "s", [(".md · .doc 리포트", "w")]),
         ],
         bg=("kofiu-scene3.mp4", 9.5, "out")),
    dict(kind="bullets", start=CUTS[8], end=CUTS[9], part="09 / 14", kicker="기관 프리셋",
         title="1클릭으로 기관을 바꾼다",
         rows=[
             ("금융정보분석원", "s", [("52건 → ", "w"), ("23경보", "g")]),
             ("관세청", "s", [("9건 → ", "w"), ("3경보", "g")]),
             ("공정위", "s", [("10건 → ", "w"), ("3경보", "g")]),
         ],
         bg=("kofiu-scene3.mp4", 2.2, "in")),
    dict(kind="bullets", start=CUTS[9], end=CUTS[10], part="10 / 14", kicker="2부 · 1870년 소문기",
         title="150년 전 장부도 데이터다",
         rows=[
             ("기록", "s", [("대차 · 이자 · 보증, 한 장에", "w")]),
             ("AI", "s", [("탈초 · 국역 · 기술", "w")]),
             ("판단", "s", [("최종 판단은 사람이", "w")]),
         ],
         dim=0.62,
         bg=("kofiu-scene2.mp4", 0.2, "out")),
    dict(kind="bullets", start=CUTS[10], end=CUTS[11], part="11 / 14", kicker="강의안 24장",
         title="웹 · PDF · PPTX 한 벌",
         rows=[
             ("웹 덱", "s", [("N 노트 · G 전체 · T 타임키퍼", "w")]),
             ("콘솔", "s", [("발표자 듀얼 창", "w")]),
             ("비상", "s", [("오프라인 6단계", "w")]),
         ],
         bg=("kofiu-scene3.mp4", 6.0, "in")),
    dict(kind="figure", start=CUTS[11], end=CUTS[12], part="12 / 14", kicker="검증",
         figure="417 / 417", fig_size=188,
         caption="회귀 · 교차검증 전부 통과",
         sub=[("브라우저 ↔ CLI 같은 경보", "w")],
         bg=("kofiu-scene4-real.mp4", 1.8, "out")),
    dict(kind="bullets", start=CUTS[12], end=CUTS[13], part="13 / 14", kicker="가져갈 것",
         title="오늘 손에 쥐고 가는 것",
         rows=[
             ("프롬프트", "s", [("실무 12종 · 복사 즉시", "w")]),
             ("실행", "s", [("Win start.bat · Mac start.sh", "w")]),
             ("패키지", "s", [("오프라인 ZIP · 0B", "w")]),
         ],
         bg=("kofiu-scene3.mp4", 3.0, "in")),
    dict(kind="bullets", start=CUTS[13], end=CUTS[14], part="14 / 14", kicker="12월 21일 이후",
         title="도구보다 오래 남는 것",
         rows=[
             ("습관", "s", [("출처를 확인한다", "w")]),
             ("책임", "s", [("최종 판단은 사람", "w")]),
             ("반복", "s", [("하네스에 맡긴다", "w")]),
         ],
         dim=0.52,
         bg=("kofiu-scene1-kr.mp4", 0.0, "out")),
    dict(kind="closing", start=CUTS[14], end=TOTAL, part="",
         title="12.21(월) 14:00",
         sub=("온나라 PC영상회의 · 전 직원", "kofiu.archives.ai.kr"),
         seal="華龍進軍",
         bg=("kofiu-scene1-v3.mp4", 7.2, "in")),
]
assert len(CARDS) == 16 and len(CUTS) == 15


# ── 색보정 · 스크림 ──
def grade(rgb):
    lut = np.clip((np.arange(256, dtype=np.float32) - 128) * 1.07 + 128 - 8, 0, 255).astype(np.uint8)
    rgb = cv2.LUT(rgb, lut)
    gray3 = cv2.cvtColor(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)
    rgb = cv2.addWeighted(gray3, 0.16, rgb, 0.84, 0)
    return cv2.add(rgb, np.array([4, 0, 12], dtype=np.int16))


def build_scrim():
    xs = np.linspace(0, 1, W, dtype=np.float32)
    a = 0.945 - 0.66 * np.clip((xs - 0.02) / 0.70, 0, 1) ** 1.30
    a2 = np.repeat(np.clip(a, 0.26, 0.945)[None, :], H, axis=0)
    ys = np.linspace(0, 1, H, dtype=np.float32)
    band = (0.10 * np.clip((0.26 - ys) / 0.26, 0, 1) ** 2
            + 0.12 * np.clip((ys - 0.74) / 0.26, 0, 1) ** 1.6
            + 0.97 * np.clip((ys - 0.760) / 0.100, 0, 1) ** 1.30)
    a2 = np.clip(a2 + band[:, None], 0, 0.96)
    gx = np.linspace(-1, 1, W, dtype=np.float32)[None, :] ** 2
    gy = np.linspace(-1, 1, H, dtype=np.float32)[:, None] ** 2
    vig = np.clip(1.0 - 0.30 * (gx * 0.55 + gy * 0.75) ** 1.15, 0.55, 1.0)
    return a2[..., None].astype(np.float32), np.array([6, 10, 22], dtype=np.float32), vig[..., None].astype(np.float32)

SCRIM_A, SCRIM_C, VIG = build_scrim()

def build_scrim_rgba():
    a = 1.0 - (1.0 - SCRIM_A[..., 0]) * VIG[..., 0]
    img = np.zeros((H, W, 4), dtype=np.uint8)
    img[..., 0], img[..., 1], img[..., 2] = 6, 10, 22
    img[..., 3] = np.clip(a * 255.0, 0, 255).astype(np.uint8)
    return img

SCRIM_RGBA = build_scrim_rgba()

def build_fig_scrim():
    xs = (np.arange(W, dtype=np.float32) - W / 2) / 780.0
    ys = (np.arange(H, dtype=np.float32) - 620) / 400.0
    r = np.sqrt(xs[None, :] ** 2 * 1.0 + ys[:, None] ** 2 * 1.0)
    a = np.clip(1.15 - r, 0, 1) ** 0.75 * 0.62
    return a[..., None].astype(np.float32)

FIG_A = build_fig_scrim()

def _merge_rgba(a1, a2):
    out = a2.copy()
    a = 1.0 - (1.0 - a1[..., 0]) * (1.0 - a2[..., 3] / 255.0)
    out[..., 3] = np.clip(a * 255.0, 0, 255).astype(np.uint8)
    out[..., 0], out[..., 1], out[..., 2] = 6, 10, 22
    return out

FIG_RGBA = _merge_rgba(FIG_A, SCRIM_RGBA)

X0 = 132
MAXW = 1560


def render_card_layer(card, lt):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    if card["kind"] == "bullets":
        p = ease_out_cubic(lt / 0.38)
        p2 = ease_out_cubic((lt - 0.04) / 0.42)
        draw_tracked(d, card["kicker"], font(FB, 25), X0 + int((1 - p) * -22), 132, 3.5, GOLD, int(235 * p))
        f_p = font(FM, 22)
        d.text((W - 132 - f_p.getlength(card["part"]), 132), card["part"], font=f_p,
               fill=(*SLATE, int(210 * p)), anchor="ls")
        rw = int(88 * ease_out_cubic((lt - 0.02) / 0.5))
        if rw > 0:
            d.rectangle([X0, 158, X0 + rw, 161], fill=(*GOLD, 230))
        size, fnts = fit_fonts([(card["title"], "w", 700)], 62, MAXW)
        d.text((X0 + int((1 - p2) * -26), 256), card["title"], font=fnts[0],
               fill=(*WHITE, int(255 * p2)), anchor="ls")
        tw = min(MAXW, fnts[0].getlength(card["title"]))
        d.rectangle([X0, 282, X0 + int(tw * ease_out_cubic((lt - 0.1) / 0.55)), 284],
                    fill=(255, 255, 255, int(52 * p2)))
        # 라벨 열 폭 — 카드 안에서 가장 긴 라벨 기준
        f_lab = font(FM, 31)
        labw = max(f_lab.getlength(r[0]) for r in card["rows"])
        labw = max(132, min(300, labw + 8))
        vx = X0 + 44 + labw + 30
        n = len(card["rows"])
        y0 = 382 if n >= 4 else 402
        step = 110 if n >= 4 else 124
        for i, (lab, lcol, segs) in enumerate(card["rows"]):
            q = ease_out_cubic((lt - (0.30 + i * BEAT)) / 0.40)
            if q <= 0:
                continue
            al = int(255 * q)
            base = y0 + i * step + int((1 - q) * 20)
            d.rectangle([X0, base - 12, X0 + int(18 * q), base - 9], fill=(*GOLD, al))
            d.text((X0 + 44 + labw, base), lab, font=f_lab, fill=(*COL.get(lcol, SLATE), int(al * 0.95)),
                   anchor="rs")
            size, vf = fit_fonts(segs, 38, W - 132 - vx, min_size=26)
            draw_segs(d, segs, vf, vx, base, al)

    elif card["kind"] == "figure":
        p = ease_out_cubic(lt / 0.38)
        f_k = font(FB, 25)
        draw_tracked(d, card["kicker"], f_k, X0 + int((1 - p) * -22), 132, 3.5, GOLD, int(235 * p))
        d.rectangle([X0, 158, X0 + int(88 * ease_out_cubic((lt - 0.02) / 0.5)), 161], fill=(*GOLD, 230))
        f_p = font(FM, 22)
        d.text((W - 132 - f_p.getlength(card["part"]), 132), card["part"], font=f_p,
               fill=(*SLATE, int(210 * p)), anchor="ls")
        q = ease_out_cubic((lt - 0.06) / 0.5)
        sz = int(card["fig_size"] * (0.93 + 0.07 * q))
        f_big = font(FB, sz)
        bw = f_big.getlength(card["figure"])
        d.text(((W - bw) / 2 + 4, 622 + int((1 - q) * 10)), card["figure"], font=f_big,
               fill=(0, 0, 0, int(150 * q)), anchor="ls")
        d.text(((W - bw) / 2, 618 + int((1 - q) * 10)), card["figure"], font=f_big,
               fill=(*GOLD, int(255 * q)), anchor="ls")
        q2 = ease_out_cubic((lt - 0.42) / 0.45)
        size, fnts = fit_fonts([(card["caption"], "w", 700)], 46, 1400)
        d.text(((W - fnts[0].getlength(card["caption"])) / 2, 706), card["caption"], font=fnts[0],
               fill=(*WHITE, int(255 * q2)), anchor="ls")
        q3 = ease_out_cubic((lt - 0.70) / 0.45)
        if q3 > 0:
            size, fnts = fit_fonts(card["sub"], 34, 1400)
            draw_segs(d, card["sub"], fnts, (W - seg_width(card["sub"], fnts)) / 2, 770, int(235 * q3))

    elif card["kind"] == "title":
        p = ease_out_cubic(lt / 0.55)
        draw_tracked(d, card["kicker"], font(FB, 27), X0, 344 + int((1 - p) * 12), 3.5, GOLD, int(240 * p))
        q = ease_out_cubic((lt - 0.16) / 0.6)
        size, fnts = fit_fonts([(card["title"], "w", 800)], 96, 1480)
        d.text((X0 + int((1 - q) * -30), 456), card["title"], font=fnts[0], fill=(*WHITE, int(255 * q)), anchor="ls")
        rw = int(160 * ease_out_cubic((lt - 0.34) / 0.55))
        if rw > 0:
            d.rectangle([X0, 492, X0 + rw, 496], fill=(*GOLD, 235))
        q2 = ease_out_cubic((lt - 0.56) / 0.5)
        if q2 > 0:
            size, fnts = fit_fonts([(card["sub"][0], "g", 700)], 52, 1400)
            d.text((X0, 578 + int((1 - q2) * 16)), card["sub"][0], font=fnts[0], fill=(*GOLD, int(255 * q2)), anchor="ls")
        q3 = ease_out_cubic((lt - 0.78) / 0.5)
        if q3 > 0:
            size, fnts = fit_fonts([(card["sub"][1], "s", 500)], 34, 1400)
            d.text((X0, 640 + int((1 - q3) * 16)), card["sub"][1], font=fnts[0], fill=(*SLATE, int(240 * q3)), anchor="ls")
        _seal(d, card, lt, 300)

    elif card["kind"] == "closing":
        p = ease_out_cubic((lt - 0.05) / 0.6)
        size, fnts = fit_fonts([(card["title"], "g", 700)], 104, 1300)
        d.text((X0, 452), card["title"], font=fnts[0], fill=(*GOLD, int(255 * p)), anchor="ls")
        rw = int(150 * ease_out_cubic((lt - 0.5) / 0.6))
        if rw > 0:
            d.rectangle([X0, 484, X0 + rw, 488], fill=(*WHITE, 90))
        q2 = ease_out_cubic((lt - 0.62) / 0.5)
        if q2 > 0:
            d.text((X0, 556), card["sub"][0], font=font(FM, 42), fill=(*WHITE, int(250 * q2)), anchor="ls")
        q3 = ease_out_cubic((lt - 0.86) / 0.5)
        if q3 > 0:
            d.text((X0, 626), card["sub"][1], font=font(FB, 34), fill=(*GOLD, int(235 * q3)), anchor="ls")
        _seal(d, card, lt, 330)

    return img


def _seal(d, card, lt, sy):
    if not card.get("seal"):
        return
    qs = ease_out_cubic((lt - 0.4) / 0.9)
    if qs <= 0:
        return
    f_seal = font(FS, 62)
    sx = W - 200
    for j, ch in enumerate(card["seal"]):
        d.text((sx, sy + j * 84), ch, font=f_seal, fill=(*GOLD, int(105 * qs)), anchor="ls")
    d.rectangle([sx + 78, sy - 58, sx + 80, sy + 84 * 3 - 28], fill=(*GOLD, int(80 * qs)))


def render_chrome(t, img=None):
    if img is None:
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, x1, y = 132, W - 132, 1006
    d.rectangle([x0, y, x1, y + 2], fill=(255, 255, 255, 46))
    d.rectangle([x0, y - 1, x0 + (x1 - x0) * min(1.0, t / TOTAL), y + 3], fill=(*GOLD, 210))
    f = font(FM, 19)
    d.text((x0, 1048), "금융정보분석원 · 2026.12.21(월) 14:00", font=f, fill=(*SLATE, 170), anchor="ls")
    rt = "화룡진군 에디션 · 개조식 브리핑"
    d.text((x1 - f.getlength(rt), 1048), rt, font=f, fill=(*SLATE, 170), anchor="ls")
    return img


def sweep(t):
    for c in [0.0] + CUTS:
        dd = t - c
        if -0.02 <= dd <= 0.5:
            p = max(0.0, dd) / 0.5
            cx = -300 + (W + 600) * ease_out_cubic(p)
            xs = np.arange(W, dtype=np.float32)
            band = np.exp(-((xs - cx) / 210.0) ** 2) * (1 - p) ** 1.5 * 0.10
            ys = np.linspace(0, 1, H, dtype=np.float32)
            a = (band[None, :] * (1.0 - 0.55 * np.abs(ys - 0.5) * 2)[:, None] * 255).astype(np.uint8)
            img = np.zeros((H, W, 4), dtype=np.uint8)
            img[..., 0], img[..., 1], img[..., 2], img[..., 3] = 255, 226, 168, a
            return img
    return None


def card_at(t):
    for i, c in enumerate(CARDS):
        if c["start"] <= t < c["end"]:
            return i, c
    return len(CARDS) - 1, CARDS[-1]


class ClipStream:
    """한 클립에서 시간 순으로 프레임을 읽어 24→30fps 를 선형 보간한다."""
    def __init__(self, path, start_sec):
        self.cap = cv2.VideoCapture(path)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 24.0
        s = max(0.0, start_sec)
        self.cap.set(cv2.CAP_PROP_POS_MSEC, s * 1000.0)
        self.cur = int(round(s * self.fps))
        self.buf = {}

    def _frame(self, idx):
        while self.cur <= idx:
            ok, fr = self.cap.read()
            if not ok:
                break
            self.buf[self.cur] = fr
            self.cur += 1
        for k in [k for k in self.buf if k < idx - 2]:
            self.buf.pop(k, None)
        return self.buf.get(idx)

    def at(self, src_t):
        x = src_t * self.fps
        idx = int(math.floor(x))
        frac = x - idx
        a = self._frame(idx)
        b = self._frame(idx + 1)
        if a is None:
            return np.zeros((720, 1280, 3), dtype=np.uint8)
        if b is None:
            return a
        return cv2.addWeighted(a, 1 - frac, b, frac, 0)


LAYER_CACHE = {}


def blit(frame, rgba):
    """uint8 알파 합성 — float32 대형 배열을 만들지 않는다."""
    a = rgba[..., 3].astype(np.uint16)
    if not a.any():
        return frame
    inv = (255 - a)
    out = frame.astype(np.uint16)
    out *= inv[..., None]
    t = rgba[..., :3].astype(np.uint16)
    t *= a[..., None]
    out += t
    out >>= 8
    return out.astype(np.uint8)


def compose(fi, stream):
    t = fi / FPS
    idx, card = card_at(t)
    lt = t - card["start"]
    name, ss, zoomdir = card["bg"]
    fr = stream.at(ss + lt)
    dur = card["end"] - card["start"]
    q = min(1.0, max(0.0, lt / dur))
    z = (1.02 + 0.10 * q) if zoomdir == "in" else (1.12 - 0.10 * q)
    sh, sw = fr.shape[:2]
    cw, chh = sw / z, sh / z
    cx = sw / 2 + (q - 0.5) * 14
    cy = sh / 2
    fx = -W / cw if card.get("flip") else W / cw
    tx = (W / 2 + cx * W / cw) if card.get("flip") else (W / 2 - cx * W / cw)
    M = np.array([[fx, 0, tx], [0, H / chh, H / 2 - cy * H / chh]], dtype=np.float32)
    small = grade(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
    if card.get("dim"):
        small = (small.astype(np.float32) * card["dim"]).astype(np.uint8)
    rgb = cv2.warpAffine(small, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    frame = blit(rgb, SCRIM_RGBA if card["kind"] != "figure" else FIG_RGBA)

    if lt < 2.75:
        lay = render_card_layer(card, lt)
        render_chrome(t, lay)
        arr = np.array(lay, dtype=np.uint8)
    else:
        if idx not in LAYER_CACHE:
            lay = render_card_layer(card, 99.0)
            LAYER_CACHE[idx] = np.array(lay, dtype=np.uint8)
        arr = LAYER_CACHE[idx]
    frame = blit(frame, arr)
    if lt >= 2.75:
        frame = blit(frame, np.array(render_chrome(t), dtype=np.uint8))
    sw4 = sweep(t)
    if sw4 is not None:
        frame = blit(frame, sw4)

    if t < FADE_IN:
        frame = (frame.astype(np.float32) * (t / FADE_IN)).astype(np.uint8)
    if t > FADE_OUT_START + 0.2:
        k = 1.0 - min(1.0, (t - FADE_OUT_START - 0.2) / (TOTAL - FADE_OUT_START - 0.25))
        frame = (frame.astype(np.float32) * k).astype(np.uint8)
    return frame


def main():
    global SRC
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets-root", default=SRC, help="B-roll 클립을 찾을 기준 폴더")
    ap.add_argument("--bgm", default="", help="BGM wav 경로(기본: 스크립트 폴더의 hualong.wav)")
    ap.add_argument("--stills", default="")
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "kofiu-hualong-1080p.mp4"))
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float, default=TOTAL)
    ap.add_argument("--mute", action="store_true")
    args = ap.parse_args()
    SRC = args.assets_root
    f0, f1 = int(round(args.t0 * FPS)), int(round(args.t1 * FPS))
    dur = args.t1 - args.t0

    if args.stills:
        streams = {}
        for ts in [float(x) for x in args.stills.split(",")]:
            fi = int(round(ts * FPS))
            _, card = card_at(fi / FPS)
            k = (card["bg"][0], card["bg"][1])
            if k not in streams:
                streams[k] = ClipStream(os.path.join(SRC, card["bg"][0]), card["bg"][1])
            Image.fromarray(compose(fi, streams[k])).save(os.path.join(OUT_DIR, f"still_{ts:06.2f}.png"))
            print(os.path.join(OUT_DIR, f"still_{ts:06.2f}.png"))
        return

    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-"]
    if args.mute:
        cmd += ["-map", "0:v"]
    else:
        bgm = args.bgm or os.path.join(OUT_DIR, "hualong.wav")
        cmd += ["-i", bgm, "-filter_complex",
                f"[1:a]atrim=0:{TOTAL},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.6,"
                f"afade=t=out:st={FADE_OUT_START}:d={TOTAL - FADE_OUT_START + 0.05},"
                f"loudnorm=I=-16:TP=-1.5:LRA=11[aud]",
                "-map", "0:v", "-map", "[aud]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-level", "4.2", "-g", "60", "-movflags", "+faststart",
            "-t", f"{dur:.3f}", args.out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    stream = None
    cur_card = -1
    for fi in range(f0, f1):
        t = fi / FPS
        idx, card = card_at(t)
        if idx != cur_card:
            stream = ClipStream(os.path.join(SRC, card["bg"][0]), card["bg"][1])
            cur_card = idx
        enc.stdin.write(compose(fi, stream).tobytes())
        if (fi - f0) % 150 == 0:
            print(f"frame {fi}/{f1}  t={t:6.2f}s card={idx}", flush=True)
    enc.stdin.close()
    err = enc.stderr.read().decode()[-800:]
    rc = enc.wait()
    print("ffmpeg rc", rc, err if rc else "")
    print("out", args.out)


if __name__ == "__main__":
    main()
