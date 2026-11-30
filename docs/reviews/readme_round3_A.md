# README cold read, round 3, reader A

Read: README.md and the six images in docs/img/. Nothing else.

## 1. Answers from the README alone

**Q1 Task, input, output.** Answered. Input: a picture of printed sheet music (main test: one scanned line of piano music, two staves, about four bars). Output: the score as MusicXML; internally the model writes LMX, a one-line word sequence. Quote: "a program reads a picture of printed sheet music and writes the score as a computer file (MusicXML)".

**Q2 First three steps.**
1. Clone, make a Python 3.12 venv with `uv`, `uv pip install --index-strategy unsafe-best-match -r requirements.txt`.
2. Run `python ops/score_sample.py samples/olimpic_scanned_20` and expect 0.1344. Then link the data (`ln -s /data/nfs/datasets/historical-omr data`), which only works with a lab account (group cs2, "ask Ruggero").
3. To pick up an old run: find its row in docs/EXPERIMENTS.md, then `python train/predict_smt.py decode RUN olimpic-scanned tuning` and `... score RUN ... MODEL_NAME 0`. To start a new one: open an issue from the template, branch `exp/<issue>-<name>`, follow docs/PROTOCOL.md.
Partly answered. I cannot tell how a student without a cluster account gets the saved models or the data at all. The hackathon student may be locked out at step 2. Also unclear who creates the issue and where the "template" is rendered. "Start commands: docs/HACKATHON.md" means the actual train command is not in the README.

**Q3 Best number, test set, n, what beats it.** Answered, but muddled. Best number we own with n>1: 0.2344 (SMT with scan damage, mean of 3), on OLiMPiC scanned "tuning", 1,396 lines. Lowest raw number: 0.1737 (homr transformer retrained, n=1, "not clean"). The bar is homr 0.7.1 at 0.2016 (n=1). What beats 0.2016: nothing of ours repeated. The 0.1967 run (n=1, "no claim") and the 0.1737 run (n=1, not clean) are below it. A win needs mean of 3 at or under 0.1816, every run under 0.2016, CI excluding zero.

**Q4 Data and which pictures may be shown.** Mostly answered. Data is not in git, in /data/nfs/datasets/historical-omr. Pictures shown in the README are the ones with licence lines (OLiMPiC CC BY-SA, GrandStaff MIT, Lieder and Quartets CC BY 4.0, BSB Public Domain Mark). Others are "no picture: licence unknown or evaluation only" (Polish, MusiCorpus, CollabScore, our rendered set). So: only show the listed ones. The rule is implied, never stated as one sentence. Missing: whether I may show OLiMPiC scanned test lines in slides at all (the README shows one, with a licence, so I assume yes). Also unclear if the licences allow me to show pictures from the data folder that are not in the README.

**Q5 Where to read.** Answered. Architecture: docs/ARCHITECTURE.md. Experiment list: docs/EXPERIMENTS.md. Rules: the "Rules" section of the README plus docs/RECIPE.md and docs/PROTOCOL.md. Hackathon tasks: docs/HACKATHON.md and GitHub issues labelled `hackathon`.

**Q6 What is not proven.** Answered, well. Nothing of ours is shown to beat homr 0.7.1. 0.1967 is one run, "no claim". Damage beating no damage depends on the test (p = 0.025 or 0.10). Homr rows are unaudited, "our own claims". Why our own staff nets are far worse (0.3520) is unknown. Homr 0.7.1 cleanliness is unchecked. No true-score test of really old prints exists. CollabScore has no number.

**Q7 Inside our model, one sentence.** Answered: a 10.9-million-parameter Sheet Music Transformer trained from scratch, a ConvNeXt image encoder feeding an 8-layer decoder that writes the score as LMX words. (Only a student who reads step 3 of section 3 finds this. The status paragraph never mentions it.)

## 2. Terms I had to guess or look up after the README's own explanations

