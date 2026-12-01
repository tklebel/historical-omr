# Cold read, deck round 1, reader A

## 1. One line per slide

1. cover: Talk on reading old sheet music by computer (OMR); promises data, how it works, formats, opponents, next steps. Speaker note says "Five minutes" while the brief is 10.
2. data: Three data groups: test (1,396 scanned piano lines with true scores), old pages (240,378, no truth, only looked at), training (drawn lines, 156,290 + 14,390 + 41,598). Three pictures. Unclear what "OLiMPiC", "GrandStaff", "BSB" are.
3. how: Two routes: step-by-step (find staves, symbols, rules build score, MusicXML) vs one network writing text word by word. Team builds the second. Good diagram.
4. formats: Table of six formats (MusicXML, MEI, kern, LMX, ABC, MIDI). LMX is "our target", MusicXML is where "we score".
5. lmx: Why LMX: example line, conversion cost 0.0318 vs 0.1062 (kern), 0 vs 57 failures, 0.34 vs 0.44 in a model comparison. Then a "honest limit" that undercuts the case at long training.
6. bar: One number to beat: homr 0.2016, defined metric OMR-NED, a win needs mean of 3 at 0.1816 and every run below 0.2016.
7. opp1: homr and copista, two step-by-step systems with pipelines and training data lists. Scores 0.2016 and 0.2841.
8. opp2: Zeus, Transcoda, Legato, one-network systems. Only Zeus scored (0.2494); two "not scored".
9. ours: Our model SMT, 10.9M parameters, ConvNeXt encoder plus 8-layer decoder, LMX 184 words, 256,000 steps, damage, greedy decoding. Architecture is from someone else's paper.
10. results: Bar chart, 7 rows. Our best single run 0.1967 beats homr 0.2016 but n=1; the mean of 3 is 0.2344. "Nobody has won yet."
11. next: Four ideas (more data, other architectures, other models, more real damage), each with a reason; plus an open puzzle about homr.
12. start: Four steps to begin: README, 20-line check, issues labelled hackathon, open an issue before GPU. "One run is not a win."

## 2. What I could say afterwards

- Data: test = 1,396 real scanned piano lines with true scores; 240k old scanned pages with no labels; training = digital scores rendered to pictures and made to look damaged. I could not say what the old pages are for (only "we look at them"), nor what OLiMPiC / GrandStaff are (data sets, apparently), nor why piano lines.
- How OMR works: picture in, music file out. Either a chain of small steps (find staves, find symbols, assemble with rules or a network) or one network that writes the score as text. I understand this well after slide 3.
- Formats: six exist. Team uses LMX as model output (a flattened MusicXML in one line of words) because it loses less when converted back (0.0318 vs 0.1062) and fails less. Scoring is done in MusicXML. I could not say what "cost of the format" is in plain terms, only that lower is better.
- Opponents: homr (step by step, current bar 0.2016), copista (step by step, 0.2841), Zeus (one network, outputs LMX, 0.2494), Transcoda (page-level, kern, not scored), Legato (vision LLM, ABC, cannot be run). I can't say which are "serious" and I can't say what separates them beyond pipeline vs one network; licences and training sets are listed but I don't know why I care.
- Own model: SMT, small (10.9M) image-to-text net, trained from scratch on 8,000 real + 8,000 drawn lines, with damage. Best single run 0.1967, mean of 3 is 0.2344. There is also a 7B vision-language model at 0.2436 (appears first on slide 10, never introduced in the model slide).
- Where we stand: not yet better than homr in a statistically sound sense; best single run slightly better, mean of 3 clearly worse (0.2344 vs 0.2016, and needs 0.1816).
- Next: more rendered data, bigger/other architecture, fine-tune a pretrained model, more realistic damage. Why the homr puzzle matters I could not say.
- Could not say: what the 20-line check does; what "tuning set" is (vs test); what the hackathon task actually is (beat 0.1816? something else?).

