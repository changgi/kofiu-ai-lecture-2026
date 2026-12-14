#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""에이전트 캐릭터 아바타 크롭 — 09장 「상시가동형 AI 에이전트 8종」 표의 첫 칸에 쓰는 44×44 썸네일.

원본은 창기님이 보내준 캐릭터 그리드 한 장(attachments/2026-12-14/IMG_2255-*.jpg, 1200×900, 3×3).
캐릭터마다 정사각 크롭 좌표를 적어 두고 240×240 JPG로 저장한다 — 덱에서는 CSS가 44px로 줄인다.

    python3 tools/crop_agent_avatars.py            # 9종 크롭 → assets/lecture/previews/agent_*.jpg
    python3 tools/crop_agent_avatars.py --sheet    # 확인용 한 장(work/agent-avatars-sheet.png)
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT.parent.parent / "attachments" / "2026-12-14" / "IMG_2255-938ab7c8dabd460291461dc577945c29.jpg"
OUT = ROOT / "assets" / "lecture" / "previews"
SHEET = ROOT / "work" / "agent-avatars-sheet.png"

# key → (left, top, right, bottom) — 캐릭터 중심 정사각 크롭
BOXES = {
    # 3×3 그리드에서 캐릭터 캡션("Grok Bot", "Pickle" …)이 시작되는 y를 피해 자른다
    #  — 1행 캡션 y≈235 · 2행 y≈530 · 3행 y≈835
    "grok":     (72, 10, 292, 230),
    "jolly":    (522, 45, 702, 225),     # Meta Muse
    "pickle":   (895, 12, 1105, 222),
    "dots":     (30, 320, 360, 525),     # OpenAI Dots — 4종 군집은 폭을 살린다
    "instinct": (500, 322, 700, 522),
    "duet":     (905, 350, 1085, 525),   # Anthropic Claude Duet
    "mico":     (107, 642, 287, 822),    # Microsoft
    "dot":      (595, 655, 765, 825),    # Niantic Spatial × Snap · Peridot
    "molty":    (905, 642, 1085, 822),   # OpenClaw
}
SIZE = 240


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", action="store_true", help="확인용 접촉 시트만 만들기")
    a = ap.parse_args()

    im = Image.open(SRC).convert("RGB")
    if im.size != (1200, 900):
        print(f"[주의] 원본 크기가 1200×900이 아닙니다: {im.size}")

    tiles = []
    for key, box in BOXES.items():
        crop = im.crop(box)
        if key == "dots":
            crop = crop.resize((SIZE, SIZE), Image.LANCZOS)   # 군집은 폭을 살려 꽉 채운다
        else:
            crop = crop.resize((SIZE, SIZE), Image.LANCZOS)
        tiles.append((key, crop))
        if not a.sheet:
            dst = OUT / f"agent_{key}.jpg"
            crop.save(dst, "JPEG", quality=92, optimize=True)
            print(f"{dst.relative_to(ROOT)} · {crop.size[0]}×{crop.size[1]} · {dst.stat().st_size:,}B")

    if a.sheet or a.sheet:
        pass
    if a.sheet:
        cols, pad, lab = 3, 12, 22
        rows = (len(tiles) + cols - 1) // cols
        W = cols * (SIZE + pad) + pad
        H = rows * (SIZE + pad + lab) + pad
        sheet = Image.new("RGB", (W, H), (245, 248, 252))
        d = ImageDraw.Draw(sheet)
        for k, (key, t) in enumerate(tiles):
            x = pad + (k % cols) * (SIZE + pad)
            y = pad + (k // cols) * (SIZE + pad + lab)
            sheet.paste(t, (x, y))
            d.text((x + 4, y + SIZE + 5), key, fill=(15, 23, 42))
        SHEET.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(SHEET)
        print(f"{SHEET.relative_to(ROOT)} · {sheet.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
