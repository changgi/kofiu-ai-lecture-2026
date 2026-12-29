#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# nextsast:ignore-file ULTRA-PII-KR-001, ULTRA-PII-KR-004, ULTRA-PII-KR-005 — 데모·테스트용 가상 개인정보 샘플(홍길동·880304-2345678 등)만 담은 데이터 파일
"""타 기관 1클릭 체험용 표본 엑셀 5종 생성기 — 관세청(외환·분할신고) · 공정위(하도급·자금)

    python3 tools/make_agency_samples.py            # practice/agency_presets/ 아래에 생성
    python3 tools/make_agency_samples.py --check    # 파일이 모두 있는지 확인만

원칙
  · 개인정보 0건 — 회사명·사업자번호·금액은 모두 가상.
  · 행 순서·금액·시각을 코드에 그대로 적는다. 난수 없음 → 언제 다시 만들어도 같은 표.
  · 파일 1개 = 분석 주체(신고인·사업자) 1곳. 엔진이 파일 단위 대표 계좌로 주체를 묶기 때문에,
    서로 다른 주체의 거래는 파일을 나눠야 섞이지 않는다(CLI·브라우저 공통 규칙).
  · 각 표는 agency-presets/*.json 의 expected(tx·alerts)와 짝을 이룬다.
    값을 고치면 `python3 tools/build_agency_presets.py --recalc` 로 expected 를 다시 계산한다.
"""
from __future__ import annotations

import argparse
import os
from datetime import datetime

from openpyxl import Workbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "practice", "agency_presets")

DT = lambda s: datetime.strptime(s, "%Y-%m-%d %H:%M")  # noqa: E731

# ── 관세청 — 외국환거래 신고·송금 대장 ──────────────────────────────────
# 신고일시 · 신고번호 · 거래구분 · 신고금액(USD) · 원화환산액 · 거래상대방 · 상대국 ·
# 결제방법 · 품명 · 신고인(사업자번호) · 비고
CUSTOMS_HEAD = ["신고일시", "신고번호", "거래구분", "신고금액(USD)", "원화환산액",
                "거래상대방", "상대국", "결제방법", "품명", "신고인", "비고"]

# 신고인 A — 같은 상대국(HK)에 미화 1만불 직하로 반복 송금(R11) + 30분 내 3건(R2)
CUSTOMS_A = [
    ["2026-11-03 10:05", "F26-11-0311", "송금", 9523, 12380000, "恒星무역", "HK", "해외송금(외화)", "기계부품", "214-81-30112", ""],  # nextsast:ignore ULTRA-PII-KR-005 — 테스트·데모용 가상 데이터(홍길동·880304-2345678 등 명백한 샘플) — 실데이터 아님
    ["2026-11-03 10:20", "F26-11-0312", "송금", 9692, 12600000, "東方상사", "HK", "해외송금(외화)", "기계부품", "214-81-30112", ""],  # nextsast:ignore ULTRA-PII-KR-005 — 테스트·데모용 가상 데이터(홍길동·880304-2345678 등 명백한 샘플) — 실데이터 아님
    ["2026-11-03 10:35", "F26-11-0313", "송금", 9462, 12300000, "金城물산", "HK", "해외송금(외화)", "기계부품", "214-81-30112", ""],  # nextsast:ignore ULTRA-PII-KR-005 — 테스트·데모용 가상 데이터(홍길동·880304-2345678 등 명백한 샘플) — 실데이터 아님
    ["2026-11-24 11:10", "F26-11-0388", "송금", 9577, 12450000, "恒星무역", "HK", "해외송금(외화)", "기계부품", "214-81-30112", ""],
    # 신고 대상 금액(미화 1만불 초과) 1건 — 정상 신고(대조용)
    ["2026-11-27 14:02", "F26-11-0402", "송금", 11538, 15000000, "恒星무역", "HK", "해외송금(외화)", "기계부품", "214-81-30112", "신고필"],
    # 수출대금 수취 — 입금이므로 경보 없음(유출입 비율 대조용)
    ["2026-11-10 09:40", "F26-11-0333", "수취", 46154, 60000000, "恒星무역", "HK", "외화수취", "기계부품", "214-81-30112", ""],
    ["2026-11-18 16:15", "F26-11-0356", "수취", 34615, 45000000, "東方상사", "HK", "외화수취", "기계부품", "214-81-30112", ""],
]

# 신고인 B — '송금대행' 표기 반복(R11 CRITICAL · 무등록 외국환업무 의심)
CUSTOMS_B = [
    ["2026-11-05 13:22", "F26-11-0321", "송금", 2692, 3500000, "개인(성명 미상)", "CN", "송금대행", "생활용품", "120-81-55207", "대행 수수료 별도"],
    ["2026-11-19 15:47", "F26-11-0361", "송금", 2692, 3500000, "개인(성명 미상)", "CN", "송금대행", "생활용품", "120-81-55207", "대행 수수료 별도"],
]

