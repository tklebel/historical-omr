# Playing the music live in the pitch

Ruggero, 2026-12-01: "it would be cool if we live play music in the final hackathon pitch". This is a separate step. It changes nothing in the rehearsed 3-minute run in `docs/DEMO.md`.

## What the audience hears
First the model's reading of one scanned line, then the true score of the same line. Same soundfont, same tempo (90 beats per minute when the file has none), piano on both staves. If the two clips sound the same, the model read the line right.

## Live command (on artemis, from the repo root)
```bash
W=/data/nfs/datasets/historical-omr/shared/demo_1201/work/hero1.mix50.s0.step96000   # the demo's own decoded outputs
G=/data/nfs/datasets/historical-omr/calibration/olimpic-scanned-calib/gt              # true scores of the OLiMPiC lines
.venv-audio/bin/python ops/demo_play.py $W/xml/o0300.musicxml --play --out /tmp/demo_audio   # the model
.venv-audio/bin/python ops/demo_play.py $G/o0300.musicxml     --play --out /tmp/demo_audio   # the truth
```
It takes about 2 s per line on CPU (20 s for the first run of the day, while the files are read into the cache), prints the paths of the `.mid`, `.wav` (and with `--mp3` the `.mp3`) it wrote, then plays the WAV with `paplay`, `aplay` or `afplay`. With no player it prints the path and stops. A MusicXML that music21 refuses is logged on stderr and read by our own small reader; a file with no notes prints "no audio".

## Which line to play
| Line | Clip length | Notes | Why |
|---|---|---|---|
| o0300 | 9.7 s | 54 | first choice: the typical line, prediction and truth have the same notes and length (the page card says OMR-NED 0.063) |
| o0930 | 6.7 s | 43 | shortest clean pair: 0.000, the two clips are the same |
| o0255 | 12.3 s | 71 vs 73 | dirty scan, still close (0.072) |
| o0625 | 7.7 s vs 7.0 s | 65 vs 65 | do not use live: the truth draws tuplet brackets without a number, so the two clips differ in speed |

Play the model clip, say one sentence, then the truth. Do not play more than one pair on stage (about 25 s).

## Prerecorded fallback (no laptop setup, no audio device on the machine)
`docs/demo_1201/audio/` holds, for every public demo line, `<id>.pred.mp3` (the model) and `<id>.truth.mp3` (the truth), plus the `.mid` files. The three old library scans (crop00, crop05, crop10) have the model clip only, because they have no true score. Total 1.8 MB, 30 files. Play with any player on the laptop, for example:
```bash
mpv docs/demo_1201/audio/o0300.pred.mp3 docs/demo_1201/audio/o0300.truth.mp3
```
If the laptop has no sound at all, show the cards on the page and say what the clip would sound like; the scores on the cards are unchanged.

SMB lines (Scarlatti, Beethoven) are CC-BY-NC with no redistribution, so their clips are only in the private bundle `/data/nfs/datasets/historical-omr/shared/demo_1201/full/audio/`, not in git.

## Check without ears (clip lengths and note counts, 2026-12-01)
Length is the clip length without the 1 s tail. Same-length rule: prediction within 10% of the truth.

| Line | Model: s, notes | Truth: s, notes | Length ratio |
|---|---|---|---|
| o0930 | 6.7, 43 | 6.7, 43 | 1.00 |
| o0474 | 12.3, 122 | 12.3, 122 | 1.00 |
| o0625 | 7.7, 65 | 7.0, 65 | 1.10 (flag, see above) |
| o0255 | 12.3, 71 | 12.3, 73 | 1.00 |
| o0300 | 9.7, 54 | 9.7, 54 | 1.00 |
| o1135 | 9.7, 59 | 9.7, 56 | 1.00 |
| SMB Scarlatti 25th | 7.7, 46 | 7.7, 46 | 1.00 |
| SMB Scarlatti 50th | 12.3, 35 | 12.3, 35 | 1.00 |
| SMB Beethoven 75th | 17.0, 66 | 17.0, 66 | 1.00 |
| crop00 / crop05 / crop10 | 9.7, 65 / 15.7, 53 / 5.5, 22 | none | no truth |

This checks length and note count only. Nobody has listened to the clips yet; listen once before the pitch.

## Setup (once, CPU only, the shared `.venv` is untouched)
`uv venv .venv-audio`, then `uv pip install music21 mido numpy` and `uv pip install --no-deps tinysoundfont pretty_midi` (no-deps because tinysoundfont asks for pyaudio, which needs a system library). The soundfont is `data/tools/soundfonts/TimGM6mb.sf2` (6 MB, taken from the pretty_midi package, not in git).
