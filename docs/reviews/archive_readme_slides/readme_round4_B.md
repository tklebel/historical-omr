# README cold read, round 4, reader B (science journalist)

## 1. What it does and claims (5 sentences)
1. The project trains a computer to read pictures of printed sheet music and write them out as a score file.
2. The aim is "the best published result on old scans", which means beating a released program called homr 0.7.1.
3. Real old scans with true scores are scarce, so the team draws digital scores, damages them to look old, and trains a small model on those.
4. By its own table, no model of theirs has shown it beats homr: the best repeated result is 0.2344 against 0.2016 for homr (lower is better).
5. It is a hackathon starter pack with a pass/fail rule for what counts as a win, not a finished result.

## 2. Proven and not proven
Proven, as I read it: homr scores 0.2016 on one test set (but one run, "not audited"). The team's own small model, run 3 times, scores 0.2344. Damaging the training pictures helps, going from 0.2566 to 0.2344, and the run ranges (0.2249 to 0.2405 vs 0.2523 to 0.2617) do not overlap. Even that is only "checked, with reservations [N3]", and I cannot see the reservations.

Not proven: any win over homr; anything on truly old prints ("no test of truly old prints with true scores exists yet"). The headline goal, "the best published result on old scans", is therefore not tested at all. The test set is scans of printed 20th-century-looking scores, not old prints. Also unclear: why the same homr transformer scores 0.3520 with the team's staff finder and 0.1737 with the released one. "why our clean staff nets are so much worse is unknown".

## 3. Numbers that look like wins, and the guards
- 0.1737 is the top row, lower than homr's 0.2016. Guard: "1", "not audited; not clean", and the line under the table calls them "our own claims". Good, but the row sits at the top of a table "sorted by score", so the eye lands on it first. Only "not clean" hints at the real problem, and I had to hunt for what "clean" means (it is defined in the paragraph above the table: no model saw the test songs [N2]). This is the biggest misreading risk: it suggests the test songs may have leaked into training.
- 0.1967 (8,000 extra drawn lines): guarded twice, "one run, no claim" and in the Status line "one run does not count". Strong.
- 0.1826 and 0.0900 in the "score to beat" list look great but belong to other test sets and other programs. The README says "Never compare with other papers' numbers" but 0.0900 next to 0.2016 invites comparison anyway.
- 0.0865 "our run matches its README" reads as a validation but is a different program's own claim.
- 0.1344 in the start section: labelled "a setup check, not a result". Fine.
- The explicit win rule (3 runs, mean 0.1816 or lower, margin 0.020, interval excludes zero, "One run never counts") is the best guard in the document.

## 4. Hard, jargon, or filler
- "OMR-NED, the edits (insert, delete, change of a symbol) that turn the answer into the true score, divided by the number of symbols in both scores together; 0 is perfect... 0.20 is about 20 edits per 100 symbols of both scores together [N1]". One long sentence, "both scores together" twice. A journalist cannot tell whether 0.20 is good.
- "scoring-code fingerprint 47ede4e5": meaningless to me, and it is not said why it matters (the Rules section says it later).
- "Staff nets: two small networks in homr that find the staves before its transformer reads them": three undefined terms in one line.
- "frozen scoring code", "leak check", "confirm", "sealed", "tuning part": no word on why there are three test parts until the end of step 5, and even there only half.
- "SMT (Sheet Music Transformer, 10.9 million parameters, from scratch): an image encoder feeds an 8-layer decoder that writes the score as LMX": jargon stack. The LMX example string `measure key:fifths:-1 clef:G2 ...` is a real help but the glossing is long.
- "7B vision-language model (7 billion parameters, image and text) [N4]": no idea what N4 hides.
- "Zeus (OLiMPiC authors), lenient re-score": what is lenient?
- "copista-28m (kobimusic)", "Transcoda 59M", "MusiCorpus", "CollabScore": names with no gloss. The "Polish scores ... 0.5240 ... (its paper: 65.76 on another scale)" and "MusiCorpus ... 0.8679" lines carry no explanation of whether these are bad.
- "1 of 1,396 images crashed and counts as 1.0": fine, but it is odd that the benchmark program crashes; says nothing about it.
- Ten pointers to N1-N9 and docs files: the main text leans on notes I am not reading. Filler-ish: "Hackathon: 2026-11-30 to 2026-12-01. Owner: Ruggero... Intro slides: link on request (a private Claude artifact...)" crowds the first line.
- The "Start on day one" section includes flags and a remark ("two package indexes carry the same package") that only a developer needs.
- "Details: ..." and "Sources: ..." lines are fine, not filler.

## 5. Order and pictures
Order (task, what we do, how, results, data, start) is easy to follow. The Status paragraph first is a strong move: the bad news comes up front. One break: section 2 says "Open questions" and section 4 explains the first one only through a table row, so I read the question before seeing its numbers. "Rules" after "Start" is fine.

Most helpful: `prediction_vs_truth.png` (scan, true score, model score). It shows the model works and what an error looks like, and the caption "do not read 0.17 as three errors" helps. It is the only picture that shows the output. Second: `damage_before_after.png`, because it shows the idea. The vertical tiling stripes are very visible and the caption admits it.

Least helpful: the strip of four small pictures in section 5 (`olimpic_synthetic_line`, `grandstaff_line`, `lieder_page`, `quartets_page`). They look near-identical, are too small to see anything, and the captions only name them. Also `bsb_pool_page.jpg` shows a page with "no true score", so it shows the goal but no result. Further, the "real old page" is a pale grey scan that looks quite clean to me; it does not look much harder than the test line. Note also that the README says the test is "old scans", but the main test line (`olimpic_scanned_line.png`) looks like a clean 20th-century print; that gap between the claim and the picture is not discussed.

## 6. What I would ask the author
1. Your goal is old scans, but no old test exists. How would you know you won? When will one exist?
2. Why is the top row (0.1737) "not clean"? Could the test songs have leaked into homr's training? If yes, is the number worth printing?
3. What exactly are the "reservations" of the audit [N3]?
4. Is 0.20 good? What would a human proofreader need to fix at 0.20, and what error rate is usable for a musician or a library?
5. Why did homr crash on one image, and does a crash score 1.0 for the other models too?
6. Why does the main model (0.2344) lose to the program that already exists? What is it for, then: better, cheaper, open licence?
7. What does "sealed" test protect against, and has it been opened?
8. Who audits, if the "auditors" are the project manager and the owner? That is not independent.
9. The hackathon is tomorrow: which one task should a newcomer take?

## 7. Marks (1-5)
- Clarity: 4. Good order, strong status block; the metric paragraph and the notes system cost a point.
- Honesty: 5. The bad news is first, one-run results are labelled, the win rule is strict. Only the table ordering flatters.
- Plain language: 3. Many undefined names and long jargon sentences; glosses exist but are packed.
- Pictures: 4. Three good, one strip of four that adds nothing.
