# Cold read of the 14-slide deck, readability (round 2)

Source: screenshots only. A = 1440x810 laptop, B = 960x540 simulated back-of-room. Sizes quoted are my estimate of the rendered x-height class (tiny / small / body).

## Line-level problems

Slide 1
- "Pictures: Rigel, Ouverture d'Estelle, engraved, Paris 1788 (BnF Gallica); J. S. Bach, autograph of BWV 614, 1720. Both public domain, via Wikimedia Commons." Folder: both (worst in B). Tiny, light-on-dark, long. Not readable in 3 s at either size.
- "An introduction to optical music recognition (OMR) · github.com/ruggsea/historical-omr" Folder: B. Small body size, two lines, hard from the back.
- "HACKATHON 2026-11-30 TO 2026-12-01" and "01/14". Folder: B. Tiny spaced small caps; date barely legible.
- Pictures themselves: Bach manuscript is brown ink on cream, busy, but decorative only. No problem as a picture.

Slide 2
- Labels inside the picture: "Input: scanned line (OLiMPiC scanned, page_id o0097)", "True score, engraved from ground-truth MusicXML", "Model output, engraved from predicted MusicXML: NED 0.17, 36 edits for 208 symbols". Folder: both; B is illegible, A is at the limit. Tiny sans font, and the sentence in the third label carries the numbers.
- The lyrics inside the top strip ("grim... and grey, As the good ship bore him"): both, tiny, irrelevant.
- "The notes look alike. Three rests differ: eighth rests where the true score has quarter rests. The scorer counts 36 edits; we did not check why so many." Folder: B. Four-line paragraph, small, and the claim (rests) cannot be verified by eye at that picture size.
- "36 edits ÷ 208 symbols; lower is better. This line is a little better than that run's average, 0.1967." Folder: B. Small, dark-on-tan, two lines; "÷" very small.
- "THE TASK", "02/14": B, tiny.

Slide 3
- Right-hand paragraph "OMR-NED counts the edits (insert, delete, change a symbol) that turn our answer into the true score, divided by the number of symbols in both scores together (answer and true score). 0.20 is about 20 edits per 100 symbols." Folder: both. Five lines of small text, long nested sentence with a parenthesis; cannot be taken in in 3 s, readable only by reading.
- "A win: the mean of 3 random starts at 0.1816 or lower, and every start below 0.2016." Folder: B. Small. The key rule of the whole talk is in the smallest text on the slide.
- "One run never counts." Folder: B. Bold but small; this is a headline-level statement set at body size.
- "homr 0.7.1 on 1,396 scanned piano lines. One run, not audited. Lower is better." Folder: B. Acceptable but light.

Slide 4
- Pictures inside panels 1 and 3 (score strips with lyrics, e.g. "Come home to day; So for"): both, tiny, decorative. Panel 2 strip of five paper patches: both, low contrast grey-on-grey, shows nothing readable.
- Flow boxes: "Digital score", "Drawn, then aged", "Model", "Blank margin", "Paper texture", "Aged", "Scan", "Model answer", "Compare to true score". Folder: B. Small serif in boxes; "Compare to true score" is the smallest (three lines in a narrow box). Red box with light text ("Model", "Aged", "Model answer") is fine.
- Bottom captions: "OLiMPiC synthetic: 8,000 lines used. Our drawn set: 128,571 lines." / "5 of 449 paper-texture patches cut from blank margins; the aging step lays them under a drawn score." / "OLiMPiC scanned, 2,472 lines: 1,396 to choose models, 1,076 for one final check. Five more test sets stay sealed." Folder: B. Small, dense, numeric; the third has four numbers.
- Tags "1 · TRAIN", "2 · NO TRUE SCORE", "3 · TEST": fine in A, small in B but legible (light on red).

Slide 5
- Flow box text: "Picture of a page", "Find the staves", "Find each symbol", "Rules build the score", "MusicXML", "Picture of a line or page", "Convert the text". Folder: B. Light serif on dark brown box, thin 1px outline; small.
- "One network writes the score as text, word by word" in the amber box: both. Dark text on amber is fine contrast, but it is the smallest bold text in the box that matters most.
- "Step by step — homr, copista, Audiveris" and "One network — our SMT (Sheet Music Transformer), Zeus, Transcoda, Legato": B. Small; bold part carries the meaning, the names after the dash are lighter.
- "05/14 HOW OMR WORKS": B tiny.

