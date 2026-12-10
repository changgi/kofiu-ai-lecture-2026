#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_data_scenes.py — cinema-kinetic v2.4 data scene 프리셋 자기검증 (16항목)

  python3 tests/verify_data_scenes.py            # 렌더 없이 씬·스펙·픽셀 검증
  python3 tests/verify_data_scenes.py --render   # 18초 데모 실제 렌더 + ffprobe 6/6 까지

검증
  · SCENES 4종 · 프리셋 스펙 검사 · 잘못된 스펙 거부(주석 라벨/좌표/비교 라벨)
  · data-storytelling: 검은 캔버스 + 격자 + 연도/램프가 실제로 그려짐(픽셀)
  · annotated-reveal: 시간에 따라 주석이 하나씩 켜짐(스태거) · 4개 상자 테두리 좌표
  · dual-compare: 좌/우가 다른 출처 · 분할선·델타 칩이 accent 색으로 그려짐
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(KIT, "scripts"))

import data_scenes as ds  # noqa: E402

ACCENT = ds.ACCENT


def font_fn(size, bold=True):
    from PIL import ImageFont
    for p in ("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
              "/usr/share/fonts/opentype/noto/NotoSansCJKkr-Bold.otf",
              "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def count_accent(img, box=None):
    reg = img.crop(box) if box else img
    px = reg.convert("RGBA").load()
    n = 0
    for y in range(0, reg.height, 2):
        for x in range(0, reg.width, 2):
            r, g, b, a = px[x, y]
            if a > 60 and abs(r - ACCENT[0]) < 40 and abs(g - ACCENT[1]) < 40 and abs(b - ACCENT[2]) < 60:
                n += 1
    return n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args(argv)
    res = []

    def check(name, cond, extra=""):
        res.append(bool(cond))
        print(f"[{'PASS' if cond else 'FAIL'}] {name} {extra}")

    W, H = 1280, 720
    check("scenes_are_4", len(ds.SCENES) == 4, str(ds.SCENES))
    check("drawers_match_scenes", set(ds.DRAWERS) == set(ds.SCENES) - {"kinetic"})

    preset_path = os.path.join(KIT, "presets", "data-storytelling.json")
    spec = json.load(open(preset_path, encoding="utf-8"))
    try:
        ds.validate_spec(spec)
        check("preset_spec_valid", True, f"{len(spec['cards'])} cards")
    except ValueError as exc:
        check("preset_spec_valid", False, str(exc)[:120])
    check("preset_has_all_three_scenes",
          {"data-storytelling", "annotated-reveal", "dual-compare"} <= {c.get("scene") for c in spec["cards"]})

    bad_cases = {
        "missing_annotation_label": {"cards": [{"scene": "annotated-reveal", "start": 0, "end": 1, "stage_image": "a.png",
                                                "annotations": [{"x": 0.1, "y": 0.1, "w": 0.1, "h": 0.1}]}]},
        "coord_out_of_range": {"cards": [{"scene": "annotated-reveal", "start": 0, "end": 1, "stage_image": "a.png",
                                          "annotations": [{"x": 140, "y": 0.1, "w": 0.1, "h": 0.1, "label": "l"}]}]},
        "compare_without_label": {"cards": [{"scene": "dual-compare", "start": 0, "end": 1, "sources": {"a": {}, "b": {"label": "b"}}}]},
        "unknown_scene": {"cards": [{"scene": "parallax-3d", "start": 0, "end": 1}]},
        "bad_duration": {"cards": [{"scene": "data-storytelling", "year": "2025", "start": 5, "end": 5}]},
    }
    for name, bad in bad_cases.items():
        try:
            ds.validate_spec(bad)
            check(f"rejects::{name}", False, "(거부하지 못함)")
        except ValueError:
            check(f"rejects::{name}", True)

    tmp = os.path.join(KIT, "examples", "data-scenes", "_demo")
    os.makedirs(tmp, exist_ok=True)
    sat = os.path.join(tmp, "satellite.png")
    grd = os.path.join(tmp, "ground.png")
    if not (os.path.exists(sat) and os.path.exists(grd)):
        subprocess.run([sys.executable, os.path.join(KIT, "examples", "data-scenes", "make_demo.py"), "--keep"],
                       check=True, stdout=subprocess.DEVNULL)

    # --- data-storytelling
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    card = spec["cards"][0]
    f1 = ds.draw_data_storytelling(ov, card, 1.0, W, H, font_fn)
    check("data_storytelling_size", f1.size == (W, H) and f1.mode == "RGBA")
    check("data_storytelling_canvas_opaque", f1.getpixel((5, 5))[3] > 200)
    check("data_storytelling_accent", count_accent(f1) > 30, f"accent px {count_accent(f1)}")
    # 격자: 빈 영역(중앙 하단)에 어두운 회색 선이 있어야 한다
    check("data_storytelling_grid", sum(1 for x in range(0, W, 80) if f1.getpixel((x, 600))[:3] != f1.getpixel((x + 8, 600))[:3]) > 3)

    # --- annotated-reveal
    card = dict(spec["cards"][2])
    card["stage_image"] = grd
    for a in card["annotations"]:
        a["inset"] = os.path.join(tmp, "crop.png")
    early = ds.draw_annotated_reveal(Image.new("RGBA", (W, H), (0, 0, 0, 0)), card, 0.05, W, H, font_fn, tmp)
    late = ds.draw_annotated_reveal(Image.new("RGBA", (W, H), (0, 0, 0, 0)), card, 3.0, W, H, font_fn, tmp)
    check("annotated_stagger_early_fewer", count_accent(early) < count_accent(late),
          f"{count_accent(early)} < {count_accent(late)}")
    check("annotated_all_boxes_drawn",
          all(count_accent(late, box=(int(a["x"] * W) - 4, int(a["y"] * H) - 4, int((a["x"] + a["w"]) * W) + 4, int((a["y"] + a["h"]) * H) + 4)) > 0
              for a in card["annotations"]))
    check("annotated_base_image_present", late.getpixel((W - 10, H - 10))[3] > 200)

    # --- dual-compare
    card = dict(spec["cards"][3])
    card["sources"] = {"a": {"label": "위성", "image": sat}, "b": {"label": "현장", "image": grd}}
    cmp_img = ds.draw_dual_compare(Image.new("RGBA", (W, H), (0, 0, 0, 0)), card, 2.0, W, H, font_fn, tmp)

    def avg(im, box):
        r = im.crop(box).convert("L").resize((32, 18))
        px = list(r.getdata())
        return sum(px) / len(px)

    check("dual_compare_sides_differ", abs(avg(cmp_img, (0, 0, 600, H)) - avg(cmp_img, (680, 0, W, H))) > 3,
          f"{avg(cmp_img, (0,0,600,H)):.1f} vs {avg(cmp_img, (680,0,W,H)):.1f}")
    check("dual_compare_accent_divider", count_accent(cmp_img, (int(W * 0.5) - 6, 0, int(W * 0.5) + 6, H)) > 20)
    check("dual_compare_delta_chip", count_accent(cmp_img, (0, 40, W, 140)) > 20)

    if args.render:
        r = subprocess.run([sys.executable, os.path.join(KIT, "examples", "data-scenes", "make_demo.py")],
                           capture_output=True, text=True)
        out = (r.stdout or "") + (r.stderr or "")
        check("demo_render_pass", r.returncode == 0 and "RESULT PASS" in out, out.strip().splitlines()[-1][:90] if out.strip() else "")
        check("demo_verify_6_of_6", out.count("[PASS]") >= 6)

    print(f"\n{sum(res)}/{len(res)} PASS")
    return 0 if all(res) else 1


if __name__ == "__main__":
    sys.exit(main())
