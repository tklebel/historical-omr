# Cold audit of docs/reviews/synthetic_sets_release_1124.md (T170, 2026-11-24)

Auditor: cold, CPU only, read-only. Every number below was recomputed from files on 2026-11-24 (python over train.jsonl, build_report.json, leak_check*.json, pdmx.jsonl and PDMX.csv, data/eval/results/*/olimpic-scanned.tuning*.json, train/runs and data/runs manifests, the OLiMPiC split yaml files). "Match" means my number equals the one in the report.

## 1. Row counts, images, usable counts

| Claim | Result |
|---|---|
| train.jsonl rows: olimpic-synthetic (+norm, +lmx) 14,390; grandstaff 41,598; smoke 2,000; pdmx-piano 80,002; rendered-32k 32,000; rendered-128k 156,290; scratch-v1c-train8000 8,000; src-mix-32k 32,000; controls sets 2,422 each; probe 311; probe-r2 349; ekern-only 61 and 427 | match (wc -l; the -norm copies of grandstaff and pdmx-piano also match, 41,598 and 80,002 by the report's "same" wording, not separately counted) |
| Images: grandstaff 41,598; smoke 2,000; pdmx-piano 81,002; rendered-32k 32,359; rendered-128k 158,316; probe 67; probe-r2 105 | match (find -type f). Every row's image path exists and is unique in grandstaff, pdmx-piano, rendered-32k, rendered-128k. pdmx-piano: 1,000 files not named by a row follows from 81,002 - 80,002 with all row paths unique |
| OLiMPiC synthetic PNGs 17,945 = 15,014 + 1,438 + 1,493 | match (find under data/datasets/olimpic-synthetic/raw/olimpic-1.0-synthetic/samples: 17,945; samples.*.txt 15,014 / 1,438 / 1,493). Path wording in the report ("raw/olimpic-1.0-synthetic") omits the prefix data/datasets/olimpic-synthetic/; minor |
| Usable after leak chain: olimpic-synthetic 13,043; grandstaff 37,571; pdmx-piano 75,136; rendered-32k 27,255; rendered-128k 128,571; scratch-v1c-train8000 8,000 | match, derived as rows minus len(leak_check.json["excluded"]) (ops/size.py line 212; SIZE.json). I redid it: 14,390-1,347; 41,598-4,027; 80,002-4,866; 32,000-4,745; 156,290-27,719 |
| Same numbers as "after the leak chain" | DIFFERENCE in meaning, not in arithmetic. leak_check.json for rendered-32k and rendered-128k already holds the v1b/v2/v1c results (its "versions" field). For olimpic-synthetic, grandstaff and pdmx-piano leak_check.json holds v1 plus v2 (v2 exclusions are a subset of it) but not the v1b match exclusions (olimpic-synthetic leak_check_v1b.json lists 3,271 entries of which only 68 are in leak_check.json; pdmx-piano 37,918 of which 87; the file also lists "unjudgeable" lines, so I cannot say how many are true exclusions; its own n_excluded_by_match is 36 and 57). Not resolved. |
| olimpic-synthetic 13,043 usable | DIFFERENCE. data/datasets/olimpic-synthetic/work_exclusion.json drops another 5,396 lines (417 of 1,093 songs whose IMSLP file or work is an eval work, train/olimpic_work_exclusion.py; train_smt.py drops these with leak_check.json). Union with leak_check.json removes 6,171 lines: usable 8,219, not 13,043. The same applies to olimpic-synthetic-norm and the -lmx set. The report does not mention work_exclusion.json. |
| src-* 192,859 built / 88,984 usable v1 | match (SIZE.json built); 22 src-* folders: 23 folders start with src- (22 sources + src-mix-32k) |

## 2. PDMX licence per set

| Claim | Result |
|---|---|
| pdmx-piano publicdomain 49,138 / cc-zero 30,864 | match |
| rendered-32k publicdomain 20,385 / cc-zero 11,615 | match |
| rendered-128k publicdomain 75,406 / cc-zero 80,884 | match |
| No other class | confirmed: every row of the three sets maps to a PDMX.csv id with license in {publicdomain, cc-zero}, 0 missing, and license_conflict is False on every row. Counted two ways (data/pools/pdmx.jsonl and PDMX.csv) with equal results. Pool-wide classes: publicdomain 210,345, cc-zero 43,275 only |
| Scores: 14,585 / 9,491 / 32,993 | match (distinct score ids per licence: 10,633+3,952; 7,217+2,274; 24,849+8,144) |

## 3. Quality table (olimpic-scanned tuning, 1,396 lines)

Recomputed from data/eval/results/<run>/olimpic-scanned.tuning*.json (omr_ned), sd = sample sd (n-1). Manifests: train/runs/<run>/manifest.json; 256k runs are in data/runs/, not train/runs/ (no train/runs entry exists for them).

| Claim | Recomputed | Hash | Result |
|---|---|---|---|
| OLiMPiC synthetic 8,000: 0.4662 sd 0.0056 n=3 | 0.46665, 0.46046, 0.47161 -> 0.4662, 0.0056 | a54b911a7e2d358b | match |
| GrandStaff+OLiMPiC mix 0.4660 sd 0.0023 | 0.46837, 0.46368, 0.46605 -> 0.4660, 0.0023 | a54b911a | match |
| GrandStaff alone 0.8024, n=1 | 0.80241 | a54b911a | match |
| PDMX piano 8,000: 0.8234 sd 0.0154 | 0.8130, 0.8160, 0.8411 -> 0.8234, 0.0154 | a54b911a | match |
| PDMX 16,000: 0.7809 sd 0.0122 | -> 0.7809, 0.0122 | a54b911a | match |
| PDMX 32,000: 0.7755 sd 0.0044; confirm seed 0 0.7606 | -> 0.7755, 0.0044; confirm json 0.76064 | a54b911a | match |
| PDMX page damage 8,000: 0.8242 sd 0.0071 | -> 0.8242, 0.0071 | a54b911a | match |
| LMX 40,000 steps 0.3376 sd 0.0123 n=5 | -> 0.3376, 0.0123, n=5 | a54b911a7e2d358b | DIFFERENCE: the report lists this run among those scored with hash 47ede4e5f495926e ("so not comparable with the table above"). It is scored with a54b911a, the same hash as the table. |
| LMX 256,000 steps 0.2548 sd 0.0147 n=3 | 0.27081, 0.25184, 0.24189 -> 0.2548, 0.0147 | 47ede4e5f495926e | match |
| kern then LMX 256k 0.2601 n=3 | 0.2649, 0.2557, 0.2597 -> 0.2601 (sd 0.0046) | 47ede4e5 | match (f3.256k.kernlmx) |
| kern+sep+LMX 256k 0.2518 n=3 | 0.2563, 0.2536, 0.2454 -> 0.2518 (sd 0.0056) | 47ede4e5 | match (f3.256k.both; the report's label "kern+sep+LMX" is my reading of "both", not checked against vocab) |
| Oracle round trip kern 0.1062, LMX 0.0318 | 0.1062, 0.0318, n=1 each | 47ede4e5 | match |
| Dialect check GrandStaff 500/500, OLiMPiC 498/500 | not recomputed (text in prereg data_note read only for the leak numbers) | | not checked |

Comparability, from the manifests (all: SMT 10,931,483 parameters kern runs / 10,913,528 LMX runs, 40,000 steps, batch 16, lr 1e-4, height 256, smt_commit 20d8240):

- Hardware is NOT the same inside the headline rows. OLiMPiC synthetic: seed 0 on NVIDIA H100, seeds 1 and 2 on RTX PRO 6000 Blackwell. Mix: the same split (s0 H100, s1 and s2 Blackwell). GrandStaff (1 run), PDMX 8,000 / 16,000 / 32,000 (9 runs): all H100. PDMX page damage (3 runs): all Blackwell. Code commits also differ (4cbe24a, f5e0231, f67952e, 6414f5f, 929d3cb). The project itself treats hardware as a confound (DECISIONS.md lines 340, 564; LIMITATIONS.md line 130; hwcheck run never scored: no data/eval/results/hwcheck* exists). The report says "same recipe" and never mentions the card type, so its comparability statement is incomplete.
- Lines actually used differ from the label "8,000": OLiMPiC 7,986, mix 7,988, GrandStaff 7,996, PDMX 8,000 (lines_used in manifests; dedup of the 8,000 draw).
- PDMX rows used images padded x1.4 (STAFF_PAD, results/stage1b_table.md line 21); the OLiMPiC and GrandStaff rows were not; the report notes this for PDMX only in the table row, fine.
- Comparable with each other (same hash, same steps, batch, model): OLiMPiC synthetic vs mix vs GrandStaff vs PDMX 8,000, with the hardware caveat above (the OLiMPiC mean is 1 H100 + 2 Blackwell seeds, PDMX 3 H100). The gap 0.466 vs 0.82 is about 0.35, far larger than any seed sd (<= 0.016) or a card effect (no same-run H100 vs Blackwell comparison exists in the results; size unknown). The ranking OLiMPiC > GrandStaff/PDMX is safe; the 0.4662 vs 0.4660 equality is within noise either way.
- NOT comparable: the 256k runs (hash 47ede4e5, 256,000 steps) with anything at 40,000 steps / a54b911a; the LMX 40,000-step row is comparable with the kern rows only in hash and steps, but it uses another target (LMX) and 10,913,528 parameters.
- The 0.2548 was run on H100 (manifests in data/runs/lenient/matched.s0 and f3.256k.*).

## 4. Renderer and version

| Claim | Result |
|---|---|
| MuseScore 3.6.2 for OLiMPiC | match: data/raw/git/olimpic-icdar24/Makefile installs v3.6.2 AppImage. The archive itself does not state it (the report says so) |
| MuseScore 3.6.2 in ops/render_lines.py line 63 | match (MSCORE path musescore-3.6.2; docstring line 3); binary dir data/tools/musescore-3.6.2 exists. I did not run the binary to read its version |
| Verovio pinned 6.3.0; .venv holds 6.3.0 | match: requirements.txt verovio==6.3.0, uv pip list 6.3.0, toolkit().getVersion() = 6.3.0-425dd7b |
| build_report.json does not record the version | confirmed (no verovio/version key in the pdmx-piano, 32k or 128k reports) |
| lines_by_renderer 32k 16,000 / 16,000; 128k 77,284 / 79,006 | match (also from the id prefix in train.jsonl) |
| 128k filter rows: systems 317,756, candidates 274,032, kept 157,882 (49.7%); musescore 78,020 of 169,699 (46.0%); verovio 79,862 of 148,057 (53.9%); below-threshold 95,655 (54,418 / 41,237) | match, all taken from the cap-40 render (counts_at_render_cap40, capwide_full report). The 128k set actually in train.jsonl is the cap-36 restriction (156,290 rows); the report mentions cap 40 in the row label, but the "rows" column and these rows are of different caps |
| 32k: systems 89,202, kept 32,281 (36.2%) | match |
| pdmx-piano: 108,080 chunks / 87,820 / 80,002 (74.0%); 5,799 unknown token; 14,585 of 141,100; 122,145 "1 kern spines" | match |

## 5. Licence claims

| Claim | Result |
|---|---|
| OLiMPiC README line 124 / 130 | match: line 124 "Datasets are available under CC BY-SA license." (lists OLiMPiC synthetic, OLiMPiC scanned, GrandStaff-LMX added .lmx/.musicxml); line 130 "The trained Zeus model is available under CC BY-SA license"; line 132 source code MIT. README line 18: dataset built upon OpenScore Lieder (match) |
| Code MIT, Copyright 2024 Jiří Mayer | match (LICENSE.txt first line) |
| OLiMPiC synthetic archive README/LICENSE: CC BY-SA | match (README: "available under the CC BY-SA licence"; LICENSE file titled Attribution-ShareAlike 4.0 International) |
| GrandStaff HF card license mit | match (data/raw/hf/PRAIG__grandstaff@fa188f9fcd01-4f53cda1/README.md line 2: license: mit). docs/sota_data_plan.md line 18 does say MIT on the card, CC BY-SA 4.0 in the paper (cut text; not re-read in full) |
| SMT paper names Verovio (sota_data_plan line 18) | match: line 18 contains "Verovio"; I did not read the paper |

## 6. The caution: same corpus, leak or closeness?

OLiMPiC splits (data/raw/git/olimpic-icdar24/app/datasets/splits/README.md and data/*.yaml): train 1,095 scores, dev 100, test 100; the three score-id sets are pairwise disjoint (counted: overlaps 0, 0, 0). The README guarantees set-disjointness (a set = one collection or book) only for the test partition vs train and dev; dev is chosen at random from the pool minus test sets, so a dev score may share a collection with a train score.

Our scanned eval: data/eval/olimpic-scanned/manifest.jsonl: tuning = 1,396 lines of 100 songs, all 100 are OLiMPiC dev scores; confirm = 1,076 lines of 80 songs, all in OLiMPiC test.

Overlap with the synthetic training lines (olimpic-synthetic train.jsonl, 1,093 scores, all in the OLiMPiC train partition):

- same score id as a tuning song: 0; as a confirm song: 0 (also for olimpic-synthetic-lmx and scratch-v1c-train8000: 0)
- same sample id (page/system): 0
- same composer + exact title as a tuning song: 0
- same IMSLP file as a tuning song: 348 training songs (the same printed volume holds a tuning song and these training songs)
- same work key (opus level, firewall.keys.work_keys) as a tuning song: 404 training songs, 5,259 lines; as a confirm song: 45 songs, 641 lines

Reading: the synthetic training lines do NOT contain the same scores or the same songs as the scanned tuning set. The caution is closeness (same corpus, same engraver and label recipe, and 404 of 1,093 training songs from the same opus or volume as a tuning song), not a same-score leak. The training recipe already removes the 404/45 same-opus songs through work_exclusion.json (5,396 lines), so the 8,000-line runs (7,986 lines used) drew from the remaining lines; this was not in the report and should be stated with the usable count. Whether same-opus neighbours help the score beyond domain match was not measured.

## Not checked

- Dialect normalisation numbers (500/500, 498/500) and the tier counts of src-mix-32k (3,836 / 6,326 / 9,107 / 12,494 / 237), the scan pool counts (240,378 and per-host), copista/homr/oemer counts, the ledger rows, the task table section 3 and its dates, CPU-hour figures.
- Whether the -norm/-lmx copies have identical row counts beyond what the report says (olimpic-synthetic-norm, grandstaff-norm, pdmx-piano-norm not wc'd; olimpic-synthetic-lmx 14,390 checked).
- The v1b exclusion effect on usable counts for olimpic-synthetic and pdmx-piano (file semantics unclear, see section 1).
- MuseScore binary version by running it; musicxml2hum version; the GrandStaff and Verovio version for grandstaff; the HF card of GrandStaff beyond line 2; the original OpenScore Lieder licence.
- The size of the H100 vs Blackwell effect (hwcheck never scored).

## Differences found

1. The LMX 40,000-step row (0.3376, n=5) is placed under hash 47ede4e5; its files say a54b911a7e2d358b.
2. The usable count 13,043 (and -norm) for olimpic-synthetic ignores work_exclusion.json; with it 8,219 usable.
3. The comparability statement omits the card type: OLiMPiC synthetic and mix means pool 1 H100 + 2 Blackwell seeds; PDMX and GrandStaff rows are H100 only; "8,000 lines" is 7,986 / 7,988 / 7,996 / 8,000 lines used.
4. "Leak chain" usable counts mean different things per set (v1b merged for the rendered sets, not for olimpic-synthetic and pdmx-piano).

All other stated numbers match. The caution in section 2 of the report is answered by section 6 above: closeness, not same-score leak.

First-audit verdict: FAIL (LMX 40k row put under the wrong harness hash; olimpic-synthetic usable count 13,043 omits work_exclusion.json (8,219); comparability statement omits mixed H100/Blackwell seeds)


# Second audit (re-check of commit 309dde54, 2026-11-24)

Re-read the diff of docs/reviews/synthetic_sets_release_1124.md between ad0302d1 and 309dde54 (6 lines changed) and recomputed each corrected statement.

| Corrected statement | Recomputed | Result |
|---|---|---|
| LMX 40,000-step run (0.3376, sd 0.0123, n=5) has hash a54b911a7e2d358b; 256k runs 0.2548 / 0.2601 / 0.2518 have 47ede4e5f495926e | result files: a54b911a (5 files) and 47ede4e5 (9 files) | match |
| olimpic-synthetic usable 8,219; 13,043 with leak_check.json alone; work_exclusion.json 417 songs, 5,396 lines | 14,390 - |leak_check.json (1,347) union work_exclusion (5,396); overlap 572; union 6,171; usable 8,219. 13,043 = 14,390 - 1,347 | match |
| olimpic-synthetic-norm usable 8,219 | same 14,390 ids as olimpic-synthetic (set equal); the norm folder holds its own copies of leak_check.json and work_exclusion.json | match |
| 8,219 / 14,390 = 57.1%; 13,043 / 14,390 = 90.6% | 57.12%, 90.64% | match |
| Other survival percentages (82.3, 85.2, 93.9, 90.3) | 82.27, 85.17, 93.92, 90.32 | match |
| scratch-v1c-train8000 usable 8,000 (a figure that could depend on 13,043) | its 8,000 ids intersect leak_check.json exclusions in 0 and work_exclusion lines in 0 | match |
| olimpic-synthetic-lmx usable "not in SIZE.json" | true (SIZE.json has no entry; the lmx folder holds no leak files); it has the same 14,390 ids, so the 8,219 would apply, not stated by the report | match (unchanged) |
| Card types: OLiMPiC synthetic and mix = seed 0 H100 + seeds 1, 2 Blackwell; 9 PDMX runs and GrandStaff H100; 3 page-damage runs Blackwell | manifests, as in section 3 above | match |
| Lines used 7,986 / 7,988 / 7,996 / 8,000 | manifests lines_used | match |
| Gap 0.47 to 0.82 vs seed sd <= 0.016 | max sd 0.0154 (PDMX 8,000) | match |
| v1b merged for rendered-32k/128k, not for olimpic-synthetic and pdmx-piano | leak_check.json "versions" key present only for the rendered sets | match |
| Caution: 0 shared score ids; 348 training songs from IMSLP files with a tuning song; 404 songs / 5,259 lines share an opus key; README guarantees set separation only for test | section 6 above | match |

Residual wording notes (not numbers): the sentence at line 7 still defines "usable" as the SIZE.json value, while the olimpic-synthetic row now uses the union (the row explains this). Items listed under "Not checked" in the first audit remain unchecked and the report still says DRAFT.

No stated number differs and the comparability statement is now correct.

VERDICT: PASS
