# Slides round 1, cold reader B (musicologist, little ML)

## 1. One line per slide

1. cover: A talk on "Reading old sheet music with a computer"; OMR = optical music recognition. Fine. "Five minutes" in the note, but the brief says 10.
2. data: Three kinds of data: a test set of 1,396 scanned piano lines with known answers, 240,378 old pages with no answers, and training lines the team draws from digital scores. I do not get why "pictures in, scores out" is the title. What is "OLiMPiC", "GrandStaff", "BSB"? Names only.
3. how: Two routes. Several small steps (find staves, find symbols, build score by rules) versus one network that writes the score as text word by word. The team does the second. Good slide. "Network" and "MusicXML" not explained.
4. formats: Six file formats in a table. I got that MusicXML is the exchange standard, MEI is for old music, LMX is "our target". Kern, ABC, MIDI I half know. The "Used by" column is names I do not know.
5. lmx: Why LMX. The read-aloud line is nice for me. Then three numbers (0.0318 vs 0.1062; 0 of 1,396 vs 57; 0.34 vs 0.44) that I cannot read without knowing the metric, which comes only on the next slide. Then a "honest limit" sentence that I could not follow ("the three formats that end in LMX are equal within noise (n=3 each)").
6. bar: One number to beat: homr scores 0.2016, lower is better. OMR-NED = edits per symbol; 0.20 is "about 20 edits per 100 symbols". A win needs mean of 3 runs at 0.1816 and an interval excluding zero. I understood the point (one run is not proof), not the details.
7. opp1: homr and copista, step-by-step systems, with pipelines drawn. Long lists of training sets. I took away: homr is the bar, copista is worse (0.2841).
8. opp2: Zeus, Transcoda, Legato: one-network systems. I took away that two are "not scored" and one cannot be run. Why are they on the slide, then?
9. ours: Our model "SMT", 10.9M parameters, picture goes into an encoder, then a decoder, out come LMX words. Training details and "scan damage". I understood the flow, not "ConvNeXt", "stages, blocks", "decoder looks back at the picture".
10. results: Bar chart. Best single run 0.1967 beats homr 0.2016, but one run does not count; the means are 0.2344 and worse. "Nobody has won yet." Clear headline. The text at the bottom (retrained homr 0.1737 and 0.3520 "not clean") lost me.
11. next: Four ideas: more data, other architectures, other models, more real damage. Each with a reason. Plus an "open puzzle" I cannot follow.
12. start: Four steps for the hackathon: README, run a check, take an issue, open an issue before any GPU job. Clear and useful.

## 2. What I could explain to a friend

- What the data is: PARTLY. "A test set of real scans with the right answers, a big pile of old pages with no answers, and training pictures the team draws itself from digital scores then makes look old." I cannot say what the old pages are (BSB? which library, which period, which kind of music?), nor why they are listed but unused, nor what "piano line" means (a system? one staff pair?). Nothing says the music is historical in any musical sense (what century, what notation). The deck is called "old sheet music" but the test set is piano scans of modern-engraved scores, I think. Unclear.
- How OMR works: YES for the two routes. Not what "a network" or "training" is; I accept it as a black box. Nothing on why it is hard for old music.
- The score formats: PARTLY. I get "files of different kinds, we output LMX, which is MusicXML flattened into words". I cannot say why a model prefers words to XML, or what "cost of the format alone" means.
- The opponents: PARTLY. "Other people's systems; homr is the best one and sets the score to beat." I cannot tell the difference between the others beyond step-by-step vs one network. Three of seven are unscored or unrunnable.
- The team's own model: PARTLY. "A small network that reads one line and writes LMX; design from a Spanish paper; our work is data, damage and decoding." Not why it is called SMT, not what the numbers mean for the user.
- Where the team stands: YES. "Our best single run just beats the bar, but a single run does not count, the averages are worse, so nobody has won."
- What comes next: YES at the headline level (more data, other model types, more damage), NO for the reasons given ("homr transformer with released staff nets" etc.).
- COULD NOT: who "we" are and what the hackathon task actually is. Is the goal to beat homr? It is never said in one sentence. I infer it from "one number to beat".

## 3. Order, gaps, text load

- Order mostly works: data, how, formats, test, opponents, ours, standing, next, start.
- Where I got lost:
  - lmx (slide 5) comes before the test and metric (slide 6). It shows 0.0318, 0.34, 0.44 before I know what the numbers measure or whether low is good. Swap: put "the test" before "why LMX", or at least say "lower is better" on slide 5.
  - data (slide 2) shows the test set before I know what the task is. A first slide of "what goes in, what comes out" with one picture of a score line and its output would fix that.
  - opponents (slides 7-8) are described before "ours", but by then I have forgotten "step by step vs one network". The "how" slide does not name which opponents belong where except in small text.
  - Slide 8 includes systems that have no number. For a talk, that is filler.
