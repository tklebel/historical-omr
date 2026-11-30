# Slide readability, cold read (14 slides)

Folders: A = laptop 1440x810; B = projector sim 960x540. Based only on the screenshots.
Rule used: "not readable in 3 seconds" = small italic or small body text, low contrast, text over a picture or near the staff lines at the foot.

## Hardest line in the deck
Slide 14 (both A and B), the picture credit line: "Pictures: BSB bsb00001229 (Public Domain Mark); Rigel 1788, Bach 1720, Bosse 1643 (public domain, Bosse CC0; Wikimedia Commons); OLiMPiC CC BY-SA; OpenScore CC BY 4.0. Details in the notes." Tiny italic, grey on near-black, two lines, sitting about 10-20 px above the staff lines. At B it is about 9 px high and is a smear.

## Problems by slide

### Slide 1 (both)
- "Pictures: Rigel, Ouverture d'Estelle, engraved, Paris 1788 (BnF Gallica); J. S. Bach, autograph of BWV 614, 1720. Both public domain, via Wikimedia Commons." Tiny italic, grey-beige on dark brown, low contrast. B: unreadable at a distance.
- "An introduction to optical music recognition (OMR) · github.com/ruggsea/historical-omr" Small italic, mid-grey on dark. A: readable with effort. B: weak. The GitHub URL is the one thing the audience may want to copy.
- "Goal: beat homr 0.7.1, ..." Light italic. A: fine. B: readable but thin.
- Top label "HACKATHON 2026-11-30 TO 2026-12-01" small spaced caps. B: about 11 px, gold counter "01/14" weak.
- The two score pictures themselves are not text; the old manuscript is fine as an image.

### Slide 2 (both)
- Picture captions inside the image ("Input: scanned line (OLiMPiC scanned, page_id o0097)", "True score, engraved from ground-truth MusicXML", "Model output, engraved from predicted MusicXML: NED 0.17, 36 edits for 208 symbols"). About 6-7 px tall in A, illegible in B. The lyrics and "dim." in the top strip also illegible in B.
- Note details in the three staff images (the three differing rests the text refers to) are too small to see in B; the claim "eighth rests vs quarter rests" cannot be checked by eye.
- "36 edits ÷ 208 symbols; lower is better. This line is a little better than that run's average, 0.1967." Small thin italic, grey-brown on beige. A: ok with effort. B: weak, low contrast.
- Picture bottom edge touches the first staff line at the foot (A and B).

### Slide 3 (both)
- Right column body text ("OMR-NED counts the edits (insert, delete, change a symbol) ... 0.20 is about 20 edits per 100 symbols.") is small for a projector: B about 12 px. Dense, 5 lines. A: ok. B: not 3 seconds.
- "homr 0.7.1 on 1,396 scanned piano lines. One run, not audited. Lower is better." Italic, medium size. A: ok. B: readable but thin.
- Big "0.2016" is fine in both.

### Slide 4 (both) - worst content slide
- The three italic paragraphs under the cards ("OLiMPiC synthetic 14,390 lines (we use 8,000); our drawn set 156,290 (128,571 left after the leak check ...", "5 of 449 paper-texture patches ...", "OLiMPiC scanned, 2,472 lines. Tuning, 1,396 ..."). Small, thin, grey-brown italic, 5-6 lines each, full of numbers. A: slow to read. B: about 10 px, not readable in 3 s.
- The small thumbnails (score strip, grey texture patches, test scan) have lyrics and notes unreadable in B; the five paper patches are just grey blocks at both sizes.
- Small flow boxes ("Digital score", "Drawn, then aged", "Model", "Blank margin", "Paper texture", "Aged", "Scan", "Model answer", "Compare to true score"): tiny serif in B. "Model", "Aged", "Model answer" are white on red, OK.
- Card bottoms sit on top of the staff lines at the foot (A: box borders at y=740 coincide with the first staff line; B: the same). The right and left card bottoms and the staff lines merge.
- Header tags "1 · TRAIN", "2 · NO TRUE SCORE", "3 · TEST" are fine in A, small in B.

### Slide 5 (both)
- Box text in the flows ("Picture of a page", "Find the staves", "Find each symbol", "Rules build the score", "MusicXML") is thin serif, cream on dark brown with a faint box fill. A: ok. B: about 12 px, weak.
- Labels "Step by step — homr, copista, Audiveris" and "One network — our SMT (Sheet Music Transformer), Zeus, Transcoda, Legato": small, B weak. The bold/regular split is hard to see.
- Highlighted box "One network writes the score as text, word by word": dark text on gold, bold: readable. Text is vertically off-centre (hugs the top of its box in A).
- Large empty area at the bottom; the text could be bigger.

