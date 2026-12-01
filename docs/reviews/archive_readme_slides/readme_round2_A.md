# README cold read, round 2, reader A

## 1. Answers from the README alone

**Q1 Task, input, output.** Answered. Input: a picture of printed sheet music; main test = one piano line (two staves, about four bars) per picture. Output: the score as MusicXML ("a program gets a picture of printed sheet music and writes the score as a computer file (MusicXML)"). Internally the model writes LMX, "the score written as one line of words". Small gap: it is not said whether the hackathon task itself is "beat homr" or "pick an issue"; both are said (section 2).

**Q2 First three steps.** Answered, mostly. (1) clone, `uv venv --python 3.12`, `uv pip install ... -r requirements.txt`; (2) `ln -s /data/nfs/datasets/historical-omr data`, run `python ops/score_sample.py samples/olimpic_scanned_20` and expect 0.1344; (3) to pick up: find the row in docs/EXPERIMENTS.md, the saved model is in `data/models/linz_runs/<run>/`, score with the two `train/predict_smt.py` commands. To start new: open an issue from the template before any GPU job. Not answered: how I get a lab account/the unix group `cs2` if I am an outside visitor, and what "Ruggero submits them for you" means in practice for a 2-day event (how do I reach him, how long does a job wait).

**Q3 Best number.** Best number overall in the table is homr 0.2016 on OLiMPiC scanned "tuning", 1,396 lines, n=1, not audited. Best of "ours, clean" is SMT with scan damage 0.2344 (mean of 3). Nothing of ours beats 0.2016 in a claimable way: 0.1967 (n=1, "no claim") and 0.1737 ("not clean"). Beaten by: nothing counted. Note the contradiction below about which is "best".

**Q4 Data and pictures.** Answered. Data is not in git; it is in `/data/nfs/datasets/historical-omr`, group `cs2`; details in docs/DATA.md. Pictures may be shown only where licence allows: the six images shown carry CC BY-SA, MIT, CC BY 4.0, Public Domain Mark. Polish, MusiCorpus, CollabScore: no picture (licence unknown or evaluation only). Gap: it does not say whether I may show the 240k-page pool pictures in general (only the one BSB page is blessed) nor whether I can show model outputs on them.

**Q5 Where to read.** Architecture: docs/ARCHITECTURE.md. Experiment list: docs/EXPERIMENTS.md (and docs/HACKATHON.md for issues). Rules: the "Rules" section in the README, plus docs/RECIPE.md and docs/PROTOCOL.md. Clear.

**Q6 Not proven.** Answered: "No model of ours has shown it beats that"; the homr rows are "our own claims until someone else audits them"; no true-score test of truly old prints ("We have no true-score test of truly old prints yet"); why the clean staff nets are so much worse ("We do not know why"); the damage-vs-no-damage p-value depends on test (0.025 Welch, 0.10 permutation); first damage run has no log line proving damage applied.

## 2. Words I had to guess

- "Start on day one" vs the hackathon starting 2026-11-30: is "day one" today? Guess: yes.
- "the free idle queue" on MUSICA: guess = leftover cluster capacity.
- "fingerprint 47ede4e5": guess = hash of the scorer. Never defined (later "A score under another fingerprint cannot be compared" helps a bit).
- "frozen scoring code" / `eval/harness.py`: fine, but "harness" appears only in Rules.
- "tuning / confirm / sealed": inferred as dev/val/test. Defined late (section 3 step 5 gives confirm size only).
- "staff nets": explained, but only after the table; I had to read the table first without knowing it.
- "clean": defined in "Words" after the table that uses it.
- "song-level 95% interval of the gain": guess = bootstrap over songs. Not explained.
- "Welch", "permutation": fine for ML PhD, but not for others.
- "audit": explained, but who is the "second reader"? Guess = another agent or person.
- "epoch 12" in the homr row: no context.
- "recipes" (section 3: "done for several recipes"): guess = training configurations.
- "LMX": defined in a clause. OK.
- "the leak check": explained.
- "copista-28m / copista-2m / Transcoda 59M / Zeus": never introduced as OMR systems in this README; the OPPONENTS page is named at the bottom only.
- "OLiMPiC set": guess = synthetic+scanned piano benchmark.
- "linz_runs", "beat2.agerender.s0": run names, opaque.
- "Hackathon issues labelled `hackathon`": fine.
- "AGPL" implication for us: stated at the bottom only.

