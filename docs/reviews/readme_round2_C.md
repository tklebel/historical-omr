# Cold read, round 2, reader C (software engineer, no ML, no music)

Read: README.md and the six images in docs/img/. Nothing else.

## 1. The project in 6 sentences

1. The lab wants a program that looks at a picture of old printed sheet music and writes out the notes as a computer file.
2. There is an existing program, homr 0.7.1, and the lab wants to beat it.
3. Quality is one number (OMR-NED, an edit-count error rate) where lower is better; homr gets 0.2016.
4. Because there are few old scans with answers, the team draws digital scores as pictures, smudges them to look old, and trains its own model (SMT) on them.
5. So far none of their own models beats homr cleanly; the best clean one scores 0.2344, and a homr variant at 0.1737 does not count because the model saw the test songs.
6. At the hackathon I pick a GitHub issue labelled `hackathon` and try to improve a result, using a cluster that Ruggero submits jobs to for me.

## 2. Terms I still did not understand

- "Clean" (line 51): defined as "no part of the model saw our test songs." It is unclear whether this means the training data, the pretraining, or the staff nets. Then line 5 says 0.1737 is "not clean" and line 49 says 0.3520 is "the only fully clean homr number". "Fully clean" implies degrees of clean. Failed.
- "Staff finder" / "staff nets" (lines 19, 51): the README explains staff nets as "two small networks ... that find the staves". A "staff" is never explained to a non-musician (the five lines). I only worked it out from the image. "Staves" unexplained too.
- "Transformer" (line 19): "a neural network that writes its answer one word at a time". I get the output behaviour; I do not know what the thing is. Acceptable for my job, but "words" here are not words. See LMX.
- LMX (line 29): "the score written as one line of words". What words? Never shown. Failed. No example anywhere.
- MusicXML (line 9): named, not explained beyond "computer file". Fine for an engineer, but never says why it is the target when LMX is what the model emits (line 29 vs step 4).
- "Epoch 12" (line 48): not explained anywhere. Failed.
- "Decode" (lines 29, 33, 87, 99): used as a step ("Decode, convert the output to MusicXML"). Never defined. Failed.
- "Fingerprint 47ede4e5" (line 37): a hash of the scorer, I guess; never said. Why it matters appears only in Rules (line 105).
- "Welch", "permutation" p-values (line 51): no explanation. Failed; I would skip it.
- "Leak check" (line 27): "drop every line that matches a test answer". OK, but how it matches is not said. Minor.
- "Margin of 0.020 ... song-level 95% interval of the gain excludes zero" (line 53): the margin is explained, the interval is not. Failed.
- "Tuning / confirm / sealed" (lines 31, 37): "confirm" and "sealed" explained loosely. Tuning is "the part we use to choose models". I got it, but sealed's size and what makes it final is missing. Also "final model" is never defined (line 106).
- "Random start (seed)" (line 31): explained well.
- "Rendered" (line 27): "draw (render) digital scores as pictures". OK. MuseScore and Verovio are named without saying what they are.
- "Frozen scoring code" (line 31): "frozen" explained only at line 105.
- "7B vision-language model": explained in the table. OK.
- "Camera" test sets (line 60): "OpenScore Lieder camera". Camera photo of printed pages is inferred only in line 67. Lieder (song) is not explained either.
- "Pool" (line 83): "the pool with no true score". The pool is the list of 240,378 pages; only "pool" in the caption is new vocabulary.
- "MUSICA", "free idle queue" (line 101): MUSICA is explained as a cluster; "free idle queue" is not.
- "unix group cs2" (line 87): which lab? "the lab" is never named.
- "AGPL-3.0" (lines 19, 112): never explained, and line 112 says a model built on homr is AGPL, but not what follows from it.
- "Audit" (line 37): explained, but "second reader" is ambiguous: a person or a program?
- "Zeus", "copista-28m", "copista-2m", "Transcoda": introduced in the table as other people's models, with no one-line description of what each is. See docs/OPPONENTS... pointer at the end only.
- "n" is explained (line 37). Good.
- "OLiMPiC", "IMSLP", "UFAL", "BSB": OLiMPiC is a test set; "set" and "dataset" blur. IMSLP is explained. BSB is spelled out once.
- "Recipe" (line 100): RECIPE.md is "the fixed settings". Fine.

## 3. First hour

1. Read the README (15 minutes, it is dense).
2. Check `id` for group `cs2`. I probably do not have it. Stuck: how do I get it? Not said.
3. Clone, make the venv, install. Stuck: the `--index-strategy unsafe-best-match` flag and "two package indexes carry the same package" is alarming to an engineer; nothing says which packages.
4. `ln -s /data/nfs/datasets/historical-omr data`. Stuck: that path only exists on the lab machine. If I am on my laptop, step 4 fails and `ops/score_sample.py` may not run. The README says without the group I can still "score a 20-line sample on a CPU", but the sample needs `samples/`, which presumably is in git, so the symlink may not be needed. Unclear whether it is.
5. Run `python ops/score_sample.py samples/olimpic_scanned_20`. Expected output 0.1344. If I get a different number, I do not know whether that is a bug or fine. Stuck: no tolerance given.
6. Open docs/HACKATHON.md to pick an issue. Stuck: the README says there are three open questions, but gives no way to judge which suits a non-ML person. Also "post the exact command in your issue" and "Ruggero submits them for you": I do not know how I reach Ruggero during a hackathon.
7. Stuck on the very first need: where are the GitHub issues, do I have access, and which issue is for an engineer rather than a researcher? Nothing in the README says.