### Slide 6 (both)
- Column headers "FORMAT", "WHAT IT IS", "USED BY": tiny spaced caps, light grey-brown on beige, low contrast. B: about 9 px, almost invisible.
- Table body rows are thin serif at about 12 px in B; row separators are faint.
- Bottom paragraph "Why LMX: writing the true scores in LMX and converting back costs only 0.0318 OMR-NED, in kern 0.1062. Every test line converts in LMX; 57 of 1,396 fail in kern. ..." Dense, small, three lines of numbers. A: ok. B: not readable in 3 s.
- "Our choice." is bold but the row has no highlight, so the key row is not visually marked.
- Paragraph ends about 30 px above the staff lines; OK.

### Slide 7 (both)
- Flow-box labels inside each card ("Symbol net", "Relation nets", "Transformer", "MusicXML", "Page", "Symbol detector", "Small transformer"): tiny, 9-10 px in B, two-line text squeezed in boxes. A: ok.
- Descriptions ("Finds staves and symbols with small networks, then a transformer reads each staff.", "Trained on OpenScore Lieder and Quartets, GrandStaff, part of PDMX.", "Detects 270 kinds of symbol ...", "Trained on pages drawn from 28,000 PDMX scores."): cream on dark brown panel, small. A ok, B weak.
- "our scoring, 1 run, not audited" and "copista-28m, our scoring, 1 run, not audited": small italic grey-tan on dark brown, low contrast. This is the line that qualifies the number, and it is the weakest text on the slide. A: readable with effort. B: poor.
- Gold "0.2016" and "0.2841": fine.
- Card bottoms about 25 px above staff lines in A; ok.

### Slide 8 (both)
- Flow-box labels ("Line", "Network", "LMX", "Page", "kern", "Pieces", "Llama 3.2", "ABC"): tiny in B, thin; "Network" in dark on gold is better.
- Card text ("Made by the authors of the OLiMPiC data. Trained on 15,014 drawn systems.", "Reads a whole page. Trained on OpenScore Lieder and Quartets.", "An image-and-text model. It needs a Meta model we cannot get in the EU."): small cream on dark. B weak.
- "our scoring, 1 run, not audited" and "on our test": small italic, low contrast on dark brown. B: poor.
- "not scored" is large gold and fine; but it sits at different heights in the middle and right cards.

### Slide 9 (both)
- Flow-box text ("Picture of one piano line grey, height 256", "ConvNeXt encoder 3 stages, 15 blocks", "LMX words 184 kinds"): thin serif, 12 px in B, the first box is oddly broken ("line" alone on its own row). White on red box "8-layer decoder looks back at the picture at every word" is fine.
- Card body text ("256,000 steps, 16 lines per step. 8,000 OLiMPiC lines, plus 8,000 of our drawn lines in our best run.") is ok in A; B about 12 px, 4 lines.
- Footnote "The design is from the SMT paper (PRAIG, Alicante). Ours: the output format, the data, the damage, the decoding code. We also tried a 7-billion-parameter image-and-text model: 0.2436 (mean of 3)." Small thin italic, grey-brown on beige, two lines of dense content. A: weak. B: unreadable in 3 s. It carries a result number.
- Footnote sits tight under the cards (about 10 px gap) and ends near the staff lines.

### Slide 10 (both)
- Subtitle "Our runs, measured, not audited. A step is one training update on 16 lines; an H100-hour is one H100 card busy for an hour. Time-limit stops and re-runs are not included." Small thin italic, grey-brown on beige, two lines. B: unreadable.
- Table header "KIND OF RUN / STEPS / H100-HOURS / PER 1,000 STEPS": tiny spaced caps, low contrast. B about 9 px.
- Table rows: ok in A; in B about 12 px, thin. The "PER 1,000 STEPS" column is far right with big gaps, so a row is hard to follow across.
- Last two paragraphs ("Example: ...", "Other models: ... our 7B model took 6.4 H100-hours for only 2,000 steps."): the last line "H100-hours for only 2,000 steps." sits only about 10-12 px above the staff lines (A y~717 vs staff at 740; B touches the top staff line). Crowded foot, and it is the lowest text in the deck. Slide is overfull.

### Slide 11 (both)
- Picture captions inside the image ("Clean: drawn from a digital score", "After our scan damage (degrade_olimpic, seed 12)"): about 9 px in A, illegible in B. The lyrics are also unreadable in B. The damaged picture, with its repeated vertical paper bands, is busy but is the point of the slide.
- Numbered list "1. Draw a digital score as a picture. ..." Ok in A; B about 13 px, cream on dark, fine but thin. Floats in the middle of the right column with large gaps.
- Bottom line "Damage moved our mean from 0.2566 to 0.2344 (3 runs each, lower is better). Real scans are still harder." A ok. B: small, thin, light on dark. It holds the only result of the slide.

