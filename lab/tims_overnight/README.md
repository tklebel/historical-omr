# Tim's overnight lab (2026-12-01): code and records

This folder answers the review in `docs/reviews/lab162_review_1201.md`, which asked for the voice-block reset and the pooled reranker as code, because `/data/nfs/tims` is not readable by the project account. The public log of the lab is issue #162 (pre-registration ledger, interim and morning summaries).

The lab ran 8 autonomous agents on Tim's server pippi, launched on Tim's sign-off. All numbers come from manifest scoring with the pinned scorer (efficient-musicdiff 646bef94, project converters), on OLiMPiC scanned **tuning** and SMB dev2 only. Confirm and sealed were never read. There are no ledger rows, and nothing is audited. The numbers come from heavy selection on tuning, so treat them as optimistic.

## 1. `voice_reset/`: voice-block reset (P7; the review's KEEP)

**What it does.** The LMX models (round C SMT, MuSViT, hero1) often predict a `<backup>` of the wrong size, so a whole voice starts early or late in its bar. The reset places every voice block (the notes between `<backup>`s) at the bar start. It replaces a mis-sized backup with one net move back to the bar start. Nothing else changes. Bars whose blocks already start at the bar start, and files the bar model cannot parse, are left as they are. It has no parameters. It reads only predicted MusicXML, never the truth.

**Files.** `voice_reset.py`, `xbar.py` and `rcmodel.py`, plain python 3, standard library only.

**Run.** `python voice_reset.py <in_dir> <out_dir> [workers]`. Every `<in_dir>/*.musicxml` is written to `<out_dir>/<same name>`, and a per-file status (`ok`, `unparsed`, `write_failed`, bars reset) is printed as JSON.

**Where it fits our code.** Run it on the MusicXML that `lmx_to_musicxml` / `lmxplus_to_musicxml` writes, before scoring. The converters themselves stay untouched, which keeps the harness hash.

**Reported effect (tuning; ISSUE numbers, from P7's generated tables in `records/p7-solver/results/`).**
- Round C greedy: -0.0216 (n=3); SMB -0.0145.
- MuSViT 40k: -0.0130 / -0.0086 (n=2).
- hero1 mix50 s0 step 96k greedy: 0.1566 -> 0.1431 (n=1); SMB -0.0112.
- Per-bar repair precision: 0.96-1.00.
- On top of the bar-sum rerank: hero1 step 224k (n=3, P2), 0.1367 -> 0.1275.

**Reproduction check.** P7 E9 / P8: round C s0 greedy tuning goes from 0.19666 to 0.179967. All 1,396 lines are identical across two independent implementations: this script, and `rcsolver.py` cursor mode, md5 63ad1d52.

## 2. `p1_pool/`: frozen pooled reranker (P1; the review's LATER)

Two frozen versions. Each has a `SPEC.md` (systems, checkpoints with md5, decoding, every setting), a single runner `run_pipeline.py` (stages: decode -> hyp stats -> reset -> extras -> candidates -> forced log-probs -> distances -> features -> rerank) and `code/`.

- **`final_pipeline/` (v1, clean).** Pool: round C x3 and MuSViT 40k x2 (beam 8 each), hero1 mix50 s0 step 96k greedy, and homr e12 with the clean nets. Song-level CV on tuning: reset arm 0.1002 (model md5 9c352d22), noreset 0.1047 (md5 59223ea9; passed every pre-registered rule). SMB about 0.087.
- **`final_pipeline_v2/`.** v1 plus P8's three fine-tuned round C models. Tuning reset 0.0896 (md5 1385787a), noreset 0.0938 (md5 7554415e); SMB reset 0.0813. **Chosen on tuning**: P8's data targets failure modes seen on tuning.
- **Not frozen.** v2 plus hero1 step-224k padded beams (P1 E20): tuning 0.0793, SMB 0.0804. Its rule was not met: every salt is lower, but the p1 interval crosses zero.

**Model files (weights, kept out of git).** `/data/nfs/datasets/historical-omr/external/tims_lab_p1_models/` (group cs2): `e14_reset.lgb.txt`, `e11c_noreset.lgb.txt`, `v2_reset.lgb.txt`, `v2_noreset.lgb.txt`. Their md5s match the SPEC files. The CV frames (pkl, 100-170 MB) stay on pippi.

**Not run on any held-out set.** The specs exist so the pipeline can be applied once to an untouched set, if and when Ruggero decides (the request is in #162). Paths inside the specs point at Tim's NFS area, where the checkpoints and envs live. To run elsewhere, copy the checkpoints named in the SPEC (md5 given) and adjust `--work` and the paths.

## 3. `records/`: what each project did

For every project (p1 to p8): `FINAL.md` (one page, generated), `STATUS.md`, every `PREREG/*.md`, and every generated `results.md` / `VERDICT.md`. Also `prereg_ledger.jsonl` (file, sha256, utc for each pre-registration) and the lab rules (`CLAUDE.md`, `INPUTS.md`), with Tim's cluster username redacted.

Verdict summary: issue #162, morning comment at 07:10Z and later comments.

## Caveats
- Nothing here is audited. Every number comes from the agents' own generated tables.
- MuSViT and hero1 use the MuSViT encoder (L-2026-11-30-musvit-contamination).
- Paths in scripts refer to Tim's NFS area and the shared dataset folder.
