# historical-omr

Reading old sheet music with a computer. Owner: Ruggero (GitHub `ruggsea`); ask him or write in your GitHub issue.

STATE.md, DECISIONS.md and HANDOFF.md are our lab working notes; paths in them are lab-internal. Every score below is OMR-NED (lower is better), made by one frozen scoring program (fingerprint 47ede4e5f495926e). Every score is one run unless the text gives another n.

## 1. The task

Optical music recognition (OMR): a program reads a picture of printed sheet music and writes the score as a computer file (MusicXML). Old scans are hard: yellow paper, uneven ink, tilted pages, old printing styles.

Our main test is the OLiMPiC scanned set: one system of piano music per picture (a line with a treble and a bass staff), 2,472 pictures with true scores. We use 1,396 of them, the "tuning" part, for development. Our models read one system at a time. They do not read whole pages yet.

<img src="docs/img/olimpic_scanned_line.png" width="520" alt="Scanned line of piano music: flats in the key signature, a right-hand melody with beams and a slur, bass chords, a line of song text above">

A test picture (OLiMPiC scanned, CC BY-SA, UFAL Charles University). The model must write it as a score.

## 2. The result so far

On 1,396 scanned piano lines used for development, three runs of our 50%-mix model score 0.157, 0.139 and 0.162 (lower is better) against 0.202 for homr 0.7.1. We added this mix and chose the training step while watching these lines, our originally planned runs had not met the target, and this is not yet a test on fresh data.

Words used below. "Hero 1" is the name of our big training run. A "start" is one training run that differs from the others only in the random seed. "50%-mix" means half of the training lines of each pass are OLiMPiC synthetic lines and half are our own drawn lines. "Planned runs" are the three starts we set up first, which used only 6% OLiMPiC lines; the target we had set for them before training was a mean of at most 0.1816. "Round C" is our earlier model, an SMT. The headline numbers are the greedy ones (the plain decode); the decode path of the talk adds beam search and a rerank (section 3). The best development numbers so far come from stacking three decode steps on the same models: averaged weights, rerank, a voice-block reset, then a per-line vote among the three starts (0.0897 on the 1,396 scanned lines, table in section 4; not audited, three decodes per line) and reads lower, see section 4.

Caveats that go with every number in this README:

