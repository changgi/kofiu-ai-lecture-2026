#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""발표자 콘솔 데이터 생성기 — presenter/deck-data.js · presenter/cuesheet-data.js

`lecture_deck.html` 한 파일이 발표자 노트·장표 제목·권장 시간의 유일한 원본이다.
덱의 `data-notes`·`<h1>`·`TK_REC` 를 읽어 콘솔이 쓰는 데이터 파일 두 개를 만든다.
  · deck-data.js      장표 39장의 제목·노트·권장 시간
  · cuesheet-data.js  120분(14:00–16:00) 라이브 큐시트 구간 — 장표별 권장 시간을 그대로 쓰고,
                      오프닝 2분 · 휴식 10분 · S29 라이브 2분할 · 퀴즈·Q&A·마무리만 나눈다.

(콘솔 화면 `presenter/index.html` 은 사람이 쓰고, 이 스크립트는 데이터만 만진다.)

    python3 tools/build_presenter.py           # 생성
    python3 tools/build_presenter.py --check    # 저장본과 같은지 확인(다르면 exit 1)

덱의 발표자 노트를 고쳤다면 이 스크립트를 다시 돌린다. qa_portal_v23.py 가
`--check` 로 최신 여부를 검사한다.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "lecture_deck.html"
OUT = ROOT / "presenter" / "deck-data.js"
OUT_CUE = ROOT / "presenter" / "cuesheet-data.js"

SECTION_RE = re.compile(r'<section class="slide[^"]*"(.*?)>(.*?)</section>', re.S)
NOTES_RE = re.compile(r'data-notes="(.*?)"', re.S)
H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
H2_RE = re.compile(r"<h2[^>]*>(.*?)</h2>", re.S)
TK_RE = re.compile(r"const TK_REC=\[([0-9,\s]+)\]")
TAG_RE = re.compile(r"<[^>]+>")

# ── 120분 라이브 큐시트 구성 ────────────────────────────────────────────────
# TK_REC 는 장표별 권장 분(합 103분)이다. 그중 1장의 9분은 오프닝 2분 + S01 7분으로 나누고,
# 23장 섹션 표지(실전 문) 다음, 24장(실전) 앞에 휴식 10분을 넣는다. S34(6분)은 분석기 4분 + #masker 2분.
# 나머지 120-103-10-? = 17분은 3부(퀴즈·Q&A·마무리 7분)와 오프닝 2분·S26 분할 0분에서 온다.
OPEN_MIN = 2
BREAK_AFTER_SLIDE = 24   # 23장(체감 시간 화두) → 24장 실전 문 섹션 표지 다음, 25장 앞에 휴식
BREAK_MIN = 10
S34_SPLIT = (("s34a", 3), ("s34b", 2))   # S35 안에서 분석기 → #masker (5분)
SPLIT_SLIDE = 36         # 무전송 분석기 장표의 번호(41장 체제)
TAIL = [("quiz", 3, 47), ("qa", 3, 47), ("close", 1, 47)]

START_CLOCK = "14:00"
TOTAL_MIN = 120

