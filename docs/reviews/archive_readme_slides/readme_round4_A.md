# README cold read, round 4, reader A (2-hour hackathon guest, no GPU, no lab account)

Read: README.md only (1,609 words by `wc -w`, including table, commands and links) and the 8 images in docs/img/. Nothing run.

## 1. What I understood, in my words

Task: a program takes a picture of printed sheet music and writes the score as a file (MusicXML). Old scans are harder (paper, ink, tilt).

Team: they want the best published result on old scans. The best released program they know is homr 0.7.1. They have few old scans with true scores, so they draw digital scores as pictures, damage them to look old, and train a small model (SMT, 10.9M parameters) on them. Hackathon work is "a task from the GitHub issues labelled `hackathon`".

Score to beat: 0.2016 OMR-NED (lower is better) for homr 0.7.1 on OLiMPiC scanned "tuning", 1,396 lines, n=1. Our best repeated number: 0.2344, mean of 3 runs (SMT with damage). Nothing of ours is shown to beat 0.2016.

Not proven: any win. The 0.1737 (homr retrained, n=1) is "not audited; not clean". The 0.1967 is one run, "no claim". No true-score test of truly old prints exists. The "clean" homr number is 0.3520, and nobody knows why it is so far from 0.1737. The score does not transfer to other papers' numbers.

Image check: the pictures match the text. The damage picture does show the tiled paper texture (vertical bands, obvious). The prediction picture shows eighth rests where quarter rests belong, as the caption says. The BSB page (top right of the first image pair) is a nice orientation image.

## 2. My two hours

1. Clone, make venv, `uv pip install ... requirements.txt` (README gives the flag). Works if a Linux box with uv and Python 3.12 is at hand; I would not know if it needs CUDA wheels (torch from a CUDA index?) on a CPU laptop. Unsaid.
2. `python ops/score_sample.py samples/olimpic_scanned_20` gives 0.1344. Good, a real setup check. I do not know how long it takes or whether it needs a GPU.
3. Then: stuck. "decoding and training need a GPU." Every item under "Pick up an earlier experiment" needs `data/models/linz_runs/...`, which is behind the `ln -s /data/nfs/...` line: "lab account only". Without account I have no data, no models, no test set beyond the 20 samples.
4. "Take a task from the GitHub issues labelled hackathon" gives me no concrete CPU task in this file. I would have to open docs/HACKATHON.md and the issues, which is exactly what I was told not to do. I do not know if I can even see the issues.
5. "Ruggero submits jobs; post the exact command in your issue": fine for GPU people, but a 2-hour guest gets a one-day round trip.

What the README does not tell me:
- A CPU-only task list, with time per task (e.g. error analysis on the 20 samples, write a better leak check, audit a number, improve damage texture, which is a known flaw and visible in the picture).
- Whether the 20-line sample can be decoded with any released model on CPU. Whether homr itself runs on CPU on that sample.
- Whether the 20-line sample is public or only in the repo (it seems in the repo: good).
- How to get data without the lab account (OLiMPiC public download link?). Only the lab path is given.
- Who answers issues and how fast during the 2 days. "ask him or write in your GitHub issue" is thin.
- What "tuning", "confirm", "sealed" are until section 3 (line 27) and then section 4 gives sizes; fine but late.

## 3. Terms I could not follow after the README's own explanation

- "fingerprint 47ede4e5" and "frozen scoring code": a hash of the scoring file? Not said what it protects. Line 35: "All rows use scoring-code fingerprint 47ede4e5."
- "Clean: no part of the model saw our test songs [N2]": how a model that is trained on OLiMPiC lines could see test songs is not explained; "not clean" rows give no reason on the page. I cannot tell why 0.1737 is "not clean" and what the clean version is, except guessing it is about the staff nets.
- "released staff nets" vs "our own clean staff nets": a staff net is explained, but why they differ in cleanliness is not.
- "epoch 12", "epoch 6": no gloss (training passes). Minor for ML people.
- "lenient re-score" (Zeus): lenient how?
- "Leak check": explained as dropping lines that match a test answer. OK.
- "LMX": shown by example, not defined as a name. Example helps.
- "audit": defined ("someone other than the author"). But who audits is only said at the end of Rules.
- "the 95% interval of the gain (resampling songs)": a statistician reads it; others do not. "excludes zero" is fine.
- "margin of 0.020": where it comes from is not given.
- "7B vision-language model" gets a note N4, I would not know which model.
- "copista-2m", "copista-28m (kobimusic)", "Transcoda 59M", "Zeus": four rival systems named with no one-line what-is-it; they are in another file. A reader sees names as noise.
- "MUSICA", "free idle queue", "group cs2": cluster jargon. Fine for the GPU paragraph but not explained.
- "OMR-NED": the sentence defining it is hard: "the edits ... divided by the number of symbols in both scores together; 0 is perfect ... 0.20 is about 20 edits per 100 symbols of both scores together [N1]". "Both scores together" is said twice and I am unsure whether this is divided by the sum or the larger. The picture example (36 edits / 208 symbols = 0.173) helps, but 208 is "symbols in both scores"? Not said. 36/208 = 0.173 only fits if 208 is the combined count; the caption should say so.
- "1 of 1,396 images crashed and counts as 1.0": fine.
- "tuning / confirm / sealed" meaning: section 3 step 5 explains by use. OK.
- "branch exp/<issue>-<name>" and "template": fine.
- "Pooled", "arm", etc.: none seen. Good.

