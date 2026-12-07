---
name: cinema-kinetic-video
description: "v2.0 — Builds broadcast-grade continuous-cinema shadowed kinetic-typography explainer videos (Korean/English) from a JSON storyboard spec: seamless B-roll, librosa/numpy beat-snapping, Lemo Opuscar film look presets, Video ShotCraft motion easing recipes, zero-garble Pillow typography, HyunsuMultilingualNeural narration, sidechain-ducked BGM, and moving closing clip."
---

# Cinema Kinetic Video Skill (v2.0)

Produces 16:9 (1280×720, 30fps, H.264/AAC) documentary & executive briefing videos that keep live cinematic B-roll running continuously under translucent dark-cinema shadows (`rgba(7,12,24,0.62)`) with large luminous kinetic numbers and a warm, unhurried closing sequence.

이 저장소의 산출물: `assets/video/fiu-25th-cinema-kinetic-720p.mp4` — 「숫자로 보는 FIU 25주년」 51초(23.3MB, 1280×720, H.264/AAC, faststart). 스토리보드는 `presets/fiu-25th.json`.

**v2.1 산출물** — `assets/video/kofiu-hualong-1080p.mp4` 「화룡진군 에디션 — 개조식 브리핑」 1분 54초(1920×1080 · 30fps · 27.7MB). 스토리보드 `presets/kofiu-hualong.json`, 렌더러 `scripts/build_cinema_kinetic_v21.py`(아래 v2.1 항목).

## Core Principles (Learned & Locked)

1. **No jarring white-screen cuts**: Keep B-roll moving continuously behind a soft dark vignette scrim (`rgba(7,12,24,0.62)` + rounded glass frame) so data beats feel integrated with the opening/closing cinema.
2. **Zero AI-garbled Korean text**: Render all Korean typography & animated counters deterministically with Pillow (`NotoSansKR-700.ttf` / `NotoSansKR-500.ttf`), never trusting AI video generators to spell Korean numbers.
3. **Warm Documentary Voice**: Use `ko-KR-HyunsuMultilingualNeural` with gentle low-end studio EQ (`bass=g=2.5:f=140`) and `sidechaincompress` BGM ducking (`threshold=0.02:ratio=4`).
4. **Unhurried Moving Outro**: End with a real moving closing clip + 2.4s visual / 3.5s audio fade-out (`>= 8.5s` total closing beat).
5. **Web-ready by default**: `-movflags +faststart`(moov 앞머리), 720p, AVC High@4.0 — GitHub Pages·CDN에서 Range(206) 스트리밍이 그대로 된다.

## v2.0 — 비트싱크 · 필름룩 · 모션샷

| 기능 | 스펙·플래그 | 동작 |
|---|---|---|
| **비트싱크** | `--beat-sync` | `scripts/beat_snap.py` 가 BGM 온셋을 검출해 카드 컷을 가장 가까운 온셋에 `±0.35s` 안에서 스냅한다. 온셋은 librosa 우선, 없거나 실패하면 numpy+ffmpeg 폴백(무설치 동작). 앞 카드와 최소 0.8초·오버레이 끝 0.3초 여유를 지키고, 옮긴 컷은 `[beat-sync] onsets=… cards=… moved=…` 로 출력한다 |
| **필름룩** (`lemo-opuscar` 영감) | `spec.look` | `cinematic-navy`(기본) · `golden-archive` · `noir-editorial` · `warm-documentary` — 색보정(`eq`/`colorbalance`/`hue`) + 비네트를 최종 영상에 한 번에 건다 |
| **모션샷** (`video-shotcraft` 영감) | `card.motion` | `slideUp`(기본) · `easeOutExpo`(빠른 감속) · `punchScale`(작게 시작해 타이틀 팝) · `fadeSmooth`(이동 없이 알파 페이드) |
| **자막 내보내기** | `--export-srt out.srt` | TTS로 만든 낭독 구간의 실제 길이를 재서 `{at}` 시작·정확한 종료의 `.srt`(UTF-8 BOM)를 남긴다 — 유튜브·프레젠테이션 자막용 |

`presets/song-changgi.json` 이 세 기능을 모두 쓴 참고 레시피다(필름룩 + 카드별 모션 4종 + 비트싱크 44초).

## v2.1 — 1080p 개조식(불릿) 브리핑

| 기능 | 스펙 | 동작 |
|---|---|---|
| **해상도** | `--spec` 없이 스크립트 안 스토리보드 | **1920×1080 / 30fps**. B-roll(720p)을 켄번즈 1.02~1.12로 확대해 채운다(픽셀 보간은 cv2 warpAffine) |
| **개조식 카드** | `kind:"bullets"` | 라벨 열(오른쪽 정렬) + 값 열 2단. 카드당 3~4줄 · 제목 62px · 값 38px · 라벨 31px. `fit_fonts()`가 카드 폭(1560px)을 넘으면 자동 축소 → **잘림·겹침 0** |
| **다운비트 컷** | `bpm`·`beat_phase` | 102 BPM 마디(2.3529s)의 **3배마다** 카드 교체 = 3마디 7.06초. 온셋 위상은 `beat_snap.py` 로 검출한 1.078s |
| **불릿 등장** | 고정 리듬 | 카드 시작 +0.30s, 이후 **8분음표 0.588s 간격**으로 한 줄씩 — 행진하는 리듬 |
| **라이트 스윕** | 컷마다 | 골드 가우시안 밴드가 0.5초에 걸쳐 좌→우로 지나간다 |
| **오디오** | `--bgm` | BGM 단독 + `loudnorm=I=-16:TP=-1.5:LRA=11`, 0.6s 페이드인 / 2.85s 페이드아웃 |
| **원본 자막 가리기** | 스크림 | 좌→우 0.945→0.26 + 하단 밴드 0.97 — B-roll 에 박힌 자막·로고가 화면에 비치지 않는다 |
| **구간 렌더** | `--from --to --mute` | 15초 단위로 나눠 렌더한 뒤 `ffmpeg -f concat -c copy` 로 합치고 오디오를 입힌다(2코어 환경 114초 → 8조각) |

