# State of the art on the piano OMR benchmarks, next to hero1.mix50 (2026-12-01)

Question (Ruggero): other than Legato, which models are state of the art on the benchmarks we use and on the public piano benchmarks, and are we "crazy" or do we have a very small model that is the best on piano? Legato is covered in docs/reviews/legato_compare_1201.md and is only referenced here. No GPU used. Sources read 2026-12-01 (UTC). Lower is better for every metric below.

Our model: hero1.mix50 step 96k, 94M parameters, one system (line) in, LMX out. Our numbers are DEVELOPMENT lines scored by the frozen scorer eval/harness.py (fingerprint 47ede4e5f495926e), selected on those lines, from a model whose encoder (MuSViT) was pretrained on 9.7M IMSLP pages (LIMITATIONS.md L-2026-11-30-musvit-contamination). OMR-NED is an edit distance on musicdiff symbols divided by the symbols of both scores; SER is a token edit distance divided by the truth length; TEDn is a tree edit distance on MusicXML. They are three different quantities. I convert none of them.

Read depth: "full" = text of the paper read and the table rows copied; "card" = model card or README; "csv" = raw data file. Cecilia (2611.27465) was read through its body text, its Table 1 cells came out of the HTML empty, so its per-set numbers are the ones its text quotes.

## 0. What is new since our earlier landscape files (docs/eval_landscape.md, 2026-10-10)

- IMSLP Piano leaderboard now has 55 rows (was 45). Two undocumented entries by one submitter beat copista: Tanin 0.1232 and Tanin_V1 0.1271 (no weights, no paper, no card found; I searched the web and Hugging Face).
- A model called NSOMR-AR8 (Arpeggiate) sits at 0.1991 and claims 0.089 on 144 held-out Lieder pages; project page only, no weights, no code.
- Three fine-tunes of homr by Evanguo12 reach 0.2494 to 0.2561 (homr itself is 0.9050 on the board).
- Cecilia-OMR (arXiv 2611.27465, 2026-11-20, about 2B parameters) beats Legato 2 on OpenScore Lieder and Quartets.
- U-MusT (arXiv 2505.12863, May 2025) reports SER 13.67 on OLiMPiC scanned test, the best published figure I found there, and a public aggregator page lists it as top.
- MuSViT paper (arXiv 2606.31811) gives full-page SER for Mozarteum and Polish.
- No leaderboard for SMB, GrandStaff, MusiCorpus or PDMX exists. The only live public tables are the IMSLP Piano Space and a SOTA2 (ex WizWand) aggregator page for OLiMPiC synthetic and scanned.

## 1. OLiMPiC scanned (the set our tuning lines come from)

Official test split: 1,493 systems (Mayer et al.). Our tuning lines: 1,396 systems from the same corpus, a different subset (docs/OPPONENTS_AND_FORMATS.md: OLiMPiC scanned 2,472 = 1,396 + 1,076 after our filtering), so no number of ours is on the official test split.

