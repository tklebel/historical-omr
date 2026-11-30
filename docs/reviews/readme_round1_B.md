# Cold read, round 1, reader B (music librarian, README.md only; images not opened)

## 1. Answers from the README alone

**Q1 Task, input, output.** A program takes a picture of printed sheet music and writes the score as a MusicXML file. The test unit is one line of piano music (two staves, about four bars) per picture. Every note, rest, clef, key and beam must be right. Old scans (yellow paper, tilted, uneven ink) are the hard case. Answered.

**Q2 Run or pick up an experiment.** Clone, make a uv venv with Python 3.12, install requirements, symlink the lab data folder, run `ops/score_sample.py` (expect 0.1344 on 20 lines). To pick up an old one: find its row in docs/EXPERIMENTS.md, which gives a GitHub issue and a saved-model folder `data/models/linz_runs/<run>/`. Score with two `predict_smt.py` commands. For a new one: open a GitHub issue from the template before any GPU job, use branch `exp/<issue>-<name>`, follow PROTOCOL.md and RECIPE.md. Cluster jobs go through Ruggero. Partly answered: I cannot tell what a hackathon helper without a lab account can do beyond the 20-line CPU sample, and I do not know who "the Manager" is or how to reach Ruggero.

**Q3 Best number.** The bar is homr 0.7.1 at 0.2016, on the OLiMPiC scanned "tuning" part, 1,396 piano lines, n=1, not audited. What is below it: our SMT with damage plus 8,000 rendered lines, 0.1967 (n=1, "no claim"), and our retrained homr transformer, 0.1737 (n=1, not clean). The only fully clean number of ours is 0.3520, which is worse than the bar. The best audited-with-reservations number is 0.2344 (mean of 3). So: nothing legitimately beats 0.2016 yet. For a musician, 0.2016 means about 20 of every 100 symbols (notes, rests, clefs, accidentals, beams) in the output are wrong or missing compared with the true score. That is a lot: roughly one wrong symbol in every five, so a four-bar line would typically contain several errors, and a score would need heavy proofreading. I assume "symbol" counts every token, not only notes; the README does not say.

**Q4 Data and pictures.** Test with true scores: OLiMPiC scanned, OpenScore Lieder camera (64 pages), OpenScore Quartets camera (252), Polish scores, MusiCorpus, CollabScore. Training: OLiMPiC synthetic 14,390 lines (8,000 used), our own rendered set 156,290 (128,571 usable), GrandStaff 41,598. Old scans with no true score: 240,378 pages (BSB, Internet Archive, Moravian Library), used only for looking. Pictures may be shown where the licence allows: OLiMPiC (CC BY-SA), GrandStaff (MIT), the two OpenScore sets (CC BY 4.0), BSB (public domain). Not shown: Polish, MusiCorpus, CollabScore (licence unknown or evaluation only). The README does not say whether the OLiMPiC scanned test line at the top is shown under CC BY-SA; the caption is missing there. Answered with a gap.

**Q5 Where to read.** Architecture: docs/ARCHITECTURE.md. Experiments: docs/EXPERIMENTS.md, docs/RESULTS_AND_RUNBOOK.md, docs/HACKATHON.md (task list). Rules: the Rules section here, plus docs/PROTOCOL.md, docs/RECIPE.md, DECISIONS.md, LIMITATIONS.md. Formats and competitors: docs/OPPONENTS_AND_FORMATS.md. Answered.

**Q6 Not yet proven.** That any model of ours beats homr 0.7.1 (the gap 0.1967 vs 0.2016 is called too small); that the two homr-retrained numbers are real (not audited); why the clean staff nets are so much worse (0.3520 vs 0.1737, "not known"); that anything works on real old scans of other kinds (most bars are n=1, MusiCorpus and CollabScore have no bar at all); the confirm and sealed sets are not yet opened for our models. Answered.

## 2. Words and phrases I had to guess

