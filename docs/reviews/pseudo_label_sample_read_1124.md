# Coarse read of the 100-line pseudo-label sample (2026-11-24)

Date (date -u): Tue Nov 24 10:00:09 AM UTC 2026. Material: data/tmp-pl-sample/sample/ (index.tsv, 100 png, 100 LMX files), from docs/reviews/pseudo_label_measure_1124.md. Done by a Claude model (Sonnet), looking at each image and comparing with numbers read from its LMX text (staff count, clefs, key, time, note tokens, bar count). Not a person.

## Result
- wrong: 88 of 100
- plausible: 9 of 100
- cannot judge: 3 of 100

Why the 88 are wrong (one main reason per line, first check that fails):
- 54 lines: the image has a different number of staves than the transcription. The transcription always has 2 staves (piano grand staff, 100 of 100). The image shows 1 staff in most of these cases (single-staff parts: violin, voice, bass, manuscript), or 3 to 12 staves (voice + piano, scores).
- 16 lines: staves match (2 vs 2) but key signature or clef is different (for example 3 sharps in the image, key 0 in the transcription; two treble staves in the image, G plus F clef in the transcription).
- 18 lines: the image is not one system of modern printed music: 6 not music at all (text page, dress engraving, book cover, black strip, blank page), 9 sliver, page fragment, whole page or several systems, 3 chant or mensural notation.
Counted over all 100: 72 images have a staff count different from 2; 18 fail check 1.

The 9 plausible lines (all checks I could make agree): 1, 4, 11, 23, 29, 39, 48, 59, 94. All 9 are printed piano or hymn systems with 2 staves. In every one of them the transcription had its two staves right by luck of the header (every output starts with a piano header whatever the image holds), so this share is about how many lines are really 2-staff systems, not about reading skill.

## Limits (exact)
- A coarse read by a model, not a person. It looked at each image once at the size the Read tool shows it (width 1024), and compared it with counts taken from the transcription text.
- No note-by-note comparison. Pitches, rhythms, accidentals, ties, slurs, voices were not checked. Check 5 (note count within 25%) was made only when checks 1 to 3 had passed; for the other lines it is marked "?" (not made), not "Y".
- The label "plausible" is not "correct". The 9 plausible lines may still have wrong notes. 88 "wrong" lines are wrong by a clear failure of check 1, 2 or 3 and are a reliable lower bound on the error. The true error is between 88 and 97 of 100 (88 wrong plus up to 9 plausible and 3 unreadable lines that may also be wrong).
- Key signatures read from the image at small size can be off by one accidental; 16 key/clef failures with a 1-accidental difference could be misreads. Even if all 16 were dropped, wrong would stay at 72 of 100.
- Check 4 (time signature) is "-" when the image shows none or the transcription has none; it was not used to decide a verdict unless the image shows a sign that the transcription lacks (marked N).
- One look by one model; no second reader, no inter-rater number.

