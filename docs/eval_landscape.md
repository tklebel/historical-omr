# Evaluation landscape for historical-omr (read 2026-10-10)

Scope: facts for PLAN_v2 Part A G9 and Part C. Metadata only; nothing was downloaded (no datasets, no weights).
Every number carries the URL it came from and the table or section. "Read depth" is stated per paper.
Scores are percentages, lower is better, unless stated. None of the quoted scores here carries a seed count or CI;
papers report single runs unless noted. I did not run any scorer or model.

## 0. Corrections to the brief

- OMR-NED is NOT defined by Mayer et al. It is defined in the Sheet Music Benchmark paper by Martinez-Sevilla, Cerveto-Serrano, Luna, Chapman, Sapp, Rizo, Calvo-Zaragoza (arXiv 2506.10488, Sec. 3, Eq. 1). Mayer, Straka, Hajic, Pecina (arXiv 2403.13763) define TEDn and the OLiMPiC corpus and the Zeus model.
- The IMSLP Piano 32-page set: images are public-but-gated, ground truth is PRIVATE (see 2.1). The LEGATO paper says the pages are "included in the codebase"; the code repo contains only failure masks.
- The Polish set is 102, 112 or 117 pages depending on who you ask (see 2.7).
- Only ONE leaderboard exists (IMSLP Piano, 32 pages). There is no per-dataset SOTA leaderboard (Section 4).

## 1. Scorer: efficient-musicdiff and OMR-NED

| Item | Fact | Source |
|---|---|---|
| Leaderboard that pins it | HF Space `guangyangmusic/IMSLP-Piano-Scores-leaderboard` (title "IMSLP Piano Scores Leaderboard"), last modified 2026-01-18 | https://huggingface.co/api/spaces/guangyangmusic/IMSLP-Piano-Scores-leaderboard |
| Pinned commit | `646bef943f58aba093d467900908a3a455e1beed` of https://github.com/guang-yng/efficient-musicdiff | https://huggingface.co/spaces/guangyangmusic/IMSLP-Piano-Scores-leaderboard/raw/main/requirements.txt (last line) |
| Commit message / date | "Merge pull request #1 from guang-yng/develop", 2026-01-08 ("Merge updates from musicdiff") | https://api.github.com/repos/guang-yng/efficient-musicdiff/commits/646bef943f58aba093d467900908a3a455e1beed |
| Install command | `pip install git+https://github.com/guang-yng/efficient-musicdiff.git@646bef943f58aba093d467900908a3a455e1beed` (use `uv pip install` here). Deps music21>=9.9.1, converter21>=4.0 (setup.py, musicdiff version 5.1) | requirements.txt above; https://raw.githubusercontent.com/guang-yng/efficient-musicdiff/646bef943f58aba093d467900908a3a455e1beed/setup.py |
| Upstream | Greg Chapman's musicdiff https://github.com/gregchapman-dev/musicdiff; leaderboard text says efficient fork is "a modified version of musicdiff at commit `fbfe94aee529631e289b882cb9e3dd2316904ee4`" (that commit: "Update expected test results...", 2025-12-31) | https://huggingface.co/spaces/guangyangmusic/IMSLP-Piano-Scores-leaderboard/raw/main/src/about.py ; https://api.github.com/repos/gregchapman-dev/musicdiff/commits/fbfe94aee529631e289b882cb9e3dd2316904ee4 |
| Licence | musicdiff README says MIT; GitHub API shows NOASSERTION for both repos | README at the pinned commit; https://api.github.com/repos/guang-yng/efficient-musicdiff |
| Command the leaderboard runs | `python -m musicdiff --ml_training_evaluation --ground_truth_folder gt --predicted_folder pred --output_folder out`; files `0.xml, 1.xml, ...` (index order); reads `df.iloc[-2].iloc[-1]` of the output csv | https://huggingface.co/spaces/guangyangmusic/IMSLP-Piano-Scores-leaderboard/raw/main/app.py (`run_musicdiff_eval`) |
| Input formats | Any file whose suffix music21/converter21 can parse (MusicXML, MEI, Humdrum kern, ...). Leaderboard submission = JSON list of raw MusicXML strings, count must equal the test count (32). | README at pinned commit; app.py lines 137-150 |
| Formula | OMR-NED = OMR-ED / (n_symbols_pred + n_symbols_gt). OMR-ED = insertions + deletions of visual-notation symbols (a substitution costs 2). Both-empty gives 0.0. | `Visualization.get_omr_ned` in visualization.py at the pinned commit (line ~3167); paper Eq. 1 https://arxiv.org/html/2506.10488 |
| Batch score | MICRO average: total ED over the whole folder divided by total (pred+gt) symbols. Not a mean of per-page scores. | `diff_ml_training` / `get_output_csv_trailer` in the same commit |
| Unparseable prediction | If the prediction file has an accepted suffix but fails to parse, it becomes an empty score, so ED = n_gt and NED for that page = 1.0 | `_diff_omr_ned_metrics` in musicdiff/__init__.py at the pinned commit (comment: "omr_ned will be 1.0") |
| Silent skips (G9 relevance) | A page is DROPPED from the denominator, with only a stderr line, if (a) the prediction file extension is unsupported, (b) the same-named prediction file is missing, or (c) the ground truth has 0 parts. The leaderboard guards only the count of submitted items, not scored items. G9's "scored count == manifest count" check must be implemented outside musicdiff. | `diff_ml_training` and `_diff_omr_ned_metrics`, same commit |
| Not run | I read the source; I did not execute it. Nothing in this section is proven by a failing test. | |