# ── 39장 덱(2026-12-19) 기준 — SAY·DO·TARGET 키는 모두 **장 번호**다 ──────────
# 덱은 1 표지 · 2 MBC 뉴스 · (섹션 표지 3·6·15·19·23) … 9 Mac Studio · 11 글로벌5 vs 한국6 · 12 포피 ·
# 13 개인 AI 워크벤치 · 14 피지컬 AI · 22 체감 시간 화두 · 26 MCP 총정리 · 35 Z3 · 36 서비스 두 개 · 39 정리.
# 장이 늘거나 줄면 여기 표를 새 장 번호로 옮기고 `--check` 로 큐시트를 다시 만든다.
# 말할 것(핵심 한 줄) — 120분_강연_큐시트.md 의 표와 같다.
# 모든 SAY 는 세로 발화 호흡 표기 — `/` 짧은 여백(0.3초) · `//` 한 호흡(0.7초) · 핵심 어절은 눌러 읽기.
SAY = {
    1: "성능은 / 매달 바뀝니다. // 그래서 / 도구 이름이 아니라 / 구조를 봐야 합니다.",
    2: "바로 지난주 뉴스입니다 — / 앱을 여는 시대가 끝나고, / 판단의 근거가 남습니다.",
    4: "리더보드는 / ‘무엇이 가장 좋은가’가 아니라 / 내 작업에 무엇이 맞는가를 / 고르는 지도입니다.",
    5: "챗 / 검색 / 코딩 / 자동화 — / 네 가지를 구분하면 / 무엇을 맡길지가 보입니다.",
    6: "이번 주는 / 화면 안의 말을 넘어 / 손과 눈과 귀, / 그리고 비서 자리로 나온 주였습니다.",
    8: "같은 모델도 / 어디서 돌리느냐가 / 보안과 비용을 / 결정합니다.",
    9: "망분리 환경의 답은 / 로컬입니다. // 오늘 / 그 실물을 보여드립니다.",
    10: "한 대로 시작해 / 팀이면 N대로 — / 병목은 메모리 용량이 아니라 / 대역폭과 큐입니다.",
    11: "여덟 종을 한 장에 세웠습니다 — / 무대·자율 트리거·HITL, / 세로줄 세 개로만 읽으십시오.",
    12: "같은 도구를 이번엔 / ‘어디서 문을 열었나’로 다시 놓았습니다 — / 글로벌 5와 한국 6. // 카카오 「하츠」가 / 29일 시범 서비스로 합류합니다. // 승부는 기능이 아니라 / 승인과 기록에서 갈립니다.",
    13: "포피는 / 자동 실행을 늘리는 표준이 아니라, / 어디서 사람이 멈추는지를 / 규격으로 적은 표준입니다.",
    14: "도구를 하나만 고르는 대신 / 네 층을 쌓습니다 — / 비서 · 판 · 손발 · 바닥. // 앞문은 하나, 판은 하나.",
    15: "다음 물결은 / 화면 밖입니다. // 동네 바둑 로봇에서 / 공장의 휴머노이드까지 — / 몸을 얻은 AI가 / 현장으로 나옵니다.",
    16: "기록에서 배포까지 — / 특화 도구는 한 업무를 끝까지 봅니다.",
    17: "특화 도구는 / 범용 모델의 빈칸을 채웁니다. / 마지막 판단과 검수는 / 사람 몫입니다.",
    18: "영상은 / 엔진 4 + 스튜디오 3으로 나눠 봅니다. / 오늘은 개념만.",
    19: "도구는 바뀌고 / 구조는 남습니다 — / L1에서 L4로 갈수록 / 내 손을 떠나 시스템이 일합니다.",
    20: "여기서부터는 / 기록관리 전문가의 원래 자리에서 출발합니다 — / 1870년 종이 한 장입니다.",
    21: "1870년 종이 한 장에 / 오늘 계약서의 항목이 / 전부 들어 있습니다.",
    22: "독음만으로는 부족합니다. / 뜻과 오늘의 언어를 / 1:1로 붙입니다.",
    23: "쉬시기 전에 / 숫자 하나만 보시죠. // 40세면 / 체감 인생의 76.5%가 / 이미 지나갔습니다. // 남은 23.5%는 / 판단과 새로운 경험에 / 쓰십시오.",
    24: "다섯 단어가 자주 뒤섞입니다. / 층이 다릅니다.",
    25: "API · 플러그인 · 커넥터 · 스킬 · MCP — / 다섯 층을 구분하면 / 붙일 곳이 정해집니다.",
    26: "설치 수 1위부터 골랐습니다 — / 네 층, 그리고 / 목적별 세 줄.",
    27: "설치 수 1위 목록 다음에는, / 오늘 소개한 사이트가 실제로 열어 둔 문입니다 — / 우리 MCP부터.",
    28: "말 한마디로 / 업무 도구가 됩니다.",
    29: "에이전트 4명이면 / 하루 업무가 됩니다.",
    30: "이건 / 내 PC에서 도는 / 에이전트 런타임입니다.",
    31: "공식 PDF 75건을 읽혀 / 규칙 13개로 바꿨습니다. / 52건 → 경보 23건, / 0.31초.",
    32: "탐지 규칙은 / 번호 열셋에 / 하위 변형 넷, / 세부 열일곱 개입니다. // 모든 경보에 / 근거 조문과 대응 절차를 붙입니다.",
    33: "브라우저를 붙이는 건 / 도구 선택이 아니라 / 권한 선택입니다 — / 컴퓨터 유즈는 화면, / 브라우저 유즈는 구조입니다.",
    34: "은행마다 열 이름이 다릅니다. / 하나의 자금으로 / 이어 붙입니다.",
    35: "숫자 세 개만 / 기억하십시오.",
    36: "파일은 PC를 떠나지 않습니다. / 0바이트.",
    37: "규정을 바꾸면 / 어떤 거래가 뒤집히는지, / 표본이 아니라 / 경계값으로 확인합니다.",
    38: "은행은 이미 이렇게 합니다 — / AI가 먼저 멈춰 세우고, / 마지막 판단과 설득은 / 사람이 맡습니다.",
    39: "압축 풀고 / start.sh 한 줄이면 / 오늘 오후에 같은 화면입니다.",
    40: "배포본 네 종, / 1쪽부터 그대로 보시면 됩니다.",
    41: "오늘 가져가실 것은 / 세 문장입니다.",
}
# 화면 · 클릭 — 앞의 «N장 —» 은 쪽번호가 밀릴 때마다 어긋나서 걷어냈다(장 번호는 콘솔이 따로 보여 준다).
DO = {
    1: "오늘의 다섯 모듈만 짚고 넘어갑니다.",
    2: "세 장면만 짚고 2분 안에 넘어갑니다.",
    4: "리더보드 링크는 새 탭에서 30초만.",
    5: "네 도구의 역할 차이.",
    6: "01~12 카드 네 장씩 세 줄 → 맨 아래 13번 헬륨 띠. ChatGPT·Anthropic 두 장만 한 줄씩, 나머지는 도구 이름과 한 줄만 훑기.",
    8: "브라우저·데스크톱·터미널 권한 게이지.",
    9: "위쪽 로컬 3종, 아래쪽 임대 GPU.",
    10: "3칸 카드(1대·병목·N대) → 아래 표의 '망분리·보안' 줄 → 결론 줄(분업)만 짚습니다.",
    11: "8종 마스터 표 — 활동 무대 → SELF-WAKE → HITL 세 열만 훑기.",
    12: "글로벌 5 → 한국 6 카드만, 날짜 네 곳(10.14·12.15·12.16·12.29)과 아래 하루 사용자 띠만 짚습니다.",
    13: "5 빌딩블록 → Operation Approvals 띠 → 오른쪽 FIU 관점 3줄만.",
    14: "왼쪽 4층(비서→오케스트레이션→브라우저→구독·로컬)만 훑고, 맨 아래 띠 ‘유통기한 한 달 — 스킬·하네스·메모리’ 한 줄.",
    15: "왼쪽 세 장면(용산 바둑 로봇·디지털동행플라자·CES 2027) → 오른쪽 본다·판단한다·움직인다 → 아래 FIU 띠.",
    16: "3부의 문 — 여섯 장 13분 예고만.",
    17: "특화 AI 6종 카드만.",
    18: "영상은 재생하지 않고 포스터만.",
    19: "L1 → L4 네 단계.",
    20: "4부의 문 — 소문기 탭으로 바로.",
    21: "소문기 탭 → 4단 읽기(원문·독음·국역·오늘의 계약서) → 구절 ①②③④.",
    22: "같은 탭 — 어휘 표 6개 + 구절 카드 왕복 1회.",
    23: "왼쪽 쇼츠 캡처 두 장(48.7초 · 53.7초) → 체감 시계 눈금 50%·76.5% → 화두 띠. 세로 호흡으로 한 문장씩 — 2분 뒤 휴식 선언.",
    24: "실전 문 — 휴식 뒤 재개 안내.",
    25: "다섯 연결 계층.",
    26: "4층 카드의 숫자만 → 아래 테크트리 3줄 → ‘절차→인증→표준→실행’ 한 줄.",
    27: "우리 MCP 4 · 영상 3 · 공공 4 · 개발 3 — 주소만 짚고 넘어갑니다.",
    28: "다섯 문장 프롬프트.",
    29: "harness 마켓 → 팀 구성.",
    30: "ANA 화면.",
    31: "하네스 탭 → 에이전트 4 카드 → R9~R13 카드 → 우측 숫자.",
    32: "① 분할·현금 → ② 계좌 우회 → ③ 가상자산·신규·해외 → ④ 자체감사 순으로 4칸만 훑고, R12·R13 자체감사는 한 줄로.",
    33: "browser-agents/ 상단 → 실시간 CUA → 3계층 띠 → 6종 카드.",
    34: "실습 탭 → 기관 카드 6개 스크롤.",
    35: "세 숫자만.",
    36: "실습 탭 정답 토글 → 분석기 탭 샘플 6종 → 경보 1건 → STR 초안 → 가상 2만 건 → 열 매퍼 → 맨 아래 사례 박스(교보문고 10만 권 거절) 한 줄.",
    37: "분석기 뒤, 왼쪽부터 30초씩 → 반례 두 줄만 크게 → 브라우저 데모.",
    38: "왼쪽 3단 그림(카카오뱅크) → 오른쪽 4단과 실제 화면 한 컷 → 라이브 번호만 안내.",
    39: "드라이브 ANA 스탠드얼론 폴더.",
    40: "붙임 PDF 4종.",
    41: "정리 3문장.",
}
TARGET = {
    14: "../agent-stack/", 15: "../agent-stack/#physical",
    21: "../case-somungi/", 22: "../case-somungi/", 23: "https://www.youtube.com/shorts/YkQ6V5YGBbI",
    26: "../prompts/", 31: "../harness/", 32: "../harness/", 33: "../browser-agents/", 34: "../practice/",
    37: "../harness/semantic-diff.html",
    38: "https://twilio-voice-law-agent.onrender.com/desk",
    "s34b": "../harness/#masker", "quiz": "../quiz/",
}
CUTS = [
    {"slide": 27, "min": 2, "alt": "“라인업은 포털에 정리해 두었습니다” 한 문장"},
    {"slide": 35, "min": 1, "alt": "앞 장에서 이미 숫자를 말했으므로 생략"},
    {"slide": 40, "min": 3, "alt": "배포 장표에서 “배포본은 포털에”로 통합"},
    {"slide": 41, "min": 2, "alt": "채팅에 링크만"},
    {"slide": 29, "min": 3, "alt": "ANA 장표로 바로 연결"},
    {"slide": 25, "min": 3, "alt": "“연결 5층은 포털에” 한 문장"},
    {"slide": 33, "min": 2, "alt": "“포털 /browser-agents/에 정리” 한 문장"},
]

