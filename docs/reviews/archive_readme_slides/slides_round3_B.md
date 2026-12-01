# Slides round 3, cold reader B (ML PhD, 2 h, no GPU)

## 1. What I would do in 2 hours without a GPU
From the deck alone I would:
1. Clone the repo, run `python ops/score_sample.py samples/olimpic_scanned_20` (slide "start", step 2).
2. Open an issue and take a "hackathon" ticket (step 3).
Beyond that the deck does not tell me. Every idea on "next" needs training ("Ruggero submits cluster jobs", "Open an issue before any GPU job"). The only no-GPU work I can infer is: score existing outputs, look at the 0.1737 vs 0.3520 homr puzzle, inspect the paper texture ("a better texture is one of the things to try", in an aside only), error analysis of the rest-duration mistake. None of these is offered as a CPU task. The deck does not say what a CPU-only person does, how long the 20-line check takes, or whether saved model outputs exist to analyse. Verdict: NOT told. I would be guessing.

## 2. The five topics
(a) Data with examples: LANDED. Slide "data" shows three kinds of pictures with images, counts (1,396; 240,000+; 156,290) and licences. Weak points: the counts in the aside (156,290 / 14,390 / 41,598 / "8,000 to 16,000 went into each run") do not reconcile with "128,571 drawn lines passed the leak check" on "next". "More than 240,000 listed" old pages have no explained use. The "task" slide shows an input/true/predicted triple, good.

(b) How OMR works: LANDED, narrowly. "Two routes from picture to score" is clear, one picture. But it says "One network ... Zeus, Transcoda, Legato" and then copista's architecture on opp1 is "Symbol detector + small transformer", which is neither route cleanly. Also "Rules build the score" for step-by-step vs homr's "Transformer" on opp1: homr is listed under the rules route but its picture ends in a transformer. Inconsistent. How the decoder gets from text to a score is one box, "Convert the text".

(c) Formats and the choice: PARTLY. Table of six with who uses what is good. The reason for LMX is "converting back costs only 0.0318 OMR-NED, in kern 0.1062" and "57 of 1,396 fail in kern". That is round-trip loss, a ceiling, and reasonable. But the aside admits that at 256,000 steps "the three formats that end in LMX are equal within noise" and kern alone is worse "(0.3462 against 0.2548)". So the headline reason is only the conversion cost; the learnability claim is soft. "Three formats that end in LMX" is never explained. The LMX example is hidden in an aside. MEI, ABC, MIDI cost one row each and never matter to the choice.

(d) Opponents, architecture and training data in one picture each: PARTLY. Two slides, five cards, each with a chain picture and "Trained on". Good structure. Gaps: Audiveris is named on "how" but gets no card. Zeus has no inside ("its inside is not read by us"), so the picture "Line, Network, LMX" says nothing. Transcoda and Legato: no score on our test, no data detail beyond Lieder/Quartets; Legato's training data is absent. copista "Trained on pages drawn from 28,000 PDMX scores" vs aside "87K, source not stated": contradiction left in the notes. homr "part of PDMX" is vague. Legato "needs a Meta model we cannot get in the EU": why does that matter to me? Not our model; it is a reason it is unscored, fine, but a reader does not know if it is an opponent worth beating.

(e) Next steps with reasons: PARTLY. Four cards, each with a "Hint", which is what the brief asked for. But the hints are weak or mismatched:
- More data: hint compares a 1-run 0.1967 with a 3-run mean 0.2344. A single run against a mean.
- New designs: "bigger encoder, or step-by-step route" has no reason it would work; the hint is a negative result (taller picture did not help) 0.2665 (1 run) vs 0.2566 (3 runs), again single versus mean.
- Other models: the hint compares 7B (3 runs, 2,000 steps) with SMT (256,000 steps). The aside admits "not like for like". The "reason it might work" is a confound, presented as encouragement.
- More real damage: best hint, 3 vs 3.
Also "Four ideas" but the user brief asked other architectures, data, models: "damage" is a fourth; fine. No ranking, no cost, no statement of which are feasible in 2 days.