## 3. Order

Mostly sensible: data, how, formats, test, opponents, ours, standing, next, start.

Where I got lost:
- Slide 5 (lmx) arrives before I know why formats matter or what the metric is. It quotes "cost of the LMX format" and "0.34 vs 0.44" and only slide 6 defines OMR-NED. Move "bar" (metric) before "lmx", or give the metric a one-line definition on slide 5.
- Slide 9 (ours) shows the model after the opponents but "7B vision-language model" and the 3 SMT variants first show up on slide 10. Either put the recipes (damage / damage+rendered / none / 7B) on the model slide or drop the 7B row from the chart.
- Slide 3 says "our SMT, Zeus, Transcoda, Legato" are one-network systems, but SMT is never named before that; first reading "SMT" means nothing. Also SMT++ (aside only) vs SMT is confusing.
- homr appears at slide 6 as "the bar" before I know who homr is (introduced slide 7). A single line "homr: best open step-by-step system" on slide 6 would fix this.

Missing for a newcomer:
- Any picture of the task: a single slide showing an image of a score next to its MusicXML/rendered result. The data slide has images but there is no "input -> output" visual. A picture of an error (what 0.20 looks like) would help most.
- The goal for the hackathon: what exactly should participants try to do? Slide 12 gives steps but not the objective stated in plain terms.
- What "old" means: no example of the difficulty (staff lines faded, ink bleed) vs clean piano lines. The test is "scanned piano lines", not really historical.
- A one-slide glossary or at least a legend (n, OMR-NED, MusicXML).

Too much text:
- opp1 and opp2 (training sets, licences, parameter counts, "28.7M or 1.94M parameters", "87K pages, source not stated"). Pure reading, not a talk. 10 minutes on 12 slides with these two is heavy.
- lmx: example line, three stat cards, plus a long "Honest limit" paragraph with three numbers.
- results: 7 bars plus a dense "Also:" footer with three more numbers.
- next: four cards each with two to three numbers.
- data: each card has a source/licence parenthesis.
- formats: six rows, OK as a table, but "Used by" column needs reader knowledge of names not yet seen (CollabScore, SMT++, OLiMPiC).

## 4. Terms never explained

OMR-NED (only on slide 6, but used earlier as numbers on slide 5); OLiMPiC; GrandStaff; BSB; PDMX; OpenScore Lieder/Quartets; DeepScoresV2; CollabScore; SMT / SMT++; kern; ConvNeXt; transformer; encoder / decoder; staff-relation nets; parameters (10.9M); "steps" and "epochs"; "start" (= random seed, used as "5 starts", "3 starts"); "n"; "tuning set" vs test set; "damage" (explained only in the speaker note of slide 2); "rendered lines"; "audited"; AGPL / CC BY-SA licences (no reason given for why they matter); "greedy decoding" (described as "the most likely word at each step"); "ink changes"; "systems" (Zeus slide); "PRAIG, Alicante"; "Llama-3.2 withheld from the EU"; "Polish scans"; "H100 card".

## 5. Numbers and claims that look wrong or inconsistent

