#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-21 — 온라인 강의안 PPTX(39장)에 새 제목·소주제 반영 + 31장 R1~R13 신설 (39장 → 40장).

오프라인 완결판(46장) 빌더(offline_20261221_build.py)의 표지·꼬리말·규칙 슬라이드 함수를
그대로 재사용한다. 이 스크립트는 온라인 배포용 assets/lecture/생성형AI_활용_역량_강화_전체강의안.pptx
한 파일만 제자리 갱신한다.

    python3 tools/patch_online_pptx_20261221.py
"""
from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PPTX = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx"
BUILD_TOOLS = Path("/workspace/work/kofiu-offline-20261221/tools")

sys.path.insert(0, str(BUILD_TOOLS))
OB = importlib.import_module("offline_20261221_build")

from pptx import Presentation  # noqa: E402

OLD_TITLE = "생성형 인공지능(AI) 활용 역량 강화"
NEW_TITLE = "FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화"
RULES_NOTE = (
    "kofiu-harness가 실제로 돌리는 탐지 규칙, 세부 열일곱 개를 한 장으로 봅니다. 번호 규칙은 R1~R13이고, "
    "여기에 하위 변형이 넷 붙습니다 — 다기관 ATM 연쇄 인출 R1b, 공공기관 수납 원장의 현금 수납 분할 R1c, "
    "그리고 R13의 EDD 미실시와 재확인 기한 초과입니다.\n\n"
    "왼쪽 위부터 시계 방향으로 봅니다. ① 분할·쪼개기 — 같은 계좌에서 30분 내 현금 인출 3회면 R1, "
    "서로 다른 은행 ATM에서 30분 내 3회면 R1b(CRITICAL), 1일 현금 합계 900만원 이상~1천만원 미만이 두 번이면 R4, "
    "900만원대 단건이면 R5입니다. ② 계좌·이체 우회 — 30분 내 세 계좌로 500만원 넘게 보내면 R2, "
    "입금 60분 내 80%가 빠지면 R3, 같은 상대명의 계좌가 세 개 이상이면 R7, 입금 대비 출금 95% 이상이면 R8입니다.\n\n"
    "③ 가상자산·신규·해외 — 가상자산사업자 상대 이체 R6, 가상계좌·오픈뱅킹·간편송금 경유 다중우회 R9, "
    "신규·휴면계좌 일괄출금 R10, 미화 1만불 미만 분할 해외송금 R11입니다. "
    "④ 자체감사 — CTR 30일 지연·미보고 R12, CDD 누락·EDD 미실시·재확인 기한 초과 세 가지 R13입니다.\n\n"
    "모든 규칙은 data/detection_rules.json을 CLI와 브라우저 분석기가 같은 임계값으로 돌리고, "
    "경보마다 근거 조문·대응 절차·오탐 사유를 함께 냅니다. 임계값은 기관 위험기반접근(RBA)에 따라 프리셋에서 조정합니다. 2분.\n\n"
    "[발화 호흡] 세로로 눌러 끊어 읽기 — / 짧은 여백(0.3초) · // 한 호흡(0.7초) · 핵심 어절은 눌러 또박또박 · 문장 끝은 내리고"
)


def main() -> int:
    prs = Presentation(str(PPTX))
    assert len(prs.slides) == 39, len(prs.slides)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님

    # 오프라인 빌더 함수가 페이지 분모로 SD.TOTAL을 쓰므로 40으로 맞춰 둔다
    OB.SD.TOTAL = 40

    # 1) 표지 제목·소주제·QR 장수 · 꼬리말
    OB.update_cover(prs.slides[0])
    for sl in prs.slides:
        for sh in sl.shapes:
            if not sh.has_text_frame or "전직원 특강" not in sh.text_frame.text:
                continue
            for para in sh.text_frame.paragraphs:
                for r in para.runs:
                    if OLD_TITLE in r.text:
                        r.text = r.text.replace(OLD_TITLE, NEW_TITLE)

    # 2) 새 31장을 30장 뒤에 삽입
    sldIdLst = prs.slides._sldIdLst  # noqa: SLF001
    OB.add_rules_slide(prs, 31)
    new_id = sldIdLst[-1]
    sldIdLst.remove(new_id)
    sldIdLst.insert(30, new_id)

    n = len(prs.slides)
    assert n == 40, n  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님

    # 3) 쪽번호 NN / 40 재매김 · 섹션 꼬리말 · 노트 머리말
    pg_re = re.compile(r"^\d\d / \d\d$")
    head_re = re.compile(r"^\[장 \d\d/\d\d · 권장 [^\]]+\]\s*(.*)$")
    fixed_pg = fixed_head = 0
    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if not sh.has_text_frame:
                continue
            t = sh.text_frame.text.strip()
            if pg_re.match(t):
                runs = [r for p in sh.text_frame.paragraphs for r in p.runs]
                if runs:
                    runs[0].text = f"{i:02d} / 40"
                    for r in runs[1:]:
                        r.text = ""
                    fixed_pg += 1
            elif "장표 22–37 · 56분" in t:
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if "장표" in r.text:
                            r.text = "장표 25–40 · 55분"
        if i == 31:
            s.notes_slide.notes_text_frame.text = f"[장 31/40 · 권장 2분] kofiu-harness 탐지 규칙 R1~R13 한눈에 보기\n\n{RULES_NOTE}"
        else:
            tf = s.notes_slide.notes_text_frame
            txt = tf.text
            m = head_re.match(txt.splitlines()[0]) if txt.splitlines() else None
            if m:
                lines = txt.split("\n")
                lines[0] = re.sub(r"^\[장 \d\d/\d\d", f"[장 {i:02d}/40", lines[0])
                tf.text = "\n".join(lines)
                fixed_head += 1

    # 4) 문서 속성
    prs.core_properties.title = "FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화 — 2026 FIU 전직원 기록물관리 기본 교육"

    prs.save(str(PPTX))
    print(f"saved {PPTX.name} — {n}장 · pg {fixed_pg} · notes head {fixed_head}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