## 3. Claims stronger than the evidence, mean-vs-single-run, missing n
- Cover: "homr 0.7.1, the best released program we know". Evidence: a single, unaudited run by us on one test set; also "Retrained homr: 0.1737 (not clean) and 0.3520 (clean)" shows the number is sensitive to leakage. Is 0.2016 itself clean? The deck does not say.
- "results": bars mix "(1 run)" and "(mean of 3)" on one axis and rank them. 0.1967 (1 run) is drawn shorter than homr, so visually "ours beats homr" while the title says "Nobody has won yet". The deck relies on the footnote. This is the central mean-vs-single-run mix.
- "task": the example is 0.17 on one page while the set average is 0.1967 only in the aside. A cherry-picked, better-than-average line, shown as the headline example. The aside admits "run beat2.agerender.s0 (one run...)".
- "damage": "Damage moved our mean from 0.2566 to 0.2344 (3 runs each)". The spread between starts is stated on "bar" aside as 0.009 and 0.016, so a 0.022 gap is ~1.4 to 2.4 spreads at n=3. No interval is given. "Moved" implies cause; the damage code is a re-implementation, and the texture tiles visibly.
- "bar": "A win: mean of 3 at 0.1816 or lower" and "every start below 0.2016". Stated well, but "A win also needs a 95% interval ..." only in an aside; the slide's win rule is incomplete.
- "ours": "plus 8,000 of our drawn lines in our best run": best run selected out of how many? Selection on the test set is not addressed. "One run took about 8 H100 hours" is the only cost, fine.
- "opp1/opp2": opponent numbers "our scoring, 1 run, not audited" is honest, but copista-28m 0.2841 vs paper numbers are in other test sets; the aside covers it. Zeus trained on "15,014 drawn systems" vs OLiMPiC's 14,390: not reconciled.
- "formats": "LMX beat kern at 40,000 steps (0.34 against 0.44, 5 runs each)" in the aside, and the slide body hides that the gap vanished at 256,000 steps for the other formats. Body states only the favourable round-trip number.
- "ours": 7B mean 0.2436 vs SMT 0.2344 shown as a comparison; different steps and likely different data.
- Missing n: "0.0318" and "0.1062" round-trip (on what, 1,396 lines? deterministic, probably fine); "0.3520 / 0.1737 1 run each" given n but not audited; "128,571 passed the leak check" no definition of the leak check; "More than 240,000 listed".

## 4. First slide to cut
"opp2" (Zeus, Transcoda, Legato): two of three cards are "not scored on our test", the third has an unread inside. It adds names and no comparison. If one slide must go, cut it and fold Zeus into one line on "results". Second choice: "formats" shortened to LMX plus kern only.

## 5. Marks (1-5)
- Order: 4. Task, bar, data, how, formats, opponents, ours, damage, results, next, start is logical. The "how" slide comes after data, and the cover's order line matches. The damage slide interrupts between "ours" and "results" slightly.
- Honesty: 4. Very open about n and "not audited", and several asides confess limits. Docked because the favourable single run (0.1967) is the one drawn, the example page is better than average, and several soft spots (LMX equal within noise, not like for like) are only in notes the audience never sees.
- Simplicity: 3. Plain words mostly, but abbreviations pile up: OMR-NED, SMT, LMX, kern, PDMX, OLiMPiC, GrandStaff, MEI, ConvNeXt, "random start", "leak check". "Three formats that end in LMX" is opaque. Several slides are dense (results, next).
- Visuals: 3. Good: the task triple image, the damage before/after, the results bar chart, the architecture chains. Weak: formats is a text table, opp2 chains carry no information, the bar chart mixes n=1 and n=3 on one axis with no visual encoding for n (no error bars, no hatching).
