# README cold read, round 1, reader C (senior researcher, 3 minutes)

Read: README.md only. Did not open the images or any linked file.

## 1. What I understood after one fast pass

- Task: optical music recognition (OMR), picture of printed piano music to MusicXML. Test unit is one line, two staves, about 4 bars. Domain: old scans.
- Goal: "the best published result on old scans", which means beating homr 0.7.1.
- Best number and bar: the bar is 0.2016 OMR-NED (homr 0.7.1, n=1, not audited). Best of ours: 0.1967 (n=1, "no claim") or 0.1737 (n=1, "not clean"). The only fully clean number is 0.3520, far worse than the bar.
- Proven: nothing. The README says so ("no model of ours beats homr 0.7.1 yet"). The only audited-with-reservations rows (0.2566, 0.2344, n=3) are worse than the bar.
- Method: render digital scores, damage them, train a 10.9M-parameter model (SMT) from scratch, score with a frozen scorer.
- First thing I would do on the day: run the 4-line quickstart (score_sample prints 0.1344 on 20 lines), then try to find out why the clean staff nets give 0.3520 against 0.1737 with the released nets. That is the one open question that decides whether any of the headline numbers means anything.

The project is serious about process (frozen scorer with a hash, n next to every number, pre-set win rule with 3 starts and a song-level interval). That came across within a minute.

## 2. Where I lost interest or got confused

- Line 21: "Our best single run is 0.1967 against 0.2016." Then the table shows 0.1737, which is better, and a clean 0.3520. So "best" is already contradicted by line 46. I had to reread section 2 and the table to learn that the two homr rows are a different family (retrained homr, not "ours" in the SMT sense).
- Lines 46-47: a model "retrained by us" with "released staff nets" (0.1737) versus "our own clean staff nets" (0.3520). I do not know what a staff net is, what is being retrained, or why one is "not clean". The README says "Why ... is not known". This is the central confusing point: the headline-looking number is not clean and the clean number is bad.
- Lines 49 and 51: "the Manager audits" appears with no definition. Is the Manager a person, an agent? A stranger cannot know.
- Section 4 "bars" list (lines 57-63) is seven bars for seven test sets. I lost the thread on which bar matters. Line 21 and line 51 only use the first.

## 3. Claims beyond the numbers, hidden weaknesses

- Line 17: "Goal ...: the best published result on old scans." The test set the whole project is scored on is OLiMPiC scanned, which is a scan of a modern-ish edition line set. The README does not say how old these scans are. The 240,378 old pages are explicitly never scored (line 71). So the evidence for "old scans" is zero in the numbers. Say it: no true-score test set of truly old prints is in use.
- Line 21: "That gap is too small to count" is honest, but a gap of 0.0049 on one run is also too small to be called a gap. Fine, but the sentence leads with the best run, which is a cherry-pick of n=1 against a mean of 0.2344 at n=3. The same sentence should give 0.2344.
- Line 46: 0.1737 sits in the table beside the 0.2016 bar. Even with "not clean" in the last column, it visually reads as a win by 0.028 (more than the 0.020 margin). The caveat is in a table cell. The only clean number is 0.3520. I would put the 0.3520 in the first screen.
- Line 38-39: the bar itself is "not audited", n=1, and it is our own run of homr, not a published number. The goal says "best published result" but the bar is not a published number. This is a real mismatch.
- Line 43-44: "audited with reservations" is never explained. What reservations?
- Line 59: bar from a model that "was probably trained on 45 of our 64 works", so it is contaminated, and it is still listed as the bar.
- Line 48: homr main scores 0.1248 and 0.1274 but saw test songs. Fine to say, but this also means the best-known open system might be far better than the 0.2016 bar, so "the program to beat" (line 39) is a weaker target than it sounds.
- Line 90: the quickstart prints 0.1344 on 20 lines. It is not said what model made that. A reader will compare 0.1344 to 0.2016 and be confused.
- Line 29: "look once at a second test part" and "open the sealed set once": fine, but the sealed size is not given.

