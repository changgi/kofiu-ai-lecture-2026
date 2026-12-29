#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_code_csprng.py — 발급 코드(이수 확인서·적용 계획서·자가진단 결과서)가 CSPRNG 로 만들어지는지 검사한다.

배경: 2026-12-21 전에는 `harness/assets/{cert,plan,diagnose}.js` 가
`Math.random().toString(36).slice(2, 6)`(4자리 ≈ 21비트)로 발급 코드를 만들었다.
Boneh–Shoup 《응용 암호학》 §3.10 — 비밀·자격 증명의 난수는 CSPRNG 여야 한다.
이제 `crypto.getRandomValues` 로 8자리(base36 대문자 · 전체 16자)를 뽑고
252 이상 바이트는 버려 글자별 편향을 없앤다.

  python3 scripts/verify_code_csprng.py

검사
  ① 정적 — 3개 생성기에 `Math.random` 0건 · `getRandomValues` 호출 · `codeChars(8)` 사용
  ② 재현 — 가짜 CSPRNG 바이트(255·252 는 버림)를 넣으면 `[CPD]YYMMDD-01234567` 가 나온다
  ③ Math.random 금지 — `Math.random` 이 던지도록 바꿔도 발급 코드가 정상으로 나온다
  ④ 형식 — `[CPD]YYMMDD-[0-9A-Z]{8}` (전체 16자)
  ⑤ 충돌 — 1,500일치 코드를 실 CSPRNG 로 뽑아 전부 다르다(같은 코드 0건)
  ⑥ 같은 날 고정 — 하루 안에서는 다시 불러도 같은 코드(기존 동작 유지)
  ⑦ 폴백 — crypto 가 없는 구형 브라우저에서도 발급이 막히지 않는다(형식은 같다)

Node 가 없으면 ②~⑦ 은 건너뛰고 ① 만 본다(정적 검사로는 언제나 잡는다).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ASSETS = os.path.join(ROOT, "harness", "assets")
TARGETS = [
    ("cert.js", "KOFIU_CERT", "C"),
    ("plan.js", "KOFIU_PLAN", "P"),
    ("diagnose.js", "KOFIU_DIAG", "D"),
]
COLLISIONS = 1500

