# Stage 2 render-set input audit (T65), written 2026-11-28. Status: one reader (a Sonnet helper), sample read, not a proof.

What: picture against label for data/datasets/rendered-128k-lmx/train.jsonl (156,290 lines: 77,284 MuseScore, 79,006 Verovio). Earlier audit of the same sets: docs/reviews/input_audit_rendered_1124.md (30 lines, 29 match, 15 per renderer mixed with the 32k set); this one does not repeat those lines, uses a new seed, forces 20 per renderer and adds the longest line of each renderer.

## 1. Draw (seed and code)
Seed 20261128. Per renderer the pool is sorted by id, then `random.Random(20261128).sample(pool, 20)`; the longest line is `max(pool, key=lambda r: (len(r["lmx"].split()), r["id"]))`.
```python
import json, random
rows = [json.loads(l) for l in open("data/datasets/rendered-128k-lmx/train.jsonl")]
for rend in ("musescore", "verovio"):
    pool = sorted((r for r in rows if r["id"].startswith(rend + "/")), key=lambda r: r["id"])
    pick = random.Random(20261128).sample(pool, 20)
    longest = max(pool, key=lambda r: (len(r["lmx"].split()), r["id"]))
```
Which label the model gets: train/train_smt.py row_tokens(): target `kern` = bekern tokens of `ekern`, `lmx` = `lmx.split()`, `both` = kern tokens + `<sep>` + LMX tokens. A recipe source named `<source>-lmx` is the LMX set, so I compared against the `lmx` field (vocab train/vocab_lmx.json, 184 entries) and used the ekern field as a cross-check (it keeps repeats, octave clefs, bar lines). The longest line is by LMX token count; by kern token count the longest are other lines (musescore .../QmYdUvMjjxvbTzj25wKSuQU5qnCs874eWuoFazQRjKv9Nn/s0, 1,142 kern tokens; verovio .../QmUpEMUkbPkgnUYhBXRCC3AWf4pMXYwN8vQewWUsJRYHxq/s52, 1,186), which I did not read.

## 2. How the pictures were read
Each PNG opened with the Read tool. MuseScore pictures are about 3,000 px wide, so I read the left 1,900 px at 0.7 scale; Verovio pictures (about 1,000-1,600 px wide) at full size, up to 1,600 px; the longest MuseScore line (sample 21) was read whole at 0.72 scale, and sample 19 (the 4-sharp chord line, musescore .../s29) was read again zoomed at full size. Compared: clef, key, meter, number of staves, durations and pitches of the first two measures, text in the picture against the label. Pitches inside dense chords and fast 32nd runs were read at lower precision; those samples say so. The label words are LMX tokens as the model gets them.
Octave clefs and 8va lines: the ekern keeps G^2 / Gv2, the LMX label has `clef:G2` and sounding pitches; I counted such a line as MATCH when the pitches fit the sounding octave, and list those lines in section 4.

## 3. Sample table (one block per line)
### sample 01 musescore/QmbqCQ1XxJemC8MFApPB2XQqiadJXayrGfUbwxp8sq72qZ/s20
- draw: random musescore; image 2967 px wide; LMX tokens 221; ekern spines 2
- verdict: MATCH. treble+bass, 1 sharp, no meter; m1 voice 1 D6 B5 G5 C6 A5 D5 (8th+16ths) and bass staccato chords with 8th rests agree; m2 not read note by note. Printed '81' and 'mf' not in label.

### sample 02 musescore/QmRiwjUoMD7m24QScNYRJD2W61XChxfPH6y6kCsswKvAUo/s0
- draw: random musescore; image 2855 px wide; LMX tokens 278; ekern spines 2
- verdict: MATCH. 4 flats, 4/4, G2/F4; m1 rests then C4+E4 quarter, bass A2/A3 quarter agree; m2 eighth chords C4/A4 over A2/E3 agree. Tempo mark in picture only. Later meter changes (3/4, 1/4) not in first two measures.