## 3. Confusions, contradictions, doubts, filler

1. Status line vs table. "Our best clean models score 0.2344 (mean of 3 runs); one run with extra rendered data scored 0.1967, too close to count." But the table has the 7B VLM at 0.2436 and Zeus (not ours) at 0.2494, so the status is fine; yet 0.1967 vs 0.2016 is called "too close to count" while the win rule requires 0.1816 - the README never says 0.1967 is below the bar and why one run cannot count other than "One run never counts". OK but slightly muddled: "too close" is the wrong reason; the reason is n=1.
2. "homr 0.7.1 ... 0.2016 ... one run". homr is a deterministic released program; "one run" and "n=1" for a fixed program is odd. Does n mean runs or just evaluations? Defined as "the number of runs behind a number", so for homr it is a trivially deterministic 1. Minor.
3. Win rule: "the bar 0.2016 minus a margin of 0.020, chosen to be larger than the 0.015 to 0.02 range between our own starts" - the table shows our runs spreading 0.2249 to 0.2405 (0.016) and 0.2303 to 0.2668 (0.0365) for the VLM. "0.015 to 0.02" does not match the VLM spread. Doubt.
4. "mean of 3 random starts is 0.1816 or lower ... every start is below 0.2016, and the song-level 95% interval ... excludes zero". Three conditions; fine, but this is stated as a single bar only for tuning. Confirm bar 0.2049 has a different margin? Not said.
5. Audit column: "checked, with reservations" for rows where the section text says one reader found two weak points. For a trust reader this is the weakest-looking claim (p=0.10 in one test) sitting in the headline. The status says "best clean models score 0.2344" without that caveat.
6. Is 0.3520 "clean" or not? Table: "the only fully clean homr number" and "not audited". Status line: "0.1737 (not clean) and 0.3520 (clean)". Consistent. But then "Our best clean models score 0.2344" ignores that 0.3520 is clean and worse - fine, but the homr-based clean number is much worse than the SMT; so what is the point of the homr line of work? Section 2 gives it as an open question; ok.
7. "homr's main branch scores 0.1248 and 0.1274 but trained on our test songs, so it is not a bar." Good, but it makes me wonder whether the released 0.7.1 (0.2016) is also contaminated. "Clean" is defined for our models; is homr 0.7.1 clean? Not said. Big trust question: if 0.7.1 saw test songs the bar is weak; if not, why does 0.1737 "not clean" (released staff nets) beat 0.2016?
8. "Goal ... the best published result on old scans" vs test set "scans of printed scores from IMSLP" and "We have no true-score test of truly old prints yet." The goal and the test do not match, and the README admits it. Fine but the first sentence of section 2 over-reaches.
9. "Our main test is one line of piano music per picture" (section 1) vs "Our main test set is scans of printed scores from IMSLP" (section 2) vs "OLiMPiC scanned" (section 4). Same thing, three names; the first screen never says OLiMPiC.
10. Section 4 table title says test is "tuning" part "the part we use to choose models" - picking models on the same set where the bar is quoted is selection on the test; the confirm part is there for this, good.
11. Quartet bar 0.0900 "Our rerun of the copista README number (0.0865) agrees within our tolerance (0.03)" - 0.03 tolerance on a 0.09 number is 33%; weak. Doubt.
12. Lieder bar by copista-2m, "probably trained on 45 of these 64 works": so that bar is contaminated, listed anyway as "the bar".
13. Polish: "65.76 on a 0 to 100 scale" vs ours 0.5240; fine, warned.
14. Install: `--index-strategy unsafe-best-match` flagged with a comment. Fine, but "two package indexes carry the same package" makes me slightly nervous.
15. Sample command "prints OMR-NED 0.1344 on 20 lines" - a good smoke test; but 0.1344 is lower than every table number and might confuse; "not a result" is said after. OK.
16. "Without a lab account ... you can run the tests and score a 20-line sample". But step `ln -s /data/nfs/datasets/historical-omr data` needs that path. Do the samples need `data`? The step is shown for everybody. Possible failure for outsiders.
17. The first screen has the line "Owner: Ruggero (GitHub `ruggsea`)" - useful but no contact for the hackathon.
18. Filler or heavy: the whole "Words:" paragraph after the table is a dense 8-sentence block, mixing definitions (staff nets, clean), audit caveats, p-values, and homr main branch. Hardest paragraph to read.
19. Section 3 "How we get there" and section 2 repeat each other (render + damage + train).
20. "Steps 1 to 4 are done for several recipes. Open: more rendered data, more training steps, other models." Does not say which recipe is the standard one (RECIPE.md says fixed settings).
21. The sentence "A win ... and someone other than its author has audited it" - who is the auditor at a hackathon? Rules says Ruggero/Manager elsewhere; not here.
22. Numbers: "156,290 lines (128,571 left after the leak check)" - so 27,719 were dropped (18%) as leaks. That is a lot; worth a sentence. "OLiMPiC synthetic, 14,390 lines (we use 8,000)" - why 8,000? Not said.

