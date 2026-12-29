#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이티브 PPTX 32장 재조립 — 09장(상시가동형 8종) 재작성 + 20장(MCP 총정리) 신설.

`build_lecture_pptx.py` 의 도우미(textbox·rect·hairline·_head·_page_furniture·clear_slide·
add_ink_frame)를 그대로 쓰고, 이미 31장으로 완성된 PPTX를 열어 **두 장만** 손본다.

    python3 tools/rebuild_ppt_20261214b.py            # 31장 → 32장
    python3 tools/rebuild_ppt_20261214b.py --check    # 32장인지 확인만

· 09장: 카드 7종 → 8행 마스터 표(캐릭터 아바타·무대·Self-wake·HITL·가격)
· 20장: 19장 다음에 4패널(우리 MCP · 영상 · 공공 · 스택) 네이티브 도형으로 삽입
· 쪽번호는 위치 기준으로 `/32` 로 다시 매기고, 발표자 노트는 덱의 data-notes(32개)에서 가져온다.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from pptx import Presentation  # noqa: E402
from pptx.enum.text import PP_ALIGN  # noqa: E402

import build_lecture_pptx as B  # noqa: E402

PPTX = ROOT / "assets" / "lecture" / "생성형AI_활용_역량_강화_전체강의안.pptx"
AVATARS = ROOT / "assets" / "lecture" / "previews"
TOTAL = 32

INK, SOFT, LINE = B.INK, B.SOFT, "E3E8EF"
TEAL, BLUE, AMBER, VIOLET = "0F766E", "1D4ED8", "B45309", "6D28D9"


# ── 덱에서 노트·제목 읽기 ────────────────────────────────────────────────────
def deck_notes() -> list[str]:
    src = (ROOT / "lecture_deck.html").read_text(encoding="utf-8")
    out = []
    for chunk in re.split(r'(?=<section[^>]*class="slide)', src):
        if not chunk.startswith("<section"):
            continue
        m = re.search(r'data-notes="(.*?)"', chunk, re.S)
        out.append(html.unescape(m.group(1)).strip() if m else "")
    return out


def deck_rec() -> list[int]:
    src = (ROOT / "lecture_deck.html").read_text(encoding="utf-8")
    m = re.search(r"const TK_REC=\[([0-9,\s]+)\]", src)
    return [int(x) for x in m.group(1).split(",")] if m else []


def deck_titles() -> list[str]:
    src = (ROOT / "lecture_deck.html").read_text(encoding="utf-8")
    out = []
    for chunk in re.split(r'(?=<section[^>]*class="slide)', src):
        if not chunk.startswith("<section"):
            continue
        m = re.search(r'<h1[^>]*>(.*?)</h1>', chunk, re.S) or re.search(r'<h2[^>]*class="slide-h[^"]*"[^>]*>(.*?)</h2>', chunk, re.S)
        out.append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(m.group(1)))).strip() if m else "")
    return out


def note_text(n: int, notes: list[str], rec: list[int], titles: list[str]) -> str:
    mins = rec[n - 1] if 0 < n <= len(rec) else 0
    head = f"[장 {n:02d}/32 · 권장 {mins}분] " if mins else f"[장 {n:02d}/32] "
    body = notes[n - 1] if 0 < n <= len(notes) else ""
    title = titles[n - 1] if 0 < n <= len(titles) else ""
    return (head + title + ("\n\n" + body if body else "")).strip()


# ── 09장 — 상시가동형 8종 마스터 표 ──────────────────────────────────────────
ROWS = [
    ("dots", "닷츠 (Dots)", "OPENAI · 2026.09", "ChatGPT · Slack · Teams", "스케줄·자가 기상",
     "4,000+ 앱 플러그인 연동", "사용자 규칙 위반 시", "Plus $20 · Pro $100", False),
    ("jolly", "뮤즈 (Muse · Jolly)", "META · 2026.09", "Muse 앱 · WhatsApp · macOS", "스케줄·자가 기상",
     "실제 결제·예약 완결", "실제 결제·메일 발송 전", "무료 · Pro 월 $20", False),
    ("minis", "제미나이 미니스", "GOOGLE · MINIS", "Google Workspace · Gmail", "스케줄·이벤트",
     "독립 이메일 계정 · 협업", "외부 전송·공유 전", "Workspace 플랜 포함", False),
    ("duet", "클로드 듀엣", "ANTHROPIC · DUET", "전용 앱 · Slack · Jira · GitHub", "이벤트·자가 기상",
     "워크플로 선제 모니터링", "중요 변경·외부 발송 전", "Claude 유료 플랜 포함", False),
    ("grok", "그록봇 (Grok Bot)", "xAI · 2026.08", "데스크톱 · Slack · 모바일", "스케줄·이벤트",
     "시연 학습 (Teach-by-demo)", "초안 발송·큰 변경 전", "X Premium · Cursor 번들", False),
    ("pickle", "피클 (Pickle)", "KOREA · 일상 비서", "카카오톡 · 전화 · 문자 · 웹", "스케줄·한도 리셋",
     "예약·주문·전화 대행 완결", "결제·발신 전 승인", "한국 계정 무료 · 일일 한도", True),
    ("instinct", "인스팅트", "INSTINCT · 상시 정찰", "SMS · 웹 대시보드 · 알림", "순수 자가 기상",
     "상황이 바뀌면 스스로 깨어남", "중요 자율 행동 전", "종량제 · 무료 티어", False),
    ("molty", "오픈클로 (Molty)", "OPENCLAW · 오픈소스", "Docker · 개인 서버 · 로컬 PC", "스케줄·이벤트",
     "원하는 LLM 자유 연동", "설정한 보안 정책 기준", "무료 셀프호스팅", False),
]
COLS = [160, 143, 124, 169, 130, 124]      # pt · 합 850


