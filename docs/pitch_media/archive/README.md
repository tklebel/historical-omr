# Archive pages read by our page reader

Source: ARCHE (Austrian Centre for Digital Humanities), collection 937837, Gustav Mahler Archive of the Internationale Gustav Mahler Gesellschaft. All pages are public. Pages fetched one by one through the ARCHE API, with a generic user agent, 2 s apart; 10 pages in total (second round: N_V_36_04 to 06 and N_IV_33_07 added).
Chain: homr 0.7.1 staff finder cuts the systems, model hero1.mix50.s0.avgB (average of start 0), beam 8 with bar-sum rerank, Tim's voice-block reset, Verovio for the score, ops/demo_play.py (TimGM6mb soundfont) for the audio. One run, one start. Code: ops/archive_media.py (engraving and counts); the commands are the ones of ops/page_reader.py (find, join) and ops/page_reader_beam.py (decode).
"Bars add up" = bars whose notes fill the bar by train/barsum.py, counted per decoded system (the true score is unknown, so this is only a plausibility check, not a score). Nobody has compared these outputs with the manuscripts note by note. I did not listen to the audio; the judgement below comes from the engraved score next to the scan.

| Page | What the archive says | Systems found | Notes | Bars add up | Judgement |
|---|---|---|---|---|---|
| N_V_36_02 | Mahler Symphony 5, 1st movement (Trauermarsch), handwritten arrangement for piano two hands by Enguerrand Friedrich Lühl, copy, 10 pages, p. 154 of his work list LWV 46, August 1996 | 6 | 531 | 33 of 48 | Best page. The opening trumpet triplets and the march figures are recognisable in the score; right hand and left hand follow the scan. Time signature wrong (4/4, scan 2/2). Likely sounds like the march with wrong bars here and there. |
| N_V_36_03 | same manuscript, next page | 6 | 639 | 23 of 43 | Plausible, more broken bars. |
| N_V_35_02 | Mahler Symphony 5, 4th movement (Adagietto), handwritten piano arrangement by Lühl, Paris 16-19 January 1996, copy, 5 pages, p. 131 | 6 | 429 | 8 of 29 | Weak: dense hand with many corrections; most bars do not add up. Notes come out, rhythm is unreliable. |
| N_V_35_03 | same manuscript, next page | 6 | 462 | 8 of 28 | Weak, as above. |
| N_V_36_04 | same Lühl manuscript, next page | 6 | 714 | 36 of 50 | Best bar-sum so far; plausible march continuation. |
| N_V_36_05 | same manuscript, next page | 4 | 533 | 14 of 29 | Half the bars add up. |
| N_V_36_06 | same manuscript, next page | 6 | 708 | 23 of 41 | Plausible with errors. |
| N_IV_33_07 | Mahler Symphony 4, 1st movement, ink manuscript arrangement for piano two hands by Anton Fleischer (1891-1945), Budapest; the volume holds Symphonies 4 to 6, 260 pages, dated 1923, 1926 and 1934 at the ends of the three parts. First music page of the Symphony 4 part. | 6 | 490 | 6 of 19 | Weak: dense score, few bars add up. Shown only as the contrast to the printed control. |
| N_X_33_04 | Mahler Symphony 10, 1st movement (Adagio), unsigned pencil manuscript of a piano arrangement, bars 1 to 111, probably by Erwin Ratz | 7 | 348 | 11 of 29 | Weak: faint pencil, sparse sketch-like page. Not for the stage. |
| N_V_34_01 | Control, not obscure: printed piano arrangement of the Adagietto ("Death in Venice", Portland Publications 1983, arranged by Matthew Oxford), a page of the same archive | 5 | 214 | 18 of 18 | Clean engraved page: every bar adds up. Shows what the chain does on a known print. Not unplayed music. |

Skipped: N_X_33_03 (first two systems have one staff; the engraving step produced no output), the other pages of the manuscripts (not run, time), the other Fleischer pages (N_I_32, N_VII_33, N_IX_31), the Sakurai piano version of Symphony 9 (N_IX_63) and the piano versions of Das Lied von der Erde (not run in time; the Fleischer and Sakurai ones are worth the next try). Voice-and-piano songs were not tried: our model reads two staves only.
"Never played in a long time": the Lühl and Ratz arrangements are unpublished manuscript copies kept in this archive. I did not check any recording catalogue, so I cannot say nobody played them. The archive gives the work, the arranger and the date as above; no performance history.

Licences (recorded, not a block today): the archive record of the Lühl pages says In Copyright (rightsstatements.org InC) with the Mahler Society as licensor; the pencil manuscript record says CC BY 4.0; the image files carry Public Domain Mark 1.0 in their own metadata. The 1983 print is under copyright; the control page is shown only as an evaluation example. Details per page: source.json.

e-laute.info: the project (lute in the German-speaking area 1450-1550) publishes German lute tablature editions (for example Judenkuenig 1523) with MEI/TEI encodings and audio on its E-LAUTE-ONB platform. Tablature is not read by our model, and I found no two-staff keyboard scores there. Not usable; I fetched nothing from it beyond its home and edition pages.
