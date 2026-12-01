> Superseded 2026-12-01 by docs/DEMO.md: the model, table and numbers below are for the 40k quick-test model.

# Demo script, 3 minutes (hackathon 2026-12-01, 15:00 Vienna)

Built with the run musvit40k.ft.s1 (40,000 steps, quick test). When the hero model is ready, run `docs/demo_1201/REBUILD.sh <run_dir>`, then fill the last table row and the numbers marked FILL. Open `docs/demo_1201/page/page.html` on screen. Offline copy: `docs/demo_1201/fallback/printable.html` (one file, pictures inside, no network needed). The 3 SMB lines are only in the private copy `/data/nfs/datasets/historical-omr/shared/demo_1201/full/page_inline.html` (SMB data may not be redistributed).

## What to say

**0:00 The task.** "We teach a computer to read sheet music. The input is a photo of one line of a piano score. The output is the music as text. Then we turn the text back into a score and compare it with the true score. Our number is OMR-NED: the number of edits needed to fix the output, divided by the number of symbols. Zero is perfect."

**0:30 One example, picture, truth, prediction.** Open the card o0255 (the dirty scan). "Top: the scan. Middle: the true score, drawn again from the truth file. Bottom: what the model wrote, drawn the same way. Here the model gets most notes right, but it gets many note lengths wrong: 17 notes have half or double the right length. The score for this line is 0.52. I show it because it is a bad line." Then flip to o0930 (score 0.00, no error) and o0625 (tuplets lost, 0.22). "Some lines are perfect, some are not. We show both."

**1:15 Old scans with no true score.** Open crop05. "Here is a real old print from the Bavarian State Library. Nobody has a digital score for it, so we cannot give a number. You can judge by eye." Say what you see, for example that the model writes a plausible score with the right key. Do not call it right or wrong.

**1:45 The table.** Show the table below. "Numbers carry how many random starts we have. Our best single start is 0.175 on scanned lines, and the public program homr scores 0.202. But our two starts are 0.175 and 0.210, so the mean 0.192 is only a little under homr and two starts are too few to claim a win. We say: the same size of error, from a much simpler model."

**2:15 The one trust check, live.** Open the twin card under o0255. "For every scanned test line, OLiMPiC also has a clean drawn picture of the same music, with the same true score. We ran the same model on both. On this line the clean picture is read almost perfectly (0.03) and the scan is not (0.52), so the damage is in the picture, not in the music. Over the 6 demo lines the clean pictures score 0.148 and the scans 0.195; over all 1,392 twin lines the 40k model scores 0.126 on clean pictures against 0.175 on scans." If asked about o0625: "On this one the clean picture is worse (0.50 against 0.22): the twin is a check, not a rule."

**2:45 What comes next.** "Next: the hero training run, a bigger model with a richer output format, and then reinforcement learning on the best saved model. All numbers here are on our tuning data. The sealed test set is not touched."

## Table (slide-ready)

OMR-NED, lower is better. n = number of random starts of the model (one score each); lines = number of test lines. Tuning data only.

| model | scanned OLiMPiC tuning, 1,396 lines | SMB dev2, 909 systems | clean drawn twins of the OLiMPiC lines, 1,392 lines |
|---|---|---|---|
| homr 0.7.1 (public program) | 0.2016 (n=1) | not run | not run |
| round C: small model, scan damage plus 8,000 rendered lines, 256,000 steps | 0.2043 (n=3: 0.1967, 0.1998, 0.2164) | 0.1641 (n=1) | 0.1460 (n=3) |
| musvit40k.ft: ViT encoder, 40,000 steps, quick test | 0.2096 and 0.1752 (n=2) | 0.1348 and 0.1236 (n=2) | 0.1261 (n=1) |
| hero 1 best saved model | <filled 13:00Z> | <filled 13:00Z> | <filled 13:00Z> |

Sources: `data/eval/results/homr-0.7.1/`, `beat2.agerender`, `beat3.agerender`, `beat.agerender.drawn`, `musvit40k.ft`, harness hash 47ede4e5 for every row.

Sample on the page (not a result): 9 lines with a true score, 6 chosen by hand and 3 by a percentile rule; over all 9 lines the edits are 771 over 4,666 symbols = 0.165 (n=1 start, decoded one line at a time). Over the 6 OLiMPiC lines: 0.195. Over their 6 clean twins: 0.148. Over the 3 SMB lines: 0.075.

## The test beside the demo

Run `docs/demo_1201/REBUILD.sh <run_dir>` (about 1 minute on one free card). It decodes the 18 pictures again, scores them with the same musicdiff call as the evaluation, and rewrites the page. Two fresh decodes of the same run gave byte-identical pages (checked 2026-11-30). The per-line scores come from the line alone, not from the batch of 48 of the full evaluation, so a line can differ a little from its row in the full run (o0625: 0.22 here, 0.17 there; o1135: 0.24 here, 0.30 there; the other 13 scored pictures agree to 3 decimals; the twin of o0625 is 0.501 here and 0.497 there).

## Labels to keep on screen

- "Tuning-dev lines and unlabelled old scans. A sample, not a result. No claim of generalisation. Sealed test set not used."
- Pool crops: "Crops of library scans (Bavarian State Library, Public Domain Mark), no true score, no score. First system of three different pages, chosen by rule before decoding."
- OLiMPiC pictures: CC BY-SA, UFAL Charles University. SMB: CC-BY-NC-4.0, research use, not redistributed.

## Not to say

No claim over homr. No score for the old scans. No number for the hero model before it is filled in from the evaluation run.