def build_s09(slide, notes_text: str):
    B.clear_slide(slide)
    B._head(slide, "MODULE 02 · AGENTIC ASSISTANTS",
            "상시가동형(Always-on) AI 에이전트 8종",
            "24시간 백그라운드에서 스스로 깨어나 일한다 — 무엇을 맡고, 어디까지 나가며, 어디서 사람이 멈추는가")

    x0, top, head_h, row_h = 55.0, 136.0, 15.0, 40.0
    xs, acc = [], x0
    for w in COLS:
        xs.append(acc)
        acc += w

    # 헤더 띠
    B.rect(slide, x0, top, sum(COLS), head_h, "F1F5F9", LINE, line_w=0.5)
    hdrs = ["에이전트 · 벤더", "활동 무대", "자율 트리거", "핵심 특징", "사전 승인 (HITL)", "가격 정책"]
    for k, (x, w) in enumerate(zip(xs, COLS)):
        B.textbox(slide, x + 7, top + 4.5, w - 10, 8, [(hdrs[k], 5.5, "64748B", True, 0.35, 1.2)])

    y = top + head_h
    for key, name, vendor, stage, trig, feat, hitl, price, hi in ROWS:
        if hi:
            B.rect(slide, x0, y, sum(COLS), row_h, "F0FDFA", None)
            B.rect(slide, x0, y, 2.2, row_h, TEAL, None)
        B.hairline(slide, x0, y, sum(COLS), "EDF1F6", 0.5)
        # 아바타 + 이름
        img = AVATARS / f"agent_{key}.jpg"
        if img.exists():
            slide.shapes.add_picture(str(img), B.Pt(xs[0] + 7), B.Pt(y + 9), width=B.Pt(21), height=B.Pt(21))
        B.textbox(slide, xs[0] + 33, y + 8.5, COLS[0] - 38, 9,
                  [(name, 8.5, TEAL if hi else INK, True, -0.15, 1.2)])
        B.textbox(slide, xs[0] + 33, y + 19.5, COLS[0] - 38, 7, [(vendor, 5.2, "94A3B8", True, 0.3, 1.2)])
        B.textbox(slide, xs[1] + 7, y + 13, COLS[1] - 12, 14, [(stage, 7, "334155", False, -0.1, 1.3)])
        B.textbox(slide, xs[2] + 7, y + 9, COLS[2] - 12, 8, [("SELF-WAKE", 4.6, TEAL, True, 0.3, 1.2)])
        B.textbox(slide, xs[2] + 7, y + 21, COLS[2] - 12, 10, [(trig, 6.2, "64748B", False, -0.1, 1.25)])
        B.textbox(slide, xs[3] + 7, y + 13, COLS[3] - 12, 14, [(feat, 7, "22304A", False, -0.1, 1.3)])
        B.textbox(slide, xs[4] + 7, y + 13, COLS[4] - 12, 14, [(hitl, 7, AMBER, False, -0.1, 1.3)])
        B.textbox(slide, xs[5] + 7, y + 13, COLS[5] - 12, 14, [(price, 6.2, TEAL if hi else "22304A", hi, -0.15, 1.25)])
        y += row_h

    B.rect(slide, x0, y, sum(COLS), 26, "F6F8FB", LINE, radius=4, line_w=0.75)
    B.rect(slide, x0, y, 2.2, 26, TEAL, None)
    B.textbox(slide, x0 + 8, y + 8, 46, 10, [("핵심", 7, TEAL, True, 0.5, 1.2)])
    B.textbox(slide, x0 + 46, y + 7, sum(COLS) - 56, 12,
              [("무대(어디에 붙나) → 트리거(언제 스스로 깨나) → HITL(무엇이 되돌릴 수 없나) — 8종 모두 마지막 문턱은 사람이 지킨다",
                7, "22304A", False, -0.1, 1.3)])
    B._page_furniture(slide, 9)
    if notes_text:
        B.set_notes(slide, notes_text)