Definition paper (read: full HTML text of Sections 2-5, tables 1-3): https://arxiv.org/html/2506.10488. The SMB paper says it modified MusicDiff so it "can compare non-parseable predicted **kern scores" (Sec. 3). Original diff algorithm: Foscarin, Jacquemard, Fournier-S'niehotta 2019, "A diff procedure for music score files" (cited in the musicdiff README).

## 2. Eval sets (Part C)

"Gated" = needs a click-through that shares contact info or needs manual approval. I did not accept any terms.

### 2.1 Summary table

| Set | Route | Size (as stated by API / host) | Gated | Ground truth | Papers with numbers |
|---|---|---|---|---|---|
| IMSLP Piano Scores, 32 pages | HF dataset `guangyangmusic/IMSLP-Piano-Scores` (images + index only). GT lives in private `guangyangmusic/IMSLP-Piano-Scores-private`; only the leaderboard can score it. | 25,208,869 B parquet (`data/train-00000-of-00001.parquet`), 32 rows | auto-gated, CC-BY-4.0 | MusicXML, private. Not obtainable. | LEGATO T1 row 5; Legato 2 T1; leaderboard |
| OpenScore Lieder camera 64 (also rendered 64) | HF `guangyangmusic/OpenScore-Lieder` | 36,556,934 B parquet, 64 rows; columns `image_imslp`, `image_mscore`, `musicxml`, `filename` | auto-gated, CC-BY-4.0 | MusicXML | LEGATO T1 rows 3-4; Legato 2 T1 |
| OpenScore String Quartets camera 252 (also rendered 252) | HF `guangyangmusic/OpenScore-StringQuartets` | 245,568,520 B parquet, 252 rows | auto-gated, CC-BY-4.0 | MusicXML | LEGATO T1 rows 1-2; Legato 2 T1; LEGATO T2 uses a separate 256-page violin-part set |
| Polish scores | (a) HF `PRAIG/polish-scores`; (b) HF `btrkeks/polish-scores` (Transcoda's cleaned copy) | (a) 112,897,754 B download; splits 83 train / 10 val / 24 test = 117 pages. (b) 157,042,959 B parquet; README says 112 pages, Transcoda paper says 102 | (a) API says gated=False but README carries a "non-commercial only" form; (b) not gated, licence "other / see-praig-upstream", "evaluation only, do not train" | (a) transcription string (ekern); (b) `**kern` and MusicXML | SMT++ T6 (SER); Transcoda Fig 1 (OMR-NED) |
| OLiMPiC scanned (test = 1,493 systems) | LINDAT handle http://hdl.handle.net/11234/1-5419 (CC BY-SA 4.0): `olimpic-1.0-scanned.2024-02-12.tar.gz` 225,607,163 B; synthetic tarball 1,156,534,823 B. Also GitHub releases of https://github.com/ufal/olimpic-icdar24 | HF mirror `jhlusko/olimpic_scanned` = 1000+1000+931 = 2,931 rows in "batch_0..2" | not gated | LMX + MusicXML | Mayer T3 (SER, TEDn) |
| OSSQ-OMR | https://github.com/MALerLab/string-quartet-omr-benchmark (umbrella). Bulk data: README says Zenodo and HF "not yet published" (README pushed 2026-07-31). Source MuseScore history in https://github.com/MALerLab/ossq-omr (CC0, 188,763 KB repo) | paper: 116 quartets, 24,544 system images, 98,172 staff images | n/a | LMXE, kern, ABC (and MusicXML sources) | OSSQ-OMR paper T4-T5 | Note: HF dataset jhlusko/ossq-omr-data (2026-09-10, not gated, license:other) is a third party's repackaged staff-crop copy (34,510 train and 3,911 valid rows), NOT the OSSQ-OMR benchmark split (2026-11-18, source supervisor/reviews/omr-sota-recheck-20261111.md line 17).
| MusiCorpus test 319 | LINDAT handle http://hdl.handle.net/20.500.12800/1-6147 , `musicorpus_v1.0.zip` | 15,096,020,798 B (15.1 GB); 1,309 pages; test = 299 Dolores + 20 OmniOMR = 319 pages, 2,269 systems | not gated; CC BY-NC-SA 4.0 | MusicXML (page and system), COCO json, MuNG | none with OMR-NED (see 2.8) |
| Sheet Music Benchmark (SMB) 685 pages | HF `PRAIG/SMB` | test parquet 366,854,135 B; 690 files, sum 748,370,648 B | MANUAL approval, CC-BY-NC-4.0 | raw / kern / ekern per region, plus page-level | SMB paper T2 (one model) |
| Capitan | no packaged route found. Described at https://grfia.dlsi.ua.es/polifonia/ismir2023.html (100 pages) | 100 pages (ISMIR 2023) or 123 pages (ISMIR 2022 T1) | unknown | Humdrum/diplomatic, per papers | ISMIR 2022 T2 (SER) |
| SEILS (Il Lauro Secco) | GT paper only on Zenodo 3527868 (PDF, 495,699 B); images/GT not found as a package | 150-151 pages | unknown | mensural encodings | ISMIR 2022 T2 (SER) |
| Guatemala | Zenodo 18644827 "Guatemala Cathedral Polyphonic Choirbook 1: Symbolic Corpus": 100+ MusicXML modern-notation scores, 21,028,443 B total, CC-BY-4.0. This is the SYMBOLIC corpus; the page images were not found in it. | ISMIR 2023: 383 pages, 3,263 staves | not gated | MusicXML (symbolic) | ISMIR 2023 (SER, figures only in the text I could read) |
| Mottecta | BNE digitised book (Mottecta, Guerrero/Vincenti); no packaged route found | 297 printed pages, 1,845 staves | unknown | per ISMIR 2023 | ISMIR 2023 |

URLs behind the table:
- IMSLP: https://huggingface.co/api/datasets/guangyangmusic/IMSLP-Piano-Scores?blobs=true ; private GT named in https://huggingface.co/spaces/guangyangmusic/IMSLP-Piano-Scores-leaderboard/raw/main/app.py (`load_dataset("guangyangmusic/IMSLP-Piano-Scores-private")`; my unauthenticated request returned HTTP 401). Leaderboard allows 5 submissions per user per day (`DAILY_SUBMISSION_LIMIT = 5` in src/envs.py).
- Lieder / Quartets: https://huggingface.co/api/datasets/guangyangmusic/OpenScore-Lieder?blobs=true ; https://huggingface.co/api/datasets/guangyangmusic/OpenScore-StringQuartets?blobs=true. READMEs are blocked for unauthenticated reads, so the camera/rendered column mapping (`image_imslp` camera/scan, `image_mscore` rendered) is my inference from column names plus LEGATO Sec. datasets, not stated by the host.
- Polish: https://huggingface.co/api/datasets/PRAIG/polish-scores?blobs=true ; https://huggingface.co/datasets/btrkeks/polish-scores/raw/main/README.md ; https://github.com/btrkeks/transcoda/blob/main/README.md ("Polish = 102 historical scanned scores"). Zenodo 7118990 (46,733,085 B, CC-BY-4.0) holds the humdrum source scores of the Polish Music Heritage project, not the PRAIG page pairs.
- OLiMPiC: LINDAT file sizes from https://lindat.mff.cuni.cz/repository/server/api/core/items/76f2b6f2-55c3-4541-9ac5-4d56c7eb6391/bundles ; HF mirror https://huggingface.co/api/datasets/jhlusko/olimpic_scanned?blobs=true ; test size 1,493 from Mayer T1 (https://arxiv.org/html/2403.13763; the HTML table was garbled, the page notes split counts partly inferred). The HF mirror is 2,931 rows = 1,438 dev + 1,493 test, so it is NOT test-only; split must be recovered from LINDAT.
- MusiCorpus: https://arxiv.org/html/2605.18436 (Table "split sizes"; Table 1) and https://lindat.mff.cuni.cz/repository/server/api/core/items/7483c0a9-4184-4b1e-9834-1b8fb7cdd465/bundles
- SMB: https://huggingface.co/api/datasets/PRAIG/SMB?blobs=true ; https://arxiv.org/html/2506.10488 (685 pages, 4,039 regions, Table 1).
- OSSQ: https://github.com/MALerLab/string-quartet-omr-benchmark README lines "Zenodo ... (not yet published)"; paper https://arxiv.org/html/2608.10978 Tables 2-3.
- Mensural: https://grfia.dlsi.ua.es/polifonia/ismir2023.html ; ISMIR 2023 paper https://archives.ismir.net/ismir2023/paper/000037.pdf ("On the Performance of Optical Music Recognition in the Absence of Specific Training Data", Martinez-Sevilla, Rosello, Rizo, Calvo-Zaragoza); ISMIR 2022 paper https://archives.ismir.net/ismir2022/paper/000026.pdf ("End-to-End Full-Page OMR for Mensural Notation", Rios-Vila, Inesta, Calvo-Zaragoza). Page counts for Capitan differ across the two (100 vs 123 vs "ninety-six" in the 2022 text).

### 2.2 Details that matter for G9

- IMSLP Piano ground truth cannot be copied to our store. Any model's number on this set = a leaderboard submission (5/day/user), scored by the pinned commit. Our harness cannot re-score locally, cannot compute per-page bootstrap CIs, and cannot hold it as a sealed set we control. It is an external set, not a tier.
- The three guangyangmusic datasets are "auto" gated: the click-through requires agreeing to share contact info. That is a terms acceptance I did not make. Needs Ruggero.
- SMB is manual-approval AND CC-BY-NC-4.0: do not assume access.
- The OLiMPiC HF mirror mixes dev and test.
- Transcoda trains on OpenScore Lieder (1,008 examples) and OpenScore Quartets (38) (Transcoda Table 2, https://arxiv.org/html/2605.10835). Same upstream source as the LEGATO Lieder/Quartets eval sets. Whether those exact pages overlap I did not check.

## 3. Baselines

Input and output as the model authors state them. "Page" = whole page image; "system" = one line of music.

| Model | Weights / code | Licence | Input | Output | Source |
|---|---|---|---|---|---|
| LEGATO (and legato-small) | HF `guangyangmusic/legato` (model.safetensors 429,478,304 B) and `legato-small`; code https://github.com/guang-yng/legato | model card/README: MIT (HF license tag MIT; GitHub API says NOASSERTION). Auto-gated on HF. The frozen vision encoder is Llama-3.2-11B-Vision per the paper; the 429 MB file is too small to contain it, so inference needs that Meta-gated encoder too (my inference from file size plus paper) | full page or multi-page; image cut into overlapping segments of aspect <=1:4, each resized to 448x448 | ABC; converted to MusicXML with MuseScore + abc2xml for scoring | https://arxiv.org/html/2506.19065v2 (Sec. on model, Table 1); https://github.com/guang-yng/legato README; https://huggingface.co/api/models/guangyangmusic/legato?blobs=true |
| Transcoda 59M | HF `btrkeks/transcoda-59M-zeroshot-v1` (model.safetensors 235,254,320 B, not gated); code https://github.com/btrkeks/transcoda | weights CC-BY-4.0 (HF tag); code AGPL-3.0 (GitHub API) | full page resized to 1485x1050 (width 1050) | `**kern` up to 2048 tokens | https://arxiv.org/html/2605.10835 ; HF README |
| SMT / SMT++ | code https://github.com/antoniorv6/SMT-plusplus (MIT), https://github.com/antoniorv6/SMT (MIT); weights e.g. `PRAIG/smt-fp-grandstaff` (MIT, not gated, 43,689,404 B), `antoniorv6/smtpp_mozarteum` and `smtpp_polish_scores` (MIT, manual-gated) | MIT | SMT++: full page (resolution not stated; pages avg 2970x2100 FP-GrandStaff, 1229x900 Mozarteum, 2100x1484 Polish, SMT++ Table 1) | `**kern` (ekern/bekern internally) | https://arxiv.org/html/2405.12105v4 ; HF API |
| Zeus | release asset `zeus-olimpic-1.0-2024-02-12.model.tar.gz` at https://github.com/ufal/olimpic-icdar24/releases ; code same repo | MIT code; README: "trained Zeus model is available under CC BY-SA" | one system (grand staff), image height 192 px | LMX (linearized MusicXML) | https://arxiv.org/html/2403.13763 ; README of the repo |
| oemer | https://github.com/BreezeWhite/oemer, latest release v0.1.8 (2024-11-16); pip `oemer` | MIT | whole page photo/scan; ~3-5 min per page on GPU | MusicXML | README at github |
| Audiveris | https://github.com/Audiveris/audiveris, release 5.11.0 (2026-07-11) | AGPL-3.0 | page | MusicXML (MXL) | GitHub API (licence, release); I did not read its docs |
| homr | https://github.com/liebharc/homr (PyPI `homr`, `uvx --from 'homr[cuda]' homr <image>`) | AGPL-3.0 | page photo or PDF; README: "focuses on pitch and rhythm on bass or treble clef, neglecting dynamics, articulation..." | MusicXML | README at github |
| rokot-omr-2b | HF `rokotmidi/rokot-omr-2b` (model.safetensors 4,255,140,312 B, plus gguf files; not gated) | cc-by-nc-4.0 (non-commercial), base Qwen3-VL-2B-Instruct | ONE SYSTEM per call (~1400 px wide). The leaderboard number comes from the authors' own page pipeline (staff-system detection, per-system transcription, measure-wise joining) which is NOT in the repo. | rokot-ABC, converted to MusicXML | https://huggingface.co/rokotmidi/rokot-omr-2b/raw/main/README.md |

Quote-only (no weights found or readable):
- LEGATO 2: arXiv 2607.05769 says "We will enable reproduction by releasing data and code upon publication." No weights. System-level: YOLOv8-m segmentation (800 px) then VLM per system, ABC out. https://arxiv.org/html/2607.05769 (read ~90% of text; last 10k characters unread).
- LA-SMT: Springer IJMIR 2025, DOI 10.1007/s13735-025-00385-5. I could NOT read it (redirected to a login handshake). Nothing here is read beyond the title/abstract snippet in the search listing. No arXiv version found.
- clefscan and singkumodel: leaderboard rows only, no paper, no weights, no code, "Available on the hub: false" (leaderboard below).

## 4. Published scores, by set (OMR-NED unless noted)

### 4.1 LEGATO paper, Table 1 (https://arxiv.org/html/2506.19065v2, read full text). Single runs; no CI. Legato decoding: beam 10, repetition penalty 1.1, max length 2048.

| Set (pages) | Metric | GPT-5 | SMT++ | Legato | Legato-small |
|---|---|---|---|---|---|
| Camera OpenScore Quartets (252) | OMR-NED | 97.6 | 94.7 | 58.2 | 93.5 |
| Camera OpenScore Quartets (252) | TEDn | 90.5 | 98.6 | 60.4 | 84.1 |
| Rendered OpenScore Quartets (252) | OMR-NED | 97.8 | 94.3 | 32.9 | 88.5 |
| Camera OpenScore Lieder (64) | OMR-NED | 97.6 | 84.1 | 44.9 | 83.5 |
| Camera OpenScore Lieder (64) | TEDn | 91.6 | 98.4 | 36.4 | 82.6 |
| Rendered OpenScore Lieder (64) | OMR-NED | 97.5 | 82.2 | 39.5 | 69.8 |
| IMSLP Piano (32) | OMR-NED | 98.7 | 91.9 | 44.3 | 86.7 |
| IMSLP Piano (32) | TEDn | 96.7 | 97.7 | 29.7 | 76.9 |

Table 2 (256 rendered quartet violin pages, SMT++/Legato/Legato-small): OMR-NED 71.2 / 15.1 / 46.2; 10.2% of Legato and 27.9% of Legato-small outputs could not be converted to kern and were scored as empty. The paper evaluates only GPT-5, SMT++, Legato, Legato-small; it has no Zeus, Transcoda, oemer, Audiveris, homr, and no Polish result.

### 4.2 Legato 2, Table 1 (https://arxiv.org/html/2607.05769; no Transcoda/SMT++/Zeus/rokot columns)

| Set (pages) | Audiveris | Gemini 3.1 Pro | Legato 1 | Legato 2 |
|---|---|---|---|---|
| PDMX-Synth test (411) | 56.3 | 90.3 | 28.6 | 23.5 |
| Rendered OSSQ [= OpenScore Quartets] (252) | 64.6 | 93.5 | 32.9 | 17.1 |
| Camera OSSQ (252) | 75.4 | 94.1 | 58.2 | 31.6 |
| Rendered Lieder (64) | 76.9 | 90.9 | 39.5 | 27.6 |
| Camera Lieder (64) | 85.8 | 91.7 | 44.9 | 43.6 |
| IMSLP Piano (32) | 71.5 | 89.1 | 44.3 | 34.2 |

Note: "OSSQ" in this paper is the OpenScore String Quartet set of the LEGATO paper (252 pages), not the OSSQ-OMR dataset of Kim et al.

### 4.3 Transcoda (https://arxiv.org/html/2605.10835, read full text, figures not seen)

Figure 1 (OMR-NED): synthetic Verovio held-out set / Polish real scans (102 scores): SMT++ 92.23 / 80.16; Legato 43.91 / 86.73; Transcoda 18.46 / 63.97. Table 3(b) Polish: greedy 65.76, +beam 63.97, FCMAE+ConvNeXt-V2-Base 60.70 (text says 61.11, inconsistent). Baseline checkpoints: SMT++ = `PRAIG/smt-fp-grandstaff` greedy; Legato = `guangyangmusic/legato` beam 3 (README of github.com/btrkeks/transcoda). Compare: the LEGATO paper used beam 10 for Legato.

### 4.4 OSSQ-OMR (https://arxiv.org/html/2608.10978, Tables 4-5, read full text; OMR-NED only, 4 random score-level splits, mean (std))

| Level | Model, tokenisation | Synthetic test | Scanned test |
|---|---|---|---|
| System | Zeus, LMXE | 7.3 (1.8) | 10.6 (3.1) |
| System | SMT, LMXE | 5.2 (1.0) | 11.3 (2.5) |
| System | SMT, BEKERN | 7.8 (2.1) | 15.3 (4.4) |
| System | Legato, ABC, no fine-tuning, greedy (T5) | 36.1 +- 3.2 | 66.3 +- 2.7 |
| Part | Zeus, LMXE | 3.6 (1.3) | 5.9 (2.3) |
| Part | Legato, ABC (T5) | 51.2 +- 2.5 | 74.5 +- 3.1 |

Full grid (34 configurations x 4 splits) is in Table 4 at the URL. SMT++, Transcoda not evaluated.

### 4.5 Zeus / OLiMPiC (Mayer et al., https://arxiv.org/html/2403.13763, Table 3; SER and TEDn, not OMR-NED)

| Dataset | Augmented | SER full | TEDn full |
|---|---|---|---|
| OLiMPiC Scanned | No | 59.90 | 44.41 |
| OLiMPiC Scanned | Yes | 17.72 | 18.40 |
| OLiMPiC Synthetic | No / Yes | 11.29 / 12.04 | 13.74 / 14.41 |

No Audiveris/oemer/homr in this paper. The HTML did not state the TEDn normalisation; do not assume.

### 4.6 SMT++ (Rios-Vila et al., https://arxiv.org/html/2405.12105v4, Table 6; CER / SER / LER, 5-fold on Polish; NOT OMR-NED)

| Model | Mozarteum (101 pages) CER/SER/LER | Polish (117 pages) CER/SER/LER |
|---|---|---|
| Audiveris | 86.8 / 94.6 / 100.0 | 93.7 / 94.9 / 100.0 |
| Oemer | 85.1 / 90.3 / 100.0 | 68.0 / 75.2 / 100.0 |
| SMT_NeXt zero-shot | 27.7 / 38.9 / 70.8 | 53.2 / 65.4 / 78.9 |
| SMT_NeXt fine-tuned | 10.5 / 14.1 / 28.2 | 19.6 / 25.8 / 58.2 |

Paper-internal inconsistency: Oemer and Unfolding CRNN have identical Polish CER/SER (68.0 / 75.2) in the table; text gives 25.9 for the fine-tuned Polish SER vs 25.8 in the table. FP-GrandStaff SER for SMT_NeXt bekern is 6.9 (Table 2).

### 4.7 SMB (https://arxiv.org/html/2506.10488, Table 2, region level, 5-fold CV, SMT trained from scratch on SMB itself)

OMR-NED / SER: Pianoform kern 57.4 / 31.4, ekern 77.2 / 55.1; Monophony kern 94.1 / 57.1; Quartet kern 92.3 / 39.8; Other kern 89.6 / 60.2. These are in-domain CV numbers of one small model on regions, not full-page zero-shot numbers, so they are not a bar for a zero-shot page model. I found no other paper reporting on the 685-page SMB.

### 4.8 Sets with no OMR-NED number from any paper I read
- MusiCorpus 319: paper reports only mAP@50 (detection) and one SER = 27.14% for a line-level HTR-VT baseline on 2,399 of 2,664 staff-level test samples (https://arxiv.org/html/2605.18436; first 100k of 164k characters read).
- Capitan, SEILS, Guatemala, Mottecta: SER only. ISMIR 2022 Table 2 test SER (CRNN, no/with augmentation): SEILS 6.3 / 4.3, Capitan 26.6 / 15.5 (column layout read from extracted PDF text; the two numbers per cell are plausibly without/with augmentation but the extraction does not label them, so treat as unlabelled). Staff-based reference 3.6 (SEILS), 10.8 (Capitan). ISMIR 2023 reports SER per training-set combination in figures I could not read as numbers.

## 5. Leaderboard: current SOTA OMR-NED table

Only one exists. HF Space https://guangyangmusic-imslp-piano-scores-leaderboard.hf.space/ (data in https://huggingface.co/datasets/guangyangmusic/IMSLP-Piano-Scores-leaderboard-results, results.csv, last modified 2026-10-09). Task: 32 IMSLP piano pages, submit MusicXML, OMR-NED (lower is better). Table as found (best entry per name; full dump has 42 rows including duplicates):

| Rank | Model | OMR-NED | Submitter | Weights on hub |
|---|---|---|---|---|
| 1 | singkumodel l3 | 0.3452 | @hms-0331 | no |
| 2 | clefscan-20261001 | 0.3534 | @olaugh | no |
| 3 | clefscan-20260929 | 0.3586 | @olaugh | no |
| 4 | singkumodel4 | 0.3672 | @hms-0331 | no |
| 5 | singkumodel l5 | 0.3697 | @hms-0331 | no |
| 6 | singkumodel3 | 0.3853 | @hms-0331 | no |
| 7 | singkumodel1 | 0.4049 | @hms-0331 | no |
| 8 | singkumodel2 | 0.4121 | @hms-0331 | no |
| 9 | rokot-omr-2b (best of 7 submissions) | 0.4409 | @nticaric | yes, cc-by-nc-4.0 |
| 10 | Legato | 0.4419 | @guangyangmusic | yes, MIT |
| 11 | clefscan-20260927b | 0.4661 | @olaugh | no |
| 12 | transcoda | 0.5008 | @hms-0331 | no (submitted by a third party; not the btrkeks release) |
| 13 | homr | 0.9050 | @vanshc | no |
| 14 | singku_qwen3vl8b | 0.9055 | @hms-0331 | no |
| 15 | Gemini-2.5-Pro | 0.9401 | @guangyangmusic | no |
| 16 | GPT-5 | 0.9436 | @guangyangmusic | no |

Older/other rows: other clefscan versions 0.4701-0.6029, Pali 0.9689, Sig 0.9695, tiny 0.9844, other singku_* 0.9562-0.9807. Each score is one scoring run of the pinned commit on 32 pages; nobody reports CIs.

Observations about this table:
- The top rows are unverifiable: no weights, no paper, self-reported by the submitter, up to 8 submissions of the same system (selection on the test set is visible: singkumodel 1 to l3 improves over successive submissions against the same 32 pages).
- Legato leaderboard 0.4419 vs LEGATO paper 44.3 (T1): agree within 0.0014 (different rounding/versions; commit of paper's musicdiff unknown).
- The leaderboard row "Gemini-2.5-Pro 0.9401" and the Legato 2 paper's "Gemini 3.1 Pro 89.1" are different models, not a conflict.
- rokot's model card (https://huggingface.co/rokotmidi/rokot-omr-2b/raw/main/README.md) claims #1 at 0.4409 (20 Jul 2026); it has since been passed by the unlisted entries above.

## 6. Conflicts and traps (for G9 baseline reproduction gate)

1. Different decoding for the same checkpoint: Legato beam 10 (LEGATO paper) vs beam 3 (Transcoda repo) vs greedy (OSSQ-OMR T5). Legato on Polish = 86.73 in Transcoda; no number from the Legato authors on Polish.
2. SMT++ checkpoint named `antoniorv6/smtpp_kmozarteum` in the LEGATO paper (the same paper also writes "smtpp_mozarteum"); Transcoda used `PRAIG/smt-fp-grandstaff`. Different checkpoints give different numbers (LEGATO: 91.9 on IMSLP; Transcoda: 80.16 Polish and 92.23 synthetic).
3. Polish page count: 102 (Transcoda paper) / 112 (btrkeks README) / 117 (PRAIG, SMT++ paper). PRAIG's own split is 83/10/24.
4. Capitan page count: 100 (ISMIR 2023) / 123 (ISMIR 2022 Table 1) / 96 (ISMIR 2022 text).
5. Transcoda paper's FCMAE number: 61.11 in text vs 60.70 in Table 3(b).
6. LEGATO "TEDn_convert" masks (github.com/guang-yng/legato/datasets) show only a handful of samples where SMT++ output converted (18/252, 28/252, 4/64, 4/64, 3/32 per the README), so SMT++'s TEDn_convert is computed on tiny subsets. OMR-NED treats unconverted outputs as empty, giving NED near 1.
7. Metric scope: SMB, OSSQ-OMR, Legato, Transcoda report OMR-NED; Zeus/SMT++/ISMIR sets report SER/CER/LER or TEDn. SER and OMR-NED are not interchangeable (SMB T2: SER 31.4 vs OMR-NED 57.4 for the same model).
8. musicdiff's skip behaviour (Section 1) means a crash that produces no file can raise the score by dropping the page.

## 7. What is NOT available or NOT read

- Not available to us now: IMSLP Piano GT (private); OSSQ-OMR bulk (unpublished); packaged Capitan, SEILS, Guatemala images, Mottecta (no route found beyond a project page and the symbolic Guatemala corpus); SMB (manual approval); LEGATO 2 weights (not released).
- Gated by a click-through I did not accept: all four guangyangmusic datasets and the legato models; PRAIG/SMB; antoniorv6/smtpp_* weights.
- Papers I could not read in full: LA-SMT (not read at all), Legato 2 (last ~10k characters), MusiCorpus (last ~65k of 164k characters, which includes only references per the tool note), the ISMIR 2022/2023 papers (read from extracted PDF text, tables only partly legible). The SMB, LEGATO, Transcoda, OSSQ-OMR, Mayer and SMT++ papers were read as full arXiv HTML via a fetch tool that summarises the page; table numbers are as that tool reported them, not re-checked against the PDF. Treat a number as verified only after a second read of the source table.
- Not checked: whether OpenScore pages in Legato/Transcoda test sets overlap with PDMX / training data; exact licence text of any dataset beyond the HF/LINDAT tags; how Audiveris was invoked by Legato 2.
