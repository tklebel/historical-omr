# Cold read of the OMR deck, round 1, reader C

Read: deck.json and the 12 slides in order (cover, data, how, formats, lmx, bar, opp1, opp2, ours, results, next, start).

## 1. The argument in 5 sentences

1. Old sheet music has no true scores, so we train on digital scores drawn as pictures and damaged to look old, and test on 1,396 real scanned piano lines.
2. There are two kinds of OMR system (step by step, one network), and we build the one-network kind that writes LMX text.
3. The number to beat is homr 0.7.1 at 0.2016 (OMR-NED, lower is better), and a win needs a mean of 3 random starts at 0.1816 or lower.
4. Nobody has won: our best single run is 0.1967, but our means of 3 are 0.2344 (damage) and 0.2566 (no damage).
5. Four untested ideas (more data, other architectures, other models, more real damage) are offered, then a four-step start.

The deck is honest in tone but it is a status report plus a to-do list. It does not say what is new or why anyone should care about this task. "Nobody has won yet" is the headline of a talk that has no result.

## 2. Order

The order is mostly logical but the weak part is the front. Problems:

- The cover is followed by data, then how OMR works, then formats. A cold audience gets 4 slides of background (data, two routes, six formats, LMX) before they learn the goal. The goal ("beat 0.2016") only arrives on slide 6.
- Formats takes 2 slides (formats table + LMX justification) before the test. LMX is a detail, not the core argument.
- Opponents (slides 7-8) come after the bar. But the bar is itself an opponent (homr). The opponent slides then repeat the number.
- "Our model" comes after the opponents and before results. Fine.

Proposed order (9 slides):

1. Cover, with one picture of an old page and the question: "can a small open model beat homr on scanned piano?"
2. The task and the data (merge `data` + the picture-in half of `how`): old page in, MusicXML out, with the three data sources.
3. The test and the bar (`bar`), moved up. State the win rule here.
4. Two routes (`how`) with the opponents hung on the diagram (homr, copista on route 1; Zeus, Transcoda, Legato on route 2). This replaces opp1 + opp2 (4 slides to 2, or to 1 with a table).
5. Our model (`ours`), with the one-line reason for LMX (merge `lmx` here, drop `formats`).
6. Where we stand (`results`).
7. What to try next (`next`).
8. Start (`start`).

## 3. Claims beyond their evidence

Numbers without n, or with an n that does not match the claim:

