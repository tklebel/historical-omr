# Cold read of README.md, round 1, reader A

I read only README.md. I did not open the images or any linked file.

## 1. Answers to the six questions

**Q1 Task, input, output.** Input is a picture of one line of printed piano music (two staves, about four bars), possibly an old yellowed scan. Output is the score as MusicXML. The model must get every note, rest, clef, key and beam right. Inside the model the target is "LMX", a one-line word sequence, which is converted to MusicXML afterwards. Answered.

**Q2 First three steps to run or pick up an experiment.**
1. Clone, `uv venv --python 3.12`, `uv pip install ... -r requirements.txt`, symlink `data` to `/data/nfs/datasets/historical-omr`.
2. Run `python ops/score_sample.py samples/olimpic_scanned_20` and check that it prints 0.1344.
3. To pick up an earlier run: find the row in docs/EXPERIMENTS.md, take the GitHub issue and the folder `data/models/linz_runs/<run>/`, then run `train/predict_smt.py decode RUN olimpic-scanned tuning` and `... score RUN olimpic-scanned tuning MODEL_NAME 0`. For a new experiment: open an issue from the template, branch `exp/<issue>-<name>`, read PROTOCOL and RECIPE.
Partly answered. I do not know what RUN and MODEL_NAME look like, which GPU I may use, or how to reach "Ruggero" for cluster jobs. I cannot tell whether a hackathon participant has the `cs2` group. If not, I can only score 20 lines.

**Q3 Best number.** This is the question I cannot answer cleanly. The README gives three "best" numbers.
- Section 2 says "Our best single run is 0.1967 against 0.2016".
- The table has 0.1737 (homr transformer retrained, released staff nets), which is lower, but marked "not clean".
- The only fully clean number is 0.3520, which is far worse than homr.

The test set is OLiMPiC scanned, tuning part, 1,396 lines, and the metric is OMR-NED, where lower is better. The strongest published or released rival is homr 0.7.1 at 0.2016 (n=1). The best ours that is clean AND repeated is 0.2344 (SMT with scan damage, mean of 3). So what beats what depends on which row I trust, and the README does not state one headline. I would say: nothing of ours clean beats 0.2016, and the 0.1737 claim is unaudited. Partly answered, with a contradiction (see section 3).

**Q4 Data and which pictures may be shown.**
- Test: OLiMPiC scanned (CC BY-SA), OpenScore Lieder camera (64 pages, CC BY 4.0), OpenScore Quartets camera (252 pages, CC BY 4.0), Polish scores, MusiCorpus, CollabScore (no pictures shown because the licence is unknown or evaluation-only).
- Train: OLiMPiC synthetic (14,390 lines, 8,000 used), our own rendered set (156,290, 128,571 after the leak check), GrandStaff (41,598, MIT).
- Pool of 240,378 old pages with no true score, used for looking only.

Pictures I may show: the ones in the README, which have CC BY-SA, MIT, CC BY 4.0 or public domain licences. I may not show Polish, MusiCorpus or CollabScore pages. The data is not in git. Answered. I am not sure the OLiMPiC scanned test picture at the top has its licence line next to it (the caption block only covers the images further down).

**Q5 Where to read.** Architecture: docs/ARCHITECTURE.md. Experiment list: docs/EXPERIMENTS.md (and docs/RESULTS_AND_RUNBOOK.md, docs/HACKATHON.md for the task list). Rules: the "Rules" section in the README, then docs/RECIPE.md (win rule and fixed settings) and docs/PROTOCOL.md (how to run experiments). Answered.

**Q6 Not yet proven.** No model of ours has met the win rule: mean of 3 random starts at or below 0.1816, every start below 0.2016, and a song-level 95% interval excluding zero. The 0.1737 result is unaudited and not clean. Why clean staff nets are much worse (0.3520) is unknown. The confirm and sealed sets have not been opened for a final model. The model is not shown to work on real old scans beyond the test sets, since there are no true scores for the 240k pool. CollabScore has no number. Answered.

## 2. Words I had to guess or look up