```bash
# v2.1 — 화룡진군 개조식 브리핑(자산은 저장소에 없으므로 --assets-root 로 지정)
python3 tools/cinema-kinetic-harness/scripts/build_cinema_kinetic_v21.py \
  --assets-root /path/to/clips --bgm /path/to/hualong.wav \
  --from 0 --to 114 --out assets/video/kofiu-hualong-1080p.mp4
```

## Quick Usage

```bash
# 1) 준비 — ffmpeg + Python 패키지(edge-tts·Pillow·numpy), 키트 폴더의 fonts/ 에 한글 폰트 2종(선택)
python3 -m pip install -r tools/cinema-kinetic-harness/requirements.txt

# 2) 렌더 — 스펙의 상대 경로(clips·bgm)는 --assets-root 기준으로 찾는다
python3 tools/cinema-kinetic-harness/scripts/build_cinema_kinetic.py \
  --spec tools/cinema-kinetic-harness/presets/fiu-25th.json \
  --assets-root . \
  --out assets/video/fiu-25th-cinema-kinetic-720p.mp4

# 2b) 비트싱크까지 — 카드 컷을 BGM 온셋에 맞추고 자막도 뽑는다
python3 tools/cinema-kinetic-harness/scripts/build_cinema_kinetic.py \
  --spec tools/cinema-kinetic-harness/presets/song-changgi.json \
  --assets-root . --beat-sync --export-srt output_cinema.srt --out output_cinema.mp4

# 3) 검증 — 6항목 자동 검사(스트림·해상도·코덱·길이)
python3 tools/cinema-kinetic-harness/tests/verify_cinema_kinetic.py \
  --video assets/video/fiu-25th-cinema-kinetic-720p.mp4 \
  --spec tools/cinema-kinetic-harness/presets/fiu-25th.json

# 4) 비트 검출기 자가 검증(클릭 트랙 합성 → 온셋·스냅 확인)
python3 tools/cinema-kinetic-harness/scripts/beat_snap.py --self-test
```

- 폰트: `fonts/NotoSansKR-700.ttf`·`fonts/NotoSansKR-500.ttf` 를 두거나 `CINEMA_KINETIC_FONT_BOLD` / `CINEMA_KINETIC_FONT_REGULAR` 환경변수로 지정한다. 없으면 OS 기본 한글 폰트(리눅스 Noto/Nanum, macOS AppleSDGothicNeo, Windows 맑은 고딕)를 쓴다.
- `presets/fiu-25th.json` 은 FIU 포털에 실제로 탑재한 최종 레시피다. 원본 B-roll(`kofiu-scene*.mp4`)·점수(`fiu-documentary-score.mp3`)는 이 저장소에 없으므로, 그대로 재렌더하려면 같은 이름으로 `--assets-root` 아래에 두거나 `path`를 바꾼다. 새 영상은 이 스펙을 복사해 `title`·`cards`·`narrations`·`total_duration` 만 갈아 끼우면 된다.
- `librosa` 는 선택이다. 설치하면 정밀 온셋 검출, 없으면 numpy+ffmpeg 폴백으로 같은 `--beat-sync` 가 동작한다.

## Storyboard spec (핵심 필드)

| 필드 | 의미 |
|---|---|
| `total_duration` | 완성 길이(초). 검증 스크립트가 ±0.5초로 대조한다 |
| `look` | 필름룩 프리셋 이름(선택, 기본 `cinematic-navy`) |
| `opening_clips` / `mid_clips` / `closing_clips` | `{path, ss, dur, vf?}` — 무음 B-roll 구간. `mid_clips` 위에 숫자 오버레이가 얹힌다 |
| `overlay_window` | `{start, duration}` — 숫자 패널이 켜지는 구간 |
| `cards` | `{start, end, pill, top_label, main_text, main_size, main_color, count_from, count_to, count_fmt, count_sec, sub_label, sub_color, motion}` — `start`/`end` 는 오버레이 시작 기준 상대 초 |
| `narrations` | `{at, narration}` — `at` 초에 한국어 내레이션을 얹는다(edge-tts) |
| `voice` / `bgm` | 낭독 음성(기본 Hyunsu) / 배경음악 경로 |

## CI · QA

- **CI 정의** — `tools/cinema-kinetic-harness/ci/verify-cinema-kinetic.yml` (키트·영상·스펙이 바뀐 push/PR에서 스크립트 문법 + beat_snap 자가 검증 + ffprobe 6항목). 그대로 쓰려면 `.github/workflows/` 로 복사해 푸시한다. GitHub App 연결에 `Workflows` 쓰기 권한이 없으면 이 파일만 푸시가 거부되므로, 저장소 화면에서 직접 추가한다.
- **QA 스위트** — `qa_package_v34.py` 의 정적 검사에 이 키트·영상·스펙·검증(6항목)이 포함되어 있어, 평소 QA만 돌려도 같이 검증된다.
