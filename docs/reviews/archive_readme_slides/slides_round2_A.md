# Slides round 2, cold reader A

## 1. One line per slide
1. cover: Goal is to beat "homr 0.7.1" at turning scanned piano music into a score.
2. task: Scan in, score out; example line with NED 0.17 ("36 edits for 208 symbols"); model mistook quarter rests for eighth rests.
3. data: Three picture sets: test (1,396 scanned lines), old pages (240,000, no truth), training (drawn + damaged, 156,290 lines).
4. damage: Draw a digital score, age it, train on pairs; damage improved mean 0.2566 to 0.2344.
5. bar: Score to beat is 0.2016 (homr, lower is better); OMR-NED explained; win rule needs mean of 3 at <= 0.1816.
6. how: Two routes: step-by-step (homr, copista, Audiveris) vs one network (SMT, Zeus, Transcoda, Legato). Team builds the second.
7. formats: Table of six formats; team picks LMX because round trip costs 0.0318 vs kern 0.1062.
8. opp1: homr (0.2016) and copista (0.2841), the step-by-step opponents.
9. opp2: Zeus 0.2494, Transcoda and Legato not scored.
10. ours: SMT, 10.9M parameters, ConvNeXt encoder + 8-layer decoder, LMX output; 7B model tried at 0.2436.
11. results: Bar chart; "Nobody has won yet"; best own 0.1967 but 1 run.
12. next: Four ideas (more data, new designs, other models, more real damage), each with a weak reason.
13. start: README, 20-line check, GitHub issues, open an issue before GPU job.

## 2. What I could say afterwards
- Task: yes. Scanned piano line to a score file; judged by edits. Solid.
- Data: mostly. Three sets. Not clear what "OLiMPiC" is, nor why the test set is only 1,396 lines, nor how "listed" old pages relate to anything we do.
- Score to beat: yes, 0.2016 homr, lower better, OMR-NED = edits per symbol. Win rule clear but dense.
- How OMR works: yes, as two box diagrams. Not what "find each symbol" or "word by word" actually involve.
- Formats: I know six names and that LMX was chosen. Why: the round-trip loss number, but I cannot judge it ("converting back" is not explained). I can't say what LMX looks like (only in notes).
- Opponents: homr, copista, Zeus scored; Transcoda and Legato not. I know almost nothing about what makes homr good.
- Own model: yes at the block level (ConvNeXt encoder, transformer decoder, 10.9M). Could not say why this design.
- Where we stand: partly. The 0.1967 is best but "does not count". Fuzzy: does the team currently beat homr? Answer is "not proven", and the chart title says nobody won while one bar is lower.
- What next: four ideas, but I could not say which the team would pick.
- Could not: what the pictures look like at test time vs training; what "leak check" is; what "Ruggero submits cluster jobs" means for me at a hackathon.

## 3. Order, lost thread, missing, text load
- Order is mostly good (task, data, bar, how, formats, opponents, ours, results, next, start). Data then damage then bar is a detour: damage slide cites scores (0.2566 to 0.2344) before the reader knows the metric, which is explained one slide later. Move bar before damage, or put damage after "ours".
- Lost thread: slide 7 (formats) after "how". The jump into a six-row table is where I stopped following; formats matter only when you know the model writes text. Slide 6 should say "writes the score as text" and link to formats.
- Lost thread again at slide 8-9: five opponents with scores that mean different things (1 run, not audited, not scored). Slide 9 half empty ("not scored" twice).
- Missing: one slide-level take-away at the end of results ("we are at X, need Y"); why homr is hard to beat; what the hackathon deliverable is (what counts as success in 2 days; what the user does tomorrow); a one-line explanation of who/what the team is.
- Too much text: bar (three dense paragraphs with a win rule), results (footer paragraph "Why 0.1967 does not count..." has 5 numbers), next (four cards with number-heavy "why" lines + footer), formats (table + paragraph), ours (three cards + footer with the 7B model).
- Slides fine: cover, task, damage, start.

## 4. Terms used before explained
- OMR-NED: used on slide 2 as "0.17" with no name; defined on slide 5. Slide 2 shows "0.17" and "36 edits for 208 symbols" (the latter is helpful) but never names the metric.
- OLiMPiC: appears slide 2 in notes, slide 3 sources, never explained (a dataset by Zeus authors, only on slide 9).
- "homr" first appears on cover with only "best released program"; fine, but Audiveris, copista, SMT, Zeus, Transcoda, Legato first appear on slide 6 as bare names.
- SMT: first used slide 6, expanded only in notes of slide 10 ("Sheet Music Transformer"). On slide 5 "our SMT" before that.
- LMX, kern, MusicXML: MusicXML first on slide 6 chains, defined slide 7. LMX only as a one-line gloss.
- "random starts" (bar): notes call it seed; slides say "3 random starts" with no explanation on the slide; "A start is one training run" is in the notes only.
- "95% interval for the gain, found by resampling songs": jargon, not explained.
- "leak check", "staff finder" (slide 12), "transformer", "ConvNeXt", "decoder", "encoder", "parameter", "epoch/steps", "GrandStaff", "PDMX", "OpenScore", "Llama 3.2", "ABC" (as format): none explained for a non-OMR reader. "Staves" and "system" not defined. "Beams, slurs" on slide 2 assumed.
- "Mean of 3" presented before saying 3 trainings with different random starts of the same recipe.

