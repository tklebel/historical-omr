# Slide readability, measured (deck version 18, 2026-11-30)

Rule set from the Manager: body text at least 4.5:1, text of 44 px and larger at least 3:1; nothing under 24 px at 1920x1080; no text under the staff-line foot or over a busy picture; small text in Spectral, Cormorant only for big titles.

## Method
1. `docs/slides_src/contrast.py`: contrast of every theme token pair (WCAG relative luminance). Card colour is the 78% card tint over the paper.
2. `docs/slides_src/audit_render.py`: renders all 14 slides in Chromium at 1920x1080 with animations off, reads the computed size, family and colour of all 252 text items, takes a second screenshot with the text made transparent, and takes the worst-contrast pixel behind each text box (this includes the paper noise and the dark vignette at the slide edges, which the token table does not).
3. Cold render-only reader (sonnet, screenshots only, 100% laptop 1440x810 and 50% projector 960x540): `docs/reviews/slides_readability_cold.md`.

## Token pairs (flat colours)
```
light  title/body ink on paper                  #2B2118 on #EFE4C9  12.46
light  muted caption on paper                   #5E4D3B on #EFE4C9  6.39
light  muted th on paper                        #5E4D3B on #EFE4C9  6.39
light  accent idx/big numbers on paper          #A93426 on #EFE4C9  5.18
light  ink on card                              #2B2118 on #F8F0DC  13.87
light  muted on card                            #5E4D3B on #F8F0DC  7.11
light  accent on card                           #A93426 on #F8F0DC  5.77
light  onaccent on accent (pill, hot box)       #F8EFD9 on #A93426  5.72
light  eyebrow ink on paper                     #2B2118 on #EFE4C9  12.46
light  teal bar vs paper (graphic, 3:1)         #2F6F62 on #EFE4C9  4.65
light  line (staff, rules) vs paper (decor)     #B9A67C on #EFE4C9  1.89
light  muted on paper2                          #5E4D3B on #E2D3AB  5.44
dark   title/body ink on paper                  #F6EDD6 on #241A13  14.61
dark   muted caption on paper                   #CDBE9C on #241A13  9.29
dark   muted th on paper                        #CDBE9C on #241A13  9.29
dark   accent idx/big numbers on paper          #E3A93B on #241A13  8.12
dark   ink on card                              #F6EDD6 on #332920  12.17
dark   muted on card                            #CDBE9C on #332920  7.74
dark   accent on card                           #E3A93B on #332920  6.77
dark   onaccent on accent (pill, hot box)       #241A13 on #E3A93B  8.12
dark   eyebrow ink on paper                     #F6EDD6 on #241A13  14.61
dark   teal bar vs paper (graphic, 3:1)         #86C4B1 on #241A13  8.56
dark   line (staff, rules) vs paper (decor)     #6E5C45 on #241A13  2.66
dark   muted on paper2                          #CDBE9C on #33261C  7.97
```
Decoration only (not text, no ratio required): the staff lines are 1.89:1 on paper and 2.66:1 on the dark slides. They are kept faint on purpose and no text sits on them (the lowest text edge is y = 984 px; the staff foot starts at y = 1002 px).

## Result on the rendered slides (252 text items)
- Smallest font: 24 px (table headers, flow-box labels, credit lines). Nothing is under 24 px.
- Worst contrast of text of 44 px and larger: 4.55:1 (the 0.2016 on slide 3 at the paper edge). Limit 3:1.
- Worst contrast of body text (below 44 px): 5.40:1 (slide number on slide 4 at the paper edge). Limit 4.5:1. No body item is below 4.5:1 (0 of the 252 items counted as small).
- One item reported 1.0:1 (slide 6, the MusicXML description cell); it is a sampling artifact of a multi-line cell, p5 of its pixels is 11.5:1, and the 50% render shows it readable.
- Text over pictures: none. Pictures sit in their own white-framed boxes; labels and notes sit on the plain paper or card.