NODE_JS = r"""
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const ASSETS = process.argv[2];
const TARGETS = JSON.parse(process.argv[3]);
const N = Number(process.argv[4]);
const checks = [];
function check(name, ok, detail) { checks.push({ name: name, ok: !!ok, detail: detail == null ? '' : String(detail) }); }

const RealDate = Date;
function fakeDate(state) {
  function FakeDate(...args) {
    if (!new.target) return new RealDate(state.base).toString();
    if (args.length === 0) {
      const ms = state.base + (state.step != null ? state.step * (state.counter++) : 0);
      return new RealDate(ms);
    }
    return Reflect.construct(RealDate, args);
  }
  FakeDate.now = function () { return state.base; };
  FakeDate.parse = RealDate.parse;
  FakeDate.UTC = RealDate.UTC;
  FakeDate.prototype = RealDate.prototype;
  return FakeDate;
}

function makeSandbox(opts) {
  opts = opts || {};
  const store = Object.create(null);
  const localStorage = {
    getItem: function (k) { return Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null; },
    setItem: function (k, v) { store[k] = String(v); },
    removeItem: function (k) { delete store[k]; }
  };
  const noop = function () {};
  const el = function () {
    return { addEventListener: noop, querySelector: function () { return null; },
      querySelectorAll: function () { return []; }, style: {},
      classList: { add: noop, remove: noop, toggle: noop }, setAttribute: noop,
      getAttribute: function () { return null; }, appendChild: noop, remove: noop,
      textContent: '', innerHTML: '' };
  };
  const document = {
    readyState: 'loading', addEventListener: noop,
    querySelector: function () { return null; }, querySelectorAll: function () { return []; },
    getElementById: function () { return null; }, createElement: el,
    body: { appendChild: noop }, hidden: false, write: noop, close: noop
  };
  const c = {
    console: console, document: document, localStorage: localStorage,
    navigator: { userAgent: 'node-csprng-test' },
    location: { host: 'test', href: 'http://test/harness/' },  # nextsast:ignore ULTRA-TLS-002 — 시험용 가짜 location 객체 — 요청 아님
    innerWidth: 1280, innerHeight: 900,
    setTimeout: noop, setInterval: noop, clearTimeout: noop, clearInterval: noop,
    Blob: function () {}, URL: { createObjectURL: function () { return 'blob:x'; }, revokeObjectURL: noop },
    isSecureContext: true
  };
  if (!opts.noCrypto) c.crypto = opts.crypto;
  if (opts.dateState) c.Date = fakeDate(opts.dateState);
  c.window = c; c.self = c; c.globalThis = c;
  return c;
}

function load(sb, file) {
  const ctx = vm.createContext(sb);
  /* Math.random 을 던지게 바꿔 둔다 — 발급 경로 어디서든 쓰면 여기서 터진다 */
  vm.runInContext("Math.random = function () { throw new Error('Math.random called'); };", ctx);
  vm.runInContext(fs.readFileSync(path.join(ASSETS, file), 'utf8'), ctx, { filename: file });
  const name = TARGETS.find(function (t) { return t.file === file; }).api;
  return vm.runInContext(name, ctx);
}

function prime(api, file) {
  /* plan.js 는 init 전까지 st 가 null — paint() 한 번으로 loadState() 를 태운다(그 안에서 collect 1회) */
  if (file === 'plan.js') api.paint();
}
function codeOf(api) {
  return (api.data() || {}).code;
}

const realCrypto = require('crypto').webcrypto;
const FIXED = new RealDate(2026, 11, 21, 12, 0, 0).getTime();
const DAY = 86400000;

for (const t of TARGETS) {
  const tag = t.file;

  /* ② 재현 — 가짜 CSPRNG 바이트: 255·252(>=252)는 버리고 0..7 을 받는다 → "01234567" */
  (function () {
    const seq = [255, 252, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13];
    let pos = 0, calls = 0;
    const stub = { getRandomValues: function (buf) {
      calls++;
      for (let i = 0; i < buf.length; i++) buf[i] = seq[(pos++) % seq.length];
      return buf;
    } };
    const sb = makeSandbox({ crypto: stub, dateState: { base: FIXED, step: null, counter: 0 } });
    const api = load(sb, t.file); prime(api, t.file);
    const code = codeOf(api);
    check(tag + ' — 재현: 가짜 CSPRNG 바이트 → ' + t.prefix + '261221-01234567',
      code === t.prefix + '261221-01234567' && calls > 0, code + ' · calls=' + calls);
    check(tag + ' — 252 이상 바이트는 버림(나머지 편향 0)', code.slice(-8) === '01234567', code);
  })();

  /* ④ 형식 · ③ Math.random 금지(샌드박스 전체에서 throw) */
  (function () {
    const sb = makeSandbox({ crypto: realCrypto, dateState: { base: FIXED, step: null, counter: 0 } });
    const api = load(sb, t.file); prime(api, t.file);
    const code = codeOf(api);
    const re = new RegExp('^' + t.prefix + '\\d{6}-[0-9A-Z]{8}$');
    check(tag + ' — 형식 ' + t.prefix + 'YYMMDD-[0-9A-Z]{8} (16자)', re.test(code), code);
    check(tag + ' — Math.random 없이 발급(crypto.getRandomValues)', true);
  })();

  /* ⑥ 같은 날 고정 — 하루 안에서는 다시 불러도 같은 코드 */
  (function () {
    const sb = makeSandbox({ crypto: realCrypto, dateState: { base: FIXED, step: null, counter: 0 } });
    const api = load(sb, t.file); prime(api, t.file);
    const a = codeOf(api), b = codeOf(api);
    check(tag + ' — 같은 날 같은 코드', a === b, a + ' vs ' + b);
  })();

  /* ⑤ 충돌 — 하루씩 날짜를 넘기며 N일치 코드를 실 CSPRNG 로 뽑는다 */
  (function () {
    let calls = 0;
    const spy = { getRandomValues: function (buf) { calls++; return realCrypto.getRandomValues(buf); },
      randomUUID: realCrypto.randomUUID ? realCrypto.randomUUID.bind(realCrypto) : undefined };
    const sb = makeSandbox({ crypto: spy, dateState: { base: FIXED, step: DAY, counter: 0 } });
    const api = load(sb, t.file); prime(api, t.file);
    const seen = new Set();
    let bad = 0, sample = '';
    const re = new RegExp('^' + t.prefix + '\\d{6}-[0-9A-Z]{8}$');
    for (let i = 0; i < N; i++) {
      const code = codeOf(api);
      if (!re.test(code)) { bad++; continue; }
      seen.add(code);
    }
    check(tag + ' — 충돌 ' + N + '일치 코드 전부 다름(중복 ' + (N - bad - seen.size) + ' · 형식위반 ' + bad + ')',
      seen.size === N - bad && bad === 0 && calls >= N, 'unique=' + seen.size + ' calls=' + calls + ' sample=' + sample);
    check(tag + ' — crypto.getRandomValues 호출 ' + calls + '회(>=' + N + ')', calls >= N, calls);
  })();

  /* ⑦ 폴백 — crypto 가 없는 구형 브라우저에서도 발급이 막히지 않는다 */
  (function () {
    const sb = makeSandbox({ noCrypto: true, dateState: { base: FIXED, step: null, counter: 0 } });
    const api = load(sb, t.file); prime(api, t.file);
    const code = codeOf(api);
    const re = new RegExp('^' + t.prefix + '\\d{6}-[0-9A-Z]{8}$');
    check(tag + ' — crypto 없는 구형 브라우저 폴백(발급 유지)', re.test(code), code);
  })();
}

process.stdout.write(JSON.stringify({ checks: checks }) + '\n');
"""


