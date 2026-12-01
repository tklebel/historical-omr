# Slides theme2 round 2: newcomer read (text only)

Read: 14 slides in deck.json order (visible text, img alt, notes). Compared with deck_v14_backup text by extraction diff.

## Text changes against v14 (outside the allowed list)
None found in the 14 slides beyond the allowed ones. Seen, all allowed: topline index "NN/14" on every slide; cover: new credits line, two img alts, cover notes extended (order now mentions cost and training pictures, plus picture credits and theme sentence); last slide: Bosse picture and caption, credits line, notes (licences, fonts). Not fully allowed, check: the last-slide Bosse caption "A. Bosse, engravers at work, 1643 (Musee Carnavalet, CC0)" is a new visible line (it is picture credit, so likely fine). The last slide has a new visible numbers line? No: "Numbers always carry n. One run is not a win." was already there.

## One idea per slide
Good: cover, task, bar, how, opp1, opp2, ours, cost, damage, results, start.
Heavy: data (three kinds, 4 counts each, test split into tuning/confirm/sealed; more than 10 seconds), formats (six formats plus the why-LMX paragraph), next (four ideas each with hint plus an open puzzle). Suggest trimming the data counts into notes.
Order oddity: the cover notes say "the task, the data, the number to beat" but the deck goes task, number to beat, data.

## Understandable in 10 seconds
- bar: the OMR-NED sentence is long; "symbols in both scores together" is hard.
- Unexplained on first sight: homr, SMT (explained only on slide 5), OLiMPiC (slide 4, never said what it is), GrandStaff, PDMX, leak check (explained in-line), "H100", "step", MusicXML, LMX (explained only on slide 6, used on slides 4/5), "tuning/confirm/sealed" (explained), kern, "copista".
- Claims without n or number: task slide "we did not check why so many" fine; opp1 "Trained on... part of PDMX" no number; opp2 Legato "needs a Meta model we cannot get in the EU" no source; damage slide "Real scans are still harder" no number; ours "most likely word" fine.
- results: "0.1737 (not clean...)" and "0.3520 (clean)" appear with n=1, "our claims, not audited": ok.

## Pictures: source and licence
| Picture | Source in deck | Licence | Verdict |
|---|---|---|---|
| Cover 1788 engraved page | Visible line and notes: Rigel, Ouverture d'Estelle, Paris 1788, BnF Gallica, page 3 of the scan, via Wikimedia Commons | PD (both visible and notes) | Partly complete. Missing: Wikimedia Commons file name / URL, Gallica ark id, why PD (age). Notes point to docs/slides_src/CREDITS_pd.md, which a viewer of the deck cannot open. Also the visible line says "Rigel" with no first name (Henri-Joseph Rigel); add. |
| Cover Bach autograph | BWV 614, 1720, Bach Digital | PD | Incomplete: holding library (Staatsbibliothek zu Berlin, shelfmark P 283) not named; Bach Digital is a database, not the holder; no file name/URL. The date 1720 should be checked: dating of the Orgelbuechlein manuscript is usually given as about 1713-1717 / Koethen years; if 1720 is the page's catalogue date, say "dated 1720 by ..." . Visible line abbreviates to "autograph of BWV 614". Also no title ("Das alte Jahr vergangen ist") on the visible line, only in notes. |
| Last slide Bosse 1643 | Visible caption and notes: Abraham Bosse, "Graveurs en taille douce...", 1643, Musee Carnavalet, CC0, via Wikimedia Commons | PD/CC0 | Complete enough (author, title, date, holder, licence, platform). Missing only file name/URL. The credits line says "Bosse 1643 (public domain or CC0)", the caption says CC0: pick one wording. |
| data slide "Old keyboard score page, a grey scan" | Credits line: BSB bsb00001229 (Public Domain Mark); visible "Bavarian State Library" | PDM | Linking picture to id is implicit only; say "picture: BSB bsb00001229" in the notes. |
| task slide 3-panel image, data slide training/test line images, damage image | Task notes: "derived from CC BY-SA data"; last slide: OLiMPiC CC BY-SA, OpenScore CC BY 4.0 | CC BY-SA / CC BY | Weak. No author names or titles (OLiMPiC authors, OpenScore Lieder), no statement that the deck pictures are then shared under CC BY-SA, no link. Damage picture's source line not stated at all (drawn from which score?). The task page o0097 is named but its source composition is not. |
Last slide credits line is short and points to "the notes"; fine for a viewer, but the notes themselves defer to README N8 and docs files that are not in the deck.

## Verdict
Text is stable against v14. Fix before showing: complete the three public-domain credits (file names/URLs, Gallica ark, Berlin shelfmark, date check), add OLiMPiC / OpenScore attribution and the share-alike statement, name LMX and OLiMPiC at first use, thin the data slide.