- Brief says 10 minutes; cover aside says "Five minutes".
- The cover lists section order "the data, how it works, the formats, our opponents, and what we can try next" but the slide numbering has "4 · The test", and the notes list also names "the test"; minor.
- Slide 5 says LMX vs kern "0.34 vs 0.44" with the same model, but the honest-limit line says "kern alone is still worse (0.3462 against 0.2548)" at 256,000 steps. 0.34 (short run, LMX) and 0.3462 (long run, kern) are near-identical numbers for opposite arms; easy to misread. Also, 0.2548 for LMX at 256k steps is not any of the model scores on slide 10 (0.2344, 0.2566, 0.1967); I cannot tell which row it is. Probably a different test set (tuning) or recipe, which is never said.
- Slide 6: "a win needs mean of 3 at 0.1816 or lower... every start below 0.2016" but slide 10 chart shows no row of ours near 0.1816. The 0.020 margin is stated as "wider than the spread between starts of our own model" in the note, yet our SMT-with-damage mean of 3 (0.2344) vs best single 0.1967 differ by 0.038. Those two statements conflict unless the spread is for one recipe only.
- Slide 6: "Our best single run, 0.1967" is for damage + rendered lines. Slide 10 labels this "n=1", but the "damage" mean of 3 (0.2344) is another recipe. A reader may think the 0.1967 run is one of the three. Unclear.
- Slide 6: homr 0.2016 "not audited" while being "the bar" for a win; fine, but the deck both treats it as the standard and says it is unverified.
- Slide 10: bar widths. 0.2016 -> 403 px, 0.1967 -> 393, 0.2344 -> 469, 0.2436 -> 487, 0.2494 -> 499, 0.2566 -> 513, 0.2841 -> 568 : proportional (about 2000 px per 1.0), so bars start at zero and differences look tiny. Not wrong but the visual cannot show a 0.005 gap. Also the order of rows is by score except "ours: 7B" and "Zeus" which are consistent; fine.
- Slide 10 "Also" line: homr transformer retrained by us 0.1737 (with released staff nets) is better than the bar of 0.2016 and below 0.1816, yet it says "not clean". That is the single number that looks like a win and it is only in small print; the title "Nobody has won yet" depends on that caveat.
- Slide 11: "We have 128,571 usable rendered lines and trained on 16,000" versus slide 2: "156,290 of ours" rendered lines. Different counts (usable vs total) never reconciled. Also 156,290 + 14,390 + 41,598 = 212,278 training lines, yet only 16,000 were used: this is never said on slide 2 and makes the "Training" card misleading.
- Slide 11: "adding 8,000 rendered lines took one run from 0.2344 to 0.1967" compares a mean of 3 with a single run. Apples to oranges; the note admits it is a hypothesis.
- Slide 9: "8,000 OLiMPiC lines" for training vs slide 2 "14,390 OLiMPiC" training lines. Which subset, why 8,000? Not explained.
- Slide 9: "256,000 steps, 16 lines per step" = 4.1M line views over 16,000 lines = 256 epochs; fine, but slide 5 says comparison used "8,000 lines, 40,000 steps".
- Slide 12: sample "olimpic_scanned_20" is called a "20-line check" but no expected output is given.
- Slide 8 Zeus: "15,014 drawn systems (1,095 OpenScore Lieder scores)" vs slide 7 / slide 8 Transcoda "OpenScore Lieder (1,008 examples)": different counts for the same corpus, not wrong in itself, but unexplained.
- Slide 7: copista detector "28.7M or 1.94M parameters" yet our score is for "(28m)"; the 1.94M variant is never scored. The detector "87K pages, source not stated" is an odd thing to put on a slide.
- Slide 2: "Old pages ... 240,378 pages listed" and "We only look at them": then why list them? Possible future use not stated.

## 6. Marks (1-5, 5 best)

- Story order: 3.5. Good skeleton, but metric after lmx, homr before introduction, 7B/SMT variants unannounced.
- Simplicity: 2.5. Slides 3, 4, 6 are clear; 5, 7, 8, 10, 11 are wall-to-wall jargon and numbers.
- Visuals: 3. By markup: slide 2 has 3 images, slide 3, 7, 8, 9 have box-and-arrow diagrams, slide 10 has bars (6 of 12 slides with a diagram or picture, counting 2, 3, 7, 8, 9, 10). Slides 1, 4, 5, 6, 11, 12 have none (a table counts as text). No picture of a score-to-output example, no picture of a result or error, no picture of what damage does.
- Brevity: 2. 12 slides is OK for 10 minutes, but slides 5, 7, 8, 10, 11 carry 6 to 10 numbers each; slide 8 alone has three cards with 4 to 5 facts each. The speaker has about 50 seconds per slide, and no one can read this in that time.