- Selected on development lines. The 50% mix share and the step (96,000) were chosen on the same 1,396 lines. The confirm part (1,076 lines) has not been opened for this model. One unauthorised look at it happened on 2026-12-01 for an older model (round C with the bar-sum rerank, by a collaborator's agent); it is recorded in LIMITATIONS.md and the access ledger and is not used in any claim.
- Converter outside the scorer hash. Our output format (LMX-plus, see section 3) is turned into MusicXML by code that is not part of the frozen scorer. Without the added direction symbols the three-start mean is 0.158 instead of 0.1525.
- Rerank is one run each, and its rule was tuned on these lines.
- SMB dev2 is not called clean. Its exclusion files are older than the 2026-11-30 rebuild of the overlap check.
- The picture encoder was pretrained on IMSLP images. The OLiMPiC scans come from IMSLP, so exposure of the encoder to the test pictures is not excluded. The drawn twins (below) are the control: no crawl contains them.
- homr 0.7.1 was probably trained on our test songs (all 100 tuning songs are OpenScore Lieder works). Its 0.2016 is therefore not a clean comparison either.
- The audit of 2026-12-01 (a second Claude that had not seen the project) confirmed the three greedy numbers and corrected the wording (PASS WITH FIXES): the 50% mix was not the planned run and the step was chosen on these lines, which is why the sentence above calls this a development result. The reranked numbers are not audited.

## 3. The approach

The model is a picture-to-text network. An image encoder reads the picture and an 8-layer decoder writes the score as text, one word at a time.

- **Encoder:** MuSViT, a ViT-B/16 (85 million parameters, a vision transformer) pretrained on 9.7 million IMSLP page images. We fine-tune it, learning rate 2e-5. Weights are CC BY-NC-SA.
- **Decoder:** 8 layers, learning rate 1e-4, constant. Input height 256 px, batch 16.
- **Target text:** LMX-plus. LMX is a one-line text version of MusicXML, for example `measure key:fifths:-1 clef:G2 staff:1 clef:F4 staff:2 D4 voice:1 quarter`. LMX-plus adds symbols for directions such as dynamics and hairpins (`ops/relabel_lmxplus.py`, `train/lmxplus_target.py`).
- **Training lines:** pictures drawn by computer from digital scores, each with its true score. The 50% mix trains on 8,219 OLiMPiC synthetic lines and 8,219 of our own drawn lines (16,438 lines in all). The planned runs trained on 136,749 lines, of which 8,219 (6%) are OLiMPiC synthetic.
- **Old damage:** the drawn pictures are damaged to look scanned (shifts, tilt, ink changes, paper texture; our implementation of the OLiMPiC paper's operation list, `--age olimpic`).
- **Step and starts:** weights kept every 32,000 steps. We pick step 96,000: it ties 128k on the three-start mean (0.1525), has lower SMB scores, and is the step where the rerank was run on all three starts (details in DECISIONS.md, 2026-12-01 07:00Z and 08:00Z). Three random starts (runs that differ only in the random seed): `hero1.mix50.s0`, `.s1`, `.s2`.
- **Decode:** greedy (one word at a time, the most likely), or beam 8 plus a bar-sum rerank: take the eight most likely readings and keep the one whose bars add up to the time signature. The talk and the demo use beam 8 plus rerank.

<img src="docs/img/damage_before_after.png" width="560" alt="Top: a clean drawn piano line. Bottom: the same line after our scan damage, with shifted ink, specks and a paper texture">

Top: a drawn line. Bottom: after our damage (the paper texture visibly tiles, a known flaw).

Earlier models: SMT (Sheet Music Transformer, 10.9 million parameters, from scratch) with a ConvNeXt encoder, "round C", 3 starts, 16,000 lines. Every run: [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md); settings: [docs/RECIPE.md](docs/RECIPE.md).

## 4. Results table

Our model: hero1.mix50 at step 96,000, three starts, one run each. Test sets:

- **OLiMPiC scanned tuning**, 1,396 real scanned lines. The main test.
- **SMB dev2**, 909 single systems cut from the development half of the [Sheet Music Benchmark](https://huggingface.co/datasets/PRAIG/SMB) (system level, not the page-level SMB table).
- **Drawn twins**, 1,392 lines: the OLiMPiC test music drawn cleanly by us, no scan. Control for exposure to the test pictures.

| model | OLiMPiC scanned (n=1,396) | SMB dev2 (n=909) | drawn twins (n=1,392) |
|---|---|---|---|
| ours, mix50 step 96k, greedy, start 0 / 1 / 2 | 0.1566 / 0.1390 / 0.1618 (mean 0.1525) | 0.1173 / 0.1070 / 0.1237 (mean 0.1160) | 0.1019 / 0.1011 / 0.1145 (mean 0.1058) |
| same, beam 8, start 0 / 1 / 2 | 0.1533 / 0.1411 / 0.1591 (mean 0.1512) | start 0 only: 0.1158 | start 0 only: 0.0997 |
| same, beam 8 + bar-sum rerank, start 0 / 1 / 2 | 0.1337 / 0.1186 / 0.1424 (mean 0.1316) | start 0 only: 0.1073 | start 0 only: 0.0829 |
| **best so far:** averaged weights (96k to 256k) + beam 8 rerank + voice reset, start 0 / 1 / 2 (development result, not audited) | 0.0948 / 0.0937 / 0.0982 (mean 0.0955) | 0.0807 / 0.0859 / 0.0827 (mean 0.0831) | 0.0677 / 0.0698 / 0.0679 (mean 0.0685) |
| **best decoding approach:** the same, then per line the output of the three starts closest to the other two (3 decodes per line; one system, one number; development result, not audited) | 0.0897 | 0.0805 | 0.0656 |
| ours, 6% share runs (the planned ones), step 256k, their last point, start 0 / 1 / 2 | 0.2075 / 0.1994 / 0.2325 (mean 0.2131) | 0.1151 / 0.1031 / 0.1261 (mean 0.1148) | 0.1003 / 0.0940 / 0.1154 (mean 0.1032) |
| ours, round C (SMT), 3 starts | mean 0.2043 (0.1967, 0.1998, 0.2164) | start 0 only: 0.1641 | start 0 only: 0.1372 |
| ours, MuSViT 40,000-step quick test, 2 starts | 0.2096 and 0.1752 (previous best of ours before the 50% mix) | 0.1348 and 0.1236 | 0.1261 (start 1) |
| [homr](https://github.com/liebharc/homr) 0.7.1, public program, 1 run | 0.2016 (1 of 1,396 crashed and counts 1.0) | 0.2668 (our run, 909 of 909 answered) | not scored |
| [copista-28m](https://huggingface.co/kobimusic/copista-28m), as released, 1 run | 0.2841 | 0.1518 | not scored |

Reading the table:

- On the main test, the 50% mix is clearly below homr 0.7.1 on every start, greedy or reranked. The 6% share runs, which we planned first, stood at 0.2131 at their 256k point (later points 0.23 to 0.25, scored until 09:00Z) and do not reach the 0.1816 target we set before training. The mix, not more training, made the difference: the mix runs at 32,000 steps were already at 0.22.
- Later steps do not help in a clear way. The three-start mean at 128k is 0.1525, at 160k 0.1577, at 192k 0.1481. The curve is flat inside the noise between checkpoints (swings of 0.02 to 0.05 on single starts). That is why we keep step 96,000, where the rerank was run on all three starts.
- Beam search alone changes nothing (within 0.002). Against greedy, the rerank gains 0.019 to 0.023 on every start (0.0229, 0.0204, 0.0194). It is tuned on the same lines, so treat 0.1316 as a development number.
- The SMB dev2 and drawn-twin scores of the planned runs are as good as those of the mix. The planned runs read other real scans and clean drawings well but not the OLiMPiC scans. A lab debug report (DECISIONS.md, 2026-12-01 00:05Z) ranks the training mix (6% OLiMPiC share) as the likely cause, supported but not proven.
- Page level (a staff cutter from homr in front of our line reader, start 0, one run): OpenScore Lieder development pages 0.1117 (24 pages, round C 0.1968), MusiCorpus validation pages 0.7936 (198 handwritten pages). Quartets development pages 0.8652 (82 pages): four parts do not fit the piano format, shown for honesty.
- Tuplets (triplets and similar) are still the largest single error: 55% of the OLiMPiC error of the pick ([docs/reviews/error_atlas_1130.md](docs/reviews/error_atlas_1130.md)).

Sources (lab paths, which outsiders cannot open; the numbers are copied from them): `data/eval/results/hero1.mix50.s{0,1,2}.step96000[.beam8|.beam8rerank]/`, `hero1.musvitplus.s{0,1,2}.step256000/`, DECISIONS.md entries of 2026-12-01 (05:04Z, 07:00Z, 08:00Z). Slide table for the talk: [docs/MORNING_KIT_1201.md](docs/MORNING_KIT_1201.md), section 5.

## 5. How we measure

- **Score:** OMR-NED. The edits (insert, delete, change of a symbol) that turn the answer into the true score, divided by the number of symbols in both scores together. 0 is perfect. The scoring code is `eval/harness.py`, frozen; its fingerprint is 47ede4e5f495926e. Never edit it: a score under another fingerprint cannot be compared.
- **Score to compare with:** homr 0.7.1 scores 0.2016 on the OLiMPiC scanned tuning part (confirm part 0.2049). The target we set before the hero run: mean of 3 starts at most 0.1816 (the score of homr 0.7.1 minus a margin of 0.020), every start below 0.2016, and the 95% interval of the gain (resampling songs) excluding zero. Rule: [docs/RECIPE.md](docs/RECIPE.md).
- **Splits:** "tuning" (to choose models), "confirm" (opened once per final model), "sealed" (the other collections, opened once at the end). Lieder and Quartets camera are development sets since 2026-11-30 and have been looked at.
- **Audit:** a second Claude that had never seen the project recomputes the number from the raw outputs and tries to break it. The 05:10Z audit of the pick is in DECISIONS.md.
- Never compare with numbers from other papers (other metrics): [docs/RESULTS_AND_RUNBOOK.md](docs/RESULTS_AND_RUNBOOK.md) note N5.
- Older results table with every earlier model and its audit state: [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md); opponents and formats: [docs/OPPONENTS_AND_FORMATS.md](docs/OPPONENTS_AND_FORMATS.md).

## 6. The data

The data is not in git. It sits in a lab folder (`/data/nfs/datasets/historical-omr`, unix group `cs2`) that outsiders cannot reach; ask Ruggero. Several sets there are non-commercial or sealed and are never published. Details, sizes, licences: [docs/DATA.md](docs/DATA.md). Counts below: audited 2026-11-30 (cold, sonnet), see [docs/AUDITS.md](docs/AUDITS.md).

| set | lines or pages | role |
|---|---|---|
| OLiMPiC synthetic ([OLiMPiC](https://github.com/ufal/olimpic-icdar24)) | 14,390 lines | training; the 50% mix uses 8,219 |
| our drawn set (MuseScore and Verovio, leak check applied) | 156,290 lines (128,571 after the leak check; not reconciled with the folder, LIMITATIONS.md L-2026-11-11-a); 136,749 lines in the planned runs with OLiMPiC | training |
| [GrandStaff](https://huggingface.co/datasets/PRAIG/grandstaff-grandstaff-multimodal) | 41,598 lines | training (earlier runs) |
| OLiMPiC scanned tuning | 1,396 lines | development test, main number |
| OLiMPiC scanned confirm | 1,076 lines | opened once per final model; not opened for ours |
| SMB dev2 | 909 systems | development test, system level |
| OLiMPiC drawn twins | 1,392 lines | control, clean drawings of the test music |
| OpenScore Lieder / Quartets camera, development part | 24 / 82 pages | page-level development |
| MusiCorpus validation | 198 handwritten pages | page-level development |
| Polish scores 112, MusiCorpus test 309, CollabScore 172, Lieder test, Quartets test | pages | sealed |
| old scans with no true score (Bavarian State Library, Internet Archive, Moravian Library) | about 330,500 images | only the paper texture (449 patches) and looking; never trained on |

Examples:

<img src="docs/img/olimpic_synthetic_line.png" width="330" alt="Clean drawn piano line, OLiMPiC synthetic"> <img src="docs/img/grandstaff_line.png" width="240" alt="Clean drawn piano line from GrandStaff">

OLiMPiC synthetic (training) and GrandStaff (training). The scanned example is in section 1. Old scans, no true score: [docs/img/bsb_pool_page.jpg](docs/img/bsb_pool_page.jpg) (Bavarian State Library, Public Domain Mark). The OLiMPiC drawn twins and SMB have no picture here: the twins are the clean drawing of the same music as the scanned lines, and SMB is non-commercial, so we do not republish its images. Sealed sets have no picture on purpose. Licences: note N8 in [docs/RESULTS_AND_RUNBOOK.md](docs/RESULTS_AND_RUNBOOK.md).

<img src="docs/img/prediction_vs_truth.png" width="520" alt="Three panels: a scanned line of piano music, the true score engraved, and the model's score engraved; the model wrote three eighth rests where the true score has quarter rests">

A score near 0.2 from an earlier model (round C, page o0097): scan, true score, answer. 36 edits over 208 symbols = 0.173.

## 7. How to run it

Before you start, you need: Linux; Python 3.12 and `uv` (the package tool, `pip install uv`); for decoding one NVIDIA GPU with 24 GB of memory and a CUDA 12 driver, for training an 80 GB card; about 20 GB of disk for the data sets and 1 GB per saved model. Without a lab account you can run the tests and the 20-line sample check below; the data sets and the model weights sit in the lab folder named in section 6 and need a `cs2` group account, which Ruggero grants (open an issue on this repository and say who you are).

```
git clone https://github.com/ruggsea/historical-omr.git && cd historical-omr
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install --index-strategy unsafe-best-match -r requirements.txt   # two package indexes carry the same package
python ops/score_sample.py samples/olimpic_scanned_20     # OMR-NED 0.1344 on 20 lines; a setup check, not a result
ln -s /data/nfs/datasets/historical-omr data              # lab account only (group cs2): the shared data, read-only
```

The LMX scorer runs through the interpreter named in `LMX_PYTHON`. The one checked in under `data/tools/lmxenv` points into a home folder, so make a private copy of the lmxenv interpreter and set `LMX_PYTHON` to it.

Decode and score a saved model (RUN is a run folder with `last.pt` or a kept `step_N.pt` and its `manifest.json`; MODEL_NAME is a label you choose; the last number is the random start):

```
CUDA_VISIBLE_DEVICES=0 python train/predict_smt.py decode RUN olimpic-scanned tuning                       # greedy
CUDA_VISIBLE_DEVICES=0 OMR_DECODE_BEAM=8 python train/predict_smt.py decode RUN olimpic-scanned tuning     # beam 8
python train/predict_smt.py score RUN olimpic-scanned tuning MODEL_NAME 0                                    # frozen scorer
```

Other sets: `smb-dev2`, `olimpic-drawn`. The result file lands in `data/eval/results/MODEL_NAME/<set>.tuning.json`. Use `systemd-run --user --scope -p MemoryMax=10G` in front of a scoring job. The weights of the pick, start 0, are in `/data/nfs/datasets/historical-omr/shared/demo_1201/runs/hero1.mix50.s0.step96000` (lab only; its predictions are under `/data/nfs/datasets/historical-omr/runs/hero1.mix50.s0.step96000/pred/`). Beam 8 plus bar-sum rerank, then score, in one command (`ops/rerank.sh`; RUN is a folder under `train/runs/` with `last.pt` and `manifest.json`; the last number is the card): `ops/rerank.sh RUN olimpic-scanned 3`. It writes `train/runs/RUN.beam8/` and `train/runs/RUN.beam8rerank/` and the result files `data/eval/results/RUN.beam8rerank/<set>.tuning.json`. `ops/hero_decode.sh RUN` does the three sets on three cards. This is the code (ops/beam_nbest.py, ops/beam_rerank.py) that produced the `hero1.mix50.s*.step96000.beam8rerank` numbers above; `docs/DEMO.md` shows it on the pick.

- Pick up an earlier experiment: find its row in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md); it names the GitHub issue, and the saved model sits in `data/models/linz_runs/<run>/`.
- Start a new experiment: open a GitHub issue from the template (`.github/ISSUE_TEMPLATE/experiment-issue.md`) before any GPU job, work on branch `exp/<issue>-<name>`, follow [docs/PROTOCOL.md](docs/PROTOCOL.md).
- No GPU, no account: you can run the sample check and read the code and notes. Real work needs the lab account.
- Cost (our runs, one H100 card each): a MuSViT run measured 6.8 steps per second on one H100 (the 40k quick test), so 96,000 steps is about 4 hours per start (inferred; the planned runs took longer because of queue time). GPUs: training runs on MUSICA (the Austrian national cluster), free idle queue. Ruggero submits jobs; post the exact command in your issue. The lab GPUs belong to other people: ask first.

## 8. Rules

- Never edit `eval/harness.py` (the scoring code).
- Open the confirm and sealed test parts once, for a final model only.
- No upload of data or models to Hugging Face. No weights, saved models or logs in git.
- Every number carries its n. A claim of being better than homr 0.7.1 needs the rule in section 5 and an audit by someone other than the author.

## When you are stuck

Open an issue on this repository; that is also how to reach Ruggero (`ruggsea`). The order to read: this README; then [STATE.md](STATE.md) top block (what runs now and the single next step); then [DECISIONS.md](DECISIONS.md) (grep it for the model or set name you are stuck on: every decision has its time and reason); then [LIMITATIONS.md](LIMITATIONS.md) (every known limit and every leak). Project milestones: M5 means a model of ours beats every reproduced comparison program on the confirmation part of OLiMPiC; M6 means the sealed test set is opened once and the claim table is written and audited. "Not called clean" for a set means the check that none of its pieces also appear in our training text is older than the latest rebuild of the training data; the numbers are real, the leak check is not current.

## More

[HANDOFF.md](HANDOFF.md) (what runs now), [STATE.md](STATE.md) (plan), [DECISIONS.md](DECISIONS.md), [LIMITATIONS.md](LIMITATIONS.md), [docs/HACKATHON.md](docs/HACKATHON.md) (tasks and issues), [docs/OPPONENTS_AND_FORMATS.md](docs/OPPONENTS_AND_FORMATS.md). Licence: code MIT ([LICENSE](LICENSE)); data keeps its own licence. MuSViT weights are CC BY-NC-SA, so a model that uses them is non-commercial.
