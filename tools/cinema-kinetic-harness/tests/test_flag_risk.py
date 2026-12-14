#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""frame-risk-flag 회귀 시험 — 실제 ffmpeg 로 합성 영상을 만들어 위험 구간을 잡는지 본다."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "tools/cinema-kinetic-harness/scripts/flag_risk_frames.py"
PY = sys.executable
FFMPEG = shutil.which("ffmpeg")


def run(*args, timeout=280):
    return subprocess.run([PY, str(SCRIPT), *map(str, args)], capture_output=True, text=True, timeout=timeout)


@unittest.skipIf(not FFMPEG, "ffmpeg 없음 — 이 시험은 실제 인코딩이 필요하다")
class FrameRiskTest(unittest.TestCase):
    def test_demo_flags_freeze_and_black(self):
        with tempfile.TemporaryDirectory() as td:
            p = run("--demo", "--out", td, "--thumbs", "2")
            self.assertEqual(p.returncode, 0, p.stdout[-2000:] + p.stderr[-800:])
            rep = json.loads((Path(td) / "flagged-scenes.json").read_text(encoding="utf-8"))
            codes = {f["code"] for f in rep["flags"]}
            self.assertIn("freeze", codes)
            self.assertIn("black", codes)
            self.assertEqual(rep["verdict"], "MUST-REVIEW")
            self.assertTrue((Path(td) / "flagged-checklist.md").is_file())
            self.assertTrue(list(Path(td).glob("flag-*.jpg")), "스틸이 만들어지지 않음")
            self.assertTrue(rep["thumbs"])

    def test_gate_fails_on_p1(self):
        with tempfile.TemporaryDirectory() as td:
            run("--demo", "--out", td)
            video = Path(td) / "demo-risk.mp4"
            self.assertEqual(run("--video", video, "--out", td, "--gate").returncode, 1)

    def test_clean_video_passes(self):
        with tempfile.TemporaryDirectory() as td:
            v = Path(td) / "clean.mp4"
            cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
                   "-f", "lavfi", "-i", "testsrc2=s=320x180:d=2:r=30",
                   "-f", "lavfi", "-i", "sine=frequency=660:duration=2",
                   "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                   "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-b:a", "96k", "-shortest", str(v)]
            rc = subprocess.run(cmd, capture_output=True, text=True).returncode
            self.assertEqual(rc, 0)
            p = run("--video", v, "--out", td, "--gate")
            rep = json.loads((Path(td) / "flagged-scenes.json").read_text(encoding="utf-8"))
            self.assertEqual(rep["counts"]["P1"], 0, [f for f in rep["flags"] if f["severity"] == "P1"])
            self.assertEqual(p.returncode, 0)

    def test_av_gap_is_flagged(self):
        with tempfile.TemporaryDirectory() as td:
            v = Path(td) / "gap.mp4"
            cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
                   "-f", "lavfi", "-i", "testsrc2=s=320x180:d=2:r=30",
                   "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
                   "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-b:a", "96k", str(v)]
            self.assertEqual(subprocess.run(cmd, capture_output=True, text=True).returncode, 0)
            run("--video", v, "--out", td)
            rep = json.loads((Path(td) / "flagged-scenes.json").read_text(encoding="utf-8"))
            self.assertIn("av_gap", {f["code"] for f in rep["flags"]})

    def test_missing_video(self):
        self.assertEqual(run("--video", "/no/such.mp4").returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
