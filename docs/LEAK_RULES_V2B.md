# Leak rules v2b: what changed and what it cost (2026-11-03, afternoon)

Code: `firewall/leak_v2.py` (rule sets `v2a` = first version, `v2b` = default; `LEAK_RULES=v2a` selects the old one), measured with
`ops/leak_rule_eval.py`. Cause: the second audit found that sampled hits were the same music in only 1 of 25 (containment), 15 of 25
(run), 6 of 18 (file_run), 9 of 10 (file_in_page). The false hits were repeated-note figures (e.g. (0,0,-2,0,0,2)) and chord voicings stacked
up the keyboard (e.g. (3,5,4,-28,4,3)), which many unrelated files share.

## What v2b does differently
1. Containment and file_in_page count only informative n-grams (more than 2 distinct interval values). v2a counted every n-gram there and filtered only in the run rules.
2. The run rules (run, file_run) also skip n-grams with fewer than 3 distinct pitch classes among their 7 notes, and, on the merged line only (every pitch of the score sorted by onset), n-grams whose 6 intervals repeat with a period of 1 to 3 (a chord stack).
3. R_rev (file_run) 16 -> 17. K = 20, T = 0.4, R = 12 unchanged.

## How it was measured
- Recall: 140 eval answers (20 random pages of each eval/calibration set, seed 4, olimpic-scanned left out because olimpic-scanned-calib has the same answers) x 17 alterations (18 rows below with `ornaments_removed`, only 31 answers have grace notes), header removed. Same construction as the audit (its q4.py/q4n.py); the pitch-noise seed is fixed by crc32 of the name (the audit used Python's randomised `hash`), so those two rows can differ by a few answers from the audit table. v2a reproduces the audit table (e.g. exact 0.979, grace_added 0.407, part10 0.564).
- Precision: the audit's 80 sampled hits (`docs/leak_rule_eval/audit2_q3_hits.jsonl`, 25 per rule; 2 work-key hits left out). The audit's hand labels were not saved. A hit counts as the same music when the longest common run of (interval, rhythm ratio) between file and eval page is at least 13 notes (`lcs_rhy`, computed by the audit). This proxy gives run 17 of 25 (audit: 15), containment 1 of 25 (1), file_in_page 9 of 10 (9), file_run 7 of 18 (6). The sample was drawn from v2a hits, so v2b can only be scored on how many of them it keeps; new false hits of v2b show up only on the null sets and in the source reruns.
- Null sets: 3,359 files of github.com-212e032d, github.com-7e8f1aeb and humdrum.org-afb95972 that v2a did not flag (`docs/leak_rule_eval/audit2_null_files.tsv`).

## Result: recall on planted copies (own page caught)
Summary row columns: recall per alteration group; `same/flagged` = hits of the 78-hit sample that are the same music / hits still flagged under that rule set (v2a flags all 78).

| spec | invariant | arrangement | partial | embedded | worst alteration | containment same/flagged | run | file_in_page | file_run | all same/flagged | null flags |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2a | 0.975 | 0.827 | 0.836 | 0.979 | grace_added 0.41 | 1/25 | 17/25 | 9/10 | 7/18 | 34/78 | 0 |
| v2b | 0.973 | 0.817 | 0.818 | 0.971 | grace_added 0.39 | 1/1 | 17/18 | 8/8 | 7/8 | 33/35 | 0 |

| alteration | n | v2a caught (recall) | v2b caught (recall) | change | v2b short pages |
|---|---|---|---|---|---|
| exact | 140 | 137 (0.979) | 137 (0.979) | +0.000 | 25/28 |
| transpose_M3 | 140 | 137 (0.979) | 137 (0.979) | +0.000 | 25/28 |
| octave_up2 | 140 | 137 (0.979) | 137 (0.979) | +0.000 | 25/28 |
| respell | 140 | 137 (0.979) | 137 (0.979) | +0.000 | 25/28 |
| meter_5_8 | 140 | 134 (0.957) | 132 (0.943) | -0.014 | 20/28 |
| reorder_parts | 140 | 137 (0.979) | 137 (0.979) | +0.000 | 25/28 |
| revoice | 140 | 111 (0.793) | 110 (0.786) | -0.007 | 9/28 |
| simplify | 140 | 121 (0.864) | 118 (0.843) | -0.021 | 13/28 |
| grace_added | 140 | 57 (0.407) | 54 (0.386) | -0.021 | 12/28 |
| part10 | 140 | 79 (0.564) | 76 (0.543) | -0.021 | 4/28 |
| part25 | 140 | 117 (0.836) | 112 (0.800) | -0.036 | 7/28 |
| part50 | 140 | 135 (0.964) | 134 (0.957) | -0.007 | 23/28 |
| part75 | 140 | 137 (0.979) | 136 (0.971) | -0.008 | 24/28 |
| pitch_noise5 | 140 | 137 (0.979) | 137 (0.979) | +0.000 | 25/28 |
| pitch_noise10 | 140 | 127 (0.907) | 127 (0.907) | +0.000 | 19/28 |
| grace_every12 | 140 | 136 (0.971) | 135 (0.964) | -0.007 | 24/28 |
| embedded | 140 | 137 (0.979) | 136 (0.971) | -0.008 | 24/28 |
| ornaments_removed | 31 | 31 (1.000) | 31 (1.000) | +0.000 | 2/2 |

## Result: precision on the audit hit sample, v2a
| old rule | hits in sample | same music (proxy) | still flagged | of those same music | same music lost |
|---|---|---|---|---|---|
| run | 25 | 17 | 25 | 17 | 0 |
| containment | 25 | 1 | 25 | 1 | 0 |
| file_in_page | 10 | 9 | 10 | 9 | 0 |
| file_run | 18 | 7 | 18 | 7 | 0 |
| source | files | flagged | by rule |
|---|---|---|---|
| github.com-212e032d | 359 | 0 | {} |
| github.com-7e8f1aeb | 1500 | 0 | {} |
| humdrum.org-afb95972 | 1500 | 0 | {} |

## Result: precision on the audit hit sample, v2b
| old rule | hits in sample | same music (proxy) | still flagged | of those same music | same music lost |
|---|---|---|---|---|---|
| run | 25 | 17 | 18 | 17 | 0 |
| containment | 25 | 1 | 1 | 1 | 0 |
| file_in_page | 10 | 9 | 8 | 8 | 1 |
| file_run | 18 | 7 | 8 | 7 | 0 |
| source | files | flagged | by rule |
|---|---|---|---|
| github.com-212e032d | 359 | 0 | {} |
| github.com-7e8f1aeb | 1500 | 0 | {} |
| humdrum.org-afb95972 | 1500 | 0 | {} |

## Result: null sets, v2b (v2a: also 0 flagged, by construction of the sample)
| source | files | flagged | by rule |
|---|---|---|---|
| github.com-212e032d | 359 | 0 | {} |
| github.com-7e8f1aeb | 1500 | 0 | {} |
| humdrum.org-afb95972 | 1500 | 0 | {} |

## Parameter choice and trade-off
Searched on this cache (`ops/leak_rule_eval.py eval "v2a:filter_counts=True,..."`): filter in counts and/or run rules, min_pc 0/3/4, period filter 0/3/4 on all lines or on the merged line only, R 12/14, R_rev 16/17/18.
- Filtering trivial n-grams in the containment counts alone removes 24 of 25 false containment hits and 1 false file_in_page hit and costs at most 0.004 recall on any row (v2a: 34 same-music of 53 flagged, instead of 78).
- min_pc = 4 cost 0.05-0.09 recall on exact copies of short pages (exact 0.921) and was rejected; min_pc = 3 costs 0.002 on invariant copies.
- A period filter on every line (max_period 3 or 4) removed 1 false run hit and 4 same-music hits: rejected. On the merged line only (merged_period = 3) it removes 1 more false run hit for 0 same-music hits.
- With min_pc = 3 the false file_run hits fall from 11 to 5 of 18 and R_rev 17 takes them to 1, without losing a same-music hit. R = 14 instead of 12 lost 1 same-music run hit to remove 1 false one and cost 0.014 recall on embedded copies: rejected.
- Rows that lose more than 0.02 of recall against v2a: part25 (-0.036, 0.836 -> 0.800), simplify (-0.021), grace_added (-0.021), part10 (-0.021). Accepted because the flagged sample goes from 34 same-music of 78 to 33 of 35; the lost copies are fragments (first 10-25% of the measures), reductions and copies with a grace note before every 4th note, mostly of short pages.
- Still false in v2b: 1 run hit (Les Illuminations, chord stack with a -28 leap, not periodic) and 1 file_run hit (Trois Chansons de Bilitis page vs a Debussy file, lcs 7); same-music hits lost: 1 file_in_page (2 Romances).

## The trained runs, v2b line check (`python ops/leak_runs_v2.py`, selections reproduced from `leak_check.json.v1` + `work_exclusion.json`)
| run(s) | recipe | target | lines selected | excluded by v2 | share | by rule | by eval set | ids sha reproduced |
|---|---|---|---|---|---|---|---|---|
| INVALID-maincode.stage1-data-recipe.olimpic-syn.n8000.s1, INVALID-maincode.stage1-data-recipe.olimpic-syn.n8000.s2, stage1-data-recipe.olimpic-syn.n8000, stage1-data-recipe.olimpic-syn.n8000.s1, stage1-data-recipe.olimpic-syn.n8000.s2, stage1n-asconv.olimpic-syn.n8000, stage1n-asconv.olimpic-syn.n8000.s1, stage1n-asconv.olimpic-syn.n8000.s2 | olimpic-synthetic:1 | kern | 7985 | 30 | 0.0038 | {'run': 28, 'file_in_page': 2} | {'olimpic-scanned-calib': 29, 'openscore-lieder-camera': 1} | True (train.jsonl.before_fix) |
| format.olimpic8k.both.s0, format.olimpic8k.both.s1, format.olimpic8k.both.s2 | olimpic-synthetic-lmx:1 | both | 7963 | 30 | 0.0038 | {'run': 28, 'file_in_page': 2} | {'olimpic-scanned-calib': 29, 'openscore-lieder-camera': 1} | True (train.jsonl.before_fix) |
| format.olimpic8k.kern.s0, format.olimpic8k.kern.s1, format.olimpic8k.kern.s2, stage1n-data-recipe-seeds.olimpic-syn.n8000.s1, stage1n-data-recipe-seeds.olimpic-syn.n8000.s2, stage1n-data-recipe.olimpic-syn.n8000 | olimpic-synthetic-norm:1 | kern | 7986 | 30 | 0.0038 | {'run': 28, 'file_in_page': 2} | {'olimpic-scanned-calib': 29, 'openscore-lieder-camera': 1} | True (train.jsonl.before_fix) |
| format.olimpic8k.kernlmx.s0, format.olimpic8k.kernlmx.s1, format.olimpic8k.kernlmx.s2 | olimpic-synthetic-lmx:1 | kern-lmx | 7986 | 30 | 0.0038 | {'run': 28, 'file_in_page': 2} | {'olimpic-scanned-calib': 29, 'openscore-lieder-camera': 1} | True (train.jsonl.before_fix) |
| format.olimpic8k.lmx.s0, format.olimpic8k.lmx.s1, format.olimpic8k.lmx.s2 | olimpic-synthetic-lmx:1 | lmx | 8000 | 30 | 0.0037 | {'run': 28, 'file_in_page': 2} | {'olimpic-scanned-calib': 29, 'openscore-lieder-camera': 1} | True (train.jsonl) |
| stage1-data-recipe.mix.n4000 | grandstaff:1,olimpic-synthetic:1 | kern | 3994 | 9 | 0.0023 | {'run': 7, 'file_run': 1, 'file_in_page': 1} | {'olimpic-scanned-calib': 8, 'openscore-lieder-camera': 1} | True (train.jsonl.before_fix) |
| stage1-data-recipe.olimpic-syn.n2000 | olimpic-synthetic:1 | kern | 1994 | 6 | 0.0030 | {'run': 5, 'file_in_page': 1} | {'olimpic-scanned-calib': 6} | True (train.jsonl.before_fix) |
| stage1-data-recipe.olimpic-syn.n4000 | olimpic-synthetic:1 | kern | 3990 | 10 | 0.0025 | {'run': 9, 'file_in_page': 1} | {'olimpic-scanned-calib': 10} | True (train.jsonl.before_fix) |
| stage1b.pdmx.n16000.s0, stage1b.pdmx.n16000.s1, stage1b.pdmx.n16000.s2 | pdmx-piano-norm:1 | kern | 16000 | 59 | 0.0037 | {'run': 59} | {'olimpic-scanned-calib': 59} | True (train.jsonl) |
| stage1b.pdmx.n32000.s0, stage1b.pdmx.n32000.s1, stage1b.pdmx.n32000.s2 | pdmx-piano-norm:1 | kern | 32000 | 121 | 0.0038 | {'run': 119, 'file_run': 1, 'file_in_page': 1} | {'olimpic-scanned-calib': 119, 'openscore-quartets-camera': 2} | True (train.jsonl) |
| stage1b.pdmx.n8000.s0, stage1b.pdmx.n8000.s1, stage1b.pdmx.n8000.s2, stage1c.pdmx.n8000.page.s0, stage1c.pdmx.n8000.page.s1, stage1c.pdmx.n8000.page.s2, stage1c.pdmx.n8000.pagetext.s0, stage1c.pdmx.n8000.pagetext.s1, stage1c.pdmx.n8000.pagetext.s2 | pdmx-piano-norm:1 | kern | 8000 | 37 | 0.0046 | {'run': 37} | {'olimpic-scanned-calib': 37} | True (train.jsonl) |
| stage1n-data-recipe-seeds.mix.n8000.s1, stage1n-data-recipe-seeds.mix.n8000.s2, stage1n-data-recipe.mix.n8000 | grandstaff-norm:1,olimpic-synthetic-norm:1 | kern | 7988 | 17 | 0.0021 | {'run': 14, 'file_run': 1, 'file_in_page': 2} | {'olimpic-scanned-calib': 15, 'openscore-lieder-camera': 2} | True (train.jsonl.before_fix) |
| stage1n-data-recipe.grandstaff.n2000 | grandstaff-norm:1 | kern | 2000 | 3 | 0.0015 | {'run': 2, 'file_run': 1} | {'olimpic-scanned-calib': 2, 'openscore-lieder-camera': 1} | True (train.jsonl) |
| stage1n-data-recipe.grandstaff.n4000 | grandstaff-norm:1 | kern | 3997 | 7 | 0.0018 | {'run': 5, 'file_run': 1, 'file_in_page': 1} | {'olimpic-scanned-calib': 5, 'openscore-lieder-camera': 2} | True (train.jsonl) |
| stage1n-data-recipe.grandstaff.n8000 | grandstaff-norm:1 | kern | 7996 | 20 | 0.0025 | {'run': 10, 'file_run': 4, 'file_in_page': 6} | {'olimpic-scanned-calib': 10, 'openscore-lieder-camera': 9, 'openscore-quartets-camera': 1} | True (train.jsonl) |
| stage1n-data-recipe.mix.n2000 | grandstaff-norm:1,olimpic-synthetic-norm:1 | kern | 1999 | 5 | 0.0025 | {'run': 5} | {'olimpic-scanned-calib': 5} | True (train.jsonl.before_fix) |
| stage1n-data-recipe.mix.n4000 | grandstaff-norm:1,olimpic-synthetic-norm:1 | kern | 3995 | 9 | 0.0023 | {'run': 7, 'file_run': 1, 'file_in_page': 1} | {'olimpic-scanned-calib': 8, 'openscore-lieder-camera': 1} | True (train.jsonl.before_fix) |
| stage1n-data-recipe.olimpic-syn.n2000 | olimpic-synthetic-norm:1 | kern | 1995 | 6 | 0.0030 | {'run': 5, 'file_in_page': 1} | {'olimpic-scanned-calib': 6} | True (train.jsonl.before_fix) |
| stage1n-data-recipe.olimpic-syn.n4000 | olimpic-synthetic-norm:1 | kern | 3991 | 10 | 0.0025 | {'run': 9, 'file_in_page': 1} | {'olimpic-scanned-calib': 10} | True (train.jsonl.before_fix) |

sum over 51 runs: 459558 lines selected, 1699 excluded

Line counts per set, v2a -> v2b (`data/datasets/<set>/leak_check_v2.json`, old file kept as `.v2a`): grandstaff 209 -> 156, olimpic-synthetic 162 -> 131, pdmx-piano 356 -> 315 (the -norm sets are identical). The merged `leak_check.json` files of the datasets still hold the v2a exclusions; they were not touched (training reads them).

## The 31 converted sources, rerun with v2b (`data/logs/leak_check_1103d.log`; manual exclusions re-applied; old files kept as `leak_check.json.v2a`)

| source | n_files | excluded v2a | excluded v2b | v2b-only | dropped by v2b |
|---|---|---|---|---|---|
| humdrum.org-afb95972 | 8470 | 2 | 2 | 0 | 0 |
| github.com-ef467553 | 68 | 68 | 68 | 0 | 0 |
| github.com-5d86e302 | 68 | 3 | 1 | 0 | 2 |
| github.com-7e8f1aeb | 19544 | 1 | 0 | 0 | 1 |
| norbeck.nu-3ec8c984 | 3431 | 2 | 2 | 0 | 0 |
| zenodo.org-27836d9a | 542 | 6 | 0 | 0 | 6 |
| zenodo.org-ea238335 | 13256 | 15 | 11 | 0 | 4 |
| pepi-frommelt-stiftung.li-a4712af2 | 170 | 14 | 2 | 0 | 12 |
| pepi-frommelt-stiftung.li-80913464 | 170 | 14 | 2 | 0 | 12 |
| github.com-6c86fc50 | 63 | 2 | 0 | 0 | 2 |
| musicatradicional.imf.csic.es-505417d5 | 2285 | 1 | 0 | 0 | 1 |
| github.com-147c4360 | 97 | 3 | 0 | 0 | 3 |
| github.com-dfdab85d | 658 | 32 | 32 | 0 | 0 |
| raw.githubusercontent.com-2f40d99e | 692 | 6 | 5 | 0 | 1 |
| raw.githubusercontent.com-a97bc468 | 542 | 6 | 0 | 0 | 6 |
| huggingface.co-5ec6145f | 87 | 15 | 0 | 0 | 15 |
| zenodo.org-c9e653af | 2116 | 18 | 0 | 0 | 18 |
| danbinaerin.com-d598873e | 97 | 3 | 0 | 0 | 3 |
| all 31 (sources not listed: 0 and 0) | 60601 | 211 | 125 | 0 | 86 |

A v2a file exists for all 31 sources. Not rerun: the audit's 43 real same-work files (their list was not saved), so the v2b recall on real files is not measured.
