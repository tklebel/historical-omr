# Cold read 3: slide readability (A = 1440x810, B = 960x540)

Read from screenshots only. Weak-font note: body text is a light serif with letterspaced small-caps for labels; the body face is fine at A, thin at B.

## Lines that fail the 3-second test

| Slide | Words | Folder | Reason |
|---|---|---|---|
| 1 | "Pictures: Rigel, engraved, 1788 (BnF Gallica); J. S. Bach, autograph, 1720. Public domain, via Wikimedia Commons." | B | Small, thin light-on-dark text, 2 lines. Marginal at A. |
| 1 | "An introduction to optical music recognition (OMR) · github.com/ruggsea/historical-omr" | B | Small body text; the URL is the one thing to copy and is the weakest line. |
| 1 | The scores in the two pictures | both | Unreadable detail, but they are decoration. No problem. |
| 1 | Top label "01/14 HACKATHON 2026-11-30 TO 2026-12-01" | B | Small letterspaced caps. Readable but weak. The page number is gold on dark brown, low weight. |
| 2 | "36 edits ÷ 208 symbols; lower is better." | B | Small, light weight, brown on tan; the key explanation of 0.17 is the smallest text on the slide. |
| 2 | Top, middle and bottom score images ("grim... and grey", "Piano", "dim.") | B | Notation and lyrics are tiny. The three-panel picture has no label inside the image; the reader must match "Top/Middle/Bottom" from the right column. |
| 2 | "Top:" "Middle:" "Bottom:" lines | B | Mid-size text, OK at A. At B it is about 13 px; slow. |
| 3 | "0.20 means about 20 edits per 100 symbols." / "A win: the mean of 3 random starts at 0.1816 or lower, and every start below 0.2016. One run never counts." | B | Small, thin, brown on tan. The rule that defines "win" is the smallest text on the slide. Hard at B. |
| 3 | "One run, not audited. Lower is better." | B | Mid size, acceptable at A. |
| 4 | Tiny strip images (score strip, paper patches, scan strip) | both | Content of the images is unreadable. The grey patches in panel 2 carry no information at that size. |
| 4 | Arrow-box labels "Digital score", "Drawn, then aged", "Model", "Blank margin", "Paper texture", "Aged", "Scan", "Model answer", "Compare to true score" | B | About 10 px, wrapped over 2 or 3 lines in small boxes; not readable in 3 s at B. At A, readable but small. |
| 4 | "OLiMPiC synthetic: 8,000 lines used. Our drawn set: 128,571 lines." / "5 of 449 paper-texture patches cut from blank margins; the aging step lays them under a drawn score." / "OLiMPiC scanned, 2,472 lines: 1,396 to choose models, 1,076 for one final check. Five more test sets stay sealed." | both | Dense small text, many numbers in each panel. Hard at B, slow at A. |
| 5 | Box labels "Picture of a page", "Find the staves", "Find each symbol", "Rules build the score", "Convert the text" | B | About 12 px thin light text in thin outlined boxes on a dark textured background. Readable but weak. |
| 5 | "One network — our SMT (Sheet Music Transformer), Zeus, Transcoda, Legato" | B | Small; bold part and the plain part are close in weight. |
| 5 | Dark-on-gold "One network writes the score as text, word by word" | B | Dark text on gold is fine. The break "word / by word" is awkward. |
| 6 | Right-hand column ("XML text, note by note. We score in it." etc.) | B | Thin serif at about 14 px. Readable, not instantly. |
| 6 | "Why LMX: writing the true scores in LMX and converting back costs only 0.0318 OMR-NED, in kern 0.1062." | B | Smallest line, thin, one long line with two numbers and an unexplained unit "OMR-NED". Weakest line on the slide. |
| 6 | "FORMAT / WHAT IT IS" header | B | Tiny letterspaced caps. |
| 7 | "Finds staves and symbols with small networks, then a transformer reads each staff." / "Detects 270 kinds of symbol on the page, then a small transformer decides what each means." | B | Thin light text on a brown panel. Readable but low contrast against the panel. |
| 7 | "our scoring, 1 run, not audited" / "copista-28m, our scoring, 1 run, not audited" | B | Smallest text in each card, thin. |
| 8 | "Made by the authors of the OLiMPiC data." / "Needs a Meta model we cannot get in the EU." | B | Same thin light text on the brown panel. |
| 8 | "on our test" | B | Tiny and thin. |
| 8 | "not scored" | both | Gold large text, readable. But two big "not scored" lines visually outweigh the one real number 0.2494. |
| 9 | Flow boxes "One piano line grey, height 256", "ConvNeXt encoder 3 stages, 15 blocks", "LMX words 184 kinds" | B | Small, 2 lines, jargon. "grey, height 256" is not understandable in 3 s even at A. |
| 9 | "Design: SMT paper (PRAIG, Alicante). Ours: output format, data, damage, decoding code. A 7-billion-parameter image-and-text model: 0.2436 (mean of 3)." | both | Small, 2 lines, three facts, a number buried in the middle of a sentence. Hard at A, very hard at B. |
| 9 | Card body text "256,000 steps, 16 lines each. 8,000 OLiMPiC lines, plus 8,000 drawn lines in our best run." etc. | B | About 13 px, thin. |
| 10 | Every table cell | B | About 14 px thin serif, 5 rows by 4 columns. The numbers 6.1, 7.8, 8.4, 11.3 are plain weight. Slow at B. |
| 10 | "Our runs, measured, not audited. A step is one training update on 16 lines." | B | Small, thin. |
| 10 | "Other models: the homr transformer needs about 0.8 H100-hours per 1,000 steps; our 7B model took 6.4 H100-hours for 2,000 steps." | both | Smallest text in the deck among body lines; bold label with small regular text; it sits just above the staff lines. Unreadable in 3 s at A, illegible at B. |
| 10 | "Example: 3 starts of the 8.4-hour recipe cost about 25 H100-hours, or about 8.5 hours on 3 cards, plus queue time." | B | Mid size, long, a calculation. |
| 11 | "Clean: drawn from a digital score" / "After our scan damage" | B | Small captions, thin light text on dark brown. |
| 11 | Lyrics and notation inside the two strip images | both | Not readable; the damage (vertical stripes) is visible, which is the point. |
| 11 | Step 2 "Damage it: shift, tilt, specks, paper texture." | B | Small, thin. Steps 1 to 3 are small relative to the empty space under them. |
| 11 | "Damage moved our mean from 0.2566 to 0.2344 (3 runs each, lower is better)." | B | Key result of the slide is plain body size, no emphasis; the numbers do not stand out. |
| 12 | Row labels "homr 0.7.1, the score to beat (1 run)", "ours: SMT, damage + drawn lines (1 run)", "ours: SMT, damage (mean of 3)", "ours: 7B image-and-text model (mean of 3)", "Zeus, OLiMPiC authors (1 run)", "ours: SMT, no damage (mean of 3)", "copista-28m (1 run)" | B | About 12 px, thin, 7 long labels. Slow at B. At A, readable. |
| 12 | Value labels 0.2016, 0.1967, 0.2344, 0.2436, 0.2494, 0.2566, 0.2841 | B | About 12 px; four-digit decimals differ only in the 3rd digit, so they cannot be compared at a glance. |
| 12 | Subtitle "OMR-NED, 1,396 scanned lines, lower is better. Outlined bar: 1 run. Filled bar: mean of 3." | B | Small, thin, and it carries the legend; the reader must read it before the chart makes sense. |
| 12 | Outlined teal vs outlined gold bars | both | Two outline colours (teal for others, gold for ours) plus filled gold: three encodings. Outline bars are thin (about 2 px at B) on dark. The teal and gold outlines are told apart only by hue. |
| 12 | "Best repeated result: 0.2344. 0.1967 is one run." | B | Plain body size; this is the conclusion line and it is the same weight as the subtitle. |
| 13 | Hint lines in all four cards, e.g. "Hint: adding 8,000 scored 0.1967 (1 run); without: 0.2344 (3 runs)." | both | Smallest text in each card, 3 lines, 2 numbers each, parenthetical run counts. Hard at A, not readable in 3 s at B. |
| 13 | "Each hint is a guess from 1 to 3 runs." | B | Small, thin. |
| 13 | Card body "We trained on 8,000 drawn lines; 128,571 passed the leak check." | B | Mid size, thin, 3 lines in narrow cards. |
| 14 | "A. Bosse, engravers at work, 1643 (Musee Carnavalet, CC0)" | both | Small caption, thin on dark; sits close to the picture. A caption, so tolerable. |
| 14 | "Numbers always carry n. One run is not a win." / "Pictures: public domain or open licences (CC0, CC BY, CC BY-SA). Full credits in the notes." | both | Smallest lines on the slide, thin on dark, sitting right above the staff lines at the foot (about 40 px at A). "Numbers always carry n" is the one rule, and it is the smallest text. Illegible at B. |
| 14 | "python ops/score_sample.py samples/olimpic_scanned_20" | B | Bold, readable, but a long path wrapped across two lines; hard to copy. |
| 14 | The engraving | both | Busy picture; the text is not over it, so no clash. The engraving's own caption text is illegible, which does not matter. |