### sample 03 musescore/QmR9cwDhSw5RmicGmWVgsL3Wg7wxoJ3rD1eWTNsyt4fKeK/s2
- draw: random musescore; image 2977 px wide; LMX tokens 238; ekern spines 2
- verdict: MATCH. 2 flats, no meter, 2 voices on top staff (D5. C5 D5 A5 over G4 A4 halves), bass eighths+quarters agree in m1; m2 G5/F5 halves over B4/F4 B4 E4 agree.

### sample 04 musescore/QmNkn8v4JJxSgC1E9mKixTfzq7CPLXzjMHBUduz9XXHZPU/s0
- draw: random musescore; image 2769 px wide; LMX tokens 127; ekern spines 1
- verdict: MATCH. 2 sharps, 4/4, treble; pickup A4 eighth, then A4 D5 D5 F5 8ths, D5 quarter, B4 8th, C5 D5 16ths agree. 'vb' and tempo mark in picture only.

### sample 05 musescore/QmZkYcxWVUNYJwN4ZFKGGEeV4oSz5awvQWd14LKWDjYqWx/s3
- draw: random musescore; image 2977 px wide; LMX tokens 167; ekern spines 2
- verdict: MATCH. two treble staves; top has an 8 above the clef. Label says clef:G2 on both; its pitches (F5 sharp, G5, D6, B5 tied) are one octave above the written notes, so the label is sounding pitch and the 8 is not a token. Duration, ties, 32nds agree. See octave-clef note.

### sample 06 musescore/QmZegoGNZf5STEHRMJne12n4hkoNgZzEGfYjMRh5Jd9ecE/s7
- draw: random musescore; image 3060 px wide; LMX tokens 317; ekern spines 2
- verdict: MATCH. 4 flats, G2/F4, dotted-8th chords with naturals, ties, low bass F1/F2; counts, dots, ties and accidentals agree; individual inner chord pitches read at low precision (dense).

### sample 07 musescore/QmYo3tiWme4VAVirwgWmjgCq7ttPr6Xgv64H4EsGj4tdeS/s0
- draw: random musescore; image 2769 px wide; LMX tokens 102; ekern spines 1
- verdict: MATCH. 1 sharp, 9/8, treble; m1 G4 E4 E4 E4q E5 B4 G4 E4 and m2 G4 E4 E4 E4q D5 A4 F4 D4 agree. 'Allegretto' and tempo in picture only.

### sample 08 musescore/QmeMriFaG6bLpHgWtt2h8rtATFNtX14ooosPa33GWJTUcy/s14
- draw: random musescore; image 2977 px wide; LMX tokens 196; ekern spines 2
- verdict: MATCH. 4 sharps, two treble staves; m1 rest bar over G4 C5 E5 G5 E5 C5 agrees. m2 top staff sits under a dashed 8va line: label G5 B5# D6 G6 D6 B5 is the sounding octave, written notes are one octave lower. Octave-shift note.

### sample 09 musescore/QmQ68WKxdVumaXz6HcGqaMm9LFraokot4pV5uMPeVWkrwp/s2
- draw: random musescore; image 2894 px wide; LMX tokens 145; ekern spines 1
- verdict: MATCH. no key, no meter, treble; m1 E4. G4 C5. G4 E4 G4 C5 G4 and m2 (E4 16, G4., C5, B4 C5 D5 16ths, D4., D4, G4 F4) agree.

### sample 10 musescore/QmV9MQTVPnmReKhERqs8bcky7Zc3T8xVqfizW1Ee7qRNhp/s13
- draw: random musescore; image 2977 px wide; LMX tokens 117; ekern spines 1
- verdict: MATCH. 1 sharp, treble; m1 eight E4 eighths, m2 eight G4 eighths agree.

### sample 11 musescore/QmYmz5JVzfC72HDuFHhjrXEuTcU2czpz5JHD1W74pLwtjE/s16
- draw: random musescore; image 2977 px wide; LMX tokens 168; ekern spines 2
- verdict: MATCH. grand staff with the bass clef on the TOP staff and treble below (reversed); label has clef:F4 staff:1, clef:G2 staff:2, so order follows the picture. m1 whole rests, m2 chords over C2/C3 G1/G2 agree (low notes counted by ledger lines).

