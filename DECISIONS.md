# DECISIONS

One line of context, the decision, who made it, and when. Newest last.

## 2026-10-11 Legato baselines (Ruggero, relayed by the manager)
- Legato 1 is skipped entirely. Its base, meta-llama/Llama-3.2-11B-Vision, refused us at 15:36Z ("403 You cannot access this model from your country"), because the Llama 3.2 multimodal licence excludes people based in the EU. Issue #18 is moot. No workaround will be tried.
- Legato 2 (guangyangmusic/legato-2): the HF request stays pending (filed 2026-10-11 06:31Z).
- Only copies the authors published or allow are acceptable; no unofficial re-uploads of gated files. Checked 2026-10-11 ~16:00Z through ops/probe.py:
  - github.com/guang-yng/legato has 0 releases and was last pushed 2026-09-28;
  - the authors' HF account holds legato-2 and legato-1.5, both manually gated;
  - the demo Space guangyangmusic/legato-demo loads guangyangmusic/legato (Legato 1), not Legato 2;
  - the author's site repo has no weights link (last commit 2026-10-09, NeurIPS 2026 acceptance note);
  - Zenodo search is disallowed by robots.txt for us, and ModelScope is not on our allowed hosts. Neither is searched.
  Result: no legitimate public copy found.
- If access does not come, reimplementing Legato 2 from its paper (arXiv 2607.05769) as our own baseline is acceptable. It is written up as a GitHub issue first: what the paper gives, compute cost, and the label "our reimplementation of Legato 2, not the authors' model".

## 2026-10-11 Download now, before the M1 baselines (Ruggero, relayed by the manager)
- Download everything in registry/DATASETS_FINAL.md marked downloadable today, without waiting for M1. The list is frozen: no more source hunting.
- Order: real scans with exact transcriptions first, then symbolic corpora, then unlabelled library scans.
- Rules unchanged:
  - the test firewall (eval pages never enter a training pool; checked when pools are built);
  - robots-aware fetching at 1 request/s per host;
  - storage reservations, with a pause at 80% of 1 TB;
  - the ledger, and a canary batch per library before its bulk download.
- Consequence: unlabelled library scans (~4.60M estimated pages) are stored as grey JPEG at reduced size and may not all fit under the 800 GB pause. If they do not, the sample is spread across libraries rather than taken from the first libraries reached.
- 2026-10-11 ~16:40Z FINDING, needs Ruggero: the Legato 2 paper (arXiv 2607.05769, App A.2) says "our VLM adopts the Llama-3.2-11B-Vision architecture. We retain the pre-trained vision encoder". So the authors' Legato 2 weights contain Meta's Llama 3.2 vision encoder. The EU exclusion that stopped Legato 1 applies to Legato 2 as well, whatever its Apache-2.0 tag says. Reimplementation plan filed as issue #23 (paper read in full; ~45 H100-h for the transcriber, range 33-72, inferred from "180 Nvidia L40 GPU hours"). No GPU until Ruggero rules.
- 2026-10-11 ~16:50Z DECISION (Ruggero, relayed by the manager): option (b) for Legato 2. If HF access is granted, run the authors' Legato 2 code and weights unmodified, as a research-only evaluation (scored on our eval sets with our scorer; no training on its outputs; no redistribution). His position as relayed: Meta's guidelines are not binding on us here. Until access comes, the bar is the paper's Table 1, shown as "published numbers" (one run each, arXiv 2607.05769). Option (c), the rebuild in issue #23, stays parked; no GPU for it.

## 2026-10-11 Track compute (Ruggero's rule in rules/research-process.md "Track compute", applied to this project by the manager)
- From the first GPU training job, each job logs: training tokens, generated tokens, GPU-hours, estimated FLOPs (6·N·train tokens + 2·N·forward tokens) and hardware. These go into its manifest.json, written by the job itself.
- RESULTS.md carries a compute table generated from those manifests (not typed by hand).
- CPU baseline reruns (Audiveris, SMT++, Transcoda) log wall-hours only.
- Before the first GPU job: add the fields to the manifest writer, plus a test that a manifest missing them is refused.