# ── 20장 — MCP · 플러그인 · 스킬 · 커넥터 총정리 ─────────────────────────────
PANELS = [
    ("01 · OURS", "우리 기록·금융 MCP — 강사가 만든 오픈소스", BLUE, [
        ("archive-tools", "MCP", "archive-tools-mcp.vercel.app/api/mcp", "도구 16 · 스킬 12 · 스크립트 8 — 고문서 빈칸(□) 추정 curation_lacuna"),
        ("korea-archive-mcp", "MCP", "korea.archives.ai.kr", "8개국 43채널 연합 검색 · KCI·BibTeX 인용 각주"),
        ("archive-bm-tools", "MCP", "archive-bm-tools-web.archives.ai.kr", "도구 13 · Z3 law_semantic_diff — 법령이 바뀌면 뒤집히는 처분 증명"),
        ("kofiu-harness", "HARNESS", "kofiu.archives.ai.kr/harness", "R1~R13 탐지 규칙 · 7대 금융법 · 브라우저 무전송 분석기"),
    ]),
    ("02 · VIDEO", "영상 MCP · CLI · 플러그인", VIOLET, [
        ("Higgsfield", "MCP", "mcp.higgsfield.ai/mcp", "OAuth · @higgsfield/cli · ChatGPT 플러그인 — MCP 호출은 크레딧 차감"),
        ("Runway", "MCP", "mcp.runwayml.com/mcp", "Streamable HTTP만 지원 — SSE는 405 · Gen-4.5 클립"),
        ("ComfyUI Cloud", "MCP", "cloud.comfy.org/mcp", "클라우드 GPU에서 워크플로 실행 · 검색·제출·결과 도구"),
        ("comfy-mcp · comfy-partner", "LOCAL", "pip install comfy-mcp", "내 PC의 ComfyUI를 그대로 — 오픈소스 로컬 연결"),
    ]),
    ("03 · PUBLIC", "공공 · 문화 · 학술 MCP", TEAL, [
        ("정보나루 MCP (국립중앙도서관)", "MCP", "www.data4library.kr/mcp", "도구 16 · 1,600개 공공도서관 27억 건 · 2026.8.26 개시 · 인증키 필요"),
        ("국가기록원 (NAK)", "API", "archives.go.kr 공개 API", "기록물 검색 · 전자기록 메타데이터 — 공식 MCP 전 단계"),
        ("한국사DB · KCI", "CHANNEL", "db.history.go.kr · kci.go.kr", "우리 korea-archive-mcp 43채널에 포함 · 한국사DB는 WAF 차단 주의"),
        ("한국고문서자료관", "MCP", "archive.aks.ac.kr", "소장처 173곳 문서 목록 실시간 — archive-tools aks_* 도구"),
    ]),
    ("04 · STACK", "앞 장에서 소개한 사이트의 공식 문", AMBER, [
        ("GitHub", "MCP", "api.githubcopilot.com/mcp/", "코드 · 이슈 · PR · CI — 이 강의 사이트도 여기서 배포"),
        ("Vercel", "MCP", "mcp.vercel.com", "배포·로그·방문 분석 · OAuth · 모든 플랜"),
        ("Supabase", "MCP", "mcp.supabase.com/mcp", "DB·마이그레이션 — read_only=true를 꼭 걸 것(운영 DB 금지)"),
        ("Notion · Slack · Figma · Canva", "CONN", "공식 커넥터 · 플러그인", "문서·대화·디자인은 MCP가 아니라 커넥터 층 — 인증만 하면 붙는다"),
    ]),
]