- `data`: "1,396 scanned piano lines", "240,378 pages", "156,290 of ours, 14,390 OLiMPiC, 41,598 GrandStaff" are counts, not scores, fine. But `next` says "We have 128,571 usable rendered lines". 156,290 on the data slide against 128,571 on the next slide: the deck never says why they differ (before and after filtering?). See section 6.
- `lmx`: "0.0318 ... against 0.1062 for kern": no n (it is a deterministic round trip, say so). "0.34 vs 0.44 ... 5 starts each": has n. "Honest limit ... (n=3 each)": kern 0.3462 vs 0.2548 has no n stated for kern. And the headline "Why we settled on LMX" rests on a 40,000-step, 8,000-line comparison; at 256,000 steps the three LMX-ending formats are equal within noise, so the real reason is the 0 of 1,396 failed conversions. The slide leads with the weaker evidence and buries the caveat in small print.
- `lmx` floor of 0.0318: this is larger than the 0.020 margin that defines a win (0.2016 to 0.1816). The deck never says whether homr's 0.2016 pays a similar conversion cost. A reader will ask: is the bar fair? Not answered.
- `bar`: "0.2016 ... One run, not audited." Honest, but then the whole deck is built on a bar that is one unaudited run. "The 0.020 margin is wider than the spread between starts of our own model" (aside): no number for the spread, no n. Unsupported as written.
- `bar`: "an interval for the gain that excludes zero": which interval, over what (lines? starts)? Not said.
- `opp1`: "Our score: 0.2016, n=1" and "0.2841 (28m), n=1": have n. The training-data lines for homr and copista are from papers/READMEs, source not given on the slide.
- `opp2`: Zeus "0.2494, n=1": ok. "Zeus's inside is not read by us" (aside) yet the slide lists "8 simple picture changes, 500 epochs on one A100": read from somewhere, unclear.
- `results`: "ours: SMT, damage + rendered lines (n=1) 0.1967": the best bar is the only one with n=1 and it is the one shown in the accent colour at the top. The "also" line gives homr transformer "0.1737 with released staff nets (not clean)": a number that beats the bar by 0.028, labelled "our claims, not audited". A hostile reader sees the deck displaying two sub-bar numbers (0.1967, 0.1737) while saying "nobody has won". That is consistent but needs one sentence on why they do not count.
- `ours`: "One run of the best recipe took about 8 hours on one H100 card": no n.
- `next`, "Why it might work" lines. These read as results in places:
  - More data: "adding 8,000 rendered lines took one run from 0.2344 to 0.1967." This compares a mean of 3 (0.2344) with a single run (0.1967). The "took one run from" wording is wrong: it is not the same run. This reads as a result and is a mean-vs-single comparison. Fix: "mean of 3 without rendered lines 0.2344; one run with them 0.1967".
  - Other models: "our 7B model matched the small SMT (0.2436 against 0.2344, n=3)": 0.2436 is worse than 0.2344, and "after only 2,000 steps on 8,000 lines" vs 256,000 steps for SMT is not a like-for-like. "Matched" is generous. It is also a mean-of-3 for the 7B, so that one has n, but the spread is not given, so "matched" is untested.
  - More real damage: "damage moved the mean from 0.2566 to 0.2344 (n=3 each)". Ok, n given, but no spread, so no way to tell if 0.022 is outside noise (and the win rule itself demands 0.020 as the meaningful gap). "Real scans are still worse" is not quantified.
  - Other architectures: "A taller picture alone did not help (0.2665, n=1)": one run is used as evidence against; the deck's own rule is "one run never counts", applied only to wins.
  - The aside says "Every reason above is a hypothesis from one to three runs, not a result", which is right, but the aside is not on the slide. The slide text should say it, not the speaker notes.
- `opp2`: Transcoda and Legato "not scored" on the tuning set, so they are listed as opponents but never compared. Fine, but `results` omits them without saying so. Also "tuning set" here against "test" on `data`/`bar`: see section 6.

## 4. Cut or merge (brief: few slides)

12 slides for a stated "Five minutes" (cover aside) is too many; this is more like 20 minutes.

- Cut `formats` (the six-format table). Nobody needs six formats in five minutes. Keep one line: "we output LMX, a flat text form of MusicXML".
- Merge `lmx` into `ours` (one card: "LMX: 0 of 1,396 conversion failures; kern: 57"). Drop the 0.34 vs 0.44 claim or move it to the notes.
- Merge `opp1` + `opp2` into one slide, or fold into `how` as labels on the two chains. The two slides carry almost the same card layout; the "trained on" detail (15,014 systems, 31,800 pages, 87K pages) is for the README.
- Merge `data` into `how` or `bar`.
- Merge `start` with `next` or keep `start` alone and make `next` shorter.
- Target: 7 to 8 slides. Suggested set: cover, task+data, two routes + opponents, the bar, our model, where we stand, next, start.

## 5. Visuals to add