Slide 6
- Table body, all rows (MusicXML ... MIDI), columns "WHAT IT IS" and "USED BY": folder B. Small serif, thin hairline rules, 6 rows x 3 columns. Not readable in 3 s.
- Column headers "FORMAT / WHAT IT IS / USED BY": both, tiny small caps.
- "Why LMX: writing the true scores in LMX and converting back costs only 0.0318 OMR-NED, in kern 0.1062. Every test line converts in LMX; 57 of 1,396 fail in kern. In training, LMX-ending formats tie at 256,000 steps; kern alone is worse." Folder: both. Three lines, five numbers, small; the densest paragraph in the deck. Also uses terms "LMX-ending formats", "converts" not explained.
- "MusicXML — XML text, note by note. What notation programs exchange. We score in it." wraps to two lines with loose leading and breaks the row rhythm. Both.

Slide 7
- Box flows: "Symbol net", "Relation nets", "Transformer", "MusicXML", "Page", "Symbol detector", "Small transformer". Folder: B. Tiny (about 11 px), light on dark brown, thin outline. Worst small text on this slide.
- Body: "Finds staves and symbols with small networks, then a transformer reads each staff." "Detects 270 kinds of symbol on the page, then a small transformer decides what each means." "Trained on OpenScore Lieder and Quartets, GrandStaff, part of PDMX." "Trained on pages drawn from 28,000 PDMX scores." Folder: B. Small light-on-dark, two cards side by side.
- "our scoring, 1 run, not audited" and "copista-28m, our scoring, 1 run, not audited": both. Small, grey-beige on dark brown; this carries the honesty qualifier for the big number.
- Big numbers 0.2016, 0.2841 are readable in both.

Slide 8
- Box flows: "Line", "Network", "LMX", "Page", "Network", "kern", "Pieces", "Llama 3.2", "ABC". Folder: B. Tiny; "Line", "Page", "LMX", "kern", "ABC" are about 10 px.
- "Made by the authors of the OLiMPiC data. Trained on 15,014 drawn systems." / "Reads a whole page. Trained on OpenScore Lieder and Quartets." / "An image-and-text model. It needs a Meta model we cannot get in the EU." Folder: B. Small, three columns of 3-4 lines.
- "on our test", "our scoring, 1 run, not audited": both small; B hard.
- "not scored" is large; fine.

Slide 9
- Flow boxes: "Picture of one piano line grey, height 256" (broken into three lines, with "line" alone on a row), "ConvNeXt encoder 3 stages, 15 blocks", "8-layer decoder looks back at the picture at every word", "LMX words 184 kinds". Folder: B. Small; the red box text is light on red, three lines, small and bold. "ConvNeXt", "grey, height 256", "184 kinds" are unexplained jargon at tiny size.
- Card bodies "256,000 steps, 16 lines per step. 8,000 OLiMPiC lines, plus 8,000 of our drawn lines in our best run." Folder: B. Four lines, small.
- Footer "The design is from the SMT paper (PRAIG, Alicante). Ours: the output format, the data, the damage, the decoding code. We also tried a 7-billion-parameter image-and-text model: 0.2436 (mean of 3)." Folder: both. Small, two lines, sits right under the cards with no gap, and a new result (0.2436) is buried in it.

Slide 10
- Table body (all five rows, all four columns): folder B. Small, numbers right-aligned far from the labels; "PER 1,000 STEPS" column is a long way from its row labels. Row labels "Damage plus 8,000 drawn lines", "Taller picture (384), no damage" at about 12 px.
- Subtitle "Our runs, measured, not audited. A step is one training update on 16 lines." Folder: B. Small.
- Column headers "KIND OF RUN", "STEPS", "H100-HOURS", "PER 1,000 STEPS": both, tiny small caps.
- "Example: 3 starts of the 8.4-hour recipe cost about 25 H100-hours, or about 8.5 hours on 3 cards, plus queue time." Folder: both. Arithmetic sentence; B small.

