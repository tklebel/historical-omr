# Review of Hussam's decoder work and experiments to run on top of it (2026-12-01)

Written 2026-12-01 about 09:00Z (date -u) for Ruggero's 09:20Z question: "review what Hussam did about the decoder, if there is any experiment to run on top of the Hussam decoder". Worker brief from historical-omr-dd. No GPU used, no result file changed.

How to read the numbers. Every number has a source path. VERIFIED = I read it in the file named. ISSUE = only in an issue comment, not re-read in a file. INFERRED = my arithmetic or estimate. Scorer for all rows: OMR-NED, greedy decode unless said, frozen scorer (hash 47ede4e5f495926e for our rows; Hussam scores through the same `eval.harness._ned` path and reproduced a stored row first, #142 comment 23:50Z). LMX-plus to MusicXML converter sits outside the hash. Lower is better. Sets: OLiMPiC scanned tuning 1,396 lines (314 with a tuplet, 1,082 without), drawn twins of the same lines 1,392, SMB dev2 909 systems.

Hussam's score files: `/data/nfs/hussam/textdec/runs/<run>/score_tuning.json` (OLiMPiC), `score_olimpic-drawn.json`, `score_smb-dev2.json`. The picked model: `/data/nfs/ruggsea/historical-omr/data/eval/results/hero1.mix50.s{0,1,2}.step96000/`.

## 0. Short answer

1. Putting text-pretrained weights into the decoder did not help in any form tested: not at width 256, not at 512, not with 1,000 pictures, not with text co-training, not with a protected decoder. At width 512 and with few pictures it hurt (section 1.4, 1.6).
2. The one thing from his work that helps is the text decoder used as a scorer at decode time, on top of the bar-length rule we already adopted. It lowers OMR-NED by a further 0.004 to 0.008 on one start per arm, with weights tuned on the same lines (section 1.5). His test of whether this transfers to SMB dev2 and the drawn twins is decoded but not yet scored.
3. A fresh 512-wide decoder beat a fresh 256-wide decoder in both starts (0.158 against 0.1765 mean, OLiMPiC only, 40k steps). Hussam did not post this; it is in his score files (section 1.4). It is the best lead for a model change.
4. The picked model sits on a flat plateau: 15 checkpoints of three mix50 starts from 96k to 256k steps average 0.1532 with SD 0.0114. More steps will not help. Gains must come from decode, width or data.
5. Seven open items are listed in section 2. The first experiment I would run is E1 in section 4.

## 1. What Hussam ran, arm by arm

Common recipe of all picture runs of #142 and #155 (launcher `cell142.sh`, issue #142 comment 20:59Z): MuSViT encoder fine-tuned at 2e-5, decoder at 1e-4, LMX-plus target (205 tokens), old scan damage (`--age olimpic`), 40,000 steps, batch 16, height 256, code `hack/integration` 9bd83692. One start = one random seed. Pictures B = the 8,219 OLiMPiC synthetic lines. Set A = the 128,530 rendered lines (verovio and musescore, LMX-plus). The decoder is 8 layers, width 256 (5.4M parameters with cross-attention, #140 body; 3.3M of them trained on text, 147 tensors, #135). The picked model uses the same decoder shape.

### 1.1 Text pretraining of the decoder against pictures (#142, the three arms)

| arm | decoder start | pictures | s0 / s1 on OLiMPiC tuning | mean | tuplet lines s0 / s1 | other lines s0 / s1 |
|---|---|---|---|---|---|---|
| 1 | text of set A, 180k steps | B only (8,219) | 0.1727 / 0.1861 | 0.1794 | 0.3516 / 0.3949 | 0.0998 / 0.1014 |
| 3 | fresh | B only | 0.1770 / 0.1760 | 0.1765 | 0.3618 / 0.3749 | 0.1016 / 0.0948 |
| 2 | fresh | A + B (136,749, B is 6%) | 0.3550 / 0.3690 | 0.3620 | 0.5124 / 0.5238 | 0.2918 / 0.3100 |

Source: `runs/pretrain.a1.s{0,1}`, `a3.s{0,1}`, `a2.s{0,1}/score_tuning.json` (VERIFIED, n = 1,396 each, 0 missing).

| arm | drawn twins (n 1,392) s0 / s1 | SMB dev2 (n 909) s0 / s1 |
|---|---|---|
| 1 | 0.1181 / 0.1471 | 0.2114 / 0.2135 |
| 3 | 0.1316 / 0.1311 | 0.2218 / 0.1999 |
| 2 | 0.2023 / 0.2702 | 0.1957 / 0.4404 (n 908, one line failed conversion) |

Source: `score_olimpic-drawn.json`, `score_smb-dev2.json` (VERIFIED). Arm 2 hit the maximum output length on 21 to 40 drawn lines and 26 to 29 SMB lines; arms 1 and 3 on none.

What it answered: arm 1 against arm 3 (text pretraining against nothing, same pictures): gap -0.004 / +0.010 on OLiMPiC, -0.014 / +0.016 on drawn, -0.010 / +0.014 on SMB. The sign flips between starts on every set and every mean gap is 0.003 or less. No gain. Margin was 0.020.

What it did not answer: arm 1 against arm 2, the comparison the issue named. Arm 2 is confounded. In 40,000 steps at batch 16 each arm 2 line is seen 4.7 times and B only 6% of the time; arms 1 and 3 see each B line about 78 times (Hussam's arithmetic, ISSUE, #142 comment, INFERRED by him). Arm 3, with no set A, beats arm 2 by the same 0.18. So "text against pictures of the same scores" was never tested fairly. Hussam asked Ruggero which fair arm 2 to run (oversample B, or about 660,000 steps). No answer is recorded in the issue as of my read.

The nearest fair arm 2 we have is the picked model: hero1.mix50 gives B 50% of the data. At 96k steps it scores 0.1566 / 0.1390 / 0.1618 on OLiMPiC (mean 0.1525) and 0.1173 / 0.1070 / 0.1237 on SMB dev2 (`data/eval/results/hero1.mix50.s{0,1,2}.step96000/`, VERIFIED). That is better than arm 1 (0.1794, SMB 0.2125) but it has 2.4 times the steps and a different mix, so it is not matched. Direction only.

### 1.2 The chain before #142: contaminated text decoder (#135, #136)

Text-only training, all in `/data/nfs/hussam/textdec/runs/`.

| run | what | held-out loss | note |
|---|---|---|---|
| `20261130-omr-textdec-all-s0` | 3.3M decoder, plain LMX, 1,979,974 lines, 366M tokens | 0.6563 on 2,841 image-set lines at step 220,000 (ISSUE #135) | corpus not line-leak-checked, relabelled contaminated |
| `20261130-omr-textdec-16k-s0` | same decoder, 15,683 lines | 0.7534 (ISSUE #135) | image-set lines only, stands |
| `20261130-omr-textdec-clean-s0` | same, clean corpus 875,053 lines, 155.7M tokens | 0.6705 at step 330,000 (ISSUE #135) | not attached to a reader |
| `20261130-omr-textdec-bigclean-s0` | 25.4M decoder, 512/2048/8 layers/4 heads | 0.6077 at step 118,000 (ISSUE #135) | not attached to a reader |
| `20261130-omr-textdec-big-s0` | 38M shape (512, 12 layers, 8 heads), unfiltered corpus | 0.658 at step 12,000 | stopped, never used (#141 comment 20:20Z) |

Reader cells from the contaminated weights, plain LMX, 40k steps, OLiMPiC tuning (VERIFIED in `runs/*/score_tuning.json`):

| cell | encoder | decoder start | s0 / s1 | control s0 / s1 |
|---|---|---|---|---|
| `textmind40k` | ConvNeXt | all-s0 text | 0.4033 / 0.3817 | `ctrl40k` 0.4341 / 0.3986 |
| `text16k40k.s0` | ConvNeXt | 16k text | 0.4578 | `ctrl40k.s0` 0.4341 |
| `both40k` (Ruggero's session, Linz) | MuSViT ft | all-s0 text | 0.2377 / 0.2193 (ISSUE #142 comments) | `musvit40k.ft` 0.2096 / 0.1752 |
| `both40k` (Hussam, callisto) | MuSViT ft | all-s0 text | stopped at step 22,000, not scored (ISSUE #135) | `musvitft40k` 0.2062 / 0.1689 (VERIFIED) |

Reading: with the weak ConvNeXt eye the contaminated text decoder lowered the score by 0.031 and 0.017; with the strong MuSViT eye the Linz `both40k` pair is worse than its Linz control by 0.028 / 0.044 (the callisto control `musvitft40k` would give 0.031 / 0.050, but that crosses machines). The help at the weak eye can be memory of the test music (the corpus was contaminated), so it was not used for a decision. This is why the hero starts use a fresh decoder (D-2026-11-30-hack-h, DECISIONS.md line 925).

### 1.3 Frozen and unfrozen large decoder (#141, 38M)

Issue plan: 38M decoder (512 wide, 12 layers), three cells, big control, big text unfrozen, big text frozen, two starts each. What happened:
- The 38M shape was dropped on 2026-11-30 about 20:00Z. The decoder was changed to the shape `hack/integration` supports: 512 wide, 2,048 feed-forward, 8 layers, 4 heads, 25,415,864 parameters (#141 comment "Update: shape changed").
- `musvitbig40k.s0/s1` (fresh 512 decoder, plain LMX, MuSViT, mokosh 0 and 1) were started 20:38Z and stopped at step 5,200 of 40,000 when the design moved to LMX-plus (#142 comment 20:59Z). Manifests still read "running" and step 4,000 (`runs/musvitbig40k.s0/manifest.json`, VERIFIED stale). Not scored.
- `musvitbigmind40k` and the frozen-decoder cells were never started. `--freeze-decoder` passed a smoke test (219 loaded tensors unchanged after 200 steps) but is not in a scheduled cell (#141 comment 00:00Z).
- The nearest tests that were run: 512-wide arm 1 and 3 (1.4) and "frozen for 4,000 steps then unfrozen", variant 2a (1.6).

So the question "frozen or unfrozen large pretrained decoder" has no answer. Only the unfrozen 512-wide text decoder was tested, and it did not help (next section).

### 1.4 The 512-wide decoder (`pretrain512.*`, started 23:06Z)

| run | decoder | pictures | OLiMPiC tuning | tuplet / other | drawn | SMB dev2 | source |
|---|---|---|---|---|---|---|---|
| `pretrain512.a1.s0` | text, set A, 512 | B | 0.1731 | 0.2985 / 0.1210 | 0.1214 | 0.1902 | VERIFIED |
| `pretrain512.a1.s1` | same | B | 0.1971 | 0.3564 / 0.1318 | 0.1381 | 0.2026 | VERIFIED |
| `pretrain512.a3.s0` | fresh, 512 | B | **0.1665** | 0.3575 / 0.0883 | not scored | not scored | VERIFIED (file only) |
| `pretrain512.a3.s1` | fresh, 512 | B | **0.1496** | 0.3012 / 0.0867 | not scored | not scored | VERIFIED (file only) |
| (small twins) `pretrain.a3.s0 / s1` | fresh, 256 | B | 0.1770 / 0.1760 | 0.3618 / 0.3749, 0.1016 / 0.0948 | 0.1316 / 0.1311 | 0.2218 / 0.1999 | VERIFIED |

Findings:
- The two `pretrain512.a3` scores are in Hussam's score files (`runs/pretrain512.a3.s{0,1}/score_tuning.json`, manifest status "done" at step 40,000, host callisto, L40S) but I did not find them in any issue comment. The last #142 comment says the twins "are at step 28,000".
- Text pretraining at width 512 is worse than fresh: mean 0.1851 against 0.1580 (gap +0.027, both starts the same sign: +0.007 and +0.047). At width 256 it was +0.003.
- Fresh 512 against fresh 256, same pictures and steps: 0.1665 / 0.1496 against 0.1770 / 0.1760, so -0.011 and -0.026. Tuplet lines mean over four fresh-or-text 512 runs 0.3284 against 0.3708 for the four 256 runs (INFERRED from the table). Width helps the tuplet lines most.
- These 512 runs ran on L40S cards (callisto) while the 256 twins ran on Blackwell cards, and train loss reached 0.022 to 0.026 (78 views of each B line), so these are overfit-to-B runs. The SMB and drawn sets of the 512 fresh twins are not scored, so whether the 512 gain transfers is unknown.
- `pretrain512.a2.s0/s1` (512, A + B) were stopped at step 20,700 and 6,300 (freja, hel) to free cards (#142 comment 23:50Z; manifests stale "running", VERIFIED). Not scored.

At hero scale there is one comparison already: `hero1.musvitwide.s0` (width 512, 6% OLiMPiC mix, LMX-plus) against the three counted starts (width 256, same 6% mix), mean over the checkpoints 96k to 288k: wide 0.2131 (one start, 7 checkpoints), counted 0.2258 (three starts). Gap -0.013, inside one start's checkpoint SD of 0.018 to 0.023 (INFERRED from `data/eval/results/hero1.musvit{wide,plus}.s*.step*/olimpic-scanned.tuning*.json`). No width test exists on the 50% mix.

### 1.5 Decode-time re-ranking with the text decoder (#155 variant 3)

Beam 8 on `pretrain.a1.s0` and `pretrain.a3.s0`, candidates re-scored with the set-A text decoder. OLiMPiC tuning, n 1,396. Source: `/data/nfs/hussam/textdec/rerank/results/{a1,a3}.beam8.json` (VERIFIED; the cross-fitted rows are recomputed from the "halves" entries).

| decode | a1.s0 all / tuplet / other | a3.s0 all / tuplet / other |
|---|---|---|
| greedy | 0.1727 / 0.3516 / 0.0998 | 0.1770 / 0.3618 / 0.1016 |
| beam 8 top-1 | 0.1681 / 0.3395 / 0.0981 | 0.1763 / 0.3622 / 0.1006 |
| beam 8 + bar-length rule of #53 | 0.1568 / 0.3079 / 0.0948 | 0.1665 / 0.3397 / 0.0957 |
| beam 8 + text decoder, cross-fitted | 0.1512 / 0.2762 / 0.0991 | 0.1653 / 0.3299 / 0.0978 |
| beam 8 + text decoder + bar rule, cross-fitted | **0.1485** / 0.2747 / 0.0960 | **0.1629** / 0.3334 / 0.0931 |
| best of 8 by true score (upper bound) | 0.1303 / 0.2547 / 0.0787 | 0.1518 / 0.3150 / 0.0850 |

What it answered:
- The text decoder scorer adds to the bar rule: -0.0083 on a1.s0 and -0.0036 on a3.s0 (INFERRED from the rows). The a3 value is the fairer guide for our picked model, because a3 had a fresh reader decoder like ours. Nearly all the gain is on tuplet lines.
- The bar rule alone repeats at about half the size reported on round C (#53 round C n=3: -0.0239 greedy to rerank, VERIFIED in issue #53 text; here -0.016 and -0.011).
- A perfect picker among 8 candidates reaches 0.1303 and 0.1518; the real picker takes 0.024 of 0.042 on a1 (ISSUE). On tuplet lines even the oracle is 0.25 to 0.32, so for many tuplet lines no candidate has the right rhythm.

Limits stated by Hussam and checked: weights tuned on the tuning tier itself, halves split by page id not by song; no beam 4 or 16; intervals not corrected for several comparisons. Hidden differences I found: the file reports `beam_sec_per_line` 5.8 on both runs, the issue says 0.87 s per line. I cannot say which timing is right (see cost notes below). The score files for the full-set rows are labelled "[in-sample]"; the cross-fitted rows above are what the issue quotes.

Transfer test (not yet posted): `/data/nfs/hussam/textdec/rerank/transfer/frozen_weights.json` records weights frozen at 01:43Z before any transfer decode (lambda 0.2, length-normalised, mu 0 for "lm"; mu 0.5 same-bar-count for "lmbar"). N-best files exist for SMB dev2 and drawn twins for `pretrain.a1.s0/s1`, `a3.s0/s1` and `musvitft40k.s0/s1` and for OLiMPiC scanned of the second starts (`transfer/nbest/`, last written 02:05Z). No scored result file was in the folder at 08:57Z. NOT VERIFIED: any transfer number.

### 1.6 The other arm-1 variants (#155)

Baseline to beat: arm 1 mean 0.1794 on OLiMPiC tuning by 0.020 in both starts. All VERIFIED in `runs/<run>/score_tuning.json`.

| run | variant | OLiMPiC tuning | tuplet / other | answer |
|---|---|---|---|---|
| `cotrain.a1.s0` / `s1` | one set-A text step after each picture step | 0.1825 / 0.1750 (mean 0.1788) | 0.4014 / 0.0943, 0.3679 / 0.0959 | no gain; text loss stayed 0.652 to 0.654 (ISSUE), so keeping the text skill alive does not help |
| `protect.freeze4k.a1.s0` | loaded tensors frozen first 4,000 steps | 0.1792 | 0.3637 / 0.1041 | no gain, one start |
| `protect.lr2e5.a1.s0` | loaded tensors at 2e-5 | 0.1787 | 0.3627 / 0.1039 | no gain, one start |
| `few1k.a1.s0` | 1,000 pictures, text decoder | 0.3415 | 0.5729 / 0.2490 | 0.060 worse than fresh |
| `few1k.a3.s0` | 1,000 pictures, fresh decoder | 0.2813 | 0.5053 / 0.1917 | the control for the row above |
| re-ranking | beam 8 + text scorer | see 1.5 | | helps, 0.004 to 0.008 on top of the bar rule |

The "overwriting" hypothesis of #155 (picture training erases what text taught) is not supported: neither keeping the text objective alive (co-training) nor shielding the weights (freeze, lower rate) moved the score. The few-pictures arm went the opposite way to the expectation. All variants here are one or two starts; seed spread is 0.013 for arm 1 on this set (two starts, ISSUE), the larger spread of 0.037 is for the MuSViT round C pair (#136).

Draft PR #159 (state DRAFT, `exp/155-arm1-extensions`, 1,406 lines added) holds the code. It says the two training patches have not been run together and CI has not run. Not tested: nothing there is wired to our scorer except `evalx.py`.

## 2. What stayed open or was not run

Cut short (cards released on 2026-11-30 to 12-01):
- `musvitbig40k.s0/s1` stopped at 5,200 of 40,000 (mokosh 0, 1). Never scored.
- `pretrain512.a2.s0/s1` stopped at 20,700 and 6,300 (hel 1, freja 1). Never scored.
- `20261130-omr-textdec-big-s0` (38M, unfiltered corpus) stopped at 12,000. Not used.
- Contaminated `both40k` pair on callisto stopped at 22,000 (ISSUE #135).
- The callisto (L40S) runs that finished: `pretrain512.a3.s0/s1`, `protect.freeze4k.a1.s0`. The 512 fresh twins have no SMB or drawn score.

Never run:
- Frozen pretrained decoder for the full picture training (#141 cells "big text frozen", "big text unfrozen" at 38M or 25M).
- The clean plain-LMX decoders (`textdec-clean-small` 0.6705, `textdec-clean-big` 0.6077) attached to any reader. Hussam notes them as "an extra arm" (#142 comment 21:10Z, #135). These two hold bucket (c): text-only scores that the pictures never show. Every positive claim for text pretraining rested on this extra music, but arm 1 only used set A (the lines the pictures also contain). Extra music is therefore untested in a reader.
- A fair arm 2 (#142), the 5-gram baseline, the shuffle check and the tuplet-line diagnostic (#135 "Not done").
- Variant 2a and 2b second starts, beam 4 and 16 (#155).
- The transfer of the text-decoder re-rank weights to SMB dev2 and the drawn twins (decoded 02:05Z, not scored).
- Everything on the pick: no text-trained decoder was ever loaded into a hero start, and no text scorer was applied to a hero checkpoint.

Gaps in the record (for Ruggero's session to fix): the `pretrain512.a3` scores are in files, not in the issue; manifests of stopped runs still say "running"; `textdec-all-s0` weights remain in use only as contaminated cells.

## 3. Facts about the pick that bound every experiment

- Picked: `hero1.mix50.s0` at step 96,000 (DECISIONS 08:00Z). MuSViT encoder fine-tuned, 8-layer width-256 decoder, LMX-plus, 50% OLiMPiC synthetic share, old scan damage. 94.0M parameters, 6.8 steps per second on a Linz H100 (#140 body, ISSUE).
- Three starts at 96k, greedy: OLiMPiC 0.1566 / 0.1390 / 0.1618 (mean 0.1525); SMB dev2 0.1173 / 0.1070 / 0.1237; drawn 0.1019 / 0.1011 / 0.1145. With beam 8 and bar-sum rerank: 0.1337 / 0.1186 / 0.1424, SMB dev2 0.1073 and drawn 0.0829 for start 0 only. Beam 8 alone on start 0: 0.1533, SMB 0.1158, drawn 0.0997. VERIFIED in `data/eval/results/hero1.mix50.s0.step96000*/`.
- Checkpoint noise: fifteen scored checkpoints of the three mix50 starts from 96k to 256k average 0.1532, SD 0.0114, range 0.1334 to 0.1712. Absolute change between consecutive 32k checkpoints of one start: mean 0.0121, median 0.0091, largest 0.0378 (12 pairs). INFERRED from `data/eval/results/hero1.mix50.s*.step*/olimpic-scanned.tuning*.json`. So 0.020 to 0.050 swings happen but the typical one is 0.01.
- Tuplets: on the pick, "tuplet lost" kinds are 3,987 + 1,221 of 9,550 wrong true notes on OLiMPiC, 54.5% (INFERRED from `docs/reviews/error_atlas_lines_1130.tsv`; the atlas section "Hero 1" gives the same counts). 30% of tuplet notes sit in tuplets the true score marks with no printed number (atlas, point 1). On the 314 tuplet lines the pick reads 0.3208 against 0.2785 for homr 0.7.1 (atlas).
- A line-level view: tuplet lines carry about 27% of the weight in the pooled OMR-NED (INFERRED: a1 tuplet-line change of 0.063 moves the pooled number 0.017, section 1.5).
- A model change needs 0.020 against its control in both starts (`docs/RECIPE.md`, issue #140). A decode rule uses the 0.005 margin of #53.

## 4. Experiments on top of Hussam's work

Ordered by expected gain per GPU hour. GPU hours are H100 hours unless stated. All estimates of gain are INFERRED and use the checkpoint SD above; none is a promise.

### E1. Text-decoder scorer added to the bar-sum rerank of the pick (decode only)
- **Hypothesis.** The text decoder lowers OMR-NED beyond the bar rule because it scores rhythm, which the pick's reader gets wrong on 55% of its errors. Hussam measured -0.0083 (a1) and -0.0036 (a3) beyond the bar rule at beam 8. The pick behaves like a3 (fresh decoder).
- **What changes.** Nothing is trained. Beam 8 n-best of `hero1.mix50.s0/s1/s2` at step 96,000. Scorer = Hussam's set-A decoder, small (`weights/setA-lmxplus-small-s0-step180000.pt`, held-out loss 0.6401) and big (`weights/setA-lmxplus-big-s0-step44000.pt`, 0.5988; never used as a scorer). Weights lambda and mu fixed from `rerank/transfer/frozen_weights.json`, not tuned on these lines. Code: `/data/nfs/hussam/textdec/rerank/` (`decode_nbest.py`, `rerank.py`) and our `ops/beam_nbest.py` / `ops/beam_rerank.py`.
- **Start.** The three picked checkpoints at step 96,000. No training.
- **GPU hours.** Decode OLiMPiC tuning, SMB dev2 and drawn for three starts: 3 x 3,697 lines. At 0.87 s per line (issue) that is 2.7 h; at 5.8 s per line (the file value) it is 18 h. Unknown which; run start 0 on OLiMPiC first and time it. If the pick's beam-8 n-best files from the beamrerank worker exist, only the scoring remains (under 0.5 h). I did not find where they are stored.
- **Measure.** OLiMPiC tuning (n 1,396; 314 tuplet lines) and SMB dev2 (n 909), frozen scorer, per start, paired against the same checkpoint's beam 8 + bar-sum rerank, with a song-bootstrap interval of the paired difference. Drawn twins as a third check.
- **Reading rule (written now, before any run).** Adopt the scorer if (a) the mean over three starts is lower than bar-sum alone by at least 0.005 on OLiMPiC tuning and at least 0.003 on SMB dev2, (b) no start is worse than bar-sum alone by more than 0.002 on either set, and (c) the song-bootstrap interval of the pooled paired gain on SMB dev2 excludes zero (SMB dev2 is the set the weights never saw). Otherwise drop the scorer. If Hussam's transfer scores arrive first and show no gain on SMB dev2 for his a1/a3 runs, skip this experiment.
- **Gain estimate.** 0.003 to 0.008 on OLiMPiC, about 0.004 on SMB dev2 if it transfers. The paired within-checkpoint comparison is far less noisy than the 0.01 to 0.04 checkpoint swing, because both arms read the same candidates; the bootstrap interval, not the checkpoint SD, is the yardstick. It cannot reach the 0.020 margin of a model change and should be reported as a decode rule.

### E2. Checkpoint averaging of the pick's own checkpoints (no training; not from Hussam's work)
- **Hypothesis.** The plateau is flat but each checkpoint is a noisy draw (SD 0.011). Averaging weights from neighbouring checkpoints of one start (96k, 128k, 160k, 192k) gives a model at or below the plateau mean without choosing a lucky step.
- **What changes.** Average the kept `step_*.pt` of each mix50 start on Linz (kept by `--keep-every 32000`; I did not verify that all four per start still exist, NOT VERIFIED). Decode greedy.
- **GPU hours.** Under 0.5: greedy is 0.053 s per line (issue #155, ISSUE), 3 starts x 3,697 lines = 0.6 h on the issue's number.
- **Measure.** OLiMPiC tuning, SMB dev2, drawn, per start, against that start's 96k and against the mean of its four checkpoints.
- **Reading rule.** Counts if the averaged model beats the mean of its own four single checkpoints by at least 0.005 on OLiMPiC in two of three starts and is not worse on SMB dev2 by more than 0.003. It does not count as beating the pick unless it also beats 0.1525 by 0.005 (the pick sits close to the plateau mean of 0.1532, so I expect this to be hard).
- **Gain estimate.** 0.00 to 0.01 against the pick. I put it second because it costs almost nothing and tells us whether the noise is removable. It is outside the brief's focus on his work and I list it only for value per hour.

### E3. Width 512 decoder on the pick's recipe (3 starts)
- **Hypothesis.** The fresh 512-wide decoder helped in both starts at 40k with B-only pictures (-0.011 and -0.026) and the tuplet lines most (mean 0.328 against 0.371). The picked 50% mix has never been run wide. One wide start on the 6% mix was 0.013 better than three narrow starts, inside noise.
- **What changes.** `--d-model 512 --dim-ff 2048` (flags in PR #139), everything else as `hero1.mix50` (fresh decoder, MuSViT at 2e-5, LMX-plus, 50% OLiMPiC share, old damage).
- **Start.** From step 0, three starts (seeds 0 to 2), checkpoints every 32k to 128k.
- **GPU hours.** 94M model at 6.8 steps per second gives 3.9 h per 96k steps. The wide model has about 110M parameters (#140), so I expect 5 to 6 h per start to 128k (INFERRED). Total 15 to 18 h, Linz idle queue (free; the 77-hour ledger no longer binds hero runs, D-2026-11-30-hack-i).
- **Measure.** OLiMPiC tuning with tuplet / other split, SMB dev2 and drawn, at 96k and 128k, against the same checkpoints of `hero1.mix50.s0/s1/s2` (96k: 0.1566 / 0.1390 / 0.1618; 128k: 0.1620 / 0.1334 / 0.1622).
- **Reading rule.** Model change: the mean over 3 starts x 2 checkpoints is lower than mix50's same six points (0.1525) by at least 0.010 on OLiMPiC tuning, and SMB dev2 is not worse by more than 0.003, and at least two of three starts are lower at both checkpoints. If it is lower by 0.020 it is a win by the project margin.
- **Gain estimate.** 0.005 to 0.015, probability about one in three of reaching 0.010. The SE of the difference of two six-point means is about 0.007 if checkpoints were independent (INFERRED; they are not, so it is optimistic). This is the only experiment here that can reach a new model, so it is the one to put in the final run if E1 and E2 show nothing.

### E4. Wider beam, gated by the oracle (decode only)
- **Hypothesis.** The picker takes about half of what the candidate list holds (0.024 of 0.042 on a1, ISSUE). For the pick, the candidates may not hold the right tuplet rhythm. More candidates raise the bound; E1's scorer then spends it.
- **What changes.** Beam 16 and 32 on start 0 of the pick, OLiMPiC tuning only, same bar-sum rule, then with E1's scorer if E1 passed.
- **GPU hours.** Beam 8 costs 0.87 to 5.8 s per line (see E1); beam 32 about 2 to 4 times that. For 1,396 lines one start: 0.7 to 8 h (INFERRED). Run on the 314 tuplet lines first (0.15 to 1.8 h).
- **Gate (written before).** Compute the oracle (best of K by true score) at K = 8, 16, 32 on the 314 tuplet lines. Continue to the rerank only if the K = 32 oracle is at least 0.020 below the K = 8 oracle on the pooled OLiMPiC number. Otherwise stop: the candidates, not the picker, are the limit.
- **Reading rule.** After the gate, adopt K = 16 or 32 if reranked OMR-NED on the 1,396 lines is lower than K = 8 reranked by at least 0.005 on OLiMPiC and not worse on SMB dev2 by more than 0.002, on start 0; then confirm on starts 1 and 2.
- **Gain estimate.** 0.002 to 0.006. Beam 8 alone gave only 0.003 over greedy on the pick (0.1566 to 0.1533), so beam depth is not the lever; the rule is. Lowest value per hour, kept because Hussam's own table says "better candidates" is the next limit.

### E5. A rhythm scorer trained for the pick (needs E1 to pass first)
- **Hypothesis.** The set-A scorer was trained on set A, which the pick's pictures already contain. A scorer trained on bucket (c), the clean 875,053-line corpus, in LMX-plus, with tuplet bars oversampled, adds information the reader has not seen, aimed at the 55% of errors that are tuplets.
- **What changes.** Relabel the clean corpus to LMX-plus (`ops/relabel_lmxplus.py`, CPU, needs the plain-LMX source rows converted via MusicXML; not tested at this size), train the text decoder (`train/train_textdec.py`, small 340k steps at 0.011 s per step is about 1 h, big 128k steps at 0.058 s per step is about 2 h; both Hussam's measured speeds on Blackwell, ISSUE #135, #141), use it as the E1 scorer. Leak rule: bucket (a) must be 0 (`train/leak_check_lines.py` against the rebuilt `eval_grams.json`), as Hussam's clean corpus already did.
- **Start.** From scratch (text only). The pick is not retrained.
- **GPU hours.** 1 to 2 h training plus E1's decode (reuse the same n-best), so under 3 h added.
- **Measure.** E1's rule, now with the new scorer against the set-A scorer on the same n-best; the 314 tuplet lines reported alone.
- **Reading rule.** Counts if it beats the E1 scorer by at least 0.003 pooled on OLiMPiC tuning and by at least 0.010 on the 314 tuplet lines, with SMB dev2 not worse, in all three starts.
- **Gain estimate.** 0.00 to 0.005 over E1. The best argument is that text-only gains in all of Hussam's rows sit on tuplet lines (a1 0.3395 to 0.2762). The best argument against: arm 1 shows the decoder does not use extra text in the reader, so the scorer may not either. The conversion work is the real cost.

Considered and not recommended:
- Loading a text-pretrained decoder into the hero starts. Seven tests, no gain (sections 1.1, 1.4, 1.6), and negative at width 512 and with 1,000 pictures. Bucket (c) pretraining as a start is untested but has no support in Hussam's rows; E5 uses the same text where it has a chance, as a scorer.
- B-only continuation of the pick on the 8,219 OLiMPiC lines. Arm 3 reads 0.211 on SMB dev2 against 0.117 for the pick (VERIFIED), so the OLiMPiC gain would cost transfer.
- More steps. Plateau, SD 0.011, no trend from 96k to 256k.

### Order by expected gain per GPU hour (INFERRED)

| rank | experiment | GPU hours | expected gain on OLiMPiC tuning | gain per hour, rough |
|---|---|---|---|---|
| 1 | E2 averaging | under 0.5 | 0.00 to 0.01 | highest, but uncertain and not from his work |
| 2 | E1 text scorer | 0.5 to 18 (2.7 on the faster timing) | 0.003 to 0.008 | about 0.002 per hour on the faster timing |
| 3 | E5 trained scorer | under 3 added | 0 to 0.005 | about 0.001 |
| 4 | E3 width 512 | 15 to 18 | 0.005 to 0.015 | about 0.0006 |
| 5 | E4 wider beam | 0.15 to 8 | 0.002 to 0.006 | low and gated |

E1 is first among the ones that use his work. E2 ranks above it only on cost per hour. E3 has the largest absolute gain.

## 5. The one I would run first: E1

- It uses the only positive result in his work, a text scorer on top of the bar rule, and it needs no training and no change to the pick.
- It is cheap: three decodes and one scoring job per start, on a card that is free tonight.
- Its test is the one thing his own run has not shown: whether the weights tuned on OLiMPiC tuning transfer to SMB dev2. The reading rule makes SMB dev2 the deciding set.
- If it works it stacks on the bar rule already in the pick's decode path (0.1525 greedy to 0.1316 reranked) and can enter the 14:00Z talk as a decode rule, labelled as tuned on development lines.
- If Hussam's transfer scores land first and are negative, I would drop E1 and run E3 on Linz instead, because width is the only change with a clear direction in his files.

## 6. What I could not verify

- Where the n-best files of the pick's beam-8 decode are kept, and whether the kept checkpoints (`step_*.pt`) of the mix50 starts exist for averaging.
- Any transfer score of the text re-ranker on SMB dev2 or the drawn twins.
- The beam decode speed: 0.87 s per line (issue #155) against 5.8 s per line (`beam_sec_per_line` in the result file).
- The speed of the width-512 model on a Linz H100 (no measurement for MuSViT + 512 decoder at hero batch; the 6.8 steps per second is the 256-wide figure).
- Scores of `pretrain512.a3` on SMB dev2 and drawn: not computed.
- Card type: Hussam's runs are on Blackwell (arms 1 to 3), L40S (512 twins, 2a, 2b) and mixed hosts. The effect of card type is not tested; he states one L40S round C cell matched Linz within 0.007 (#155).