### sample 12 musescore/QmRA5zgHtGjmSti5am33WKW3bvRwbCa3tv5Tv92UUKvCGg/s3
- draw: random musescore; image 3060 px wide; LMX tokens 243; ekern spines 2
- verdict: MATCH. 3 sharps, two treble staves, top with 8 above the clef; m1 E5 B5 A5 E5 (label octave up from written) over rest D4 rest D4; m2 G5. G5. A5 tied agree. Octave-clef note.

### sample 13 musescore/QmcmpFpH9ugeoR9Djq7Ndk8DcPWg1LiBg7S4cNaLS9n4ys/s15
- draw: random musescore; image 3610 px wide; LMX tokens 466; ekern spines 2
- verdict: MATCH. 1 flat, G2/F4, dense 4-note chords with flats and ties; durations, ties, dots, flat on E agree; some inner chord notes of m2 not resolvable. Tie into the first bass chord is drawn.

### sample 14 musescore/QmTyVsS8Rm93rF4oGKLnK54iJivjSa4q14v3TyCnUiATx5/s54
- draw: random musescore; image 2893 px wide; LMX tokens 214; ekern spines 1
- verdict: MATCH. guitar clef (treble with 8 below), 1 flat; label clef:G2 with pitches an octave below the written notes (C3 G3 E4 B4 chord for written C#4 G4 E5 B5), sharp on the lowest note agrees. Rhythm (8th chord, 32nds) agrees. Fingering '0' in picture only. Octave-clef note.

### sample 15 musescore/QmcWdt3D8iyi4pKSCq8CqXZUDaxwisepJXgEDjNpxhXgTa/s0
- draw: random musescore; image 2971 px wide; LMX tokens 207; ekern spines 2
- verdict: MATCH. 2 sharps, 4/4, 2 staves, 3 voices in the bass; m1 A4 D5 A4 B4 over D4 x4 agree. Letters D A F G / A A G D D printed under the treble staff (lyric-like text) and 'Cad. Autentica' and a title are NOT in the label.

### sample 16 musescore/QmW9FhX4muhSudEcoHK4ypBpCcRFwh8R9Gv449EPMiA6JJ/s3
- draw: random musescore; image 2894 px wide; LMX tokens 117; ekern spines 1
- verdict: MATCH. no key, no meter; m1 A4. A4 E5, m2 A4. A5 A5 A5q G5 agree (ledger notes). Chord names Am Em7 D7 above the staff are in the picture only.

### sample 17 musescore/QmYohryomJY4jWg3dFJqsk4gaYZCorgk821HpXdbg1nQ3c/s4
- draw: random musescore; image 2977 px wide; LMX tokens 200; ekern spines 2
- verdict: MATCH. bass clef on top, treble below (reversed); m1 A1/A2 dotted half with accent over E3 + ascending 8ths, m2 G1/G2 over G4 B4... agree. Low notes counted by ledger lines.

### sample 18 musescore/QmPhpq5zULzT12UsYrtdNJcM1qEtt6t7A7yidobbSPdFn4/s4
- draw: random musescore; image 2894 px wide; LMX tokens 138; ekern spines 1
- verdict: MATCH. guitar clef (treble-8), no key; m1 label G4 flat 16th, E4, C4 sharp 8th, G3 flat quarter (sounding) = written G5 flat, E5, C#5, G4 flat; marcato accents agree. Octave-clef note.

### sample 19 musescore/QmdjoSCTjX3WMiSVosqGYUt4qPpdtRLK86dcga9fYNCBpA/s29
- draw: random musescore; image 3060 px wide; LMX tokens 346; ekern spines 2
- verdict: MATCH. 4 sharps, G2/F4; read zoomed (150..1100 px): m1 chord B5+F6 8th, E6 8th, B5 quarter, B5+F6 quarter, C5+F5 8th, G5 8th agree by ledger-line count; bass half chords agree. m2 agrees.

### sample 20 musescore/QmS12tzpd44oSkUDQr4gQnv1uDu8nYShEDQineDTcoJ6nh/s0
- draw: random musescore; image 2769 px wide; LMX tokens 104; ekern spines 1
- verdict: MATCH. no key, 4/4, treble; m1 F4 q D4 q F4 half, m2 G4 half A4 half agree. A repeat-begin sign is drawn at the start; it is not in the LMX label (the vocabulary has no repeat token) but it is in the ekern.

### sample 21 musescore/QmRMf1E2vBCAy2znu9gRhUnqpkeBYMU8jkufnt6pvEtWsg/s0
- draw: longest musescore; image 2769 px wide; LMX tokens 962; ekern spines 1
- verdict: MISMATCH. longest MuseScore line. Picture has at least 6 barlines in the first 2000 px (clef, 4/4, tempo, pickup, bars); the label has ONE 'measure' token for all 962 tokens and the ekern has no bar line between =- and =||. Pitches and rhythm of the first bar agree (G4 B4 D5. D5 C5 tied...), so the notes are right but every bar boundary is missing. 'Tradicional' title in picture only.

### sample 22 verovio/QmbXfbk5ktcbGojGtbsKZVFd7g6r8WqVconKLjuoqus3P9/s7
- draw: random verovio; image 1510 px wide; LMX tokens 268; ekern spines 2
- verdict: MATCH. 'Piano' staff name and measure number 30 printed; 1 sharp, G2/F4, no meter; m1 G4/E5 and B4/D5 dotted chords, D5 q, 16ths, bass C3 8th + rests agree; m2 16th/rest pattern agrees.

### sample 23 verovio/QmRjMgu9t6GbNxYZ17mm73M5NHfRWLkLkVnNRMBxzZFr22/s1
- draw: random verovio; image 1362 px wide; LMX tokens 234; ekern spines 1
- verdict: MATCH. 'Guitar', treble-8, 4 sharps, no meter; m1 G4 q. A4 16 G4 16 F4 8 E4 8 with lower voices E2 half A2 q and B3 half chord E4 (sounding octave) agree; m2 agrees. Octave-clef note.

### sample 24 verovio/QmR8hbYJG5BhhsfDt1kW2SNFMf5oKahBUaMte9Ci9cWu5o/s14
- draw: random verovio; image 1293 px wide; LMX tokens 348; ekern spines 2
- verdict: UNSURE. dense piano line with 3 voices on the top staff and a double barline; clef, key (none), 2 staves, m1 rising bass 16th run and the 4-note tied chord agree, but m2 pitches (E5 D5 16ths, tied C5/E5) could not be matched to the noteheads at this size; the label puts clef:F4 at the start of m2 while the picture draws a bass clef before the last chord of m1 (not resolved). Possible Verovio clef-position artifact, as in the earlier 1124 audit.

### sample 25 verovio/QmNjLcoEyFFrRTAY2Fd2BxPg5ZBk9QYYMVTo56gKA5FyAP/s6
- draw: random verovio; image 1134 px wide; LMX tokens 287; ekern spines 2
- verdict: MISMATCH. minor: 6 sharps, G2/F4, m1 and m2 chords agree, but the label starts the bass chord with tied:stop (tie from the previous system) and no tie is drawn at the left edge, because Verovio draws the system alone. Label token without a picture counterpart.

### sample 26 verovio/QmZedxBmEgbACHCidUgHX52i8DxTjwqSATXfowPVJtuFDy/s22
- draw: random verovio; image 1240 px wide; LMX tokens 324; ekern spines 2
- verdict: MATCH. 3 flats, G2/F4, no meter; m1 four chords per staff with sharp/natural/flat marks and staccato dots agree in count and accidentals; m2 chords and rests agree; inner chord pitches read at medium precision.

### sample 27 verovio/QmZYv7zPWWZPWvuVdrhpNVeQJeh1ScVCZzGxQmiuybpw3K/s3
- draw: random verovio; image 1313 px wide; LMX tokens 269; ekern spines 1
- verdict: MATCH. 3 sharps, treble, no meter; m1 two beamed groups of 8 pairs F4+D5 32nds, m2 E4+C5 pairs then single C5 32nds in a lower voice agree (3 beams = 32nd).

### sample 28 verovio/QmYf3XvpdFhCa6NcdJScupwE3Pu9epM8rCqhcQsyxvMUHi/s3
- draw: random verovio; image 742 px wide; LMX tokens 154; ekern spines 2
- verdict: MATCH. 'Grand Piano', 2 flats, G2/F4; m1 E4+G4 q, dotted 8th+16th pairs, bass E3+B3 agree; m2 D5 q, C5. C5, D4+B4 half over F3 chords and B2+B3 half agree; ends in a final barline.

### sample 29 verovio/Qme3uLXakZEaNpbfAvhAdSVMARdqqQRZePGi9nkhDr6tfg/s0
- draw: random verovio; image 1179 px wide; LMX tokens 97; ekern spines 1
- verdict: MATCH. 1 sharp, 4/4, treble; m1 E5 q E5 D5 C5 A4 B4 G4 and m2 E4 A4 G4 E4 C5 A4 A4 A4 agree.

### sample 30 verovio/QmQ2dxSKvRPJtVLpE9CJmJaG81w7GvXVPaeQnnSfRZm3bK/s2
- draw: random verovio; image 1340 px wide; LMX tokens 278; ekern spines 2
- verdict: MATCH. 'Grand Piano', 1 flat, 3/4; m1 E4+G4 dotted half over C3+C4 dotted half; m2 A4 A4 F4 over bass chords with a second bass voice (rest + F3 half) agree.

### sample 31 verovio/QmV7pmaXHxHdRFzfY7b1E57hJ7yTzPCv5ZbYjNtb7kkUta/s1
- draw: random verovio; image 1261 px wide; LMX tokens 150; ekern spines 1
- verdict: MATCH. no key/meter, treble, volta '2' and measure number 6 in picture only; m1 F4 A4 B4 C5 8ths, D5 q, D5 E5 slurred 8ths; m2 F5. D5 grace E5 D5 C5 D5 agree. Double barline not in LMX.

### sample 32 verovio/QmYcwB7Xf5k2aHeorQzoAe59cfRpsVhGSfxoBsVQKZh5Jj/s11
- draw: random verovio; image 996 px wide; LMX tokens 288; ekern spines 2
- verdict: MISMATCH. minor: 1 flat, G2/F4, no meter; m1 chords and the ascending quarter octaves agree, but both staves start with tied:stop and no incoming tie is drawn. Same Verovio edge as sample 25.

### sample 33 verovio/QmR9Jy3fZohTkTb8UuVcY7uQkqajS8hLusVxs6cWE4KzWa/s1
- draw: random verovio; image 1443 px wide; LMX tokens 199; ekern spines 2
- verdict: MATCH. no key/meter; m1 G4 q + half rest over B3 q + rest, m2 C5 A4 D5 slurred over A3 C4 A3 agree. Repeat-end sign drawn between them; the ekern has =:|!, the LMX has no repeat token.

### sample 34 verovio/QmcX8tvKBM8fonhQJbDP1RVqy2j5Ru4xssQ8tqwtyZizVd/s4
- draw: random verovio; image 1161 px wide; LMX tokens 218; ekern spines 2
- verdict: MATCH. 'Piyano' name; no key/meter, G2/F4; m1 rest C5 A4 over F2 / F3+A3+C4 chords; m2 G4 rest G4 G4 over G2 / G3+B3+E4 agree.

### sample 35 verovio/QmTvECKJHfRYXHFoZuqJ5eLGiw5MBFwcZ3wupFwiBkkS1G/s21
- draw: random verovio; image 1375 px wide; LMX tokens 146; ekern spines 1
- verdict: MATCH. 'Piano', bass clef only, no key; m1 four 16ths, two 16ths, quarter rest, dotted-eighth rest, three 16ths and m2 agree by count (all D3).

### sample 36 verovio/QmcAXHJrV7qzcbbKkXDTiSxarUMb7NhLXMTGkM9xEtZioc/s0
- draw: random verovio; image 1461 px wide; LMX tokens 119; ekern spines 1
- verdict: MATCH. 1 sharp, 3/4, treble; pickup D4 quarter, then G4 B4 A4 8 G4 8 agree.

### sample 37 verovio/QmW42TS3WBtocVPJgbxN79t1a87WStLysMDgv2L6eUSoK4/s4
- draw: random verovio; image 1519 px wide; LMX tokens 228; ekern spines 2
- verdict: MATCH. 1 flat, two treble staves; m1 16th/32nd runs over a whole rest on the lower staff agree (F4 E4 F4 B4, D5 E5 F5 D5 ...); m2 starts G5 sharp, B5 natural 32nd: both accidentals agree; speed of the 32nds read at medium precision.

### sample 38 verovio/QmYfaChp8fZ5wFq2cJWqr6XowxKUgK5wn6EaSZdNER9x9P/s13
- draw: random verovio; image 1361 px wide; LMX tokens 187; ekern spines 1
- verdict: MATCH. no key/meter, treble, staccatos and slurs; m1 A4 A5 staccato 8ths, rest, F5 D5 E5 C5 D5 B4 16ths and m2 C5. B4 C5 32nds E5 C5 G5 E5 C6 rest agree. Repeat signs and 'Variazioni 3' in picture only.

### sample 39 verovio/QmfVU4C4rKddjvSrNJBWMzfWNoiTPoEbauHMPRQBjqZnV7/s6
- draw: random verovio; image 1643 px wide; LMX tokens 232; ekern spines 1
- verdict: MATCH. 'Marimba', 2 flats, no meter; m1 four low/high pairs with accents (last pair naturals), m2 F4/F5 dotted quarter with 3-stroke tremolo, A3/A4 8th agree.

### sample 40 verovio/QmPi6ZeyJD3w5MQFHWCC4m5SFqXwNd8uJ6ZwGviBCnorcm/s0
- draw: random verovio; image 1269 px wide; LMX tokens 246; ekern spines 2
- verdict: MATCH. 'Grand Piano', no key, 4/4, G2/F4; m1 and m2 chords (E4+G4 dotted, F4+A4, ...) and bass C3/C4 agree. The tempo mark shows a missing-glyph box in the picture; composer name in picture only.

### sample 41 verovio/QmdYJfG2kDYJyQSsuhfyT1KChL617pCn1szcDLaH1aw2mu/s7
- draw: random verovio; image 1136 px wide; LMX tokens 148; ekern spines 1
- verdict: MATCH. no key/meter, repeat start sign, treble; m1 C5 C6 B5 C6 | E5 C6 F5 C6, m2 E5 C6 F5 C6 | G5 C6 E5 C6 16ths agree. Title text cut off at the left in picture only.

### sample 42 verovio/QmR9H1Hgu8qyfcp45RE1csFAEHJdkLYY81RcQMqbUkPZdg/s1
- draw: longest verovio; image 3223 px wide; LMX tokens 1067; ekern spines 2
- verdict: MATCH. longest Verovio line (1,067 LMX tokens, 16 measures). 4 flats, G2/F4, no meter; m1 and m2 with 2 voices per staff (E4 E4 E4. C5 / E4 E4 D4. C4 over E3.. / E3..) agree. The picture carries two verses of Swedish sung text between the staves and a pile of overlapping 'Instrument change' words; neither is in the label.


## 4. Raw fields and their fate
A row of train.jsonl has 6 fields (checked on all 156,290 rows: every row has exactly these; 0 LMX tokens outside train/vocab_lmx.json).
| field | fate in train/train_smt.py |
|---|---|
| id | selection key: the pool is sorted by id and shuffled with Random(0); leak and eval-work exclusion (`excluded(src.removesuffix("-lmx"))`) is by id; sha of the ids goes in the manifest (data_ids_sha). Not shown to the model. |
| score | not read by train_smt.py (no use found by grep); used by the leak chain ops/chain_render_lines.sh and for the per-score cap at build time. Dropped at training. |
| image | INPUT. load_image(): grey, resized to HEIGHT 256 (width scaled, cap MAX_W), train adds augment(); `--age` look only if asked. No STAFF_PAD (the row source is `rendered-128k-lmx`, not in STAFF_PAD). |
| ekern | TARGET only when `--target kern`, `both` (kern part) or `kern-lmx` (first 2/3 of steps); DROPPED for `--target lmx`. |
| lmx | TARGET when `--target lmx`, `both` (after `<sep>`), `kern-lmx` (last third); dropped for `--target kern`. |
| lmx_tokens | not read by train_smt.py (only written by train/lmx_target.py for the OLiMPiC set); dropped. It equals len(lmx.split()) on the rows I checked (all 42). |
Length cut: `--target lmx` needs LMX tokens + 2 <= 1512: the two longest lines I drew have 962 and 1,067 LMX tokens and fit. With `--target both` or `kern-lmx` a line must fit both: the same two lines have 1,122/1,180 kern tokens and 2,085/2,248 in `both`, so under `both` they and every line above about 1,510 total tokens are dropped, and train_smt.py stops if more than 1% of the selected lines go (the stage 2 sizes are the place that counts it; I did not count it here). After the resize to height 256 the widest of my 42 images, the 3,223 px Verovio line, is 1,473 px wide, under the cap.

Sung text against the eval label: the rendered pictures contain printed text (words under the staves, chord names, staff names, tempo words, title words), while neither label ever does: the LMX vocabulary has no lyric or text token (184 tokens, listed in train/vocab_lmx.json), and the ekern headers of all 156,290 rows are only `**ekern_1.0` spines. The eval labels are the same: the OLiMPiC scanned ground truth (data/eval/olimpic-scanned/manifest.jsonl -> calibration gt/*.musicxml, scored by eval/harness.py) has 0 `<lyric` elements in the first 300 of 2,529 files I grepped, and the Delinearizer path (train/lmx_target.py) has no lyric output. So the training setup is consistent with the eval: text in the picture, not in the label. Of my 42 pictures, real sung text appears in sample 42 (two Swedish verses) and lyric-like letters under the staff in sample 15; chord names or title words appear in samples 4, 16, 22 and others (see the table); none of the 42 labels carries any. The model must learn to ignore it; nothing checks that it does not read text as notes.

Multi-staff linearisation: the rendered LMX uses the OLiMPiC layout (same Delinearizer worker as train/lmx_target.py): `clef:G2 staff:1 clef:F4 staff:2`, then voices with `backup` and `voice:5`/`voice:6` for the lower staff; every one of the two-staff lines among my 42 has staff:1 for the top drawn staff and the order follows the picture (samples 11 and 17 have the bass clef on top and are labelled `clef:F4 staff:1`). I counted the same tokens in the first 3,000 rows of data/datasets/olimpic-synthetic-lmx (all have staff:2 and backup; 2,928 have clef:F4): same style. The ekern field is different (spines run bottom staff first: `*clefF4 *clefG2`); not used when the target is lmx. About 60% of the rendered lines have two staves (44,951 of 77,284 MuseScore, 51,203 of 79,006 Verovio), the LMX vocabulary has only staff:1 and staff:2, and every row has 1 or 2 ekern spines.

MuseScore-versus-Verovio differences I saw, with ids (sample numbers in this file):
- Incoming tie at the left edge: MuseScore draws the tie stub (sample 13, musescore .../QmcmpFpH9ugeoR9Djq7Ndk8DcPWg1LiBg7S4cNaLS9n4ys/s15); Verovio renders each system alone and draws nothing, but the label still starts with `tied:stop` (samples 25 and 32, verovio .../QmNjLcoEyFFrRTAY2Fd2BxPg5ZBk9QYYMVTo56gKA5FyAP/s6 and .../QmYcwB7Xf5k2aHeorQzoAe59cfRpsVhGSfxoBsVQKZh5Jj/s11). Share of lines whose first tie token is `tied:stop`: 3,942 of 77,284 MuseScore (5.1%), 4,870 of 79,006 Verovio (6.2%). The model cannot see the tie in Verovio pictures.
- Late clef: in sample 24 (verovio .../QmR8hbYJG5BhhsfDt1kW2SNFMf5oKahBUaMte9Ci9cWu5o/s14) the label has `clef:F4 staff:2` at the start of measure 2 and the picture has a bass clef drawn before the last chord of measure 1 (not resolved, see verdict). The 1124 audit found the same kind of shift on a 32k line. Clef changes inside a line are common in both: 8,769 MuseScore lines (11.4%), 9,904 Verovio (12.5%).
- Staff names: 12 of the 22 Verovio pictures print an instrument name before the staff (Piano, Grand Piano, Guitar, Marimba, Piyano; samples 22, 23, 24, 25, 28, 30, 32, 33, 34, 35, 39, 40); none of the 20 MuseScore pictures does. MuseScore prints measure numbers in italics on most lines; Verovio on some.
- Picture size: MuseScore lines are 342-934 px high (about 3,000 px wide), Verovio lines 154-369 px (one 560); resized to height 256, MuseScore is shrunk by 0.3-0.75 and Verovio is mostly enlarged (up to 1.66). Staff-line spacing at model input therefore differs by renderer.
- Verovio tempo glyph drawn as a missing-character box (sample 40, verovio .../QmPi6ZeyJD3w5MQFHWCC4m5SFqXwNd8uJ6ZwGviBCnorcm/s0), and a stack of overlapping "Instrument change" words on the longest Verovio line (sample 42).
- Bar lines: the longest MuseScore line (sample 21, musescore .../QmRMf1E2vBCAy2znu9gRhUnqpkeBYMU8jkufnt6pvEtWsg/s0) has a single `measure` in the label (the ekern has only =- and =||) while the picture has about ten bars. Lines with exactly one `measure` token and more than 150 LMX tokens: 569 MuseScore, 480 Verovio (1,049 of 156,290, 0.7%); I read only the one longest line, so I do not know how many of the 1,049 are real single bars.
- Both renderers: repeat and volta signs and double bars are in the pictures (samples 20, 31, 33, 38, 41) and in the ekern (`=:|!`) but have no LMX token; octave clefs and 8va lines (samples 5 and 12 have an 8 above the clef, 14 and 18 a treble-8 clef, 23 a treble-8 guitar line; sample 8 has an 8va line) are written as sounding pitch under `clef:G2`. I did not compare this with how the OLiMPiC scanned eval ground truth handles an 8-clef; not checked.
- Beaming: I did not find a systematic MuseScore-vs-Verovio beaming difference in the 42; MuseScore lines show beams across rests less often, but I did not count.

AUDIT: 38 of 42 sampled lines match
- 3 MISMATCH: sample 21 (musescore longest, bar lines missing in label), samples 25 and 32 (verovio, `tied:stop` with no tie drawn; minor). 1 UNSURE: sample 24 (verovio .../s14, dense three-voice line). 38 MATCH, of which several carry a note (octave clef or 8va line, or inner chord pitches at low precision; see the block).

LIMITS: one reader looked at 42 of 156,290 lines, mostly only the first two measures and only the left part of each picture (not page-level damage or the rest of the line); with 3 mismatches in 42 the rate in the sets is somewhere between about 1% and 20%, so this sample is no proof. Pitches inside dense chords and 32nd runs were read at low precision, and the 8-clef and 8va convention was judged only for internal consistency. Pitches above or below the staff were read by counting ledger lines on downsized pictures.