## Foot staff lines and page numbers

- The five thin staff lines and the note sit at the foot of every slide. The only text close to them is: slide 10 "Other models" (about 90 px above at A), slide 11 "Damage moved our mean..." (about 55 px above), slide 12 "Best repeated result" (about 55 px above), slide 14 "Pictures: public domain..." (about 55 px above), slide 1 "Pictures: Rigel..." (about 55 px above). No text overlaps the lines. No text sits on a busy picture.
- Slide 11 has the two strip images sitting on the dark background, with text above and below; the text does not overlay any picture.
- Top-right "I" mark (a small bar) is meaningless at both sizes; it looks like a rendering glitch rather than a logo. Not a text problem.
- Top-left label "NN/14 ◆ TITLE" is letterspaced caps about 12 px at B; the page number in a lighter colour. Weak at B, but it is orientation only.

## Slide 12: dashed win line

- A: the white dashed vertical line is clearly visible over both dark background and bars. The label "to win: mean of 3 starts at or below 0.1816" sits above it in bold, light text; readable. The line passes through the outlined bars of homr and the 0.1967 bar and is hard to see inside the outlines only slightly.
- B: the line is still visible (white, dashed, about 2 px). The label is bold but about 11 px; readable with effort, not in 3 s. The label is right-aligned around the line, not centred on it, so the label does not clearly point at the line. The value 0.1816 appears nowhere on the axis; the viewer must trust the label.
- The line does not mark the homr score. The homr bar (0.2016) ends to the right of the line; the 0.1967 bar ends just left of the line in the (wrong-looking) region of "won", although it is only one run. The viewer may read 0.1967 as a win. The title "Nobody has won yet" and the bottom line cover this, but they are small.
- Verdict: readable in A. Marginal in B.

