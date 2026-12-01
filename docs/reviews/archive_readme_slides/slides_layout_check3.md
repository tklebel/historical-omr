# Slide layout check 3 (deck "OMR intro deck", 13 slides)

Method (VERIFIED): same as check 2. Headless Chromium, page `.../scratchpad/deck_preview/p3/index.html` (reset CSS, current deck.css, 13 sections in deck.json order, five /_blob ids mapped to the docs/img files), script `.../deck_preview/tools/run3.mjs`, screenshots `p3/s01_cover.png` ... `s13_start.png`, measurements `tools/measure3.json`, `chains3.json`, `imgs3.json`. I looked at all 13 PNGs. Fallback font is DejaVu Sans, wider than DM Sans by roughly 10 to 15 percent, so text overflows that show here are borderline in the real font but should still be fixed. Limits: bottom 952, sides 128/1792, tolerance 8.
Text under 24 px: none in the HTML (smallest 26 px). Captions printed inside the task and damage pictures are about 13 to 16 px (accepted last time, the side text repeats them).
SCROLLH flags on h2/h3/.mid/.big are only line-height clipping of big fonts (96 vs 88 etc.), nothing is cut visually. Ignore them.
The "rows=2" values in chains3.json are an artefact (arrows are centred, boxes are not); in the screenshots every chain is on one row.

## Still wrong: 5 slides need a fix (opp1, task, data, opp2, ours). 2 more have optional nits (next, start).

### 7 opp1 (Step by step: homr and copista) - FIX
- Chains now sit inside the cards (left ends 878 vs card edge 940, right ends 1750 vs 1792). Cards end at 950. Good.
- NEW problem: text pokes out of the boxes. `Transformer` (scrollWidth 166 in a 154 inner box, shown drawing over the box border and into the arrow), `MusicXML` (139 > 124, both chains, the "L" crosses the border), `Small transformer` (164 > 154). Cause: declared box widths (140/140/160/130 and 130/170/160/130) are too small for 26 px text once padding and border are counted inside.
- Fix in `slides/opp1.html`, `.box` inline widths, keep font 26 px:
  - left chain: `Symbol net` 130, `Relation nets` 140, `Transformer` 180, `MusicXML` 150 (sum 600).
  - right chain: `Page` 100, `Symbol detector` 170, `Small transformer` 170, `MusicXML` 150 (sum 590).
  - arrows `width:24px` instead of 32 and chain `gap:6px` instead of 8. Left total = 600 + 72 + 48 = 720, right 710, both under the 740 card inner width.
  - add `flex:none` to each `.box` so the browser cannot shrink them below the declared width.

### 2 task (Picture in, score out) - FIX (6 px)
- Picture is 690x668 and ends at y=958, 6 px past the 952 limit (it starts at y=290). Fix in `slides/task.html`: set the img to `width:680px;height:658px` (aspect 1200:1162 kept), bottom about 948. Right column text, "0.17" and the gray line (bottom 926) are fine.

### 4 data (Three kinds of pictures) - FIX (pictures still small)
- Bottom is fine now (footer ends 938, cards 835). The line images are shown at 456x119 and 456x101 inside a 300 px tall `.imgbox`: staff symbols are about 8 px tall, the text under the staff is unreadable from the back, and 180 px of each card is empty. The BSB page (380x284) reads as a page, which is enough.
- Fix in `slides/data.html`: for the two line images use `style="width:456px;height:200px;object-fit:cover;object-position:left center"` (scanned and drawn). That crops each line to its left 59 percent (scanned) or 51 percent (drawn) and shows the music at 0.86x and 1.0x of native size, about 1.7x to 2x larger than now. Bottom of the slide does not move. Optionally add `border:1px solid #CFCBBF` so the white strips do not look pasted on the cream card.

### 8 opp2 (One network: Zeus, Transcoda, Legato) - MINOR FIX
- Chains fit (Zeus ends 622 vs 661, Transcoda 1187 vs 1227, Legato 1753 vs 1792), no text leaves a box.
- Legato chain is 96 px tall (Llama 3.2 wraps to 2 lines) against 65 px in the other two, so the description text starts at y=523 vs 491 and "not scored" at 717 vs 685: the three cards do not line up. Fix in `slides/opp2.html`: add `min-height:96px` to the first two `.chain` divs (chain has `align-items:stretch`, so their boxes grow to match) or to all three.
- Cards end at 848, 230 px empty below: acceptable.

### 9 ours (SMT chain) - MINOR FIX
- Chain ends at 1602 (inside margin) and fits in one row. Box heights are uniform 178 now, but the text is top-aligned, so box 1 is full (4 lines: "Picture of one piano line grey, height 256") and boxes 2 and 4 have 60 to 80 px of empty space at the bottom. Fix in `slides/ours.html`: add `display:flex;align-items:center;justify-content:center` to the four boxes, and widen box 1 from 270 to 330 so it wraps to 3 lines (the chain has 190 px spare on the right).
- Footer ends at y=955, 3 px past 952 (inside tolerance). Make it one line or cut `margin-top` of the card row by 16 px.

### 12 next (Four ideas) - OPTIONAL
- Bottom 908, under the limit. Footer fine. Card 1's grey "Hint" block still starts lower (y=580) than the other three (y=538) because card 1's top text is 4 lines. Shorten card 1 to "128,571 drawn lines passed the leak check; we trained on 8,000." only if you want the four hints on one line; not needed.

### 13 start - OPTIONAL
- Item 2 wraps with a trailing fragment ("samples/olimpic_scanned_20") on its own line. Optional: `white-space:nowrap` on the code span with font-size 30 px, or accept. Item 4 now fits one line. Bottom 799. Plain list, no visual.

### OK, nothing to fix
- 1 cover (bottom 814, balanced heading), 3 bar (bottom 702, huge 0.2016; lower third empty), 5 how (both chains in one row, end 1752/1756, arrows 56 px, boxes equal height, closing line one row), 6 formats (bottom 905, table even), 10 damage (picture 1000x508 sharp, bottom 928), 11 results (bottom 878, longest label ends 1621; subtitle at y=296 is close to the heading but does not touch).

## Visual ranking (best first)
1. 9 ours (chain plus three cards, clear hierarchy)
2. 11 results (clean bars, colour separates ours from others)
3. 3 bar (one huge number)
4. 1 cover
5. 5 how (two clean rows)
6. 10 damage (the picture does the work, readable pairs)
7. 7 opp1 (good structure, but text spills out of boxes)
8. 8 opp2 (neat, uneven heights)
9. 6 formats (table, fine but text only)
10. 2 task (picture good, picture just too tall)
11. 12 next (four dense text cards)
12. 4 data (small pictures, empty card space)
13. 13 start (text list only)

## Count
5 slides still need a fix (7 opp1, 2 task, 4 data, 8 opp2, 9 ours; opp2 and ours are minor). 2 optional (12 next, 13 start). 6 clean.