| System | Source (read depth) | Size | Metric | Split / level | Number | Year | Like-for-like with ours? |
|---|---|---|---|---|---|---|---|
| U-MusT, OMR + MIDI-to-audio multitask | arXiv 2505.12863 Table VII (full); SOTA2 page https://www.wizwand.com/sota/optical-music-recognition-on-olimpic-scanned-test (read as a list) | 12 + 12 layers, d=1024, ff 4096: about 0.35B by my arithmetic, not stated; weights on HF malerlab/u-must, non-commercial, manual access | SER on LMX tokens | OLiMPiC scanned test, system level | 13.67 | 2025 | No. SER, official test split, trained on OLiMPiC + GrandStaff + 433,920 YouTube score-audio pairs (YTSV). |
| U-MusT, + image-to-audio | same | same | SER | same | 15.45 | 2025 | No, same reasons. |
| U-MusT, OMR only | same | same | SER | same | 24.58 | 2025 | No. |
| Zeus reproduction by the U-MusT authors (OLiMPiC + GrandStaff) | same table | small | SER | same | 14.45 | 2025 | No. |
| Zeus (Mayer et al., ICDAR 2024), with augmentation | arXiv 2403.13763 Table 3 (full) | CNN + 2-layer BiLSTM, hidden 192; release archive 27 MB, so roughly 7M parameters if float32 (my arithmetic) | SER / TEDn full | OLiMPiC scanned test, system | 17.72 / 18.40 | 2024 | No for the paper's numbers. Yes for the released weights run through our scorer (next row). |
| Zeus, no augmentation | same | same | SER / TEDn full | same | 59.90 / 44.41 | 2024 | No. |
| Zeus released weights, our run | docs/reviews/legato_compare_1201.md section 4 | about 7M | OMR-NED, scorer 47ede4e5 | our 1,396 tuning lines | 0.2494 (lenient file), 0.2503 strict under an older hash | 2026 | Yes (same lines, same scorer, one run). |
| homr 0.7.1, our run | docs/reviews/hackathon_compare_1126.md | not stated in the README | OMR-NED | our 1,396 lines | 0.2016, 1 run, ci95 0.182 to 0.221 | 2026 | Yes. Probably trained on our test songs. |
| copista-28m 1.3.4, our run | same | 30.7M total (card) | OMR-NED | our 1,396 lines | 0.2841, 1 run | 2026 | Yes. Its training data (PDMX) overlaps the same source corpus. |
| Transcoda 59M, our run | docs/reviews/opp_scores_1130.md | 59M | OMR-NED | our 1,396 lines | 0.4991, built for pages | 2026 | Yes, but a page model fed single lines. |
| Audiveris 5.9.0, our run | same | not neural | OMR-NED | our 1,396 lines | 0.7315 (307 crashes counted 1.0) | 2026 | Yes. |
| **Ours**, hero1.mix50 96k greedy | README section 4, hackathon_compare_1126.md | 94M | OMR-NED | our 1,396 lines | 0.1566 / 0.1390 / 0.1618, mean 0.1525, 3 starts; beam 8 + bar-sum rerank mean 0.1316; weight-averaged 96k-256k 0.1255 | 2026 | Yes against the four our-run rows above; No against every paper row. |

Nobody else reports OMR-NED on OLiMPiC. Legato, Cecilia, SMT++ and Transcoda papers do not use it. SER-to-OMR-NED conversion is impossible: SMB paper Table 2 shows SER 31.4 against OMR-NED 57.4 for the same model, and the ratio changes with the music.

Only suggestive: Zeus is the one model with a number in both worlds. U-MusT's best SER is 23% below Zeus' paper figure (13.67 against 17.72) and 5% below its own Zeus reproduction (14.45). Ours is 39% below Zeus in OMR-NED on our lines (0.1525 against 0.2494), 47% with rerank. Ratios to a shared anchor on different sets and metrics are not a comparison; they only say we are not obviously behind.

## 2. SMB, the Sheet Music Benchmark (PRAIG, ISMIR 2025)

| System | Source (read depth) | Size | Metric | Split / level | Number | Year | Like-for-like? |
|---|---|---|---|---|---|---|---|
| SMT trained from scratch on SMB | arXiv 2506.10488 Table 2 (full) | not stated in the text I read | OMR-NED / SER | 5-fold cross validation, region level, pianoform **kern | 57.4 / 31.4 (ekern 77.2 / 55.1) | 2025 | No. Region level, in-domain training on SMB, k-fold. |
| copista-28m, our run | hackathon_compare_1126.md | 30.7M | OMR-NED | SMB dev2, 909 systems | 0.1518, 1 run, ci95 0.132 to 0.170 | 2026 | Yes. |
| homr 0.7.1, our run | same | n/a | OMR-NED | SMB dev2 | 0.2668, 1 run, unaudited | 2026 | Yes. |
| **Ours** hero1.mix50 96k | same | 94M | OMR-NED | SMB dev2, 909 systems | 0.1173 / 0.1070 / 0.1237, mean 0.1160, 3 starts; rerank 0.1073 (1 start) | 2026 | Yes against the two our-run rows; No against the paper. |

