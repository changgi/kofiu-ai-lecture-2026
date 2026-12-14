# 서명된 검증 증적 — README.md

- 판정 엔진 public-sector-gate 1.0.0 · 증적 엔진 1.0.0
- 검사 **100.0 (A+)** → 재검사 **100.0 (A+)** · 결과 **resolved**
- 서명 HMAC-SHA256 · 키 지문 `c18ac3adf21b9957`

| 단계 | 시각 | 내용 | 해시(앞 12) |
|---|---|---|---|
| 1 check | 2026-12-15T04:52:47 | frame 통과, bench 통과, offline 통과 | `dae7a045afbd` |
| 2 fix | 2026-12-15T04:52:47 | 틀 0개 · 제안만 | `920156d66a6c` |
| 3 recheck | 2026-12-15T04:52:47 | frame 통과, bench 통과, offline 통과 | `38bc8bc3a517` |

## 검증

```bash
python3 skills/public-sector-gate/scripts/evidence_chain.py --verify evidence/evidence.json
```

변조가 있으면 `--verify` 가 종료 코드 1 로 알린다. 증적은 «통과 주장»이 아니라 «검사 이력»이다.
