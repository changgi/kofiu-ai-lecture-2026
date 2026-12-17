#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""타 기관 프리셋 4종 빌드 — agency-presets/*.json → 화면용 JS · 배포용 agency_profile.json

    python3 tools/build_agency_presets.py            # JS·profile 파일 생성 (+ 기대값 재계산)
    python3 tools/build_agency_presets.py --check    # 생성물이 최신인지 확인만 (다르면 exit 1)
    python3 tools/build_agency_presets.py --no-recalc  # 기대값은 그대로 두고 파일만 생성

만드는 것
  agency-presets/<key>.profile.json      CLI 에 그대로 넘기는 agency_profile.json (열 매핑 + thresholds)
  harness/assets/agency-presets.js       브라우저 1클릭 프리셋 데이터 (window.KOFIU_AGENCY_PRESETS)

기대값(expected)은 실제 CLI(kofiu_analyze.py)를 돌려 채운다 — 화면·CLI·테스트가 같은 숫자를 본다.
CLI 위치는 기본 ../kofiu-harness 이고 --harness 로 바꿀 수 있다.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRESETS = os.path.join(ROOT, "agency-presets")
JS_OUT = os.path.join(ROOT, "harness", "assets", "agency-presets.js")
KEYS = ("kofiu", "customs", "ftc", "kamco")


def load(key: str) -> dict:
    with open(os.path.join(PRESETS, f"{key}.json"), encoding="utf-8") as f:
        return json.load(f)


def profile_payload(p: dict) -> dict:
    """CLI 가 읽는 agency_profile.json — 열 매핑 + thresholds + 실행 명령."""
    prof = dict(p["profile"])
    prof["thresholds"] = p["thresholds"]
    prof["_프리셋"] = {
        "agency": p["agency"],
        "key": p["key"],
        "cli": p["cli"],
        "source": "kofiu.archives.ai.kr/harness/#analyzer — 타 기관 1분 체험",
    }
    return prof


