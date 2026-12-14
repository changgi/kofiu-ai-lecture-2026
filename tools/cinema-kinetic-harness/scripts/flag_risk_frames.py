#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""flag_risk_frames.py — 영상에서 «사람이 꼭 눈으로 봐야 할 위험 프레임»만 골라 표시한다.

    python3 skills/frame-risk-flag/scripts/flag_risk_frames.py --video out/final.mp4 --out out/review
    python3 skills/frame-risk-flag/scripts/flag_risk_frames.py --video a.mp4 --gate --thumbs 4
    python3 skills/frame-risk-flag/scripts/flag_risk_frames.py --demo --out out/review   # 합성 영상으로 자체 시험

2026-12-14 창기님 지시 중 `kimjs3176-prog/patent-video-skill` 패턴을 옮긴 것.
그 스킬은 프레임 검수에서 **"사람이 꼭 눈으로 봐야 할 장면만 자동 플래그"** 했다. 전 프레임을
사람에게 보여주면 아무도 보지 않는다. 이 스크립트는 ffmpeg 신호로 위험 구간만 남긴다.

잡는 것 (P1 = 반드시 본다 · P2 = 보는 게 좋다 · INFO = 경계 안내)
  P1  freeze   1.2초 이상 정지/반복 프레임
  P1  black    0.3초 이상 검은 화면 (첫 0.2초·마지막 0.2초는 인트로/아웃트로로 보고 P2)
  P1  av_gap   영상·음성 길이 차 0.5초 초과 (소리 잘림·빈 꼬리)
  P1  loud     목표(-16 LUFS)에서 ±4 LUFS 초과 또는 true peak > -0.5 dBFS
  P2  aspect   16:9·9:16·4:5·1:1 이 아닌 화면비
  P2  odd      홀수 픽셀 폭·높이 (인코더·플랫폼에서 깨지기 쉽다)
  INFO edge    첫 0.5초·마지막 1.5초 — 제목·아웃트로 경계는 사람이 본다

--gate 는 P1 이 하나라도 있으면 종료 코드 1. P2·INFO 는 사람 판단 목록으로만 남긴다.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

VERSION = "1.0.0"
STD_RATIOS = {(16, 9), (9, 16), (4, 5), (1, 1)}
FREEZE_MIN = 1.2
BLACK_MIN = 0.3


def which(tool: str) -> str:
    p = shutil.which(tool)
    if not p:
        raise SystemExit(f"✗ {tool} 이 없습니다 — ffmpeg 를 설치하거나 PATH 에 넣는다")
    return p


def run(args: list[str], timeout: int = 300) -> tuple[int, str, str]:
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout, errors="replace")
    return p.returncode, p.stdout, p.stderr