def build_s20(prs, notes_text: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    B.rect(slide, 0, 0, 960, 540, "FFFFFF")
    B._head(slide, "MODULE 05 · MCP · PLUGIN · SKILL · CONNECTOR",
            "앞에서 본 사이트들은 이미 MCP로 열려 있다",
            "우리 MCP · 영상 · 국립중앙도서관 · 개발 인프라 — 주소까지 그대로, 오늘 오후에 붙일 수 있는 것만")

    x0, gap, pw, ph = 55.0, 16.0, 417.0, 158.0
    for idx, (tag, title, color, items) in enumerate(PANELS):
        cx = x0 + (idx % 2) * (pw + gap)
        cy = 132.0 + (idx // 2) * (ph + 8.0)
        B.rect(slide, cx, cy, pw, ph, "FFFFFF", "DDE3EC", radius=6, line_w=0.75)
        B.rect(slide, cx, cy, pw, 2.0, color, None)
        B.textbox(slide, cx + 10, cy + 7, 60, 7, [(tag, 5.2, color, True, 0.6, 1.2)])
        B.textbox(slide, cx + 62, cy + 6, pw - 72, 9, [(title, 8, INK, True, -0.2, 1.2)])
        iy = cy + 22
        for name, kind, url, desc in items:
            B.rect(slide, cx + 9, iy, pw - 18, 31, "FBFDFF", "EEF2F7", radius=3, line_w=0.5)
            B.rect(slide, cx + 9, iy, 1.6, 31, color, None)
            B.textbox(slide, cx + 15, iy + 2.5, pw - 60, 8, [(name, 6.8, INK, True, -0.1, 1.2)])
            B.textbox(slide, cx + pw - 42, iy + 3, 30, 7, [(kind, 4.4, color, True, 0.3, 1.2)], align=PP_ALIGN.RIGHT)
            B.textbox(slide, cx + 15, iy + 11, pw - 26, 7, [(url, 4.9, "1D4ED8", False, 0, 1.2)])
            B.textbox(slide, cx + 15, iy + 19, pw - 26, 10, [(desc, 5.4, "64748B", False, -0.05, 1.22)])
            iy += 34

    B.rect(slide, x0, 470, 850, 30, "F6F8FB", LINE, radius=4, line_w=0.75)
    B.rect(slide, x0, 470, 2.2, 30, TEAL, None)
    B.textbox(slide, x0 + 8, 478, 40, 10, [("사용법", 6.6, TEAL, True, 0.5, 1.2)])
    B.textbox(slide, x0 + 46, 476, 800, 14,
              [("19장은 “가장 많이 쓰는 것”, 20장은 “오늘 소개한 사이트가 열어 둔 문” — 붙일 곳을 정한 뒤 그 사이트 공식 문서에서 주소를 확인한다",
                6.6, "22304A", False, -0.1, 1.3)])
    B._page_furniture(slide, 20)
    if notes_text:
        B.set_notes(slide, notes_text)
    return slide


def renumber(prs):
    for n, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            t = sh.text_frame.text.strip()
            if re.fullmatch(r"\d\d / \d\d", t):
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        r.text = f"{n:02d} / {TOTAL}"
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    if "/31" in r.text:
                        r.text = r.text.replace("/31", f"/{TOTAL}")
                    if "31 slides" in r.text:
                        r.text = r.text.replace("31 slides", f"{TOTAL} slides")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    prs = Presentation(str(PPTX))
    ids = prs.slides._sldIdLst  # noqa: SLF001
    if a.check:
        print(f"slides {len(ids)} · {'OK' if len(ids) == TOTAL else f'아직 {TOTAL}장이 아님'}")
        return 0 if len(ids) == TOTAL else 1
    if len(ids) != 31:
        print(f"기준본이 31장이어야 합니다(현재 {len(ids)}장).", file=sys.stderr)
        return 2

    notes, rec, titles = deck_notes(), deck_rec(), deck_titles()
    if len(notes) != TOTAL:
        print(f"덱 노트가 {len(notes)}개입니다 — {TOTAL}개여야 합니다.", file=sys.stderr)
        return 3

    # 09장 다시 그리기
    build_s09(prs.slides[8], note_text(9, notes, rec, titles))

    # 20장 새로 그려 19장 다음 자리로
    old = list(ids)
    s20 = build_s20(prs, note_text(20, notes, rec, titles))
    _ = s20
    new_id = ids[-1]
    desired = old[:19] + [new_id] + old[19:]
    assert len(desired) == TOTAL, len(desired)  # nextsast:ignore KR-GOV-KISA-4-03-ASSERT — 일회성 패치·QA 도구의 패치 전제/결과 확인 단정문 — 보안 assert 아님
    for e in list(ids):
        ids.remove(e)
    for e in desired:
        ids.append(e)

    # 노트 동기화 + 쪽번호 + 먹 테두리
    for n in range(1, TOTAL + 1):
        B.set_notes(prs.slides[n - 1], note_text(n, notes, rec, titles))
    renumber(prs)
    for slide in prs.slides:
        if not any(getattr(sh, "name", "") == "ink-frame" for sh in slide.shapes):
            B.add_ink_frame(slide)

    prs.core_properties.title = "FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화 — 2026 FIU 전직원 기록물관리 기본 교육"
    prs.core_properties.subject = f"금융정보분석원(FIU) 전직원 특강 · {TOTAL}장(다크 섹션 표지 5 + 화이트 본문 27)"
    prs.core_properties.keywords = f"FIU, 생성형 AI, 기록관리, 강의안, {TOTAL}장"
    prs.core_properties.author = "송창기"
    prs.save(str(PPTX))
    print(f"{PPTX.name} · {len(ids)}장 · {PPTX.stat().st_size / 1048576:.1f}MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
