# README criteria, experimenter view (B)

Reader: someone who must run a new experiment on day one. Each criterion is a yes/no check. "Cold reader" = a person or cheap model who knows nothing of the project but has data access.

## Run it (commands, test, scoring)
1. The README holds, copy-pasteable, the full command chain for ONE existing row (decode, convert, score), with the working folder, the one-GPU step marked, and a note that commands write into the run folder (copy it first). A cold reader can run it without opening another file.
2. The scoring command is named once, with the no-ledger route for people who cannot write the shared ledger, and says who makes ledger rows (the owner).
3. The test set is named exactly once, in one sentence: OLiMPiC scanned, "tuning" part, 1,396 piano lines, one line per picture, and where it sits on disk. The confirm part (1,076 lines) and the sealed set are named as "do not look" with the reason.
4. The metric is defined in plain words (OMR-NED = edit distance to the true score, 0 perfect, lower is better) and the scoring-code hash (47ede4e5 today) is given with the rule that a score under another hash is not comparable. Check that README and STATE name the same hash.
5. The README says what to do first on day one: which issue label (`hackathon`), branch name pattern (`exp/<issue>-<name>`), and pull-request step. A cold reader names their first action in one line.

## The win rule
6. The win rule is stated once in full, in numbers: bar 0.2016 (homr 0.7.1), margin 0.020, mean of at least 3 starts at 0.1816 or lower, every start below 0.2016, paired song-level interval excludes zero; one start never claims a win; 5 starts for a claimed gain. Not "beats homr" without numbers.
7. The README says what a result is allowed to be called: n=1 is "under-powered, not a claim". Every number in the README has its n and unit beside it (no bare score in prose, the table, or captions).
8. Bar table per dataset: test set, metric, number, n, who holds it, scoring-code hash, and an explicit "audited / unaudited" mark. The unaudited ones are marked in the same row, not in a footnote. Check each number against the ledger or the generated block.
9. The bar table says whether the holder's training data contained our test songs (homr main branch rows: yes). A bar that is contaminated is labelled as such, so no one chases or cites it blindly.

## Rules that bind
10. A short "must not" block, near the top, in plain words: no upload to Hugging Face, no data out of the shared dataset folder, without the owner's word; lab GPUs belong to other people (ask first; only the named ones are free); nobody works in the owner's checkout; the three result parts (tuning/confirm/sealed) have different look-rules. Each line names its source file.
11. The experiment protocol is linked with the 3 things an experimenter must do before a GPU job: an issue with the section-5 fields, a run folder, a verdict in the section-12 form. Pointer to `docs/PROTOCOL.md` and `docs/RECIPE.md` (fixed recipe, seeds). The README does not copy the protocol.
12. It says who can do what without a GPU or cluster access, and that cluster jobs are queued by the owner (post the exact command in the issue).

## Where things go
13. Results: one sentence says where a finished run puts its numbers, where the ledger is (not in git), where saved weights live (shared dataset folder, unix group cs2, never in git), and which docs get a row (`docs/EXPERIMENTS.md`, issue). A newcomer can say where their result goes.
14. Access is explained once: unix group cs2, how to check (`id`), and what still works without it (tests, the 20-line sample).

## Content versus links
15. In the README: task, goal with date, ONE results table, bar per dataset, architecture in a short plain description (what goes in, what comes out, model names and sizes), data summary, the commands of criterion 1, the must-not block. Linked, not copied: full ledger (`docs/EXPERIMENTS.md`), full data sheet (`docs/DATA.md`), protocol, decisions, limitations, handoff. Every link target exists (run a path check).
16. One results table only, not tables A/B/C. Its columns are explained in one line above it (score, n, test set, hash, who). Rows that need a long caveat link to a review file instead of a paragraph in a cell.
17. Each dataset has one small example image with source and licence beside it; the image file exists and renders. Data section lists each dataset with size, source, licence and whether it is training or test data.

## Failure modes seen before (each must be checked)
18. Stale lines: no "is running" or "queued" claim without a date and a job id, and every such line matches the HANDOFF/STATE top block of the same day (earlier hand-over docs had to fix stale running lines after a cold read). Prefer links to the live file over restating status.
19. Jargon: none of gate, harness, pipeline, arm, cell, seed (say random start), baseline, checkpoint (say saved model), ablation, parity, artifact, pooled, lane, shard, probe, wave, unless explained in the same sentence. Every abbreviation (OMR, SMT, LMX, NED, n) is spelled out at first use. Earlier README lines like "damage S1b start 0" and "tuning-dev" are unexplained shorthand and fail.
20. Cold-read pass: at least 3 cold readers on a cheap model, told they have data access, each answer five questions from the README alone (what is the task, what is the bar and who holds it, which command scores a model, what wins, what must I not do). Pass means all agree with the facts. The README is under about 120 lines, and a declauding pass has been done after.