## 4. Most confusing paragraph and a rewrite

Line 51 ("Words: ..."). One paragraph holds four definitions, an audit caveat, a p-value dispute, two file links, a second set of homr numbers and an admission, all in one block.

Rewrite:

> Two terms. "Staff nets" are two small networks inside homr. They find the five-line staves on the page before the transformer reads the notes. "Clean" means the model never saw our test songs in training.
>
> Audit: "checked, with reservations" means a second reader re-checked the number and found two weak points. First, one of the three runs has no log line proving the damage step ran. Second, whether the gain over the no-damage rows is real depends on the statistical test (p = 0.025 with one test, 0.10 with another). Details: docs/reviews/tuning_table_audit_20261111.md.
>
> The two homr rows are our own claims; nobody else has audited them.
>
> homr's main branch scores 0.1248 and 0.1274, but it trained on our test songs, so we do not count it. We do not know why our own staff nets are so much worse than the released ones.

## 5. Filler, boasting, hedging

- Hedging: "checked, with reservations" (lines 44, 45, 51) repeated; "too close to count" (line 5) and "not audited; no claim" (line 47) mean the same as each other and I could not tell what "no claim" means.
- Hedging: "Our best clean models score 0.2344 ... one run with extra rendered data scored 0.1967, too close to count." Too close to what? To the 0.2016 bar. Say so.
- Filler: line 3 "Owner: Ruggero (GitHub `ruggsea`)" is fine, but "Goal, set on 2026-11-24: the best published result on old scans" is a vague aspiration next to the real goal, beating homr.
- Filler: "The 20-line sample checks your setup. It is not a result." is fine, short.
- Boast: "Goal ... the best published result on old scans" while no result of ours beats the bar. Not dishonest, because Status says so, but the tone gap is noticeable.
- Filler: "Other test sets hold string quartets and handwritten pages; we use them to see how far a model travels." Vague.
- Honest and good: "We do not know why our clean staff nets are so much worse." Keep.

## 6. Contradictions inside the README

- Line 5 says best clean models score 0.2344 (mean of 3); line 49 says 0.3520 is the "only fully clean homr number". Not a contradiction by itself, but "clean" has two different meanings (clean from our data vs clean overall).
- Line 19: "Our main test set is scans of printed scores from IMSLP" while line 13 says the test picture comes from the OLiMPiC set "authors at UFAL, Charles University". Both could be true (OLiMPiC built from IMSLP), but the README does not say that.
- Line 19: "We have no true-score test of truly old prints yet." Line 73 and the Lieder and Quartets pages look like early-20th-century prints. Fine. But the task title and "Old scans are hard" (line 9) imply the test is old scans, while the 0.2016 test is a print edition. Mild.
- Line 5 says 0.1737 is "not clean"; line 48 table says 0.1737 is "epoch 12, released staff nets", and the leading words say the main homr branch is not a bar because it saw test songs. Not clear how the 0.1737 model, also "not clean", is any better as a baseline. Yet the README says only 0.2016 is the bar. OK but confusing.
- Line 29: step 3 says SMT is 10.9 million parameters "trained from scratch". Line 48 row: "homr transformer retrained by us". Fine.
- Line 33 says "Steps 1 to 4 are done for several recipes." Line 5 says "No model of ours has shown it beats that." Consistent.
- Line 74: "OLiMPiC synthetic, 14,390 lines (we use 8,000)" and line 47 "SMT, damage plus 8,000 rendered lines": it is unclear if the 8,000 is OLiMPiC synthetic or the lab's own rendered set (156,290 lines). I could not tell. Possible contradiction.
- Line 5 "two homr-based runs score 0.1737 (not clean) and 0.3520 (clean)". Line 37 says "All numbers come from our own scoring". Yet "Zeus (made by the OLiMPiC authors)" is "not audited" with n = 1; fine.
- Line 61: copista-2m is the bar for Lieder, line 62 copista-28m for Quartets. Different model sizes per set, with no reason given.
- Line 87 versus 100: lab account is needed for the data, but the sample tool needs no lab account. OK.

## 7. Marks (1 to 5, 5 best)

- Plain language: 3. The intro and section 1 are clear. The results area has too many unexplained terms, and the tables carry dense footnotes.
- Order: 3. The status block and the task come first, which is good. The start commands are far down, after results and data. A newcomer on day one has to scroll past eight sections of reference to reach "Start on day one". The word "Rules" comes last, but the frozen-file rule should come before the commands.
- Honesty: 5. Numbers carry n, audit status and weak points; the README admits it is behind the bar and that it does not know why.