- Missing:
  - A one-sentence statement of the goal/challenge of the hackathon.
  - A picture of an input line next to the output (rendered score) for the team's model, so I can see what a mistake looks like. All number slides have no musical picture. What does an "edit" look like? A wrong clef? A wrong note?
  - Why historical music is harder than modern scores (the title promises it).
  - What the hackathon participant should aim at (the win condition is on slide 6, but "start" does not repeat it).
- Too much text:
  - lmx: three cards, a read-aloud line, a code line, and a footnote. Heavy.
  - opp1 and opp2: each card has a chain, "trained on", licence, score, sizes. Licences, parameters and dataset lists are not for a 10-minute intro. Move to README.
  - results: seven bars plus a dense footer.
  - ours: chain plus three cards plus footnote.
  - bar: three paragraphs of rules.
  - data: card texts with licences and counts.

## 4. Music statements wrong or vague

- Cover: "old sheet music". The test set is "scanned piano lines" from OLiMPiC; the training "GrandStaff", "OpenScore Lieder", "PDMX" are mostly modern engraved or digital scores. The deck never says how old, or what notation (mensural? 19th-century printed?). Title overpromises.
- data: "Old keyboard score page, grey scan", "BSB page": a keyboard page from a Bavarian library? Which century? Vague.
- data: "piano line". Do you mean a system (two staves joined by a brace)? A line of text? Say "system".
- formats: "kern: one column per staff, one row per moment". Roughly right (spines per staff, rows by time), but "per moment" is loose; fine for a talk.
- formats: "LMX... one line of words". Good. "MEI made for old music and critical editions": MEI is for music encoding in general with a strong scholarly use; "made for old music" is an overstatement, I think.
- formats: "ABC: letters for a single melody". ABC can do more than one voice; mostly folk-tune use. Acceptable simplification.
- formats: "MIDI: no clefs, beams or voices". True; add "no spelling of notes (C sharp vs D flat)". Minor.
- lmx read-aloud: "key of one flat" for `key:fifths:-1` is correct (F major/D minor). "treble clef on staff 1, bass clef on staff 2, the note D4 as a quarter, stem up". The sample line has `clef:G2` and `clef:F4`: a musician reads G2 as "G clef on line 2" and F4 as "F clef on line 4". Fine. But "D4 voice:1 quarter stem:up staff:1 chord G4 quarter" has a D4 followed by "chord G4": a chord with the previous note? Unclear.
- "measure": the read-aloud says "a bar", correct. Elsewhere "measure" and "bar" both appear; the "bar" slide is about a score threshold ("The bar", "One number to beat"), which for a music audience is a confusing homonym. "homr 0.7.1, the bar" will make me look for a bar of music.
- opp1: "Transformer reads each staff": fine. "270 classes" of symbols: unexplained.
- results: nothing musical wrong, but no musical meaning of 0.20.

## 5. Terms never explained

OMR-NED explained once (good) but "edits" is not (what is an edit: insert, delete, swap a symbol?). Never explained: network / neural network, transformer, encoder, decoder, ConvNeXt, parameters (10.9M), "training", "steps", "epochs", "trained from scratch", "fine-tune", "pretrained", "7B vision-language model", "Llama-3.2", "n" and "random starts" (n=3 is explained in a small line only on results), "interval for the gain that excludes zero", "noise", "tuning set" (vs test set), "segmentation", "staff-relation nets", "released staff nets" vs "clean ones", "damage" (what does synthetic damage look like?), "rendered lines", "drawn", "weights", "licence" abbreviations (CC BY-SA, AGPL, MIT, Apache), OLiMPiC, GrandStaff, OpenScore, PDMX, DeepScoresV2, BSB, CollabScore, SMT/SMT++, PRAIG, XML, "audited", "H100", "token" is avoided but "words" is used for symbols, "decoding", "most likely word at each step", "kern" family names (Humdrum), "issue", "GPU job".

## 6. Marks (1-5)

- Story order: 3. The skeleton is sound but the metric comes after the numbers that use it, the goal is never stated, and opponents come before I know why they matter.
- Simplicity: 2. Many slides are readable only by someone who already knows ML. Licences, parameter counts and training-set lists crowd out the idea.
- Visuals: 2. Boxes and arrows and a bar chart; only slide 2 shows music, and nothing shows an input next to its output or a typical error. A musicologist would want to see the notes.
- Brevity: 2. For 10 minutes, 12 slides are fine in count but opp1, opp2, lmx, results and ours are dense; I could not read them while listening.