- OMR-NED: guessed "normalized edit distance"; the README does explain it, but "edits" is not defined (insert/delete/replace of what?).
- SMT, 10.9 million parameters: no idea what SMT stands for. "Parameters" guessed as model size.
- "transformer", "vision-language model", "7B": guessed kinds of neural network; 7B = 7 billion.
- "staff finder", "staff nets", "released nets" vs "clean nets": guessed neural networks that find staves; "released" = published by the homr authors.
- "from scratch": guessed no pretraining.
- LMX: "the score written as one line of words". Guessed a text encoding of MusicXML.
- "epoch 12": guessed 12 passes over the training data.
- "random start / seed": explained, fine.
- "decode": guessed turning model output into text.
- "frozen scoring code (hash 47ede4e5)": guessed the scorer must never change; a hash is its fingerprint.
- "leak check", "drop every line that matches a test answer": guessed removing training data that duplicates test data.
- "tuning / confirm / sealed" parts: guessed dev / validation / final test. "Song-level 95% interval": guessed statistics over songs; I do not know what it means in practice.
- "the Manager", "audit", "audited with reservations", "our claim": guessed a person or role who checks results.
- "recipe": guessed a fixed training setup.
- "MuseScore, Verovio": I know them as notation engravers; fine.
- "camera" in "OpenScore Lieder camera": guessed these are photographed pages of the score.
- "AGPL-3.0", "unix group cs2", "idle queue", "GPU", "cluster": guessed lab and licence jargon.
- "copista-28m / 2m", "Transcoda 59M", "Zeus", "homr main branch": named programs, never introduced; 28m/2m/59M are presumably sizes.
- "the bar": used for the number to beat; guessed.
- "tolerance we set", "margin of 0.020": unexplained.
- "Hash", "branch", "issue template": guessed software-team words.

## 3. Confusions, doubts, inconsistencies, filler

- First lines: "Hackathon: 2026-11-30 to 2026-12-01". It never says what I am expected to do at the hackathon. A judge needs a sentence: "what we ask of you".
- "Our best single run is 0.1967 against 0.2016." But the table has a better one, 0.1737. Section 2 contradicts the table. The README later explains 0.1737 is "not clean", but the sentence in section 2 should say so. Which is "our best"? The reader has to work it out.
- Section 2: "Goal ... the best published result on old scans." Then section 4 bars show copista and Transcoda beating homr on other sets, and OLiMPiC is not really "old scans" for most of it (it is "scanned lines from an old edition", per the caption). "Best published" on which set? Unclear.
- "Today the best open program is homr 0.7.1". Yet "homr main branch scores 0.1248 and 0.1274". Main branch is better, so homr 0.7.1 is not the best open program. The explanation (trained on our test songs) is two screens later.
- "0.20 means about 20 symbols in 100 are wrong". Edit distance is not the same as "wrong symbols" (missing symbols also count; denominator is the true count). Close enough for a musician, but say "edits".
- Two homr rows: "our claim, not audited; not clean". The first row says 0.1737 beats everything and sits at the bottom of the table among our rows, which looks like our best; a skim reader will take it as the headline. The mark "not clean" is a fragile warning.
- "audited with reservations" on the SMT rows: what are the reservations? Not stated here.
- Table mixes n=1 and n=3 "(mean)"; no spread shown for the n=3 rows. Trust is limited: without min/max I cannot see if 0.2344 is stable.
- "the gap is too small to count (see 'A win' below)": the win rule needs mean 3 starts <= 0.1816, but the 0.1967 row is n=1. Fine, but the rule is far down.
- 0.2016 is one run of a fixed program (n=1). A deterministic program may not need more runs, but the README does not say so, and "n=1" on the bar to beat looks odd next to the demand that we need 3 runs.
- "Polish scores (112 pages): 0.5240 ... Its own paper's number (65.76) uses another scorer." 65.76 of what? A reader cannot compare. Same for "matches the number in the copista README (0.0865) within the tolerance we set": 0.0900 vs 0.0865 is a 4 percent difference; "audited" on that basis is a stretch.
- "copista was probably trained on 45 of our 64 works": then that bar is contaminated, yet it is listed as a bar.
- MusiCorpus "mostly handwritten" and score 0.8679: that is essentially failure. Why list it among bars? "almost nothing is read" is honest but strange as a bar.
- Data: "our rendered set, 156,290 lines (128,571 usable after the leak check)": 28,000 lines removed; fine, but then section 3 says "drop every line that matches a test answer" without mentioning how many. Also "OLiMPiC synthetic 14,390 lines (we use 8,000)": why 8,000?
- "Test ... piano music" yet the Quartets set (string quartets) is a test set. Inconsistent with "We work on piano music".
- Pictures: caption says "licence from the Hugging Face dataset tags" which is thin evidence for showing images; the top OLiMPiC image has no credit at all, while the later ones do.
- Section 3 step 5 ("Repeat with 3 random starts... Then look once at a second test part") mixes the experiment loop with the test-set protocol; hard to follow.
- "Cluster jobs go through Ruggero for now" and "The lab GPUs belong to other people: ask first" - the hackathon helper has no idea whom to ask or how.
- "the intro slides (link follows)": dead promise.
- Filler or internal: hash value, "unix group cs2", `uv pip install --index-strategy unsafe-best-match` (why unsafe?), the long More line, "Owner: Ruggero (GitHub ruggsea)".
- "Everything runs on Linux ... Without a lab account you can run the tests": "the tests" (unit tests?) never described, and the sample path `samples/olimpic_scanned_20` is not explained as a subset of the test set (is 0.1344 on 20 lines meaningful? No).