def probe(video: Path) -> dict:
    rc, out, err = run([which("ffprobe"), "-v", "error", "-print_format", "json",
                        "-show_format", "-show_streams", str(video)])
    if rc != 0:
        raise SystemExit(f"✗ ffprobe 실패: {err[-500:]}")
    data = json.loads(out)
    streams = data.get("streams") or []
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not v:
        raise SystemExit("✗ 영상 스트림이 없습니다")
    num, den = (v.get("r_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    dur = float(data.get("format", {}).get("duration") or v.get("duration") or 0)
    return {
        "width": int(v.get("width") or 0), "height": int(v.get("height") or 0), "fps": round(fps, 3),
        "duration": round(dur, 3), "video_duration": round(float(v.get("duration") or dur), 3),
        "audio_duration": round(float(a.get("duration") or 0), 3) if a else None,
        "has_audio": bool(a), "size_bytes": int(data.get("format", {}).get("size") or 0),
        "codec": v.get("codec_name", ""),
    }


def ratio_of(w: int, h: int) -> tuple[int, int]:
    import math
    g = math.gcd(max(1, w), max(1, h))
    return (w // g, h // g)


def detect(video: Path, kind: str) -> str:
    if kind == "freeze":
        _, _, err = run([which("ffmpeg"), "-hide_banner", "-nostats", "-i", str(video), "-an",
                         "-vf", f"freezedetect=n=-60dB:d={FREEZE_MIN}", "-f", "null", "-"])
    elif kind == "black":
        _, _, err = run([which("ffmpeg"), "-hide_banner", "-nostats", "-i", str(video), "-an",
                         "-vf", f"blackdetect=d={BLACK_MIN}:pix_th=0.10", "-f", "null", "-"])
    elif kind == "loud":
        _, _, err = run([which("ffmpeg"), "-hide_banner", "-nostats", "-i", str(video), "-vn",
                         "-af", "ebur128=peak=true", "-f", "null", "-"])
    else:
        err = ""
    return err


def parse_freeze(err: str) -> list[dict]:
    starts = [float(x) for x in re.findall(r"lavfi\.freezedetect\.freeze_start:\s*([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"lavfi\.freezedetect\.freeze_end:\s*([\d.]+)", err)]
    durs = [float(x) for x in re.findall(r"lavfi\.freezedetect\.freeze_duration:\s*([\d.]+)", err)]
    out = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else s + (durs[i] if i < len(durs) else FREEZE_MIN)
        d = durs[i] if i < len(durs) else max(0.0, e - s)
        out.append({"code": "freeze", "severity": "P1", "start": round(s, 2), "end": round(e, 2),
                    "note": f"{d:.2f}초 정지/반복", "check": "반복 프레임이 의도인지, 컷이 멈춘 것인지 본다"})
    return out


def parse_black(err: str) -> list[dict]:
    out = []
    for s, e, d in re.findall(
            r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)", err):
        out.append({"code": "black", "severity": "P1", "start": round(float(s), 2), "end": round(float(e), 2),
                    "note": f"{float(d):.2f}초 검은 화면", "check": "검은 화면이 의도인지(전환), 인코딩 사고인지 본다"})
    return out


def parse_loud(err: str) -> dict:
    i = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", err)
    peak = re.findall(r"Peak:\s*(-?[\d.]+)\s*dBFS", err)
    return {"lufs": float(i[-1]) if i else None, "true_peak": float(peak[-1]) if peak else None}


def analyze(video: Path, target_lufs: float = -16.0) -> dict:
    pr = probe(video)
    flags: list[dict] = []
    flags += parse_freeze(detect(video, "freeze"))
    blacks = parse_black(detect(video, "black"))
    for b in blacks:  # 첫·마지막 0.2초의 검은 화면은 인트로/아웃트로일 수 있다
        if b["start"] <= 0.2 or b["end"] >= pr["duration"] - 0.2:
            b["severity"] = "P2"
            b["note"] += " (경계 — 인트로/아웃트로 여부 확인)"
    flags += blacks
    if pr["has_audio"] and pr["audio_duration"]:
        gap = abs(pr["audio_duration"] - pr["video_duration"])
        if gap > 0.5:
            flags.append({"code": "av_gap", "severity": "P1", "start": min(pr["audio_duration"], pr["video_duration"]),
                          "end": max(pr["audio_duration"], pr["video_duration"]),
                          "note": f"영상 {pr['video_duration']:.2f}s · 음성 {pr['audio_duration']:.2f}s (차 {gap:.2f}s)",
                          "check": "소리가 잘렸는지, 꼬리가 비었는지 듣는다"})
        loud = parse_loud(detect(video, "loud"))
        pr["loudness"] = loud
        if loud["lufs"] is not None and abs(loud["lufs"] - target_lufs) > 4:
            flags.append({"code": "loud", "severity": "P1", "start": 0, "end": pr["duration"],
                          "note": f"{loud['lufs']:.1f} LUFS (목표 {target_lufs:g})",
                          "check": "휴대폰 스피커로 한 번 들어 본다"})
        if loud["true_peak"] is not None and loud["true_peak"] > -0.5:
            flags.append({"code": "loud", "severity": "P1", "start": 0, "end": pr["duration"],
                          "note": f"true peak {loud['true_peak']:.1f} dBFS", "check": "찢어지는 소리(클리핑) 확인"})
    r = ratio_of(pr["width"], pr["height"])
    if r not in STD_RATIOS:
        flags.append({"code": "aspect", "severity": "P2", "start": 0, "end": pr["duration"],
                      "note": f"{pr['width']}×{pr['height']} ({r[0]}:{r[1]})",
                      "check": "플랫폼이 늘리거나 잘라내는 비율인지 확인"})
    if pr["width"] % 2 or pr["height"] % 2:
        flags.append({"code": "odd", "severity": "P2", "start": 0, "end": pr["duration"],
                      "note": f"홀수 픽셀 {pr['width']}×{pr['height']}", "check": "짝수로 다시 인코딩"})
    flags.append({"code": "edge", "severity": "INFO", "start": 0, "end": min(0.5, pr["duration"]),
                  "note": "첫 0.5초", "check": "첫 프레임에 제목·로고가 잘리지 않았는지"})
    if pr["duration"] > 0:
        flags.append({"code": "edge", "severity": "INFO", "start": max(0.0, pr["duration"] - 1.5),
                      "end": pr["duration"], "note": "마지막 1.5초",
                      "check": "아웃트로·페이드가 검정으로 끊기지 않는지"})

    flags.sort(key=lambda f: (f["start"], f["code"]))
    p1 = [f for f in flags if f["severity"] == "P1"]
    p2 = [f for f in flags if f["severity"] == "P2"]
    return {
        "engine": "frame-risk-flag", "version": VERSION,
        "generated": datetime.now().isoformat(timespec="seconds"),
        "video": str(video), "probe": pr,
        "analyzed": {"duration_s": pr["duration"], "fps": pr["fps"],
                     "frames_est": int(round(pr["duration"] * pr["fps"]))},
        "flags": flags,
        "counts": {"P1": len(p1), "P2": len(p2), "INFO": len(flags) - len(p1) - len(p2),
                   "flagged_seconds": round(sum(max(0.0, f["end"] - f["start"]) for f in p1), 2)},
        "verdict": "MUST-REVIEW" if p1 else ("CHECK" if p2 else "CLEAN"),
    }


def to_markdown(rep: dict) -> str:
    pr = rep["probe"]
    lines = [f"# 위험 프레임 검수 — {Path(rep['video']).name}", "",
             f"- {pr['width']}×{pr['height']} · {pr['fps']}fps · {pr['duration']:.2f}s · "
             f"{pr['codec']} · 분석 프레임 ≈ {rep['analyzed']['frames_est']:,}",
             f"- 판정 **{rep['verdict']}** · P1 {rep['counts']['P1']} · P2 {rep['counts']['P2']} · "
             f"P1 구간 합 {rep['counts']['flagged_seconds']}초(중복 포함)", "",
             "| 시각 | 코드 | 심각도 | 내용 | 무엇을 보나 |", "|---|---|---|---|---|"]
    for f in rep["flags"]:
        lines.append(f"| {f['start']:.2f}–{f['end']:.2f}s | {f['code']} | {f['severity']} | {f['note']} | {f['check']} |")
    lines += ["", "P1 만 반드시 본다. P2 는 여유가 있을 때, INFO 는 경계 안내다."]
    if rep.get("thumbs"):
        lines += ["", "## 스틸", ""] + [f"- `{t}`" for t in rep["thumbs"]]
    return "\n".join(lines)


def thumbs(video: Path, flags: list[dict], out: Path, n: int) -> list[str]:
    made = []
    picked = sorted([f for f in flags if f["severity"] in ("P1", "P2")],
                    key=lambda f: (f["severity"] != "P1", f["start"]))[:n]
    for i, f in enumerate(picked, 1):
        t = round((f["start"] + f["end"]) / 2, 2)
        p = out / f"flag-{i:02d}-{f['code']}-{t:.2f}s.jpg"
        rc, _, err = run([which("ffmpeg"), "-hide_banner", "-loglevel", "error", "-ss", str(t),
                          "-i", str(video), "-frames:v", "1", "-q:v", "3", "-y", str(p)], timeout=120)
        if rc == 0 and p.is_file():
            made.append(str(p))
    return made


def make_demo(out: Path) -> Path:
    """검은 화면 0.8초 + 움직임 1.2초 + 정지 1.6초 (320×240, 소리 4초) — 위험이 실제로 잡히는지."""
    out.mkdir(parents=True, exist_ok=True)
    dst = out / "demo-risk.mp4"
    cmd = [which("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
           "-f", "lavfi", "-i", "color=c=black:s=320x240:d=0.8:r=30",
           "-f", "lavfi", "-i", "testsrc2=s=320x240:d=1.2:r=30",
           "-f", "lavfi", "-i", "sine=frequency=440:duration=4.0",
           "-filter_complex",
           "[1:v]tpad=stop_mode=clone:stop_duration=1.6[v1];[0:v][v1]concat=n=2:v=1:a=0,format=yuv420p[v]",
           "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "ultrafast",
           "-c:a", "aac", "-b:a", "96k", str(dst)]
    rc, _, err = run(cmd, timeout=180)
    if rc != 0 or not dst.is_file():
        raise SystemExit(f"✗ 데모 영상 생성 실패: {err[-400:]}")
    return dst


def main(argv=None) -> int:  # noqa: ANN001
    ap = argparse.ArgumentParser(description="영상 위험 프레임만 자동 플래그 (ffmpeg)")
    ap.add_argument("--video", default=None)
    ap.add_argument("--out", default=None, help="산출 폴더(JSON·MD·스틸)")
    ap.add_argument("--gate", action="store_true", help="P1 이 있으면 종료 코드 1")
    ap.add_argument("--thumbs", type=int, default=0, help="위험 구간 스틸 장수")
    ap.add_argument("--target-lufs", type=float, default=-16.0)
    ap.add_argument("--json", default=None)
    ap.add_argument("--md", default=None)
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args(argv)

    if args.demo:
        out = Path(args.out or ".")
        video = make_demo(out)
        args.video = str(video)
        args.thumbs = args.thumbs or 3
        if not args.out:
            args.out = str(out)
    if not args.video:
        print("✗ --video 또는 --demo 가 필요합니다")
        return 2
    video = Path(args.video)
    if not video.is_file():
        print(f"✗ 영상이 없습니다: {video}")
        return 2

    rep = analyze(video, args.target_lufs)
    out = Path(args.out) if args.out else video.parent
    out.mkdir(parents=True, exist_ok=True)
    if args.thumbs:
        rep["thumbs"] = thumbs(video, rep["flags"], out, args.thumbs)

    print(to_markdown(rep))
    jp = Path(args.json) if args.json else out / "flagged-scenes.json"
    mp = Path(args.md) if args.md else out / "flagged-checklist.md"
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(to_markdown(rep) + "\n", encoding="utf-8")
    print(f"\nJSON → {jp}\nMD → {mp}")

    if args.demo:
        ok = any(f["code"] == "freeze" for f in rep["flags"]) and any(f["code"] == "black" for f in rep["flags"])
        print(f"\n자체 시험: 합성 영상에서 freeze·black 검출 {'OK' if ok else '실패'}")
        return 0 if ok else 1
    if args.gate and rep["counts"]["P1"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