## 4. Jargon and undefined terms

- SMT (line 27), never expanded. LMX (line 27) is explained as "words", but not what it is called in full.
- "staff nets" / "released staff nets" / "clean staff nets" (46-47): undefined.
- "Manager" (49, 51, 94 and the Rules): undefined. Also "hash 47ede4e5" (what is hashed?).
- "tuning part", "confirm part", "sealed set": explained only in step 5, in one sentence, far from the table.
- "audited with reservations", "no claim", "our claim": three audit words with no key.
- OMR-NED is explained well. n is explained well.
- "Zeus", "copista-28m", "copista-2m", "Transcoda 59M": no one-line description of any (who made it, what kind).
- "free idle queue", "Cluster jobs go through Ruggero" (94, 100-101): lab-internal.
- "cs2 group", "unix group cs2": only useful to insiders.
- "LMX" and "MuseScore, Verovio" fine for the field.

## 5. Layout problems

- Section order: results (section 4) come before the data (5), but the numbers need the data to make sense. Acceptable. The bigger problem is that "Start on day one" is after the data section with seven images and 7 bars, so it is about two screens down.
- The table mixes two kinds of row (rows that compare models, and a row that is "not a bar"). The last column holds paragraph-length caveats ("our claim, not audited; the only fully clean number").
- The table is not sorted by anything. Sort by score or by clean/not clean.
- Line 49 is a very long paragraph with five ideas (definition of clean, claim, homr main, unknown cause, links). Split it.
- Line 55-63 bar list is a bullet list that should be a table: set, size, bar, model, audited, caveat.
- Images: five small pictures and two image rows (lines 13, 73, 77). They are for licence/credit more than for understanding; the first one (line 13) is useful, the rest push "Start on day one" down. No image shows a model output next to the true score, which is the thing I would want to see.
- No picture or number showing a failure case.
- Line 3 states the hackathon dates but not the current status or what the hackathon is trying to achieve. "Owner: Ruggero" says who, not who to ask.

## 6. Verdict

Would I pick up an experiment: yes, conditionally.

Why yes: the process is unusually careful. Frozen scorer, n beside every number, a pre-registered win rule, a clear 4-line start, issue template, branch naming, and a named open question. I would be willing to run one experiment because I could tell what a result would mean.

Why not fully: (a) no GPU access without Ruggero ("Cluster jobs go through Ruggero for now", lab GPUs belong to others), so the one day I have may be spent waiting; (b) the only clean number is 0.3520, so I do not know whether the 0.1737 means anything; (c) I cannot tell which experiment is the best one to take, because the README sends me to EXPERIMENTS.md and HACKATHON.md for the task list. The README should name the top 3 open questions itself.

Marks (1-5):

- First-screen clarity: 3. Task and goal are in 20 lines, but the "best" number is contradicted by the table and the first screen contains no table.
- Honesty about results: 4. It says nothing is proven and flags n, audit and clean. Docked one for putting an unclean 0.1737 next to the bar without an visual marker, for the bar being a non-published own run against a "best published" goal, and for leading with the best run.
- Can start now: 3. Quickstart is excellent; GPU and cluster are gated by a person, and no list of open experiments is in the README.
- Plain language: 3. Good prose in sections 1 to 3, then a pile of internal terms (staff nets, Manager, audit labels, SMT) from section 4 on.

## Smallest fixes with the biggest effect

1. Put one line at the top: "Status: nothing proven. Best clean result 0.3520 (n=1); bar 0.2016 (n=1)."
2. Fix line 21 to give the 0.2344 (n=3) beside 0.1967 (n=1), and drop "best single run" or mention 0.1737.
3. Define staff nets, Manager, SMT, audit labels in one place.
4. Replace the bar bullet list with a table.
5. List the three open questions (why clean nets are bad; more rendered data; a clean confirm run) in the README itself.
