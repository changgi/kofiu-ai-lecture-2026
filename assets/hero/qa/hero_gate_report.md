# HERO 3D gate — PASS

`/workspace/work/fiu-hero3d-male-20261212/out/hero.mp4`

| check | result | measured | threshold |
|---|---|---|---|
| aspect | PASS | 1280×720 → 1.778 (16:9 = 1.778) | ±0.015 |
| resolution | PASS | width 1280 px | ≥960 |
| duration | PASS | 3.00 s (requested 3 s) | ±0.35s |
| silent | PASS | no audio stream | 0 |
| codec | PASS | h264 / yuv420p | h264/yuv420p |
| faststart | PASS | moov before mdat | True |
| frames | PASS | 72 frames @ 24 fps | ≥48 |
| background_static | PASS | frame-to-frame MAD 0.32 · drift range 1.71 · PSNR 51.2 dB (top 0.21 · bottom 0.22 · left 0.30 · right 0.38) | MAD≤3.0 · range≤8.0 · PSNR≥30.0 |
| subject_motion | PASS | subject MAD 2.76 · changed 14.12% of ROI · peak 175.0 | MAD≥0.6 · changed≥2.0% |
| motion_localized | PASS | subject/background energy ×8.69 · peak ×21.88 (motion must live in the subject, not everywhere) | ×≥1.5 / ×≥1.8 |
| loop_seam | PASS | first↔last MAD 2.22 over a 3.0s clip (≤6 loops cleanly, above it the page holds the last frame) | warn>6.0 fail>12.0 |
| keyframe_lock | PASS | first frame vs keyframe PSNR 36.0 dB | ≥18.0 |

- QA: `qa_hero_frames.png` · `qa_motion_map.png`
- report: `hero_gate_report.json`