- "The Manager" (capital M), first used under the table: who or what is that? A person, a role, a script? Never defined.
- "audited with reservations", "our claim", "no claim": what is the audit, who does it, what are the reservations?
- "OMR-NED": I could work out the definition from the sentence, but "number of edits ... divided by the number of symbols" does not say what an edit is (tree edit, token edit on LMX or MusicXML?).
- "SMT" (10.9 M parameters): never expanded in the README. I guessed Sheet Music Transformer.
- "LMX": explained as "one line of words", which is vague.
- "frozen scoring code (hash 47ede4e5)": hash of what file?
- "tuning part", "confirm part", "sealed set": I understood the intent only from section 3 step 5. The sealed size is never given.
- "staff nets", "released staff nets", "clean staff nets": the staff finder part of homr? Not explained.
- "released" vs "retrained by us, epoch 12": I do not know which parts of homr were retrained.
- "copista-28m", "copista-2m", "Zeus", "Transcoda 59M": models whose origin is not stated (docs/OPPONENTS_AND_FORMATS.md is linked only at the bottom).
- "homr main branch ... trained on our test songs": which songs, why are they ours?
- "leak check": I guessed: remove training lines matching test answers.
- "song-level 95% interval of the gain": a bootstrap over songs? Not said.
- "random start" is used for seed, fine. But "n" gets two meanings: number of runs (in the table) and number of pages or lines (in the data lists).
- "Linz" in `data/models/linz_runs/`: a cluster name? Meaning unknown.
- "lab folder", "group cs2", "free idle queue", "cluster": I do not know which cluster. I assume MUSICA-like, but the README does not name it.
- "tolerance we set" (Quartets): what tolerance?
- "OLiMPiC", "OpenScore", "BSB", "UFAL", "PRAIG": data source names, mostly guessable except OLiMPiC.

## 3. Confusion, disbelief, inconsistency, filler

1. **Headline contradiction.** Section 2: "no model of ours beats homr 0.7.1 yet. Our best single run is 0.1967 against 0.2016." Section 4 table: our row at 0.1737, below 0.2016. The 0.1737 row is flagged "not clean", but section 2 does not say so. A reader who only reads section 2 comes away with the wrong best number. Either say "best clean-ish" or "best unaudited claim" in section 2, or reconcile.
2. "That gap is too small to count (see 'A win' below)." 0.1967 vs 0.2016 is n=1 vs n=1, so it is not just small, it has no variance estimate at all. The reason given (margin) is fine, but the row "0.1967 ... not audited, no claim" is hard to read next to a "our claim, not audited" row. What is the difference between "no claim" and "our claim"?
3. **Audit labels in the table are not self-consistent.** The Quartets bar is called "audited" in the bullets ("so this one is audited"), but the paragraph says "All numbers ... not audited, unless marked". Fine, it is marked. But the audit argument is odd: 0.0900 versus 0.0865 in the copista README is a 4% relative difference, called a match "within the tolerance we set". I do not know the tolerance. It is also circular: "audited" because it matches the author's own number.
4. **Baseline values differ wildly across test sets.** copista-28m is 0.2841 on OLiMPiC, 0.0900 on Quartets, 0.8679 on MusiCorpus. That may be real, but the README gives no one-line explanation (printed vs camera vs handwritten) near the numbers, so it reads as noise.
5. **The 0.3520 "clean" row vs 0.1737.** A 2x gap from swapping the staff nets. "Why ... is not known" is honest, but it also means the 0.1737 result may be a leak artifact. The README tells me this in prose but the table puts 0.1737 near the top as if it were the headline. I do not trust the 0.1737 row.
6. **n=3 "mean" rows have no spread.** I want standard deviation or min/max per row, as the win rule needs "every start below 0.2016".
7. **Win margin.** "0.1816 or lower (the bar 0.2016 minus a margin of 0.020)": why 0.020? A one-line reason is missing.
8. **Task description mismatch.** Section 1 says the program must write "every note, rest, clef, key and beam correctly" but the metric is a normalised edit distance, so "20 symbols in 100 are wrong" is a loose reading. Fine, but "correctly" suggests exact match.
9. **Mixed units for "pages" vs "lines".** The tests are lines for OLiMPiC and pages for the others. The same metric is used on both. I do not know whether OMR-NED on a full page is comparable to OMR-NED on a line.
10. The "Polish scores" bullet: "Its own paper's number (65.76) uses another scorer" , with no unit. I cannot interpret 65.76.
11. Section 5 test list says "OpenScore ... camera". Are these real camera photos or simulated? Unclear.
12. Rules: "Open the confirm and sealed test parts only for a final model, once." But the bar list says confirm part is "Opened once per final model", and section 3 says "look once at a second test part". Three phrasings of the same rule, slightly different ("once", "once per final model").
13. Filler or noise: "Old scans are hard. The paper is yellow, the ink is uneven, the page is tilted" is fine. "Done: steps 1 to 4 for several recipes. Open: more rendered data, more steps, other models." is vague. "the intro slides (link follows)" is a placeholder left in the text. The title line "Owner: Ruggero (GitHub ruggsea)" is fine.
14. The section "The bar to beat on each test set" is dense: seven bullets, different metrics, different models. For a newcomer it competes with the main table.
15. The README says "Every number below comes from our own scoring" but one bullet quotes the copista README number 0.0865 and the Polish paper 65.76. These are given as comparisons, which is acceptable, but "every number below" is not literally true.
16. Section numbering: sections 1 to 5 are numbered, then "Start on day one", "Rules", "More" are not. This makes it look as if the practical part was added later.