- "Staff nets" is explained, but "released staff nets" vs "our own clean staff nets" vs "homr with our own staff finder" are three phrasings for what looks like the same thing. I guessed they are the same.
- "Clean" is explained, but "not clean" in the audit column of a row and "the only fully clean homr number" are read only after a jump to the Terms paragraph below the table. I had to scroll back.
- "Epoch 12" is explained as "12 of 35 passes", but I do not know why that epoch was picked (chosen after seeing test scores? that would be a leak worry).
- "Frozen scoring code" in section 3 and "fingerprint 47ede4e5" only gets explained in section 4. The word "frozen" is never explained.
- "Tuning" vs "confirm" vs "sealed": introduced in step 5 of section 3, with sizes only for tuning and confirm. Sealed has no size.
- "Recipe" (section 3, "several recipes (fixed settings: docs/RECIPE.md)"): I guessed it means one training configuration.
- "Lenient re-score" for Zeus: never explained.
- "Reservations": explained only by a link-heavy paragraph.
- "Zeus", "copista-28m", "copista-2m", "Transcoda 59M": models named with no one-line description; the reader learns only from docs/OPPONENTS_AND_FORMATS.md at the bottom.
- "Rendered lines" vs "synthetic lines" vs "drawn": I guessed same thing (OLiMPiC synthetic is also "drawn from digital scores").
- "MUSICA", "idle queue": explained as "Austrian national cluster" but "free idle queue" is not.
- "Leak check" is explained in step 1, fine.
- "Beam": used in "every note, rest, clef, key and beam" without explanation (minor). "Slur" in the image alt text, same.
- "IMSLP" in the caption, never explained. "UFAL" likewise.
- "Pool" in the file name bsb_pool_page, and "mostly handwritten" for MusiCorpus: fine.
- "LMX", explained by example, but the example is hard to read. I could not tell from the line which token is the key signature without the gloss.
- "n" explained, good. "Audit" explained, good.
- "AGPL-3.0": a licence name, but the consequence ("a model built on homr is AGPL-3.0") is only in the last line.

## 3. Contradictions, doubts, filler, order

**Contradictions and number doubts.**
- Status: "Our best repeated result is 0.2344 (mean of 3 runs)." Table: the 7B VLM is 0.2436 (3 runs, mean), SMT no damage 0.2566. OK, so 0.2344 is best. But the ordering of the table is not by score: homr 0.1737 at row 8 below 0.2016 row 1. The table is ordered in a mix of "who" and "n", which makes a scan for "what is best" slow.
- "Our best repeated result": the damage SMT runs are listed as "0.2249 to 0.2405" and the text says "0.015 to 0.02 spread between starts of our SMT". The damage spread is 0.2405 minus 0.2249 = 0.0156, the no-damage spread is 0.2617 minus 0.2523 = 0.0094, and the 7B model spread is 0.0365. So "0.015 to 0.02 spread" fits one row and not the others. And the win margin of 0.020 is called "wider than the spread" while the 7B model's spread is wider than 0.020. Minor, but a doubt about how the margin was chosen.
- "one run with extra rendered training data scored 0.1967, 0.0049 below the bar". 0.2016 minus 0.1967 is 0.0049. Correct. But "0.1967... 8,000 rendered lines" while section 5 says "OLiMPiC synthetic, 14,390 lines (we use 8,000)" and "our rendered set, 156,290 lines". So are the "8,000 rendered lines" the OLiMPiC synthetic ones or from our own render set? Ambiguous. Step 1 of section 3 says we render lines ourselves (MuseScore, Verovio) and the open question asks "whether more rendered lines help". Then the table calls an 8,000-line OLiMPiC synthetic subset "rendered". I do not know which.
- Section 3 says "Steps 1 to 4 are done for several recipes", while section 2 says "We have few old scans with true scores. So we draw digital scores ... and train a small model". The table has a 7B VLM that is not "a small model" and not SMT. Is the 7B model part of "our model"? The Q7 answer is thus unclear: "our model" is SMT in section 3 but "ours" also covers the 7B model and the homr retrain in the table.
- Section 2: goal is "the best published result on old scans". But the main test is OLiMPiC scanned, and the README says in the same paragraph "We have no true-score test of truly old prints yet". So the goal is about old prints and the benchmark is not old prints. The README half-admits this; a student will still ask why the headline test is 20th-century-looking prints (the image shows modern engraving, not "old").
- Section 4: "homr's main branch scores 0.1248 and 0.1274 but trained on our test songs, so it is no bar." But homr 0.7.1, the actual bar, has "not checked" for the same issue. So the bar itself may also be contaminated; the README says so in one clause in "Terms". This should be in the status paragraph. I doubt the 0.2016 bar for that reason.
- "The best released program we know is homr 0.7.1" but the confirm bar and others use copista-28m (0.2841 on tuning, worse). Fine, but "best released" is contradicted by Zeus 0.2494 and copista 0.2841 being worse? No, those are worse, so consistent. OK.
- Quartets bar: "our run 0.0900, copista README 0.0865" while the section-4 line says "audit: reproduction only". "Reproduction only" is not explained.
- "Polish scores (112 pages): 0.5240, Transcoda 59M ... n=1": plain.
- "MusiCorpus 0.8679 ... almost nothing is read right" is clear, but is that a "bar" worth mentioning?

