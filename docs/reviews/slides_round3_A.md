# Cold read, round 3, reader A (software engineer, no ML, no music)

## 1. The project in 6 sentences
1. The team wants a program that turns a scan of old piano sheet music into a digital score ("Picture in, score out").
2. The target is to beat "homr 0.7.1", an existing program, whose error rate is 0.2016 (lower is better).
3. Error rate = edits needed to fix the output divided by the number of symbols, so 0.20 is about 20 wrong symbols in 100.
4. The team trains a small neural network ("SMT", 10.9 million parameters) on score pictures they draw by computer and then "age" with fake scan damage.
5. Their best single run (0.1967) is below homr, but a win needs a mean of 3 runs at 0.1816 or lower, and their best repeated mean is 0.2344, so nobody has won.
6. At the hackathon we read the README, run a 20-line check, pick a GitHub issue (more data, new designs, other models, more realistic damage), and ask Ruggero to run any GPU job.

## 2. Per slide: what I remember, words I did not get
- cover: "Beat homr." Unknown: "homr", "OMR" (explained in the small line, but "optical music recognition" is just a name swap), "scanned" fine.
- task: The 3-panel picture with the wrong rests; "0.17 = 36 edits / 208 symbols". Unknown: "eighth rests", "quarter rests", "slurs", "beams" (I have no music background; I cannot judge "it got the notes right"). "OLiMPiC" in notes only. Also "0.17" appears with no name: it is the metric, not named until the next slide.
- bar: "0.2016, lower is better; one run never counts." Unknown: "OMR-NED" (defined right there, ok), "random starts" (explained only in the notes: "one training run that differs ... in its random seed"), "95% interval" (notes only), "SMT" (first used in the notes, not in the text).
- data: Three kinds of pictures: test, old pages, training. Unknown: "OLiMPiC", "GrandStaff", "true score", "piano line = one system, two staves, brace" (notes only), "leak check" is later. "Old pages: we only look" - why list 240,000 if unused? Confusing.
- how: Two routes, "step by step" vs "one network". Unknown: "staves", "MusicXML", "transformer", "rules build the score", "Audiveris, Zeus, Transcoda, Legato" (names dropped with no context), "SMT" expanded here.
- formats: LMX is our choice. Unknown: "XML", "kern", "MEI", "ABC", "MIDI", "clefs, beams, voices". I remembered only "LMX, because round trip costs 0.0318 vs 0.1062". Six formats is a lot for someone who will never touch them.
- opp1: homr = small networks then a transformer; copista 0.2841. Unknown: "270 kinds of symbol", "PDMX", "OpenScore Lieder", "GrandStaff", "AGPL" (notes), "detector".
- opp2: Zeus 0.2494; Transcoda and Legato "not scored". Unknown: "Llama 3.2", "kern", "ABC", "Meta model we cannot get in the EU". Two of three cards have no number, so why show them.
- ours: Pipeline picture -> ConvNeXt encoder -> 8-layer decoder -> LMX words. Unknown: "ConvNeXt", "encoder", "decoder", "stages, blocks", "184 kinds", "steps", "H100 hours", "decoding".
- damage: Best picture for me: clean line above, aged line below. Remember: "Damage moved mean from 0.2566 to 0.2344 (3 runs each)".
- results: Bar chart of 7 systems. I remember "nobody has won, best single run 0.1967 beats homr but it is one run". Unknown: "clean / not clean" (retrained homr 0.1737 not clean, 0.3520 clean): undefined at this point.
- next: Four ideas with hints. Remember "More data: 128,571 drawn lines, we used 8,000". Unknown: "leak check", "clean staff finder", "fine-tune", "pretrained".
- start: Four steps. Remember "open an issue before GPU job".

## 3. Order
Mostly fine: problem -> metric -> data -> how it works -> opponents -> ours -> results -> to-do. Moves I would make:
- Move the "how" slide (two routes) before "data" or right after "task". Right now data and the format table come before I know what a "line", "staff" or "true score" means in the system.
- "formats" (six rows) interrupts the flow between "how" and the opponents. Cut to one sentence ("we write scores as text called LMX") or move to backup. The opponents slides then need "kern/ABC" removed too.
- "damage" comes after "ours", but "Scan damage" already appears on "ours" and "Training" on "data". Put damage directly after "data" (training pictures) or merge.
- "results" repeats numbers from bar, opp1, opp2, ours, damage. OK as a summary but 5th time I see 0.2016 and 0.2344.
- Retrained homr 0.1737 / 0.3520 appears on results and next without explanation. Either explain or drop.

