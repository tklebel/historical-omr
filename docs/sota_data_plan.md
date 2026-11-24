# State of the art in OMR training data, and a scale-first plan

Written 2026-11-10 for historical-omr, to be read beside `docs/PLAN_v2.md` and `STATE.md`. Status: complete draft for the manager and Ruggero; nothing in it has been run.

How to read the numbers. Paper numbers are copied from the paper text at the place cited, and are single runs unless a spread is given. How much of each paper I read is listed in section 4. Error measures differ between papers (SER, TEDn, OMR-NED, on different test sets): compare inside a row, never across rows. Project numbers are OMR-NED on tuning-dev (OLiMPiC scanned, 1,396 lines, 100 songs; lower is better), copied from `STATE.md` with their seed counts; I recomputed none of them.

In five lines:
- Every strong system of 2025-2026 is trained on rendered scores only, 200,000 to 310,000 pages. We train on 8,000 lines.
- On real scans those systems still get 32 to 87 of 100 wrong (OMR-NED). More parameters on the same renders did not help on real scans (Legato 2, Table 5).
- What moved real-scan error in measured comparisons: real scans of the target kind in training, even under 100 pages; simple scan-like image damage; dense multi-system content; reading one system at a time; an encoder pretrained on millions of real scans.
- Our own runs agree: three model families trained on the same 8,000 to 15,014 rendered lines land at 0.24 to 0.25, and lines whose content does not match the target (one-staff folk tunes, sparse PDMX piano lines) did not help.
- So the plan is one fixed recipe, and a single plot of tuning-dev error against the number and kind of training lines.

## 1. What the best current OMR systems are trained on and how