## 4. Questions for the author

1. What exactly does a judge do at the hackathon? What outputs will I look at, and what is a good vs bad output in musical terms (wrong pitch, missing accidental, wrong rhythm)?
2. Which token types does OMR-NED count? Are all errors weighted the same, e.g. a missing slur equals a wrong pitch?
3. Is 0.1737 the headline or not? State in one line what we can honestly claim today.
4. What does SMT stand for? What is LMX, and why not predict MusicXML directly?
5. What are the reservations in "audited with reservations"? Who is "the Manager"?
6. Is the 0.2016 bar deterministic (n=1 is exact) or noisy?
7. Why do clean staff nets give 0.3520 vs 0.1737, and what is the plan to fix it?
8. Are there examples of model output (rendered score vs truth) anywhere? The README only shows inputs.
9. How do I reach Ruggero, and how do I get GPU time at the hackathon?
10. Why do string quartet and handwritten sets belong in a "piano" project?

## 5. Cut or move

- Move the "bar on each test set" list (the seven bullets) to docs/RESULTS_AND_RUNBOOK.md; keep one line saying the OLiMPiC tuning bar is the one that matters and pointing there. It is the densest, most jargon-heavy part, and half of it (MusiCorpus, CollabScore, Polish) distracts.
- Move the 20-line "Pick up an earlier experiment" command details to docs/HACKATHON.md.
- Cut the hash, group name, `unsafe-best-match`, and the licence trivia to the lower sections or to DATA.md.
- Move the "A win" rule next to the table, one sentence, and drop the second occurrence of the rule list in Rules.
- Add: a "what you see" example showing a model output next to the truth, and a small glossary (10 words: OMR-NED, SMT, LMX, tuning/confirm/sealed, seed, clean, audit, bar).
- Fix the "Where we stand" sentence so that it matches the table.
- Remove "the intro slides (link follows)" or add the link.

## 6. Marks (1 to 5)

- First-screen clarity: 3. The task is clear in two paragraphs, and the example picture helps. But no one tells me my role, and "Where we stand" contradicts the table.
- Trust in the numbers: 3. Honest about n and audits, which I value; but the headline is muddled (0.1967 vs 0.1737), many rows are n=1 and unaudited, bars are contaminated or on non-comparable scorers.
- Language plainness: 3. Section 1 is plain; sections 3 to 4 slide into ML shorthand (SMT, LMX, nets, transformer, epoch, hash) with no glossary.
- Usefulness of the pictures: 3 (from alt text and captions only, I did not open the files). They show only inputs, never what a model wrote. For a judge of outputs, a side-by-side of prediction and truth is the missing picture.
