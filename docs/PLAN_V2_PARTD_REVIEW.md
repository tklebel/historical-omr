# PLAN_v2 Part D — build-status review

Fact-gathering only. No training started, no GPU job submitted, no threshold or selection code touched,
no decision taken on which step runs next. Written 2026-10-16 ~01:00Z by the `historical-omr` worker.

Source read: `docs/PLAN_v2.md` **Part D** (lines 190–207, "Phases, gates, milestones"). Supporting
reads: Part A (G1–G12, lines 19–132), Part B (data engine, lines 133–181), Part D milestone text
(lines 190–206), `STATE.md`, `train/prereg/`, `ops/proofs.d/`, `gh issue list`, `git log`.

## 1. Steps Part D defines, with build status

Part D lists six phases. Its single line is:

> 0. **Infrastructure** — repo, G1–G12 built and each proven failing once. ✉ M0: "guarantees proven".
> 1. **Evaluation first** — harness frozen, all eval sets ingested + firewalled, baselines rerun through
>    the reproduction gate. ✉ M1: generated baseline table (who reproduced, who did not).
> 2. **Collect + standardise** — symbolic corpora, paired/calibration sets, then unlabelled sources one
>    canary at a time, within the 1 TB budget. ✉ M2: corpus card (pages per source/era/tier, survivors/GB,
>    leaks found and removed).
> 3. **Calibrate** — checker FAR/FRR per error type, teacher independence, tier noise, shortcut probes.
>    ✉ M3: calibration report (which automatic signals are trusted for what).
> 4. **Compare (small/medium, GSC1 4×H200)** — staged per G10: data recipe → target encoding → system vs
>    page → backbone (small from-scratch vs pretrained encoder vs open VLM) → ± encoder pretraining.
>    ✉ M4: winning recipe with curves and CIs.
> 5. **Scale** — winner at full data (GSC1 / Leonardo), self-training rounds (G8), render-reward RL from
>    the SFT checkpoint with a reward-hacking tripwire (G7), decoding tuned on tuning-dev only.
>    ✉ M5: first model that beats every reproduced baseline on confirmation-dev.
> 6. **Claim** — sealed test opened once; claim ledger generated (G11). ✉ M6: final generated claim.

Part D is a coarse road map, not a numbered task list. I expanded it into the buildable steps it
implies, and checked each against the repo.

