# README criteria (merged from readers A, B and C), 2026-11-29

Sources: `readme_criteria_A.md` (sonnet, with repo), `_B.md` (sonnet, experimenter view), `_C.md` (sonnet, cold, no repo). Order from the Manager's brief of 11-29: the task, what we are doing, how we get there, current results, what data we have. Each item is yes or no. A README passes at 25 of 26 or better and no failed item 1-6. Human rules (Ruggero, via the Manager): simple English; docs-refresh skill; what a stranger needs on first read; every term explained once; numbers with n; nothing auto-generated.

## Must have (content)
1. Task in two sentences or fewer: input (picture of sheet music), output (the score as a file; name the format), and what goes wrong on old scans.
2. What we are doing and why, in plain words: goal and date, who the opponent is.
3. How we get there: a short numbered list of the steps (data, training, decoding, scoring), what is done, what is open.
4. Our architecture in one paragraph or one picture: what goes in, what comes out, encoder, decoder, size in parameters, trained from scratch or not. Link to `docs/ARCHITECTURE.md`.
5. ONE results table, all rows on the same test set, at most about 8 rows, with test set, metric, number, n (runs), who made it, audit mark in the row. Other numbers are linked, not repeated.
6. The bar to beat for each dataset: exact test set and part with item count, metric (lower or higher is better), number, n, holder (e.g. homr 0.7.1), audit mark in the same row. Rows whose number is not comparable say so.
7. The win rule in numbers, once (bar, margin, 3 starts, interval). A result with n=1 is never called a win.
8. What is not proven: no win; which numbers are one run; which are not audited (the epoch-12 homr numbers are our claims until the Manager audits them).
9. Data: each dataset once, with size and unit, role (train, tune, test, never open), licence, where it is. One small example picture per dataset where the licence allows, with source and licence, plus a line naming the datasets that have no picture and why.
10. Day-one path for an experimenter: how to get access (cs2 or not), setup, the scoring command for one saved model, how to pick up an earlier experiment (list, issue, run folder), how to start a new one (issue, branch name, protocol). Commands are copy-paste.
11. Rules that bind, in plain words, near the end of the file (no Hugging Face upload, GPU rules, test parts and when to open them, no weights or logs in git).

## Order and size
12. Sections come in the Manager's order and each has a heading a reader can find.
13. First screen (about 25 lines) holds the task, the goal and the bar with its number, so a reader who stops there knows where we stand.
14. At most about 150 lines and 1,500 words. Depth lives in linked files, each link labelled with what is behind it and each target exists in git.
15. No status that goes stale in days (running jobs, queue positions, hand-over notes): one pointer to the live file (`STATE.md`, `HANDOFF.md`).

## Language
16. Simple English, most sentences under 20 words, active voice, one idea each.
17. No unexplained jargon. Words banned unless explained in the same sentence: gate, harness, pipeline, arm, cell, seed (say random start), baseline, checkpoint (say saved model), ablation, parity, artifact, pooled, lane, shard, probe, wave. Every abbreviation (OMR, SMT, LMX, OMR-NED, n) is spelled out once.
18. No ticket numbers, run ids or job ids a newcomer cannot look up (an issue number is allowed when it is a link).
19. Metrics defined once in a sentence, with what a value means ("0.20 = 20 symbols in 100 wrong").
20. No filler: no "state of the art", "comprehensive", "robust", "leverage", no vague claim without a number, no aphorism endings, no triads of abstract nouns, no decorative bold, no emoji, no badges. A declauding pass was run after the last edit.

## Numbers and truth
21. Every number carries its metric, test set and n. Every number is typed by hand from a named source (ledger, baselines file, review file) and three numbers picked at random match it exactly.
22. No generated block in the README.
23. Every audit mark is true: "audited" only with a named audit file.

## Pictures and links
24. Images are small (each under about 300 KB), in git, render on GitHub with alt text and a one-line caption (source, licence, what it shows, expected output).
25. Links work and every deeper topic (data, experiments, recipe, architecture, protocol, limits, decisions, results in full, slides) has exactly one link.

## Cold-reader test (3 readers on sonnet who never saw the project; they read only the README and the files it links on request)
26. All six answers are right: (Q1) what is the task, what goes in and out; (Q2) how do I run an experiment or pick up an earlier one, first three steps; (Q3) what is the best number, on what, with what n, and what beats it; (Q4) what data exists and which pictures can I show; (Q5) where do I read about the architecture, the experiment list and the rules; (Q6) what is not yet proven. Words the reader had to look up: 2 or fewer. Readers also say "what would you ask the author".
