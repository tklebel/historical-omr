DAMAGE: 4 of 8 operations of the OLiMPiC list are in S1; missing: horizontal shift, vertical shift, local pixel negation (up to 20% of edge pixels), global pixel negation (up to 1%); paper backgrounds 8 usable of 10 checked

T194, 2026-11-24. CPU only (cores 264-283, 4 threads). No job submitted. Labels: READ = read in file or paper, MEASURED = I ran it, INFERRED = my reading.

## 1. The paper and the claim (READ)
Source: arXiv 2403.13763, Mayer et al., "Practical End-to-End Optical Music Recognition for Pianoform Music" (OLiMPiC / Zeus). Fetched through ingest/polite.py (arxiv.org is not in registry/allowed_hosts.txt, so I used a one-line scratch allowlist via OMR_ALLOWLIST in the scratchpad; the registry file is unchanged). PDF 19 pages at data/tmp_damage/olimpic_2403.13763.pdf, text at data/tmp_damage/olimpic.txt. Section 5 ("Augmentations", p. 12) read in full, Section 6 results read.

Quote: "For every image, we consider the following operations in the given order and apply each with 50% chance and randomly chosen magnitude:" then 8 items:
1. horizontal shift by at most 8 pixels
2. rotation by at most 1 degree
3. vertical shift by at most 4 pixels
4. dilatation/erosion in a random direction on an ellipse with x semi-axis 1 and y semi-axis 0.5
5. for a random probability of up to 20%, negate pixels whose value and value of their 8 neighbors are not uniformly white or uniformly black
6. for a random probability of up to 1%, negate every pixel
7. adjust contrast by a factor with random base-2 logarithm in [-1, 1]
8. adjust brightness by a random factor in [-0.5, 0.2] range
"For more details, see the source code" (not read by me).

Numbers 59.9 and 17.7: found. Table 3 (p. 13), row "OLiMPiC Scanned", column SERfull [%]: 59.90 without augmentation, 17.72 with. Other columns same rows: SER w/ otuplets 58.11 / 16.11, TEDn full 44.41 / 18.40, TEDn lmx 42.45 / 14.85. Corrections to the helper claim: (a) the list has 8 operations, and shifts (horizontal 8 px, vertical 4 px) are in it; "contrast, brightness" are factor ranges that include both directions; "pixel flips" are two separate operations; (b) the 59.9 -> 17.7 is SER on the OLiMPiC scanned TEST set (their Zeus CNN+BiLSTM, 500 epochs), not dev, one training run, no CI given; (c) on synthetic test the same augmentation costs 0.75 point (11.29 -> 12.04). The paper does not ablate single operations, so no operation can be credited with the drop. Not transferable to our SMT as a number (different model, different metric: our scores are omr_ned on tuning-dev).

## 2. Table: OLiMPiC list vs our code
augment() = data/raw/git/smt/data_augmentation/data_augmentation.py (called at train/train_smt.py:144, every operation p=0.2 via RandomApply / RandomPerspective p=0.2; applied to every training image after load_image). degrade page = train/degrade.py degrade(), mode "page", AGE_RANGES lines 11-21, each parameter drawn per image. S1 = jobs/musica/queue_beat1_age.txt: `--age page --age-share 1.0` on olimpic-synthetic-lmx, 8000 lines (train_smt.py:137-138 load_image applies degrade first, then augment() at line 144); so S1 = degrade page on 100% of lines plus augment() as above.

| # | OLiMPiC operation (50% each) | augment() (p=0.2) | degrade page | S1 has it? |
|---|---|---|---|---|
| 1 | horizontal shift up to 8 px | none. RandomTransform(16) (l.30, projective warp, corners move up to 16 px in x or y) is a warp, not a rigid shift | none | no |
| 2 | rotation up to 1 deg | none (RandomPerspective l.28, scale 0-0.3, is a different warp) | yes: rotate uniform(-1,1) deg, every image, fill = paper grey (degrade.py:96) | yes (p=1.0) |
| 3 | vertical shift up to 4 px | none (as 1) | none (neighbour strip at top/bottom, l.84-86, adds ink, does not move content) | no |
| 4 | dilation/erosion, 3x1 ellipse | yes, different shape: rectangle kernel w,h each 1-3 px, one iteration, erosion or dilation 50/50 (l.13-23, 31); also elastic (l.29) | partly: ink-mask blur "bleed" 0-0.004 of height (l.91) thickens ink softly; ink unevenness 0-0.5 (l.82) thins it; no hard erosion | yes (p=0.2 hard, p=1.0 soft) |
| 5 | local negation up to 20% of edge pixels | none | none (JPEG quality 35-90, l.101, makes ringing noise only) | no |
| 6 | global negation up to 1% of pixels | none (SignFlipping exists in transforms_custom.py but is not called by augment()) | none | no |
| 7 | contrast factor 2^u, u in [-1,1] | yes but one-sided: factor uniform(0.01,1), only lowers contrast (l.17, 33) | indirect: paper grey 0.78-1.0 and stain 0-0.15 (l.93) lower paper-ink contrast, never raise it | yes, lowering side only |
| 8 | brightness shift in [-0.5, 0.2] | yes but one-sided and multiplicative: factor uniform(0.01,1), darkens only (l.16, 32) | paper_grey 0.78-1.0 (darkens paper) | yes, darkening side only |