## Slides with more than one idea or not taken in within 10 seconds

- 4 ("Three kinds of data"): three panels, each with a picture, a 3-box flow, and a 2-to-3-line paragraph with several numbers. About 10 distinct facts. One idea: "we keep train, aged-scan, and test data apart". Not 10 seconds.
- 9 ("Our model"): a flow of four boxes, three cards, a footnote with a separate 7B result. One idea: "a small network reads a piano line and writes LMX words". The 7B sentence is a second idea.
- 10 ("What an experiment costs"): 5-row table, an example calculation, a comparison with other models. One idea: "one run takes about 8 hours on one card". Not 10 seconds.
- 12 ("Nobody has won yet"): 7 bars, 3 encodings, a win line, a subtitle legend, a footer. One idea: "our best repeated result, 0.2344, is above the 0.1816 line". Takes more than 10 s because of the legend. Within 10 s only after reading the title.
- 13 ("Four ideas, each with a hint"): four cards, each with an idea, a description and a hint with numbers. One idea: "four things to try". The hints carry 8 numbers; they cannot be taken in within 10 s.
- 14 ("Start today"): three steps, a command, a picture, two footnote rules. One idea: "do these three steps". The two footers are extra ideas.
- 3: has two ideas, the number to beat (0.2016) and the rule for a win (0.1816, 3 starts, every start below 0.2016). The big number is the one idea; the right-hand text is a second idea, and it is the harder one. Within 10 s the viewer gets 0.2016 only.
- 5: two routes with two flows, 9 boxes. One idea: "two routes, we use the second". Takes about 10 s; borderline.
- 6: a 6-row table plus a "Why LMX" sentence. One idea: "we use LMX". The Why sentence is a second idea with two numbers and a jargon unit.
- 1, 2, 7, 8, 11: one idea each and clear within 10 s (1: the goal; 2: picture in, score out, 0.17; 7 and 8: opponent scores; 11: draw then age). Slide 11 carries a second idea in the closing sentence (the effect of damage on the mean).

## Hardest single line in the deck

Slide 10, "Other models: the homr transformer needs about 0.8 H100-hours per 1,000 steps; our 7B model took 6.4 H100-hours for 2,000 steps." It is the smallest regular text in the deck, it is one long line with four numbers and a unit, and its bold label sits next to a staff-line band. Unreadable at B and unreadable in 3 s at A. Runners-up: the slide 13 "Hint:" lines, and the slide 14 line "Numbers always carry n. One run is not a win." (the key rule, in the smallest text, on the foot).

## Slides with no problem

- Slide 2 at A: nothing beyond the small last line. Slide 8 and slide 7 at A: no problem at A except "our scoring, 1 run, not audited" (readable). Taking both folders:
  - Slide 1: only the credits and URL at B; headline, goal sentence fine.
  - Slide 3 title and big number: fine in both; the right-hand text is the problem.
  - Slide 8: heading and numbers fine in both; the fine print is thin at B.
- Strictly: no slide is fully clean at B. Fully clean at A: slides 5, 7, 8 (apart from "on our test"), and the headline and number elements of 1 to 3. At A, all of slide 6 except the last sentence is fine.