## 5. Numbers and claims that look wrong, lack n, or contradict
- Slide 5: "one run, not audited" for the bar the whole project is judged against; the win rule demands 3 runs but the baseline itself is 1 run. Inconsistent standard.
- Win rule: "mean of 3 ... at 0.1816 or lower" = 0.2016 minus 0.020, and "The margin 0.020 is wider than the spread between starts of our SMT (0.009 and 0.016)". What is 0.009 and 0.016 exactly (std? range? of which recipe)? No n.
- Slide 11 title "Nobody has won yet" while the chart shows our 0.1967 and an unaudited homr variant at 0.1737 both under the bar. Reasons are in the footer but the chart contradicts the headline at a glance. Also the 0.1737 and 0.3520 homr variants are in the footer, not in the chart.
- Slide 2: the example has NED 0.17 and says "That is what a score near 0.2 looks like", and notes say the page is from run "beat2.agerender.s0", i.e. that 0.1967 run, one run. 36/208 = 0.173; ok. But the example is a cherry-picked page (notes: set mean 0.1967) shown as typical; fine but not flagged on slide.
- Slide 3: "More than 240,000 listed" vs notes counts 156,290 / 14,390 / 41,598 lines for training; slide 3 body says only 156,290 "our own drawn set". Slide 12: "128,571 of our drawn lines passed the leak check" vs 156,290. Gap 27,719 unexplained on slides. Slide 10 says "8,000 OLiMPiC lines, plus 8,000 of our drawn"; the notes say 8,000-16,000 per run. Consistent, but "Training" card on slide 3 has no count of what was actually used.
- Slide 4: damage "0.2566 to 0.2344 (3 runs each)" is the claim that damage helps, but the gain 0.022 is about the size of the win margin and the spread numbers given (0.009, 0.016) are not far smaller. No interval. "Real scans are still harder" is unsupported on the slide.
- Slide 7: "kern 57 of 1,396 fail" ok. Slide 7 notes contradict the on-slide choice: at 256,000 steps "the three formats that end in LMX are equal within noise and kern alone is worse (0.3462 against 0.2548)". Fine, but then the on-slide argument (round trip cost) is not the training argument. Also 0.2548 vs the headline 0.2344 for the same family: unclear. And 0.34 vs 0.44 at 40,000 steps is a different regime than anything shown.
- Slide 10 vs 11: "256,000 steps ... best run" the 0.1967 is 1 run; 0.2344 is the "damage" mean of 3 without added drawn lines. Slide 10 text says "plus 8,000 of our drawn lines in our best run" which is the 1-run result. The reader may think the SMT is 0.1967.
- Slide 10: 7B model "2,000 steps on 8,000 lines" in slide 12, "0.2436" on slides 10, 11, 12 consistent. "came close" to 0.2344: it is worse, and the point of "might work" is thin.
- Slide 12 "taller picture alone did not help (0.2665, 1 run)" vs what? No baseline given.
- Slide 8 vs 9: scores "our scoring, 1 run, not audited" for opponents are OK, but copista's 0.2841 is "copista-28m", a variant, while detector sizes in notes (28.7M or 1.94M) are not matched.
- Slide 9: Zeus "Trained on 15,014 drawn systems" vs slide 3 "OLiMPiC synthetic 14,390 lines" in notes; 15,014 vs 14,390 differ without comment.
- Slide 1 and 8: homr is called "best released program" but copista/Zeus/Transcoda are released too; the claim "best we know" is okay but what did we compare on test sets of Transcoda and Legato? "not scored" so "best" is only among scored ones.
- Slide 13: "Ruggero submits cluster jobs for you" - unexplained person; "20-line check" with a path, no output expected.

## 6. Marks (1-5)
- Order: 3. Metric explained after use; damage before bar; formats awkwardly placed.
- Simplicity: 2. Many unexplained terms, dense win rule, many numbers per slide.
- Visuals (from markup): 4. Task slide with three panels, damage before/after, bar chart with bars from zero, chain diagrams; data slide images fine. Slide 9 and 12 are card walls.
- Brevity: 2. About five slides carry too much text for a talk (bar, formats, results, next, ours).

Would I remember three main points tomorrow? Yes, roughly:
1. The task is picture of piano music in, score out, judged by edits per symbol (lower is better).
2. The score to beat is homr at 0.2016.
3. The team's own small model (SMT) gets about 0.23 on average and 0.1967 in one run, so nobody has proven a win yet, and the team uses one network that writes LMX text.
(I would likely forget the formats table, the opponents' details and the four ideas.)