| # | Step (from Part D) | Status | Evidence |
|---|---|---|---|
| 0a | Repo, folders, G1 store+ledger, G2 budget, G4 politeness, G12 heartbeat, each proven failing once | **BUILT + PROVEN** | `ingest/store.py`, `ingest/budget.py`, `ingest/polite.py`, `ops/heartbeat.py`; `ops/proofs.d/G1,G2,G4,G12.tsv`; M0 REACHED 2026-10-10 22:50Z (`STATE.md:419`) |
| 0b | G5 score IR + round-trip suite | **BUILT + PROVEN (unit)**; real-corpus round trip measured | `ir/score_ir.py`, `ir/roundtrip_report.py`; `data/reports/g5_roundtrip_music21corpus.md` (399 of 1,980 music21 files, 2026-10-10) |
| 0c | G6 **work-identity** key | **BUILT + PROVEN** | `firewall/keys.py`, `firewall/pool.py`; G6.tsv rows; pool builder drops eval works (23 PDMX rows dropped) |
| 0d | G6 **pHash (image near-duplicate)** key | **BUILT + PROVEN for same scan** | `firewall/image_check.py`; threshold recalibrated to 12 on real scans; re-run on 70,235-page pool: 0 leaks within 12 (`STATE.md` 2026-10-13 ~00:53Z) |
| 0e | G6 **image-embedding** key | **MEASURED, then EXCLUDED as a filter** | `firewall/embed_check.py`, `data/firewall/scan_vs_eval_emb.jsonl`. Median cosine 0.930, top 3 matches 0.985/0.984/0.981 all different music. Not used as a filter (DECISIONS 2026-10-13) |
| 0f | G6 **symbolic (interval n-gram)** key | **BUILT + PROVEN for symbolic sources; extended to pseudo-labels** | `firewall/keys.py`, `firewall/eval_grams.py` (737 eval answers), `ops/calibrate_sym.py` → `data/firewall/sym_calibration.json`; `train/select.py::symbolic_clear` with `PSEUDO_LABEL_SYM_THRESHOLD = 0.25`; G6.tsv + G8.tsv rows |
| 0g | G3 canary gates, G7 calibration measurement, G8 selection, G9 harness, G10 comparison rules, G11 claim ledger | **BUILT + PROVEN** | `ingest/canary.py`, `eval/calibrate.py`, `train/select.py`, `eval/harness.py`, `train/decide.py`, `eval/claims.py`; `ops/proofs.d/G3,G7,G8,G9,G10,G11.tsv`; M0 REACHED |
| 1a | Harness pinned (efficient-musicdiff), hash stamped | **BUILT** | `eval/harness.py::harness_hash`; results carry `harness_hash` + `gt_hash` |
| 1b | Non-gated eval sets ingested + firewalled | **PARTIAL** | Ingested and firewalled: OpenScore Lieder camera (64), Quartets camera (252), Polish (112), musicorpus-test (319). Plan Part C also lists IMSLP Piano (32), Mozarteum (101), OLiMPiC scanned (1,493), OSSQ-OMR, Sheet Music Benchmark (685), mensural sets — **not ingested** |
| 1c | Baselines rerun through the reproduction gate | **PARTIAL (CPU baselines only)** | `data/eval/results/`: audiveris-5.9.0, copista-28m-1.3.4, copista-2m-1.3.4, transcoda-59M-greedy, SMT++ (#22, not reproduced: 96.58 vs 80.16). LEGATO/Legato 2 blocked on HF gate (#18, #21) |
| 1d | M1 generated baseline table | **NOT COMPLETE** | `data/eval/CLAIMS.md`: 0 win, 0 tie, 0 loss, 2 not run, 1 no-competitor, of 3 cells. M1 email not sent (`STATE.md:593` "M1 email only when the generated baseline table is complete") |
| 2a | Symbolic corpora (PDMX, OpenScore, KernScores/Polish, Mutopia, GregoBase, Cantus) | **PARTIAL** | PDMX pool built (`data/pools/pdmx.jsonl`, 254,054 rows). Others: `registry/DATASETS_FINAL.md` frozen list, downloads in progress |
| 2b | Paired / calibration sets | **PARTIAL** | musicorpus-test sealed; calibration split of the human transcriptions for G7 **not built** (G7 currently measured on planted errors only) |
| 2c | Unlabelled sources, one canary at a time, within 1 TB budget | **IN PROGRESS** | Pool `scans.jsonl` 70,235 pages (bsb 23,950, IA 10,693, MZK 35,287, slub 305); 7 scan sources on disk; 128 GB used of 1 TB at 2026-10-16 |
| 2d | M2 corpus card | **NOT BUILT** | — |
| 3a | G7 checker FAR/FRR per error type on a real calibration set | **NOT BUILT on real data** | `eval/calibrate.py` exists and is proven on *planted* errors (`ops/proofs.d/G7.tsv`). Needs the Phase-1 calibration set (2b, not built) |
| 3b | Teacher independence (error correlation) | **NOT BUILT** | `train/select.py::independent_agreement` consumes a `teacher_corr` map; nothing measures it yet |
| 3c | Per-tier label noise, shortcut probes | **NOT BUILT** | — |
| 3d | M3 calibration report | **NOT BUILT** | — |
| 4a | Data-recipe arm | **UNBUILT** | `train/prereg/` is **empty**; no arm issue exists |
| 4b | Target-encoding arm | **UNBUILT** | same |
| 4c | System-vs-page arm | **UNBUILT** | same |
| 4d | Backbone arm (from-scratch vs pretrained vs open VLM) | **UNBUILT**; issue #23 written (Legato 2 reimplementation, licence-gated) | `gh issue 23` OPEN, "No GPU until a licence decision on the encoder" |
| 4e | ± encoder-pretraining arm | **UNBUILT** | same |
| 4f | M4 winning recipe | **UNBUILT** | — |
| 5a | Winner at full data | **UNBUILT** | — |
| 5b | Self-training rounds (G8) | **UNBUILT**, but the *selection machinery* it needs is BUILT | `train/select.py::select` + `symbolic_clear` proven; the **teacher-panel run itself** is unbuilt (no issue, no prereg) |
| 5c | Render-reward RL + reward-hacking tripwire | **UNBUILT** | — |
| 5d | Decoding tuned on tuning-dev | **UNBUILT** | — |
| 5e | M5 first model beating every reproduced baseline | **UNBUILT** | — |
| 6a | Sealed test opened once + claim ledger (G11) | **MACHINERY BUILT, phase unbuilt** | `eval/harness.py` sealed access (access counter, `sealed_access.jsonl`), `eval/claims.py` proven |

**One-line status:** Phase 0 (G1–G12) is built and proven; Phase 1 is partial (4 eval sets, CPU baselines
only, no complete table); Phase 2 is in progress (symbolic + unlabelled scans flowing); Phases 3–6 are
unbuilt. The Part-B **teacher panel** (the run plan the state file points at) sits at the Phase 2/5
boundary and is the nearest unbuilt step that needs a GPU.

## 2. Cost of each unbuilt step, using the plan's own numbers

PLAN_v2 Part D names no GPU-hour figures. The only per-step numbers in the project are:

- **Part D line 200** names the Phase-4 lane: GSC1, 4×H200. It gives no hours.
- **Part D line 202** names Phase 5 at "full data (GSC1 / Leonardo)" — no hours.
- **PLAN_v2 Part D line 200 / Part E**: Phase 4 is "small/medium" — i.e. deliberately cheap on the
  comparison lane; Phase 5 is the only stated step that goes to full scale.
- The only concrete GPU-hour figure anywhere in the repo is **issue #23** (Legato 2 reimplementation):
  "180 Nvidia L40 GPU-hours" (paper, App A.2) → **45 H100-h planning, range 33–72**; a full retrain with a
  second seed and tokeniser check ~100–200 H100-h. That is a *baseline reproduction*, not a Part-D step.
- Per-agent rules (`~/.pi/agent/AGENTS.md`, "Track compute"): every GPU job must log
  train tokens, generated tokens, GPU-hours, FLOPs (6·N·train + 2·N·forward), hardware into its manifest.

So the plan's own numbers put an explicit figure on **only one** GPU step (issue #23). Nothing in Part D
quantifies the teacher panel or the Phase-4 arms. Reported per step, costed where the plan gives a number:

| Unbuilt step | GPU cost (plan's own numbers) | Depends on |
|---|---|---|
| 1b remaining eval sets (IMSLP Piano, Mozarteum, OLiMPiC, OSSQ, SMB, mensural) | none stated — CPU/IO; SMB + Mozarteum gated (HF) | HF gate grants (#PRAIG/SMB, smtpp sets) — see gate count §3 |
| 1c GPU baselines (LEGATO, Legato 2, SMT++, rokot, oemer, homr, Zeus) | **issue #23: 45 H100-h planning, range 33–72** for the Legato-2 reimplementation; no figure for the others | HF access for LEGATO/legato-2 (#18, #21); licence decision for the Llama encoder (#23 §5) — **no GPU until Ruggero rules** |
| 1d M1 baseline table | none — CPU, generation from `eval/claims.py` | 1b + 1c complete |
| 2b calibration set + 2d corpus card | none — CPU | 2a, 2c |
| **3a–3d Phase 3 (calibrate)** | **none — CPU** by construction (FAR/FRR, correlation, shortcut probes on existing transcriptions) | Phase 1/2 data (2a, 2b) |
| 4a–4e Phase 4 arms | no per-arm number in the plan. Lanes named: **GSC1 4×H200**, "small/medium". By project rule each arm is a GitHub issue with a budget cap before any GPU | an experiment issue per the `experiment-issue` template (none filed); the target-encoding decision (G5 kern losses); `train/prereg/<stage>.json` (dir empty) |
| 4f M4 winner + 5a full data | no number in the plan; GSC1 / Leonardo | 4a–4e |
| **5b self-training / teacher panel** | no number in the plan. The plan puts it in Phase 5 ("Scale") and Part B item 4 names the teacher set (**LEGATO, rokot-omr-2b, Transcoda, SMT++**); the selection machinery (G8) is already built | teachers run as baselines first (1c); G7 teacher-correlation (3b); a preregistered issue (none exists) |
| 5c render-reward RL, 5d decoding, 5e M5 | no numbers in the plan | 4f, 5a |
| 6a claim | none — CPU | all above |

**The plan itself gives no GPU figure for the teacher panel**, which is the state file's guessed next
step. The one quantified, unbuilt GPU job is the Legato-2 reimplementation (issue #23, ~45 H100-h). Note
the asymmetry: the teacher panel needs LEGATO/SMT++ *transcriptions of the pool*, which are still gated,
so it is blocked on §3 and on G7 teacher-correlation, not just on a GPU slot.

## 3. Gate probe — current state

The repo's read-only gate check is `ops/hf_gate_probe.py` (asks for the headers of each repo's largest
file, never a card). Exact command per `STATE.md:726`, extended to the 9 repos tracked as of the 09:45Z
snapshot (`STATE.md:957`):

```
uv run python ops/hf_gate_probe.py \
  dataset:PRAIG/SMB model:guangyangmusic/legato-2 model:antoniorv6/smtpp_mozarteum \
  model:antoniorv6/smtpp_polish_scores dataset:PRAIG/JAZZMUS \
  dataset:PRAIG/Einsiedeln_staffLevel dataset:PRAIG/Salzinnes_staffLevel \
  dataset:PRAIG/Solesmes_staffLevel dataset:PRAIG/PrIMuS
```

**Result at 2026-10-16T00:56Z: 9 of 9 GATED.** Output pasted verbatim:

```
2026-10-16T00:56:31Z dataset:PRAIG/SMB GATED (data/test-00000-of-00001.parquet)
2026-10-16T00:56:33Z model:guangyangmusic/legato-2 GATED (model.safetensors)
2026-10-16T00:56:34Z model:antoniorv6/smtpp_mozarteum GATED (model.safetensors)
2026-10-16T00:56:35Z model:antoniorv6/smtpp_polish_scores GATED (model.safetensors)
2026-10-16T00:56:36Z dataset:PRAIG/JAZZMUS GATED (data/train-00000-of-00001.parquet)
2026-10-16T00:56:38Z dataset:PRAIG/Einsiedeln_staffLevel GATED (data/train-00000-of-00001.parquet)
2026-10-16T00:56:39Z dataset:PRAIG/Salzinnes_staffLevel GATED (data/train-00000-of-00001.parquet)
2026-10-16T00:56:40Z dataset:PRAIG/Solesmes_staffLevel GATED (data/train-00001-of-00002.parquet)
2026-10-16T00:56:42Z dataset:PRAIG/PrIMuS GATED (data/train-00000-of-00001.parquet)
```

Unchanged from the 09:45Z snapshot. `meta-llama/Llama-3.2-11B-Vision` is dropped (EU exclusion,
DECISIONS 2026-10-12), so it is not in the count. Consequence for Phase 4/5: the open-VLM and teacher
rows that need these weights cannot run; only CPU baselines and the already-ingested open sets can.

## 4. Recommendation (one line — the decision stays with the project)

**Build the calibration set (Phase 2b) next.** It is CPU-only, costs no GPU, and it is the one step that
unblocks Phase 3 (G7 FAR/FRR on real data, teacher independence 3b), which in turn gates both the teacher
panel (5b) and every Phase-4 arm — whereas the teacher panel itself is blocked by the HF gate (9 of 9
still GATED) and cannot run today, so a preregistered issue for it would sit idle.
