#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""포털 통합 검색 정적 인덱스 생성기 — assets/search-index.js

브라우저는 이 파일 하나만 읽고(네트워크 요청 0건) 제자리에서 필터링한다.
항목을 고치면 이 파일을 고치고 다시 실행한다.

    python3 tools/build_search_index.py           # 생성
    python3 tools/build_search_index.py --check    # 저장본과 같은지 확인(다르면 exit 1)

항목 형식
    c  분류  slide(웹 덱 장표) · page(포털 페이지 절) · doc(PDF·ZIP 자료) · term(도구·용어)
    n  장표 번호(장표만)
    t  제목        d  한 줄 설명        u  이동 주소        k  검색 키워드
"""
from __future__ import annotations

import html
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "assets", "search-index.js")
UPDATED = "2026-12-19"

# ── 1. 웹 덱 장표 — lecture_deck.html 에서 그때그때 읽는다 ────────────────────
# (장 번호를 손으로 적어 두면 장이 추가될 때마다 한 칸씩 어긋난다. 2026-12-14 32장부터 자동.)
DECK = os.path.join(ROOT, "lecture_deck.html")
_SEC_RE = re.compile(r'(?=<section[^>]*class="slide)')
COVER_DESC = "2026.12.21 14:00–16:00 · 온나라 PC 영상회의 · 강사 송창기 · 오늘의 다섯 모듈"


def _plain(x: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(x))).strip()


def _first_sentence(notes: str, limit: int = 96) -> str:
    s = _plain(notes)
    m = re.match(r"(.+?[.。])\s", s + " ")
    t = (m.group(1) if m else s).strip()
    return t if len(t) <= limit else t[: limit - 1].rstrip() + "…"


def _keywords(*parts: str) -> str:
    seen, out = set(), []
    for part in parts:
        for w in re.split(r"[^0-9A-Za-z가-힣+]+", part or ""):
            w = w.strip()
            if len(w) < 2 or w in seen:
                continue
            seen.add(w)
            out.append(w)
    return " ".join(out)


def deck_entries():
    src = open(DECK, encoding="utf-8").read()
    chunks = [c for c in _SEC_RE.split(src) if c.startswith("<section")]
    slides, sects = [], []
    for n, ch in enumerate(chunks, 1):
        cls = re.match(r'<section[^>]*class="([^"]*)"', ch).group(1).split()
        mn = re.search(r'data-notes="(.*?)"', ch, re.S)
        notes = mn.group(1) if mn else ""
        mt = (re.search(r'<h1[^>]*>(.*?)</h1>', ch, re.S)
              or re.search(r'<h2[^>]*class="slide-h[^"]*"[^>]*>(.*?)</h2>', ch, re.S))
        title = _plain(mt.group(1)) if mt else ""
        mk = re.search(r'class="kicker"[^>]*>(.*?)<span class="venue"', ch, re.S)
        kick = _plain(mk.group(1)) if mk else ""
        ms = re.search(r'<p class="sub">(.*?)</p>', ch, re.S)
        sub = _plain(ms.group(1)) if ms else ""
        if "sect" in cls:
            no = re.search(r'class="sect-no">([^<]*)<', ch)
            kk = re.search(r'class="sect-k">([^<]*)<', ch)
            ds = re.search(r'class="sect-s">([^<]*)<', ch)
            desc = _plain(ds.group(1)) if ds else _first_sentence(notes)
            head = f"{no.group(1).strip()} · {title} — 섹션 표지" if no else f"{title} — 섹션 표지"
            sects.append((n, head, desc, _keywords("섹션 표지", _plain(kk.group(1)) if kk else "", title, desc)))
        else:
            desc = COVER_DESC if n == 1 else (sub or _first_sentence(notes))
            slides.append((n, title, desc, _keywords(kick, title, sub, desc)))
    return slides, sects


SLIDES, SECTS = deck_entries()

PAGES = [
    ("#intro", "설립 25주년 인트로 영상 (42초 · 오프닝 필름)",
     "고지도 → 빛의 궤적 → 광화문의 밤 → 정부서울청사 → AI 분석 상황실 → 타이틀 · 720p 13.6MB 스트리밍과 원본 29.2MB · 여섯 구간 이동 · 같은 자리에서 51초 시네마 키네틱으로 1클릭 전환",
     "#intro", "인트로 영상 오프닝 필름 25주년 설립 25주년 mp4 42초 스트리밍 내려받기 광화문 정부서울청사 AI 상황실 타이틀 구간 이동 한국어 내레이션 성우 탭 전환"),
    ("#intro", "숫자로 보는 FIU 25주년 — 시네마 키네틱 영상 (51초 · 1부 도입)",
     "가상자산 STR 62,055건 · 312배 · 누적 1,333,391건 · 43명 · 평균 5개월 · 2027년 100억 원 · 2028 FATF RBA — 끊이지 않는 시네마 B-roll 위에 Pillow로 그린 결정적 숫자(오탈자 0건) · 720p 23.3MB 스트리밍 · 아홉 구간 이동 · 제작 키트 tools/cinema-kinetic-harness",
     "#intro", "시네마 키네틱 숫자로 보는 FIU 25주년 51초 영상 mp4 62,055 312배 1,333,391 43명 5개월 100억 RBA FATF 2028 키네틱 타이포 스트리밍 내려받기 cinema kinetic"),
    ("#intro", "화룡진군 에디션 — 개조식 브리핑 영상 (1분 54초 · 1080p)",
     "삼국지 V 「화룡진군」 102 BPM 다운비트마다 넘어가는 14개 개조식 카드 — 일시 · 120분 구성 · 52→23 · 보안 3단계 · 0B · 기관 프리셋 · 회귀 검사 · 12.21 · 자막 .srt 16큐 · 1920×1080 27.7MB",
     "#intro", "화룡진군 개조식 브리핑 영상 1분54초 1080p mp4 삼국지V BGM 다운비트 컷 52건 23경보 0B 49건 3ms 회귀검사 12.21 자막 srt 내려받기 개조식 불릿 hualong bullet briefing"),
    ("#fiu-2026", "숫자로 보는 25주년 — 금융정보분석원(FIU)의 현재",
     "2026.11.23 설립 25주년·제20회 자금세탁방지의 날 RBA·RBS 고도화 · 가상자산 STR 312배(199→62,055) · 전체 STR 1,333,391건 · 심사분석 43명·평균 5개월 · 2027 예산 100억(81+19) · 2028 FATF 5차 평가",
     "#fiu-2026", "FIU 지표 통계 312배 가상자산 STR 의심거래보고 1,333,391 43명 5개월 100억 예산 체이널리시스 FATF 5차 2028 RBA 위험기반 감독 고위험 제20회 자금세탁방지의 날 설립 25주년 심사분석"),
    ("#course", "12·21 특강 3단계 체험 코스 (1분 → 3분 → 5분)", "설치·로그인 없이 순서대로 누르는 체험 코스 · 진행 표시는 이 브라우저에만 저장",
     "#course", "3단계 코스 체험 진행 표시 1분 3분 5분 따라하기"),
    ("#harness", "KoFIU 실무 하네스 전용관 (포털 배너)", "에이전트 4·스킬 5·공식 PDF 75건 · 6개 기관 0.31초 · ZIP 내려받기",
     "#harness", "하네스 전용관 배너 kofiu-harness zip 내려받기 에이전트 4 스킬 5 75건"),
    ("#bench", "실측 벤치마크 — 표본·조건·한계", "마스킹 정밀 71.5~79.5%·재현 100% · 합성 300문서 0.05초 · 6개 기관 52행 0.31초 · 과잉 227건과 메모 성명 재현 0%까지 같은 표에",
     "#bench", "실측 벤치마크 정밀도 재현율 표본 합성 과잉 미탐 한계 가정 마스킹 0.05초 0.31초 3.12초 50,000건 name-list"),
    ("#tool-finder", "우리 부서 AI 도구 1분 추천기", "보안 등급·주 업무·환경 세 가지를 고르면 추천 조합과 주의사항이 바로 나온다",
     "#tool-finder", "도구 추천기 위젯 1분 추천 우리 부서 조합 보안 등급 업무 환경 선택"),
    ("#architecture", "6계층 에이전트 아키텍처 — FIU 업무에 옮긴 구조 (+ 워크플로·에이전트·하네스 용어 정리)", "LLM·RAG·MCP·가드레일 여섯 층을 이 하네스가 실제로 도는 구성으로 · 아래에 워크플로·에이전트·하네스 비교표·에이전틱 워크플로·빠지면 생기는 일",
     "#architecture", "6계층 아키텍처 구조 용어 정리 워크플로 에이전트 하네스 에이전틱 워크플로 비교표 얇아지는 두꺼워지는 권한 상한 관측 MCP A2A 비개발자 설명"),
    ("#live-qa", "실시간 Q&amp;A — 카톡 채널 @lecture_qna · 질문 보드", "강연 중 카톡으로 질문하면 AI가 먼저 답하고 강사가 덧붙인다 · 같은 질문이 웹 보드에 실시간으로 쌓여 강연장 스크린에 그대로 · QR 2종(외부 요청 0건)",
     "#live-qa", "실시간 Q&A 큐앤에이 카톡 질문 lecture_qna 질문 보드 lecture-qna-kakao.vercel.app 채널 QR 강연 질의응답"),
    ("#program", "다섯 모듈, 서른아홉 장 (커리큘럼)", "모듈 01~05 — AI 지형·환경·파워유저·기록에서 금융으로·실전",
     "#program", "커리큘럼 다섯 모듈 41장 강의 구성 모듈 개인 AI 워크벤치 피지컬 AI"),
    ("#quick", "바로 쓰는 열네 가지", "웹 덱·인트로 영상·PPTX·실전 퀴즈·하네스 설치·소문기·전용관·브라우저 6종·엑셀 실습·ANA 패키지·PDF·3D 부록",
     "#quick", "바로가기 바로 쓰는 열네 가지 링크 모음 퀴즈 인트로 영상"),
    ("#blender", "Claude × Blender — 라이브·헤드리스 3D 제작 (포털 섹션)", "연결 2방식 · 숫자 5원칙 · 역할 분담 · 처방전 4 · 부록 페이지 바로가기",
     "#blender", "클로드 블렌더 3D 제작 부록 라이브 헤드리스 연결 방식 숫자 원칙"),

    ("quiz/", "실전 5문항 퀴즈 &amp; 내 업무 체크리스트", "보기를 누르면 즉시 정오답·해설·관련 페이지 링크 · 5항목 체크로 내일 아침 1~2분 액션 요약·복사 · 외부 요청 0건",
     "quiz/", "실전 퀴즈 5문항 채점 해설 딥링크 내 업무 체크리스트 1분 액션 복사 데이터 등급 마스킹 역복원 R1 R13 Windows start.bat 브라우저 에이전트 경계 부서 실행 카드"),
    ("quiz/#deptcard", "우리 부서 AI 도입 1쪽 실행 카드 (인쇄·공문 복사)", "부서 유형(심사·분석/기획·법령/일반 행정)과 데이터 등급을 고르면 퀴즈 점수·체크리스트와 합쳐져 A4 1쪽 카드가 바로 · 무전송",
     "quiz/#deptcard", "부서 AI 도입 실행 카드 1쪽 A4 인쇄 PDF 공문 메모 텍스트 복사 심사 분석 기획 법령 일반 행정 데이터 등급 원본 개인정보 사내 비공개 공개 서식"),
    ("presenter/", "발표자 콘솔 — 듀얼 창 0바이트 동기화", "공유 창은 깨끗하게, 보조 모니터에서는 현재·다음 장표 미리보기 · 발표자 노트 41장(A-/A+) · 세로 발화 호흡 지침(/ 짧은 여백) · 120분 타임키퍼 · 1클릭 시연 런처 — 덱과 즉시 동기화",
     "presenter/", "발표자 콘솔 presenter 듀얼 창 보조 모니터 동기화 BroadcastChannel 타임키퍼 노트 미리보기 이전 다음 장표 점프 시연 런처 P키 화면 공유 세로 발화 호흡 끊어 읽기"),
    ("presenter/#cue", "⏱️ 120분 라이브 큐시트 — 40구간 타이머", "14:00–16:00 구간별 권장 시간·핵심 한 줄·화면 안내 · 구간을 누르면 공유 창 장표가 따라 이동 · 시작/일시정지/다음 구간 · 지연 시 컷 제안",
     "presenter/", "큐시트 타이머 120분 시간 배분 구간 점프 라이브 발표자 시작 일시정지 다음 구간 휴식 퀴즈 Q&A 컷 리스트 지연"),
    ("#resources", "자료실 — 내려받기 전체 목록", "인트로 영상·마스킹기·Q&A·시각 가이드·PPTX·PDF·PNG·계획서·하네스 ZIP·샘플 6종",
     "#resources", "자료실 다운로드 내려받기 PDF PPTX ZIP 목록 크기"),

    ("harness/#missions", "🎯 실전 실습 미션 5종 — 직접 조작하면 자동 채점", "지운다·찾는다·넓힌다·보고한다·돌려쓴다 · 5/5 완료 시 연습용 수료 배지·인증 코드·요약 리포트(브라우저 안에서만)",
     "harness/#missions", "실습 미션 체크리스트 챌린지 수료 배지 인증 코드 자동 채점 수강생 심사위원 5종 hands-on"),
    ("harness/#quiz60", "⚡ 60초 KoFIU AI 보안·실무 핵심 퀴즈 (5문항)", "망분리·0바이트 마스킹·R1~R13·특금법 조문·결재 전 검증 — 보기를 누르면 즉시 채점·해설 · 결과는 확인서로",
     "harness/#quiz60", "퀴즈 60초 5문항 망분리 0바이트 R1 R13 특금법 조문 자가진단 채점 해설 이해도"),
    ("harness/#cert", "🎓 특강 이수 확인서·실습 결과 요약서(.doc) 발급", "소속(부서)·성명(선택) + 미션 5종 완료 현황 + 퀴즈 자가진단 → A4 .doc(WordprocessingML·UTF-8) 브라우저 로컬 생성 · 서버 전송 0B",
     "harness/#cert", "이수 확인서 수료증 실습 결과 요약서 doc 발급 소속 부서 성명 A4 워드 한글 연습용"),
    ("harness/#plan", "📝 현업 AI 적용 계획서(.doc) — 부서별 4주 실행 계획", "부서·담당업무(심사분석·기획·법무·정보화·일반행정) + 실무 프롬프트·0바이트 마스킹·STR 검토 흐름 → 적용 목표·보안 체크리스트(망분리·원문 미전송·개인정보 마스킹)·4주 계획 A4 .doc, 브라우저 로컬 생성 · 서버 전송 0B",
     "harness/#plan", "현업 AI 적용 계획서 doc 4주 실행 계획 부서 담당업무 망분리 보안 체크리스트 개인정보 마스킹 STR 검토 흐름 무전송 분석기 프롬프트 결재 초안"),
    ("harness/#diagnose", "🧭 현업 AI 도입 자가진단 — 5문항 · 100점 · 결과서(.doc)",
     "업무 유형·데이터 민감도·망분리 환경·반복 보고서·팀 AI 경험 → 즉시 100점 환산 준비도·등급·추천 하네스 기능 3종 + A4 결과서(.doc) · 브라우저 로컬 생성 · 서버 전송 0B",
     "harness/#diagnose", "자가진단 진단 5문항 100점 준비도 등급 추천 마스킹 STR 의견서 적용 계획서 결과서 doc 부서 현업 도입"),
    ("harness/#what", "하네스란 — WHAT 금융정보분석원 전용 AML 하네스", "에이전트 4·스킬 5·법령 DB·R1~R13 · 무엇이고 어떻게 쓰고 언제 쓰는가",
     "harness/#what", "하네스 소개 무엇 WHAT 구조 에이전트 AML"),
    ("harness/#analyzer", "무전송 엑셀 분석기 (6개 기관 통합·R1~R13·STR 초안)", "파일이 서버를 떠나지 않고 브라우저에서 계산 · 경보 23건·위험도 100 · 열 매핑 · 민감도 3단",
     "harness/#analyzer", "무전송 분석기 엑셀 분석 R1 R13 스머핑 열 매핑 민감도 STR 초안 0바이트 0.31초 경보"),
    ("harness/#analyzer", "⚙️ 규칙 임계치 직접 조정 — R1·R1b·R3·R6·R11 (즉시 재분석)", "슬라이더·숫자로 바꾸면 서버 전송 0회로 경보 수·위험도가 바로 갱신 · agency_profile.json 내려받아 CLI --rules 로 같은 기준",
     "harness/#analyzer", "규칙 임계치 직접 조정 커스텀 튜닝 슬라이더 분할 시간창 건당 기준금액 R1b 복수기관 R3 유출 비율 R6 심야시간 R11 환전 송금대행 한도 기본값 복원 agency_profile.json --rules"),
    ("harness/#masker", "0바이트 개인정보 마스킹·비식별화 전처리기", "성명·계좌·주민번호·전화·이메일·카드를 가명으로 · .xlsx 다중 시트 · AI 답변 원클릭 복호화(역복원)",
     "harness/#masker", "마스킹 비식별화 개인정보 가명처리 복호화 역복원 unmask 엑셀 xlsx 매핑표 0바이트"),
    ("harness/#masker", "📄 개인정보 비식별 처리 확인서(.doc) — 마스킹 실행 직후 발급", "항목별 탐지·치환 건수(성명·주민번호·계좌·연락처·이메일·카드) · 원문 0바이트 비전송 실측 · 처리 일시(KST) · 담당자·확인자 결재란 → A4 공문서형 .doc, 브라우저 로컬 생성 · 외부 전송 0B",
     "harness/#masker", "개인정보 비식별 처리 확인서 확인증 doc 비식별 조치 결과 건수 0바이트 비전송 KST 결재란 담당자 확인자 증적 마스킹 확인"),
    ("harness/#explorer", "법령 탐색기 — 조문·제재·통계·규칙", "특정금융정보법·시행령 조문과 제재공시·연차보고서 통계를 한 화면에서 찾는다",
     "harness/#explorer", "법령 탐색기 조문 특정금융정보법 시행령 제재공시 통계 검색"),
    ("harness/#agents", "전문 에이전트 4명", "str-analyst · kofiu-legal-advisor · cdd-sanction-checker · aml-report-writer",
     "harness/#agents", "에이전트 str-analyst kofiu-legal-advisor cdd-sanction-checker aml-report-writer 교차 검증"),
    ("harness/#skills", "실행형 스킬 5종", "str-pattern-detection · kofiu-regulations · aml-lifecycle-tracer · fiu-annual-report-insights · harness-setup",
     "harness/#skills", "스킬 detect_smurfing query_law trace_lifecycle match_typology harness-setup 설치"),
    ("harness/#demo", "3분 시연 영상", "여섯 기관에서 공문까지 — 하네스가 도는 장면을 그대로",
     "harness/#demo", "시연 영상 데모 demo mp4 3분"),
    ("harness/visual-guide.html#spectrum", "시각적 아키텍처 가이드 — 7개 SVG 도해", "LLM 경계·규모 스펙트럼·도메인 루프·세션 분리·도구/컨텍스트·망분리·Freehand · PNG 저장 ×2",
     "harness/visual-guide.html#spectrum", "시각 가이드 도해 SVG PNG 저장 아키텍처 스펙트럼 루프 세션 망분리 freehand 인쇄"),
    ("harness/docs-EXTENDING_FOR_YOUR_AGENCY.html", "다른 기관에서 10분 만에 쓰기", "열 이름 → 임계값 → 법령 → 서식 교체 순서 · 새 규칙 추가 예시",
     "harness/docs-EXTENDING_FOR_YOUR_AGENCY.html", "확장 가이드 다른 기관 적용 임계값 법령 서식 교체 커스터마이즈"),

    ("browser-agents/#axes", "컴퓨터 유즈 vs 브라우저 유즈 — 두 축", "화면 좌표로 누르는 컴퓨터 유즈, 접근성 트리·CDP로 다루는 브라우저 유즈",
     "browser-agents/#axes", "컴퓨터 유즈 브라우저 유즈 computer use browser use 두 축 접근성 트리 CDP 헤드리스"),
    ("browser-agents/#tools", "브라우저 도구 6종 카드", "Playwright CLI · agent-browser · BrowserSkill · ego lite · Aside · Browser Use 1.0 — 강점과 위험",
     "browser-agents/#tools", "6종 Playwright agent-browser BrowserSkill ego lite Aside Browser Use 비교 카드"),
    ("browser-agents/#chrome", "빅테크 크롬 에디션 3사", "Claude in Chrome · Gemini in Chrome · ChatGPT Chrome Extension — 내 브라우저 안의 에이전틱 크롬",
     "browser-agents/#chrome", "크롬 에디션 Claude in Chrome Gemini in Chrome ChatGPT 확장 Atlas Comet 브라우저 에이전트 빅테크"),
    ("browser-agents/#realtime", "2026-12 실시간 컴퓨터 유즈 — Groktimus·Skydive", "화면 픽셀을 실시간으로 받아 마우스·키보드로 바로 — 턴제와 무엇이 다른가, 공개된 것과 아닌 것",
     "browser-agents/#realtime", "Groktimus 그록티머스 Skydive 스카이다이브 실시간 컴퓨터 유즈 픽셀 스트림 턴제 OSWorld WebArena 벤치마크 금융보안원 AI 에이전트 17"),
    ("browser-agents/#table", "한눈에 보는 비교표", "6종 × 브라우저·조작 방식·로그인·비용·한계를 한 표로",
     "browser-agents/#table", "비교표 한눈에 표 로그인 비용 한계 정리"),
    ("browser-agents/#choose", "상황별 선택 가이드", "로그인이 필요 없다 / 필요하다 / 제품·대량 실행 — 세 갈래로 고른다",
     "browser-agents/#choose", "상황별 선택 가이드 로그인 필요 대량 실행 어떤 도구 고르기"),
    ("browser-agents/#security", "보안·비용·한계 — 여기서 사고가 난다", "로그인 세션 = 넘겨주는 권한 · 프롬프트 인젝션 · 가드레일은 샌드박스가 아니다 · 8가지 체크리스트",
     "browser-agents/#security", "보안 체크리스트 로그인 세션 권한 프롬프트 인젝션 가드레일 샌드박스 벤치마크 주의"),
    ("browser-agents/#glossary", "브라우저 에이전트 용어 11개", "컴퓨터 유즈·브라우저 유즈·실시간·지연·감사 추적·헤드리스·CDP·접근성 트리·SKILL.md 등",
     "browser-agents/#glossary", "용어 용어집 glossary 헤드리스 CDP 접근성 트리 SKILL.md"),
    ("browser-agents/#sources", "출처와 더 읽을거리 (2026-11-11 확인)", "공식 문서·README 링크 — 설치 전 최신 값 재확인 안내",
     "browser-agents/#sources", "출처 참고문헌 공식 문서 링크 확인일"),

    ("agent-stack/", "개인 AI 워크벤치 — 도구를 조합하는 법 (부록)", "AI 비서 · 오케스트레이션(Orca·Paseo·Tailscale) · 에이전트 브라우저(Aside·ego lite) · 구독과 로컬 LLM 네 층 · 유통기한 한 달, 남는 것은 스킬·하네스·메모리 표준 · 다음 물결 피지컬 AI",
     "agent-stack/", "개인 AI 워크벤치 에이전트 스택 도구 조합 비서 오케스트레이션 Orca Paseo Tailscale 에이전트 브라우저 Aside ego lite 구독 로컬 LLM Ollama ComfyUI QWEN Wan 피지컬 AI"),
    ("agent-stack/#stack", "네 층으로 쌓는 개인 AI 워크벤치 — 4계층", "앞문(AI 비서) · 판(오케스트레이션) · 손발(에이전트 브라우저) · 바닥(구독 + 로컬 LLM) — 층마다 역할이 다르다",
     "agent-stack/#stack", "4계층 스택 네 층 AI 비서 오케스트레이션 에이전트 브라우저 구독 로컬 LLM 하이브리드 헤르메스 피클 뮤즈 닷츠"),
    ("agent-stack/#session", "실제 세팅 — 한 현업자의 기록 (교수 세팅 메모)", "여러 세팅을 거쳐 Orca로 정착 · Claude·GPT·Antigravity 연동 · 오케스트레이션은 Claude · Orca+Tailscale 연결성 · 오르카는 무겁다 → Paseo · 유통기한 한 달",
     "agent-stack/#session", "실제 세팅 현업 교수 메모 Orca Claude GPT Antigravity Tailscale Paseo 연결성 유통기한 한 달"),
    ("agent-stack/#tools", "이름만 들어본 도구, 한 줄씩 — Hermes·Orca·Paseo·Tailscale·Aside·ego lite", "헤르메스 스킬 학습 고리 · Orca 병렬 worktree · Paseo 가벼운 오케스트레이션 · Tailscale 사설망 · Aside 승인 게이트 · ego lite Space 격리",
     "agent-stack/#tools", "도구 한 줄 헤르메스 Hermes Orca 오르카 Paseo 파세오 Tailscale 테일스케일 Aside 어사이드 ego lite 이고 라이트 브라우저 에이전트"),
    ("agent-stack/#lesson", "유통기한 한 달 — 그래도 남는 것 (스킬·하네스·메모리)", "도구는 바뀐다 — 특정 앱에 묶이지 않고 갈아탈 수 있게 스킬(SKILL.md)·하네스(역할 분담)·메모리(맥락과 기록) 표준을 잡아둔다",
     "agent-stack/#lesson", "유통기한 한 달 남는 것 스킬 SKILL.md 하네스 메모리 표준 갈아타기 앱 종속"),
    ("agent-stack/#physical", "다음 물결 — 화면 밖으로 나온 피지컬 AI", "용산전자상가 AI 바둑 로봇(커피 무료) · 서울 디지털동행플라자 로봇 도슨트 5곳 · CES 2027 휴머노이드(알렉스-02·삼성·LG 안전 인증) · VLA(Gemini Robotics·GR00T) · 본다→판단한다→움직인다",
     "agent-stack/#physical", "피지컬 AI Physical AI 로봇 용산전자상가 AI 바둑 로봇 커피 서울 디지털동행플라자 로봇 도슨트 CES 2027 휴머노이드 알렉스-02 삼성 LG VLA Gemini Robotics GR00T 서울대"),
    ("agent-stack/#fiu", "공직의 눈높이 — 지금 할 일은 로봇 도입이 아니다", "① 현장의 사진·문서·영상을 먼저 읽힌다 ② 되돌릴 수 없는 동작은 승인 경계 ③ 무엇을 했는지 기록으로 남기는 일(R1~R13)이 다음 시대의 연료",
     "agent-stack/#fiu", "공직 눈높이 FIU 로봇 도입 승인 경계 기록 R1 R13 피지컬 AI 읽고 멈추고 남기는 것"),

    ("blender/", "Claude × Blender — 라이브·헤드리스 3D 제작 5원칙", "연결 2방식(라이브·헤드리스) · 헤드리스 규칙 3 · 숫자 5원칙 · 감독·일꾼 역할 분담 · 처방전 4 · 부품 프롬프트 조립기 · 최종 검수 8항목 · 출처",
     "blender/", "클로드 블렌더 3D 제작 부록 라이브 헤드리스 연결 방식 커넥터 스크립트 렌더 숫자 프롬프트"),
    ("blender/#modes", "라이브 vs 헤드리스 — 연결 2방식과 세팅 A·B·C", "창을 띄워 실시간 조종 / 창 없이 스크립트 실행 · 공식 커넥터·커뮤니티 서버·헤드리스 규칙 3",
     "blender/#modes", "라이브 헤드리스 실시간 커넥터 커뮤니티 서버 blender -b 세팅 방법 단계별 스크립트"),
    ("blender/#five", "숫자 5원칙 — 물건 구분·직무 기술서·직교뷰·parts.json·1부품", "“멋지게” 대신 치수·예산·각도 · 캐릭터는 생성기, 가구·탈것은 코드 · 1 프롬프트 = 1 부품 최대 3바퀴",
     "blender/#five", "숫자 5원칙 원칙 다섯 물건 구분 직무 기술서 직교뷰 parts.json 1부품 3바퀴"),
    ("blender/#spec", "직무 기술서(Job Spec) 템플릿 — 매 빌드 전에 읽는 계약서", "단위 m · 원점 바닥 중앙 · 폴리곤 예산 · 재질 최대 3 · 베벨 · 같은 각도 비교 렌더 · OK 전 최종 렌더 금지",
     "blender/#spec", "직무 기술서 job spec 템플릿 단위 원점 예산 재질 베벨 비교 렌더 금지"),
    ("blender/#parts", "parts.json 부품 명세 — 숫자로 먼저 검토", "부품별 시작·끝·높이·폭·색·접합·간격 0 · 모양이 아니라 숫자를 검토",
     "blender/#parts", "parts.json 부품 명세 목록 시작 끝 높이 폭 색 접합 간격 예산"),
    ("blender/#views", "직교뷰 3장 — 정면·측면·윗면", "원근 없이·흰 배경·그림자 없이·같은 축척 · 1 m 기준선 · 겹쳐 보기 검수",
     "blender/#views", "직교뷰 정면 측면 윗면 도면 같은 축척 원근 그림자 기준선 레퍼런스"),
    ("blender/#builder", "부품 프롬프트 조립기 — 숫자만 넣으면 지시서", "부품명·시작/끝 좌표·높이·폭·색·접합·삼각형 예산·베벨 → 한 부품 지시서 생성·복사 · 브라우저 안에서만",
     "blender/#builder", "부품 프롬프트 조립기 생성기 지시서 좌표 예산 복사 도구"),
    ("blender/#roles", "감독·일꾼 역할 분담 — 계획은 감독, 한 부품은 일꾼", "세션 세 번에도 살아남는 계획은 감독, 프롬프트 하나로 끝나는 구현은 일꾼",
     "blender/#roles", "역할 분담 감독 일꾼 슈퍼바이저 워커 계획 검수 구현 모델"),
    ("blender/#fix", "막혔을 때 처방전 4 — 증상이 아니라 원인", "부품이 공중에 / 세션 한도 / 장난감 로봇 / 뒤통수 얼굴 — 원인과 처방",
     "blender/#fix", "처방전 문제 해결 부품 공중 세션 한도 장난감 로봇 얼굴 원인"),
    ("blender/#check", "최종 검수 8항목 — 감이 아니라 숫자", "단위·원점·간격 0·삼각형 예산·전체 크기·재질 3개·베벨·비교 렌더·OK 전 렌더 금지 · 브라우저 저장",
     "blender/#check", "최종 검수 체크리스트 8항목 간격 예산 크기 재질 베벨 비교 렌더 발사"),
    ("blender/#source", "출처 — YouTube Robin 「Claude x Blender 5분 해부」", "2026-12-06 확인 · 영상 설명을 옮기고 실습 템플릿·검수표를 덧붙임",
     "blender/#source", "출처 원본 영상 유튜브 Robin 클로드 블렌더 5분 해부"),

    ("practice/#files", "실습 파일 6종 — 기관마다 다른 여섯 개의 표", "국민·신한·농협·신협·VASP·핀테크 XLSX 내려받기",
     "practice/#files", "실습 파일 샘플 엑셀 xlsx 6종 국민 신한 농협 신협 VASP 핀테크 내려받기"),
    ("practice/#steps", "열 이름부터 통일하기 · 차례로 실행하기", "컬럼 매핑 → 통합 → 탐지 → 추적 4단계와 라이브 3클릭",
     "practice/#steps", "열 이름 통일 컬럼 매핑 4단계 가이드 라이브 3클릭 실행"),
    ("practice/#answer", "실습 정답 — 이 데이터에서 보이는 것", "1,200만 입금 → 4건 분할 → ATM 7회 → 거래소 이전의 실제 값",
     "practice/#answer", "정답 해설 결과 보이는 것 분할 ATM 거래소 실제 값"),

    ("case-somungi/#documentary", "1870년 소문기 — 원문·독음·뜻·오늘의 계약서", "네 구절만 환하게: 은량 오십량 · 삼분오리 · 의외성가 · 차주·증인·필집",
     "case-somungi/#documentary", "소문기 사례 원문 독음 국역 도판 문서 1870 조선"),
    ("case-somungi/#why", "왜 이 문서를 특강에 넣었나", "같은 질문 다른 매체 · 규제와 시장의 간극 · 보증과 교차검증 · 기록을 읽는 훈련",
     "case-somungi/#why", "사례 의의 왜 넣었나 규제 시장 간극 보증 교차검증 기록 읽기"),
    ("case-somungi/#resources", "소문기 자료 — PDF·HWPX·PPTX·카드뉴스 5컷·30초 영상", "보고서 2쪽과 발표 자료, 카드뉴스·모션까지 한 묶음",
     "case-somungi/#resources", "소문기 자료 PDF HWPX PPTX 카드뉴스 영상 내려받기"),

    ("faq/#q1", "Q1. 정말 서버로 안 보낸다면서요? 0바이트를 어떻게 증명합니까?", "FileReader·네트워크 탭·소스 3단 증명 — 보안·망분리",
     "faq/#q1", "0바이트 증명 네트워크 탭 FileReader 보안 망분리 Q1"),
    ("faq/#q3", "Q3. 로컬 LLM을 써야 합니까, 마스킹해서 보내도 됩니까?", "기준은 모델이 아니라 데이터 등급 — 등급별 3갈래 답",
     "faq/#q3", "로컬 LLM 마스킹 데이터 등급 판단 기준 클라우드 Q3"),
    ("faq/#q4", "Q4. 오탐·미탐이 나면 책임은 누구에게 있습니까?", "규칙 기반 도구의 성격과 최종 판단 책임 — 법령·책임",
     "faq/#q4", "오탐 미탐 책임 규칙 기반 판단 Q4"),
    ("faq/#q5", "Q5. 시행령 제7조 보고서 초안은 어디까지 써도 됩니까?", "①~⑥항목 1:1 초안 · 제출 전 보고책임자 검토 필수",
     "faq/#q5", "시행령 제7조 보고서 초안 항목 검토 제출 Q5"),
    ("faq/#q7", "Q7. 한 달 수만 건을 이걸로 감당할 수 있습니까?", "브라우저·CLI·로컬 중 어디서 돌리느냐에 따라 다르다 — 대용량",
     "faq/#q7", "대용량 수만 건 성능 처리 속도 Q7 벤치마크"),
    ("faq/#q8", "Q8. 우리 부서 엑셀은 열 이름이 완전히 다릅니다. 코드를 고쳐야 합니까?", "코드 수정 없이 열 매핑 드롭다운으로 — 타 부서 엑셀·매핑표 저장",
     "faq/#q8", "열 이름 다름 컬럼 매핑 코드 수정 타 부서 엑셀 Q8"),
    ("faq/#q10", "Q10. 모델을 바꾸면 하네스가 무너지지 않습니까?", "고정한 것은 실행 구조 — 모델 교체·로컬 LLM 전환",
     "faq/#q10", "모델 교체 클로드 로컬 LLM 전환 호환 Q10"),
    ("faq/#q12", "Q12. 테스트 527개는 무엇을 보장합니까?", "규칙이 정의대로 도는가 — 브라우저↔CLI 1:1 교차검증 포함",
     "faq/#q12", "테스트 527개 검사 보장 신뢰 회귀 Q12"),

    ("prompts/#grade", "데이터 등급 3갈래 — 프롬프트보다 먼저", "공개·일반 / 사내 비공개 / 개인정보·망분리 — FAQ Q3 기준 그대로 · 가명 데이터 전용",
     "prompts/#grade", "데이터 등급 공개 사내 비공개 개인정보 망분리 Q3 가명 데이터 전용 반출"),
    ("prompts/#builder", "실무 프롬프트 빌더 — 변수만 바꿔 12종 조립", "업무 선택 → 입력 변수 → 마스킹 자료 슬롯 → 출력 형식 고정 → 원클릭 복사 · 전부 브라우저 안에서",
     "prompts/#builder", "프롬프트 빌더 12종 변수 치환 마스킹 자료 슬롯 출력 형식 원클릭 복사 0바이트"),
    ("prompts/#p01", "P01 · STR 심사요지서 초안 (시행령 제7조 ①~⑥)", "보고기관·혐의 유형·보고 단계·문체를 고르고, 비식별 거래표로 6개 항목 초안",
     "prompts/#p01", "STR 심사요지서 시행령 제7조 요지서 초안 의심거래보고 6항목 보고서"),
    ("prompts/#p02", "P02 · 자금흐름 요약 — 분할·경유·종착", "구간 3분할·CTR 기준·분할 판단 창을 정해, 유입→분할→종착을 표로 고정",
     "prompts/#p02", "자금흐름 요약 분할 경유 종착 생애주기 CTR 1천만원 오픈뱅킹 ATM"),
    ("prompts/#p03", "P03 · 타 기관 거래내역 비교·이상징후 정리", "기관 간 시각·금액 대조, 규칙 히트의 유지·오탐·보류 판단과 이유",
     "prompts/#p03", "타 기관 비교 거래내역 대조 오탐 배제 이상징후 R9 기관 횡단 불일치"),
    ("prompts/#p04", "P04 · 법령 조문 발췌·비교", "쟁점 하나를 조·항·호 단위로 발췌해 법률·시행령·감독규정을 나란히 비교",
     "prompts/#p04", "법령 조문 발췌 비교 특금법 시행령 감독규정 시행일 쟁점 해석"),
    ("prompts/#p05", "P05 · 제재공시·보도자료 요약", "기관·사유·조치·시사점 네 칸과 우리 부서 점검 항목 3개",
     "prompts/#p05", "제재공시 보도자료 요약 기관주의 과태료 절차 누락 CTR CDD 점검"),
    ("prompts/#p06", "P06 · 공문·회의록 요약 — 결정·기한·담당", "결정 사항과 조치 목록(무엇·언제까지·누가·형식), 모호한 문장 질문 3개",
     "prompts/#p06", "공문 요약 회의록 결정사항 조치기한 담당 개조식 시행 공문"),
    ("prompts/#p07", "P07 · 열 매핑 점검 — 타 기관 양식 → 표준 7필드", "코드 수정 없이 열 이름을 표준 필드에 매핑하고, 확인 필요·대응 없음을 표시",
     "prompts/#p07", "열 매핑 컬럼 매핑 표준 7필드 타 기관 엑셀 양식 확인 필요 대응 없음"),
    ("prompts/#p08", "P08 · 규칙 검증 결과 리뷰 (R1~R13)", "경보를 위험도 순으로 재정렬하고 유지·오탐·보류 판단과 규칙 조정 제안",
     "prompts/#p08", "규칙 검증 R1 R13 경보 리뷰 민감도 오탐 판단 보류 임계값 조정"),
    ("prompts/#p09", "P09 · 수치 검산 — 합계·건수·비율", "합계·증감률을 다시 계산해 불일치와 원인 후보(반올림·단위·기간)를 표로",
     "prompts/#p09", "수치 검산 합계 건수 비율 증감률 반올림 단위 기간 불일치"),
    ("prompts/#p10", "P10 · 고문서 탈초·국역 — 원문·독음·국역", "차용증·소장·호적을 3단으로 옮기고 6요소와 오늘의 계약서 대응",
     "prompts/#p10", "고문서 탈초 국역 소문기 차용증 이두 필사 판독 6요소 오늘의 계약서"),
    ("prompts/#p11", "P11 · 기록물 기술(제목·생산자·연도) 초안", "기록관리기준표 항목을 근거와 함께 채우고 색인어 5개, 미상은 미상으로",
     "prompts/#p11", "기록물 기술 기록관리기준표 생산자 생산연도 보존기간 색인어 미상"),
    ("prompts/#p12", "P12 · 비식별화 감수 — 잔여 식별요소 점검", "마스킹 후 남은 식별 요소와 재식별 위험, 반출 가능·조건부·불가 결론",
     "prompts/#p12", "비식별화 감수 잔여 식별요소 재식별 준식별자 반출 가능 마스킹 검수"),
    ("prompts/#all", "12종 한눈에 — 넣는 것·나오는 것·기본 형식", "12종 전체를 한 표로 — 분류·슬롯·출력 형식 · 제목을 누르면 빌더에서 열림",
     "prompts/#all", "12종 한눈에 전체 목록 표 분류 슬롯 출력 형식 모음"),
    ("prompts/#check", "복사 전 세 가지 — 원문 0건·등급·검수", "붙이기 전 확인 세 줄 — 마스킹 확인, 등급에 맞는 곳, 검수할 사람",
     "prompts/#check", "복사 전 확인 원문 0건 데이터 등급 검수 보고책임자 오탐 미탐 책임"),
    ("prompts/#workbook", "실무 프롬프트 워크북 & Q&A 모범답안집(.doc) — 부서·난이도 필터",
     "12종을 부서 6·난이도 3으로 걸러 전문 복사 → A4 .doc(WordML·UTF-8 BOM) 한 부 · 프롬프트 전문 + Q&A 21문항 + 망분리 주의 6 + 체크 8",
     "prompts/#workbook", "워크북 .doc 답안집 부서 난이도 필터 전문 복사 WordML BOM A4 배포 강의 당일 이북 Q&A 모범답안 망분리 체크리스트 한글용"),
    ("prompts/#handout", "1장 요약 핸드아웃(.doc) — 프롬프트 12종 + AI 보안 수칙",
     "A4 한 장에 12종의 넣는 것·변수 + 보안 수칙 9 + 붙이기 전 3확인 + 오늘 3분 — 프린트해 책상 옆에 · .doc/한글용 .doc 로컬 생성 · UTF-8 BOM · 외부 전송 0B",
     "prompts/#handout", "핸드아웃 한장 요약 1장 인쇄 프린트 책상 보안 수칙 9 등급 가명 매핑표 로컬 LLM 검수 KST .doc A4 WordML"),

    ("doc1", "PDF · 고문서 한 장으로 보는 조선시대 금융대차 분석 (2쪽)",
     "원문 탈초·국역 · 계약 6대 조건 · 오늘의 STR 시사점", "case-somungi/고문서_한_장으로_보는_조선시대_금융대차_분석.pdf",
     "PDF 소문기 고문서 분석 보고서 2쪽 탈초 국역 STR 시사점"),
    ("doc2", "PDF · 2026 FIU 기록물관리 AI 교육계획서 (2쪽)",
     "공문 주제·일시·세부 내용 1:1 매칭 정규 계획서 v9", "assets/plan/2026_FIU_기록물관리_AI교육계획서_송창기.pdf",
     "PDF 교육계획서 공문 계획서 2쪽 일시 대상 방식 세부 내용"),
    ("doc3", "PDF · ANA 스탠드얼론 실행방법 가이드 (10쪽)",
     "압축 해제 → Windows는 start.bat 더블클릭 · macOS/Linux는 start.sh → 첫 로그인까지 명령 그대로", "assets/docs/01_실행방법_가이드.pdf",
     "PDF ANA 실행 가이드 설치 압축 해제 start.bat start.sh start-wsl.ps1 Windows 네이티브 WSL2 로그인 10쪽"),
    ("doc4", "PDF · ANA 스탠드얼론 실무 사용법 매뉴얼 (8쪽)",
     "무전송 분석기 · 법령 탐색기 · 실무 프롬프트 10선", "assets/docs/02_실무_사용법_매뉴얼.pdf",
     "PDF ANA 실무 매뉴얼 사용법 분석기 탐색기 프롬프트 10선 8쪽"),
    ("doc5", "PDF · 현장 Q&A 예상답변집 (9쪽, 15문항)",
     "보안·법령·기술·운영 15문항 — 15초 결론·60초 근거·근거 칩", "assets/docs/KoFIU_현장_QnA_예상답변집.pdf",
     "PDF Q&A 질문 답변 현장 15문항 보안 법령 기술 운영 근거"),
    ("doc6", "PDF · 수강생 1쪽 실무 치트시트",
     "상황별 도구 선택표 · 공직자 프롬프트 4선 · 망분리 3원칙", "assets/docs/KoFIU_AI_실무_치트시트_1쪽.pdf",
     "PDF 치트시트 1쪽 요약 도구 선택 프롬프트 망분리 인쇄"),
    ("doc7", "PDF · 120분 실강연 큐시트 (A4 9쪽)",
     "준비·브라우저 탭·장별 멘트·라이브 클릭 순서·비상 플랜·리허설 기록표", "assets/docs/120분_강연_큐시트.pdf",
     "PDF 큐시트 강연 운영 진행 리허설 비상 플랜 멘트"),
    ("doc8", "PDF · 전체 강의안 41쪽 (16:9)",
     "화면과 같은 41장 — 다크 섹션 표지 5장까지 그대로", "assets/lecture/생성형AI_활용_역량_강화_전체강의안_41장.pdf",
     "PDF 전체 강의안 41쪽 41장 섹션 표지 화면과 동일 인쇄 이메일 첨부 개인 AI 워크벤치 피지컬 AI"),
    ("doc9", "PDF · 인쇄용 강의안 36쪽 (16:9)",
     "배포용 — 다크 섹션 표지 5장을 뺀 본문 36쪽", "assets/lecture/생성형AI_활용_역량_강화_전체강의안_36장.pdf",
     "PDF 인쇄용 강의안 36쪽 배포 이메일 첨부 본문"),
    ("zip1", "ZIP · KoFIU 실무 하네스 패키지",
     "에이전트 4·스킬 5·R1~R13·법령 DB·테스트 527개·가상 데이터 생성기", "harness/kofiu-harness.zip",
     "ZIP 하네스 패키지 내려받기 에이전트 스킬 법령 테스트 527개"),
    ("zip2", "ZIP · visual-harness-guide 스킬·스크립트",
     "어떤 프로젝트든 같은 시각 가이드를 생성하는 Claude 스킬 + Python", "harness/visual-harness-guide-skill.zip",
     "ZIP 시각 가이드 스킬 스크립트 visual-harness-guide 생성기"),
]

# ── 3. 도구·용어 ─────────────────────────────────────────────────────────────
# (제목, 설명, 이동 주소, 키워드)
TERMS = [
    # 개념 — 워크플로 · 에이전트 · 하네스 (NAVER D2, 2026.12.08)
    ("워크플로 vs 에이전트", "다음 순서를 코드가 정하면 워크플로(체크리스트), 모델이 정하면 에이전트(비서) — 실행 경로를 그릴 수 있으면 에이전트를 쓰지 않는다",
     "#concepts", "워크플로 에이전트 구분 기준 차이 체크리스트 비서 에이전틱 워크플로 실행 경로 감사 추적 재현성 D2 네이버"),
    ("하네스(harness) — 모델을 감싸는 실행 골막", "루프·도구·기억·맥락·권한(상한·관측) 다섯 요소 · 모델은 생각하고 하네스는 일하게 만든다 · 얇아지는 절차 / 두꺼워지는 통제",
     "#concepts", "하네스 하네스 엔지니어링 harness 구성 요소 루프 도구 기억 상태 대화 이력 장기 기억 도메인 지식 맥락 컨텍스트 권한 승인 상한 관측 고삐 얇아짐 두꺼워짐"),
    ("MCP vs A2A", "MCP는 기능 호출(내 규칙 안에서 도구 부르기), A2A는 목표 위임(상대 에이전트에 맡기고 결과만 받기) — 기준은 상대가 도구인가 에이전트인가",
     "#concepts", "MCP A2A Agent2Agent 차이 기능 호출 목표 위임 도구 에이전트 프로토콜 위임 판단 과정"),

    # 범용 모델·도구
    ("Claude", "100만 토큰 문맥과 Artifacts — 긴 공문·법령·계약서를 통째로 읽고 보고서 완성도가 높다 (판단)", "lecture_deck.html#p4",
     "클로드 Claude Anthropic 긴 문맥 장문 요약 보고서 판단 artifacts"),
    ("ChatGPT", "파이썬 샌드박스로 10만 행 엑셀·CSV를 직접 정제·집계, 차트까지 재현 (정제)", "lecture_deck.html#p4",
     "챗지피티 ChatGPT OpenAI 샌드박스 Advanced Data Analysis 엑셀 정제 집계 차트"),
    ("Gemini", "200만 토큰으로 1시간 영상·음성·PDF를 한 번에 넣는 조사형 (조사)", "lecture_deck.html#p4",
     "제미나이 Gemini 구글 조사 멀티모달 200만 토큰 영상 음성 PDF"),
    ("Manus", "독립 클라우드 가상 컴퓨터에서 목표만 주면 계획-실행-산출물까지 (실행) · 공유 시 민감 데이터 주의", "lecture_deck.html#p4",
     "마누스 Manus 에이전트 샌드박스 가상 컴퓨터 실행 원스톱 크레딧"),
    ("Copilot", "GitHub 코드·문서 버전관리와 자동완성, Actions 자동화·Pages 배포까지 붙는 개발 인프라", "lecture_deck.html#p10",
     "코파일럿 Copilot GitHub 코드 자동완성 Actions Pages"),
    ("Cursor", "코딩 에이전트형 편집기 — 여러 파일을 한 번에 고치고 실행까지 확인한다", "browser-agents/#tools",
     "커서 Cursor 코딩 에이전트 IDE 코드 편집"),
    ("Claude Code", "터미널에서 도는 코딩 에이전트 — 하네스(.claude/agents·skills)를 그대로 읽고 실행한다", "harness/#what",
     "클로드 코드 Claude Code CLI 터미널 코딩 에이전트 하네스 스킬"),
    ("Codex CLI", "OpenAI의 터미널 코딩 에이전트 — 저장소를 읽고 패치를 만든다", "browser-agents/#tools",
     "코덱스 Codex CLI OpenAI 터미널 에이전트"),
    ("Gemini CLI", "구글의 터미널 에이전트 — 로컬 파일과 셸 명령을 함께 다룬다", "browser-agents/#tools",
     "제미나이 CLI Gemini CLI 터미널 에이전트"),
    ("Perplexity", "출처를 붙여 답하는 검색형 AI — 규정·통계의 근거 확인에 쓴다", "lecture_deck.html#p3",
     "퍼플렉시티 Perplexity 검색 출처 인용 근거"),
    ("NotebookLM", "내 문서 묶음을 근거로만 답하는 노트 — 회의록·보고서 교차 질의", "lecture_deck.html#p10",
     "노트북LM NotebookLM 문서 근거 노트 소스"),
    ("Gamma", "개요만 넣으면 30초 만에 발표자료를 조판 — 공직 보고용 슬라이드 초안", "lecture_deck.html#p10",
     "감마 Gamma 발표자료 PPT 슬라이드 자동 조판"),
    ("Genspark", "하위 과제로 쪼개 병렬 조사하고 교차 팩트체크해 보고서로 묶는다", "lecture_deck.html#p10",
     "젠스파크 Genspark 조사 리서치 팩트체크 보고서 병렬"),
    ("CLOVA Note", "회의·면담 녹음을 받아쓰고 화자를 분리해 요약 — 회의록 자동화", "lecture_deck.html#p10",
     "클로바노트 CLOVA Note 회의록 받아쓰기 화자 분리 요약 녹음"),
    ("Vercel", "AI가 짜준 웹 앱·대시보드·MCP 서버를 Git push 한 번으로 배포", "lecture_deck.html#p10",
     "버셀 Vercel 배포 웹앱 대시보드 Git push 호스팅"),
    ("Supabase", "PostgreSQL 기반 DB·인증·스토리지 — 부서용 조회·관리 앱을 바로 만든다", "lecture_deck.html#p10",
     "수파베이스 Supabase DB PostgreSQL 인증 스토리지 앱"),
    ("GitHub", "코드·문서 버전관리와 협업, Actions 자동화, Pages 정적 배포", "lecture_deck.html#p10",
     "깃허브 GitHub 버전관리 저장소 Actions Pages 배포"),
    ("Ollama", "터미널 한 줄로 로컬 모델을 받아 로컬 API 서버까지 띄운다", "lecture_deck.html#p7",
     "올라마 Ollama 로컬 LLM 터미널 ollama run llama"),
    ("LM Studio", "GUI에서 클릭 몇 번으로 로컬 모델을 돌린다 — 설치형 데스크톱 앱", "lecture_deck.html#p7",
     "LM스튜디오 LM Studio 로컬 LLM GUI 데스크톱"),
    ("vLLM", "PagedAttention으로 동시 사용자 수십 명에도 처리량을 유지 — 사내 서비스 표준", "lecture_deck.html#p7",
     "vLLM PagedAttention 처리량 서버 사내 서비스 GPU"),
    ("Runway", "Gen-4.5 — 2~10초 클립과 컷 편집·카메라 제어로 이어 붙이는 워크플로", "lecture_deck.html#p11",
     "런웨이 Runway 영상 클립 컷 편집 카메라 제어"),
    ("Veo", "3.1·Flow — 네이티브 대사·효과음을 만들고 구글 생태계와 붙는다", "lecture_deck.html#p11",
     "베오 Veo 구글 영상 대사 효과음 Flow"),
    ("Kling", "4.0 — 단일 컷 최장 30초, 스테레오 오디오, Omni로 캐릭터 유지", "lecture_deck.html#p11",
     "클링 Kling 영상 30초 오디오 캐릭터 Omni"),
    ("Sora", "장면 전환과 물리 표현이 강한 영상 생성 모델 — 컷 단위로 나눠 쓰는 편", "lecture_deck.html#p11",
     "소라 Sora 영상 생성 OpenAI"),
    ("ElevenLabs", "음성 합성·복제 — 안내 음성과 다국어 더빙", "lecture_deck.html#p11",
     "일레븐랩스 ElevenLabs TTS 음성 합성 더빙"),
    ("Playwright", "브라우저를 코드로 조작하는 표준 — 결정적 재생·검증 자동화에 강하다", "browser-agents/#tools",
     "플레이라웨이트 Playwright 브라우저 자동화 CLI 테스트 코드"),
    ("Blender", "무료 오픈소스 3D 제작 도구 — 클로드가 쓴 파이썬을 블렌더가 실행해 씬·모델·렌더까지", "blender/",
     "블렌더 Blender 3D 모델링 렌더 무료 오픈소스 파이썬 스크립트"),
    ("라이브 커넥터", "블렌더 창을 열어 두고 클로드가 실시간으로 조종하는 방식 — 공식 커넥터(2026.04)·커뮤니티 서버", "blender/#modes",
     "라이브 live 커넥터 실시간 조종 확장 클로드 데스크톱"),
    ("헤드리스 (Blender)", "창 없이 스크립트를 백그라운드 실행 — 단계별 .py 저장·.blend 수동 수정 금지·매 빌드 렌더 검수", "blender/#modes",
     "헤드리스 headless blender -b 백그라운드 스크립트 자동화 빌드 렌더"),
    ("직무 기술서 (Job Spec)", "빌드 전에 매번 읽는 숫자 계약서 — 단위·원점·폴리곤 예산·재질 3개·베벨·OK 전 최종 렌더 금지", "blender/#spec",
     "직무 기술서 job spec 계약서 단위 원점 예산 재질 베벨 렌더 금지"),
    ("직교뷰", "원근 없는 정면·측면·윗면 — 흰 배경·그림자 없이 같은 축척으로 치수를 비교한다", "blender/#views",
     "직교뷰 orthographic 정면 측면 윗면 도면 축척 원근"),
    ("parts.json", "부품별 시작·끝·높이·폭·색·접합을 숫자로 적은 명세 — 모양 전에 숫자부터 검토", "blender/#parts",
     "parts.json 부품 명세 부품 목록 좌표 높이 폭 접합 예산"),
    ("1 프롬프트 = 1 부품", "한 번에 한 부품만, 최대 3바퀴 — 통째로 시키면 전체 재렌더와 세션 한도에 걸린다", "blender/#five",
     "1프롬프트 1부품 최대 3바퀴 수정 반복 세션 한도"),
    ("agent-browser", "에이전트가 쓰기 좋게 만든 브라우저 CLI — 접근성 트리 스냅샷과 ref로 요소를 지정", "browser-agents/#tools",
     "agent-browser 브라우저 CLI 에이전트 ref 스냅샷"),
    ("Browser Use", "오픈소스 브라우저 유즈 에이전트 — LLM이 페이지를 읽고 클릭한다", "browser-agents/#tools",
     "Browser Use 브라우저 유즈 오픈소스 에이전트 클릭"),
    ("Browserbase", "헤드리스 브라우저를 클라우드에서 세션 단위로 빌려 쓰는 인프라", "browser-agents/#table",
     "브라우저베이스 Browserbase 헤드리스 클라우드 세션"),
    ("ChatGPT Atlas", "OpenAI의 에이전트형 브라우저 — 새 브라우저에서 로그인 세션을 그대로 쓴다", "browser-agents/#chrome",
     "아틀라스 Atlas ChatGPT 브라우저 에이전트 컴퓨터 유즈 Operator"),
    ("Claude in Chrome", "내 Chrome에 확장으로 붙는 에이전트 — 탭을 읽고 누른다 (GA)", "browser-agents/#chrome",
     "클로드 인 크롬 Claude in Chrome 확장 탭 에이전트"),
    ("Gemini in Chrome", "크롬에 내장된 에이전트형 탐색(auto browse) — 구글 계정 맥락", "browser-agents/#chrome",
     "제미나이 인 크롬 Gemini in Chrome auto browse 내장"),
    ("Comet", "Perplexity의 에이전트형 브라우저 — 검색과 실행을 한 창에서", "browser-agents/#chrome",
     "코멧 Comet Perplexity 브라우저 에이전트"),
    # 개념·용어
    ("MCP", "Model Context Protocol — 도구·데이터를 하나의 표준 포트로 노출하는 개방형 규격", "lecture_deck.html#p17",
     "MCP Model Context Protocol 표준 프로토콜 서버 도구 연결"),
    ("API", "가장 아래층의 배관 — 서버와 클라이언트가 데이터를 주고받는 규격", "lecture_deck.html#p17",
     "API REST 규격 배관 연동 계좌조회"),
    ("플러그인", "특정 앱 전용 부품 — 그 플랫폼 안에서만 작동한다", "lecture_deck.html#p17",
     "플러그인 plugin 앱 전용 부품 확장"),
    ("커넥터", "저장소와 도구 사이를 OAuth로 인증해 잇는 보안 파이프", "lecture_deck.html#p17",
     "커넥터 connector OAuth 인증 구글 워크스페이스 MS365 RDBMS"),
    ("스킬 (SKILL.md)", "도구가 아니라 판단 지침 — 언제 무엇을 어떤 순서로 쓸지 적은 매뉴얼", "lecture_deck.html#p17",
     "스킬 SKILL.md 지침 매뉴얼 절차 판단 .claude/skills"),
    ("하네스", "에이전트 팀과 오케스트레이터 스킬을 묶은 실행 구조 — 프롬프트가 아니라 팀 구성", "lecture_deck.html#p20",
     "하네스 harness 에이전트 팀 오케스트레이터 harness-100 설치 evolve"),
    ("프롬프트 인젝션", "웹페이지·문서에 심은 문장으로 에이전트를 조종하는 공격 — 브라우저 에이전트의 최대 위험", "browser-agents/#security",
     "프롬프트 인젝션 prompt injection 공격 웹페이지 문서 에이전트 보안"),
    ("로그인 세션", "브라우저 에이전트에 넘기면 그 계정의 권한을 통째로 주는 것 — 범위를 좁혀 위임한다", "browser-agents/#security",
     "로그인 세션 권한 위임 계정 보안 쿠키 토큰"),
    ("Orca", "CLI 에이전트를 한 판에 올리는 오픈소스(MIT) 오케스트레이터 — 병렬 worktree·워커·오케스트레이션", "agent-stack/#tools",
     "Orca 오르카 오케스트레이션 에이전트 멀티 모델 Claude GPT Antigravity 워크트리"),
    ("Paseo", "Claude Code·Codex·Copilot·Antigravity 등을 같은 인터페이스로 다루는 오픈소스(Apache-2.0) 개발 환경 — 가벼운 오케스트레이션 대안", "agent-stack/#tools",
     "Paseo 파세오 오케스트레이션 가벼운 대안 오픈소스 모바일 worktree"),
    ("Tailscale", "WireGuard 기반 사설망(메시 VPN) — 집·노트북·연구실·휴대폰을 하나의 사설 네트워크로 연결", "agent-stack/#tools",
     "Tailscale 테일스케일 사설망 VPN WireGuard 원격 연결 Orca"),
    ("헤르메스 (Hermes Agent)", "Nous Research의 오픈소스 에이전트 — 일을 끝내면 스킬로 저장해 스스로 고치는 학습 고리, 메신저 게이트웨이", "agent-stack/#tools",
     "헤르메스 Hermes Agent Nous Research 학습 고리 스킬 자동 생성 메신저 텔레그램 디스코드 슬랙"),
    ("Aside Browser", "자체 에이전트와 메모리·비밀번호 관리(Aside Vault)를 내장한 Chromium 브라우저 — 결제·게시·메시지는 사람 승인", "agent-stack/#tools",
     "Aside Browser 어사이드 브라우저 에이전트 로그인 승인 게이트 메모리 볼트"),
    ("ego lite", "Citro Labs의 무료 Chromium 브라우저 — 모델 없이 내 에이전트(Claude Code·Codex)가 빌려 쓰고, 작업마다 Space로 격리", "agent-stack/#tools",
     "ego lite 이고 라이트 에고라이트 브라우저 에이전트 Space 격리 Citro Labs ego-browser"),
    ("개인 AI 워크벤치", "AI 비서·오케스트레이션·에이전트 브라우저·구독과 로컬 LLM 네 층으로 쌓는 개인 AI 작업대 — 핵심은 스킬·하네스·메모리 표준", "agent-stack/",
     "개인 AI 워크벤치 워크벤치 에이전트 스택 도구 조합 4계층 비서 오케스트레이션 브라우저 구독 로컬 LLM"),
    ("피지컬 AI (Physical AI)", "화면 밖으로 나온 AI — 센서로 보고(VLA) 몸으로 움직인다. 용산전자상가 AI 바둑 로봇·서울 디지털동행플라자·CES 2027 휴머노이드·Gemini Robotics·GR00T", "agent-stack/#physical",
     "피지컬 AI Physical AI 로봇 휴머노이드 바둑 로봇 VLA Gemini Robotics GR00T CES 2027 용산전자상가 알렉스-02"),
    ("헤드리스 브라우저", "화면 없이 도는 브라우저 — 서버·CLI 자동화의 기본형", "browser-agents/#axes",
     "헤드리스 headless 브라우저 자동화 서버 CLI"),
    ("CDP (Chrome DevTools Protocol)", "브라우저 내부를 직접 제어하는 프로토콜 — 요소 지정과 네트워크 관찰", "browser-agents/#axes",
     "CDP Chrome DevTools Protocol 브라우저 제어 요소 네트워크"),
    ("접근성 트리 스냅샷", "화면을 픽셀이 아니라 요소 구조로 읽는 방식 — 좌표 오차에 강하다", "browser-agents/#axes",
     "접근성 트리 accessibility tree 스냅샷 ref 요소 구조"),
    ("컴퓨터 유즈", "화면 스크린샷을 보고 마우스 좌표로 누른다 — 엑셀·한글·사내 GUI까지 닿는 유일한 방법", "browser-agents/#axes",
     "컴퓨터 유즈 computer use 스크린샷 좌표 마우스 GUI 엑셀 한글"),
    ("컨텍스트 윈도", "모델이 한 번에 기억하는 분량 — 100만·200만 토큰이 긴 공문 통째 읽기를 가능하게 한다", "lecture_deck.html#p4",
     "컨텍스트 윈도 context window 토큰 문맥 분량"),
    ("환각", "그럴듯하지만 틀린 답 — 근거 문서와 수치 대조로 반드시 검수한다", "lecture_deck.html#p12",
     "환각 hallucination 오답 검수 근거 대조"),
    ("Freehand (MSRA)", "고정 프롬프트·도구·타임아웃의 효과를 실험 — 약한 모델엔 목발, 프론티어 모델엔 감옥", "lecture_deck.html#p20",
     "프리핸드 Freehand MSRA 프롬프트 고정 실험 하네스"),
    ("SWE-bench", "실제 코드 수정 능력을 재는 벤치마크 — 세 지표 중 하나", "lecture_deck.html#p3",
     "SWE-bench 벤치마크 코드 수정 성능 지표"),
    ("Arena Elo", "사람이 블라인드로 고른 선호도 점수 — 체감 순위에 가깝다", "lecture_deck.html#p3",
     "Arena Elo 아레나 선호도 블라인드 순위 LMSYS"),
    ("Artificial Analysis", "지능·속도·비용을 한 축에 놓은 지표 — 같은 성능이면 비용·시간으로 고른다", "lecture_deck.html#p3",
     "Artificial Analysis 인공지능 분석 지능 속도 비용 지표"),
    ("소문기 (疎文記)", "사정을 밝혀 쓴 글 — 민간 사금융의 차용증서. 1870년 문서 한 장이 오늘의 대출계약서와 같은 구조", "lecture_deck.html#p14",
     "소문기 疎文記 차용증 대출계약서 고문서 조선 1870"),
    ("탈초 · 국역", "흘림·이두로 쓴 원문을 또박또박 옮기고 오늘말로 풀어 읽는 일 — 기록 분석의 첫 단계", "case-somungi/#documentary",
     "탈초 국역 원문 판독 번역 고문서 기록"),
    ("필집 · 수결", "대필자(공증 역할)와 자필 서명 — 위변조를 막던 3인 연서의 장치", "lecture_deck.html#p15",
     "필집 수결 수결 자필 서명 증인 연서 위변조"),
    ("STR (의심거래보고)", "2024년 1,084,143건 — 사상 처음 100만 건을 넘고 전년 대비 19.6% 늘었다", "lecture_deck.html#p25",
     "STR 의심거래보고 suspicious transaction report 100만건 통계"),
    ("CTR (고액현금거래보고)", "약 2,059만 건으로 STR의 약 19배 — 자동·객관 보고라 건수 자체가 업무량", "lecture_deck.html#p25",
     "CTR 고액현금거래보고 2천만건 통계 보고"),
    ("CDD · EDD", "고객확인과 강화된 고객확인 — PEP·고위험 고객에 적용", "harness/#agents",
     "CDD EDD 고객확인 강화 고객확인 PEP 고위험"),
    ("스머핑", "자금을 1천만 원 직하로 쪼개 반복 입출금 — CTR은 0건이어도 보고 대상", "harness/#analyzer",
     "스머핑 smurfing 분할 쪼개기 1천만원 CTR 회피 탐지 R1"),
    ("Travel Rule", "가상자산 이전 시 송수신인 정보를 함께 보내는 규칙 — VASP 제재 확인", "harness/#analyzer",
     "트래블룰 Travel Rule 가상자산 VASP 제재 제한대상자"),
    ("특정금융정보법", "STR·CTR·CDD의 근거 법 — 제4조의2, 시행령 제7조 보고 항목", "harness/#explorer",
     "특정금융정보법 특금법 SFIA 제4조의2 시행령 제7조 조문"),
    ("망분리", "업무망과 인터넷망을 나누는 환경 — 원본이 나가지 않는 무전송 도구가 필요하다", "faq/#q1",
     "망분리 업무망 인터넷망 폐쇄망 반입 0바이트"),
    ("0바이트", "파일이 서버로 가지 않는다는 뜻 — FileReader·네트워크 탭·소스로 3단 증명", "faq/#q1",
     "0바이트 무전송 네트워크 요청 없음 증명 FileReader"),
    ("가명처리 · 비식별화", "성명·계좌·주민번호를 가명 코드로 바꾸고, 답변은 내 PC에서 원문으로 되돌린다", "harness/#masker",
     "가명처리 비식별화 마스킹 익명화 개인정보 복호화 역복원"),
    ("실무 프롬프트 12종", "변수만 바꾸면 문장이 다시 조립되는 업무 프롬프트 — 마스킹 자료를 붙여 한 번에 복사", "prompts/",
     "실무 프롬프트 12종 빌더 프롬프트 템플릿 변수 치환 원클릭 복사 업무"),
    ("가명 데이터 전용", "프롬프트에 원문 개인정보 대신 마스킹한 가명만 넣는다 — 등급 판단은 FAQ Q3", "prompts/#grade",
     "가명 데이터 전용 원문 금지 마스킹 데이터 등급 반출"),
]

# ── 섹션 표지 5장 (v2.0 다크 표지) ──────────────────────────────────────────
SECTS = [
    (3, "01 · AI 지형 읽기 — 섹션 표지", "성능 리더보드로 판을 읽고 4대 Agent Tool로 역할을 가른다 (12분)",
     "섹션 표지 모듈 01 AI 지형 리더보드 에이전트 도구"),
    (6, "02 · 실행 환경과 비서 — 섹션 표지", "브라우저·데스크톱·터미널의 권한, 로컬 LLM, 비서 8종, 글로벌 5 vs 한국 6, 포피 v1.0 (19분)",
     "섹션 표지 모듈 02 실행 환경 로컬 LLM 비서 포피 Poppy"),
    (12, "03 · 특화 도구와 영상 — 섹션 표지", "회의·조사·발표·배포 6종, 영상 7종, 테크트리 L1~L4 (13분)",
     "섹션 표지 모듈 03 특화 도구 영상 테크트리"),
    (16, "04 · 기록에서 금융으로 — 섹션 표지", "1870년 차용증서 한 장을 독음·국역·오늘의 언어로 (7분)",
     "섹션 표지 모듈 04 소문기 고문서 금융"),
    (19, "05 · 실전 — 만들고 돌려보기 — 섹션 표지", "연결 5층 · 하네스 · 무전송 분석기 · 6개 기관 추적 (43분)",
     "섹션 표지 모듈 05 실전 하네스 분석기 실습"),
]


def build():
    items = []
    for n, t, d, k in sorted(SLIDES + SECTS):
        items.append({"c": "slide", "n": n, "t": t, "d": d, "u": f"lecture_deck.html#p{n}", "k": k})
    for _anchor, t, d, u, k in PAGES:
        items.append({"c": "doc" if u.lower().endswith((".pdf", ".zip")) else "page", "t": t, "d": d, "u": u, "k": k})
    for t, d, u, k in TERMS:
        items.append({"c": "term", "t": t, "d": d, "u": u, "k": k})
    return items


def render(items):
    counts = {}
    for it in items:
        counts[it["c"]] = counts.get(it["c"], 0) + 1
    head = (
        "/* KoFIU 2026 포털 통합 검색 인덱스 — 정적 파일, 네트워크 요청 0건.\n"
        "   생성: python3 tools/build_search_index.py (직접 고치지 말고 생성기를 고친다)\n"
        f"   갱신 {UPDATED} · 항목 {len(items)}개 — 장표 {counts.get('slide', 0)} · 페이지 절 {counts.get('page', 0)}"
        f" · 자료 {counts.get('doc', 0)} · 도구·용어 {counts.get('term', 0)}\n"
        "   항목: c 분류 · n 장표번호 · t 제목 · d 설명 · u 이동 주소 · k 키워드 */\n"
    )
    lines = [head, "window.KOFIU_SEARCH_INDEX = {\n",
             f'  updated: "{UPDATED}",\n', f"  count: {len(items)},\n", "  items: [\n"]
    for it in items:
        lines.append("    " + json.dumps(it, ensure_ascii=False) + ",\n")
    lines.append("  ]\n};\n")
    return "".join(lines), counts


def main():
    items = build()
    js, counts = render(items)
    if "--check" in sys.argv:
        try:
            old = open(OUT, encoding="utf-8").read()
        except FileNotFoundError:
            print("· 인덱스 파일이 없습니다:", OUT)
            return 1
        if old != js:
            print("· 인덱스가 생성기와 다릅니다 — python3 tools/build_search_index.py 로 다시 만드세요")
            return 1
        print(f"✓ 검색 인덱스 최신 (항목 {len(items)}개)")
        return 0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(js)
    print(f"✓ {os.path.relpath(OUT, ROOT)} — 항목 {len(items)}개 "
          f"(장표 {counts.get('slide', 0)} · 페이지 절 {counts.get('page', 0)} · "
          f"자료 {counts.get('doc', 0)} · 도구·용어 {counts.get('term', 0)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