| System (source) | Training data: size, real or rendered, licence | Model size, compute | Rendering and image damage | Reported result (test set, measure) | On real or historical scans |
|---|---|---|---|---|---|
| SMT (arXiv 2402.07596) | GrandStaff: 53,882 rendered piano systems (46,882 train with augmented copies, 7,000 test); a quartet set of 38,051 rendered excerpts (dataset section). Rendered only. MIT on the dataset card, CC BY-SA 4.0 in the paper (`COMPETITORS.md`) | conv or Swin encoder, 8-layer 256-wide decoder; parameter count not reported | Verovio; "Camera" copies distorted with ImageMagick operations, old-ink bleeding, paper textures | Table 1: CER, SER, LER on rendered GrandStaff, Camera GrandStaff, Quartets | No real scan tested |
| SMT++ (arXiv 2405.12105v4) | Rendered full pages made by stacking GrandStaff systems, 2 then up to 5 systems per page; then real pages mixed in: Mozarteum 101 pages, Polish Digital Scores 117 pages (both "on request") | same family; not reported | Verovio; 40,000 steps per added system; real pages mixed in over 200,000 steps | Table 6 SER, rendered-only training: Mozarteum 27.7 +/- 2.0, Polish 65.4 +/- 11.3. After fine-tuning on under 100 real pages (5 folds): 14.1 +/- 3.9 and 25.8 +/- 5.2 | Renders alone fail on the Polish historical prints. Under 100 real pages cut the error by more than half. The LEGATO appendix questions the 5-fold setup |
| Zeus, OLiMPiC (arXiv 2403.13763) | OLiMPiC synthetic: 15,014 training systems from 1,095 OpenScore Lieder scores, rendered (17,945 with dev and test). Scanned dev and test: IMSLP scans of 200 scores (Table 1). CC BY-SA | size not reported; one 40 GB A100, 500 epochs | MuseScore 3.6.2; eight simple operations, each on half the images: shifts, rotation up to 1 degree, dilation or erosion, two kinds of pixel noise, contrast, brightness | Table 3: OLiMPiC scanned SER 17.72, TEDn 18.40; rendered TEDn about 13.7 | Without the simple operations scanned SER is 59.90, with them 17.72. Same kind of songs and the same layout as the training renders. On handwritten manuscripts: SER 88.0 (Mayer 2026 row) |
| TrOMR (arXiv 2308.09370) | About 400,000 rendered single-staff images; plus 10,000 pages photographed from a screen or a print, cut into 71,292 staff images (Sec. 4.1). Licence not checked | 4+4 layers, 256 wide | MuseScore renders; real phone photos | Table 3 SER, renders only: 0.081 on photos of paper, 0.528 on photos of screens. With the photo set added: 0.024 and 0.023 | Real photos in training removed most of the error. Single staves, modern print |
| LEGATO (arXiv 2506.19065v2) | PDMX-Synth: 238,386 rendered pages with ABC text, 93.8% of PDMX (Sec. 3.1). Rendered only. PDMX scores are CC0 or public domain. Model weights carry the Llama-3.2 vision licence, which excludes the EU (`DECISIONS.md`) | 836M frozen vision encoder (Llama-3.2-11B-Vision), 101M decoder, 5.9M projector; 10 epochs | MuseScore 3.6.2, abcm2ps; variation only in rendering settings (resolution, margin crop, half landscape); no scan damage | Legato 2 Table 1, OMR-NED: PDMX-Synth test 28.6, camera quartets 58.2, camera Lieder 44.9, IMSLP piano 44.3 | Polish historical scans 86.73 (Transcoda Fig. 1); scanned quartets 66.3 +/- 2.7 (OSSQ-OMR). Page-level training on clean renders does not carry to dense real scans |
| Legato 2 (arXiv 2607.05769v1) | Same PDMX-Synth training split, rendered only (Sec. 3.4). A system finder trained on 1,024 hand-annotated pages, 512 rendered and 512 from IMSLP. Checkpoint chosen on 130 real pages | 113.7M trained parameters on the same kept encoder; finder YOLOv8-m, about 26M; 180 L40 GPU-hours (App. A.2) | reads one system at a time; five epochs | Table 1, OMR-NED: PDMX-Synth test 23.5, rendered quartets 17.1, camera quartets 31.6, rendered Lieder 27.6, camera Lieder 43.6, IMSLP piano 34.2 | Reading by system took camera quartets from 58.2 to 35.2 (Table 4). A decoder twice as large improved renders (23.5 to 21.4) and worsened camera quartets (31.6 to 33.2) (Table 5). Authors: real data is "the primary bottleneck" (App. F.2). No weights released with the paper |
| Transcoda (arXiv 2605.10835) | 310,554 rendered training pages from 216,298 files (PDMX 174,345; GrandStaff 40,859). Rendered only | about 58.8M; 6 hours on one RTX 5090 | pages of 1 to 6 systems made by joining scores; OpenCV geometric distortion, paper backgrounds, Augraphy; kern text normalised | Fig. 1 OMR-NED: rendered 18.46; Polish scans (102 pages) 63.97, against SMT++ 80.16 and LEGATO 86.73 | Table 3b on Polish, from 65.76: without scan damage 76.95, without the label-side augmentation 78.99, without joining scores into dense pages 80.10. Encoder pretrained on about 200,000 unlabelled IMSLP images for two epochs: 60.70. Worst pages: dense piano with bleed-through |
| MuSViT (arXiv 2606.31811, ECCV 2026) | Encoder trained without labels: 30 epochs on DeepScoresV2 renders, then 4 epochs on 9.7M IMSLP page images from about 400,000 works (Sec. 2.1, 2.3, Table 12). Then each task is trained with its labels. Project page: CC BY-NC-SA 4.0; weights on Hugging Face `PRAIG/musvit` behind an access request | 85M encoder, 25M light version | masked-patch reconstruction, random crops only | Table 16, SER after fine-tuning: Mozarteum 10.5, Polish 11.3, against SMT++ 14.1 and 25.8. Frozen encoder: 16.4 average, against 48.6 to 62.4 for general vision encoders (Table 2) | Largest reported gain on the Polish historical scans, still with labelled Polish pages in fine-tuning. Training on real scans from scratch collapsed; the rendered warm-up was needed (App. A.4) |
| OSSQ-OMR baselines (arXiv 2608.10978) | OpenScore String Quartets, 116 scores: 10,016 rendered systems and 8,509 real scanned systems (93 scores, aligned by the authors in over 100 hours); training split 13,552 +/- 128 systems (Table 3), so it contains scans (my inference). Scores CC0; dataset licence not checked | Zeus and SMT from scratch, up to 100,000 updates, 136 runs | Zeus augmentation list | System level, Zeus: 7.3 rendered, 10.6 scanned. Part level best: 3.6 and 5.9 | With scans of the same editions in training, scanned error is 10.6. LEGATO, which never saw them, gets 66.3 on the same scans. Authors: "ABC pretraining on PDMX alone is not sufficient" |
| SMB baseline (arXiv 2506.10488) | 685 real pages, 4,039 regions, KernScores encodings with public-domain scans. Non-commercial per `DECISIONS.md` (section 2D) | SMT from scratch, 5 folds, no pretraining | none reported | Table 2, OMR-NED / SER: piano 57.4 / 31.4, quartet 92.3 / 39.8, one-voice 94.1 / 57.1 | A few hundred real pages alone, from scratch, are too few |
| Manuscripts with synthetic data (Mayer et al., arXiv 2606.09479v1) | Zeus trained on OLiMPiC synthetic, plus synthetic handwriting from Smashcima: 44,192 systems (from GrandStaff) and 16,273 (from OLiMPiC). Real: 159 handwritten piano systems, Moravian Library, 59 for training | Zeus; about 3 days on one A40 | Smashcima places handwritten symbols (MUSCIMA++, 91,255 symbols, CC-BY-NC-SA 4.0) on 13 blank-paper patches | Table 2, SER on 50 real systems (spread over splits 4.2): OLiMPiC only 88.0; then fine-tuned on 59 real systems 41.3; OLiMPiC mixed with synthetic handwriting and no real label 38.1; then fine-tuned 33.2 | A print-trained model fails on handwriting. Synthetic handwriting mixed into base training does as well as 59 real labelled systems. Authors name adaptation on unlabelled scans as the next step |
| Unlabelled target images (Luna-Barahona et al., ISMIR 2024) | 42,136 rendered staves (Verovio, distortion, paper textures) plus unlabelled staff images of the target collection. Old mensural notation, single staves | small conv-recurrent model | as left | Table 2 SER before and after adapting: Capitan 43.1 to 32.9, SEILS 21.3 to 18.5, Guatemala 53.4 to 18.1, Mottecta 29.2 to 16.4, Magnificat 12.8 to 10.6. Trained on the labelled collection itself: 6.2, 1.7, 1.6, 2.9, 1.5 | Unlabelled target images help by 2 to 35 points and stay far from training on labelled pages of the collection |
| Mixing collections (Martinez-Sevilla et al., ISMIR 2023) | 5 mensural training sets, real and rendered, tested on up to 15 collections | small conv-recurrent model | n/a | Fig. 3 and "lessons" section | A set under 4,000 staves from varied sources beats one over 8,000 from one source; handwritten targets are worst |
| copista (`docs/COPISTA_NOTES.md`, no paper) | symbol finder on 87K rendered pages; note-assembly model on 31,800 pages from 28,000 PDMX scores | 28M and 2M | renders | our reproduction, OMR-NED: quartets 0.090, Lieder 0.184, Polish 0.560, MusiCorpus 0.868 (review.md) | Authors: "structure models learned from renders did not transfer to other engravings" |
| General vision-language models, fine-tuned (our runs, `STATE.md`) | 8,000 OLiMPiC synthetic lines | Qwen2.5-VL-7B and olmOCR-2-7B with LoRA, 2,000 steps, about 6.4 H100-h per run | our line renders | tuning-dev: Qwen2.5-VL-7B 0.2436 (n=3), olmOCR-2-7B 0.2414 (n=1). SMT from scratch at the same compute, 256,000 steps: 0.2548 (n=3). Zeus, 15,014 lines: 0.2494 (n=1) | Three model families within 0.01 at this data size. Elsewhere: fine-tuned PaliGemma 2 15.7 and Qwen3-VL 17.1 SER against MuSViT 10.9 (MuSViT Table 23); a Qwen3-VL-2B design was worse than the small Legato 2 decoder (camera quartets 43.7 against 31.6, Table 5). rokot-omr-2b: card not read |
| MusiCorpus (arXiv 2605.18436) | 1,309 hand-annotated historical and handwritten pages; CC BY-NC-SA, licence per part | line model, 4 layers, 768 wide | n/a | SER 27.14% on 2,399 one-voice single-staff test lines | Only one-voice lines have a published baseline |

