# Slide layout check 1 (deck "OMR intro deck", 12 slides)

Method: headless Chromium (playwright is not installed, so the page was driven over the DevTools protocol with Node), one temporary page with the section files in deck order and the stated reset CSS, 1920x1080. Screenshots: `/tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/deck_preview/p1/s01_cover.png` ... `s12_start.png`. Raw measurements: `.../deck_preview/tools/measure.json`. VERIFIED by measurement and by looking at every PNG.

Caveats. Fallback fonts (DejaVu Sans for DM Sans, a Garamond-like serif was present for headings) are wider than DM Sans, so tight rows are slightly pessimistic. deck.css loads after the reset CSS, so h1/h2 render at 120/80 px, not 96/64. The `x-shape` arrows were not drawn by any renderer here, so arrows show as plain bars; the shrinking of arrows below is a flex effect that will happen in the real renderer too unless it sets flex-shrink:0. No text under 24 px anywhere (smallest is 26 px in the chain boxes; 28 px `.small`). No element passes the 1920x1080 section edge. Most "scrollHeight > clientHeight" hits on h2/h3 are line-height noise (the 1.1 line-height is smaller than the font box), not real clipping, and are ignored below.

## Problems (4 slides need a fix: opp1, opp2, next, lmx; 2 more are minor: cover, formats)

### 7 opp1 (Step by step: homr and copista) - BROKEN
- The two chains are wider than their cards. Card inner width is 812-72 = 740 px. Left chain needs 826 px (boxes 170+170+190+140, three 40 px arrows, three 12 px gaps), right chain needs 876 px. Result in the screenshot: the MusicXML box sticks out of the right edge of the left card (ends at x=929 of a card that ends at 939) and the copista MusicXML box pokes out of the right card past the card edge (x=1795 vs 1791), the arrows collapsed to zero width (flex shrink), and boxes got squeezed to four-line text ("Staff / and / symbol / net").
- Fix in `slides/opp1.html`, both `.chain` divs: set `flex-wrap:nowrap` and give the arrows `flex:none`, and cut widths to fit 740 px. Left chain: boxes 140/140/160/130 (=570) + arrows 3 x 32 (=96) + gaps 3 x 8 (=24) = 690. Right chain: boxes 130/170/160/130 (=590) + 96 + 24 = 710. Or drop the `rise` card padding from 36px to 28px and widen cards to 830. Keep font-size 26px (do not go lower).
- Boxes then have different heights (3 to 4 lines); add `align-items:stretch` to `.chain` or make the text shorter ("Staff and symbol net" -> "Symbol net", "Two staff-relation nets" -> "Relation nets", "Small transformer decides meaning" -> "Small transformer").
- Cards have ~110 px of dead space at the bottom, content ends at y=898 of 952; fine.

### 8 opp2 (One network: Zeus, Transcoda, Legato) - BROKEN
- Same cause. Card inner width 536-72 = 464 px; chains need 536 px (150+180+110 + 2x36 + 2x12) for Zeus and Transcoda, more for Legato. In the screenshot: the "kern" box overlaps the border and the gap between the Transcoda card and the Legato card (x up to 1253 while the card ends at 1227); arrows are gone; in Legato the arrows are slivers (about 8 px wide) and the model box is a tall four-line column.
- Fix in `slides/opp2.html`, all three `.chain` divs: arrows `flex:none; width:28px`, gap 8px, box widths 120 / 150 / 100 (Zeus: 370 + 56 + 16 = 442). Transcoda first box: "Page 1485x1050" needs two lines at 120 px; accept. Legato (4 items): boxes 110 / 130 / 80 = 320 + 56 + 16, but "Llama-3.2 vision model" wraps to 4 lines; shorten to "Llama 3.2" and put "vision model" in the text below.
- Alternative: widen the cards from 536 to 560 and cut `.row` gap from 32 to 24 (3 x 560 + 48 = 1728 > 1664, so no; keep 536).

### 11 next (Four ideas, each with a reason) - TIGHT, BOTTOM TEXT OUT OF MARGIN
- Total content bottom is 1066 px against the 952 limit (1080 - 128 padding). The footer line "An open puzzle: ..." wraps to two lines and its second line ("Why?") ends at y=1066, 14 px from the slide edge, well into the bottom margin. The cards end at 943.
- Fix in `slides/next.html`: (a) the card h3 "Other architectures" wraps to two lines at 392 px, pushing that card taller than the others. Rename to "Other designs" or "New design". (b) Reduce `margin-top:40px` on the row to 28px, the footer `margin-top:36px` to 20px, and shorten the footer to "Open puzzle: homr with our own clean staff finder scores 0.3520, with the released one 0.1737. Why?" so it still fits on one line (it is 1664 px wide at 32 px; the current text breaks after "0.1737."). Better: shorten the "Why it might work" text in card 2 to "our SMT is small (10.9M). A taller picture alone did not help (0.2665, n=1)." so the cards end near 880 and the footer lands under 952.
- Card widths 392 x 4 + 3 x 32 = 1664: fine.

