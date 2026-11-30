Sources: damage_before_after.png starts from the OLiMPiC synthetic line samples/6583477/p3-s2.png (olimpic-1.0-synthetic, Mayer et al., arXiv 2403.13763). prediction_vs_truth.png uses OLiMPiC scanned tuning line page_id o0097 (song 6409323, samples/6409323/p2-s1).
Licences: OLiMPiC data is CC BY-SA; both images are derived from it and are CC BY-SA. Verovio engraving output is ours.
Damage: train/degrade.py degrade_olimpic(img, np.random.default_rng(12), paper_bg_files) with p=0.5 per operation, paper patches from data/paper_bg/*.png (as _paper_bg() loads them, the same call train_smt.py makes for --age olimpic). Seed 12 chosen by eye from seeds 0-20; 5 of the 8 operations fired, plus paper texture. Panels resized to 1200 px wide.
Prediction: model train/runs/beat2.agerender.s0 (seed 0), pred/olimpic-scanned.tuning/o0097.musicxml. Per-page score from data/eval/results/beat2.agerender/olimpic-scanned.tuning.json (the run-folder score file has no per-page rows).
o0097: 3 bars, 102 ground-truth symbols, 36 edits over 208 symbols in both scores = NED 0.173 (set average 0.197, 1396 pages). Edit types: 33 wrong note, 3 wrong flag/beam.
Both engraved panels use the same verovio options (pageWidth 2400, scale 60, adjustPageHeight, no breaks, header and footer off); SVG converted with cairosvg.
Differences, plain words: the three rests are quarter rests in the truth but eighth rests in the prediction (bars 1 to 3, upper staff). Notes, accidentals, slurs, beams and the bass staff match. The measure number 9 and the left margin differ only because the prediction has no measure number.
Not drawn on the images: the differences above. Selection: lines of 2-4 bars with NED 0.17 to 0.24, 12-40 edits; o0097 picked among 3-bar lines for a clean scan.
Commands: .venv/bin/python make.py (scratch script, not committed; imports degrade_olimpic, verovio, cairosvg).
Checks: both PNGs are under 250 KB, 1200 px wide, white background (damage image shows 64-colour palette PNG).

Paper texture: patches cut from blank page margins of Bavarian State Library scans with the Public Domain Mark (ops/paper_backgrounds.py), so the damaged picture carries no extra licence.