Slide 11
- Picture labels "Clean: drawn from a digital score" and "After our scan damage (degrade_olimpic, seed 12)": both. Tiny sans; the second sits directly on a busy texture and is the less legible of the two. A code name and "seed 12" in the label.
- The aged picture itself: vertical stripes of the paper patches repeat (visible as tiles), staff lines grey on grey; the lyrics are lost. Both. It is the point of the slide, but the effect looks like tiling, not paper.
- Right-hand steps 1-3: folder B. Small light-on-dark serif, about 12 px; "1." "2." "3." bold only.
- "Damage moved our mean from 0.2566 to 0.2344 (3 runs each, lower is better). Real scans are still harder." Folder: B. Small, and this is the result of the slide. It sits as a footer in the smallest size class.
- Large empty gap right of the picture between title and steps; steps are not aligned to the picture top. Both.

Slide 12
- Row labels (all seven): "homr 0.7.1, the score to beat (1 run)", "ours: SMT, damage + drawn lines (1 run)", "ours: SMT, damage (mean of 3)", "ours: 7B image-and-text model (mean of 3)", "Zeus, OLiMPiC authors (1 run)", "ours: SMT, no damage (mean of 3)", "copista-28m (1 run)". Folder: B. Small, light on dark, long labels; the label and its bar are separated by a wide gap (about 350 px in A) and the eye has to cross it.
- Bar value labels "0.2016", "0.1967", "0.2344", "0.2436", "0.2494", "0.2566", "0.2841": both. Small at the bar end; B is about 11 px. These are the key numbers of the slide and are set smaller than the row labels.
- Outlined versus filled bars (teal outline vs amber outline vs amber fill): both. Teal outline on dark brown is thin (about 2 px); in B, three outline colours/styles (teal, amber outline, amber fill) have to be decoded from a legend that is a 11-px sentence. Bars start at 0 and the differences between 0.2344, 0.2436, 0.2494, 0.2566 are tiny to the eye.
- Legend line "OMR-NED on 1,396 scanned piano lines. Lower is better. Bar length is the score. Outlined bar: one run. Filled bar: mean of 3." Folder: both. Small, long, and the key to reading the chart.
- Footer "Best repeated result: 0.2344. A win needs a mean of 3 at 0.1816 or lower; 0.1967 is one run. Retrained homr: 0.1737 (not clean: it may have seen test songs) and 0.3520 (clean), 1 run each, our claims, not audited." Folder: both. Six numbers in two lines of small text. The most number-dense text in the deck.
- No axis, no 0.1816 win line drawn on the chart. Both. The key threshold exists only in the footer.

Slide 13
- Four card bodies (all four): folder B. Small serif in narrow columns, 3-6 lines each, mixed in size (about 15 px body, 12 px hint).
- All "Hint:" lines: "Hint: one run with 8,000 added scored 0.1967; the mean without them is 0.2344 (3 runs)." / "Hint: a taller picture alone did not help: 0.2665 (1 run) against 0.2566 (3 runs)." / "Hint: our 7B model scored 0.2436, SMT 0.2344 (3 runs each), after 2,000 steps against 256,000: not like for like." / "Hint: our damage moved the mean from 0.2566 to 0.2344 (3 runs each)." Folder: both; B illegible at a glance. Smallest size on the slide, each carries 2-4 numbers.
- Footer "Each hint is a guess from 1 to 3 runs. Open puzzle: homr with our clean staff finder scores 0.3520, with the released one 0.1737. Why?" Folder: B. Small; "Open puzzle" is a second idea and the best hook of the slide, set in the smallest style.
- Card heading "More real damage" nearly fills its card width in B.

Slide 14
- "Pictures: BSB (Public Domain Mark): page bsb00001229 and five paper patches (slide 4); Rigel 1788, Bach 1720, Bosse 1643 (public domain, Bosse CC0; Wikimedia Commons); OLiMPiC CC BY-SA; OpenScore CC BY 4.0. Details in the notes." Folder: both. Tiny, two lines, 40 px above the staff lines. Not readable in either.
- "A. Bosse, engravers at work, 1643 (Musee Carnavalet, CC0)" caption under the picture: both, small, dark-on-dark grey-beige; B tiny.
- "Numbers always carry n. One run is not a win." Folder: B. Small body size; this is the closing rule and is set smaller than the three steps.
- "python ops/score_sample.py samples/olimpic_scanned_20": both. Teal on dark brown, monospace-like path in serif, wraps mid-command across two lines; hard to copy from a projector. Teal is lower contrast than the cream text.
- Step 1 "github.com/ruggsea/historical-omr": fine in A, acceptable in B.
- The Bosse engraving has its own tiny printed text at the foot, busy; decorative, it competes with the caption. Both.
- Empty band between step 3 and the footer on the left (about 200 px in A). Layout, not contrast.

