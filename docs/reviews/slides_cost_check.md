# Slides 9 (ours) and 10 (cost): cold read and layout check

## Part 1: cold read (newcomer, text only)

Understood: the model reads a picture of one piano line, a ConvNeXt encoder turns it into features, an 8-layer decoder writes "LMX words" (184 kinds) one at a time, and the text is converted to MusicXML. It trained 256,000 steps of 16 lines on 8,000 real-style (OLiMPiC) lines plus 8,000 drawn lines, with fake scan damage. Slide 10: a run of the same recipe costs 6 to 11 GPU hours on one H100 card; three random restarts of the 8.4-hour recipe cost about 25 card-hours, about 8.5 hours wall time on 3 cards, plus 0 to 22 hours of queue. Other models cost far more per step.

Jargon or unclear:
- "SMT" is only spelled out in the aside; "10.9 million parameters" is explained only in the aside. Put "Sheet Music Transformer" on the slide. Aside is not seen by a newcomer reading the slide.
- "ConvNeXt", "LMX", "OLiMPiC", "MusicXML", "PRAIG", "decoder", "encoder": never explained on the slide. "LMX words, 184 kinds" has no gloss (a text code for music).
- "Picture ... grey, height 256": height in pixels? Say "256 pixels tall".
- "Steps": defined only in the aside ("one step is 16 pictures"). Slide 9 says "16 lines per step", so a reader can get it from 9, but slide 10 does not say it. Add "(1 step = 16 lines)" to the table subtitle.
- "Per 1,000 steps": column is clear only if you divide; the reader cannot tell why it is shown. Say "H100-hours per 1,000 steps" in the header or drop the column (it is just hours / steps; the rows only differ 0.024 to 0.044).
- "starts" in "3 starts of the 8.4-hour recipe" is unclear (random restarts with different random seeds). Write "3 runs with different random starts".
- "Time-limit stops and re-runs are not included", "measured, not audited": unclear to a newcomer. Say "Hours of jobs that failed or were restarted are not counted."
- "H100-hours" is not explained: one hour on one H100 GPU card (the title "Hours on one H100 card" helps; add "H100-hour = one card running one hour").
- "homr transformer", "7B model": homr was not introduced on these two slides; "7B model" links back to "7-billion-parameter" on slide 9 only if the reader notices. Say "our 7-billion-parameter model (slide 9)".
- "Taller picture (384)" : 384 what? Say "384 pixels tall (vs 256)".
- "queue time (0 to 22 hours seen)": queue not explained (waiting for a free card on the cluster).

Can the cost table and example be followed? Table yes, once "steps" and H100-hours are known. Example: 3 x 8.4 = 25.2 ok; 3 cards in parallel, one run each, 8.4 h, "about 8.5" ok but the reader must infer "parallel, one card per run". Say "run side by side on 3 cards".

Consistency:
- Slide 9 aside "about 8 H100 hours" vs slide 10 "8.4" (best recipe = damage plus 8,000 drawn). Fine but use 8.4 in both.
- Slide 9 says "16 lines per step"; slide 10 aside says "16 pictures". Use "lines" in both.
- Slide 9 aside: "one pass over 8,000 lines is 500 steps" but the best run trains on 16,000 lines (8,000 + 8,000): that is 1,000 steps per pass, 256 passes... Ambiguous; state which set.
- Per-1,000 column checks out (6.1/256=0.024, 7.8/256=0.030, 8.4/256=0.033, 11.3/256=0.044, 1.0/40=0.025). Homr 0.8 and 7B 3.2 (6.4/2) are 25x and 100x the 0.03, which is the point; the slide could say it.
- "mean of 3" (0.2436) on slide 9 is a score with its run count: fine. Slide 10 gives no run count for the hours (one run each?). Say "one run each" if true (aside says one card per run).
- "Scan damage" row 7.8 h vs aside "start 0 took 16.9 h, not used": a newcomer cannot see this; fine in notes.

## Part 2: layout (rendered 1920x1080, deck.css, headless Chromium, DejaVu fallback font which is 10-15% wider than DM Sans)

Method: same as check 3: page `scratchpad/deck_preview/p5/index.html`, script `scratchpad/deck_preview/tools/run5.mjs` (copy of run3.mjs, port changed), screenshots `p5/s01_ours.png`, `p5/s02_cost.png`, measures `tools/measure5.json`, `chains5.json`. I looked at both PNGs. Limits used: bottom 984, right 1760 (section padding is 128 in deck.css, so the real content box is 952 / 1792; both slides pass either way).

Slide 9 ours: max bottom 938, rightmost chain end 1632, the three cards end at x=1792, 32 px past your 1760 limit (they match the 128 px page padding, so only a problem if the true margin is 160). If 1760 is binding: card width 520 -> 500 and gap 40 -> 32 (row ends 1724). Nothing past y=984. No text under 24 px (smallest 28, the footnote). No overlap. Issues:
- Chain boxes: text top-aligned, box 4 ("LMX words 184 kinds") has 100 px empty bottom, box 3 about 70 px; box 1 wraps "line" alone on a line ("Picture of one piano / line / grey, height 256"), box 2 wraps "blocks" alone. Fix: on the four `.box` add `display:flex;align-items:center;justify-content:center`; widths 330->360 (box 1, "Picture of one piano line" then fits on 2 lines), 300->340 (box 2). Chain then ends at 1632+70=1702 (< 1760).
- Footnote (`.small`, 2 lines) sits 34 px under the cards, almost touching them; raise `margin-top:16px` to `margin-top:32px` (bottom 954, ok).
- Cards: card 2 has 3 lines of text vs 4 in the others; empty space only, fine.

Slide 10 cost: max bottom 822, nothing near limits; no text under 24 px (table 32, notes 32, subtitle 28). Issues:
- Table has no CSS in deck.css (no `table`, `th`, `td` rules): browser defaults, no row padding, no rules, header cells centred while body cells are left-aligned, numbers not right-aligned. Header "Per 1,000 steps" WRAPS to two lines (cell 266 px wide minus padding) and "Kind of run" is centred over a left-aligned column. Rows are 38 px high, tight.
- Fix (add to the slide, inline `<style>` or deck.css): `table{border-collapse:collapse} th,td{padding:12px 16px;text-align:right;border-bottom:2px solid #CFCBBF} th:first-child,td:first-child{text-align:left} th{white-space:nowrap}` and change the header widths to 46% / 16% / 18% / 20% (Per 1,000 steps needs about 290 px at 32 px bold; 20% of 1664 = 333). Rows then 62 px each, table height about 370 px, ends about y=700; example text moves down by about 130 px: last line ends about 950, which is still under 984 but over 952. To be safe set the example `margin-top:28px` and the second paragraph `margin-top:12px`, or use `td,th{padding:8px 16px}` (rows 54 px, ends about y=930).
- Optional: bold the 8.4 row (the example uses it) with `style="font-weight:700"` on that `<tr>`.
- Bottom third of the slide is empty (822 of 1080) as of now; the padding fix uses it.

Fixes not applied (I did not edit the deck files).