# ── 공정거래위원회 — 하도급 대금 지급·수령 내역 ─────────────────────────
# 지급일 · 사업자등록번호 · 지급구분 · 지급액 · 수급사업자 · 하도급계약번호 ·
# 결제수단 · 품목 · 비고
FTC_HEAD = ["지급일", "사업자등록번호", "지급구분", "지급액", "수급사업자",
            "하도급계약번호", "결제수단", "품목", "비고"]

# 원사업자 (주)대한정밀 — 같은 품목 계약을 3건으로 쪼개 20일에 걸쳐 지급(R2)
FTC_PRIME = [
    ["2026-11-05 10:00", "214-88-40125", "지급", 10500000, "(주)한빛금속", "2026-하도급-118", "계좌이체", "자동차 브래킷", "품목 동일·계약 3분할"],
    ["2026-11-12 10:05", "214-88-40125", "지급", 10800000, "대성정공", "2026-하도급-119", "계좌이체", "자동차 브래킷", "품목 동일·계약 3분할"],
    ["2026-11-19 10:10", "214-88-40125", "지급", 10600000, "성남기업", "2026-하도급-120", "계좌이체", "자동차 브래킷", "품목 동일·계약 3분할"],
]

# 수급사업자 A (주)한빛금속 — 대금 받은 60분 내 하위 2곳으로 83% 유출(R3 지급 직후 유용)
FTC_SUB_A = [
    ["2026-11-10 09:00", "305-22-77190", "수령", 18000000, "(주)대한정밀", "2026-하도급-118", "계좌이체", "자동차 브래킷", "대금 수령"],
    ["2026-11-10 09:20", "305-22-77190", "지급", 8000000, "A소재", "재하도급-01", "계좌이체", "원자재", ""],
    ["2026-11-10 09:55", "305-22-77190", "지급", 7000000, "B열처리", "재하도급-02", "계좌이체", "열처리 외주", ""],
]

# 수급사업자 B 대성정공 — 신규 계좌로 대금 받은 뒤 8일간 3곳에 86% 분산(R10 신규 계좌 급증)
FTC_SUB_B = [
    ["2026-11-12 10:05", "310-45-88231", "수령", 10800000, "(주)대한정밀", "2026-하도급-119", "신규계좌·계좌이체", "자동차 브래킷", "계좌 신규 개설"],
    ["2026-11-14 11:00", "310-45-88231", "지급", 3200000, "D단조", "재하도급-11", "계좌이체", "단조품", ""],
    ["2026-11-16 11:20", "310-45-88231", "지급", 3100000, "E표면처리", "재하도급-12", "계좌이체", "표면처리", ""],
    ["2026-11-20 11:35", "310-45-88231", "지급", 3000000, "F포장", "재하도급-13", "계좌이체", "포장재", ""],
]


def write_xlsx(path: str, head: list[str], rows: list[list]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws.append(head)
    for r in rows:
        out = []
        for c, v in zip(head, r):
            out.append(DT(v) if c in ("신고일시", "지급일") else v)
        ws.append(out)
    for i, h in enumerate(head, start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = max(len(str(h)) * 2 + 2, 14)
    for col in ("신고일시", "지급일"):
        if col in head:
            idx = head.index(col) + 1
            for row in range(2, len(rows) + 2):
                ws.cell(row=row, column=idx).number_format = "yyyy-mm-dd hh:mm"
    wb.save(path)


TARGETS = {
    "customs_a": (os.path.join(OUT, "customs", "관세청_외국환거래신고대장_2026-11.xlsx"), CUSTOMS_HEAD, CUSTOMS_A),
    "customs_b": (os.path.join(OUT, "customs", "관세청_송금대행_신고내역_2026-11.xlsx"), CUSTOMS_HEAD, CUSTOMS_B),
    "ftc_prime": (os.path.join(OUT, "ftc", "공정위_원사업자_지급내역_2026-11.xlsx"), FTC_HEAD, FTC_PRIME),
    "ftc_sub_a": (os.path.join(OUT, "ftc", "공정위_수급사업자A_계좌내역_2026-11.xlsx"), FTC_HEAD, FTC_SUB_A),
    "ftc_sub_b": (os.path.join(OUT, "ftc", "공정위_수급사업자B_계좌내역_2026-11.xlsx"), FTC_HEAD, FTC_SUB_B),
}


def main() -> int:
    ap = argparse.ArgumentParser(description="타 기관 체험용 표본 엑셀 생성")
    ap.add_argument("--check", action="store_true", help="생성하지 않고 존재 여부만 확인")
    args = ap.parse_args()
    ok = True
    for key, (path, head, rows) in TARGETS.items():
        rel = os.path.relpath(path, ROOT)
        if args.check:
            exists = os.path.exists(path)
            print(f"  {'✓' if exists else '✗'} {key}: {rel} ({len(rows)}행)")
            ok = ok and exists
        else:
            write_xlsx(path, head, rows)
            print(f"  ✓ {key}: {rel} — {len(head)}열 · {len(rows)}행")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
