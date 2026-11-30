# Slide layout check 2 (deck "OMR intro deck", 13 slides)

Method (VERIFIED): headless Chromium over the DevTools protocol (`.../scratchpad/deck_preview/tools/run2.mjs`), one page `.../deck_preview/p2/index.html` with the stated reset CSS, deck.css, the 13 sections in deck.json order, the five /_blob images mapped to the files in docs/img (copies in p2/). Animations off. x-shape arrows render as plain grey bars with display:block (no drawing needed). Screenshots `.../deck_preview/p2/s01_cover.png` ... `s13_start.png`; measurements `.../deck_preview/tools/measure2.json`, `chains2.json`, `imgs2.json`. I looked at all 13 PNGs. Fallback font is DejaVu Sans (wider than DM Sans); headings use EB Garamond, which was present. Limits used: bottom 952 px, sides 128/1792 px, tolerance 8 px.

Text under 24 px: none in the HTML (smallest own-text node is >= 24 px on every slide). The captions printed inside the pictures are about 13 px and unreadable (see task, data, damage).

## Summary: 5 slides need fixes (opp1, opp2, task, data, next); 2 more are minor (damage, formats)

### 8 opp1 (Step by step: homr and copista) - BROKEN
- Both chains are wider than the 740 px card inner width. Left chain 847 px: last box "MusicXML" ends at x=1011, past the card edge (940) and is cut off by the right card's border ("MusicXML" shows as "MusicXMl"). Right chain 816 px: last box ends at x=1832, 40 px past the card and 40 px past the 1792 margin. Arrows shrank from the declared 40 to 32 px.
- Cause: `.box` is content-box with `padding:20px 24px` and a 3 px border, so a box with `width:140px` is 194 px wide. Declared widths do not include the 54 px.
- Fix in `slides/opp1.html`, all 8 `.box` in both `.chain` divs: add `padding:16px 8px` to the inline style (saves 32 px per box: left 847 -> 719, right 816 -> 688, both under 740), and add `flex:none` to the `x-shape` arrows. Alternative: `box-sizing:border-box` on those boxes with widths 130/130/150/120 (left) and 120/160/150/120 (right). Keep 26 px text.
- Box heights are uneven (77 to 108 px) because of 2-line vs 1-line labels; add `align-items:stretch` to `.chain` or shorten "Symbol detector" / "Small transformer" to one word each.
- Cards end at y=962, 10 px past the 952 limit (inside tolerance, but no slack). Cut card `padding` from 36 to 30 or drop `margin-top:40px` on the row to 28.

### 9 opp2 (One network: Zeus, Transcoda, Legato) - MINOR
- No box leaves its card now: chains end 19 to 30 px inside the card edge (Zeus 631 vs 661, Transcoda 1208 vs 1227, Legato 1759 vs 1792). SCROLLW flags (467 > 461, 478 > 461, 464 > 461) mean the chain content is 3 to 17 px wider than the card inner width; Transcoda "kern" sits right at the card border (x=1208, card padding is 36 px so it eats the padding). Fix in `slides/opp2.html`: `padding:16px 8px` on the 9 boxes, as in opp1, which gives 40+ px slack.
- Legato's chain is 108 px tall (Llama 3.2 wraps to 2 lines) while the other two are 77 px, so the three cards' text starts at different heights (503 / 503 / 549) and the big "not scored" lines do not line up (y=695 / 695 / 730). Fix: give the three `.chain` divs the same `min-height:108px` or make the Llama box `white-space:nowrap`. Then the three scores align.
- Empty area: cards end at 860, the bottom 220 px is empty. Optional: raise card `padding` to 44 or increase the big numbers; not needed.

### 2 task (Picture in, score out) - FIX (bottom margin, unreadable picture captions)
- The picture is 760x731 and ends at y=1021, 59 px from the slide edge, 69 px into the bottom margin. Left edge of the picture (x=131) is 3 px off the title margin (128) because of the picture border. Fix in `slides/task.html`: set the img to `width:690px;height:664px` (aspect 1200:1162 kept, ends at about 954).
- The three small captions inside the picture ("Input: scanned line ...", "True score, engraved ...", "Model output ... NED 0.17") are about 13 px, unreadable from the back. The slide text on the right repeats them (Top / Middle / Bottom), so this is acceptable. If the picture is regenerated, enlarge those captions to 24 px or delete them.
- Right column: text block is fine and balanced; "0.17" gives a good focal point. The small gray line below it ends at y=984, 32 px into the bottom margin: shorten to "36 edits for 208 symbols." (one line) or move the whole block up by cutting the second `p` margin.
- Distortion: none (aspect kept).

### 3 data (Three kinds of pictures) - FIX (images small, bottom text)
- Images shown at 480x125 (scanned) and 479x106 (drawn): the music is about the size of 8 px text; staff symbols can barely be made out. The middle page image 400x299 is readable as a page. Each `.imgbox` is 400 px tall and the line images use 106 to 125 px of it, so the cards have 130+ px of blank above and below the lines. Fix in `slides/data.html`: set `.imgbox` height to 300px, and enlarge the line images to the card inner width: scanned `width:480px` is already at the limit (card 520 minus 2 x 36 padding), so widen the three cards to 540 px (3 x 540 + 2 x 40 gap = 1700, over 1664; use gap 24 -> 1668, set cards to 538) or crop the pictures to the staff only so they show larger.
- The `Sources` footer ends at y=972 (20 px into the bottom margin), two lines at 28 px. Reduce card height as above (imgbox 400 -> 300 saves 100 px) and the footer ends near 870.
- SCROLLW: two `.imgbox` have content 465 > 451 px wide: the line images (480 px declared) overflow the imgbox by 14 px (the imgbox inner width is 451). They visibly fill the whole card width with no padding. Set image `width:451px` (scanned) and `451px` (drawn), keep height auto.
- The three images have white backgrounds and no border on a cream card, so the white line pictures look like pasted strips while the BSB page is dark framed. Optional: `border:1px solid #CFCBBF` on the line pictures.

