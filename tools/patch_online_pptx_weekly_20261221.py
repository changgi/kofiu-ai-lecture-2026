#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-21 — 온라인 강의안 PPTX(40장)에 6장 「이번 주 AI 업데이트 13선」 인포그래픽 삽입 (40장 → 41장).

    python3 tools/patch_online_pptx_weekly_20261221.py
"""
from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PPTX = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx"
PNG = ROOT / "assets" / "lecture" / "previews" / "infographic_weekly_ai_13.png"
BUILD_TOOLS = Path("/workspace/work/kofiu-offline-20261221/tools")

sys.path.insert(0, str(BUILD_TOOLS))
OB = importlib.import_module("offline_20261221_build")

from pptx import Presentation  # noqa: E402
from pptx.enum.text import PP_ALIGN  # noqa: E402
from pptx.util import Pt  # noqa: E402

WEEKLY = (
    "이번 주, 12월 14일부터 20일까지 일주일 동안 나온 AI 소식을 열세 개만 모았습니다. "
    "인스타그램 @prompt_what이 12월 20일 「이제 딸깍의 시대도 끝났습니다」라는 제목으로 올린 13건을 그대로 옮겼습니다. "
    "흐름은 하나입니다 — AI가 화면 안의 말을 넘어, 손과 눈과 귀, 그리고 비서 자리로 나왔습니다.\n\n"
    "① ChatGPT는 말만 하면 마우스와 키보드를 대신 움직여 클릭·타이핑을 대행합니다. "
    "② Anthropic은 다음 오퍼스(Opus)부터 AI 연구 요청을 차단하기로 했습니다. "
    "③ 아스트라(Astra)는 파쇄된 서류를 다시 맞춰 읽습니다. ④ 입 모양 분석 영상 — 립싱크·발화 분석 AI입니다.\n\n"
    "⑤ 네이버 비서 버드(Bud)가 나오고, ⑥ 홈 화면 클로드 위젯, ⑦ 뮤즈 비디오 2는 영상 순위 1위, "
    "⑧ 시선(눈길) 추적 영상은 눈길을 선으로 따라 그린 영상으로 1,337만 회 재생됐습니다. "
    "⑨ 리리아 4는 흥얼거림을 곡으로 바꾸고, ⑩ 클링 4.5는 45초 영상을 한 번에 만들고, ⑪ 제미나이 비서는 한국에서 먼저 출시됩니다. "
    "⑫ 씨댄스 2.6은 4K 영상을 생성하고, ⑬ 제미나이 헬륨은 비용을 3분의 1로 줄였습니다.\n\n"
    "한 문장으로 — 도구가 사람 대신 손발을 움직이는 주였습니다. 2분.\n\n"
    "[발화 호흡] 세로로 눌러 끊어 읽기 — / 짧은 여백(0.3초) · // 한 호흡(0.7초) · 핵심 어절은 눌러 또박또박 · 문장 끝은 내리고"
)

SECT_FOOT = {
    "장표 04–05 · 12분": "장표 04–06 · 14분",
    "장표 07–12 · 19분": "장표 08–15 · 21분",
    "장표 14–16 · 13분": "장표 17–19 · 13분",
    "장표 18–20 · 9분": "장표 21–23 · 9분",
    "장표 25–40 · 55분": "장표 26–41 · 55분",
}


def main() -> int:
    prs = Presentation(str(PPTX))
    assert len(prs.slides) == 40, len(prs.slides)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님

    OB.SD.TOTAL = 41
    sldIdLst = prs.slides._sldIdLst  # noqa: SLF001
    OB.add_image_slide(prs, PNG, 6)
    new_id = sldIdLst[-1]
    sldIdLst.remove(new_id)
    sldIdLst.insert(5, new_id)

    assert len(prs.slides) == 41  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    pg_re = re.compile(r"^\d\d / \d\d$")
    head_re = re.compile(r"^\[장 \d\d/\d\d")
    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if not sh.has_text_frame:
                continue
            t = sh.text_frame.text.strip()
            if pg_re.match(t):
                runs = [r for p in sh.text_frame.paragraphs for r in p.runs]
                if runs:
                    runs[0].text = f"{i:02d} / 41"
                    for r in runs[1:]:
                        r.text = ""
            for a, b in SECT_FOOT.items():
                if sh.text_frame.text.strip() == a:
                    runs = [r for p in sh.text_frame.paragraphs for r in p.runs]
                    if runs:
                        runs[0].text = b
                        for r in runs[1:]:
                            r.text = ""
        if i == 6:
            s.notes_slide.notes_text_frame.text = f"[장 06/41 · 권장 2분] 이번 주 AI 업데이트 13선\n\n{WEEKLY}"
        else:
            tf = s.notes_slide.notes_text_frame
            lines = tf.text.split("\n")
            if lines and head_re.match(lines[0]):
                lines[0] = re.sub(r"^\[장 \d\d/\d\d", f"[장 {i:02d}/41", lines[0])
                tf.text = "\n".join(lines)

    prs.save(str(PPTX))
    print(f"saved {PPTX.name} — {len(prs.slides)}장")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
