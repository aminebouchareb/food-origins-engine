# Test report: 24 December 2026

## Passed
| Check | Result |
|---|---|
| Unit tests (both episodes) | 9/9 |
| Potato-chip build, Windows and Linux (Blender 5.3.0) | OK, about 3,800 objects |
| One frame for each of the 60 timeline beats | rendered and inspected; defects fixed |
| Five-second preview | 540x960, 30 fps, 150 frames, H.264 + AAC, burnt-in captions |
| Linux, CPU only, 1080x1920 final preset | 3 frames rendered; look matches the GPU frames |
| Popcorn episode generated from the food name | audio, build and 4 stills rendered |
| Narration (Kokoro-82M) | 20 lines, none truncated, peak -5.0 dB in the preview |

## Speed, 1080x1920 final preset
| Machine | Per frame | 1,800 frames |
|---|---|---|
| GTX 1060 (OptiX) | about 30 s | about 15 h |
| i7-7700HQ, 8 threads, Linux under WSL | about 97 s | about 49 h |

## Not tested
- The GitHub Actions workflow has never run on GitHub, and `setup_linux.sh` has only had a syntax check.
- The full 60 s render, the `animatic` stage and the `assemble` stage have not run.
- Audio was measured, not judged by ear.
- Motion was inspected frame by frame only for the first five seconds.

## Known limits
- Rigid one-piece arms only approximate crossed arms (44 s).
- The WSL test used libraries unpacked by hand; `setup_linux.sh` installs the same packages with apt.
