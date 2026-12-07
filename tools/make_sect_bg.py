#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""섹션 표지 배경 PNG 생성 — lecture_deck.html 의 `.sect` 배경을 1920×1080 으로 그대로 옮긴다.

덱 CSS:
  .sect{background:#0B1020}
  .sect::before{radial-gradient(90% 72% at 84% 2%, rgba(37,99,235,.32), transparent 60%),
                radial-gradient(60% 50% at 0% 100%, rgba(232,178,74,.08), transparent 60%)}

    python3 tools/make_sect_bg.py            # assets/lecture/sect-bg.png 갱신
    python3 tools/make_sect_bg.py --out x.png
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "lecture" / "sect-bg.png"

W, H = 1920, 1080
BASE = (0x0B, 0x10, 0x20)


def radial(xx, yy, cx, cy, rx, ry, rgb, alpha, stop=0.60):
    """CSS radial-gradient 와 같은 모양: 중심 alpha → stop 지점에서 0."""
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    a = np.clip(1.0 - d / stop, 0.0, 1.0) * alpha
    return np.array(rgb, dtype=float), a


# 덱 CSS 의 두 배경 — .sect / .cover
VARIANTS = {
    "sect": [
        # 90% 72% at 84% 2% — rgba(37,99,235,.32) → 60%
        dict(cx=0.84, cy=0.02, rx=0.90, ry=0.72, rgb=(37, 99, 235), alpha=0.32, stop=0.60),
        # 60% 50% at 0% 100% — rgba(232,178,74,.08) → 60%
        dict(cx=0.00, cy=1.00, rx=0.60, ry=0.50, rgb=(232, 178, 74), alpha=0.08, stop=0.60),
    ],
    "cover": [
        # 88% 66% at 86% 4% — rgba(37,99,235,.28) → 62%
        dict(cx=0.86, cy=0.04, rx=0.88, ry=0.66, rgb=(37, 99, 235), alpha=0.28, stop=0.62),
        # 70% 60% at 4% 100% — rgba(232,178,74,.10) → 60%
        dict(cx=0.04, cy=1.00, rx=0.70, ry=0.60, rgb=(232, 178, 74), alpha=0.10, stop=0.60),
    ],
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--variant", choices=sorted(VARIANTS), default="sect")
    a = ap.parse_args()

    yy, xx = np.mgrid[0:H, 0:W].astype(float)

    img = np.zeros((H, W, 3), dtype=float)
    img[:, :] = BASE

    for spec in VARIANTS[a.variant]:
        rgb, alpha = radial(xx, yy, spec["cx"] * W, spec["cy"] * H,
                            spec["rx"] * W, spec["ry"] * H,
                            spec["rgb"], spec["alpha"], spec["stop"])
        img = img * (1 - alpha[..., None]) + rgb * alpha[..., None]

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").save(out, optimize=True)
    print(f"{out} · {W}×{H} · {out.stat().st_size / 1024:.1f}KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