### 4 damage (We draw them, then age them) - MINOR
- Picture 1000x500 (from 1200x610) is sharp; clean and damaged lines are readable and the texture shows. Its top caption text is about 16 px (readable on a projector only just). Layout: picture on the left from x=136 to 1120, text column on the right at x=1177 and vertically centered next to it. No overflow; content bottom 877.
- The picture is not aspect-locked to the original: 1200x610 = 1.967, shown 1000x500 = 2.0 (2% stretch, invisible). Set `height:508px` to keep the ratio.
- Gap between the picture's right edge (1120) and the text (1177) is fine. Bottom 200 px is empty; acceptable on a dark slide.

### 1 cover - OK
- No overflow. Heading breaks as "Reading old sheet music / with a computer", balanced. Content spans 270 to 814 of 1080, a bit high and centered: fine for a cover. Check 1 note about the orphan word is fixed.

### 5 bar (One number decides) - OK
- No overflow (bottom 857). "0.2016" is a strong focal point. The left column text is vertically lower than the right column's start (left block 440 to 770, right 330 to 850): they are centered against each other, fine. The right paragraphs are long (11 lines at 32 px); they are the densest text of the deck but readable. Nothing to fix. Optional: split "A win ..." into its own slide line if the talk runs long.

### 6 how (Two routes) - OK, one nit
- Chains end exactly at the 1792 margin, arrows 46 to 49 px (shrunk from 56) because the sum of declared widths is 1296 + 224 + 4 gaps > 1664. No box wraps or is clipped; chain 1 box heights are 118 / 118 / 118 / 118 / 82 (last box shorter, fine). Nit: arrows are plain bars here (the real renderer may draw arrowheads). To avoid the shrink: `flex:none` on the arrows and set the 300 px box to 260 px.
- Bottom 240 px empty; the closing line ends at y=836. Fine.

### 7 formats (Six ways...) - OK
- No overflow, bottom 905. Table is evenly spaced, the first row wraps to 2 lines. Third column ends at x=1735, inside 1792. Bottom text is 2 lines at 32 px, 905 < 952. The table header text is bold and slightly small relative to the rows but fine. No fix.

### 10 ours (SMT chain) - OK, one nit
- Content bottom 931, under 952. Chain boxes fit within 128..1792; the first chain's boxes have 154 / 118 / 154 / 118 px heights (3-line vs 2-line text), looks ragged. Fix in `slides/ours.html`: `align-items:stretch` on the chain, or shorten "Picture of one piano line grey, height 256" to "One piano line, grey, 256 high". Arrows are 56 px, good. The three cards below are balanced (card 2 has more empty space, fine). Footer is 2 lines at 28 px, ends 925.

### 11 results (bar chart) - OK
- No overflow (bottom 877). Longest value label ends at x=1621. Subtitle line sits tight under the h2 (y=288 right under the heading descender at ~262): add `margin-top:12px`. Bottom 200 px empty; raise the bar height from 44 to 52 px and row gap to fill it. The closing 3-line paragraph is 32 px and fine.

### 12 next (Four ideas) - FIX (tight at bottom, uneven cards)
- Footer "Every reason is a guess ... Why?" is 2 lines and ends at y=954, 2 px over the 952 limit (checks 1 had it at 1066; the heading rename and spacing cut already helped). The cards end at 843; the footer starts 33 px below.
- Card 1 text is the longest (6 lines in the grey block, ends at 802); card 4 ends at 685, so card 4 has 150 px of empty space. Card 1's grey block starts lower (y=585) than the others (555), so the "Why it might work:" lines do not align across the cards. Fix in `slides/next.html`: cut card 1's top text to "128,571 drawn lines passed the leak check; we trained on 8,000." (3 lines) so all four grey blocks start at y=555.
- Fix the footer: shorten to "Every reason is a guess from 1 to 3 runs. Open puzzle: homr with our clean staff finder scores 0.3520, with the released one 0.1737. Why?" or `margin-top:20px` on the footer and `margin-top:28px` on the row, so the bottom is under 940.

### 13 start - OK
- No overflow (bottom 851). Items 2 and 4 wrap with a single trailing fragment ("samples/olimpic_scanned_20", "you."): fix item 4 to "Open an issue before any GPU job; Ruggero submits cluster jobs." to stay on one line. The last line ("Numbers always carry n...") is 28 px and fine. Large empty bottom third, acceptable for a closing slide.

## Visual ranking
- Best: 10 ours (chain plus three cards, clear hierarchy), 5 bar (one huge number), 11 results (clean bars, color separates ours from others), 1 cover, 6 how (two clean rows).
- Weakest: 8 opp1 (clipped chain, boxes out of the cards), 3 data (tiny pictures, empty card space, 3 different image styles), 2 task (picture too large for the page, text in it unreadable), 12 next (dense, ragged four columns, bottom text at the edge), 13 start (plain text list, no visual).

## Count
13 slides checked; 5 need fixes (8 opp1, 2 task, 3 data, 12 next, 9 opp2 minor); 2 minor nits (4 damage, 10 ours/6 how arrows); the rest clean (1, 5, 7, 11, 13).