Not in the table because they report no transcription result I could use: MUSCIMA++ (arXiv 1703.04824; 140 handwritten pages, 91,255 symbols, CC-BY-NC-SA 4.0) and DoReMi (arXiv 2107.07786; about 6,432 rendered pages from Dorico test files with symbol boxes). Both are symbol-level sets; I only searched their text for these facts. CollabScore and JAZZMUS: not read.

What the table says for us:
1. No published system reports a curve of real-scan error against the amount of rendered training data. LEGATO, Legato 2 and Transcoda each train at one size (214,000 to 310,554 pages). "More renders give better scan reading" is assumed, not shown.
2. Rendered-only systems are far from done on real scans: 31.6 to 43.6 on camera photos of modern print (Legato 2), 63.97 on Polish historical prints (Transcoda), 88.0 on handwriting (Zeus).
3. Every row that has real scans of the target kind in training shows the largest drop in its paper: SMT++ 65.4 to 25.8, TrOMR 0.528 to 0.023, OSSQ-OMR 10.6 against 66.3, Mayer 88.0 to 41.3.
4. Image damage does not need to be clever. Eight simple operations took Zeus from 59.90 to 17.72. Nothing I read uses a learned ageing model or tunes damage with a real-against-fake classifier.
5. Content matters as much as image look: dense multi-system pages (Transcoda, +14.34 without), and Legato 2 App. F.2 says PDMX renders are "often low and sparse" beside real pages.

