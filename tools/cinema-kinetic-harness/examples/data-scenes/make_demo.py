#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_demo.py — data-storytelling 씬 프리셋 18초 데모를 실제로 렌더한다.

  python3 examples/data-scenes/make_demo.py            # 자산 생성 → 무음 렌더 → ffprobe 6항목 검증
  python3 examples/data-scenes/make_demo.py --keep     # 중간 산출물 유지

기사 사진은 쓰지 않는다(저작권). 밤하늘·위성지도·지상 관측을 절차적으로 그린 합성 이미지와,
그 이미지에서 만든 3개 클립(켄번즈)만 쓴다 — 파이프라인 검증이 목적이다.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(os.path.dirname(HERE))
W, H = 1280, 720
random.seed(1210)  # nextsast:ignore ULTRA-CRYPTO-006 — 데모 영상용 난수 데이터 생성(재현 시드) — 보안 난수 아님


def satellite(path):
    im = Image.new("RGB", (W, H), (4, 4, 10))
    d = ImageDraw.Draw(im)
    pts = []
    for i in range(0, 361, 3):
        a = math.radians(i)
        r = 150 + 40 * math.sin(3.1 * a) + 20 * math.cos(7 * a)
        pts.append((W / 2 + r * 1.7 * math.cos(a), H / 2 + r * math.sin(a)))
    d.polygon(pts, fill=(18, 28, 50))
    for _ in range(2200):
        x, y = random.gauss(W / 2, 240), random.gauss(H / 2, 130)
        if 0 < x < W and 0 < y < H:
            r = random.random()  # nextsast:ignore KR-GOV-KISA-2-09-RAND-001,KR-GOV-KISA-2-03-RAND-WEAK — 데모 영상용 난수 데이터 생성(재현 시드) — 보안 난수 아님
            col = (250, 240, 170) if r > 0.85 else ((150, 226, 226) if r > 0.5 else (60, 120, 170))
            d.point((x, y), fill=col)
    im.filter(ImageFilter.GaussianBlur(1.0)).save(path)


def ground(path):
    im = Image.new("RGB", (W, H), (3, 4, 8))
    d = ImageDraw.Draw(im)
    d.rectangle([0, H * 0.60, W, H], fill=(8, 12, 20))
    for i in range(7):
        x = 80 + i * 180
        for r in range(200, 0, -5):
            a = max(0.0, 1 - r / 200) ** 2
            d.ellipse([x - r, H * 0.58 - r * 0.8, x + r, H * 0.58 + r * 0.8],
                      fill=(int(210 * a), int(150 * a), int(70 * a)))
        d.rectangle([x - 4, int(H * 0.58), x + 4, H], fill=(28, 30, 36))
    im.filter(ImageFilter.GaussianBlur(3)).save(path)


def crop(path):
    im = Image.new("RGB", (240, 180), (10, 12, 18))
    d = ImageDraw.Draw(im)
    for r in range(110, 0, -3):
        a = max(0.0, 1 - r / 110) ** 2
        d.ellipse([120 - r, 90 - r * 0.7, 120 + r, 90 + r * 0.7],
                  fill=(int(240 * a), int(170 * a), int(80 * a)))
    d.rectangle([112, 90, 128, 180], fill=(30, 32, 40))
    im.save(path)


def kenburns(img, out, dur=6, zoom=1.10):
    """정지 이미지 → 천천히 확대되는 클립 (B-roll 대체)."""
    frames = int(dur * 30)
    subprocess.run([
        "ffmpeg", "-y", "-loop", "1", "-i", img, "-t", str(dur),
        "-vf", f"scale=1920:-2,zoompan=z='min(zoom+0.0009,{zoom})':d={frames}:s={W}x{H}:fps=30,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", out,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def bgm(path, dur=18):
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"sine=frequency=70:duration={dur}:sample_rate=44100",
        "-af", "volume=0.12,afade=t=in:st=0:d=1,afade=t=out:st={}:d=2".format(dur - 2),
        "-ac", "2", "-c:a", "pcm_s16le", path,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args(argv)

    work = os.path.join(HERE, "_demo")
    os.makedirs(work, exist_ok=True)
    sat, grd, crp = (os.path.join(work, n) for n in ("satellite.png", "ground.png", "crop.png"))
    satellite(sat)
    ground(grd)
    crop(crp)
    for name, src in (("open", sat), ("mid", grd), ("close", sat)):
        kenburns(src, os.path.join(work, f"{name}.mp4"))
    bgm(os.path.join(work, "bgm.wav"))

    spec = os.path.join(KIT, "presets", "data-storytelling.json")
    out = os.path.join(work, "demo-data-storytelling.mp4")
    cmd = [sys.executable, os.path.join(KIT, "scripts", "build_cinema_kinetic.py"),
           "--spec", spec, "--out", out, "--assets-root", work, "--no-narration"]
    print("BUILD", " ".join(cmd[-6:]))
    subprocess.run(cmd, check=True)

    ver = subprocess.run([sys.executable, os.path.join(KIT, "tests", "verify_cinema_kinetic.py"),
                          "--video", out, "--spec", spec], capture_output=True, text=True)
    print(ver.stdout.strip())
    ok = ver.returncode == 0 and os.path.getsize(out) > 10000
    print(f"RESULT {'PASS' if ok else 'FAIL'} · {out} · {os.path.getsize(out)//1024}KB")
    if not args.keep:
        for f in ("open.mp4", "mid.mp4", "close.mp4", "bgm.wav"):
            try:
                os.remove(os.path.join(work, f))
            except OSError:
                pass
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