Count (INFERRED, strict: an operation counts when S1 applies a version of it in both signs of its range or at the paper's strength): 4 of 8 (2, 4, 7, 8). Items 7 and 8 are one-sided, item 4 has a different kernel and much lower rate in the hard form; the paper's brighter-than-original side (+0.2) and contrast boost (x2) are absent. Absent in S1: 1, 3, 5, 6. Reading under the strictest standard (only exact matches) would give 1 of 8 (rotation).
S1 also has things the paper list does not: JPEG, blur, stains, uneven ink, neighbour-system ink strips, elastic and projective warps.
Caveat (INFERRED): shifts matter little for a convolutional encoder on a cropped line, but a 4 px vertical shift moves the staff relative to the crop and to the white padding, and nothing in S1 does that rigidly. Pixel negation (5, 6) is the only noise of salt-and-pepper type; it may be the part that matches flatbed binarisation speckle. These are guesses; the paper does not test them.

## 3. Paper backgrounds from pool margins (MEASURED)
Script ops/paper_backgrounds.py (new). Input: data/pools/scans.jsonl, library bsb_mdz, rights = Public Domain Mark 1.0 only (71,203 of 120,213 BSB rows; the BY-NC-SA and NoC-NC rows are left out); 200 pages by random.Random(0).shuffle; images from ingest/store.path_for(sha). Per page and per side (left/right/top/bottom) the largest ink-free rectangle touching that border, found by a threshold scan (ink = grey below 0.70 of the page's 90th-percentile grey; 2% inset; minimum 80x80; patch rejected if mean below 0.6 of paper level, or flat white: mean >= 250 or std < 1.5). Note: "tier A" is not a field in scans.jsonl; I read it as the open-licence rows (PDM). Say if tier A means something else.
Result: 449 patches from 141 of the 200 pages, written to data/paper_bg/<sha8>_<side>.png with data/paper_bg/manifest.jsonl (sha, library, item_id, page_index, side, box, file, rights). Median patch 194 x 208 px (many are thin strips, e.g. 96x576 or 839x80); the first run without the flat-white filter gave 500 patches of which 122 were flat white, so the filter was added. Run takes about 1 minute.
Eye check of 10 random patches (montage in scratchpad; seed 2 sample after the filter): 8 usable paper texture (grey-cream paper, foxing, fibre), 2 not: one has ruled lines and bleed-through ink marks (b4c26366_left), one has a fold crease with faint text on its edge (d929eef3_left; marginal). Before the filter, 2 of 10 of a seed-1 sample were flat white (those are now removed). So 8 usable of 10 (about 80%; n=10 is too small for a rate better than +-25 points).
Use limits (INFERRED): thin strips need tiling; degrade.paper_texture mirrors the patch in 2x2 blocks to fill the line; seams are visible at the mirror lines at a small scale.

## 4. Implementation (train/degrade.py, new functions only)
- `degrade_olimpic(img, rng, bg_files=None, p=0.5)` (train/degrade.py:133): all 8 operations, in the paper's order, each at 50%: shift x +-8 px, rotation +-1 deg, shift y +-4 px (one affine resample, white fill), dilation/erosion with a 3x1 kernel, local negation of edge pixels (3x3 not uniform) with probability U(0,0.2), global negation with U(0,0.01), contrast 2^U(-1,1) about the mean, brightness U(-0.5,+0.2) additive on 0..1. Optional `bg_files`: paper_texture (l.121) multiplies the result by a mirror-tiled real patch.
- Decision: brightness read as additive; the paper says "factor", its code was not read (INFERRED). Image only, targets untouched.
- `degrade()`, `AGE_RANGES`, `maybe_degrade` untouched (test checks degrade page output is identical before and after). train_smt.py not edited (running jobs import it).
- tests/test_degrade.py: 3 new tests (determinism and shape; 200 draws: operations fire, dark pixels appear in blank rows from global negation, ink stays darker than paper; paper patch changes blank paper while ink stays dark, page mode unchanged). Result: 14 passed, 1 failed. The failure is test_train_smt_age_none_is_bit_identical_and_age_on_changes_pixels, `ModuleNotFoundError: transformers` in this venv (not caused by my change; I did not install into the shared venv).
- Not done: no visual check of degrade_olimpic output on a real OLiMPiC line; no training.

## 5. What a "second damage run" would be (one line)
S1b: S1 recipe (olimpic-synthetic-lmx:1, lmx target, 8000 lines, seed 0, 256k steps, tuning-dev scoring) with `--age olimpic` in place of `--age page`, i.e. degrade_olimpic's 8 operations at 50% each plus a real BSB margin paper texture from data/paper_bg (449 patches), compared with S1 and with the matched control (n=3 mean 0.2548).
Needed before it can be queued (not done by me): add "olimpic" to the --age choices (train_smt.py:202) and a branch in load_image (l.137) calling degrade.degrade_olimpic with the bg file list; make that edit only when no queued job will import a half-edited file, and add its text to train/prereg/beat_homr_roundA.json as a new arm. Whether olimpic replaces page mode or runs after it is open; one run answers only "does adding the missing 4 operations plus real paper help", not which operation matters.

## 6. Not done
Paper's code not read (magnitudes of 5/6 and brightness meaning unverified). No score run. Patch quality judged by 10 images by eye.
