#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data_scenes.py — cinema-kinetic v2.4 데이터 저널리즘 씬 3종 (Pillow 전용)

2026-12-10 The Straits Times 스크롤리텔링 실측에서 뽑은 **영상 씬 프리셋**을 옮긴 모듈.
스크롤 대신 프레임 시간(t)으로 같은 안무를 만든다 — 발표 영상·릴스가 기사와 같은 문법으로 말하게.

씬 (card["scene"])
  · data-storytelling : 검은 캔버스 + 격자 + 연도 카운터 + 색 램프 범례  (거시·탑다운 도입)
  · annotated-reveal  : 현장 사진 + 계측 주석 콜아웃(상자·라벨·인셋)     (현장·바텀업)
  · dual-compare      : 두 출처 분할 비교 + 간극 수치                    (괴리 공개)
  · kinetic           : 기존 시네마 키네틱 카드(기본값)

원칙
  1) 한글·숫자는 전부 Pillow로 결정적으로 그린다(AI 한글 오타 0).
  2) 주석은 한 번에 다 켜지 않는다 — 0.35초 간격으로 하나씩(스크롤 안무표와 같은 리듬).
  3) 투명 배경 위에 그려 기존 오버레이 합성 경로(ffmpeg overlay)를 그대로 쓴다.
