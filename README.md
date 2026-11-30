# historical-omr

Reading old sheet music with a computer. Hackathon: 2026-11-30 to 2026-12-01. Owner: Ruggero (GitHub `ruggsea`); ask him or write in your GitHub issue. Intro slides: a private deck; ask Ruggero for the link.

STATE.md, DECISIONS.md and HANDOFF.md are our lab working notes; paths in them are lab-internal.

**Status.** The program to beat is [homr](https://github.com/liebharc/homr) 0.7.1: 0.2016 on our main test (lower is better, one run). No model of ours has shown it beats that. Warning: 0.2016 is the released homr model, and its training data probably contains our tuning songs (all 100 are OpenScore Lieder works, which homr trained on), so it may be harder to beat than a fair bar would be. Our best repeated result is 0.2043 (mean of 3 runs, 0.1967 to 0.2164, of the recipe scan damage plus 8,000 extra lines drawn by us; our run, not audited). It is not a win: the mean is above 0.1816 and one of the three runs is above 0.2016. The 0.0301 gain over scan damage alone (0.2344) is not a clean test of the drawn lines: these runs trained on 16,000 lines (8,000 OLiMPiC + 8,000 drawn), the others on 8,000, so it mixes more lines with drawn lines (notes: docs/reviews/round_c_notes.md). Our test set is scans of printed scores; no test of truly old prints with true scores exists yet. Hackathon, 2026-11-30: eight quick tests (40,000 steps, two starts each, issues #131 to #136) picked the next recipe; the one large change is a pretrained picture encoder, [MuSViT](https://huggingface.co/PRAIG/MuSViT) (ViT-B/16, trained by PRAIG on 9.7 million IMSLP pages), fine-tuned with our decoder: 0.2096 and 0.1752 after 40,000 steps on 16,000 lines, where the same recipe with our small encoder gives 0.3643 and 0.3897 at that step. That is a quick test, not a result for the table above. The run built on it (hero 1, issue #140: all 136,749 training lines, the LMX-plus output format, three starts, up to 1,000,000 steps with saved models scored every 32,000) starts tonight; its numbers land in the table when scored.

## 1. The task

Optical music recognition (OMR): a program reads a picture of printed sheet music and writes the score as a computer file (MusicXML). Old scans are hard: yellow paper, uneven ink, tilted pages, old printing styles. Our main test is the OLiMPiC scanned set: one system of piano music per picture (a line across the page with two staves; a staff is the five lines the notes sit on).

<img src="docs/img/olimpic_scanned_line.png" width="520" alt="Scanned line of piano music: flats in the key signature, a right-hand melody with beams and a slur, bass chords, a line of song text above"> <img src="docs/img/bsb_pool_page.jpg" width="330" alt="Old keyboard score page, grey scan with bound margin">

Left: a test picture (OLiMPiC scanned, CC BY-SA, UFAL Charles University); the model must write it as a score. Right: a real old page (Bavarian State Library, Public Domain Mark), which has no true score. Sources: note N8 in [docs/RESULTS_AND_RUNBOOK.md](docs/RESULTS_AND_RUNBOOK.md).

## 2. What we are doing

Goal: the best published result on old scans. The best released program we know is homr 0.7.1 (a staff finder plus a transformer, a neural network that writes its answer one word at a time). We want to beat it. We have few old scans with true scores, so we draw digital scores as pictures, damage them to look old, and train a small model on these pairs.

At the hackathon, take a task from the GitHub issues labelled `hackathon` ([docs/HACKATHON.md](docs/HACKATHON.md)). Open questions: why our chain with homr's transformer and our own retrained staff finder scores 0.3520 and with the released staff finder 0.1737 (cause unknown; a fault in our chain is as likely as a property of homr: 13 of 1,396 lines gave no output against 1); whether more drawn lines help; whether another model type does better.

## 3. How we get there

1. Draw training lines from digital scores (with MuseScore and Verovio, programs that draw scores). Drop every line that matches a test answer (the "leak check").
2. Damage the pictures: shifts, tilt, ink changes, a paper texture.
3. Train our model SMT (Sheet Music Transformer, 10.9 million parameters, from scratch): an image encoder feeds an 8-layer decoder that writes the score as LMX (a text version of MusicXML), one line of words such as `measure key:fifths:-1 clef:G2 staff:1 clef:F4 staff:2 D4 voice:1 quarter` (a measure, one flat, treble and bass clef, the note D4 as a quarter). Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
4. Decode (the model writes its answer for each test picture), convert to MusicXML, score with the frozen scoring code.
5. Repeat with 3 random starts (runs that differ only in the random seed). Test parts: "tuning" (to choose models), "confirm" (looked at once), "sealed" (once, at the end).

<img src="docs/img/damage_before_after.png" width="560" alt="Top: a clean drawn piano line. Bottom: the same line after our scan damage, with shifted ink, specks and a paper texture">

Top: a drawn line. Bottom: after our damage (the paper texture visibly tiles, a known flaw). Steps 1 to 4 are done for several recipes (every run: [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md); settings: [docs/RECIPE.md](docs/RECIPE.md)); open: more data, more training steps, other models.

## 4. Current results

Test: [OLiMPiC](https://github.com/ufal/olimpic-icdar24) scanned, "tuning" part, 1,396 piano lines. Score: OMR-NED, the edits (insert, delete, change of a symbol) that turn the answer into the true score, divided by the number of symbols in both scores together; 0 is perfect, lower is better, 0.20 is about 20 edits per 100 symbols of both scores together [N1]. n is the number of runs. All rows use scoring-code fingerprint 47ede4e5 (a short code of the scoring files; it changes if they change). Audit: someone other than the author re-checked the number. Clean: no part of the model saw our test songs. Only the homr retrain rows use the word (homr 0.7.1 itself and its released staff nets were trained on OpenScore Lieder, our test source: overlap expected, not measured per song); our SMT and 7B rows have 122 of 8,000 training lines that match a test answer [N2]. Epoch 12: the homr transformer after 12 of 35 epochs (an epoch is one pass over its training data); we continued from epoch 6 to 12 after reading the epoch-6 score on 200 tuning lines, so that is a tuning-set choice. The 35-epoch schedule and the choice to continue from epoch 6 to 12: DECISIONS.md D-2026-11-27-b and docs/RECIPE.md line 21; the epoch-12 scores: docs/reviews/homr_clean_full_number.md. Staff nets: two small networks in homr that find the staves before its transformer reads them. The first group is sorted by score; the homr retrains, whose staff nets may have seen our test songs, are listed last.

| model | OMR-NED | n | audit | counts? |
|---|---|---|---|---|
| ours: [SMT](https://github.com/antoniorv6/SMT), damage plus 8,000 lines drawn by us (on top of 8,000 OLiMPiC lines) | 0.2043, runs 0.1967, 0.1998, 0.2164 | 3 (mean) | our run, not audited | yes; not a win; the leak check of the 8,000 drawn lines is not reproduced here (its files are on the cluster); it used 16,000 training lines, the rows below 8,000 |
| ours: [SMT](https://github.com/antoniorv6/SMT), scan damage | 0.2344, runs 0.2249 to 0.2405 | 3 (mean) | audited 2026-11-28, with reservations [N3] | yes |
| ours: 7B vision-language model ([Qwen2.5-VL-7B](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct), 7 billion parameters, image and text) [N4] | 0.2436, runs 0.2303 to 0.2668 | 3 (mean) | not audited | yes; it trained 2,000 steps, the SMT 256,000 |
| Zeus ([OLiMPiC](https://github.com/ufal/olimpic-icdar24) authors), lenient re-score | 0.2494 | 1 | audited 2026-11-30 (cold, sonnet); see below | yes (one run only); lenient conversion is our current scoring [N5]; only the lenient file carries fingerprint 47ede4e5, the strict 0.2503 is under the old hash 6150e6e2 |
| ours: [SMT](https://github.com/antoniorv6/SMT), no damage | 0.2566, runs 0.2523 to 0.2617 | 3 (mean) | audited 2026-11-28, with reservations [N3] | yes |
| [copista-28m](https://huggingface.co/kobimusic/copista-28m) (kobimusic; [code](https://github.com/kobimusic/copisteria)), as released | 0.2841 | 1 | not audited | yes (one run only) |
| ours: [homr](https://github.com/liebharc/homr) transformer retrained, epoch 12, our own clean staff nets | 0.3520 | 1 | not audited | yes (one run only); our clean-net chain, cause of the high score unknown, possibly a fault of ours |
| ours: [homr](https://github.com/liebharc/homr) transformer retrained, epoch 12, released staff nets | 0.1737 | 1 | not audited | no: the released staff nets were trained on all OpenScore Lieder pages, our test source |
| [homr](https://github.com/liebharc/homr) 0.7.1, the program to beat (1 of 1,396 images crashed and counts as 1.0) | 0.2016 | 1 | audited 2026-11-30 (cold, sonnet); see below | no: probably trained on our test songs (all 100 tuning songs are OpenScore Lieder works, which homr trained on; overlap expected, not measured per song); still the bar of the win rule, but it may be harder than a fair bar |
| ours: [homr](https://github.com/liebharc/homr) transformer retrained, epoch 6, released staff nets | 0.2159 | 1 | not audited | no: same reason |
| [Transcoda](https://github.com/btrkeks/transcoda) 59M, as released, greedy decoding | 0.4991 | 1 | our run, audited 2026-11-30 (cold, sonnet); see below | no: it is built for whole pages and we gave it one line, so the number is not comparable; 4 of 1,396 outputs could not be converted and count 1.0 |
| [Audiveris](https://github.com/Audiveris/audiveris) 5.9.0, classic program | 0.7315 | 1 | our run, audited 2026-11-30 (cold, sonnet); see below | no: 307 of 1,396 got no answer (the program crashed; counted as 1.0); homr had 1 such case and Transcoda 4 converter failures, so the cause differs and the scoring rule is the same |
| [SMT++](https://github.com/antoniorv6/SMT-plusplus) [fp-grandstaff](https://huggingface.co/PRAIG/smt-fp-grandstaff) | not scored yet | - | - | no: its decoder is not working yet (5 of 1,396 lines decoded at 08:45Z) |

"Audited" means a second Claude that had never seen the project recomputed the number from the raw outputs and tried to break it. The two audited rows were checked on 2026-11-28 (record: [docs/reviews/tuning_table_audit_20261111.md](docs/reviews/tuning_table_audit_20261111.md)). The scores of homr (0.2016), Zeus (0.2494 lenient), Transcoda (0.4991) and Audiveris (0.7315) were audited cold (on sonnet) on 2026-11-30; summary: [docs/AUDITS.md](docs/AUDITS.md). Every score recomputes. One count derivation was wrong (253,661 was shown as scores with a file; right: 253,619; 253,661 is the pool of rows, 41 of them without a file) and was fixed. "Not audited" means nobody has done that yet; "our run" means we ran the model ourselves.

"Counts" means: scored on the same 1,396 lines with our scoring (fingerprint 47ede4e5), with almost every line answered (homr failed on 1 of 1,396), and with no known leak of our test songs into its training (apart from the 122 of 8,000 training lines in our SMT and 7B rows, see [N2]), so the number can be compared with the win rule below. A row that fails one of these does not count; the last column says which one. Rows that count come first, then rows that do not count, each group by score (lower is better). We keep every number and give the reason. Runs with no line in the score ledger (so not in this table): the first clean-PDMX run with 32,000 lines (n32000.s0, saved here, not rescored), a 7B re-decode with batch size 4 (0.2400, old fingerprint a54b911a), SMT++ (not scored), and runs erased as void (`DECISIONS.md`, D-2026-11-29-p). More rows are in [docs/RESULTS_AND_RUNBOOK.md](docs/RESULTS_AND_RUNBOOK.md) and are not repeated here: the homr main branch (0.1274 and 0.1248; trained on data that contains our test songs, so they would not count), copista-28m with changed input (0.2085, 0.2459), copista-2m (0.3116) and oemer (0.9108; 265 of 1,396 images failed, so it would not count).

The homr-retrained rows are our own claims until someone else audits them. Notes N1 to N9 (caveats, fingerprints, licences): [docs/RESULTS_AND_RUNBOOK.md](docs/RESULTS_AND_RUNBOOK.md). All rows: [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

A win: the mean of 3 random starts is 0.1816 or lower (the score to beat minus a margin of 0.020), every start is below 0.2016, and the 95% interval of the gain (resampling songs) excludes zero. Rule and margin: [docs/RECIPE.md](docs/RECIPE.md).

<img src="docs/img/prediction_vs_truth.png" width="520" alt="Three panels: a scanned line of piano music, the true score engraved, and the model's score engraved; the model wrote three eighth rests where the true score has quarter rests">

A score near 0.2: test page o0097, one run of our SMT. Top: scan. Middle: true score. Bottom: the model's answer; 36 edits (33 "wrong note" plus 3 "wrong flag/beam") over 208 symbols (102 in the true score plus 106 in the answer) = 0.173. Only three rests visibly differ; we did not check why the scorer counts 36 edits [N7].

### The score to beat on each test set

OMR-NED, lower is better, n=1, not audited, unless marked. The Lieder and MusiCorpus numbers use the older fingerprint a54b911a. Never compare with other papers' numbers (other metrics) [N5].

- OLiMPiC scanned, tuning (1,396 lines): 0.2016, homr 0.7.1. Confirm part (1,076 lines): 0.2049, same program; opened once per final model.
- [OpenScore Lieder](https://huggingface.co/datasets/guangyangmusic/OpenScore-Lieder) camera (64 song pages): 0.1826, [copista-2m](https://huggingface.co/kobimusic/copista-2m) [N6].
- [OpenScore String Quartets](https://huggingface.co/datasets/guangyangmusic/OpenScore-StringQuartets) camera (252 pages): 0.0900, copista-28m; our run matches its README (0.0865).
- [Polish scores](https://huggingface.co/datasets/btrkeks/polish-scores) (112 pages): 0.5240, Transcoda 59M on our scorer (its paper: 65.76 on another scale).
- [MusiCorpus](https://hdl.handle.net/20.500.12800/1-6147) test (309 handwritten pages): 0.8679, copista-28m. [CollabScore](https://github.com/collabscore/dataset) (172 pages): no number yet.
- [Sheet Music Benchmark](https://huggingface.co/datasets/PRAIG/SMB) (PRAIG, SMB), dev2 half cut to 909 single systems (`data/eval/smb-dev2`, made 2026-11-30, system level, not the page-level SMB table): no opponent number yet; our SMT with damage plus 8,000 drawn lines, start 0: 0.1641 (n=1, not audited). This is the second real-scan collection our models are scored on.

The Lieder, Quartets, Polish and MusiCorpus sets are whole pages. Our models read one system (a line of piano music) at a time, so they cannot be scored on those sets until a system finder is added; a line reader scores about 0.98 there (2026-11-30). Lieder and Quartets each have a development third (`data/eval/openscore-*-camera-dev`, split by song) opened 2026-11-30 for that future check; the other two thirds stay sealed.

## 5. What data we have

Counts of rows, lines and pages in this section: audited 2026-11-30 (cold, sonnet), see [docs/AUDITS.md](docs/AUDITS.md); the split of the old scans by library and the 4,866 gap in pdmx-piano are not audited.

Details, sizes, licences: [docs/DATA.md](docs/DATA.md). The data is not in git; it sits in a lab folder (`/data/nfs/datasets/historical-omr`, unix group `cs2`) that outsiders cannot reach; ask Ruggero. Several sets there are non-commercial or sealed and are never published.

1. Train: pictures drawn by computer from digital scores, each with the score it came from. [OLiMPiC](https://github.com/ufal/olimpic-icdar24) synthetic, 14,390 lines (we use 8,000); our drawn set, 156,290 lines (128,571 after the leak check; this count is not reconciled with the folder, `LIMITATIONS.md` L-2026-11-11-a); [GrandStaff](https://huggingface.co/datasets/PRAIG/grandstaff-grandstaff-multimodal), 41,598 lines. We damage them to look scanned.
2. Old scans with no digital score and no true score: 332,788 rows listed, about 330,500 distinct images [N9]; that none has a digital score is not checked (Bavarian State Library, Internet Archive, Moravian Library). Used today for the paper texture of the damage step (449 patches cut from blank margins of 141 pages of the Bavarian State Library) and to look at what models do. Never trained on, never scored.

![Five paper-texture patches: foxed, ruled, stained, dark, binding edge](docs/img/paper_patches_strip.png)

*5 of 449 paper-texture patches cut from blank margins; the aging step lays them under a drawn score. Source: Bavarian State Library, Public Domain Mark 1.0 (items bsb00011175, bsb00026290, bsb00009746, bsb00001497, bsb00002144; credits in docs/slides_src/CREDITS_pd.md). The scans are grey.*
3. Test: real scans with true scores, never trained on. OLiMPiC scanned, 2,472 lines: "tuning" 1,396 (to choose models) and "confirm" 1,076 (once per final model). "Sealed": the five other sets (OpenScore Lieder 64 pages, Quartets 252, Polish 112, MusiCorpus 309, CollabScore 172), opened once, at the end.

<img src="docs/img/olimpic_synthetic_line.png" width="330" alt="Clean drawn piano line"> <img src="docs/img/grandstaff_line.png" width="240" alt="Clean drawn piano line from GrandStaff">

OLiMPiC synthetic line (training), GrandStaff line. Licences: N8. The five sealed test sets (Lieder, Quartets, Polish, MusiCorpus, CollabScore) have no picture here on purpose: nobody looks at them.

## Start on day one

Needs Linux, `uv`, Python 3.12; decoding and training need a GPU.

```
git clone https://github.com/ruggsea/historical-omr.git && cd historical-omr
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install --index-strategy unsafe-best-match -r requirements.txt   # flag needed: two package indexes carry the same package
python ops/score_sample.py samples/olimpic_scanned_20     # OMR-NED 0.1344 on 20 lines; a setup check, not a result
ln -s /data/nfs/datasets/historical-omr data              # lab account only (group cs2; ask Ruggero): the shared data, read-only
```

- Pick up an earlier experiment: find its row in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md); it names the GitHub issue, and the saved model sits in `data/models/linz_runs/<run>/` (for example `beat2.agerender.s0`). Score it: `python train/predict_smt.py decode RUN olimpic-scanned tuning`, then `python train/predict_smt.py score RUN olimpic-scanned tuning MODEL_NAME 0` (MODEL_NAME is a label you choose, the last number the random start). Start commands: [docs/HACKATHON.md](docs/HACKATHON.md).
- Start a new experiment: open a GitHub issue from the template (`.github/ISSUE_TEMPLATE/experiment-issue.md`) before any GPU job, work on branch `exp/<issue>-<name>`, follow [docs/PROTOCOL.md](docs/PROTOCOL.md).
- No GPU, no account: you can run the sample check above and read the code and notes. Real work needs the lab account; ask Ruggero for it before you start.
- Cost of an experiment (our runs, one H100 card each, not audited): a 256,000-step SMT run takes 6 to 11 hours and 6.1 to 11.3 H100-hours (8.4 for our best recipe); 3 starts cost about 25 H100-hours, about 8.5 hours of waiting on 3 cards, plus queue time (0 to 22 hours seen). Time-limit stops and re-runs are not included. Table and job ids: [docs/COST_OF_RUNS.md](docs/COST_OF_RUNS.md).
- GPUs: our training runs on MUSICA (the Austrian national cluster), free idle queue. Ruggero submits jobs; post the exact command in your issue. The lab GPUs belong to other people: ask first.

## Rules

- Never edit `eval/harness.py` (the scoring code). Scores under another fingerprint cannot be compared.
- Open the confirm and sealed test parts once, for a final model only.
- No upload of data or models to Hugging Face. No weights, saved models or logs in git.
- Every number carries its n. A win needs the rule above and an audit by someone other than the author (today the project manager and Ruggero).

## More

[HANDOFF.md](HANDOFF.md) (what runs now), [STATE.md](STATE.md) (plan), [DECISIONS.md](DECISIONS.md), [LIMITATIONS.md](LIMITATIONS.md), [docs/OPPONENTS_AND_FORMATS.md](docs/OPPONENTS_AND_FORMATS.md) (homr, copista, Zeus, score formats). Licence: code MIT ([LICENSE](LICENSE)); data keeps its own licences; a model built on homr is AGPL-3.0 (a licence that forces sharing of changes).