def find_node() -> str | None:
    for cand in (os.environ.get("KOFIU_NODE"), shutil.which("node"),
                 "/workspace/.node/node-v22.23.5-linux-x64/bin/node"):
        if cand and (os.path.isfile(cand) or shutil.which(cand)):
            return cand
    return None


def main() -> int:
    passed, failed, skipped = 0, [], []

    def check(name: str, ok: bool, detail: str = ""):
        nonlocal passed
        if ok:
            passed += 1
            print(f"  ✓ {name}")
        else:
            failed.append(name)
            print(f"  ✗ {name}  {detail}")

    def strip_comments(s: str) -> str:
        s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
        return "\n".join(re.sub(r"//.*$", "", ln) for ln in s.splitlines())

    # ① 정적 검사
    print("\n---- ① 정적 — 생성기 소스 ----")
    for fname, _, prefix in TARGETS:
        path = os.path.join(ASSETS, fname)
        src = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        code_only = strip_comments(src)
        check(f"{fname} 존재", bool(src))
        check(f"{fname} — Math.random 0건(주석 제외)", "Math.random" not in code_only)
        check(f"{fname} — crypto.getRandomValues 사용", "getRandomValues" in code_only)
        check(f"{fname} — codeChars(8) 8자리 난수", re.search(r'"-\"\s*\+\s*codeChars\(8\)', src) is not None)
        check(f"{fname} — 발급 코드 접두 {prefix}", f'"{prefix}" + today.slice(2)' in src)

    others = []
    for base, dirs, files in os.walk(ASSETS):
        dirs[:] = [d for d in dirs if d != "vendor"]
        for f in files:
            if f.endswith(".js") and f not in [t[0] for t in TARGETS]:
                p = os.path.join(base, f)
                if "Math.random" in strip_comments(open(p, encoding="utf-8", errors="replace").read()):
                    others.append(os.path.relpath(p, ROOT))
    check("하네스 자산(비-vendor) 다른 JS 에 Math.random 없음", not others, ", ".join(others))

    # ②~⑦ 런타임(노드 샌드박스)
    print("\n---- ②~⑦ 런타임 — 재현·충돌·형식 ----")
    node = find_node()
    if not node:
        skipped.append("node 없음 — 런타임 검사(②~⑦)를 건너뜀")
        print("  (건너뜀: node 없음 — 정적 검사만 수행)")
    else:
        import tempfile
        fd, tmp = tempfile.mkstemp(prefix="csprng_probe_", suffix=".js")
        os.close(fd)
        try:
            open(tmp, "w", encoding="utf-8").write(NODE_JS)
            targets = [{"file": a, "api": b, "prefix": c} for a, b, c in TARGETS]
            r = subprocess.run([node, tmp, ASSETS, json.dumps(targets), str(COLLISIONS)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            lines = [ln for ln in (r.stdout or "").strip().splitlines() if ln.strip()]
            data = None
            for ln in reversed(lines):
                try:
                    data = json.loads(ln)
                    break
                except Exception:
                    continue
            if data is None:
                check("node 런타임 하네스 실행", False, (r.stderr or r.stdout or "")[-300:])
            else:
                for item in data.get("checks", []):
                    check(item["name"], item["ok"], item.get("detail", ""))
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass

    print()
    if failed:
        print(f"❌ 발급 코드 CSPRNG 검사 — 통과 {passed} · 실패 {len(failed)}")
        return 1
    tail = f" · 건너뜀 {len(skipped)}" if skipped else ""
    print(f"✅ 발급 코드 CSPRNG 검사 통과 ({passed} 검사{tail})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
