# 에이전트 준비도 — https://kofiu.archives.ai.kr (2026 FIU 전직원 특강 포털 · 장표 32장)

- 종합 **1.451** → 레벨 **2** · 단계 **Enabled**
- rubric 공공 API·에이전트 준비도 v1.0.0 · 엔진 1.0.0

| 기둥 | 평균 | 확인 | 측정불가 |
|---|---|---|---|
| 정직한 HTTP | 1.33 | 3 | 0 |
| JSON 응답 | 1.33 | 3 | 0 |
| 발견 경로(OpenAPI·llms.txt) | 1.67 | 3 | 0 |
| MCP | 0.33 | 3 | 0 |
| 인증 | 2.0 | 1 | 2 |
| 제품화 | 2.0 | 3 | 0 |
| 통합 ID | 1.5 | 2 | 0 |

## 2점으로 올릴 곳

- `http.ratelimit` 0점 — 한도·429·Retry-After 를 문서화했다 → 429·Retry-After·쿼터 표기
- `json.content` 1점 — Content-Type: application/json → 전 엔드포인트 JSON
- `json.errors` 1점 — 오류도 JSON + 코드·메시지 → code·message·hint
- `openapi.present` 1점 — OpenAPI(또는 동등한 기계 명세) 공개 → 전 엔드포인트 명세
- `mcp.endpoint` 0점 — MCP 엔드포인트(stdio·HTTP) 공개 → 문서화된 엔드포인트
- `mcp.tools` 0점 — 도구 스키마·설명이 있다 → 입출력 스키마 + 예시
- `mcp.safety` 1점 — 읽기/쓰기 분리 + 승인 게이트 → 읽기/승인/외부쓰기 3단 + 승인 지점
- `id.crosswalk` 1점 — 기관별 코드 매핑표 → 매핑표 공개

## 측정불가 (감점 없음)

- `auth.method` — 인증 방식(키·OAuth)이 명시
- `auth.rotation` — 키 회전·백업(기존 키 보존) 절차

## 강등 경로 — 통과

- 사슬: 대체 모델(브라우저 내 규칙 엔진·내장 표본) → 규칙 기반(6개 기관 표본·R1~R13) → 수동 전환(확인 필요 표시 → 담당자)
- 빠진 필수: 없음 · 종료 상태: 있음
