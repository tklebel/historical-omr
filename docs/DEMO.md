# Hackathon demo on the pick (2026-12-01): hero1.mix50 step 96,000, shown start 0, beam 8 + bar-sum rerank

Pick: DECISIONS.md, entry "08:00Z PICK". Model shown: hero1.mix50.s0 at step 96,000 (94 M parameters, ViT encoder pretrained on IMSLP images, LMX-plus text target, 50% OLiMPiC synthetic share). Decode: beam 8, then keep the reading whose bars add up (bar-sum rerank). Weights: train/runs/hero1.mix50.s0/step_96000.pt (md5 f2d997b6b00e0d05f9d744ca96b68309, same file as on Linz). Supersedes the interim DEMO.md of 11-29 and docs/demo_1201/SCRIPT.md (written for the 40k quick-test model).

## The sentence on every screen and handout (audited wording, verbatim)
"On 1,396 scanned piano lines used for development, three runs of our 50%-mix model score 0.157, 0.139 and 0.162 (lower is better) against 0.202 for homr 0.7.1. We added this mix and chose the training step while watching these lines, our originally planned runs had not met the target, and this is not yet a test on fresh data."

Four notes that go with it, on the same page:
- The converter from model text to MusicXML is outside the scorer hash; without the added direction symbols the three-start mean is 0.158.
- The numbers with the rerank (0.1337 / 0.1186 / 0.1424) are one run each, and the rerank rule was tuned on these lines.
- SMB dev2 is not called clean.
- The encoder was pretrained on IMSLP images.

Not to say: any claim of superiority over homr or of a record; any claim of generalisation; any score for the old library scans (no true score); any 7B number without the batch note.

## The 3-minute run
1. (0:00) What it is: a model with 94 M parameters reads one line of a scanned piano score and writes the music as text; we turn the text into a score and compare it with the true score (OMR-NED: edits needed divided by symbols, lower is better). Show `results/hackathon_failure_classes.md`: the last two rows are the 50%-mix model, greedy and with the rerank, three starts each (means 0.1525 and 0.1316), n beside each row.
2. (1:00) Open `docs/demo_1201/page/page.html` (offline copy: `docs/demo_1201/fallback/printable.html`, one file). Each card shows scan, true score and the model's score, decoded with beam 8 + rerank, one line at a time. Show three cards and say only what the model reads: o0300 (the line nearest the median error for the 40k quick-test model; this model 0.063), o0255 (the dirtiest scan; 0.072), crop05 (an old Bavarian print, no true score, nothing is scored). The six OLiMPiC lines were picked by hand for variety before this model was decoded; their pooled score 0.117 is a sample of 6 lines, not a result. Failures are shown as they are: o0625 reads 0.339 (the large score comes from marks and tuplets; check it by eye before saying why).
3. (2:00) The test beside the demo: `python ops/score_sample.py samples/olimpic_scanned_20_mix50` (CPU, a few seconds) must print `OMR-NED 0.0997 on 20 lines`. Say exactly: "20 lines of OLiMPiC scanned, one model start (start 0 of 3), one decode run, harness hash 47ede4e5f495926e, n=20 lines: a sample, not comparable to the full 1,396-line number (0.1337 for this start and decode)". The 20 lines are every 70th line of the tuning list by position (o0000, o0071, o0142, o0212 ... o1372), not hand-picked. Per-line NED runs from 0.000 to 0.790 (median 0.040); bootstrap 95% interval over the lines 0.040 to 0.191; one line (o0647) holds 42% of the edits. The score of the same 20 lines inside the full run is also 0.0997 (950 edits over 9,531 symbols).
4. (2:30) The one trust check: a stranger can recompute the table with `python ops/failure_classes.py` from the result files in `data/eval/results/`, and the formula (sum of edit distances over sum of symbols) is in docs/reviews/headline_from_pages.md.
5. (3:00) What it does not show: homr 0.7.1 scores 0.2016 on the same lines (one run); our three starts at step 96,000 score 0.1566 / 0.1390 / 0.1618 greedy and 0.1337 / 0.1186 / 0.1424 with the rerank, all on the development lines the mix and the step were chosen on. The sealed test set is untouched. Not shown: fresh data, a second-reader check of any line.

## Fallback if the machine fails
`docs/demo_1201/fallback_run.txt` (also `data/demo/fallback_run.txt`) holds the recorded output of steps 3 and 4 (made 2026-12-01). `docs/demo_1201/fallback/printable.html` is the page of step 2 with the pictures inside, no network needed. `results/hackathon_failure_classes.md` is a plain file. The SMB cards (CC-BY-NC) are only in the private bundle `/data/nfs/datasets/historical-omr/shared/demo_1201/full/page_inline.html`.

## Rebuild
`docs/demo_1201/REBUILD.sh /data/nfs/datasets/historical-omr/shared/demo_1201/runs/hero1.mix50.s0.step96000` rebuilds page and fallback; with the saved `decoded.jsonl` in the work folder only the CPU step runs (15 s). A fresh decode needs one card with 12 GB free under the card's flock.

## Labels for the 3 old library scans (crop00, crop05, crop10)
"crops of library scans (Bavarian State Library, Public Domain Mark), not eval data, not the pool; first system of three different pages, chosen by rule before decoding; no score". The earlier 20-crop decode of 11-29 (data/demo/crops_1129) was made with another model (beat1.agepaper.s2); do not show it as this model.

Playing the music live in the pitch: `docs/demo_1201/PLAYBACK.md`.
