# Slides restyle round 2: newcomer read (text only, visible text + notes)

## Text diff against deck_v14_backup (audited wording)
Compared visible text and notes, tags stripped. Allowed differences only, apart from the items marked "check":
- All 14 slides: new topline index "NN/14" (allowed).
- cover: new picture alt text, caption "Bavarian State Library, item bsb00001229, page 8. Public Domain Mark." and a longer note (picture source, "page index 8", CSS ornament, "credits on last slide"). Cover layout change makes the picture allowed; the caption and note sentences are new wording, check that "page 8" (slide) and "page index 8" (notes) are the same thing.
- start: new credits line "Pictures: ..." and a longer note (credits, CSS, fonts). Allowed (credits line). The old note sentence is kept at the end.
- No other text difference on the other 12 slides (diff empty after the index line). Numbers unchanged.

## Per slide (1 idea / 10-second read / picture source+licence / missing numbers or unexplained terms)
1 cover: one idea. Clear. Picture source and licence stated (caption + notes). "homr" is named as a program, fine. OK.
2 task: one idea (picture in, score out), but the text beside the 3-panel figure is long; 10 seconds gets "input, truth, model output", not the 36-edit story. "edits" is used before OMR-NED is defined (slide 3). Picture licence only in notes ("derived from CC BY-SA data") and credits ("OLiMPiC lines CC BY-SA"); the model-output panel and engraving (Verovio) are not named in the notes. 0.17 = 36/208 checks out.
3 bar: one idea. Clear. Unexplained on slide: "0.1816" (it is 0.2016 minus 0.020; the margin and the 95% interval are only in notes), "random starts" (notes only). No pictures.
4 data: one idea (three kinds) but dense: about 10 numbers and unexplained names on the slide: OLiMPiC, GrandStaff, "leak check", why we use 8,000 of 14,390. Stranger needs more than 10 seconds. Three pictures: the old-scan picture is not tied to a named page here, the drawn line and test line have no source in the notes; only the credits line covers them (BSB, OLiMPiC CC BY-SA, Verovio ours). The paper texture patches come from BSB scans: licence is in credits only by implication. Sealed sets listed in notes with sources "README N8", licences not given in the notes.
5 how: one idea, clear, no numbers needed. "MusicXML" and "SMT" appear before explained (SMT is expanded here; MusicXML is explained on slide 6). Zeus, Transcoda, Legato are named before slide 8 explains them. OK.
6 formats: two ideas (the six formats, and why LMX); the "Why LMX" line is dense. Visible claims "LMX-ending formats tie at 256,000 steps; kern alone is worse" show no run count on the slide (3 runs each only in notes). "Used by: everyone" is vague. LMX example is in notes only (could be visible).
7 opp1: one idea. "Symbol net / Relation nets", "PDMX", "GrandStaff" unexplained. Every score shows "1 run, not audited". Note flags that copista's "87K" pages vs visible "28,000 PDMX scores" and source not stated: visible text uses 28,000, which is a mismatch a stranger could not resolve. Licences in notes (AGPL, Apache). No pictures.
8 opp2: one idea. "systems" (a line of music) and "Llama 3.2" not explained; "kern" and "ABC" refer back to slide 6. Scores have n. Notes mention SMT++ which is not on any slide. Licences in notes (CC BY-SA, CC BY 4.0).
9 ours: more than one idea (architecture, training, damage, decoding, 7B comparison); too much for 10 seconds. Unexplained: ConvNeXt, encoder/decoder, "184 kinds", "steps". The 7B figure 0.2436 has "(mean of 3)". Design credit to the SMT paper has no citation or licence. Inconsistency worth a look: data slide says the test set was never trained on; the notes here say 122 of the 8,000 OLiMPiC training lines match a test answer (a known limit). The data slide should say so too.
10 cost: one idea. Table is clear. Arithmetic checks (6.1/256 = 0.024, 8.4x3 = 25, 25/3 = 8.4). "Not audited" stated. "Slurm", "manifests" only in notes. OK.
11 damage: one idea. Clear. Picture is ours (Verovio drawing plus our damage); the source score of the drawn line and the licence of the paper texture (BSB patches) are not stated in notes or credits. "Real scans are still harder" has no number.
12 results: one idea. Bar chart plus a long final line. "Retrained homr: 0.1737 (not clean...) and 0.3520 (clean)" is unexplained for a stranger ("clean", "staff finder" explained only on slide 13). Single runs vs means are marked. Notes say two more starts of the 0.1967 recipe were still running: the number may be stale.
13 next: four ideas by design; each has a hint with n. "Open puzzle: homr with our clean staff finder" is unexplained. "step-by-step route" refers back to slide 5.
14 start: one idea (how to start). "Ruggero" is not introduced for a newcomer; "n" shorthand. Credits line: BSB PD, OLiMPiC CC BY-SA, OpenScore CC BY 4.0, Verovio drawings ours. Missing from the credits: the licence/source of the scores behind the Verovio drawings, the Verovio licence itself, paper-texture patches (BSB, PD), 7B model/other logos (none shown). OpenScore is credited but no picture from it is on a slide.

## Short list of things to fix (none changes audited numbers)
1. Slide 9 vs slide 4: the 122-line overlap is only in the notes of 9.
2. Slide 7: 28,000 vs "87K" copista data.
3. Slides 4, 7, 12, 13: explain OLiMPiC, GrandStaff, PDMX, "clean staff finder" in a few words.
4. Credits: add the source of the drawn-score pictures and of the paper texture.
5. Slides 4 and 9 are too dense for a 10-second read.