"""
from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFont

SCENES = ("kinetic", "data-storytelling", "annotated-reveal", "dual-compare")
ACCENT = (233, 214, 107)
INK = (10, 12, 18)
WHITE = (255, 255, 255)
SLATE = (203, 213, 225)
DIM = (120, 132, 150)


# ---------------------------------------------------------------- helpers
def ease_out(t, dur=0.6):
    if dur <= 0:
        return 1.0
    k = max(0.0, min(1.0, t / dur))
    return 1.0 - (1.0 - k) ** 3


def with_alpha(img: Image.Image, a: float) -> Image.Image:
    """RGBA 이미지의 알파를 a(0~1)로 곱한다."""
    if a >= 1.0:
        return img
    out = img.copy()
    alpha = out.getchannel("A").point(lambda v: int(v * a))
    out.putalpha(alpha)
    return out


def grid(draw: ImageDraw.ImageDraw, W, H, step=80, color=(255, 255, 255, 12)):
    for x in range(0, W, step):
        draw.line([(x, 0), (x, H)], fill=color, width=1)
    for y in range(0, H, step):
        draw.line([(0, y), (W, y)], fill=color, width=1)


def centered(draw, y, text, font, fill, W):
    bb = draw.textbbox((0, 0), text, font=font)
    draw.text(((W - (bb[2] - bb[0])) // 2 - bb[0], y - bb[1]), text, font=font, fill=fill)


def fit_font(font_fn, text, size, max_w, bold=True):
    f = font_fn(size, bold)
    while size > 12:
        bb = f.getbbox(text)
        if (bb[2] - bb[0]) <= max_w:
            break
        size -= 2
        f = font_fn(size, bold)
    return f


# ---------------------------------------------------------------- 1) data-storytelling
def draw_data_storytelling(ov: Image.Image, card: dict, t: float, W: int, H: int, font_fn, root=".", progress=None) -> Image.Image:
    layer = Image.new("RGBA", (W, H), (5, 7, 12, 236))
    d = ImageDraw.Draw(layer)
    grid(d, W, H)

    a = ease_out(t, 0.5)
    kick = card.get("kicker", "")
    if kick:
        f = font_fn(20, True)
        d.text((90, 70), kick.upper(), font=f, fill=(*ACCENT, int(255 * a)))

    # 연도/지표 카운터
    label = card.get("year") or card.get("metric") or ""
    if label:
        f = font_fn(96, False)
        centered(d, 130, str(label), f, (*WHITE, int(240 * a)), W)

    if card.get("unit"):
        f2 = font_fn(26, False)
        centered(d, 250, card["unit"], f2, (*DIM, int(230 * a)), W)

    main = card.get("main_text", "")
    if main:
        f = fit_font(font_fn, main, card.get("main_size", 78), int(W * 0.82))
        centered(d, int(H * 0.40), main, f, (*WHITE, int(250 * a)), W)

    if card.get("sub_label"):
        f = font_fn(30, False)
        centered(d, int(H * 0.40) + 110, card["sub_label"], f, (*SLATE, int(235 * a)), W)

    # 색 램프 범례 (Darker → Brighter from space)
    if card.get("legend", True):
        bw, bh = 420, 8
        x0 = (W - bw) // 2
        y0 = H - 92
        for i in range(bw):
            k = i / bw
            col = (int(90 + 150 * k), int(120 + 100 * k), int(190 - 90 * k))
            d.line([(x0 + i, y0), (x0 + i, y0 + bh)], fill=(*col, int(255 * a)))
        fl = font_fn(18, False)
        d.text((x0 - 96, y0 - 8), "Darker", font=fl, fill=(*SLATE, int(240 * a)))
        d.text((x0 + bw + 12, y0 - 20), "Brighter\nfrom space", font=fl, fill=(*SLATE, int(240 * a)), spacing=4)
    if progress is not None:
        d.rectangle([0, H - 5, int(W * max(0.0, min(1.0, progress))), H], fill=(*ACCENT, 255))
    return layer


# ---------------------------------------------------------------- 2) annotated-reveal
def draw_annotated_reveal(ov: Image.Image, card: dict, t: float, W: int, H: int, font_fn, root=".", progress=None) -> Image.Image:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    base_path = card.get("stage_image")
    if base_path and os.path.exists(base_path):
        base = Image.open(base_path).convert("RGB")
        bw, bh = base.size
        scale = max(W / bw, H / bh)
        base = base.resize((int(bw * scale) + 1, int(bh * scale) + 1), Image.LANCZOS)
        left = (base.width - W) // 2
        top = (base.height - H) // 2
        layer.paste(base.crop((left, top, left + W, top + H)), (0, 0))
        shade = Image.new("RGBA", (W, H), (0, 0, 0, 96))
        layer = Image.alpha_composite(layer, shade)

    d = ImageDraw.Draw(layer)
    if card.get("caption"):
        f = font_fn(20, False)
        d.text((70, H - 62), card["caption"], font=f, fill=(*SLATE, 235))

    start = float(card.get("reveal_at", 0.35))
    gap = float(card.get("reveal_gap", 0.35))
    for i, an in enumerate(card.get("annotations", [])):
        at = start + i * gap
        if t < at:
            continue
        k = ease_out(t - at, 0.45)
        x, y = an["x"] * W, an["y"] * H
        w, h = an["w"] * W, an["h"] * H
        box = [x, y, x + w, y + h]
        # 인셋 크롭(있으면 상자 안을 채운다)
        src = an.get("inset")
        if src:
            p = src if os.path.isabs(src) else os.path.join(root, src)
            if os.path.exists(p):
                crop = Image.open(p).convert("RGB")
                cw, ch = crop.size
                s = max(w / cw, h / ch)
                crop = crop.resize((int(cw * s) + 1, int(ch * s) + 1), Image.LANCZOS)
                cx, cy = (crop.width - w) / 2, (crop.height - h) / 2
                crop = crop.crop((int(cx), int(cy), int(cx + w), int(cy + h)))
                layer.paste(crop, (int(x), int(y)))
        # 상자 테두리 + 라벨
        d.rectangle(box, outline=(*ACCENT, int(255 * k)), width=3)
        lab = an.get("label", "")
        if lab:
            f = font_fn(20, True)
            bb = d.textbbox((0, 0), lab, font=f)
            lw, lh = bb[2] - bb[0] + 16, bb[3] - bb[1] + 12
            ly = max(0, y - lh - 10)
            d.rectangle([x, ly, x + lw, ly + lh], fill=(*ACCENT, int(250 * k)))
            d.text((x + 8 - bb[0], ly + 6 - bb[1]), lab, font=f, fill=(*INK, int(255 * k)))
            d.line([(x + 10, ly + lh), (x + 10, y)], fill=(*ACCENT, int(255 * k)), width=2)
    if progress is not None:
        d.rectangle([0, H - 5, int(W * max(0.0, min(1.0, progress))), H], fill=(*ACCENT, 255))
    return layer


# ---------------------------------------------------------------- 3) dual-compare
def draw_dual_compare(ov: Image.Image, card: dict, t: float, W: int, H: int, font_fn, root=".", progress=None) -> Image.Image:
    layer = Image.new("RGBA", (W, H), (4, 6, 10, 255))
    sides = card.get("sources") or {}
    imgs = {}
    for key in ("a", "b"):
        s = sides.get(key) or {}
        p = s.get("image")
        if p and not os.path.isabs(p):
            p = os.path.join(root, p)
        if p and os.path.exists(p):
            im = Image.open(p).convert("RGB")
            iw, ih = im.size
            sc = max(W / iw, H / ih)
            im = im.resize((int(iw * sc) + 1, int(ih * sc) + 1), Image.LANCZOS)
            lx, ty = (im.width - W) // 2, (im.height - H) // 2
            imgs[key] = im.crop((lx, ty, lx + W, ty + H))

    split = float(card.get("split", 0.5))
    from_mid = 0.5 + (split - 0.5) * ease_out(t, 0.9)
    cut = int(W * from_mid)

    if "a" in imgs:
        layer.paste(imgs["a"], (0, 0))
    if "b" in imgs:
        right = imgs["b"].crop((cut, 0, W, H))
        layer.paste(right, (cut, 0))

    d = ImageDraw.Draw(layer)
    d.line([(cut, 0), (cut, H)], fill=ACCENT, width=3)
    hy = H // 2
    d.ellipse([cut - 17, hy - 17, cut + 17, hy + 17], fill=(*ACCENT, 235), outline=(255, 255, 255, 240), width=2)
    d.line([(cut, hy), (cut - 7, hy - 7)], fill=(*INK, 255), width=2)
    d.line([(cut, hy), (cut + 7, hy + 7)], fill=(*INK, 255), width=2)

    fa = font_fn(22, True)
    for key, x, anchor in (("a", 40, "left"), ("b", W - 40, "right")):
        s = sides.get(key) or {}
        txt = f"{key.upper()} · {s.get('label', '')}"
        bb = d.textbbox((0, 0), txt, font=fa)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        bx0 = x if anchor == "left" else x - tw - 24
        d.rectangle([bx0, H - 78, bx0 + tw + 24, H - 78 + th + 20], fill=(0, 0, 0, 180))
        d.text((bx0 + 12 - bb[0], H - 68 - bb[1]), txt, font=fa, fill=(*WHITE, 245))

    if card.get("delta"):
        f = font_fn(card.get("delta_size", 46), True)
        txt = card["delta"]
        bb = d.textbbox((0, 0), txt, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x0 = (W - tw) // 2 - 24
        y0 = 54
        d.rectangle([x0, y0, x0 + tw + 48, y0 + th + 28], fill=(0, 0, 0, 190), outline=(*ACCENT, 200), width=2)
        d.text((x0 + 24 - bb[0], y0 + 14 - bb[1]), txt, font=f, fill=(*ACCENT, 255))
    if progress is not None:
        d.rectangle([0, H - 5, int(W * max(0.0, min(1.0, progress))), H], fill=(*ACCENT, 255))
    return layer


DRAWERS = {
    "data-storytelling": draw_data_storytelling,
    "annotated-reveal": draw_annotated_reveal,
    "dual-compare": draw_dual_compare,
}


# ---------------------------------------------------------------- spec validation
def validate_spec(spec: dict) -> list:
    """씬 스펙 검사를 한다. 고칠 수 없는 것은 ValueError 로 모아 던진다."""
    errors = []
    cards = spec.get("cards") or []
    for i, c in enumerate(cards):
        scene = c.get("scene", "kinetic")
        if scene not in SCENES:
            errors.append(f"cards[{i}].scene '{scene}' 는 {SCENES} 중 하나여야 합니다.")
            continue
        if scene == "annotated-reveal":
            annos = c.get("annotations") or []
            if not annos:
                errors.append(f"cards[{i}] annotated-reveal 인데 annotations 가 없습니다.")
            for j, a in enumerate(annos):
                for k in ("x", "y", "w", "h"):
                    v = a.get(k)
                    if not isinstance(v, (int, float)) or not (0 <= v <= 1):
                        errors.append(f"cards[{i}].annotations[{j}].{k} 는 0~1(비율) 숫자여야 합니다.")
                if not (a.get("label") or "").strip():
                    errors.append(f"cards[{i}].annotations[{j}] 라벨이 없습니다 — 라벨 없는 주석은 그리지 않습니다.")
                if not c.get("stage_image"):
                    errors.append(f"cards[{i}] annotated-reveal 에는 stage_image 가 필요합니다.")
        if scene == "dual-compare":
            src = c.get("sources") or {}
            for key in ("a", "b"):
                if not (src.get(key) or {}).get("label"):
                    errors.append(f"cards[{i}].sources.{key}.label 이 없습니다 — 이름 없는 비교는 비교가 아닙니다.")
        if scene == "data-storytelling" and not (c.get("year") or c.get("metric") or c.get("main_text")):
            errors.append(f"cards[{i}] data-storytelling 에 year/metric/main_text 중 하나가 필요합니다.")
    durations = [(float(c.get("start", 0)), float(c.get("end", 0))) for c in cards]
    for i, (st, en) in enumerate(durations):
        if en <= st:
            errors.append(f"cards[{i}] end({en}) 가 start({st}) 보다 뒤여야 합니다.")
    if errors:
        raise ValueError("씬 스펙 오류:\n  - " + "\n  - ".join(errors))
    return []
