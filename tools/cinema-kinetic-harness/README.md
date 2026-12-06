# cinema-kinetic-harness — 시네마 키네틱 영상 제작 키트 (v2.0)

「숫자로 보는 FIU 25주년」(51초) 영상을 실제로 낳은 파이프라인을 그대로 담았다.
AI 영상 생성기에 한글 숫자를 맡기지 않고, **Pillow로 결정적으로 그린 숫자 오버레이**를
계속 흐르는 시네마 B-roll 위에 얹고, 따뜻한 한국어 내레이션과 사이드체인 덕킹 BGM을 붙인다.

**v2.0** — 렌더 컷을 음악에 붙이고(`--beat-sync` · `scripts/beat_snap.py`), 필름룩(`spec.look` 4종),
카드 모션(`card.motion` 4종)을 더했다. 기존 `fiu-25th.json` 은 그대로 렌더된다.

```
tools/cinema-kinetic-harness/
├── SKILL.md                       ← 규칙·사용법·스펙 필드 (다른 영상에 재사용할 때 먼저 읽는다)
├── requirements.txt               ← edge-tts, Pillow, numpy (+ librosa 선택)
├── fonts/                         ← (선택) NotoSansKR-700.ttf · NotoSansKR-500.ttf 를 넣어 두면 여기서 먼저 찾는다
├── scripts/build_cinema_kinetic.py  ← JSON 스토리보드 → 1280×720 30fps MP4
├── scripts/beat_snap.py           ← BGM 온셋 검출(librosa → numpy+ffmpeg 폴백) · ±0.35s 컷 스냅 · --self-test
├── scripts/srt_export.py          ← `--export-srt` 용 — 낭독 구간 실측 길이로 .srt(UTF-8 BOM) 생성
├── presets/fiu-25th.json          ← FIU 25주년 51초 최종 레시피
├── presets/song-changgi.json      ← v2.0 참고 레시피(필름룩 + 모션 4종 + 비트싱크, 44초)
└── tests/verify_cinema_kinetic.py ← ffprobe 6항목 검증
```

## 이 저장소에서의 쓰임

| 결과물 | 경로 |
|---|---|
| 완성 영상(포털·발표자 콘솔에서 재생) | `assets/video/fiu-25th-cinema-kinetic-720p.mp4` · 23.3MB · 51초 |
| 포스터 | `assets/video/fiu-25th-cinema-kinetic-poster.jpg` |
| 스토리보드 | `presets/fiu-25th.json` |

## v2.0 기능

| 기능 | 쓰는 법 | 결과 |
|---|---|---|
| 비트싱크 | `--beat-sync` | BGM 온셋을 검출해 카드 컷을 가장 가까운 온셋에 ±0.35초 안에서 맞춘다. `[beat-sync] onsets=94 cards=5 moved=4 #2:4.5→4.29 …` 처럼 옮긴 컷을 보고한다 |
| 필름룩 | `spec.look` | `cinematic-navy`(기본) · `golden-archive` · `noir-editorial` · `warm-documentary` — 색보정 + 비네트 |
| 모션샷 | `card.motion` | `slideUp`(기본) · `easeOutExpo` · `punchScale` · `fadeSmooth` |
| 자막 내보내기 | `--export-srt out.srt` | 낭독 시작(`at`)과 TTS 실측 길이로 `.srt`(UTF-8 BOM)를 만든다 — 영상과 같은 스펙에서 뽑힌다 |

`librosa` 는 선택 의존성이다. 없으면 numpy+ffmpeg 폴백으로 같은 결과를 낸다(설치 없이 동작 확인).
`python3 tools/cinema-kinetic-harness/scripts/beat_snap.py --self-test` 로 검출기와 스냅을 자가 검증할 수 있다.

## 검증

```bash
python3 tools/cinema-kinetic-harness/tests/verify_cinema_kinetic.py \
  --video assets/video/fiu-25th-cinema-kinetic-720p.mp4 \
  --spec tools/cinema-kinetic-harness/presets/fiu-25th.json

python3 tools/cinema-kinetic-harness/scripts/beat_snap.py --self-test
```

6항목: 비디오 스트림 · 오디오 스트림 · 1280×720 · H.264 · AAC 스테레오 · 길이(±0.5초).
`ffmpeg`/`ffprobe` 만 있으면 된다. 이 6항목은 `qa_package_v34.py` QA 스위트에도 들어 있어 평소 점검에서 같이 돈다.
GitHub Actions로도 돌리려면 `tools/cinema-kinetic-harness/ci/verify-cinema-kinetic.yml` 을 `.github/workflows/` 로 복사해 푸시한다
(GitHub App 연결에 Workflows 쓰기 권한이 없으면 그 파일만 푸시가 거부된다 — 저장소 화면에서 직접 추가).

## 재렌더

`presets/fiu-25th.json` 의 `path` 들은 원본 B-roll·BGM 이름이다. 이 저장소에는 그 원본이 없으므로,
그대로 다시 만들려면 같은 이름으로 파일을 `--assets-root` 아래에 두거나 `path`를 고친다.
새 일정·안내 영상은 이 스펙을 복사해 `title`·`cards`·`narrations`·`total_duration` 만 바꾸면 된다.
`presets/song-changgi.json` 은 `look`·`motion`·`--beat-sync` 를 한 번에 보여 주는 참고 레시피다.