## 4. What I would ask the author

1. What is the one number I should try to beat, on which set, and is it 0.2016 or something else? Is 0.1737 real?
2. What does "Manager" mean, and how long does an audit take? Can a hackathon team get a result audited in two days?
3. Do I have GPU access during the hackathon? Which machine, which queue, and who is "Ruggero" for job submission? Can I train with no lab account at all?
4. What do RUN and MODEL_NAME look like? Give one concrete example of each.
5. What is the baseline of effort: how long does a training run of SMT take on one GPU, and how much data is used?
6. What does SMT stand for, and what is "LMX" exactly?
7. Why are the clean staff nets so much worse? Is the staff finder the real bottleneck, so that my best use of two days is there?
8. Is CollabScore usable at all, and under what condition?
9. Is the sealed set accessible to me, or only to the owner?
10. Which items on docs/HACKATHON.md are the ones you most want done?
11. Does the 0.1344 on the 20-line sample match the full tuning score? How was the sample chosen?

## 5. Order and length

The README is about 107 lines, which is acceptable, but the order does not serve a newcomer.
- Move "Start on day one" (commands) up to right after section 2, or even directly after the one-paragraph task. A hackathon student wants to run something before reading five licence lines.
- Put the headline in one sentence at the top: "homr 0.7.1 scores 0.2016 on the tuning set; our best clean result is X; nothing meets the win rule yet." Right now that takes reading sections 2, 4 and "A win".
- Cut or move to a doc: the seven-bullet "bar on each test set" list (keep OLiMPiC tuning and confirm, link the rest); the long data licence and caption paragraph under the pictures; the "More" list of six files could be a short table.
- Merge "Rules" and the opening of "Start on day one"; the pick-up and new experiment bullets are the most important text and are buried under the data section.
- Keep the example image at the top; it helped. The three BSB, Lieder and Quartets page images are decoration for a student; I would drop them from the README or leave one.
- Define "Manager", "SMT", "LMX", "staff nets" in a small glossary of five lines.
- Replace "(link follows)" or delete it.

## 6. Marks (1 to 5)

| aspect | mark | reason |
|---|---|---|
| First-screen clarity | 3 | Task and example are clear, but the status is split across two contradictory numbers, and a hackathon date line is the only practical hook. |
| Trust in the numbers | 3 | Honest labels (n, audit, clean) raise trust, but the headline contradiction, no spread for n=3, undefined audit and tolerance lower it. I do not trust 0.1737. |
| Can I start in 10 minutes | 3 | The setup commands are concrete, but they need `/data/nfs`, group cs2 and a GPU. Without the lab account I can only score 20 lines, and RUN and MODEL_NAME are not shown. |
| Plain language | 3 | Mostly short, plain sentences, but undefined capitalised terms (Manager, SMT, LMX, staff nets, tuning, sealed) and the "claim, no claim, our claim" vocabulary make it hard. |
