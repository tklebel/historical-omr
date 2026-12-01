# Data slide check ("Three kinds of data, kept apart")

Slide: `.../scratchpad/deck/project/slides/data.html`. Deck not edited, no git.

## Job 1. Cold read (done first, from the slide text, aside and img alt texts only)

Reader: hackathon newcomer, knows nothing about the project.

What I understood:
- Kind 1, TRAIN: a picture of a music line plus the digital score it was made from. The pictures are drawn by computer from digital scores, then "aged" (made to look old). The model learns from these pairs. Sizes: OLiMPiC synthetic 14,390 lines (8,000 used), "our drawn set" 156,290 (128,571 after a "leak check"), GrandStaff 41,598.
- Kind 2, NO TRUE SCORE: 332,788 old scanned pages with no digital score. Today they give 449 paper-texture patches (from 200 BSB pages) for the aging step, and a place to look at what the model does (aside calls it a demo). Never trained on, never scored. The aside adds: using them to make more synthetic pictures is a possible next step.
- Kind 3, TEST: real scans with the true score (OLiMPiC scanned, 2,472 lines). This is the one used to measure: the model answer is compared with the true score.
- Measure vs train: trains on kind 1, measured on kind 3. Kind 2 is neither.
- "Never trained on" appears twice in the card text (kind 2 and kind 3) and once in the aside. Yes, it is clear that the test data is never trained on.

What is unclear or jargon:
1. "tuning", "confirm", "sealed" are only half explained. Card says "tuning 1,396 (choose models)", "confirm 1,076 (once per final model)", "Sealed: five other test sets, opened once at the end". A newcomer can guess, but "confirm" does not say what it confirms (a final check of the chosen model on data not used for choosing), and "sealed" does not say why (nobody looks at them until the end, so the final number is honest). The aside names the five sealed sets but not what they are. Suggest on-slide: "tuning: pick between models; confirm: one last check per final model; sealed: not touched until the end".
2. "leak check" is not explained (a check that no test line also appears in training). A newcomer cannot tell what was removed (156,290 to 128,571).
3. "OLiMPiC", "GrandStaff", "BSB" are bare dataset names with no gloss. BSB is spelled out only in the other card ("Bavarian State Library" without the abbreviation), so BSB is never defined.
4. "our drawn set 156,290" vs "OLiMPiC synthetic 14,390 (we use 8,000)": the reader does not learn which of the three trains the model (all? only the 8,000?). Also unclear which counts are lines and which are pages.
5. "aged" (box labels "Drawn, then aged", "Aged") is only understood from the alt text and aside; on the slide "Aged" as the final box of chain 2 reads as an output, but it is the aging step. "Blank margin -> Paper texture -> Aged" is cryptic: it means paper patches cut from blank margins are used to make drawn pictures look old.
6. Kind 2 pill "NO TRUE SCORE" and the title "Old scans, no digital score" use two phrasings for the same thing; "true score" in kind 3 means the human-made correct score, "digital score" in kind 1 means a computer score. Newcomer may think they differ.
7. The chain in card 3 shows the model answer going from "Scan" and then "True score" as a third step; the arrow direction suggests Scan to Model to True score, which is not how scoring works (the model answer is compared with the true score). Better: Scan -> Model answer, then "compare with" True score.
8. "tuning is the one number in this talk" (aside only): the slide itself does not say which number the talk reports; fine in the aside.
9. Aside says "Sealed: ... MusiCorpus (309), CollabScore (172)" while the slide says "five other test sets": consistent (5 named).

Verdict: kinds, roles (train / test / neither) and "never trained on" are clear. Tuning/confirm/sealed, leak check and BSB need one short gloss each.

## Job 2. Layout

