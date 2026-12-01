# Pitch media: homr 0.7.1 against our full stack (2026-12-01)

Built by `ops/pitch_media.py` (line examples) and `ops/pitch_media_page.py` (page example). Each folder holds `scan.png`, `truth/homr/ours .musicxml`, `.svg` (Verovio), `.mp3` (ops/demo_play.py, TimGM6mb soundfont, first 25 s) and `numbers.json`.
Ours = hero1.mix50.s0 averaged weights + beam-8 bar-sum rerank + voice-block reset (`data/eval/results/hero1.mix50.s0.avgB.beam8rerank.vreset`, one start, development tier, not audited). homr = homr 0.7.1 run on the same line image. Line OMR-NED = edit distance / truth symbols, the harness per-line numbers (harness hash 47ede4e5f495926e). Lines were picked from the per-line scores (homr 8 or more edits, ours 3 or fewer); the choice is by hand, so these are showcase lines, not typical ones (set means: homr 0.2016, ours 0.0948 on OLiMPiC scanned tuning).

| Example | Set, line | homr 0.7.1 (edits / symbols = NED) | Ours | Audio difference | Licence | In git |
|---|---|---|---|---|---|---|
| `olimpic_o0049` | OLiMPiC scanned tuning, o0049 | 76 / 101 = 0.752 (56 wrong notes) | 0 / 101 = 0.000 | homr: 12 of 30 notes right; ours 29 of 30 | CC BY-SA 4.0 (OLiMPiC, UFAL) | yes |
| `olimpic_page_6404150_p8` (replaces the single-line example for the OLiMPiC slot; its line o0049 is the third system) | OLiMPiC scanned tuning, 4 lines of page p8 of song 6404150, in system order s1 to s4 | 394 / 519 = 0.759 (lines 109, 81, 76, 128 edits) | 24 / 519 = 0.046 (lines 15, 1, 0, 8) | whole page, 26 to 28 s; homr plays 2.7 s longer | CC BY-SA 4.0 | yes |
| `olimpic_o0383` | OLiMPiC scanned tuning, o0383 | 40 / 93 = 0.430 (27 wrong notes) | 3 / 93 = 0.032 | homr: 15 of 23 notes right and 16 notes played against 23; ours 21 of 23 | CC BY-SA 4.0 | yes |
| `smb_scarlatti_L055K330` | SMB dev2, scarlatti L055K330 line s0 | 31 / 123 = 0.252 | 2 / 123 = 0.016 | none: homr reads all 21 notes right, its 31 edits are dynamics, slurs, flags | CC-BY-NC-4.0 (recorded only, not a filter) | yes (Ruggero 2026-12-01: licence ignored for a hackathon slide) |
| `lieder_p008` | OpenScore Lieder camera dev, whole page p008 | 122 / 436 = 0.280 (homr alone, its own cutter and reader) | 40 / 436 = 0.092 (homr cutter + our reader, step 96k, beam 8, no reset) | see the mp3 (first 25 s) | CC BY 4.0 | yes |

Caveats
- SMB: homr 0.7.1 was never scored on SMB, so the homr SMB number comes from the same musicdiff call the harness uses (`ops/demo_page.py score_lines`), not a result file. On 11 SMB lines I ran, homr read the notes correctly in 10 and missed one note in the other, so no SMB line has a clearly audible homr error; the SMB example shows symbol errors only.
- The homr OLiMPiC outputs are `data/tmp_t37/out_homr` (homr 0.7.1, the run behind the 0.2016 result); the edit distances re-computed with the same musicdiff call equal the result file for all examples (76, 40, 0, 3).
- Lieder page: homr alone on the whole page was run once for this example (CPU, no result file). The page example for ours is the `.pr` result (no voice reset, so not the full stack of the line examples). Audio and SVG cover only the first 25 s and the first engraved page.
- Audio is a MIDI rendering of the MusicXML (notes only, no dynamics or pedal), 90 bpm default of demo_play.
- Page example: only the systems of the page that are in the tuning set (4 of its systems) are concatenated, not the whole printed page. The OLiMPiC data has no full-page scan, so scan.png stacks the four line crops. Built by `ops/pitch_media_olimpic_page.py`. The score is one part, the lines joined with system breaks and each line's own clef/key/time restated.
