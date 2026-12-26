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
- Repair jobs have not run on GitHub (no render has needed them). The animatic mode and the version gate have, see the end of this report.
- Audio was measured (-14 LUFS), not judged by ear.

## Known limits
- Rigid one-piece arms only approximate crossed arms (44 s).
- Render run 51631632852 started before the ffprobe fix, so its own last step failed after the frames were done, as expected. Its frames were assembled with `recover.yml`; none were rendered again.

## Reference-style corrections (25 December 2026, branch `integrate/reference-style`)
Compared by eye with the original videos: cotton candy (63.6 s) and both pizza edits (56 s, 68 s) match the lengths in SERIES_STYLE.md exactly. The frozen city clip was compared with the 59.9 s edit of the same episode; SERIES_STYLE.md lists 59.4 s.

| Found | Changed in code |
|---|---|
| White ringed eyes, which no reference uses | black ovals with a larger highlight |
| Brows cut through the fringe, seam in the moustache | brow heights limited (unit test), halves joined |
| Flat cap instead of hair, shiny skin | hair wraps sides and back; matte skin and hair; dark curls for the teen |
| Wood-coloured fries, dark macro chip, merged chips in the bag, badge over "99%" | food colours, macro and bag lights, flatter hero chip, lower print |
| Yellow whites | neutral restaurant lights |
| Crowd small above empty carpet | diners grouped behind the customer on the cut at 49 s, closer camera |

- Unit tests: 18/18. The other beats (35 stills) and popcorn (build and 4 stills) were inspected: no breakage seen.
- `clips` stage: tested locally with two shards, then on GitHub (run 51775395247): four clips, each 540x960, 150 frames, 5 s, AAC; no black or frozen parts. The final hair shape came after that run, so the clips were rendered again.
- A later assembly no longer replaces an episode that is already published (confirmed by run 51822077531).
- Full render: see the last section. `potato_chips.mp4` in the release is still the earlier version.

### Black apron in the first animatic of this version (run 51808708066)
- Found by viewing it: the chef's apron was solid black in frames 812-824 and 839-875. All 1,800 frames were compared with a clean local render; no other frame was affected (1799-1800 are the intended cut to black).
- Not reproduced locally (alone, in short runs, or in the same run from frame 601, with and without persistent data), so the cause inside Blender is not proven. The scene itself is fine.
- Changed: Blender rebuilds the scene for every frame instead of keeping it in memory. Every render job also compares its frames with thumbnails from a second run of Blender, renders odd ones again, and removes any that stay wrong so that the recovery workflow repairs them.
- Tested: the comparison finds exactly those 50 frames in the faulty video; 20/20 unit tests, including a frame that recovers and one that does not.

### New animatic and full render (25 December 2026, branch `fix/black-frames`)
- Animatic, run 51816542785: 1,800 frames, 60 s, AAC; no wrong black areas.
- Full render, run 51822077531: 40 of 40 frame jobs succeeded, no repair needed, 3 h 46 min in total. Published as `potato_chips-run51822077531.mp4`; `potato_chips.mp4` is unchanged (same SHA-256 as the local copy).
- File: 1080x1920, 30 fps, 1,800 frames, 60.0 s, H.264 and AAC, 61.6 MB; -14.2 LUFS, true peak -0.9 dBFS.
- All 1,800 frames compared with the clean local render: only 1799-1800 differ (intended cut to black). No frozen part of 0.5 s or longer.
- Viewed: one picture per second and ten larger stills. Not watched in real time; sound measured, not judged by ear.
- Small leftovers: a caption covers "NOW 99% AIR" for about a second near 57 s; raised arms hide some faces in the crowd shot.

## The Forbidden Crunch (`potato_chips_v2`, 26 December 2026, branch `episode/potato-chips-v2`)
- Animatic, rendered locally: 270x480, 30 fps, 1,800 frames, 60.0 s, H.264 and AAC. GitHub run 51938394200 failed in the audio step: the Linux voice engine needed 1.23 times speed for "PUT YOUR FORKS DOWN!" (limit 1.2). The line now has 1.3 s and runs at 1.05. No full-resolution render was started.
- Viewed: four pictures per second over the whole minute, six per second from 47.5 to 57.5 s. Not watched in real time; sound measured, not judged by ear.
- Unit tests: 25/25, including word-for-word dialogue, cuts on whole frames, planned silences, and no chip visible before the reveal at 30.44 s.
- Dialogue: 15 lines, none cut off, speaking rate at most 1.2 times the voice's normal speed.
- Sound: -14.9 LUFS, true peak -0.8 dBFS. Silence after the crunch (40.95-43 s) and before the shout (43.5-44 s) is -91 dB.
- Black only where intended (3.87-4.0 s, 59.6-60.0 s); no frozen part of 0.4 s or longer.

| Found in the first animatic | Changed |
|---|---|
| Arms, chips and paper covered the customer's face on "I WANT FIFTY MORE!" | crowd, chips and paper moved off his face |
| Chef looked angry after "What have I created?" | worried, then wide-eyed |
| Tunnel ended on half a second of blank white | flight ends under the TODAY sign |
| True peak +3.8 dBFS on the crunches | oversampled limiter, AAC at 320 kbit/s (static-loudness episodes only) |

Known limits: provisional Kokoro voices, weakest when shouting; rigid one-piece arms; the bitten chip covers part of the customer's face at 40 s; shots average 1.5 s against 2.3-2.9 s in the reference videos; the frozen city reference is another edit of the same episode.

GitHub run 51939717788 (commit 10c88ed) succeeded. Published as `potato_chips_v2-animatic-58cb1c811e.mp4` in the `draft` release: 270x480, 1,800 frames, 60.0 s, H.264 and AAC, 7.5 MB; -14.9 LUFS, true peak -0.5 dBFS; black and the two measured silences as planned. Compared with the local render over all frames, and the seven least similar by eye: same picture, captions and mouths differ by a few frames because the voice engine times speech differently on Linux.

### No music, no text (26 December 2026)
- Owner's decision after the animatic: music, captions and the opening title removed; voices and sound effects kept. Writing on objects (year signs, TODAY, the chip bag) is part of the scene and stays. Full render approved with these changes.
- Local animatic encoded again from the same frames: speech identical, 0 caption lines, one picture per second viewed; 26/26 unit tests; -15.3 LUFS, true peak -1.1 dBFS (limiter lowered by 1 dB, because crunches stand out more without music).
- Without music there are completely silent gaps of 0.4-0.8 s outside the planned silences, for example at 20, 22, 33 and 35 s.
