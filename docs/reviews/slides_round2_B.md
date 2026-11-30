# Cold read, round 2, reader B (musicologist, little ML)

## 1. One line per slide
1. cover: Goal is to beat "homr 0.7.1" at turning scanned piano music into a score; hackathon, 10 minutes.
2. task: Picture in, score out; example where the model wrote "three eighth rests where the true score has quarter rests"; score 0.17 = "36 edits for 208 symbols".
3. data: Three kinds of pictures: test (1,396 scanned lines with true score), old pages (240,000, no true score), training (drawn lines then damaged).
4. damage: We draw digital scores, age them (shift, tilt, ink, specks, paper texture), train on pairs; damage moved the mean 0.2566 to 0.2344.
5. bar: Score to beat is 0.2016 (homr); OMR-NED = edits divided by symbols; a win needs a mean of 3 at 0.1816 or lower plus an interval excluding zero.
6. how: Two routes: step by step (find staves, symbols, rules) versus one network writing the score as text; we build the second.
7. formats: Table of six formats; we pick LMX because round-trip costs 0.0318 versus 0.1062 for kern.
8. opp1: homr (0.2016) and copista (0.2841), both step by step.
9. opp2: Zeus (0.2494), Transcoda and Legato (not scored), all one network.
10. ours: SMT, 10.9M parameters, picture -> ConvNeXt encoder -> 8-layer decoder -> LMX words; training and decoding details.
11. results: Bar chart of 7 models; "Nobody has won yet"; our 0.1967 is one run so it does not count.
12. next: Four ideas (more data, new designs, other models, more real damage), each with a weak reason; open puzzle on homr 0.3520 vs 0.1737.
13. start: README, 20-line check, GitHub issue labelled hackathon, open an issue before any GPU job.

## 2. What I could explain to a friend
- Task: yes. "You give a scan of piano music, the program gives back a score as a file." The slide 2 picture with the rests error helps a lot.
- Data: partly. I get test (real scans with answers), old pages (no answers, only to look), training (fake old pictures made from digital scores). I could not say why test is only 1,396 lines when training lines number in the 100,000s, nor what "OLiMPiC", "GrandStaff", "PDMX" are (only named in the footer/notes).
- Score to beat: partly. "Number of edits divided by number of symbols, lower is better, 0.2 means 20 wrong per 100." The win rule (mean of 3, 0.1816, "95% interval ... resampling songs") I could NOT explain.
- How OMR works: yes at the level of the two boxes diagram. I could not say what "find each symbol" or "rules build the score" mean concretely, or what a "network" does "word by word" with a picture.
- Formats: partly. MusicXML = what notation programs exchange (Finale, Sibelius, MuseScore, I know this). The rest is a list I cannot use. Why a musician should care which text encoding the model writes: not explained beyond the round-trip number. I could not explain "round-trip cost" at all.
- Opponents: I could list names and the number. I could NOT say what separates them in a way that matters; nine names (homr, copista, Audiveris, Zeus, Transcoda, Legato, SMT, SMT++, Llama) in 3 slides is too many.
- Our model: only "small model, trained from scratch, reads one line, writes LMX words". Encoder, decoder, ConvNeXt, steps: no.
- Where we stand: yes, the bar chart is the best slide. But I would not know that 0.1967 versus 0.2016 is "tied" without the footnote text.
- What next: four ideas yes; why each might work, no.

## 3. Order, gaps, text weight
- Cover slide and notes say "the task, the data, the number to beat, how OMR works, the score formats, opponents, our model". The deck is fine in that order, but the number to beat (slide 5) comes BEFORE "how OMR works" (6), and the number is already shown on slide 2 as "0.17" and slide 4 as "0.2566 to 0.2344". I met three numbers before knowing the scale. Put the score definition (bar) before the data/damage slides, or at least right after task.
- Slide 4 (damage) is a training detail sitting between "data" and "score to beat". It interrupts. It belongs after "our model", or merged into slide 3.
- Formats (7) is detail for an audience of OMR hackers, and it sits between "how it works" and "opponents" where it breaks the flow. A musicologist cares only about MusicXML and maybe MEI/MIDI. Six rows with "kern", "LMX", "ABC" is a table, read-only, no one will absorb it in a talk.
- Missing: what a symbol error looks like in musical terms beyond one example (wrong clef? wrong accidental? missing voice?). Missing: what "piano line" and "system" mean visually, which is only in notes. Missing: what real old pages are like (the "old pages" image is a grey thumbnail, no result shown on one). Missing: any hint of what the hackathon participants are meant to deliver at the end.
- Too text heavy: formats (table + paragraph), bar (three dense paragraphs), results (7 bars plus a long paragraph at the bottom with two more numbers), next (four cards each with a "why" and a closing paragraph), ours (diagram plus three cards plus a footer sentence). Slide 11 footer "Two homr variants we retrained score 0.1737 (not clean: its staff finder may have seen our test songs) and 0.3520 (clean)" is unreadable cold.