## Table (columns: Y agree, N clear fail, ? not checked or unreadable, - nothing to compare)
| # | id | 1 one system | 2 staves | 3 clef/key | 4 time | 5 notes | verdict | what I saw |
|---|---|---|---|---|---|---|---|---|
| 1 | 18fc0effe6575ff3_1 | Y | Y | Y | - | Y | plausible | piano, 5 flats, 9 bars, both match |
| 2 | 47398d936c1f5703_6 | Y | Y | N | - | ? | wrong | two treble staves, 1 sharp; transcription F clef, no key |
| 3 | 0c2219e8a11e2596_7 | N | N | N | - | N | wrong | 41 px sliver of one staff |
| 4 | 504d0cad08605055_0 | Y | Y | Y | Y | Y | plausible | piano, 4/4, 2 bars, both match |
| 5 | 907c6b1b16d3b0b5_2 | Y | N | N | - | ? | wrong | 1 staff, 3 sharps; transcription 2 staves, key 0 |
| 6 | 5e35191e7c8ea4fe_12 | Y | N | N | - | ? | wrong | 1 bass staff, 2 sharps |
| 7 | aa7894b9c6de869e_2 | Y | Y | N | - | ? | wrong | two treble staves, 1 flat; transcription G+F, key 0 |
| 8 | bb15ad7d969319b6_6 | Y | N | N | - | ? | wrong | 1 staff (strip), 4/4 not stated |
| 9 | 5e35191e7c8ea4fe_5 | Y | N | N | - | ? | wrong | 1 staff, 2 sharps |
| 10 | c98c2d325917dcb1_1 | Y | N | N | Y | ? | wrong | 1 staff, 3 sharps, 2/4; transcription 2 staves, key 0, no time |
| 11 | 3a1c355a30d6c618_2 | Y | Y | Y | - | Y | plausible | piano, 2 flats, 7 bars |
| 12 | b2de0f5826c4f4d7_3 | Y | N | ? | - | ? | wrong | about 4 staves (alto + piano), transcription 2 |
| 13 | 8387ee189dd8f0c9_8 | Y | N | N | - | ? | wrong | 1 bass staff, 2 flats |
| 14 | e687d4eec165ec68_1 | Y | Y | ? | - | ? | cannot judge | blurred, top staff cut off; key and note count unreadable |
| 15 | b2de0f5826c4f4d7_4 | Y | N | ? | - | ? | wrong | about 6 staves, transcription 2 |
| 16 | 74dc79795b073ca9_0 | Y | N | N | - | ? | wrong | 1 staff (guitar), 4 sharps |
| 17 | 0b7ae69d8259a0a9_1 | Y | Y | N | N | N | wrong | piano, flats in key; transcription key 0; about 30 notes vs 53 |
| 18 | 23f01095831bea83_0 | N | N | N | - | N | wrong | black decoration strip, no music |
| 19 | 248e29192b344e40_2 | Y | Y | N | - | ? | wrong | piano, 3 flats, transcription key 0 |
| 20 | c9ac63e06b10a689_1 | Y | Y | ? | - | ? | cannot judge | piano, top cut, key unreadable, count unclear |
| 21 | 3852baf18faa93e8_2 | N | N | N | - | N | wrong | chant notation (square notes, 4-5 lines), 2 short systems |
| 22 | 72f2344450a898df_2 | Y | N | N | - | ? | wrong | voice, voice, piano (4 staves), transcription 2 |
| 23 | 4d110163154bac06_0 | Y | Y | Y | Y | Y | plausible | hymn, 4 flats, 3/4, 2 staves |
| 24 | bb15ad7d969319b6_5 | Y | N | N | - | ? | wrong | 1 staff, manuscript |
| 25 | 62c3c0f1049fc9ad_7 | Y | N | N | - | ? | wrong | 1 staff, manuscript |
| 26 | 19208807dcd4ba7e_6 | Y | N | N | - | ? | wrong | 1 treble staff, 1 flat |
| 27 | 822f02e5411dd72d_5 | Y | N | N | - | ? | wrong | 1 bass staff, 3 sharps (manuscript) |
| 28 | 217c4b4fadd68726_1 | N | N | N | - | N | wrong | fragment of a many-staff manuscript score page |
| 29 | c98c2d325917dcb1_5 | Y | Y | Y | - | Y | plausible | two treble staves, 3 sharps, 4 bars |
| 30 | 0c2219e8a11e2596_2 | N | N | N | - | N | wrong | 42 px sliver of one staff |
| 31 | 5e35191e7c8ea4fe_10 | Y | Y | N | Y | ? | wrong | 2 staves, 6/8 ok, but 2 sharps vs key 0 |
| 32 | c4204b93082fc25d_5 | Y | N | N | - | ? | wrong | 1 staff, manuscript |
| 33 | 1fe48101673a0894_6 | N | N | N | - | N | wrong | engraving of a dress, no music |
| 34 | 54944beb48eb2684_6 | Y | N | N | - | ? | wrong | 1 staff, 1 flat |
| 35 | b36a604cc952ce67_4 | Y | Y | N | - | ? | wrong | piano, 1 sharp, common time; transcription key 0 |
| 36 | e687d4eec165ec68_0 | Y | N | N | - | ? | wrong | voice (bass clef) with piano cut; layout differs |
| 37 | 613100f88f9fd288_0 | N | N | N | - | N | wrong | page of Latin text |
| 38 | 28a13137d42209af_5 | Y | Y | ? | - | ? | cannot judge | piano, top cropped; about 7 bars vs 4 in transcription, but too cut to judge |
| 39 | 4d110163154bac06_3 | Y | Y | Y | - | Y | plausible | hymn, 1 sharp, 2 staves |
| 40 | 822f02e5411dd72d_6 | Y | N | N | - | ? | wrong | 1 staff, manuscript, 3 sharps |
| 41 | bb15ad7d969319b6_7 | Y | N | N | - | ? | wrong | 1 bass staff |
| 42 | 3fd25dcbc07c269e_0 | Y | N | Y | Y | ? | wrong | 4 staves (oboe, voice, piano, bass), transcription 2 |
| 43 | 4dd75db8f0462e62_1 | Y | Y | N | - | ? | wrong | piano, 4 sharps; transcription key 0 |
| 44 | 128a2c64559253c9_0 | Y | N | Y | - | ? | wrong | 3 staves (treble, bass, bass), 3 flats ok |
| 45 | b36a604cc952ce67_6 | Y | Y | N | - | ? | wrong | piano, 1 sharp; transcription key 0 |
| 46 | 8155c8f0fb095a34_0 | Y | Y | N | N | ? | wrong | piano, 2 sharps and 6/8; transcription key -1, no time |
| 47 | d3bb93058c5b3755_1 | Y | N | N | - | ? | wrong | 1 staff strip |
| 48 | 504d0cad08605055_1 | Y | Y | Y | - | Y | plausible | piano, same piece as line 4, 2 bars |
| 49 | 8387ee189dd8f0c9_1 | Y | N | N | - | ? | wrong | 1 staff, 2 flats |
| 50 | d39a7dc70800387d_1 | N | N | N | - | N | wrong | blank manuscript page |
| 51 | aa7894b9c6de869e_1 | Y | N | ? | - | ? | wrong | 5 staves, transcription 2 |
| 52 | f24d3b5f63898511_3 | Y | N | N | - | ? | wrong | 3 staves, manuscript, figured bass |
| 53 | c99f410d83708d11_10 | Y | N | N | - | ? | wrong | 1 staff, 3 flats |
| 54 | ede78e2c932604be_1 | N | N | N | - | N | wrong | manuscript fragment with text, not a full system |
| 55 | c98c2d325917dcb1_2 | Y | Y | N | - | ? | wrong | 2 treble staves, 3 sharps; transcription key 0, F clef |
| 56 | 63e92989fdf2c560_8 | Y | N | N | - | ? | wrong | 1 bass staff with fingering |
| 57 | 18a12d1c9570db7c_0 | N | N | N | - | ? | wrong | 1 staff in a page margin with title text |
| 58 | 8c6c7751c4da9a9c_1 | Y | N | N | - | ? | wrong | 1 treble staff |
| 59 | eb1810fadc9a935a_1 | Y | Y | Y | - | Y | plausible | two treble staves, no key, 4 bars, about 40 notes |
| 60 | 101bad5745b47646_0 | Y | Y | N | N | ? | wrong | hymn, 3 sharps, 3/4; transcription key 5/6 and an F clef |
| 61 | 6a395b177aa30c13_11 | Y | N | N | - | ? | wrong | 1 staff, manuscript |
| 62 | 9a1c118dcf0b75e0_1 | Y | N | ? | - | ? | wrong | 4 staves, transcription 2 |
| 63 | c99f410d83708d11_2 | Y | N | N | - | ? | wrong | 1 staff, 3 flats |
| 64 | 2178bdad94db1fb6_4 | N | N | N | - | N | wrong | manuscript, many-line staves, not a normal system |
| 65 | af707d2b081a5719_2 | Y | N | N | - | ? | wrong | 1 staff, 2 flats |
| 66 | 6a6a5c0d4d34b0f7_2 | Y | N | N | - | ? | wrong | 3 staves (voice + piano), cut off |
| 67 | 8b507e295c23ea2a_5 | Y | N | N | - | ? | wrong | 1 staff, 1 sharp |
| 68 | 1c849be7bf935f8c_0 | N | N | N | - | N | wrong | whole page of 11 systems |
| 69 | 54944beb48eb2684_5 | Y | N | N | - | ? | wrong | 1 staff, 1 flat |
| 70 | 3852baf18faa93e8_1 | N | N | N | - | N | wrong | chant notation |
| 71 | 93ae98faf41af676_0 | N | N | N | - | N | wrong | full score, about 12 staves |
| 72 | 83035793ae1e398a_0 | Y | N | Y | - | ? | wrong | 3 staves, 3 sharps ok |
| 73 | e687d4eec165ec68_2 | Y | N | N | - | ? | wrong | 3 staves (voice + piano) |
| 74 | 2a1183fc052791ef_0 | Y | Y | N | - | N | wrong | 2 staves, 3 flats ok; transcription has an extra F clef, 9 bars vs 4 |
| 75 | 8b507e295c23ea2a_4 | Y | N | N | - | ? | wrong | 1 staff, 1 sharp |
| 76 | 56f453dee9656ea4_2 | Y | N | N | - | ? | wrong | 1 staff, 4 chords per bar |
| 77 | f24d3b5f63898511_2 | Y | N | N | - | ? | wrong | 1 staff, manuscript |
| 78 | 8155c8f0fb095a34_1 | Y | Y | N | - | ? | wrong | piano, 2 sharps; transcription key 3 |
| 79 | c4204b93082fc25d_6 | Y | N | N | - | ? | wrong | 1 staff, manuscript |
| 80 | 63e92989fdf2c560_3 | Y | N | N | - | ? | wrong | 1 bass staff |
| 81 | 54944beb48eb2684_0 | Y | N | N | - | ? | wrong | 1 staff, 2 flats, cover text above |
| 82 | 0b7ae69d8259a0a9_4 | Y | N | Y | Y | ? | wrong | 3 staves (voice + piano), 1 flat ok |
| 83 | af707d2b081a5719_0 | Y | N | N | - | ? | wrong | 1 staff, 3 flats |
| 84 | 3cc735816b85a9d7_1 | Y | N | N | - | ? | wrong | 3 or more staves, 3 sharps vs key 0 |
| 85 | 822f02e5411dd72d_0 | N | N | N | - | N | wrong | sliver at the page top edge |
| 86 | 62c3c0f1049fc9ad_4 | Y | N | N | - | ? | wrong | 1 staff, alto-type clef, manuscript |
| 87 | 6e0c6954672f4553_5 | Y | N | N | - | ? | wrong | 1 staff, 2 sections |
| 88 | 101bad5745b47646_4 | Y | Y | N | - | ? | wrong | two treble staves, 4 sharps; transcription key 3, F clef |
| 89 | dd508150e2fef021_5 | Y | N | N | - | ? | wrong | 1 staff, 1 flat |
| 90 | 8f4ea308a5235acb_0 | N | N | N | - | N | wrong | book cover photo |
| 91 | af128bf7cc532ccb_1 | Y | N | N | - | ? | wrong | 1 bass staff (lower piano staff cut off) |
| 92 | f24d3b5f63898511_1 | Y | N | N | - | ? | wrong | 6 staves, manuscript |
| 93 | 62c3c0f1049fc9ad_6 | Y | N | N | - | ? | wrong | 1 staff, 3/4, manuscript |
| 94 | 4d110163154bac06_1 | Y | Y | Y | - | Y | plausible | hymn, 4 flats, 2 staves |
| 95 | c98c2d325917dcb1_0 | Y | Y | N | N | ? | wrong | 2 staves, 3 sharps, 2/4; transcription key 0 |
| 96 | e687d4eec165ec68_8 | Y | Y | N | - | ? | wrong | bass staff above treble (voice + piano cut); 2 sharps vs key 0 |
| 97 | 6e0c6954672f4553_1 | N | N | N | - | N | wrong | two separate 1-staff systems (variations) |
| 98 | 6d35edc73b33aec4_0 | N | N | N | - | N | wrong | page of handwritten text |
| 99 | 9505c585704d20ed_1 | Y | N | N | - | ? | wrong | 1 treble staff, 1 sharp, 3/4 |
| 100 | bb15ad7d969319b6_3 | Y | N | N | - | ? | wrong | 1 staff, alto clef, manuscript |
