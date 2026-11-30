# Intro deck, themed render with real fonts (run8)

Files: preview /tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/deck_preview/p8/ (index.html, s01_cover.png .. s14_start.png), data in tools/measure8.json, coll8.json, fonts8.json, chains8.json, imgs8.json. Source deck files not edited. Chrome headless 1920x1080, animations off.

## Fonts (VERIFIED in browser, document.fonts)
Loaded: Cormorant Garamond 700, Spectral 400, 400 italic, 600, IM Fell English SC 400. document.fonts.check false only for Cormorant 600, which no element uses (the deck uses Cormorant 700 only). Spectral 700 is requested (b, strong) but only 400/600 are shipped: the browser picks 600, no faux bold. OK.

## Per slide: maxBottom (limit 984), out of bounds, staff/note collisions, text under 24px
| slide | maxBottom | past y=984 / x=1792 | staff (y986-1042) | note (x1688-1720, y964-1036) | text < 24px |
|---|---|---|---|---|---|
| 01 cover | 962 | cover img right edge x=1794 (+2px, rotation) | no | no | none |
| 02 task | 968 | no | no | no | none |
| 03 bar | 756 | no | no | no | none |
| 04 data | 943 | no | no | no | none |
| 05 how | 826 | no | no | no | none |
| 06 formats | 878 | no | no | no | none |
| 07 opp1 | 948 | no | no | no | none |
| 08 opp2 | 890 | no | no | no | none |
| 09 ours | 923 | no | no | no | none |
| 10 cost | 1017 | YES, last paragraph "Other models" ends y=1017 (text 971-1020) | YES, 2nd line "for only 2,000 steps." sits on the staff lines | YES, first line runs to x=1763 over the note stem (y928-977 touches) | none |
| 11 damage | 905 | no | no | no | none |
| 12 results | 896 | no | no | no | none |
| 13 next | 887 | no | no | no | none |
| 14 start | 1014 | YES, credits paragraph ends y=1014 | YES, 2nd line y980-1016 on the staff | YES, line 1 reaches x=1773, y947-983, glyph "Wikimedia" collides with note stem | none |

Other measured flags: SCROLLH/SCROLLW hits of 1 to 17 px are line-box rounding (e.g. h2 93>90), nothing is clipped visually. Only real one: cover h1 385>372 and row 1666>1664 (no visible clipping in the screenshot). Chains: all arrow chains have 2 "rows" because arrows are in the same flex line as boxes (heights equal); every chain ends inside its parent (lastRight <= parentRight). Images: all natural size >= shown size (no upscaling): cover A 795x1030 shown 420x534, cover B 1000x798 shown 509x415, start 1180x961 shown 562x458.

## Pictures
- Cover: both pictures inside the slide (left x~1135, right x=1794, top y~195, bottom y~937, all above 984). They overlap each other (Bach over the lower-left of the Rigel page), as designed, and do not touch any text (text column ends x~1085). Only issue: right edge 1794 is 2px past the 1792 margin.
- Start: Bosse picture x1204-1766, y316-774, inside, covers no text; caption below, no collision.

## Things that look wrong
1. Slide 10 and 14 overflow into the staff foot (above). Worst two.
2. Old-style (lowercase) digits in Cormorant: "H1oo" (title of slide 10 reads "Hioo"), "0.2016", "0.2841", "10.9", "01/14" in eyebrows. Numbers read as letters ("H1oo", "o.2o16"). Cormorant defaults to old-style figures.
3. Slide 1: the small line "github.com/ruggsea/historical-omr" breaks at the hyphen: "historical-" / "omr". Ugly orphan.
4. Slide 4 middle column: the grey scan thumbnail (176x132) is much smaller than the two line pictures (458x132) and looks lost; boxes there fine.
5. Slide 14: the long text step 2 (monospace-teal) wraps to a second line; OK but "Numbers always carry n" and credits have a large gap above the footer.

## Exact CSS fixes (not applied)
- Lining figures (fixes #2): add to deck.css
  `h1,h2,h3,.big,.mid,.idx,.eyebrow,.num{font-variant-numeric:lining-nums;font-feature-settings:"lnum" 1}`
  Check the woff2 subset has the lnum feature (Google subset normally does); if not, set the numbers in Spectral.
- Slide 10 (cost): needs 36+ px back. Reduce table rows from 70 to 62px: in the table rule use `td,th{padding-top:..;padding-bottom:..}` 8px less per row (6 rows x 8 = 48px saved), or set the intro `p.small` to one line (drop "Time-limit stops and re-runs are not included." to the table caption, saves 37px). After this the final paragraph ends about y=970; also cut the last sentence so each paragraph is one line (first line now ends x=1763, crossing the note column) by setting `max-width:1500px` on the two bottom paragraphs.
- Slide 14 (start): shorten the credits to one line of at most 1500px (e.g. "Pictures: BSB bsb00001229; Rigel 1788; Bach 1720; Bosse 1643 (public domain or CC0, Wikimedia Commons); OLiMPiC CC BY-SA; OpenScore CC BY 4.0.") and set the paragraph `max-width:1500px;margin-top:0`; reduce the gap above the "Numbers always carry n" line (it sits at y~917 while the left list ends at y~740) with `margin-top:-40px` on that line. Target bottom <= 960.
- Cover (+2px): on the right picture container add `margin-right:6px`, or lower the second image rotation from 2.5deg to 2deg and `left:140px`.
- Cover link wrap: `white-space:nowrap` on the span holding "github.com/ruggsea/historical-omr", or put it on its own line (the text break after "(OMR) ·").