## Foot staff lines
- All slides: the five hairline staff lines and note glyph at the foot are thin and low contrast against the background, and they do not collide with the main text on any slide.
- Closest text to the lines: slide 14 "Pictures: ..." (about 35 px above in A, 25 px in B); slide 9 and 12 footers (about 60 px above); slide 13 footer. No text sits over the lines. The note glyph at bottom right is clear of text on all slides.
- Slide 1, bottom-left credit line sits above the lines with some gap; no problem.

## Weak fonts
- Small caps eyebrow ("01/14 ◆ HACKATHON ...", "THE TASK" etc.) with wide letter spacing: legible in A, tiny in B on all 14 slides.
- Light serif body (Spectral-like, regular weight) on dark slides (1, 5, 7, 8, 11, 12, 14): thin strokes at body size in B, cream/beige on dark brown; 7, 8 and 12 are the worst.
- Tiny sans labels inside embedded pictures (slides 2, 11): unreadable in B.
- Slide number box "||" at top right: unclear glyph, no information, both.

## Slides carrying more than one idea or too dense for 10 seconds
- Slide 2: three ideas (what the 3 strips are; rests differ; what 0.17 means). One idea: "A picture goes in and a score comes out, and a score of 0.17 means 17 edits per 100 symbols." Cut the rests paragraph and the in-picture labels.
- Slide 3: two ideas (the number 0.2016; the definition of OMR-NED plus the win rule). One idea: "0.2016 is the number to beat." Move the definition out or shorten it.
- Slide 4: three data kinds each with a picture, a 3-box flow and a caption with 2-4 numbers, which is nine boxes and about 14 numbers. One idea: "train, no-true-score and test data are kept apart." Too dense for 10 s.
- Slide 6: a six-row, three-column table plus a five-number paragraph. One idea: "we write scores as LMX because it converts back with the least loss (0.0318 versus 0.1062)." Too dense.
- Slide 7: two methods, each with a 4-box flow, two text blocks and a number. One idea: "homr scores 0.2016; copista 0.2841." Dense.
- Slide 8: three methods with flows and text; two are "not scored". One idea: "Zeus scores 0.2494; the other two could not be run." Dense in B.
- Slide 9: a 4-box architecture, three cards and a footer carrying an extra 7B result. One idea: "our model is a small image-to-text network trained 256,000 steps." The 7B footer is a second idea.
- Slide 10: table of 5 rows x 3 numeric columns plus example. One idea: "one run costs 6 to 11 H100-hours." Too dense; per-1,000-step column is a second set of numbers.
- Slide 11: picture, three steps and a result sentence. Two ideas (how we make training pictures; what it gained). One idea: "we draw clean pictures then damage them, and the damage lowered the mean from 0.2566 to 0.2344."
- Slide 12: seven bars, three encodings, a legend, and a six-number footer. One idea: "no one has beaten 0.2016 with a repeated result; best repeated is 0.2344." Too dense for 10 s; the footer is a separate idea (retrained homr).
- Slide 13: four cards, eleven numbers, plus an open puzzle. One idea: "four things to try, each with a first hint." Too dense; the puzzle is a separate idea.
- Slide 14: three steps, picture, caption and a credits line. Mostly one idea ("start today with three steps"); the credits line is clutter.
- Slide 1: one idea (goal: beat homr 0.7.1) plus a long second paragraph. Acceptable; credit line is clutter.

## Hardest single line in the deck
Slide 12 footer: "Best repeated result: 0.2344. A win needs a mean of 3 at 0.1816 or lower; 0.1967 is one run. Retrained homr: 0.1737 (not clean: it may have seen test songs) and 0.3520 (clean), 1 run each, our claims, not audited." Small, light on dark, six numbers, three claims, two nested qualifications; unreadable in 3 s in both folders and unusable in B. (Runner-up: slide 14 credits line.)

## Slides with no problem
None is free of problems in B. In A only slides 5 (flow boxes legible, one idea) and 14 steps 1-3 are acceptable; if forced to name slides with no major problem: none fully. Closest: slide 5 (A) and slide 3 big number block (A, only the right paragraph is a problem).
