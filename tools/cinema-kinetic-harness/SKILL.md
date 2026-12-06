---
name: cinema-kinetic-video
description: "Builds broadcast-grade continuous-cinema shadowed kinetic-typography explainer videos (Korean/English) from a JSON storyboard spec: seamless B-roll concatenation, translucent dark-vignette numeric overlays (zero AI text corruption), warm HyunsuMultilingualNeural narration, sidechain-ducked orchestral BGM, moving closing clip, and generous fade-out."
---

# Cinema Kinetic Video Skill

Produces 16:9 (1280×720, 30fps, H.264/AAC) documentary & executive briefing videos that keep live cinematic B-roll running continuously under translucent dark-cinema shadows (`rgba(7,12,24,0.62)`) with large luminous kinetic numbers and a warm, unhurried closing sequence.

이 저장소의 산출물: `assets/video/fiu-25th-cinema-kinetic-720p.mp4` — 「숫자로 보는 FIU 25주년」 51초(23.3MB, 1280×720, H.264/AAC, faststart). 스토리보드는 `presets/fiu-25th.json`.

## Core Principles (Learned & Locked)

1. **No jarring white-screen cuts**: Keep B-roll moving continuously behind a soft dark vignette scrim (`rgba(7,12,24,0.62)` + rounded glass frame) so data beats feel integrated with the opening/closing cinema.
2. **Zero AI-garbled Korean text**: Render all Korean typography & animated counters deterministically with Pillow (`NotoSansKR-700.ttf` / `NotoSansKR-500.ttf`), never trusting AI video generators to spell Korean numbers.
3. **Warm Documentary Voice**: Use `ko-KR-HyunsuMultilingualNeural` with gentle low-end studio EQ (`bass=g=2.5:f=140`) and `sidechaincompress` BGM ducking (`threshold=0.02:ratio=4`).
4. **Unhurried Moving Outro**: End with a real moving closing clip + 2.4s visual / 3.5s audio fade-out (`>= 8.5s` total closing beat).
5. **Web-ready by default**: `-movflags +faststart`(moov 앞머리), 720p, AVC High@4.0 — GitHub Pages·CDN에서 Range(206) 스트리밍이 그대로 된다.

## Quick Usage

```bash
# 1) 준비 — ffmpeg + Python 패키지, 키트 폴더의 fonts/ 에 한글 폰트 2종
python3 -m pip install -r tools/cinema-kinetic-harness/requirements.txt

# 2) 렌더 — 스펙의 상대 경로(clips·bgm)는 --assets-root 기준으로 찾는다
python3 tools/cinema-kinetic-harness/scripts/build_cinema_kinetic.py \
  --spec tools/cinema-kinetic-harness/presets/fiu-25th.json \
  --assets-root . \
  --out assets/video/fiu-25th-cinema-kinetic-720p.mp4

# 3) 검증 — 6항목 자동 검사(스트림·해상도·코덱·길이)
python3 tools/cinema-kinetic-harness/tests/verify_cinema_kinetic.py \
  --video assets/video/fiu-25th-cinema-kinetic-720p.mp4 \
  --spec tools/cinema-kinetic-harness/presets/fiu-25th.json
```

- 폰트: `fonts/NotoSansKR-700.ttf`·`fonts/NotoSansKR-500.ttf` 를 두거나 `CINEMA_KINETIC_FONT_BOLD` / `CINEMA_KINETIC_FONT_REGULAR` 환경변수로 지정한다. 없으면 OS 기본 한글 폰트(리눅스 Noto/Nanum, macOS AppleSDGothicNeo, Windows 맑은 고딕)를 쓴다.
- `presets/fiu-25th.json` 은 FIU 포털에 실제로 탑재한 최종 레시피다. 원본 B-roll(`kofiu-scene*.mp4`)·점수(`fiu-documentary-score.mp3`)는 이 저장소에 없으므로, 그대로 재렌더하려면 같은 이름으로 `--assets-root` 아래에 두거나 `path`를 바꾼다. 새 영상은 이 스펙을 복사해 `title`·`cards`·`narrations`·`total_duration` 만 갈아 끼우면 된다.

## Storyboard spec (핵심 필드)

| 필드 | 의미 |
|---|---|
| `total_duration` | 완성 길이(초). 검증 스크립트가 ±0.5초로 대조한다 |
| `opening_clips` / `mid_clips` / `closing_clips` | `{path, ss, dur, vf?}` — 무음 B-roll 구간. `mid_clips` 위에 숫자 오버레이가 얹힌다 |
| `overlay_window` | `{start, duration}` — 숫자 패널이 켜지는 구간 |
| `cards` | `{start, end, pill, top_label, main_text, main_size, main_color, count_from, count_to, count_fmt, count_sec, sub_label}` |
| `narrations` | `{at, narration}` — `at` 초에 한국어 내레이션을 얹는다(edge-tts) |
| `voice` / `bgm` | 낭독 음성(기본 Hyunsu) / 배경음악 경로 |

## CI · QA

- **CI 정의** — `tools/cinema-kinetic-harness/ci/verify-cinema-kinetic.yml` (키트·영상·스펙이 바뀐 push/PR에서 ffprobe 6항목). 그대로 쓰려면 `.github/workflows/` 로 복사해 푸시한다. GitHub App 연결에 `Workflows` 쓰기 권한이 없으면 이 파일만 푸시가 거부되므로, 저장소 화면에서 직접 추가한다.
- **QA 스위트** — `qa_package_v34.py` 의 정적 검사에 이 키트·영상·스펙·검증(6항목)이 포함되어 있어, 평소 QA만 돌려도 같이 검증된다.
