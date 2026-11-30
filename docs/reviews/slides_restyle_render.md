# Restyled intro deck: render and layout check (2026-11-29)

PNGs: /tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/deck_preview/p6/ (s01_cover.png ... s14_start.png, plus s01_cover_anim300ms.png). Raw numbers: deck_preview/tools/measure6.json, chains6.json, imgs6.json. Script: tools/run6.mjs. Images in p6 were mapped by alt text (/_blob ids to docs/img files); 14 sections, no unmapped image.

## Fonts: NOT available offline
fc-list has only 13 faces, none of Space Grotesk, Source Serif 4, JetBrains Mono; no copy under ~/.cache. Rendering used the fallbacks: DejaVu Sans (for Space Grotesk/Helvetica Neue/Arial), DejaVu Serif (for Source Serif/Georgia), DejaVu Sans Mono. DejaVu is clearly WIDER than Space Grotesk (about 10-15 %) and wider than Source Serif 4 italic (about 10 %). So line breaks and heights here are pessimistic: if a slide fits here it will fit with the real fonts; titles and italic notes will take fewer lines there. The final check on the real fonts must be done where Google Fonts load (browser online).

## Per slide (maxBottom of content, px of 1080; limit 984)
| slide | maxBottom | notes |
|---|---|---|
| 01 cover | 964 | tallest. h1 wraps to 4 lines in DejaVu (SCROLLH h1 465>457, SCROLLW .col 1000>855: the h1 box is slightly narrower than the column). Real font will likely give 3 lines. |
| 02 task | 947 | image block bottom 947 plus its shadow to about 955 |
| 03 bar | 733 | |
| 04 data | 931 | SCROLLW 455>452 on the two imgbox and one chain (3 px, harmless) |
| 05 how | 858 | |
| 06 formats | 769 | |
| 07 opp1 | 944 | |
| 08 opp2 | 939 | "not scored" wraps to two lines at 100px+, fills the card |
| 09 ours | 932 | |
| 10 cost | 937 | |
| 11 damage | 928 | |
| 12 results | 956 | last paragraph 3 lines |
| 13 next | 904 | |
| 14 start | 858 | |

No element past y=984 and none past x=1792 (the extended PAD test, which covers text, img and x-shape, found nothing on any slide). No text under 24px on any slide (smallest: 24px captions). No element is clipped.

SCROLLW/SCROLLH: only the following. Every h2 reports SCROLLH 80>76: the h2 line box is 72px*1.06=76px and DejaVu ink is 80px. Visible glyphs are not cut (section has overflow hidden but the h2 sits far from an edge); harmless, but set `h2{line-height:1.1}` (79px) to silence it. Same cause for `.mid` (104>96, 200>192) and `.big` (216>200): numbers with line-height below 1.1. Not clipped; only line boxes. Cover h1 465>457 same cause.

## Chains
Within each chain all boxes have equal height (stretch works): data 90/90/118 (the third card 118 because "Compare to true score" wraps to 3 lines), how 104, opp1 94, opp2 96, ours 176. Across the three chains of slide 04 the heights differ (90, 90, 118), and chain 2 in slide 04 sits lower than chains 1 and 3 because the card heading wraps to 2 lines ("Old scans, no digital score"). Visible in the PNG: the three chains are not aligned on one baseline. "rows=2" in chains6.json is only the arrow offset, not a wrap. All chains end inside their parent (lastRight <= parentRight).
Fix for 04: give the card h3 a fixed 2-line height, `section#data h3{min-height:2.24em}`, and `.chain{min-height:118px}` or `align-items:stretch` with `.box{min-height:118px}`; or shorten "Old scans, no digital score" to "Old scans" so all three headings are one line.
Slide 09: the chain boxes are 176 high but text is top-aligned and the last box ("LMX words 184 kinds") has empty space below. Add `.box{display:flex;align-items:center;justify-content:center}` to centre text in every box (also visible in 05, 07, 08 where one-line boxes sit top-aligned next to 2-line boxes).

## Cover animation (s01_cover_anim300ms.png)
At about 300 ms: eyebrow line and rule are visible, h1 is already visible but dimmed (partly faded in, about 70 %), the goal sentence is almost invisible, the picture, caption, subtitle, staff and note are absent. So the staged reveal does start hidden for everything except the heading, which is already half in at 300 ms. If a fully empty first frame is wanted, give the h1 `--i:0` with a 150 ms delay; otherwise fine.

## Contrast (visual)
- Coral #E45F4D as text on ink (big numbers 0.2016, 0.2841, 0.2494, "not scored"): readable at 100px+; ratio about 4.7:1, passes for large text.
- Coral on paper (the "0.17" on slide 02, 120px): ratio about 3.2:1 on #F4F1E8; passes only because it is large text (3:1). Do not use coral for small text on paper. Nothing small is coral.
- Ink text on coral boxes (chain highlighted box, bars): ratio about 5:1, fine. On dark slides the highlighted boxes use ink text on coral, also fine.
- Muted italic (#71807D) on paper, 28px, is about 3.7:1 (slides 04, 09, 13 hint text and notes): low for 28px italic. Fix: `.small{color:#5C6B68}` (about 5.2:1) on light slides.
- Muted #A9B8B3 on ink: fine.
- Staff lines and the idx number (24px mono, muted on paper, about 3.7:1): same fix, `.idx{color:#5C6B68}`.

## Staff at the foot (y 982-1040)
Staff lines run y 986-1042 at x 128-1792. No content reaches them: max content bottom is 964 (cover, text) and the cover text has a free band 964-986 (22 px). OK.
Collision found: the coral note stem (section::before, x 1716-1720, y 940-1024) starts at y=940. Content boxes ending below 940 at x 1716 touch or cross it: slide 07 (cards end 944, right edge 1792), slide 08 (939; touching), slide 02 (italic note near x 1700, bottom 947; the stem sits right of the text at 1716 and nearly touches), slide 12 (text 956 but "audited." is at left, no hit). In the PNGs the stem is visibly tangent to the bottom border of the right card on 07 and 08.
Fix (pick one): in deck.css `section::before` change `height:84px` and offsets so the stem starts lower: `bottom:56px;height:84px` -> `bottom:44px;height:72px` with the stem `4px 58px` and the head ellipse `at 16px 60px`, so the stem top is at y 964; or keep the note and set `section{padding-bottom:152px}` so content ends by 928 (current slides at 944-964 would shrink about 20-36px). The first is smaller and touches nothing else.

## Other
- Cover h1 box (855 px column) is narrower than the h1 text in DejaVu; with Space Grotesk 112px "Reading old sheet music with a computer" still needs about 3-4 lines; check on the real font.
- Slide 11/10 etc. read fine; slide 04 image (the 176x132 bsb thumbnail) is centred while the other two images fill the card width: acceptable but looks unbalanced. Optional `object-fit:cover; width:458px; height:132px` for all three.