## 4. Music statements that are wrong or vague
- "piano music" / "piano line": "A piano line here is one system: two staves joined by a brace" appears only in the speaker notes. On the slide a line is never defined.
- "It got the notes, slurs and beams right. It wrote three eighth rests where the true score has quarter rests." Fine, but a musicologist wants to know whether rests matter for playback: not said. "36 edits for 208 symbols" does not say what a "symbol" is (notehead? stem? beam? accidental?).
- "Letters for a melody" for ABC: vague, ABC also encodes rhythm, key and meter; and the claim implies it cannot do piano, which is not explained.
- "MIDI: Note on and off events. No clefs, beams or voices." Correct but omits that it has no notated pitch spelling (C sharp vs D flat), which is the point a score editor knows.
- "MEI: XML text from music scholarship, also for old music": vague. MEI is for any music; "also for old music" suggests mensural support but we do not use that.
- "kern: one column per staff, one row per moment": roughly right ("spine" per staff), OK for the audience.
- "an old edition" / "old sheet music" on the cover: no date range. Everything shown looks like 19th c. engraving; "historical" is never defined (what century?). The title promises "old sheet music" but the test set is called "scanned piano lines" from a modern edition set (OLiMPiC); I could not tell whether the test pictures are actually old.
- "Step by step ... Rules build the score" is vague: which rules? (e.g. notation grammar, stem/beam attachment).
- "Detects 270 kinds of symbol": unclear what a "kind" is in music terms.
- Slide 10 "grey, height 256": pixels? not said.
- LMX read aloud in the notes ("clef:G2 staff:1 clef:F4 staff:2") is the only place I see what the target text looks like; the slides never show an example of LMX or kern, so the format slide has no picture of any format.

## 5. Terms never explained
- OMR-NED (explained, but "NED" never spelled out); homr, copista, Audiveris, Zeus, Transcoda, Legato, SMT, SMT++ (SMT only expanded in notes); OLiMPiC, GrandStaff, PDMX, OpenScore Lieder/Quartets, CollabScore, CC BY-SA.
- "random starts" (explained only in notes as seed; the slide says "3 random starts" with no gloss), "95% interval ... found by resampling songs", "mean", "audited", "leak check" ("passed the leak check"), "clean" / "not clean", "staff finder", "relation nets", "symbol net", "transformer", "network", "encoder", "decoder", "ConvNeXt", "parameters", "steps", "decoding" ("most likely word at each step"), "fine-tune", "pretrained", "7B image-and-text model", "Llama 3.2" and "a Meta model we cannot get in the EU", "cluster", "GPU job", "XML", "LMX" ("flattened"), "round-trip" ("writing true scores in LMX and converting back").
- "The leak check", "the 20-line check", "issues labelled hackathon": no gloss.

## 6. Marks (1 = bad, 5 = good)
- Order: 3. Task, data, bar early is right; but the damage slide and formats slide interrupt; numbers appear before the scale.
- Simplicity: 2. The first five slides are plain; from the formats slide on, jargon density is high.
- Visuals: 3. The task slide picture (three panels) is excellent, the bar chart works, the damage picture is good. Slides 6-10 are boxes-and-arrows with text, slides 7, 12 are text walls; no image of old music after slide 4.
- Brevity: 2. Too much per slide; 13 slides in 10 minutes is under 50 seconds each, and slides 5, 7, 11, 12 each need two minutes to read.

## Cut for a 7-minute version
Cut slide 7 (formats), and fold the two opponents slides into one (or cut opp2). If only one cut: slide 7 (formats). Next candidates: damage (4) into data (3), and next (12) shortened to one line.