def write_profile_files() -> None:
    for key in KEYS:
        p = load(key)
        path = os.path.join(PRESETS, f"{key}.profile.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(profile_payload(p), f, ensure_ascii=False, indent=2)
            f.write("\n")


def js_source(presets: dict[str, dict]) -> str:
    body = json.dumps(presets, ensure_ascii=False, indent=1)
    return (
        "/*!\n"
        " * agency-presets.js — 타 기관 1클릭 체험 프리셋 (금융정보분석원 · 관세청 · 공정거래위원회 · 한국자산관리공사)\n"
        " * ---------------------------------------------------------------\n"
        " * 자동 생성 파일입니다. 고칠 때는 agency-presets/<key>.json 을 고치고\n"
        " *   python3 tools/build_agency_presets.py\n"
        " * 를 다시 실행하세요. 화면(agency-lenses.js)이 이 데이터로 표본·임계치·기대 경보를\n"
        " * 한 번에 바꿉니다. 서버 전송은 없습니다 — 파일은 이 브라우저 메모리에서만 읽습니다.\n"
        " */\n"
        "window.KOFIU_AGENCY_PRESETS = " + body + ";\n"
    )


def run_cli(harness: str, key: str, p: dict) -> dict:
    """프리셋 그대로 CLI 를 돌려 tx·경보 수·위험도·규칙 분포를 얻는다."""
    import tempfile
    prof = os.path.join(PRESETS, f"{key}.profile.json")
    if key == "kofiu":
        args = [sys.executable, os.path.join(harness, "scripts", "kofiu_analyze.py"),
                "--input", os.path.join(ROOT, "practice"), "--out", "", "--quiet"]
        env_prof = None
        rules = None
    else:
        args = [sys.executable, os.path.join(harness, "scripts", "kofiu_analyze.py"),
                "--input", os.path.join(ROOT, os.path.dirname(p["files"][0])), "--out", "", "--quiet"]
        env_prof = prof
        rules = prof
    out = tempfile.mkdtemp(prefix=f"agpre_{key}_")
    args[args.index("--out") + 1] = out
    if rules:
        args += ["--rules", rules]
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    env.pop("KOFIU_AGENCY_PROFILE", None)
    if env_prof:
        env["KOFIU_AGENCY_PROFILE"] = env_prof
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if r.returncode != 0:
        raise SystemExit(f"[build] {key} CLI 실패:\n{r.stderr[-1200:]}")
    alerts = json.load(open(os.path.join(out, "alerts.json"), encoding="utf-8"))
    summary = json.load(open(os.path.join(out, "summary.json"), encoding="utf-8"))
    by_rule: dict[str, int] = {}
    for a in alerts:
        by_rule[a["rule"]] = by_rule.get(a["rule"], 0) + 1
    meta = summary.get("meta") or {}
    tx = meta.get("transactions") or summary.get("transactions") or summary.get("total_transactions")
    if tx is None:  # 판본에 따라 키가 다르다 — 파일별 rows_kept 합으로 대체
        tx = sum(int(f.get("rows_kept") or 0) for f in summary.get("files", []))
    return {
        "tx": int(tx),
        "alerts": len(alerts),
        "score": int((summary.get("risk") or {}).get("score") or 0),
        "by_rule": dict(sorted(by_rule.items())),
    }


def recalc(harness: str) -> None:
    for key in KEYS:
        p = load(key)
        got = run_cli(harness, key, p)
        old = p.get("expected") or {}
        p["expected"] = got
        if old != got:
            with open(os.path.join(PRESETS, f"{key}.json"), "w", encoding="utf-8") as f:
                json.dump(p, f, ensure_ascii=False, indent=2)
                f.write("\n")
            print(f"  ✓ {key}: expected 갱신 → {got}")
        else:
            print(f"  ✓ {key}: expected 그대로 → {got}")


def js_presets() -> dict[str, dict]:
    """화면에 넣을 프리셋 — 표본 표(data)를 함께 넣어 네트워크 없이도 1클릭 전환이 된다."""
    out = {}
    for key in KEYS:
        p = load(key)
        p["data"] = [{"name": os.path.basename(f), "rows": sheet_rows(os.path.join(ROOT, f))}
                     for f in p.get("files", []) if os.path.exists(os.path.join(ROOT, f))]
        out[key] = p
    return out


def sheet_rows(path: str) -> list[list]:
    """엑셀 첫 시트 → AOA(행 배열). 화면 분석기가 그대로 읽는다 — 파일과 같은 값."""
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    ws = wb[wb.sheetnames[0]]
    out = []
    for row in ws.iter_rows(values_only=True):
        line = []
        for v in row:
            if isinstance(v, datetime):
                line.append(v.strftime("%Y-%m-%d %H:%M"))
            elif v is None:
                line.append("")
            else:
                line.append(v)
        out.append(line)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="타 기관 프리셋 빌드")
    ap.add_argument("--check", action="store_true", help="생성물이 최신인지 확인만")
    ap.add_argument("--no-recalc", action="store_true", help="기대값 재계산 생략")
    ap.add_argument("--harness", default=os.path.join(os.path.dirname(ROOT), "kofiu-harness"),
                    help="kofiu-harness 경로 (CLI 재계산용)")
    args = ap.parse_args()

    if args.check:
        want_js = js_source(js_presets())
        cur = open(JS_OUT, encoding="utf-8").read() if os.path.exists(JS_OUT) else ""
        ok = want_js == cur
        prof_ok = True
        for key in KEYS:
            path = os.path.join(PRESETS, f"{key}.profile.json")
            want = json.dumps(profile_payload(load(key)), ensure_ascii=False, indent=2) + "\n"
            got = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
            prof_ok = prof_ok and want == got
            print(f"  {'✓' if want == got else '✗'} {key}.profile.json")
        print(f"  {'✓' if ok else '✗'} harness/assets/agency-presets.js")
        return 0 if (ok and prof_ok) else 1

    write_profile_files()
    print("  ✓ agency-presets/*.profile.json")
    if not args.no_recalc:
        if not os.path.isdir(os.path.join(args.harness, "scripts")):
            print(f"  ! CLI 없음({args.harness}) — 기대값 재계산 생략")
        else:
            recalc(args.harness)
    with open(JS_OUT, "w", encoding="utf-8") as f:
        f.write(js_source(js_presets()))
    print(f"  ✓ {os.path.relpath(JS_OUT, ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
