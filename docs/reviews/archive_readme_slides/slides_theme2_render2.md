# Slides, restyled deck, render check 2 (p9)

Method (VERIFIED): headless Chromium, 1920x1080, animations off, as p8. Page `.../scratchpad/deck_preview/p9/index.html` built from CURRENT `.../scratchpad/deck/project/deck.css` (6156 bytes, 23:44) and the 14 slides in deck.json order, fonts.css as p8, same image mapping (8 blob ids -> pd_a_crop, pd_b_web, prediction_vs_truth, olimpic_synthetic_line, bsb_pool_page, olimpic_scanned_line, damage_before_after, pd_c). Runner `.../deck_preview/tools/run9.mjs`, staff test `.../tools/col9.mjs`. Output: `.../p9/s01_cover.png` ... `s14_start.png`, `.../tools/measure9.json`, `coll9.json`. I viewed all 14 PNGs. Note: Cormorant Garamond loads only at 700 (600 is a fallback to 700; harmless).

## maxBottom (px, limit 984)
cover 962, task 968, bar 756, data 943, how 826, formats 878, opp1 948, **opp2 1006 (FLAG)**, ours 923, cost 969, damage 905, results 896, next 887, start 962.

## Staff collisions
Only slide 8 (opp2): the three cards run to y=1006 and cross the five staff lines (staff band about 986-1044) and the note glyph. All other slides clear (cost 969 and start 962 end above the staff top 986, tight but not touching).
The SCROLLH warnings in measure9.json (1-4 px on headings and paragraphs) are line-height clipping boxes, not visible cut-off.

## Digits
- Big numbers and body digits (Cormorant 0.2016 on 3, 0.17 on 2, 0.2016/0.2841/0.2494 on 7 and 8, Spectral numbers on 10 and 12 and 14): LINING. Slide 3 "0.2016", slide 10 table, slide 12 bar labels all lining, no clipping, no overlap.
- NOT lining: everything set in IM Fell English SC (`--label`): the slide counter "01/14" (all slides), the cover eyebrow dates "2026-11-30 to 2026-12-01" (slide 1), pills "1 . TRAIN", "2 . NO TRUE SCORE", "3 . TEST" (slide 4), table headers on slide 10 ("H100-HOURS" reads "H1oo", "PER 1,000 STEPS" reads "1,ooo"). IM Fell has old-style figures only.

## Visible problems and CSS fixes
1. Slide 8: cards 1006 px tall, collide with staff. Fix: `.mid{white-space:nowrap}` plus, for the two "not scored" lines, a smaller size: add `.mid.txt{font-size:72px}` and class it (or inline `font-size:72px`) in opp2.html lines 16 and 23. "not scored" now wraps to two lines at 104 px and makes the cards 130 px too tall. Alternative: `.card{padding:28px}` on this slide.
2. Slide 10 table header digits ("H1oo-HOURS", "1,ooo"): `th{font-family:var(--body);font-weight:600;font-size:24px;font-variant-caps:all-small-caps;letter-spacing:.1em}`. Applies to all tables, so slide 6 headers change too, which is fine.
3. Slide 1 eyebrow dates, and counters on all slides: `.idx,.eyebrow{font-family:var(--body);font-weight:600;font-size:26px}`. Keeps the small-caps look through `text-transform:uppercase` that `.eyebrow` already has; `.idx` stays as is otherwise.
4. Slide 4 pill numerals: `.pill{font-family:var(--body);font-weight:600;font-size:26px;text-transform:uppercase;letter-spacing:.12em}`.
5. Slides 5, 7, 8, 4 (and 9): text in `.box` sits at the top of the box, empty space below (boxes are stretched to equal height). Fix: `.box{display:flex;align-items:center;justify-content:center}`.
6. Slide 6: header cells are centered while column cells are left-aligned ("FORMAT", "WHAT IT IS", "USED BY" float over the wrong places). Fix: `th{text-align:left}` (slide 10 already right-aligns its numeric columns by inline style; if that is inline on th it still wins, check after).
7. Slide 13: card 4 title "More real damage" wraps to two lines, pushing its body 50 px lower than the other three cards. Fix: shorten the title to "Real damage" (or `.card h3{white-space:nowrap}` with the title "Real damage").
8. Slide 10: last paragraph ends at y=969, 17 px above the staff. Fix: `p.txt{margin:0}` or drop the intro paragraph size by 2 px; or trim "Other models" paragraph to one line. Tight but legal.
9. Slide 3: text block ends at y=745, the lower third is empty. Optional: `justify-content:center` on the `.row` of the slide, or move `.big` down 40 px (`margin-top:40px`).
10. Slide 9: first box wraps "Picture of one piano / line / grey, height 256" into 3 lines with a lone "line". Fix: make the box 40 px wider (`width:500px` inline) or write "Picture of a piano line".
11. Slide 14: the teal code string in the italic list is fine; the caption "A. Bosse ... CC0)" wraps with a lone "CC0)" (scrollW 562>560 on its div). Fix: `font-size:24px` on that caption or drop "Musee Carnavalet, ".
12. Slide 11: the picture header in the image reads small (about 14 px, inside the PNG, not CSS). No fix in CSS; leave.
