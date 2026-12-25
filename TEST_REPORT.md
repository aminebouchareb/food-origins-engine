# Test report: 24 December 2026

## Passed
| Check | Result |
|---|---|
| Unit tests | 13/13 (9 episode data, 4 recovery) |
| Build | Windows, Linux (WSL) and GitHub runner; about 3,800 objects |
| One still per timeline beat, and the 60 s animatic sampled at 4 frames per second | inspected; no jumps, clipping or missing props seen |
| `verify` on 1,800 generated 1080x1920 frames with one deleted and one truncated | found exactly those two, 13 s |
| `repair` | rendered only those two frames |
| `assemble` on the repaired set | 1,800 frames, 1080x1920, AAC, 60 s; passed the ffprobe check; 3 min 15 s |
| GitHub draft run | tests, Kokoro voices, build, 4 stills and 4 full-quality frames; frames match the PC's |
| GitHub recovery sample (`recover.yml`, run 51641613395) | assembled and published 150 finished frames of the active render: 1080x1920, 30 fps, 5 s, AAC; captions and frames inspected |
| Full episode (render run 51631632852, assembled by `recover.yml` run 51684953924) | all 40 sections finished; frame check found nothing to repair; 1,800 frames, 1080x1920, 30 fps, 60 s, AAC, -14.2 LUFS, true peak -1.0 dBTP; no black or frozen parts; one frame per second inspected; the quiet 42 to 45 s is in the spec |
| Popcorn episode generated from the food name | audio, build and 4 stills |

## Fixed
- `probe()` parsed FFmpeg console text and raised `IndexError` on the GitHub runner after 150 good preview frames. It now reads ffprobe JSON and counts decoded frames.
- PyTorch newer than 2.15 breaks Kokoro's tokenizer: the voice stack is pinned.
- Bloom was blended in YUV, which gave a yellow-green cast: now in RGB.

## Cycles or EEVEE
Same scene, frames 100, 781, 1261 and 1771, 1080x1920, GTX 1060, nothing else running.

| | Average per frame | Look |
|---|---|---|
| Cycles, 24 samples | 29.1 s | reference |
| EEVEE, 64 samples, ray tracing and fast GI on | 7.6 s | average brightness 13 to 36 % lower, SSIM 0.78 to 0.92 |

EEVEE loses the bounced light: faces, food, ceilings and shop walls turn dark and flat. **Cycles stays.** EEVEE is available for comparison with `engine/render.py --engine eevee`. It was not timed on GitHub runners, which have no graphics card.

## Not tested
- Repair jobs, the animatic mode and the version gate have not run on GitHub.
- Audio was measured (-14 LUFS), not judged by ear.

## Known limits
- Rigid one-piece arms only approximate crossed arms (44 s).
- Render run 51631632852 started before the ffprobe fix, so its own last step failed after the frames were done, as expected. Its frames were assembled with `recover.yml`; none were rendered again.

## Reference-style correction branch (25 December 2026)
Code changes: crisp rectangular fry meshes, reduced plate pile, opt-in low-bevel R6 limbs and block hair, flatter facial decoration, less extreme depth of field, higher opening camera, eye-level crowd composition and a coordinated amber reveal. Story and existing release remain unchanged. The earlier test results above refer to main before these changes. The new scene must be rendered and reviewed against the original reference MP4s; no claim of visual approval or full render success for this branch.
