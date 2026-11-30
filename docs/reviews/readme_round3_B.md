# README cold read, round 3, reader B (musicologist, little ML)

## 1. What I understood

- Task: a program reads a picture of printed music and writes a MusicXML file. Clear from line 9.
- Goal: beat "homr 0.7.1", an existing program, on one test: 1,396 single piano lines. "Goal ... the best published result on old scans" (line 19), but the test is not old: line 19 itself says "We have no true-score test of truly old prints yet".
- Best number: our best repeated result is 0.2344 (3 runs); the bar is 0.2016, lower is better. In musical terms: "0.20 is about 20 edits per 100 symbols", so roughly one wrong symbol in five. I cannot tell what a "symbol" is (a notehead? a stem? a clef?) or whether a wrong accidental weighs the same as a missing beam.
- Proven: nothing beats the bar. The README says so honestly (line 5). The 0.1737 and 0.1967 rows are not claims.
- What I could contribute: I could judge musically what the errors are (wrong pitch vs rhythm vs missing beam) and check the true scores. But the README gives me no task like that. The hackathon tasks (line 23) are all ML: staff finder, more data, other model type. I would go in not knowing where I fit. HACKATHON.md may say, but I was told to read only this file.

## 2. Terms I could not follow after the explanation

- "OMR-NED ... edits ... divided by the number of symbols": what is a symbol here, and are the edits on the LMX word line or on the MusicXML? Not said.
- "frozen scoring code", "fingerprint 47ede4e5" ("a short code that changes if the code changes"). I get the words but not why I should care.
- "Clean: no part of the model saw our test songs". Then "not clean" for 0.1737 means it saw test songs. That is a leak, and the row is still in the table. Explain in one sentence why it is shown.
- "Staff nets: two small networks in homr that find the staves". Fine, but then "our own staff finder" vs "released one" (line 23) are never explained; why does a staff finder change the score from 0.17 to 0.35?
- "Epoch 12 ... 12 of 35 passes", "random starts (runs that differ only in the random seed)", "10.9 million parameters", "8-layer decoder", "ConvNeXt", "transformer": jargon I skipped. "7B vision-language model" is explained in brackets but means nothing to me.
- "p = 0.025 or 0.10", "95% interval of the gain (resampling songs)": not followed.
- "tuning / confirm / sealed" parts: the idea (use one, then another once, then a final) is clear only after rereading line 37, 55, and rules.
- "leak check" (line 27): "Drop every line that matches a test answer". Understood roughly, but not why training lines would match test answers.
- "fixed settings: RECIPE", "recipes", "issue with section-5 fields": process words.
- "AGPL-3.0", "unix group cs2", "MUSICA", "free idle queue": infrastructure, I ignore.
- "camera" test sets (line 63): what is a "camera" page? A photo of a page? Never said.

## 3. Where a musician is misled or the music words are vague

- Line 11: "two staves, about four bars; a staff is the five lines the notes sit on". OK, but "one line of piano music" is ambiguous: a system, not a line. A musician says "system".
- Line 11: "write every note, rest, clef, key and beam". Not slurs, ties, dynamics, lyrics, ornaments, articulations, pedalling, text. The picture contains lyrics above the staves and slurs. Does the score ignore them? Unsaid. This matters a lot to anyone who edits scores.
- Line 29: LMX example `D4 voice:1 quarter`. The explanation "the note D4 as a quarter" is fine, but "key:fifths:-1" gloss "one flat" is good. However what about octave naming (is D4 the D above middle C?), tuplets, grace notes, chords, multiple voices? Not shown. A musician will ask whether polyphony in one staff is handled.
- "Old" is misleading throughout. The headline test (OLiMPiC scanned) is 19th/20th-century engraved printing from IMSLP (the picture I saw looks like a modern-ish engraved song). The title says "historical" and the intro says "old scans ... old printing styles" but nothing is pre-1800, no movable type, no manuscripts (except MusiCorpus handwritten, score 0.8679, "almost nothing is read right"). A historian would feel promised something not delivered.
- The Lieder page picture is a clean digital-looking engraving (Webern, 1900s, with title text). It is captioned "camera"; it looks like no camera. Quartets page is a full score with C clefs (alto, tenor) shown. Good to know the model must handle C clefs, but the README never says whether it does.
- Alt text of the first picture says "five flats". I count four flats in the treble clef. Check; a musician will notice.
- Line 13/15: "We have no true scores for pages like this" (the BSB page). The BSB page is the only genuinely old-looking thing, and we cannot score it. So the hackathon cannot measure anything on old music. That should be on the first screen.
- Line 29 "an 8-layer decoder": fine.
- 0.2016 vs 0.2049 vs 0.0900 vs 0.5240 across test sets: "Values differ by set because the pictures differ" is too glib. The quartets are 0.09, better than piano lines at 0.20, though quartet pages look harder to me. Why? Unsaid.

## 4. Pictures

Helped:
- olimpic_scanned_line.png: best picture in the README. Shows exactly the input. I could see lyrics, slurs, beams, accidentals; this raised my question about what is scored.
- bsb_pool_page.jpg: shows the real old target. Helped, mostly by showing the gap between it and the test line.
- olimpic_synthetic_line.png and grandstaff_line.png: they show "drawn clean" training data. Useful contrast with the scan, though the contrast with the scanned line is mainly lyrics fonts and clean background.

Not helped:
- lieder_page.jpg and quartets_page.jpg: small, no explanation of what the model must produce from them; they are test pages, but the headline test is lines. They add confusion about scope.
- No picture shows the damage step ("shifts, tilt, ink changes, paper texture"). One before/after pair would explain section 3 immediately.

## 5. What is missing

- The most important: a real example of model output next to the true score. Show the picture, the true LMX line, the predicted LMX line, with the errors marked, and what a 0.20 error looks like when engraved back into notation. Without it "0.2016" is just a number.
- What kinds of mistake dominate (pitch, rhythm, accidentals, beams)? A breakdown by symbol type.
- A plain statement of what is not transcribed (lyrics, slurs, dynamics, text).
- The meaning in practice: at 20 errors per 100 symbols, is the result usable for an editor? Faster than typing from scratch? One sentence.
- A one-line reason why an editor of scores should care about the hackathon, and a task for non-ML people (checking true scores, error review, collecting old prints with true editions).
- Intro slides link says "(link follows)": dead.
- Where do the true scores of OLiMPiC come from (engraved first, then scanned)? Who vouches for them?
- A glossary of 6 terms at the top rather than "Terms" in the middle of section 4.

## 6. Marks (1-5)

- First-screen clarity: 3. The Status paragraph packs five numbers and four terms ("homr", "main test", "bar", "not clean") before saying what the numbers mean. The first sentence of the task is clear; the status is not.
- Honesty: 5. Very candid: "one run does not count", "no model of ours has shown it beats that", "not audited", the not-clean row, the unexplained 0.3520 result. One drawback: this level of hedging buries the point for a newcomer.
- Plain language: 3. Sentences are short, but the numbers, p-values, fingerprints, "n", "audit", "bar" and process vocabulary make it dense. Music words are sparse and sometimes vague.
- Usefulness for a non-ML expert: 2. I understand the task and the status. I cannot see what to do, nor what the output looks like musically, nor what is excluded from scoring.