Method (VERIFIED): same as check 3. Headless Chromium 1920x1080, page `.../deck_preview/p4/index.html` (reset CSS, current deck.css, only this section, the three /_blob ids mapped to docs/img files in a temp copy), script `.../deck_preview/tools/run4.mjs`, screenshot `.../deck_preview/p4/s01_data.png`, measurements `tools/measure4.json`, `chains4.json`, `imgs4.json`. I looked at the PNG. Fallback font is DejaVu Sans (wider than DM Sans by about 10 to 15 percent), so wraps below are worse than in the real font. The arrow x-shapes show as small grey squares here (custom element not defined in this preview); same in earlier checks, ignore.

Measured:
- Bottom: lowest text/box ends at y=935 (card 2 text and the card bottoms). Limit 984. OK, 49 px spare.
- Chains inside card inner width 456: chain ends at x=616 / 1184 / 1752 against inner right edges 620 / 1188 / 1756 (card inner is 164 to 620, etc). Content widths 126+148+110 + 2x22 + 4x6 = 452 <= 456. OK. No text leaves a box, no SCROLLW issues.
- Text size: smallest 24 px (box labels), body 26 px, h3 38 px. None under 24. OK.
- SCROLLH flags on h2/h3 are line-height clipping only; ignore.
- Pictures: drawn line 456x101 (native 900x199), scanned line 456x119 (native 900x234, cropped from the left by object-fit:cover), BSB page 147x110. The staves are about 8 px tall in the drawn and scanned lines; note text under the staff is small. Same smallness as flagged in check 3 (that fix of 200 px tall was not applied here; the imgbox is 110 px).

What looks wrong in the screenshot:
1. Pill of card 2 ("2 · NO TRUE SCORE", width 200 to 290 px set inline) wraps to two lines in the fallback font. That pushes everything in card 2 down by about 34 px: its title (y=395 vs 360 and 361), picture, chain (boxes at y=550 vs 517) and text no longer line up with cards 1 and 3. Fix: pill width to 340px (or `white-space:nowrap;width:auto;padding:0 24px`), or shorten the label to "2 · NO SCORE".
2. Chain box heights differ: card 1 boxes are 120 px tall (the label "Drawn, then aged" wraps to three lines), cards 2 and 3 are 92 px. Fix: widen the middle box of chain 1 from 148 to 170 and narrow "Digital score" (126) / "Model" (110) to 120 / 100 so "Drawn, then aged" takes two lines (total 120+170+100+44+24 = 458, one px too wide: use 118/168/100 = 386+68 = 454); or set `min-height:92px` on all chain boxes and shorten the label to "Drawn, aged".
3. Images are small and unequal: the BSB page (147x110) sits centred while the two lines are left-aligned full width; fine as a page, but the lines are hard to read from the back. If space is wanted: card bottoms are at 935, 49 px spare under the limit 984, so the imgbox could grow from 110 to 150 px (line images `height:150px;object-fit:cover;object-position:left center`) and still end at about 975. Tight; safer is 130 px (bottom about 955 after fixing item 1, which saves 34 px in card 2).
4. Empty space at the bottom of cards 1 and 3 (about 150 px) against card 2 whose text fills to the bottom. Cards are stretch-aligned so heights are equal; acceptable. The text in card 2 is the longest (7 lines); to balance, trim it: "332,788 pages listed. Used now: 449 paper patches (200 BSB pages) for the aging step, and to look at model output. Never trained on, never scored." (BSB spelled out in a library list is in the README; the aside can keep sources.)
5. If you add the glosses from Job 1 (tuning/confirm/sealed, leak check), card 3 text (6 lines, about 150 px free) has room for about 2 more lines; card 1 has room for 2 to 3 more lines; card 2 has none, so cut its list of libraries first.

Fix list (priority):
1. Card 2 pill: `width:340px` or nowrap. (Alignment of all three cards.)
2. Chain 1 box widths so all boxes are the same height (2 lines).
3. Add one-line glosses for leak check, tuning / confirm / sealed; define BSB.
4. Optional: imgbox 130 px with larger line crops.