**Image/caption faults.**
- Caption of olimpic_scanned_line.png says "five flats". I count four flats in the treble key signature (B, E, A, D flat) in the image. Either my reading is wrong or the alt text is wrong. Doubt.
- In section 3 the LMX example says "one flat, treble clef on staff 1, bass clef on staff 2, the note D4". The synthetic image I looked at (olimpic_synthetic_line) shows one flat (F major) and fits, but it is not tied to the example in any way, so no check is possible.
- bsb_pool_page.jpg: caption says "Old keyboard score page, grey scan with bound margin". Fine. It is the only picture of what we claim to target (old prints). Good, but it sits next to the "Task" paragraph and the next sentence says we have no true scores for it. Good, that is honest.
- Quartets page shows a 4-staff score with C clef (viola), not mentioned. Task statement says "string quartets"; fine.
- The line-of-piano picture includes lyrics above the staff. The README says one line of piano music, "two staves", but the picture is a voice and piano song (3 staves in the original, we see lyrics from the vocal line cropped). Does the model have to write the lyrics? Unclear. "The program must write every note, rest, clef, key and beam." Lyrics not in the list.

**Filler and out of order.**
- "Intro slides: (link follows)" is a dangling placeholder on line 3. Remove or fill. Reads as unfinished.
- Section 2 repeats the status paragraph almost word for word ("homr 0.7.1 ... We want to beat it ... no true-score test").
- Section 3 step 5 has "Look once at a second test part, 'confirm' (1,076 lines)" and the bars list repeats it again.
- The "bar to beat on each test set" list (7 bullets, about 230 words) is hackathon-irrelevant for a newcomer who works on the one tuning set. Only two of the seven are touched by the "win" rule.
- "Values differ by set because the pictures differ: printed lines, camera photos of pages, handwriting." obvious filler.
- Section 5, the long data list is licence detail that already lives in docs/DATA.md.
- Out of order: "Start on day one" (the thing I need first, a 10-minute start) comes after sections 1 to 5, about 1,200 words in. The status paragraph says "To start: 'Start on day one'" which is a pointer, but it is a pointer to a heading with no section number and no anchor link. Also the "Rules" come after "Start", good, but the win rule sits in section 4 and the audit rule is in Rules; split across two places.
- "Terms" paragraph sits between the intro of section 4 and the table; terms are used in the status paragraph (above) before being defined (below). The first screen uses "clean" nowhere but "not clean" appears in the table; the status paragraph itself uses "homr variants ... (not clean)" and "(clean)", defined 30 lines later.

## 4. What to cut (target 1,500 words; it is about 1,700)

Cut about 250 words without losing an answer:
1. Delete "The bar to beat on each test set" down to two bullets: tuning (the hackathon bar) and confirm. Move the other five to docs/OPPONENTS_AND_FORMATS.md or RESULTS_AND_RUNBOOK. Saves about 150 words. (Q3 stays answered.)
2. Delete the last line of that block ("Values differ by set...") and the "Intro slides: (link follows)" placeholder. About 25 words.
3. Section 2, drop the first paragraph's repeat of the status ("We want to beat it. We have no true-score test of truly old prints yet; the OLiMPiC scans are the closest.") and merge it into one status line. About 40 words.
4. Section 5: cut the licence sentences to one line ("each set has its own licence; see docs/DATA.md; pictures shown here are the ones with a licence tag") and remove the trailing "From left" caption detail by moving credits into alt text. About 70 words.
5. Shorten the "Checked, with reservations" paragraph to one sentence and the link. About 40 words.
6. Delete the 0.2016-minus-0.0049 arithmetic in the status paragraph.

Add back about 40 words only for: a one-line description of each opponent (Zeus, copista, Transcoda), the sentence "Pictures you may show: only those in this README", and what to do without a cluster account.

## 5. Marks (1 to 5)

- First-screen clarity: 3. The first screen opens with the status block, which is a wall of numbers and "homr variants (not clean)" with no definition. The task is on screen only after the status block. Leading with one sentence of the task would be 4.
- Trust in numbers: 4. Every number has an n, the scorer fingerprint, honest labels such as "no claim", "not audited", and the counter-examples that undercut the project. Lost one point for: the bar (homr 0.7.1) itself not checked for leakage, the 0.015 to 0.02 spread claim that does not match every row, and the unclear "8,000 rendered lines".
- Can start in 10 minutes: 3. The install and sample score command is concrete (0.1344 check) and that is good. But the data link needs a lab account, "RUN" and "MODEL_NAME" take some guessing, Python 3.12 and a GPU are required, training commands are not in the README, and the heading is far down the page.
- Plain language: 3. Mostly good, with short sentences. But terms like "staff nets", "clean", "epoch 12", "fingerprint", "lenient re-score", "frozen", "recipe" and "tuning/confirm/sealed" are dense, and the sentence "a win" rule is a long compound sentence.

**Would I take a task today: yes**, if the data link works for me; if I have no lab account the answer is "only after someone gives me access". The three open questions and the label `hackathon` give me a clear place to start.