No SMB leaderboard and no second paper with SMB numbers found (web search 2026-12-01; the ISMIR poster and project page grfia.dlsi.ua.es/smb carry only the paper's table). SMB dev2 is not called leak-free (exclusion files predate the 2026-11-30 rebuild).

## 3. GrandStaff, Camera-GrandStaff, FP-GrandStaff (clean or lightly distorted synthetic piano)

| System | Source (read depth) | Size | Metric | Set | Number | Year | Like-for-like? |
|---|---|---|---|---|---|---|---|
| SMT NeXt | arXiv 2402.07596 Table 1 (full) | 8-layer d256 decoder + ConvNeXt, HF checkpoint 43.7 MB, about 11M parameters (my arithmetic) | SER / LER | GrandStaff ideal; Camera-GrandStaff | 5.1 / 13.1; 6.2 / 13.5 | 2024 | No cell for us. |
| Zeus | arXiv 2403.13763 Tables 2 and 3 (full) | about 7M | SER | GrandStaff / Camera-GrandStaff | 2.77 / 3.03 in Table 2; 1.78 / 1.99 on LMX in Table 3 (I did not reconcile the two tables) | 2024 | No cell for us. |
| SMT++ | arXiv 2405.12105 Table 2 (full) | about 11M | SER (bekern) | FP-GrandStaff, full page | 6.9 (kern 9.7) | 2025 (IJCV Jan 2026) | No cell for us. |
| Ours | none | 94M | | | not scored | | No. We train on drawn GrandStaff lines but have no GrandStaff score. |

Mayer et al. 2606.09479 (Jun 2026) call Zeus, together with a fine-tuned PaliGemma 2, the reported state of the art on GrandStaff. These sets are clean renders; the gap between them (SER about 2 to 7) and the scanned sets is the real difficulty.

## 4. Polish scores (real scans, 102 / 112 / 117 pages depending on the source)

| System | Source (read depth) | Size | Metric | Split / level | Number | Year | Like-for-like? |
|---|---|---|---|---|---|---|---|
| MuSViT + decoder, fine-tuned (LoRA) | arXiv 2606.31811 Table 16 (full) | encoder 85M + decoder about 16M | SER | 117 pages, full page, protocol of SMT++ (5-fold presumably, not verified) | 11.3 (Mozarteum 10.5); MuSViT-Light 12.4 | 2026 | No (SER, in-domain folds). |
| SMT++ fine-tuned | arXiv 2405.12105 Table 6 (full) | about 11M | SER | 117 pages, 5-fold, full page | 25.8 (Mozarteum 14.1) | 2025 | No. |
| Oemer / Audiveris | same table | | SER | same | 75.2 / 94.9 | 2025 | No. |
| Transcoda 59M | arXiv 2605.10835 Fig. 1 and Table 3(b), via docs/eval_landscape.md 4.3 | 59M | OMR-NED | 102 pages | 63.97 (beam); SMT++ 80.16, Legato 86.73 | 2026 | No (their pages, their scorer commit unknown). |
| copista-28m, card | https://huggingface.co/kobimusic/copista-28m (card) | 30.7M | OMR-NED, "error rate" | 112 pages, ground truth with notes only | 34.4 % (28.2 % on notes and rests only); homr 48.3, Transcoda 55.1, Audiveris 62.6 | 2026 | No. Run by its author. |
| copista-28m, our run | own_vs_competitors.md | 30.7M | OMR-NED | 112 pages | 0.5599; Transcoda 0.5240 | 2026 | The card and our run disagree by 0.22 for the same model and set. I could not explain it from the files (the card names a notes-only ground truth; our ground truth may differ). Do not quote either without the audit. |
| Ours | | 94M | | | sealed, no number | | No cell. |

## 5. OpenScore Lieder and String Quartets, camera scans (Legato's sets)

| System | Source (read depth) | Size | Metric | Split / level | Number | Year | Like-for-like? |
|---|---|---|---|---|---|---|---|
| Cecilia-OMR (SFT + GRPO, candidate selection) | arXiv 2611.27465 text (partly read) | about 2B | OMR-NED | Camera Lieder 64 pages; Camera Quartets 252; Rendered Lieder 64 | 0.2270; 0.2307; 0.1839; four-condition macro 0.2232 (Legato 2: 0.2998) | 2026 | Partly. Same pages as Legato. It is trained on the remaining OpenScore works, split by work, so it is in-domain; Legato 2 is not. |
| Legato 2 | arXiv 2607.05769 (via legato_compare_1201.md) | 836M frozen encoder + 113.7M decoder | OMR-NED | same | 0.436 / 0.316 / 0.276 | 2026 | Reference only, weights gated. |
| Legato | arXiv 2506.19065 | 836M frozen + 107M trained = 0.94B on the leaderboard | OMR-NED | same | 0.449 / 0.582 | 2025 | Reference. |
| copista-28m, card, run by its author | card | 30.7M | OMR-NED | Lieder scans 55 pages (9 removed); Quartets scans 252 | 17.7 %; 8.7 % | 2026 | Partly. Different page set for Lieder; trained on PDMX which holds 45 of 64 Lieder works. |
| copista-28m, our run | legato_compare_1201.md | 30.7M | OMR-NED | 64 test pages; 252 test pages | 0.1844; 0.0900 (older hash, quartets number unaudited) | 2026 | Partly. |
| NSOMR-AR8 | https://huggingface.co/Arpeggiate/next-step-omr (card) | not stated | OMR-NED | own 144 held-out Lieder pages | 0.089 (copista-28m 0.167 on the same pages) | 2026 | No. Self-reported, own pages, nothing released. |
| **Ours**, homr cutter + hero1 | own_vs_competitors.md | 94M | OMR-NED | Lieder camera dev, 24 pages; Quartets camera dev, 82 pages | 0.1117 (ci95 0.074 to 0.134, 1 start); 0.8652 (four parts do not fit our format) | 2026 | Partly. Our 24 pages are a development half and about 12% easier than the other 40 (legato_compare_1201.md). OLiMPiC itself is made from OpenScore Lieder, so our training lines are in-domain for these pages; the song firewall (data/firewall) is the safeguard and I did not audit it. |

## 6. IMSLP Piano Scores leaderboard (32 pages, private ground truth, OMR-NED, whole page)

Raw file read 2026-12-01: https://huggingface.co/datasets/guang-yang/IMSLP-Piano-Scores-leaderboard-results (results.csv, 55 rows, last modified 2026-11-29T00:34Z). Best entry per name, with every row above the first open-weight Legato-class rows shown.

| Rank | Model | OMR-NED | Submitter | Size (self-reported) | Weights public |
|---|---|---|---|---|---|
| 1 | Tanin | 0.1232 | MrCanopus | unknown | no, no card found |
| 2 | Tanin_V1 | 0.1271 | MrCanopus | unknown | no |
| 3 | copista-28m-1.3.4 | 0.1643 | hidude562 | 0.028 B (detector only; 30.7M in all per card) | yes, Apache-2.0 |
| 4 | NSOMR-AR8-A2-SB | 0.1991 | Arpeggiate | unknown | no |
| 5 | copista-2m-1.3.4 | 0.2200 | hidude562 | 0.00194 B (detector; 4.0M in all) | yes |
| 7 | k92-homr-ft | 0.2494 | Evanguo12 | unknown | no |
| 11 | NSOMR-AR8-A | 0.2820 | Arpeggiate | unknown | no |
| 13 | singkumodel l3 | 0.3452 | hms-0331 | 8 B | no |
| 24 | rokot-omr-2b | 0.4409 (9 submissions, 0.4409 to 0.7611) | nticaric | 2 B | yes, CC BY-NC |
| 25 | Legato | 0.4419 | guangyangmusic | 0.94 B | yes, gated |
| 31 | Transcoda | 0.5008 | hms-0331 | 59M | third-party submission |
| 44 | homr | 0.9050 | vanshc | n/a | n/a |
| 46-47 | Gemini-2.5-Pro / GPT-5 | 0.9401 / 0.9436 | guangyangmusic | n/a | n/a |
| | Legato 2 (paper only, not on the board) | 0.342 | paper 2607.05769 | 0.95 B | gated |
| | Ours | not submitted | | 94M | |

Caveats: each score is one run on 32 pages with no interval; most top entries are repeated queries of the same test set (monotone improvement across submissions); the two best are unverifiable. The board's homr 0.9050 does not match the 0.2016 we get for homr on our lines, so the board entry is probably a page-level or setup failure, not a measure of homr's reading; I did not test it.

## 7. MusiCorpus, handwritten and historical (CC BY-NC-SA)

| System | Source (read depth) | Size | Metric | Split / level | Number | Year | Like-for-like? |
|---|---|---|---|---|---|---|---|
| HTR-VT line baseline | arXiv 2605.18436 section 5.2 (full) | ViT, 4 layers, d768 | SER | monophonic single-staff test, 2,399 of 2,664 samples | 27.14 | 2026 | No (SER, one staff, monophonic). |
| Object detection baseline | same | | mAP@50 | OmniOMR and Dolores | in paper, not an OMR-NED | 2026 | No. |
| Zeus fine-tuned on 159 Moravian piano manuscript systems | arXiv 2606.09479 (read, results text) | about 7M | SER | 50 test systems | 33.2 | 2026 | No (different set, tiny test). |
| copista-28m, our run | own_vs_competitors.md | 30.7M | OMR-NED | 309 test pages | 0.8679 | 2026 | No (test half, older hash). |
| **Ours** | same | 94M | OMR-NED | val 198 pages | 0.7936 (page level, handwritten, not our target) | 2026 | No. |

No paper reports OMR-NED on MusiCorpus pages. Nothing here says anything about piano print.

## 8. PDMX-synthetic pages (Legato's training distribution)

Legato 2 paper Table 1, 411 PDMX-Synth test pages, OMR-NED: Audiveris 0.563, Gemini 3.1 Pro 0.903, Legato 1 0.286, Legato 2 0.235 (via docs/eval_landscape.md 4.2). copista trains on PDMX (28,000 scores for its evidence model). We have no number on these pages. Not like-for-like with anything of ours.

## 9. Other systems checked

- **homr** (github.com/liebharc/homr, last push 2026-11-29): README names no accuracy or parameter count; it is segmentation plus a TrOMR-style transformer per staff, output pitch and rhythm, no dynamics. Our run is the only number on our sets.
- **Audiveris**: classical, no model size. Numbers: 0.7315 on our lines, 0.563 on PDMX-Synth, 0.715 on IMSLP Piano (Legato 2 paper).
- **rokot-omr-2b**: 2B, one system per call, its page pipeline is not released; 0.4409 on the IMSLP board.
- **Transcoda 59M**: weights CC BY 4.0; 0.4991 on our lines, 63.97 on Polish (paper), 0.5008 on the IMSLP board.
- **OmniScore-Bench** (arXiv 2611.17870), **Starry/BeadSolver** (2604.20522), **A bottleneck-residual CRNN** (2604.16446): not comparable. The first is a benchmark for vision-language models of which I read only the front matter; the second solves voice and tick structure after symbol detection, with no image-to-score number; the third reports PrIMuS/Camera-PrIMuS monophonic SER.
- Not read: LA-SMT (IJMIR 2025), M2-OMR (Springer chapter), Cecilia Table 1 cells, the supplementary material of MuSViT and Cecilia.

## 10. Size

| System | Parameters | Note |
|---|---|---|
| Zeus (OLiMPiC) | about 7M | 27 MB archive; my arithmetic, not stated |
| copista-2m | 4.0M | 1.94M detector + 2.03M evidence; detector plus hand-made front end plus evidence model, not end to end |
| SMT / SMT++ | about 11M | HF checkpoint 43.7 MB; my arithmetic |
| copista-28m | 30.7M | 28.7M detector + 2.03M evidence (card). The brief said 28M; that is the detector alone |
| Transcoda | 59M | HF safetensors 235 MB |
| **Ours** | **94M** | 85M MuSViT encoder + 8-layer d256 decoder |
| MuSViT page reader | about 101M | 85M encoder + 16M decoder (paper Table 13); Light about 33M |
| Legato 1 | 0.94B on the board | 836M frozen vision encoder taken from Llama-3.2-11B-Vision plus 101M decoder and 5.9M projector; the 11B figure is the whole Llama model, not what Legato uses |
| Legato 2 | about 0.95B | same encoder + 113.7M decoder + a 26M YOLO detector |
| U-MusT | about 0.35B | 12 + 12 layers, d1024 (my arithmetic), plus separate RQ-VAE tokenizer |
| rokot-omr-2b, Cecilia-OMR | 2B | |
| Gemini, GPT | not disclosed | |

Among systems with an image-to-score number on piano, we are the smallest end-to-end model with a page-capable chain except copista, Zeus and SMT++ (all smaller, all weaker on our lines in our scorer where we ran them). We are 10 times smaller than Legato and 20 times smaller than Cecilia.

## 11. Plain answer

On the lines and the scorer we control, we are ahead of every open-weight system we could run: OLiMPiC scanned tuning lines 0.1525 (three starts) against homr 0.2016, Zeus 0.2494 and copista-28m 0.2841, and SMB dev2 0.1160 against copista 0.1518 and homr 0.2668, at 94M parameters. That is the only like-for-like evidence, and it carries three caveats: these are development lines we selected on, the encoder saw IMSLP pages and the scanned lines are IMSLP scans, and homr and copista may have trained on overlapping music. No published table contains us, and the one published piano number we can place (U-MusT, SER 13.67 on the official OLiMPiC scanned test, about 0.35B parameters) is in a metric we do not compute, on a split we have not run, so "best on OLiMPiC" is not claimed. Where we are not best, or unknown: the public IMSLP Piano leaderboard, where an undocumented entry holds 0.1232 and copista-28m (open weights) 0.1643, and we have no entry; Lieder camera pages, where Cecilia-OMR (2B) reports 0.2270 on all 64 against our 0.1117 on 24 easier pages, which says nothing yet; Quartets, where our format cannot represent four parts; Polish and MusiCorpus, which are sealed or have no shared metric. Two evaluations settle it. First, one submission of our page chain on the IMSLP 32 pages: it scores 0.1232-class or 0.1643-class systems on a shared metric and a shared test set, at the cost of one look at that set and with the IMSLP-exposure caveat (the board pages are IMSLP scans). Second, our model scored with SER on LMX tokens on the official 1,493-system OLiMPiC scanned test, to set beside 13.67 and 17.72; this needs the converter to emit SER (the harness has OMR-NED only, TEDn is a TODO) and a decision on opening that split. Running U-MusT through our scorer would need its non-commercial weights approved. Until then the honest wording is "best of the open systems we ran, on our development lines".

VERDICT: Some truth: we are the best of the open systems we could run on our OLiMPiC and SMB development lines at 94M parameters, but no published or leaderboard table yet puts us ahead on a shared metric, and one IMSLP leaderboard submission plus an OLiMPiC SER run would settle it.