### 5 lmx (Why we settled on LMX) - TIGHT
- Content bottom 1014 (limit 952). The "Honest limit" paragraph (28 px, two lines) ends at y=1014, 66 px from the edge, inside the bottom margin. Left stat card has four description lines, the other two have two or three, so the three cards look uneven (the empty space in cards 2 and 3 is fine, but the left card is the tall one).
- Fix in `slides/lmx.html`: shorten the "Honest limit" text to one line (about 110 characters at 28 px): "Limit: at 256,000 steps the three LMX formats tie within noise (n=3 each); kern alone is worse (0.3462 vs 0.2548)." Shorten card 1 to "cost of the LMX format alone; kern costs 0.1062 (true answers written, converted back, scored)" or reduce the line above the code box from two lines to one (it is 40 px lead at 2 lines). Either one gets the bottom under 952.

### 2 data (Pictures in, scores out) - MINOR
- Content bottom 1025 (limit 952): the card text in the middle and right cards ends at y=989 and the cards end at 1025, 55 px from the edge, inside the bottom margin. The 3 cards have 400 px image boxes of which the images are empty here, so the real height depends on the images; with real images it is the same height.
- Fix in `slides/data.html`: cut `.imgbox` height from 400 to 340 px (all three) so the cards end at about 965, or shorten the middle card text "240,378 pages listed, no true score. We only look at them (BSB page, public domain)." to "240,378 pages, no true score; we only look (BSB, public domain)." Also the three headings sit at slightly different heights (Test, Old pages, Training at y=777/776/777 are fine).

### 1 cover - OK
- No overflow. The h1 breaks as "Reading old sheet music with a / computer": a one-word orphan line. Fix in `slides/cover.html`: add `style="width:1500px"` is not enough; insert `<br>` after "music" ("Reading old sheet music<br>with a computer") for a balanced break. Slide is empty at the bottom third but that is normal for a cover.

### 4 formats - UNBALANCED (not broken)
- Content ends at y=757; the bottom 320 px of the slide is empty while the table is set at 32 px. Fix in `slides/formats.html`: raise the table `font-size` from 32 to 36 px and add `th,td` padding (the preview CSS gives .35em; in the real deck set `td{padding:.5em .6em}`) so rows take about 90 px each; ends near 900. The column "What it is" at row 1 wraps to two lines, which is fine. Also the third column starts at x=1412 and "SMT++, Transcoda" ends at 1714, within the 1792 limit.

### 3 how - OK, one nit
- No overflow, arrows are visible (they are 56x28 here). The first chain's "Rules or a small network build the score" box is three lines and taller than its neighbours, so the row looks ragged; change the text in `slides/how.html` to "Rules build the score" to get a flat row. The closing line "We build the second kind: ... training pictures." breaks leaving "pictures." alone on a line; cut it to "We build the second kind: one model, no hand-made rules. It needs many training pictures." with `width:1500px` is not a fix; use "We build the second kind: one model, no hand-made rules, many training pictures."

### 6 bar - OK
- Big number and text balanced; the bottom third is empty but nothing is cut. The `.big` 200 px number is fine. Nothing to fix. (Optionally vertically centre the row: add `margin-top:40px` to the `.row`.)

### 9 ours - OK
- Content bottom 951, exactly at the limit. The first chain row is uneven (box heights 154 / 118 / 154 / 118), caused by differing line counts; acceptable. No fix needed. Arrows are visible.

### 10 results (bar chart) - OK
- No overflow; bar labels fit; the longest value label ends at x=1620. The bottom 250 px is empty. Optional: raise the bar row height (56 to 66 px) in `slides/results.html` to fill the slide.

### 12 start - OK
- Item 2 wraps after "python ops/score_sample.py" leaving the argument on its own line; acceptable. Bottom third empty. Nothing to fix.

## Count
12 slides checked; 3 with real layout problems (7 opp1, 8 opp2, 11 next), 2 tight at the bottom margin (5 lmx, 2 data), 1 unbalanced (4 formats), 6 clean or nit-only (1, 3, 6, 9, 10, 12).