## What changed after the measurements and the cold reader
- Slide numbers: darker red (#8A2A1E) on light slides; they were 4.1:1 at the vignette edge, now 5.4:1 or more.
- Top label (eyebrow): from IM Fell English SC 28 px to Spectral 600, 26 px, spaced capitals. IM Fell is no longer used at any size.
- Captions and notes (`.small`): from italic muted grey to upright Spectral 500 in ink; on dark slides in the full light ink.
- Lead lines (slides 1, 14): upright instead of italic. The command on slide 14 is no longer italic teal.
- Table headers: Spectral 700, 26 px, ink colour, tighter spacing.
- Results slide: the striped bars (off-palette) are now outlined bars for one run and filled bars for a mean of 3; the bars start at zero (2,000 px per 1.0).
- Staff foot moved 16 px lower; data slide card text 24 px so the cards stay clear of it.
- Cost, data and start slides: lowest text edge 984, 986 and 969 px.

## Not fixed (stated)
- Text inside pictures (the OLiMPiC lines, the Lieder and Quartets pages, the damage before/after, the Bach manuscript) cannot be read at 50%. The slides do not rely on it; the words on the slide say what the picture shows.
- Slides 4, 10 and 14 remain dense. Counts on slide 4 were asked for by Ruggero.
- The cold reader looked at the screenshots before the last fixes. A second cold read after the fixes was not run; the measured numbers above are from the final render.

## Second cold render-only read (on v19 screenshots; report: slides_readability_cold2.md)
Fixed after it (deck v20): top label 30 px bold; slide 12 footer cut to the win rule, with the homr retrain line as its own smaller line; slide 14 command on its own lines in bold ink (was teal and wrapped mid-path); slide 14 licence line shortened to 26 px (full credits in the notes); slide 1 credit line shortened to 26 px. Re-measured on v20: smallest font 24 px, worst body contrast 5.39:1, worst large-text 4.51:1, lowest text edge 946 px.
Not fixed, listed by the reader: small text at 960x540 on the cream-on-dark slides; flow-box labels (24 px); labels baked into pictures (slide 2 strips, slide 11 "degrade_olimpic, seed 12" inside the image file); the 0.1816 win line is not drawn on the slide 12 chart; slides 2, 3, 6, 7, 8, 9, 11, 12 and 13 carry more than one idea (the report names one idea for each). The Manager asked for slides 4, 10 and 14 only.

## Third cold render-only read (v21 screenshots; report slides_readability_cold3.md) and final measure (v22)
Fixed after it: slide 10 "Other models" line 28 px bold; slide 14 rule line "Numbers always carry n. One run is not a win." now lead size, bold; slide 12 win-line label 30 px bold; slide 9 footnote 30 px; slide 6 "OMR-NED (edits per symbol)". Final measure on v22 (222 text items): smallest font 24 px, worst body contrast 5.39:1, worst large-text 4.55:1, lowest text edge 967 px (limit: staff foot starts at 1002 px).
Left as the reader noted, not changed: thin serif fine print is weak at 960x540 on the dark slides; slide 4 flow-box labels are 24 px; the 0.1816 line has no axis (its label carries the number). No fourth cold read was run.

## Second measure after the viewer complaint (2026-11-30, afternoon)
The deck was rendered in headless Chromium with the viewer's base style added, in four modes: normal, colour scheme dark, colour scheme dark with data-theme=dark, and Chromium forced dark; at 1280 wide and at 400 wide. The slides do not change with the colour scheme (pixel-identical apart from a 1-pixel animation edge), and every slide was read by eye at 1280. The numeric contrast check had passed on every slide, so the cause of "unreadable" was not colour in these renders. Two real defects found and fixed: (1) deck.json asked Google Fonts for Spectral weights 400 and 600 only, while the slides use 500 and 700, so the viewer drew faux weights; the weights 400, 500, 600 and 700 are now requested; (2) small text on the data slides was 26 px with free space below; it is now 28 to 30 px, body text weight 500. At 400 px wide, text of 24 to 30 px is about 5 px tall: not readable on a phone by any colour choice; the deck is made for a laptop or a projector.
