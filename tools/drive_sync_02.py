#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""02_전체_강의안_슬라이드 교체 — 로컬 파일을 같은 이름의 드라이브 파일에 --replace 로 덮고 MD5 를 대조한다.

    python3 tools/drive_sync_02.py --dry        # 무엇을 바꿀지 출력
    python3 tools/drive_sync_02.py --only 1-12  # 일부만
    python3 tools/drive_sync_02.py              # 전부
    python3 tools/drive_sync_02.py --verify     # 다시 MD5 만 대조
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

FOLDER = "1nPFqMIQLL6Ppw1_BwlyKlDBVg3P7k1p6"
ROOT = Path(__file__).resolve().parent.parent
LEC = ROOT / "assets" / "lecture"
BASE = "생성형AI_활용_역량_강화_전체강의안"

TARGETS = [f"slide_{i:02d}.png" for i in range(1, 36)] + [
    f"{BASE}.pptx",
    f"{BASE}_35장.pdf",
    f"{BASE}_30장.pdf",
    "lecture_deck.html",
]


def local_path(name: str) -> Path:
    if name == "lecture_deck.html":
        return ROOT / name
    return LEC / name


def md5(p: Path) -> str:
    h = hashlib.md5()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def gog_json(args: list[str]) -> dict:
    r = subprocess.run(["gog"] + args + ["--json"], capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    m = re.search(r'\{.*"ok".*\}', out, re.S)
    if not m:
        raise RuntimeError(out[-400:])
    return json.loads(m.group(0))


def folder_index() -> dict[str, dict]:
    d = gog_json(["--readonly", "drive", "ls", "--parent", FOLDER, "--max", "100"])
    files = d["data"]["files"] if "files" in d["data"] else d["data"]["result"]["files"]
    return {f["name"]: f for f in files}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()

    only = set()
    if a.only:
        for part in a.only.split(","):
            if "-" in part:
                lo, hi = part.split("-")
                only |= {f"slide_{i:02d}.png" for i in range(int(lo), int(hi) + 1)}
            else:
                only.add(part)

    idx = folder_index()
    todo = [n for n in TARGETS if (not only or n in only)]
    missing = [n for n in todo if n not in idx]
    if missing:
        print("드라이브에 없는 이름:", missing)

    ok, bad = 0, []
    for name in todo:
        src = local_path(name)
        if not src.exists():
            bad.append(f"{name} — 로컬 파일 없음")
            continue
        want = md5(src)
        rid = idx.get(name, {}).get("id")
        if a.dry:
            print(f"{name} → {'replace ' + rid if rid else 'create'}")
            continue
        if a.verify:
            if not rid:
                bad.append(f"{name} — 드라이브에 없음")
                continue
            d = gog_json(["--readonly", "drive", "get", rid, "--fields", "id,name,md5Checksum,size"])
            got = d["data"]["file"].get("md5Checksum", "")
            (print if got == want else bad.append)(f"{name}: {got}" if got == want else
                                                  f"{name} — MD5 불일치 drive={got} local={want}")
            ok += 1 if got == want else 0
            continue
        if rid:
            d = gog_json(["drive", "upload", str(src), "--replace", rid])
        else:
            d = gog_json(["drive", "upload", str(src), "--parent", FOLDER])
        new_id = (d.get("data", {}).get("file") or {}).get("id")
        g = gog_json(["--readonly", "drive", "get", new_id, "--fields", "id,name,md5Checksum,size"])
        got = g["data"]["file"].get("md5Checksum", "")
        if got == want:
            ok += 1
            print(f"✓ {name} {want}")
        else:
            bad.append(f"{name} — MD5 불일치 drive={got} local={want}")

    print(f"\n성공 {ok} · 문제 {len(bad)}")
    for b in bad:
        print("  -", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
