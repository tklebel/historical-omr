# Slides theme 2, round 1, render review (newcomer view, 14 screenshots only)

## Per slide: (1) takeaway, (2) defects, (3) theme

01 Cover. (1) A program reads old sheet music; goal is to beat homr 0.7.1. (2) Credits line small and low contrast; tiny pause-mark at top right is unexplained; dark index text OK. (3) Helps: engraving plus manuscript pair is the best use of the theme.
02 Task. (1) Scan in, score out; error 0.17 on this line. (2) Labels inside the 3-row image are about 8 px, unreadable at distance. Text lists "Top/Middle/Bottom" while the picture already says it. "36 edits" detail is too much. (3) Helps; the red 0.17 reads well.
03 Score to beat. (1) 0.2016 is the number to beat. (2) Lower third of the slide is empty; the definition paragraph is dense for a 10-second read. (3) Neutral, fine.
04 Data. (1) Three kinds of data: train, no true score, test. (2) Italic captions about 21 px and very dense; middle thumbnail is tiny and grey; the arrow flow boxes with red fill make "Model" and "Aged" look like buttons. Note the layout is three equal cards. (3) Neutral.
05 How OMR works. (1) Two routes; we use the one-network route. (2) Nothing cut off. Bottom third empty. (3) Dark ground plus gold fits; no picture, so it is generic flowchart.
06 Formats. (1) We chose LMX. (2) Header column labels are centred over left-aligned columns and look misaligned; the "why LMX" paragraph is a wall of numbers; "Our choice" is only bold, easy to miss. (3) Neutral; table looks plain.
07 Opponents 1. (1) homr 0.2016 vs copista 0.2841. (2) Flow-box text "MusicXML" fills its box edge to edge; gold numbers fine. (3) Neutral.
08 Opponents 2. (1) Zeus 0.2494; two others not scored. (2) CLASH: card bottoms overlap the staff lines and the note sits on the Legato card corner. "not scored" in 70 px type outweighs the real number 0.2494 and wraps to two lines. Cards have unequal content heights. (3) The foot staff gets in the way here.
09 Our model. (1) Small 10.9M-parameter model, picture to LMX words. (2) Footer italic about 22 px, long. Three cards below the flow are three-card sameness. (3) Neutral.
10 Cost. (1) A run costs about 8 H100-hours. (2) Bottom paragraph almost touches the staff lines. Unit "H100-hours" is jargon for a newcomer. (3) Neutral; a plain table.
11 Training pictures. (1) We draw clean scores then age them. (2) Aged image shows visible vertical tiling of the paper texture (repeated stripes), which looks artificial. Image labels are tiny. (3) Helps; the idea is the theme.
12 Where we stand. (1) Nobody has beaten homr; our best mean is 0.2344. (2) Teal stripe colour is off-palette and the only non-brown/gold/red colour; bar starts at a non-zero axis (lengths exaggerate differences); caption and footer long. Legend is in prose, not a key. (3) Neutral.
13 Next. (1) Four ideas to try. (2) Four equal cards with long italic hints; "More real damage" wraps to two lines and misaligns hint rows. (3) Neutral.
14 Start. (1) Read README, run 20-line check, take an issue. (2) Teal command text is the only link-colour; credit lines small (about 20 px); Bosse engraving is good but small. (3) Helps; the engravers picture fits.

## Overall
Identity is coherent: parchment or brown-black, red or gold accent, five-line foot staff, kicker plus index. No emoji, no purple gradients. Weak spots: alternating light/dark backgrounds look arbitrary (the rule is not visible); three-card layouts on 04, 07, 08, 09, 13 repeat; the radial paper-gradient is mildly default-looking; only 4 slides (01, 11, 14, partly 02/04) carry old-music pictures, so slides 03, 05-10, 12-13 are pure text on a tint. The old pictures fit the topic well (Rigel print, Bach autograph, engravers at work = making notation by hand vs by machine). Too text-heavy for a talk, closer to a readable handout.

## Three weakest slides and fixes
1. Slide 08: stop cards at the staff. Set card height so the bottom edge sits at least 40 px above the top staff line (e.g. cap at 900 px), move the note clear of the Legato card, and replace the two giant "not scored" blocks with the same 56 px size as 0.2494, one line ("not scored", set smaller than the number).
2. Slide 12: replace teal stripes with the brown-ink hatching (same hatch, ink colour #3a2e22-ish on dark: use cream hatch) so only gold and cream appear; start bars at zero or add an axis note "bars start at 0.15"; cut the footer paragraph to one line ("Best repeated: 0.2344. A win needs a mean of 3 at 0.1816 or lower.") and move the retrained homr numbers to the notes.
3. Slide 04: drop the italic caption paragraphs to three lines each (numbers to notes), enlarge the middle thumbnail to the same width as the other two, and make the three flow rows one style (outline only; fill red only the final box). Alternative: vary the layout by showing only a single wide image row.
Close calls: slide 11 (re-tile the paper texture at random offsets so stripes do not repeat), slide 02 (enlarge image labels to 14 px minimum or drop them), slide 03 (use empty bottom for one engraving).