### Slide 12 (both)
- Subtitle "OMR-NED on 1,396 scanned piano lines. Lower is better. Bar length is the score. Striped bar: one run. Solid bar: mean of 3." Small italic, grey-tan on dark: it is the legend and it is poor. B: unreadable.
- Row labels ("homr 0.7.1, the score to beat (1 run)", "ours: SMT, damage + drawn lines (1 run)", ...): thin serif, about 12 px in B. Labels at the far left and bars at the far right of a wide gap, so the eye must travel about 560 px (A) to match label with bar.
- Value labels ("0.2016", "0.1967", ... ) small, about 12 px in B; they are the key numbers. Bars all start at 0.00 axis-less and differ by few pixels (0.2016 vs 0.1967 differ by about 5 px in A and 3 px in B): you cannot see the difference between rows 1 and 2.
- Striped bars: teal-and-cream and gold-and-cream stripes are busy; the stripes make "one run" vs "mean of 3" hard to see in B, and the gold stripe (row 2) vs gold solid is a weak distinction.
- Footer paragraph "Best repeated result: 0.2344. A win needs a mean of 3 at 0.1816 or lower; 0.1967 is one run. Retrained homr: 0.1737 (not clean: it may have seen test songs) and 0.3520 (clean), 1 run each, our claims, not audited." Dense 2 lines, small, cream on dark. B: not readable in 3 s.

### Slide 13 (both)
- Hint text ("Hint: one run with 8,000 added scored 0.1967; the mean without them is 0.2344 (3 runs)." etc.): small thin italic, grey-brown on cream, 4-6 lines in a narrow box. A: weak. B: about 10 px, unreadable in 3 s. The "Other models" hint ("after 2,000 steps against 256,000: not like for like") is the longest.
- Card body text ("128,571 drawn lines passed the leak check; we trained on 8,000.") ok in A; B about 12 px.
- Bottom paragraph "Each hint is a guess from 1 to 3 runs. Open puzzle: homr with our clean staff finder scores 0.3520, with the released one 0.1737. Why?" Small, B weak. The cards end about 10 px above it; tight.

### Slide 14 (both)
- Step 2 command "python ops/score_sample.py samples/olimpic_scanned_20" is teal-green on dark brown, italic, and breaks across two lines; the thing people must type is the weakest-contrast item in the list. B: readable but thin.
- List items 1-4 are italic cream: fine in A, ok in B but thin; italic for commands and URLs reduces legibility ("github.com/ruggsea/historical-omr", "docs/EXPERIMENTS.md").
- Picture "A. Bosse, engravers at work" is a busy engraving; its own tiny caption lines at the bottom of the plate are unreadable (not important). Caption below: "A. Bosse, engravers at work, 1643 (Musee Carnavalet, CC0)": small italic, grey on dark; A weak, B poor.
- "Numbers always carry n. One run is not a win." Small italic grey; this is the closing message and it is the smallest, dimmest item. A: weak. B: poor.
- Credits line (see "Hardest line"): sits over/near the staff lines at the foot.

## Slides with no real problem
None are clean in both folders. Closest to clean:
- Slide 3 in A: only the body column is a bit small; big number is fine. In B the right column is the only issue.
- Slide 5 in A: fine. In B only the small box labels are weak.
- Slide 8 in A: only the italic "our scoring..." lines are dim.
- Slide 11 in A: only the in-image captions are small.
Every slide has at least one problem in B. In A, slides with no more than a minor problem: 3, 5, 8, 11.

## Patterns across the deck (for the fixer)
1. Small thin italic grey on tinted background (slide 1 credits, 2 note, 4 card text, 7/8 "not audited" lines, 9 footnote, 10 subtitle, 12 legend, 13 hints, 14 credits and closing line). The most common problem; it is worst on the dark slides.
2. Text inside pictures (slides 1, 2, 4, 11, 14) cannot be read in B. If the audience needs it, the text must be in the slide text.
3. Spaced small-cap headers (table headers on slides 6 and 10, the top label on every slide) are tiny and low contrast in B.
4. Dense number paragraphs at 12-13 px in B (slides 3, 4, 6, 9, 10, 12, 13).
5. Content running into the staff lines at the foot: slide 4 (cards stand on the first line), slide 2 (picture touches), slide 10 (last text line about 10 px above), slide 14 (credits).
6. Slide 12 bars: top two differ by 3-5 px; striped fill adds noise.