- `cover` or `data`: a real before/after pair: a scanned old line, the same line drawn clean, the true score. The data slide has three small images but they are labelled as data sources, not as a story. Show one real scan, one damaged render, side by side.
- `how`: animate the chain boxes in sequence and show the failure mode ("an early mistake carries on") by turning one early box red and the later boxes grey. Right now the key difference between the routes is only in the speaker notes.
- `bar`: a number line from 0.30 to 0.15 with the bar at 0.2016, the win line at 0.1816, and the best single run at 0.1967 sitting between. This one picture explains "one run is not a win" better than three paragraphs.
- `results`: add error whiskers (min to max of 3 starts) on the mean bars, and mark the win line at 0.1816 as a vertical rule. As drawn, the bars suggest "ours vs theirs" with no spread. Reveal bars one at a time, ending on the win line.
- `lmx`: the example line is shown as text; show it next to the rendered bar of music it encodes (the notes in the alt text/notes are D4, G4), with colour-coded tokens. The explanation sentence is carrying what a picture would do in a second.
- `ours`: the chain is a good diagram. Add the training-data mix as a stacked bar (8,000 OLiMPiC + 8,000 rendered) rather than prose.
- `next`: put a small icon per idea and the one number that motivates it; the four cards are text walls.

## 6. Contradictions between slides

- Training data size: `data` says training lines are "156,290 of ours, 14,390 OLiMPiC, 41,598 GrandStaff" (about 212,000). `ours` says "8,000 OLiMPiC lines, plus 8,000 rendered lines". `next` says "128,571 usable rendered lines and trained on 16,000". Three different totals, and 156,290 against 128,571 for "our rendered lines" is unexplained. Also "trained on 16,000" includes the 8,000 OLiMPiC lines, so "128,571 usable rendered lines ... trained on 16,000" mixes the pools.
- Test vs tuning set: `data`, `bar`, `results` call the 1,396 lines "the test"; `opp2` says "On our tuning set: not scored". If the 1,396 lines are also used to tune, the win rule is not a clean test. Either they are the same set (then call it tuning, and say there is a held-out test) or they are different (then say which).
- "Nobody has won" (`results`) against "the 0.1737 homr transformer retrained by us" (below the bar) and the 0.1967 single run: both are under 0.2016. Explained only by the rule, never on the slide as a contradiction to resolve.
- `how` says "We build the second kind: one model, no hand-made rules. It needs many training pictures." Then `next` proposes "a step-by-step route like homr" and the homr-transformer-retrained result is itself a step-by-step run. Not contradictory, but the deck claims we build one kind and reports results from the other.
- `ours`: "Picture of one piano line, grey, height 256" against `next`: "A taller picture alone did not help (0.2665, n=1)". Fine, but 0.2665 appears nowhere in `results`, so a reader cannot place it among the other numbers.
- `lmx`: "0.34 vs 0.44" (40,000 steps) and "0.3462 against 0.2548" (256,000 steps) are both kern vs LMX numbers at different steps; 0.3462 for kern at 256k is lower than 0.44 at 40k, ok, but 0.2548 vs 0.34 at 40k means LMX improved by 0.09 and kern by 0.10 with more steps. Not a contradiction, but the two slides of numbers are on one slide with no plot and the reader has to do this arithmetic.
- `cover` aside: "Five minutes" against 12 slides.
- `results`: "ours: SMT, damage (mean of 3) 0.2344" vs `lmx`: "at 256,000 steps the three formats that end in LMX are equal within noise ... 0.2548". 0.2548 is close to the no-damage 0.2566, so presumably the same recipe; not stated.

## 7. Marks (1-5)

| Criterion | Mark | Why |
|---|---|---|
| Order | 2 | Four background slides before the goal; the test arrives at slide 6; opponents after the bar that is one of them. |
| Honesty | 4 | Unusually careful (n on most numbers, "one run is not a win", "not audited", "not read"). Loses a point for the mean-vs-single comparison in `next`, "matched" for 0.2436 vs 0.2344, the tuning/test wording, the unexplained 0.0318 floor against a 0.020 margin, and leaving the key caveats in speaker notes. |
| Simplicity | 3 | Plain words, good explanation of OMR-NED. But 12 slides, six formats, five opponents with training-set details, and a win rule with three conditions are too much for five minutes. |
| Visuals | 2 | One real bar chart and a few chain diagrams; the rest is cards of text and a table. No before/after image story, no win-line, no spread. |