## 4. Cut or move

- Move the entire "bar to beat on each test set" list (about 13 lines) to docs; keep one line in the README saying only tuning matters on day one. Right now it competes with the table.
- Move the "Words:" paragraph: put "staff nets" and "clean" definitions before the table, push audit/p-value detail to the audit file.
- Cut section 3 (duplicates section 2 and ARCHITECTURE.md) down to two lines, or merge into 2.
- Put "Start on day one" higher, right after the status block. A reader who has 10 minutes scrolls past six screens of results.
- Move the Rules next to Start (they are 4 lines).
- Cut the data sizes paragraph to one line; DATA.md has it.
- Add near the top: how to reach the owner/where the hackathon channel is, and who gives the lab account.

## 5. Pictures

1. `olimpic_scanned_line.png`: a scanned piano line, five flats, a song-text line above, a slur and beamed right-hand notes, bass chords. Helpful: it makes the task concrete. Mildly confusing that it shows text above and a cut-off line of previous music, so "one line = two staves, about four bars" is roughly 4 bars; fine.
2. `olimpic_synthetic_line.png`: clean engraved piano line with lyrics. Shows the gap between synthetic and scanned; helpful, but the caption does not say what to look at.
3. `grandstaff_line.png`: a clean small piano excerpt with 2/4, triplet, repeat. Looks nearly identical in type to picture 2; adds little.
4. `lieder_page.jpg`: a full Webern page, printed, high contrast, a title and a whole page, not a line. Shows that other test sets are full pages, which the text says ("64 pages"); helpful, though hardly "camera".
5. `quartets_page.jpg`: a four-stave string quartet page, with a page number 16 and a plate number E.E. 6065. Helpful for scale of difficulty; it is a scan, not a camera photo as the caption says "camera".
6. `bsb_pool_page.jpg`: a grey scan of an old keyboard score with dark bound margins and a stamp "1702"(?). The only real "old scan" picture and it is the best picture for the goal; I would move it to the top (section 1) instead of a modern-looking line.
Overall: yes, they help, but the one that shows the problem (old, grey, tilted) is the last, and none shows a model output or a damaged synthetic picture, which is the core of the method.

## 6. Marks

- First-screen clarity: 3/5. Status block is honest but dense; the first screen has the bar 0.2016, 0.2344, 0.1967, 0.1737, 0.3520 in one paragraph with five numbers and no table.
- Trust in numbers: 4/5. n is on every number, audits are marked, warnings against cross-paper comparisons. Lost one point for the unexplained spread (0.015-0.02 vs the VLM spread), the 0.03 tolerance, and whether homr 0.7.1 is clean.
- Can start in 10 minutes: 3/5. Commands are concrete, but the install needs the lab path for `data`, and GPU access goes through Ruggero with no contact or wait time.
- Plain language: 3/5. Better than usual, but "fingerprint", "tuning/confirm/sealed", "staff nets", "song-level 95% interval", "recipe" and the "Words" paragraph are jargon-heavy.

Would I take a task today: **yes**, a CPU-friendly one (the "why does homr with our own staff nets score 0.3520" question), because it needs no GPU queue.