## 2. Where training data at scale can come from with no new human labelling

Every size marked "estimate" is my arithmetic from the stated source, not a count.

### 2A. Symbolic scores, rendered by us (open material)

| Source | Size | Licence | What is known about it |
|---|---|---|---|
| PDMX | 254,077 MusicXML scores (PDMX paper, abstract and Table II); 222,856 without licence conflict (`COMPETITORS.md`); about 102,000 after removing duplicates (Table II); 253,661 on our disk (`DATA_WE_HAVE.md`) | scores CC0 or public domain, dataset CC-BY | LEGATO rendered 238,386 pages from it. Estimate: 1.0 to 1.2 million systems at 4 to 5 systems per page (systems per page not measured). It contains works of our test sets: 45 of 64 Lieder pages and 26 of 252 quartet pages (`data/eval/pdmx_overlap.json`), so the work-level leak check applies before any use |
| OpenScore Lieder | 1,295 scores, 17,945 rendered systems (OLiMPiC Table 1); we hold 14,390 lines, 8,219 usable after leak checks | scores CC0; OLiMPiC CC BY-SA | The only source so far whose renders help on tuning-dev |
| OpenScore String Quartets | 116 scores, 10,016 rendered systems (OSSQ-OMR Table 3) | scores CC0 | Same works as the quartet camera test set. Usable only for works the leak check clears; that count is not established |
| GrandStaff (KernScores piano) | 53,882 systems | MIT (card) / CC BY-SA 4.0 (paper) | Transcoda used 40,859 files of it |
| Our built one-staff lines | 91,253 usable (BFDB 32,559; Essen about 30,000; Norbeck ABC 12,892; humdrum-data 10,326; abc.sourceforge 5,695; Fondo de Musica Tradicional 2,130) | per source in the registry | Did not help: 80% OLiMPiC + 20% abc lines gave 0.4581 (n=3) against 0.4425 (n=3) |
| Mutopia | 2,124 scores (`COMPETITORS.md`) | CC BY-SA, CC BY or public domain, per piece | small |

Our own measurement on content match (`STATE_ARCHIVE.md`, 2026-10-25): SMT trained on 8,000 PDMX piano lines rendered with Verovio scored 0.8234 (n=3) on tuning-dev, on 16,000 lines 0.7809 (n=3). The same model on 8,000 OLiMPiC synthetic lines scored 0.4425 (n=3, kern). The runs differ in date and target version, so this is a rough comparison, but the gap is 0.38 at equal line count. Tuning-dev lines are two-staff piano systems with the sung text printed above the top staff (corrected 2026-11-24: an earlier version of this sentence said 'voice with piano, three staves'; the OLiMPiC lines have 2 header spines in all 14,390 lines and the voice staff is not in the crop, checked by eye on one training and one tuning image); PDMX piano lines are two staves without text. Scaling renders will only pay if the rendered lines look like the pages to be read: multi-staff systems, text under the staff, the density of real editions.

Rendering and image damage, by strength of evidence:
- Measured on real scans: eight simple operations (Zeus Table 3, SER 59.90 to 17.72); scan damage with OpenCV distortion, paper backgrounds and Augraphy (Transcoda Table 3b, 65.76 against 76.95 without); dense pages (Transcoda, 65.76 against 80.10 without); handwritten symbols placed by Smashcima (Mayer Table 2, 88.0 to 38.1). Smashcima code is Apache-2.0 (GitHub API, 2026-11-10); the MUSCIMA++ symbols it places are CC-BY-NC-SA 4.0.
- Used but never compared at equal data: the engraving program (MuseScore 3.6.2 in OLiMPiC and both Legatos, Verovio in GrandStaff and SMT, abcm2ps in LEGATO). The mensural study (ISMIR 2023) found variety of visual sources worth more than count, which argues for rendering each score with two programs and several fonts. That transfer to modern notation is my inference.
- Not shown in anything I read: learned ageing (diffusion), damage tuned by a real-against-fake classifier, composites of real ink.

### 2B. Real scans that already have a transcription

