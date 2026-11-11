# Audiveris on OpenScore Lieder camera: ours 0.605 vs published 0.858 (2026-11-09, files only, nothing rerun)

Evidence: data/eval/baselines.jsonl, data/eval/results/audiveris-5.9.0/{openscore-lieder-camera,openscore-quartets-camera}.test.json,
data/runs/audiveris-5.9.0/<set>/runs.jsonl, eval/run_audiveris.py, STATE_ARCHIVE.md 2026-10-11 steps 2-4, docs/COPISTA_NOTES.md section 3,
docs/eval_landscape.md 4.2. Verified by reading these files; the per-page statistics below were computed from the result files just now.

## What is the same in both runs (quartets reproduced, Lieder not)
- One binary (Audiveris 5.9.0 .deb, sha fc94eec4...), one runner (eval/run_audiveris.py), one OCR setting (Tesseract "eng"), one harness hash a54b911a.
- Same recipe for both sets: 72 -> 300 DPI Lanczos upscale capped at 20 MP (Legato 2 Appendix B), effective DPI median 268 (Lieder) and 265 (quartets).
- Same page images as the published sets: column image_imslp of guangyangmusic/OpenScore-Lieder (64 pages) and -StringQuartets (252). 0 non-zero Java exit codes on Lieder, 1 of 252 on quartets.
- Failures kept as worst score, not retried: Lieder 1/64 no MusicXML, quartets 22/252.

## What differs, and what is unknown
1. Direction of the gap is the odd part. Legato 2 Table 1 has Audiveris WORSE on Lieder than on quartets, in both columns (camera 85.8 vs 75.4; rendered 76.9 vs 64.6). Ours is BETTER on Lieder (0.605 vs 0.771). Our 0.605 is also better than their rendered-Lieder 76.9, so camera noise or upscaling alone cannot explain it.
2. Symbols in the output: Lieder pooled ed 56,315, symbols in both scores 93,082, ground truth 57,127, so Audiveris wrote about 35,955 symbols (63% of the ground truth). Quartets 71%. Same shape on both sets, nothing special about Lieder.
3. Lieder specifics we do know: the page images have the vocal staves masked and the ground truth is the piano part only (STATE_ARCHIVE 2026-10-11 step 4, "as in Legato 1 Sec. 5"). Our Audiveris output has 1 part on 57/63 pages (piano grand staff as one part), 2 parts on 5, 3 on 1.
4. UNKNOWN, not in any file we hold: (a) the Audiveris version Legato 2 ran (not stated; the copista README lists Audiveris 5.11, released 2026-07-11); (b) whether Legato 2 scored the Lieder Audiveris output against the piano-only ground truth or against the full voice+piano MusicXML, or how it handled an output with fewer/extra parts; (c) whether its "Camera Lieder" is image_imslp of the same 64 pages (the quartet reproduction suggests the column is right). Any of (a)-(c) can move 0.25; (b) is the one that would also raise a published number above ours, since scoring against extra vocal-staff ground truth would add only misses.
5. Coincidence to note, not a finding: our Audiveris on Polish scores is 0.8579, equal to the published Lieder 85.8. Different set, different ground truth; no link is claimed.

## Verdict for the paper
Unexplained, and it cannot be settled from our side alone: the published number does not state version or scoring of voice parts. Keep Lieder/Audiveris as "unreproduced; ours 0.605 (n=64 pages, 1 seed), published 0.858". Do not use 0.858 as a bar on Lieder. The binding Lieder bars are Legato 1 (0.449 published) and copista (our scored 0.184 / 0.183).

## What a rerun would need
- A rerun with 5.11 tests hypothesis 4a only. Download 5.11.0 .deb (about 100 MB, GitHub API asset route as for 5.9.0 via ops/get_tool.py), same runner and tessdata.
- Cost: sum of per-page JVM time on Lieder in the 5.9.0 run was 0.84 h (64 pages, median 47 s each); about 4 min wall with 16 workers, so under 2 CPU-h, no GPU. Quartets would be 4.9 h of JVM time (only if the version turns out to matter).
- Not run because: (1) it is a new look at a sealed set (look key = .deb sha, so allowed once for a new binary) and choosing the version after seeing the gap is a forking path that needs a DECISIONS entry from the Manager; (2) another worker is editing eval/harness.py, so the harness hash will change and the new result could not sit beside the a54b911a results without rescoring all of them.
- Cheaper alternative with no new look: ask the Legato 2 authors for version and voice-part handling (needs Ruggero).