## 4. Too heavy to read while listening
- formats: a 6x3 table at 34 px plus a long "Why LMX" sentence with 3 numbers.
- results: seven bars each with a long label, plus a dense footer: "Best repeated result: 0.2344. A win needs a mean of 3 at 0.1816 or lower; 0.1967 is one run. Retrained homr: 0.1737 (not clean) and 0.3520 (clean), 1 run each, our claims, not audited."
- opp1 / opp2: pipeline mini-diagrams inside cards plus training-data names plus a score plus a caveat, per card.
- ours: 4-box chain plus three cards plus a footer paragraph ("The design is from the SMT paper ... 7-billion-parameter ... 0.2436 (mean of 3)").
- next: each card has an idea, a sentence and a hint with numbers; footer adds a puzzle.
- bar: "A win: the mean of 3 random starts at 0.1816 or lower, and every start below 0.2016." Needs to be heard twice.
- 13 slides in 10 minutes is under 50 s each; formats, opp1, opp2, ours, results each need more.

## 5. Contradictions and missing n
- Cover/bar say the goal is beat 0.2016; results shows ours at 0.1967 (below it) under "Nobody has won yet". Correct per the win rule, but a listener reads it as "you already beat it". Needs one spoken sentence.
- task slide: the example run's page score is "0.17", the set average of that run is 0.1967 (notes only). On the slide 0.17 sits next to the headline number 0.2016 and looks like a better result.
- task: "run beat2.agerender.s0 (one run)" in notes only; slide shows 0.17 with no n.
- bar: homr "1 run, not audited"; fine. But the win rule says "3 random starts" while homr itself is 1 run (deterministic, ok, never said).
- opp1: homr 0.2016 "our scoring, 1 run"; results later gives "retrained homr 0.1737 / 0.3520, 1 run each". Same program, three numbers.
- opp2: Transcoda and Legato "not scored" yet listed as opponents; Transcoda on the "formats" slide also "kern" which "is worse" (notes).
- ours: "256,000 steps ... in our best run" but next/Other models says SMT after "256,000" steps vs 7B "2,000" steps: not like for like (said only in notes).
- ours says best run uses 8,000 + 8,000 lines; next says "128,571 passed the leak check; we trained on 8,000" (8,000 of which: drawn, or total?). Data slide says "Only 8,000 to 16,000 lines went into each run" (notes). Three phrasings.
- "A win" uses "random starts"; results labels use "mean of 3" and "(1 run)": consistent, but "ours: SMT, damage + drawn lines (1 run) 0.1967" is the only 1-run SMT bar and visually the best of "ours".
- formats slide: "Every test line converts in LMX; 57 of 1,396 fail in kern" vs notes "kern alone is worse (0.3462 vs 0.2548)" vs table claim cost 0.1062: these are different kinds of numbers (round-trip vs trained) with the n only in notes.
- next / More data hint: "one run with 8,000 added scored 0.1967; mean without is 0.2344 (3 runs)" fine, labelled as a guess. The "Data" slide says old pages "more than 240,000 listed" with no n source.
- Bars on results are drawn with different n mixed in one chart without visual marking of 1-run vs 3-run bars.

## 6. Marks (1-5, 5 best)
- Order: 3.5. Clear arc, but formats and the doubled training-data/damage placement hurt.
- Simplicity: 2.5. Too many unexplained names (homr, copista, Zeus, Transcoda, Legato, PDMX, OpenScore, GrandStaff, ConvNeXt, kern, MEI, ABC).
- Brevity: 2. formats, opp1, opp2, ours, results, next are paragraph-dense.
- Visuals: 3.5. The task panel image and the damage before/after are good; the bar chart is good; the rest is boxes and text.

## What the participant should do after the talk (as I understood it)
Read the README, run the 20-sample scoring command to confirm the setup works, choose a GitHub issue labelled "hackathon" or an old experiment from docs/EXPERIMENTS.md (more data, new model designs, other pretrained models, more realistic scan damage), open an issue before any GPU use, and report results with the number of runs. The goal is to get a mean of 3 runs at 0.1816 or lower on the 1,396-line test. What I could not tell: how to get the data, who "Ruggero" is, and whether I am expected to write code or just run experiments.