| Source | Size | How scan and notes are matched | Licence | Caveat |
|---|---|---|---|---|
| OLiMPiC training songs with their IMSLP scans | 1,095 scores, 15,014 transcribed systems. The scans exist on IMSLP and are not cut into systems. Estimate: 7,000 to 10,000 usable real systems | Automatic. The OLiMPiC paper states the referenced IMSLP documents "have an identical score layout as the transcriptions (measures per system, systems per page)". Our page code finds system boxes; a page is accepted only when its systems per page and bars per system equal the transcription | scans public domain per IMSLP file page, to be checked per file; transcriptions CC0 | Basis of the estimate: the OLiMPiC authors kept 200 of 260 scores they tried (77%); our system finder gets the system count right on 62 of 64 Lieder pages (`STATE.md` 11-09); the leak check removes songs shared with the Lieder camera test set (26 songs in the 2026-10-16 calibration decision). Same kind of page as tuning-dev, so a gain there overstates the gain on other archives |
| OSSQ-OMR scanned quartets | 8,509 systems from 93 scores | done by the authors (over 100 hours) | dataset licence not checked | same works as the quartet camera test set; only works the leak check clears |
| MusiCorpus training split | 1,309 hand-annotated pages in total (paper); the training split is about 724 + 60 pages by my notes on the project files, not re-counted | hand transcribed | CC BY-NC-SA, non-commercial | training split allowed for training by `DECISIONS.md` (2026-10-11); the test split stays sealed and the library books holding its pages never train |
| OLiMPiC scanned dev and test | 2,931 systems, 200 scores | hand boxes | CC BY-SA | these are tuning-dev and confirm-dev, never training |

Not a source today: pairing PDMX, CPDL, Mutopia or KernScores encodings with IMSLP scans. Those encodings do not name the edition they follow, so systems and bars do not line up with any scan; SMB did it by hand for 685 pages. No paper I read does it automatically, and I could not establish a size.

### 2C. Scans without labels (we hold 240,378 pages: BSB 72,594; Internet Archive 75,959; MZK 91,520; SLUB 305)

- Encoder pretraining. MuSViT: 9.7M IMSLP pages, Polish SER 25.8 to 11.3 after fine-tuning. Transcoda: about 200,000 pages, two epochs, 65.76 to 60.70. Our 240,378 pages are 2.5% of what MuSViT used; taking its released encoder costs nothing, repeating the pretraining on 240k pages would buy about what Transcoda got.
- Adapting to unlabelled pages of the target collection. ISMIR 2024: 2 to 35 SER points on single mensural staves. A journal paper by Tuggener et al. reports a similar method on real scans; robots.txt refused the fetch, so I did not read it.
- Labels written by a model, then retraining on them. I found no OMR paper that does this at scale. The nearest case is general documents (olmOCR: 260,000 PDF pages labelled by GPT-4o, partly read). Two facts weigh against the teacher panel of PLAN_v2: the public models that would write the labels are 32 to 87 wrong on real scans (section 1), and our bar-length check was refused as a filter for such labels (`DECISIONS.md` 2026-10-16: it rejects 49.5% of correct handwritten answers and accepts about two thirds of rhythm errors on printed lines).

### 2D. Gated, non-commercial or unclear (kept apart from the open list)

- Non-commercial: MusiCorpus (CC BY-NC-SA), SMB (listed as non-commercial in `DECISIONS.md` 2026-10-11; exact licence text not re-checked by me), MUSCIMA++ symbols (CC-BY-NC-SA 4.0), MuSViT (CC BY-NC-SA 4.0 on the project page; the Hugging Face repository shows no licence tag and asks for access), JAZZMUS (CC BY-NC 4.0, gated, per `STATE.md`). `DECISIONS.md` 2026-10-11 already allows non-commercial material and says a model trained on it is released non-commercially.
- Unclear to me: OSSQ-OMR dataset, TrOMR photo set, CPDL ("various" per `COMPETITORS.md`), IMSLP scans (rights are per file).
- On request only: Polish Digital Scores (also one of our test sets), Mozarteum.
- Not usable: LEGATO weights (licence excludes the EU, `DECISIONS.md`); Legato 2 (no weights released).

## 3. The plan

### The recipe, fixed for every step