# ── 47장 체제(2026-12-21) — 37~42에 kofiu-harness 실습 캡처 6장이 들어와 기존 37~41이 43~47로 밀렸다.
SHIFT_AT = 37
SHIFT_BY = 6
HARNESS_SAY = {
    37: "첫 화면부터 / 실측 숫자로 시작합니다 — / 6개 기관 52건, / 경보 23건, / 0.31초.",
    38: "여섯 파일이 / 52건으로 묶여 / 23경보 — / 37밀리초, / 전송 0회.",
    39: "경보에는 / 근거가, / 초안에는 / 서명이 붙습니다.",
    40: "지우고 나서 / 넣습니다 — / 49건 마스킹, / 0바이트.",
    41: "실행한 결과만 / 채점됩니다 — / 다섯 미션, / 5/5.",
    42: "5/5 · 17초 · / 인증 코드 KOFIU-5M-KC6W-5OOU — / 확인서까지 / 한 번에.",
}
HARNESS_DO = {
    37: "하네스 첫 화면 — LIVE RESULT 숫자(52건·23경보·100/100·0.31s·527/527)와 4 에이전트·5 스킬·R1~R13 띠를 짚는다.",
    38: "왼쪽 병합 목록 6파일 → 아래 KPI 52·23·100·37ms → 오른쪽 경보 A001·A002·A003·A004.",
    39: "왼쪽 경보 목록 → 오른쪽 STR 초안 카드 → 오른쪽 세 factbox(R1b·R11·R7)와 STR 3문서.",
    40: "왼쪽 전/후 비교 표 → 오른쪽 마스킹 49건 6칸 → 0바이트 factbox.",
    41: "왼쪽 미션 5종 행 → 오른쪽 배지·5/5·관세청 9건→3경보·복원 9건.",
    42: "왼쪽 배지·인증 코드·수료 리포트 3버튼 → 오른쪽 확인서(.doc) 미리보기.",
}
HARNESS_TARGET = {n: "../harness/" for n in range(37, 43)}


