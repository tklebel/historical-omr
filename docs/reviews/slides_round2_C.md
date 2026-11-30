# Cold read, round 2, reader C (13 slides)

## 1. The argument in 5 sentences
1. The team wants to beat homr 0.7.1 at turning scanned piano lines into scores ("Goal: beat homr 0.7.1, the best released program we know").
2. The score is OMR-NED (edits per symbol, lower is better); homr gets 0.2016 on 1,396 test lines, and a "win" needs a mean of 3 runs at 0.1816 or lower.
3. Training data is drawn scores, damaged to look old; the team's own small model (SMT, 10.9M parameters) is trained on 8,000 to 16,000 lines.
4. Best single run is 0.1967 and the best 3-run mean is 0.2344, so "Nobody has won yet".
5. Four untested ideas (more data, new designs, other models, more realistic damage) are offered, plus a start-today checklist for the hackathon.

## 2. Is the order right? Proposed changes
Mostly good (goal, picture in/score out, data, then rivals, then standing). Problems:
- The metric is defined on slide 5 ("bar") but used earlier. Slide 2 shows "0.17 ... 36 edits for 208 symbols. That is what a score near 0.2 looks like" with no definition and no "lower is better". Slide 4 says "Damage moved our mean from 0.2566 to 0.2344 (3 runs each)": a reader cannot tell if that is good or bad. Move "bar" to slot 3, directly after "task", or put a one-line definition on "task" ("0.17 = 17 edits per 100 symbols; lower is better").
- "SMT" appears first on slide 5 ("our SMT") and "how", and is expanded only in a speaker note on slide 10. Define it at first use.
- "how" lists homr, copista, Audiveris, Zeus, Transcoda, Legato, SMT before any of them is introduced. Either cut the names there or move "how" after the opponents.
- The "damage" slide comes before the reader knows what the model is. Put "ours" (model) before "damage", or merge damage into "data".
- "formats" is the weakest link in the story. It is a lookup table the audience cannot use in a talk. Move to appendix; keep one sentence on LMX in "ours".
- Proposed order: cover, task, bar, data (with damage as a half-slide), how, opponents (1 slide), ours, results, next, start. Ten slides.

## 3. Claims beyond evidence
Numbers without n (or with n only in notes):
- Cover/bar: "0.2016 ... One run, not audited." OK, n=1 given, but everything hangs on this single unaudited run; the threshold 0.1816 is built from it. Nobody is told whether homr is deterministic.
- "The margin 0.020 is wider than the spread between starts of our SMT (0.009 and 0.016)." No n for those two spreads, and which recipes? Two numbers with no label.
- Task slide: "36 edits for 208 symbols" is one page, chosen from one run. n=1 page; shown as "what a score near 0.2 looks like". Is this page typical or picked? Not said.
- Formats: "writing the true scores in LMX and converting back costs only 0.0318 OMR-NED, in kern 0.1062" no n of lines on the slide (1,396 implied). Note: "0.34 against 0.44, 5 runs each", "0.3462 against 0.2548 (3 runs each)": 0.2548 matches no row on the results slide (0.2566, 0.2344, 0.1967). Which recipe?
- Zeus 0.2494 and copista 0.2841: "1 run, not audited" is given. Transcoda/Legato "not scored".
- "Trained on 15,014 drawn systems" (Zeus), "87K" copista pages: sourced from papers, fine, but in notes only.
- Ours: "0.2436 (mean of 3)" for the 7B model with "2,000 steps on 8,000 lines" fine; "A taller picture alone did not help (0.2665, 1 run)" ok but compared to what mean? Baseline for that comparison is not given.
- homr variants "0.1737 ... and 0.3520 (clean). One run each, our claims, not audited." Disclosed, but an unexplained puzzle sits on two slides.
- "One run of the best recipe took about 8 H100 hours" (notes) n=1 estimate.

"Why it might work" lines that read as results (slide "next"):
- More data: "without them the mean is 0.2344 (3 runs); with 8,000 added, one run scored 0.1967." This is a mean of 3 against a single run, the exact complaint from round 1. A single run can beat a 3-run mean by luck; the spread you quoted yourselves is 0.009 to 0.016, and the gap here is 0.038, but still the slide invites the conclusion "more data works". Also the bold heading "Why it might work" is then followed by the strongest-looking number in the deck.
- Other models: "came close ... 0.2436 against 0.2344 (3 runs each)": lower is worse here, so "came close" is spin; it is 0.009 worse, about the spread between starts. Also the 7B model got 2,000 steps vs SMT 256,000 steps. Not like for like and not said on the slide.
- More real damage: "damage moved the mean from 0.2566 to 0.2344 (3 runs each)" is a real result about synthetic damage, used as evidence that "more real damage" helps. That is an extrapolation.
- New designs: "homr's transformer is wider" is a guess with no evidence; the only measured fact on that card is a negative one.
The closing line "Every reason is a guess from 1 to 3 runs" is honest and helps, but the card bodies still read as findings.

