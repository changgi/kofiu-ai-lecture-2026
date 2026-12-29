#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""02_전체_강의안_슬라이드 교체 — 로컬 파일을 같은 이름의 드라이브 파일에 --replace 로 덮고 MD5 를 대조한다.

39장 체제(2026-12-19) 기준.

    python3 tools/drive_sync_02.py --dry        # 무엇을 바꿀지 출력
    python3 tools/drive_sync_02.py --only 1-12  # 일부만
    python3 tools/drive_sync_02.py              # 전부
    python3 tools/drive_sync_02.py --verify     # 다시 MD5 만 대조
    python3 tools/drive_sync_02.py --presenter  # presenter 폴더 3종
    python3 tools/drive_sync_02.py --prune --dry     # 옛 장수 PDF 삭제 예고
    python3 tools/drive_sync_02.py --prune           # 옛 장수 PDF 휴지통 이동
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

FOLDER = "1nPFqMIQLL6Ppw1_BwlyKlDBVg3P7k1p6"
PRESENTER_FOLDER = "1bTF62kmi1-Q1KFzVdBtx3gq5z9jrjtY7"
ROOT = Path(__file__).resolve().parent.parent
LEC = ROOT / "assets" / "lecture"
DOCS = ROOT / "assets" / "docs"
BASE = "생성형AI_활용_역량_강화_전체강의안"
SLIDES = 39

TARGETS = [f"slide_{i:02d}.png" for i in range(1, SLIDES + 1)] + [
    f"{BASE}.pptx",
    f"{BASE}_{SLIDES}장.pdf",
    f"{BASE}_34장.pdf",
    "lecture_deck.html",
    "120분_강연_큐시트.pdf",
]

PRESENTER = ["index.html", "deck-data.js", "cuesheet-data.js"]

# 39장 체제에서 더 이상 쓰지 않는 옛 산출물(휴지통 이동)
STALE = [f"{BASE}_30장.pdf", f"{BASE}_35장.pdf", f"{BASE}_37장.pdf", f"{BASE}_32장.pdf"]


def local_path(name: str) -> Path:
    if name == "lecture_deck.html":
        return ROOT / name
    if name == "120분_강연_큐시트.pdf":
        return DOCS / name
    if name in PRESENTER:
        return ROOT / "presenter" / name
    return LEC / name


def md5(p: Path) -> str:
    h = hashlib.md5()  # nextsast:ignore KR-GOV-KISA-2-04-CRYPTO-001,KR-GOV-KISA-2-01-CRYPTO-WEAK,ULTRA-CRYPTO-001 — 드라이브 동기화 파일 지문용 md5 — 비밀번호·인증 용도 아님
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def gog_json(args: list[str], retries: int = 5) -> dict:
    """gog 호출 + rate_limited 백오프 재시도. 재시도해도 결과는 실제 상태로 확인한다."""
    delay = 20
    for attempt in range(retries):
        r = subprocess.run(["gog"] + args + ["--json"], capture_output=True, text=True)
        out = (r.stdout or "") + (r.stderr or "")
        m = re.search(r'\{.*"ok".*\}', out, re.S)
        if not m:
            raise RuntimeError(out[-400:])
        d = json.loads(m.group(0))
        if d.get("code") == "rate_limited" and attempt < retries - 1:
            print(f"  … rate limited, {delay}s 후 재시도", flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 90)
            continue
        return d
    return d


def folder_index(folder: str) -> dict[str, dict]:
    d = gog_json(["--readonly", "drive", "ls", "--parent", folder, "--max", "100"])
    files = d["data"]["files"] if "files" in d["data"] else d["data"]["result"]["files"]
    return {f["name"]: f for f in files}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--presenter", action="store_true")
    ap.add_argument("--prune", action="store_true")
    ap.add_argument("--no-verify-each", dest="verify_each", action="store_false", default=True)
    a = ap.parse_args()

    only = set()
    if a.only:
        for part in a.only.split(","):
            if "-" in part:
                lo, hi = part.split("-")
                only |= {f"slide_{i:02d}.png" for i in range(int(lo), int(hi) + 1)}
            else:
                only.add(part)

    folder = PRESENTER_FOLDER if a.presenter else FOLDER
    pool = PRESENTER if a.presenter else TARGETS
    idx = folder_index(folder)

    if a.prune:
        for name in STALE:
            f = idx.get(name)
            if not f:
                print(f"- {name}: 드라이브에 없음(이미 정리됨)")
                continue
            if a.dry:
                print(f"trash {name} id={f['id']} size={f.get('size')}")
                continue
            gog_json(["drive", "delete", f["id"], "--force"])
            print(f"🗑 {name} → 휴지통 (id={f['id']})")
        return 0 if not a.dry else 0

    todo = [n for n in pool if (not only or n in only)]
    missing = [n for n in todo if n not in idx]
    if missing:
        print("드라이브에 없는 이름(신규 업로드):", missing)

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
            if got == want:
                ok += 1
                print(f"✓ {name}: {got}")
            else:
                bad.append(f"{name} — MD5 불일치 drive={got} local={want}")
            continue
        if rid:
            d = gog_json(["drive", "upload", str(src), "--replace", rid])
        else:
            d = gog_json(["drive", "upload", str(src), "--parent", folder])
        new_id = (d.get("data", {}).get("file") or {}).get("id")
        if not d.get("ok"):
            bad.append(f"{name} — 업로드 실패 code={d.get('code')}")
            continue
        if a.verify_each:
            g = gog_json(["--readonly", "drive", "get", new_id, "--fields", "id,name,md5Checksum,size"])
            got = (g.get("data", {}).get("file") or {}).get("md5Checksum", "")
            if got == want:
                ok += 1
                print(f"✓ {name} {want}", flush=True)
            else:
                bad.append(f"{name} — MD5 불일치 drive={got} local={want}")
        else:
            ok += 1
            print(f"↑ {name} id={new_id} {want}", flush=True)
        time.sleep(6)

    print(f"\n성공 {ok} · 문제 {len(bad)}")
    for b in bad:
        print("  -", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