def _shift_keys(mapping: dict, harness: dict | None = None) -> dict:
    out = {}
    for k, v in mapping.items():
        if isinstance(k, int) and k >= SHIFT_AT:
            out[k + SHIFT_BY] = v
        else:
            out[k] = v
    if harness:
        out.update(harness)
    return out


SAY = _shift_keys(SAY, HARNESS_SAY)
DO = _shift_keys(DO, HARNESS_DO)
TARGET = _shift_keys(TARGET, HARNESS_TARGET)
CUTS = [dict(c, slide=(c["slide"] + SHIFT_BY if c["slide"] >= SHIFT_AT else c["slide"])) for c in CUTS]

def plain(s: str) -> str:
    # 태그는 공백으로 바꾼다 — `<b>AI</b>활용` 같은 경계에서 낱말이 붙지 않게.
    s = TAG_RE.sub(" ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def slides_of(deck: str) -> list[dict]:
    m = TK_RE.search(deck)
    rec = [int(x) for x in m.group(1).split(",") if x.strip()] if m else []
    slides = []
    for i, (attrs, body) in enumerate(SECTION_RE.findall(deck)):
        nm = NOTES_RE.search(attrs)
        notes = plain(nm.group(1)) if nm else ""
        # 본문 장표는 <h2 class="slide-h">, 표지는 <h1> — 둘 다 제목으로 읽는다(2026-12-14)
        h1 = H1_RE.search(body) or H2_RE.search(body)
        title = plain(h1.group(1)) if h1 else ""
        slides.append({"n": i + 1, "title": title, "notes": notes,
                       "rec": rec[i] if i < len(rec) else 0})
    return slides


def build() -> str:
    deck = DECK.read_text(encoding="utf-8")
    slides = slides_of(deck)
    total = sum(s["rec"] for s in slides)
    data = {"total": TOTAL_MIN, "deckMinutes": total, "count": len(slides),
            "source": "lecture_deck.html", "slides": slides}
    body = json.dumps(data, ensure_ascii=False, indent=1)
    return (
        "/* 자동 생성 — tools/build_presenter.py\n"
        "   원본: lecture_deck.html (data-notes · h1 · TK_REC)  ·  직접 고치지 말고 재생성하세요.\n"
        f"   장표 {len(slides)}장 · 권장 시간 합계 {total}분 */\n"
        f"window.KOFIU_DECK_DATA={body};\n"
    )


def cue_segments(slides: list[dict]) -> list[dict]:
    """장표 권장 시간 → 120분 큐시트 구간(오프닝·휴식·S26 분할·3부 포함)."""
    segs: list[dict] = []

    def add(sid: str, mins: int, kind: str, slide: int, label: str, say: str, do: str, target,
            code: str = ""):
        segs.append({"id": sid, "min": mins, "kind": kind, "slide": slide, "code": code,
                     "label": label, "say": say, "do": do, "target": target})

    add("open", OPEN_MIN, "open", 1, "오프닝 — 화면공유",
        "오늘 120분은 / AI를 ‘구경’하는 시간이 아니라, / 내 업무에 붙이는 시간입니다.",
        "장표 1장 전체화면 · 마이크 확인 · 채팅에 질문 안내", None, "OPEN")
    for s in slides:
        n = s["n"]
        if s["rec"] <= 0:      # 섹션 표지(권장 0분) 는 구간을 만들지 않는다 — 앞 구간에 이어 말한다
            continue
        if n == BREAK_AFTER_SLIDE + 1:
            add("break", BREAK_MIN, "break", 0, "휴식",
                "10분 휴식입니다. // 15:07에 2부 시작합니다.",
                "채팅 공지 → 분석기 샘플 6종 미리 한 번 돌리기 → 마이크 해제 확인", None, "BREAK")
        if n == SPLIT_SLIDE:
            for sid, mins in S34_SPLIT:
                say = ("파일은 PC를 떠나지 않습니다. / 0바이트." if sid == "s34a" else
                       "지운다 / 묻는다 / 되돌린다. / 이 순서가 전부입니다.")
                do = (DO[SPLIT_SLIDE] if sid == "s34a" else
                      "#masker 가상 샘플 → 마스킹 실행 → 프롬프트 복사 → 예시 AI 답변 → 0바이트 복원")
                label = ("6개 기관 실습 — 무전송 분석기 3단계" if sid == "s34a"
                         else "개인정보 — 지운다·묻는다·되돌린다")
                add(sid, mins, "slide", SPLIT_SLIDE, label, say, do,
                    TARGET.get(sid) or ("../harness/#analyzer" if sid == "s34a" else None),
                    "S34" if sid == "s34a" else "S34-2")
            continue
        dur = s["rec"] - (OPEN_MIN if n == 1 else 0)
        if dur <= 0:
            raise SystemExit(f"장표 {n} 권장 시간이 오프닝보다 짧습니다: {s['rec']}")
        add(f"s{n:02d}", dur, "slide", n, s["title"], SAY.get(n, ""), DO.get(n, ""),
            TARGET.get(n), f"S{n:02d}")
    for sid, mins, slide in TAIL:
        say = {"quiz": "정답을 채팅에 먼저 올리신 두 분께 스타벅스 카드 2만원.",
               "qa": "답하지 못한 질문은 자료와 함께 회신드리겠습니다.",
               "close": "자료는 포털에 그대로 있습니다. 오늘 오후에 한 번만 직접 돌려 보세요."}[sid]
        do = {"quiz": "47장 퀴즈 3문항 → 채팅 정답 확인",
              "qa": "채팅 질문 읽기 — Q&A 15선 카드로 15초 답변",
              "close": "마무리 한 줄 · 자료 링크 채팅에 남기기"}[sid]
        label = {"quiz": "퀴즈 3문항", "qa": "현장 Q&A", "close": "마무리"}[sid]
        add(sid, mins, sid, slide, label, say, do, TARGET.get(sid),
            {"quiz": "QUIZ", "qa": "Q&A", "close": "END"}[sid])

    t = 0
    hh, mm = (int(x) for x in START_CLOCK.split(":"))
    for i, s in enumerate(segs):
        s["i"] = i
        s["t"] = t
        mins = hh * 60 + mm + t
        s["clock"] = f"{mins // 60:02d}:{mins % 60:02d}"
        s["end"] = f"{(mins + s['min']) // 60:02d}:{(mins + s['min']) % 60:02d}"
        t += s["min"]
    if t != TOTAL_MIN:
        raise SystemExit(f"큐시트 합계가 {t}분입니다 — {TOTAL_MIN}분이어야 합니다.")
    covered = {s["slide"] for s in segs if s["slide"]}
    rec = {s["n"]: s["rec"] for s in slides}
    missing = [n for n in range(1, len(slides) + 1) if rec.get(n, 0) > 0 and n not in covered]
    if missing:
        raise SystemExit(f"큐시트에 빠진 장표: {missing}")
    return segs


def build_cuesheet(slides: list[dict]) -> str:
    segs = cue_segments(slides)
    data = {
        "date": "2026-12-21", "startClock": START_CLOCK, "total": TOTAL_MIN,
        "deckMinutes": sum(s["rec"] for s in slides),
        "source": "lecture_deck.html TK_REC + 120분 큐시트 (오프닝 2분 · 휴식 10분 · S35 3+2분)",
        "segments": segs, "cuts": CUTS,
    }
    body = json.dumps(data, ensure_ascii=False, indent=1)
    return (
        "/* 자동 생성 — tools/build_presenter.py\n"
        "   원본: lecture_deck.html (TK_REC) + documents/fiu-lecture-plan/120분_강연_큐시트.md\n"
        f"   구간 {len(segs)}개 · 합계 {TOTAL_MIN}분 ({START_CLOCK}–16:00) */\n"
        f"window.KOFIU_CUESHEET={body};\n"
    )


def main() -> int:
    deck = DECK.read_text(encoding="utf-8")
    slides = slides_of(deck)
    js = build()
    cue = build_cuesheet(slides)

    if "--check" in sys.argv:
        cur = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        cur_cue = OUT_CUE.read_text(encoding="utf-8") if OUT_CUE.is_file() else ""
        if cur == js and cur_cue == cue:
            n = len(json.loads(re.search(r"window\.KOFIU_DECK_DATA=(.*);\s*$", js, re.S).group(1))["slides"])
            nseg = len(json.loads(re.search(r"window\.KOFIU_CUESHEET=(.*);\s*$", cue, re.S).group(1))["segments"])
            print(f"OK — presenter/deck-data.js 최신 (장표 {n}장) · cuesheet-data.js 최신 (구간 {nseg}개)")
            return 0
        print("STALE — presenter/deck-data.js 또는 cuesheet-data.js 가 lecture_deck.html 과 다릅니다. "
              "python3 tools/build_presenter.py 로 재생성하세요.")
        return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(js, encoding="utf-8")
    OUT_CUE.write_text(cue, encoding="utf-8")
    data = json.loads(re.search(r"window\.KOFIU_DECK_DATA=(.*);\s*$", js, re.S).group(1))
    cue_data = json.loads(re.search(r"window\.KOFIU_CUESHEET=(.*);\s*$", cue, re.S).group(1))
    empty = [s["n"] for s in data["slides"] if not s["notes"]]
    print(f"wrote {OUT.relative_to(ROOT)} — 장표 {data['count']}장 · "
          f"노트 {sum(len(s['notes']) for s in data['slides']):,}자 · 권장 {data['deckMinutes']}분")
    print(f"wrote {OUT_CUE.relative_to(ROOT)} — 구간 {len(cue_data['segments'])}개 · "
          f"{cue_data['startClock']}–16:00 {cue_data['total']}분")
    if empty:
        print(f"경고: 발표자 노트가 빈 장표 {empty}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