## 4. Filler, hedging, unexplained caveats (quoted)

- "one run does not count." (line 5) and "one run, no claim" (table) and "One run never counts." (line 52): said three times.
- "The homr-retrained rows are our own claims until someone else audits them; why our clean staff nets are so much worse is unknown." (line 50): repeats the table's "not audited" cells and the open question in section 2 (line 19). Cut to one place.
- "checked, with reservations [N3]": a reader learns only that there are reservations. Useless without opening the other file. The marker itself hides what they are.
- "not audited; not clean" (rows 1, 4): "not clean" is a bare caveat that sends me to N2.
- "Never compare with other papers' numbers (other metrics) [N5]." The point is good; the marker adds nothing.
- "do not read 0.17 as three errors [N7]" is an unfinished thought: what should I read it as? The caption also says "36 edits over 208 symbols" so a careful reader gets it. The marker is decoration.
- "our run matches its README (0.0865)" next to 0.0900: is a 0.0035 gap a match? Hedge without a number of reference.
- "a private Claude artifact that Ruggero shares ... link on request" (line 3) next to a bare URL: the guest cannot open a private link; this line is wasted and contradictory. Cut or fix.
- "Sorted by score" is fine.
- "(a line across the page with two staves; a staff is the five lines the notes sit on)": fine, needed.
- "Goal, set on 2026-11-24:" date as trivia. Cut the date.
- "the score to beat minus a margin of 0.020" fine.

N1 to N9 verdict: they annoy more than help. Of nine: N1 and N7 explain terms the page needs on the page itself. N2, N3, N4, N6 are caveats that change how much I trust a row, so the reader needs at least a few words in the row ("clean: no", "reservation: one test-set overlap"). N8 (licences/sources) is the one pure footnote and is fine as a pointer. N5 and N9 (not seen in text; N9 does not appear on the page at all, only in "N1 to N9"). A marker that only says "there is a caveat" without content makes me trust less, because it advertises hidden doubts. Rule I would apply: any caveat that changes a decision stays in the sentence; only licences, hashes and long provenance go to the notes file.

## 5. Length

1,609 words by `wc -w`, of which maybe 1,350 prose and the rest table, commands and link text. At the target, borderline OK, but the first screen carries too much. Cuts:
- Delete the "A win:" paragraph from section 4 (line 52) into RECIPE; keep one sentence: "A win = mean of 3 runs <= 0.1816 and every run below 0.2016."
- Delete "The score to beat on each test set" five bullets down to two (OLiMPiC tuning/confirm, plus one pointer to the other sets). Polish and MusiCorpus numbers with no way to run them are noise to a no-GPU guest.
- Section 5 data counts (156,290 / 128,571 / 41,598 / 332,788) can go to DATA.md. Keep the path and the one fact that old scans have no true score.
- Cut the 4-image strip of lieder/quartets/grandstaff to one; they are not needed to understand anything.
- Table: drop rows I do not need to decide (Zeus, copista-28m) or fold them into a single line.
- Remove the "More" and "Rules" duplication: "Every number carries its n" repeated from the Status paragraph.

## 6. Marks (1 to 5, 5 best)

- First-screen clarity: 4. Status block gives the score to beat with n up front. It says nothing about what I can do today, and the private-link line is clutter.
- Trust in numbers: 3. The table is honest, n is everywhere, "not audited" is everywhere. But the best own number (0.2344) is "checked, with reservations [N3]" with no reservation shown, and the three lowest scores are all caveated, so I cannot tell what is solid. The 0.1737 vs 0.3520 gap with "unknown" cause is a trust flag that is placed honestly in the text.
- Can start with no GPU: 2. The setup check works (0.1344 on 20 lines) and then there is nothing. No CPU task, no public data route, no estimate of time per step.
- Plain language: 3. Mostly good. Bad spots: the OMR-NED sentence, "fingerprint", "clean", "lenient re-score", the unnamed rival systems.
- Brevity: 3. About 1,350 words prose plus extras; the first screen and sections 4 to 5 can lose a third without losing anything a guest needs.
