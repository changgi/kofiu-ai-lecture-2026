#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""의존성 0건 · 순수 파이썬 QR코드 생성기 (외부 CDN·API 호출 없음).

KoFIU 특강 포털의 QR은 인터넷이 끊긴 망분리 PC에서도 인쇄·확대할 수 있어야 하므로
생성도 검증도 이 저장소 안에서 끝낸다. 표준 라이브러리만 쓰고(생성),
디코딩 검증만 OpenCV(cv2)가 있으면 수행한다.

사용:
    python3 tools/make_qr.py                      # 기본 URL 2종 → SVG 파일·인라인 조각 출력
    python3 tools/make_qr.py --url URL --name x   # 임의 URL
    python3 tools/make_qr.py --verify             # 만든 SVG를 PNG로 렌더해 카메라 디코딩 검증

산출:
    assets/qr/kofiu-portal.svg
    assets/qr/kofiu-quiz.svg
    assets/qr/qr-inline.html          (HTML에 그대로 붙이는 <svg> 조각 2종)
"""
from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_DIR = ROOT / "assets" / "qr"

# ─────────────────────────────────────────────────────────────── Reed–Solomon
GF_EXP = [0] * 512
GF_LOG = [0] * 256


def _init_gf() -> None:
    x = 1
    for i in range(255):
        GF_EXP[i] = x
        GF_LOG[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11D
    for i in range(255, 512):
        GF_EXP[i] = GF_EXP[i - 255]


_init_gf()


def gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return GF_EXP[GF_LOG[a] + GF_LOG[b]]


def rs_generator(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        nxt = [0] * (len(poly) + 1)
        for j, c in enumerate(poly):
            nxt[j] ^= c
            nxt[j + 1] ^= gf_mul(c, GF_EXP[i])
        poly = nxt
    return poly


def rs_ecc(data: list[int], degree: int) -> list[int]:
    gen = rs_generator(degree)
    rem = [0] * degree
    for byte in data:
        factor = byte ^ rem[0]
        rem = rem[1:] + [0]
        for i in range(degree):
            rem[i] ^= gf_mul(gen[i + 1], factor)
    return rem


# ───────────────────────────────────────────────────── 버전·블록 테이블 (ECC M)
# version: (ecc per block, [(block count, data codewords per block), ...])
BLOCKS_M = {
    1: (10, [(1, 16)]),
    2: (16, [(1, 28)]),
    3: (26, [(1, 44)]),
    4: (18, [(2, 32)]),
    5: (24, [(2, 43)]),
    6: (16, [(4, 27)]),
    7: (18, [(4, 31)]),
    8: (22, [(2, 38), (2, 39)]),
    9: (22, [(3, 36), (2, 37)]),
}
ALIGN_M = {
    1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30],
    6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46],
}
ECC_M_BITS = 0b00  # L=01 · M=00 · Q=11 · H=10


def capacity_bytes(version: int) -> int:
    total_data = sum(n * d for n, d in BLOCKS_M[version][1])
    return (total_data * 8 - 4 - 8) // 8  # 모드 4비트 + 문자수 8비트


def choose_version(nbytes: int) -> int:
    for v in sorted(BLOCKS_M):
        if capacity_bytes(v) >= nbytes:
            return v
    raise ValueError("데이터가 너무 깁니다(버전 9까지 지원)")


# ─────────────────────────────────────────────────────────────── 데이터 부호화
def encode_data(text: str, version: int) -> list[int]:
    data = text.encode("utf-8")
    cap = capacity_bytes(version)
    if len(data) > cap:
        raise ValueError(f"{len(data)}바이트는 버전 {version}(최대 {cap})에 안 들어갑니다")
    bits: list[int] = []

    def push(value: int, length: int) -> None:
        for i in range(length - 1, -1, -1):
            bits.append((value >> i) & 1)

    push(0b0100, 4)          # byte mode
    push(len(data), 8)       # 버전 1~9의 문자 수 지시자
    for b in data:
        push(b, 8)
    total_data = sum(n * d for n, d in BLOCKS_M[version][1])
    cap_bits = total_data * 8
    push(0, min(4, cap_bits - len(bits)))      # 종단자
    while len(bits) % 8:
        bits.append(0)
    codewords = [int("".join(str(b) for b in bits[i:i + 8]), 2) for i in range(0, len(bits), 8)]
    pad = [0xEC, 0x11]
    i = 0
    while len(codewords) < total_data:
        codewords.append(pad[i % 2])
        i += 1
    return codewords


def interleave(codewords: list[int], version: int) -> list[int]:
    ecc_len, groups = BLOCKS_M[version]
    blocks: list[list[int]] = []
    pos = 0
    for count, per in groups:
        for _ in range(count):
            blocks.append(codewords[pos:pos + per])
            pos += per
    eccs = [rs_ecc(b, ecc_len) for b in blocks]
    out: list[int] = []
    for i in range(max(len(b) for b in blocks)):
        for b in blocks:
            if i < len(b):
                out.append(b[i])
    for i in range(ecc_len):
        for e in eccs:
            out.append(e[i])
    return out


# ─────────────────────────────────────────────────────────────────── 행렬 배치
def new_matrix(size: int):
    m = [[0] * size for _ in range(size)]
    fn = [[False] * size for _ in range(size)]
    return m, fn


def place_finder(m, fn, row: int, col: int) -> None:
    size = len(m)
    for r in range(-1, 8):
        for c in range(-1, 8):
            rr, cc = row + r, col + c
            if not (0 <= rr < size and 0 <= cc < size):
                continue
            inner = (0 <= r <= 6 and 0 <= c <= 6) and (
                r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4))
            m[rr][cc] = 1 if inner else 0
            fn[rr][cc] = True


def place_alignment(m, fn, version: int) -> None:
    centers = ALIGN_M[version]
    size = len(m)
    for r in centers:
        for c in centers:
            if (r, c) in ((6, 6), (6, size - 7), (size - 7, 6)):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    m[r + dr][c + dc] = 1 if max(abs(dr), abs(dc)) != 1 else 0
                    fn[r + dr][c + dc] = True


def place_timing(m, fn) -> None:
    size = len(m)
    for i in range(8, size - 8):
        m[6][i] = 1 if i % 2 == 0 else 0
        fn[6][i] = True
        m[i][6] = 1 if i % 2 == 0 else 0
        fn[i][6] = True


def reserve_format(m, fn) -> None:
    size = len(m)
    for i in range(9):
        if not fn[8][i]:
            fn[8][i] = True
        if not fn[i][8]:
            fn[i][8] = True
    for i in range(8):
        fn[8][size - 1 - i] = True
        fn[size - 1 - i][8] = True
    fn[size - 8][8] = True  # dark module


def format_bits(mask: int) -> list[int]:
    data = (ECC_M_BITS << 3) | mask
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    bits = ((data << 10) | rem) ^ 0x5412
    return [(bits >> i) & 1 for i in range(15)]  # index 0 = LSB


def place_format(m, mask: int) -> None:
    size = len(m)
    bits = format_bits(mask)
    # 1차 사본 — 열 8(위쪽)과 행 8(왼쪽)
    for i in range(6):
        m[i][8] = bits[i]
    m[7][8] = bits[6]
    m[8][8] = bits[7]
    m[8][7] = bits[8]
    for i in range(9, 15):
        m[8][14 - i] = bits[i]
    # 2차 사본 — 행 8(오른쪽)과 열 8(아래쪽)
    for i in range(8):
        m[8][size - 1 - i] = bits[i]
    for i in range(8, 15):
        m[size - 15 + i][8] = bits[i]
    m[size - 8][8] = 1


def place_data(m, fn, codewords: list[int]) -> None:
    size = len(m)
    bits: list[int] = []
    for cw in codewords:
        for i in range(7, -1, -1):
            bits.append((cw >> i) & 1)
    idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for c in (col, col - 1):
                if fn[r][c]:
                    continue
                m[r][c] = bits[idx] if idx < len(bits) else 0
                idx += 1
        upward = not upward
        col -= 2


MASK_FN = [
    lambda r, c: (r + c) % 2 == 0,
    lambda r, c: r % 2 == 0,
    lambda r, c: c % 3 == 0,
    lambda r, c: (r + c) % 3 == 0,
    lambda r, c: (r // 2 + c // 3) % 2 == 0,
    lambda r, c: (r * c) % 2 + (r * c) % 3 == 0,
    lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0,
    lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0,
]


def apply_mask(m, fn, mask: int):
    return [[1 - v if (not fn[r][c] and MASK_FN[mask](r, c)) else v
             for c, v in enumerate(row)] for r, row in enumerate(m)]


def penalty(m) -> int:
    size = len(m)
    score = 0
    lines = []
    for r in range(size):
        lines.append(m[r])
        lines.append([m[row][r] for row in range(size)])
    for line in lines:
        run = 1
        for i in range(1, size):
            if line[i] == line[i - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    for r in range(size - 1):
        for c in range(size - 1):
            v = m[r][c]
            if v == m[r][c + 1] == m[r + 1][c] == m[r + 1][c + 1]:
                score += 3
    pat_a = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0]
    pat_b = list(reversed(pat_a))
    for line in lines:
        for i in range(size - 10):
            seg = line[i:i + 11]
            if seg == pat_a or seg == pat_b:
                score += 40
    dark = sum(sum(row) for row in m)
    ratio = dark * 100 // 400  # size=4v+17 → size^2/100
    prev = abs(ratio - 50)
    step = prev // 5
    score += step * 10
    return score


def make_matrix(text: str, version: int | None = None, mask: int | None = None):
    """returns (matrix, version, mask)"""
    data = text.encode("utf-8")
    version = version or choose_version(len(data))
    codewords = interleave(encode_data(text, version), version)
    size = 4 * version + 17
    m, fn = new_matrix(size)
    place_finder(m, fn, 0, 0)
    place_finder(m, fn, 0, size - 7)
    place_finder(m, fn, size - 7, 0)
    place_alignment(m, fn, version)
    place_timing(m, fn)
    reserve_format(m, fn)
    place_data(m, fn, codewords)
    if mask is None:
        best, best_score = 0, None
        for candidate in range(8):
            trial = apply_mask(m, fn, candidate)
            place_format(trial, candidate)
            s = penalty(trial)
            if best_score is None or s < best_score:
                best, best_score = candidate, s
        mask = best
    out = apply_mask(m, fn, mask)
    place_format(out, mask)
    return out, version, mask


# ─────────────────────────────────────────────────────────────────── SVG 출력
def matrix_to_path(m, quiet: int = 0) -> tuple[str, int]:
    """모든 흑색 모듈을 하나의 path로 — 조각 수가 적어 인쇄·확대에 안전하다."""
    size = len(m)
    parts = []
    for r in range(size):
        c = 0
        while c < size:
            if m[r][c]:
                start = c
                while c < size and m[r][c]:
                    c += 1
                parts.append(f"M{start + quiet} {r + quiet}h{c - start}v1h-{c - start}z")
            else:
                c += 1
    return "".join(parts), size + quiet * 2


def svg_inline(text: str, quiet: int = 4, px: int | None = None, cls: str = "qr",
               title: str | None = None) -> str:
    m, version, mask = make_matrix(text)
    path, ext = matrix_to_path(m, quiet)
    attr = f' width="{px}" height="{px}"' if px else ""
    label = title or text
    return (
        f'<svg class="{cls}" viewBox="0 0 {ext} {ext}"{attr} role="img" '
        f'aria-label="{label} QR코드" shape-rendering="crispEdges" '
        f'data-qr="{text}" data-qr-version="{version}" data-qr-mask="{mask}">'
        f'<rect width="{ext}" height="{ext}" fill="#fff"/>'
        f'<path fill="#000" d="{path}"/></svg>'
    )


def svg_file(text: str, quiet: int = 4) -> str:
    m, version, mask = make_matrix(text)
    path, ext = matrix_to_path(m, quiet)
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ext} {ext}" '
        f'width="{ext * 12}" height="{ext * 12}" shape-rendering="crispEdges" '
        f'role="img" aria-label="{text} QR코드">\n'
        f'<title>{text}</title>\n'
        f'<rect width="{ext}" height="{ext}" fill="#fff"/>\n'
        f'<path fill="#000" d="{path}"/>\n</svg>\n'
    )


def verify(text: str, quiet: int = 4) -> tuple[bool, str]:
    """행렬 → PNG → OpenCV 디코딩. 카메라가 읽는 것과 같은 경로."""
    import cv2  # 검증 전용(생성에는 쓰지 않는다)
    import numpy as np

    m, version, mask = make_matrix(text)
    scale, q = 10, quiet
    side = (len(m) + q * 2) * scale
    img = np.full((side, side), 255, dtype=np.uint8)
    for r, row in enumerate(m):
        for c, v in enumerate(row):
            if v:
                y, x = (r + q) * scale, (c + q) * scale
                img[y:y + scale, x:x + scale] = 0
    det = cv2.QRCodeDetector()
    for label, pic in (("raw", img), ("blur", cv2.GaussianBlur(img, (5, 5), 0))):
        try:
            data, _, _ = det.detectAndDecode(pic)
        except cv2.error:
            data = ""
        if data == text:
            return True, f"{label} · v{version} · mask{mask} · {len(m)}x{len(m)} 모듈"
    ok, _, _ = det.detectAndDecode(img)
    return False, f"디코딩 실패 — 얻은 값: {ok!r}"


PORTAL = "https://kofiu.archives.ai.kr/"
QUIZ = "https://kofiu.archives.ai.kr/quiz/"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--name", default="custom")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--write", action="store_true", help="SVG 파일·인라인 조각을 저장")
    args = ap.parse_args()

    if args.url:
        targets = [(args.name, args.url)]
    else:
        targets = [("kofiu-portal", PORTAL), ("kofiu-quiz", QUIZ)]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    inline_parts = []
    failed = 0
    for name, url in targets:
        ok, detail = verify(url)
        print(f"[{'OK ' if ok else 'FAIL'}] {name:14s} {url}  {detail}")
        failed += 0 if ok else 1
        if args.write:
            (OUT_DIR / f"{name}.svg").write_text(svg_file(url), encoding="utf-8")
            inline_parts.append(f"<!-- {url} -->\n{svg_inline(url, px=168, title=url)}")
            print(f"       → assets/qr/{name}.svg")
    if args.write and inline_parts:
        (OUT_DIR / "qr-inline.html").write_text("\n\n".join(inline_parts) + "\n", encoding="utf-8")
        print("       → assets/qr/qr-inline.html")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