SMT from scratch, LMX output, one system per image, 256,000 steps, the eight simple image-damage operations of Zeus, 3 seeds per plotted point, scored on tuning-dev with the frozen scorer. A win is decided by the Part G rule of PLAN_v2 (3 against 3 seeds, song-level interval excluding 0, mean gap of at least 0.02, symbol ratio 0.97 to 1.03). One run costs about 6.4 H100-h (measured on issue #35).

Starting point: 8,000 OLiMPiC synthetic lines, 0.2548 (n=3). Marks to pass on tuning-dev: Zeus 0.2494 (n=1) and Qwen2.5-VL-7B 0.2436 (n=3).

Why this recipe and no other. At 8,000 to 15,014 lines the three model families tie within 0.01 (section 1), so the cheapest one carries the data question and the model question is asked once, at step 6. LMX because at 8,000 lines and 40,000 steps it led every other format: 0.3376 (n=5) against 0.3615 (kern then LMX, n=5), 0.3766 (both, n=3) and 0.4464 (kern, n=3). What moved the number so far was data and steps, not format or model: 2,000, 4,000 and 8,000 lines gave 0.5358, 0.4039 and 0.3376 (n=3, 3, 5), and 40,000 against 256,000 steps gave 0.3396 (n=5) against 0.2548 (n=3).

### The one plot

x: number of distinct training lines, log scale, starting at the 8,000-line point. y: OMR-NED on tuning-dev, mean of 3 seeds with the three seeds as dots; lower is better. One curve per kind of line added: rendered only (step 2); rendered plus real matched scans (step 1); plus lines labelled by our own model (step 5). Horizontal lines for Zeus and the 7B model. Every point at the same 256,000 steps, written on the plot. No published OMR paper has this curve (section 1, point 1).

### Steps

**1. Real scanned lines from the 1,095 OLiMPiC training songs.**
- Built: download the IMSLP files those scores reference (CPU, polite rate), find the systems with the existing page code, keep a page only when systems per page and bars per system equal the transcription, drop every song the leak check ties to a test set. Expected 7,000 to 10,000 real lines with LMX labels (estimate, section 2B). Before use, the matcher is run on the 200 dev and test scores, where hand-drawn boxes exist, to count wrong acceptances, and is shown rejecting a page with a planted mismatch.
- Trained: the recipe on 8,000 rendered lines plus all accepted real lines, 3 seeds.
- Decided by: tuning-dev OMR-NED against 0.2548 (n=3), Part G rule.
- Cost: 3 runs x 6.4 = about 19 H100-h (basis: #35). Matching is CPU work.
- Replaces: Part B source 3 (real scans matched to transcriptions) moves from third place to first. It takes the place of the classifier-tuned damage of source 1 and of source 2 (diffusion ageing) as the way to make training images look like scans.

**2. Rendered lines at 32,000, 128,000 and 512,000, made to look like real pages.**
- Built: system lines from every PDMX score that clears the licence filter and the leak check, plus OpenScore and GrandStaff sources. All staves of a system are kept (one to four or more) and sung text stays under the staff. Half rendered with MuseScore 3.6.2, half with Verovio. Lines with fewer notes per system than the sparsest 5% of OLiMPiC training lines are dropped (Legato 2 App. F.2). Each size is the 8,000 OLiMPiC lines plus rendered lines up to the size.
- Trained: the recipe at the three sizes, 3 seeds each.
- Decided by: is 128,000 lower than 8,000 by the Part G rule. If neither 32,000 nor 128,000 wins, rendering stops with what exists and the compute goes to steps 1, 3 and 5. Our PDMX piano result (0.8234 at 8,000 lines, n=3) makes that outcome possible.
- Cost: 9 runs x 6.4 = about 58 H100-h. At 512,000 lines the 256,000 steps read each line at most once. Rendering is CPU work; its duration is not established.
- Replaces: the "repertoire" and "scan-aged share" columns of table #34, and the search for more one-staff symbolic sources.

**3. An encoder that has already seen 9.7M IMSLP pages (MuSViT).**
- Built: the released 85M MuSViT encoder under our SMT decoder. Data: the 8,000 lines plus the real lines of step 1.
- Trained: 3 seeds, same steps.
- Decided by: tuning-dev OMR-NED against the same data with our from-scratch encoder, Part G rule.
- Cost: about 30 H100-h, guessed at 10 per run because this encoder reads 4,096 patches per page-size image; to be replaced by a 1,000-step timing.
- Replaces: encoder pretraining on our own 240,378 scans (Part B source 4), and the start points "SMT pretrained on GrandStaff", "Transcoda 59M" and "copista evidence model retrained" of table #34.
- Needs Ruggero: see "Decisions" below.

**4. Handwriting: synthetic manuscripts plus the MusiCorpus training split.**
- Built: 16,000 handwritten-looking lines made by Smashcima from the sources of step 2 (the amount that worked in Mayer et al.: 16,273), plus system crops of the MusiCorpus training pages.
- Trained: the recipe on the best mix so far plus these lines, 3 seeds.
- Decided by: on tuning-dev only "no harm" (mean not above the comparison mean by more than the larger seed spread, the rule used for the abc lines), because tuning-dev holds no handwriting. Whether handwriting improved can only be read on the MusiCorpus validation split, which `DECISIONS.md` allows for calibration.
- Cost: 3 runs x 6.4 = about 19 H100-h. Rendering is CPU work.
- Replaces: the real-ink glyph composites of Part B source 1.

**5. One round of labels written by our own best model on the 240,378 unlabelled scans.**
- Built: scans cut into systems (estimate 1.0 to 1.4 million lines at 4 to 6 systems per page; not measured). Each line is transcribed twice, from the image and from a damaged copy of it; a line is kept only when the two answers differ by under 0.05 edit distance. The leak checks for model-written labels of `DECISIONS.md` 2026-10-13 apply.
- Trained: the best mix plus 32,000 kept lines, then plus 128,000, 3 seeds each.
- Decided by: tuning-dev OMR-NED against the same mix without them, Part G rule. The share of lines kept is reported. No win at 32,000 means no second size and no second round.
- Cost: 6 runs x 6.4 = 38 H100-h, plus the labelling, guessed at 30 H100-h (I do not know the reading speed of SMT; time 10,000 lines first). About 70 in all.
- Replaces: the teacher panel (LEGATO, rokot-omr-2b, Transcoda, SMT++) of Part B source 4 and the repeated self-training rounds of phase 5.
- This step has the weakest evidence of all (section 2C). It runs after steps 1 to 3 and only with the model they produce.

**6. Model size, asked once, on the best data.**
- Trained: Qwen2.5-VL-7B with LoRA on the best mix of steps 1 to 5, 3 seeds, against the recipe on the same lines.
- Decided by: tuning-dev OMR-NED between the two, Part G rule.
- Cost: about 77 H100-h, guessed as 3 runs at four times the 6.4 H100-h that 2,000 steps took on 8,000 lines.
- Replaces: the start-point comparison at 8,000 lines (rows A1 to A5, due 11-17).

**7. The long run on everything that won, then one look at confirm-dev.**
- Trained: the winning model on the winning mix for 1,024,000 steps, 3 seeds.
- Decided by: tuning-dev OMR-NED against Zeus 0.2494 and the best reproduced competitor, Part G rule; then the single look at confirm-dev the protocol allows.
- Cost: 3 runs x 25.6 = about 77 H100-h if SMT wins step 6; about 150 if the 7B model does (guess).
- Replaces: "winner at full data" of phase 5. Render-reward RL stays parked: nothing I read supports it.

Order: steps 1, 2 and 3 do not depend on each other and can be queued together. Step 4 needs the sources of step 2. Steps 5, 6 and 7 follow in that order.

Cost in all: about 350 H100-h (estimate), of which steps 1 to 4 are about 126. By `STATE.md` about 155 remain under the 320 GPU-h cap of Stage 2 (145 logged plus 19 for #35; not recounted by me).

### What to stop in PLAN_v2, and why

The cold review already cut the 36-run ratio table, format seeds 3 and 4 and the oemer and homr reruns; that is not repeated here. These are recommendations: a ledger row leaves the plan only on Ruggero's word.

1. New searches for symbolic sources (the discovery and re-judge grids). 189,629 lines are built and 91,253 usable, almost all one-staff folk tunes and chorales; mixing them in gave 0.4581 against 0.4425 (n=3 each); the last grid of 59 searches found one real source. Sources already found finish their way through the funnel. Searching resumes only if the step 2 curve still falls at 512,000 lines.
2. Damage tuned by a real-against-fake classifier, real-ink composites and diffusion ageing (Part B sources 1 and 2). No paper I read uses any of them; eight simple operations and real matched scans have measured effects.
3. The teacher panel (Part B source 4). The candidate teachers are 32 to 87 wrong on real scans, LEGATO is closed to us by licence and Legato 2 has no weights. Step 5 replaces it.
4. Encoder pretraining on our own 240,378 scans. MuSViT did it on 40 times more pages and released the result. Step 3 replaces it.
5. The start-point table at 8,000 lines, and retraining the copista evidence model. The families tie at this size, and the copista authors say such models did not transfer from renders. Step 6 replaces it.
6. Further format runs (3 sizes x 4 formats x 3 seeds, due 11-16). The runs already scored put LMX first; the gaps between formats (0.02 to 0.11) are smaller than what data and steps moved (0.20 and 0.085). Fix LMX and close the row with the existing numbers.

### Decisions that sit with Ruggero

1. The compute cap. The seven steps need about 350 H100-h, about 195 more than the Stage 2 cap leaves. Options: raise the cap to about 520; or run steps 1 to 4 inside the cap (126) and decide on 5 to 7 when the plot exists. I recommend the second: the plot will say whether the long runs are worth it.
2. MuSViT (step 3). Using it needs an access request on Hugging Face, and it is CC BY-NC-SA. Its 9.7M pretraining pages very likely include, as images without labels, the IMSLP pages behind tuning-dev and several test sets. Options: use it and say so in `LIMITATIONS.md` and the paper; or skip step 3 and keep every model free of that exposure. I recommend using it and reporting two final models, with and without it, if it wins.
3. The stop list above.

## 4. What I could not establish; read depth per paper

### Not established

- How many OLiMPiC training songs match their IMSLP scan automatically. 7,000 to 10,000 lines is arithmetic from two rates measured on other pages; the real count comes from running the matcher. The rights of each IMSLP file are also unchecked.
- Whether more rendered lines lower error on real scans at all. No paper reports that curve, and our PDMX piano lines alone scored 0.82. Step 2 is the test.
- Whether labels written by a model help in OMR. I found no paper that does it at scale; the support is one study on mensural staves and one on general documents.
- Systems per page in PDMX, the CPU time to render a million lines, the reading speed of SMT on a million lines, and the cost of one run with the MuSViT encoder. Each cost that rests on one of these is marked as a guess in section 3.
- How the MuSViT paper split Polish and Mozarteum pages for fine-tuning (I did not read that part of its supplement), which licence its weights carry on Hugging Face, and which of our evaluation pages are among its 9.7M pretraining pages.
- Parameter counts of SMT, SMT++, Zeus and TrOMR: not reported in the parts I read.
- A measurement on tuning-dev for handwriting (step 4) or for page-level system finding. Tuning-dev is printed single systems, so it cannot judge either. `STATE.md` gives strict recall of the system finder as 0.61, 0.64 and 0.34 on three sets; this plan does not address it.
- The result of the earlier scan-damage on/off runs (stage 1c). I did not look it up; if it already answers whether the simple operations help our recipe, no new run is needed for that.
- Licences of the OSSQ-OMR dataset, the TrOMR photo set and CPDL; the count of OpenScore quartet works the leak check would clear.
- Project numbers come from two versions of the scoring rule in `STATE.md`: the marks (Zeus 0.2494, 7B 0.2436, SMT 0.2548 and 0.3396) are from the 2026-11-10 line, the format and size numbers (0.3376 and the others) from earlier lines. I mixed no two versions inside one comparison, but I recomputed nothing.

### Read depth per paper

| Paper | What I read |
|---|---|
| Mayer et al., manuscripts with synthetic data, arXiv 2606.09479v1 | full text, abstract to conclusions |
| Legato 2, arXiv 2607.05769v1 | Sec. 1 to 5 and App. A.2, C, F in full. Not read: App. A.1, A.3, B, D, E, G, H |
| TrOMR, arXiv 2308.09370 | Sec. 2, Sec. 4.1, Table 3, conclusion. Rest not read |
| OLiMPiC and Zeus, arXiv 2403.13763 | data section, augmentation list, Tables 1 and 3 with their discussion. Rest only through a summary made by another agent |
| MuSViT, arXiv 2606.31811 | Sec. 2, Sec. 3.1, Tables 2, 3, 12, 16, 23, App. A.4, part of App. A.9.2, and the project page. Rest not read |
| LEGATO, arXiv 2506.19065v2 | whole text through a summary made by another agent; I checked each number used here against the text |
| Transcoda, arXiv 2605.10835 | same; Table 3 and the ablation paragraph read directly |
| SMT++, arXiv 2405.12105v4 | same |
| OSSQ-OMR, arXiv 2608.10978 | same |
| SMT, arXiv 2402.07596 | summary by another agent; dataset paragraphs read directly |
| SMB, arXiv 2506.10488 | Table 2 read directly; rest through a summary |
| MusiCorpus, arXiv 2605.18436 | summary by another agent; the baseline paragraph read directly. Paper text only, no data opened |
| Luna-Barahona et al., ISMIR 2024 | abstract, Sec. 4 and 5, Tables 1 and 2, conclusion. Method section skimmed |
| Martinez-Sevilla et al., ISMIR 2023 | abstract, Sec. 5, the lessons list, start of the conclusion |
| PDMX, arXiv 2409.10831 | abstract and the lines around Table II only |
| olmOCR, arXiv 2502.18443 | a few lines only (data size and model) |
| MUSCIMA++, arXiv 1703.04824; DoReMi, arXiv 2107.07786 | keyword search of the text for size and licence only |
| Tuggener et al., "Real World Music Object Recognition" (TISMIR) | not read: robots.txt disallowed the fetch. Known to me only from a search result |
| LA-SMT | not read: behind a publisher login |
| rokot-omr-2b model card, CollabScore, JAZZMUS, the Smashcima paper, Augraphy | not read. For Smashcima only the licence of the repository was checked |

Web fetches went through one fetcher that reads robots.txt first, waits 1.1 s per host and logs every request; the log and the paper texts are in the session scratch directory, not in the repo.