Mean-vs-single-run comparisons still present:
- Results slide mixes "(1 run)" bars and "(mean of 3)" bars in one sorted chart. Labelled, but the sorting puts a single run at 0.1967 above the 3-run means as if comparable. The slide text then explains why it does not count, which is good.
- "next" slide, More data card (above): still the same mean vs single.
- Damage slide: "0.2566 to 0.2344 (3 runs each)" is mean vs mean: fine, but no spread shown, so a reader cannot see if 0.022 exceeds noise given the stated 0.009 to 0.016 spreads. It might not by much.

## 4. Cut or merge
- Cut/appendix: "formats" (slide 7). Keep LMX sentence.
- Merge opp1 + opp2 into one table (name, route, trained on, our-scored OMR-NED, n). Six names with chains per card is still a lot; Transcoda and Legato cards say "not scored" and could be one line.
- Merge "damage" into "data".
- "start" can fold into the cover or last-slide footer if time is short.
- Result: 13 to 10 slides, or 9 with start merged.

## 5. Missing visual
- No curve or plot of any real result (a score vs number of lines or vs steps). The only chart is a bar list.
- No error bars or individual dots for the 3 runs on the results chart; the entire "one run is not a win" argument is not shown. Draw each run as a dot.
- Task slide picture is good. Missing: one picture of homr output on the same line next to ours, so the audience sees what 0.20 vs 0.25 means.
- No picture of the real old page output (the 240,000 unlabelled pages) even though the project is named "historical".
- No real-vs-synthetic damage side by side (the notes admit the texture visibly tiles).

## 6. Figures that contradict or confuse across slides
- 0.1967 is "ours: SMT, damage + drawn lines (1 run)" on results, but on the task slide's note it is "the set average of that run"; and on "ours" the recipe is "8,000 OLiMPiC lines, plus 8,000 of our drawn lines in our best run". The 0.2344 recipe is "SMT, damage" without those drawn lines. The slides never state what the 0.2344 runs were trained on, so "with 8,000 added" mixes two changes.
- Line counts: 156,290 drawn lines (data), 128,571 "passed the leak check" (next), 14,390 OLiMPiC and 41,598 GrandStaff (notes), 15,014 Zeus, 8,000 to 16,000 used per run. It is never said why the used amount is so small.
- "homr 0.7.1, the score to beat (1 run)" 0.2016 versus "homr variants we retrained score 0.1737 and 0.3520": a retrained homr scoring 0.1737 is better than the bar; the deck says "not clean" but the bar remains 0.2016. A reader will ask why the bar is not 0.1737. Also, "best released program we know" (cover) vs a variant of homr already below the win threshold on the same set.
- LMX "equal within noise" at 256,000 steps vs the 0.2548 in the formats note; 0.2548 does not appear on results.
- "0.17" on task slide vs "0.1967" "set average of that run": the page is 0.17, fine, but "model wrote three eighth rests where true score has quarter rests": a single error type; the 36 edits is not explained by that.
- "Mean of 3 random starts at 0.1816 or lower, every start below 0.2016" and "spread between starts (0.009 and 0.016)": spreads this large mean a 3-run mean has noise of about 0.005 to 0.009; not discussed.

## 7. Earlier complaints
- Metric defined after first use: PARTLY fixed. Defined on slide 5 but used on slides 2 and 4. Still a complaint.
- Goal not stated: FIXED (cover lead).
- No input-to-output picture: FIXED (slide 2 is good).
- Opponent slides too dense: PARTLY fixed. Two slides, each with chain + text + number, but six systems and four formats are still a lot to absorb; "how" slide is dense with names.
- Mean-of-3 vs single run in "next": NOT fixed. The More data card still compares 0.2344 (mean of 3) with 0.1967 (one run), as "why it might work". Labelled honestly, still the same comparison.
- Unexplained terms: PARTLY fixed. OMR-NED, random start now explained. Still unexplained on slides: SMT (first use), LMX on first use at "how"/"formats" without a gloss until later, "leak check", "staff finder", "PDMX", "OpenScore Lieder and Quartets", "GrandStaff", "ConvNeXt", "decoder", "not audited", "not clean", "retrained homr variants", "drawn lines" vs "systems" vs "lines", "steps", "kern".

## 8. Marks (1 to 5)
- Order: 3. Good skeleton, but metric late, SMT undefined at first use, "how" names rivals before introducing them, formats slide is a detour.
- Honesty: 4. Unusually candid (n on almost every number, "Nobody has won yet", "Every reason is a guess"). Loses a point for the mean-vs-single "why it might work" card, for "came close" on a worse score, and for leaving the homr 0.1737 puzzle hanging while keeping 0.2016 as the bar.
- Simplicity: 3. Too many named systems, datasets and formats for 10 minutes. A lay-ish reader gets lost at "how" and "opp2".
- Visuals: 3. Task picture is excellent; bar chart is clear. But no run-level scatter, no model-output comparison, chain boxes carry little information.

Serious-or-not verdict: serious team (pre-registered win rule, n everywhere, no claimed win); the deck should show the 3-run spread visually and stop using single-run 0.1967 as a reason for anything.
