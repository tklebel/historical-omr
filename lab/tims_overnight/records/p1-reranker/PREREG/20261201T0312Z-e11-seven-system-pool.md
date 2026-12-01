# E11: add two more diverse systems to the pool (hero1 greedy, homr e12 clean) — tuning only

Written before any E11 compute. E10 showed system diversity drives the pool reranker's gain. Two more legitimate systems have
stored tuning predictions: hero1.mix50.s0.step96000 greedy (LMX-plus target, MusicXML in runs/, tuning 0.1566) and homr
e12 clean (runs/homr-dec/epoch_12_18b5ef9f.n1396, homr-clean-s1-e12-full, tuning 0.1737; a different architecture).
Excluded: homr-main / homr-main588 (trained on our test songs, repo docs #44). Only tuning-tier page ids are read; no confirm file
is opened. hero1 SMB predictions cover 864 of 909 systems and homr e12 has none, so E11 is tuning-only (song CV).

## Construction
Each extra system contributes one candidate per line: its own MusicXML (label = pinned-scorer edits of that MusicXML vs the truth;
must reproduce the stored per-line results of eval/results/<model>/olimpic-scanned.tuning.json on every line, else stop).
Text features use the LMX obtained by linearising that MusicXML with the lmx package; bar table from the MusicXML (score_hyps
bar_lengths). Pinned distances between each extra candidate and every pool candidate (both directions) and between the two
extras; teacher-forced log-probs of the linearised LMX under the five models. Feature set = E4a's rebuilt over the 7-system pool
(membership of the extras as their own systems with rank 0; anchors = the five samebars picks + the two extra outputs).

## Hypothesis (falsifiable)
The 7-system pool reranker (E4a procedure, salts p1/p1b/p1c) beats the 7-system medoid (the #156 rule over the 7 anchors; ties
mv_s1, mv_s0, rc_s0, rc_s1, rc_s2, hero1, homr) by more than 0.005 on the tuning salt mean, all salts same sign, CI excludes zero
for p1, tuplet-free lines not worse. Secondary (reported): vs the 5-system E4a (salt mean 0.1133) — does adding systems help?

## Cost
CPU: ~2.8k candidate scorings, ~1396 x 2 x 40 x 2 pinned comparisons, LightGBM ~10 min. GPU: forced scoring of 2,792 short
sequences under 5 models (minutes on one free lab card, claimed in gpu_claims.jsonl).
