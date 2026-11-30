# Multi-part (non-piano) format and training data: feasibility, 2026-11-30

Ask (lead, after Ruggero 2026-11-30 22:15Z, "i dont want our model to be only piano"): can the next model read a system of several parts with sung text, and what data and cost does that need.
Branch exp/multipart-format. Code: train/lmxmulti_target.py (format and round trip), ops/multipart_systems.py (cuts systems from OpenScore), ops/multipart_cost.py (token cost), ops/multipart_counts.py (PDMX pool), ops/multipart_render_smoke.py (render smoke test). Raw outputs: data/reports/multipart/ (not tracked). Nothing under data/eval or eval/harness.py was changed; the converter is outside the frozen hash.

Short answer: yes, and it is cheap on the format side. The floors are low (0.023 to 0.025 on 195 to 197 multi-part systems, OLiMPiC unchanged at 0.0167), the render builder already lays out all parts of a system, and the pool is about 22,500 PDMX scores with 2 to 4 tracks (about 145,000 lines before the leak check). Three things need attention: (1) the Lieder camera dev set is piano-only, so no set in the repo can score voice or lyrics; (2) the scorer counts lyrics heavily, so a model that skips lyrics loses 0.145 on voice+piano systems; (3) lyric text costs 13 to 22 percent more tokens if the model writes it itself.

## 1. Format: LMX-multi

Smallest extension of LMX-plus. A one-part system without lyrics is byte-identical to LMX-plus, so every piano line stays as it is (checked: 1,396 OLiMPiC tuning lines, round trip floor 0.0166514 = the LMX-plus floor 0.0167; first 200 lines 0.0094201 for both classes, same files).

| addition | meaning |
|---|---|
| `part` | first token of each part, written only when the system has 2+ parts. A part is a MusicXML `<part>` (one voice, one piano with 2 staves, one organ with 3). A part is written whole, then the next: `part m1 m2 m3 part m1 m2 m3`. |
| `lyric:single\|begin\|middle\|end` | one token right after the note it belongs to, one per verse. This is the `<syllabic>` of the lyric. |
| lyric text | NOT in the token stream in the stored label: a separate list, one string per lyric token. |

Staff tokens stay staff:1..3 inside a part, so a global staff index above 3 is not needed: the part token resets it. In the 120 PDMX scores of the smoke test no part had more than 2 staves; I did not count the whole of PDMX, so a harp or organ part with 4+ staves is untested (the stock Linearizer logs "Only staves 1,2,3 are supported" for it, and the note then has no staff token).

Not carried: melisma extend lines, verse number and name, instrument names (the part name of the truth is not recoverable from a page except on the first system), part groups and brackets. Elision is kept inside the text as an undertie character.

Back to MusicXML: DelinearizerMulti splits at `part`, strips the lyric tokens (remembering the note ordinal), runs the LMX-plus delinearizer per part, writes the lyrics back, and assembles a score with one part per segment. One bug found and fixed on the way: the system splitter (OLiMPiC `split_part_to_systems`) repeats clef, key and divisions at each system but NOT the time signature, so a part of whole-measure rests has no duration and the stock delinearizer crashes (IndexError; 14 of 200 Lieder systems, voice resting in an introduction). The delinearizer now takes the time signature of another part, or the length of the first measure of another part, for such a part. This is also what a decoder must do on model output, because a model cannot know a duration it does not see.

### Lyric schemes, token cost on 198 Lieder systems (OpenScore, voice+piano, one random system per score, Verovio layout)

| scheme | tokens per system, mean | vs no lyrics | p95 | systems over 1,510 | extra vocabulary |
|---|---|---|---|---|---|
| no lyrics (the notes only) | 374.4 | | 586 | 0 | |
| A. marker in stream, text in side list | 392.8 | +4.9% | 611 | 0 | 4 |
| B. marker + one token per character | 455.3 | +21.6% | 725 | 0 | 4 + about 100 characters (94 distinct in the sample) |
| C. marker + one token per syllable (4,000 most frequent, characters for the rest) | 421.7 | +12.6% | 667 | 0 | 4 + 4,000 (covers 84.8% of syllables) |
| C with 16,000 | 416.5 | +11.2% | 659 | 0 | 4 + 16,000 (92.7%) |
| C with 1,000 | 430.7 | +15.0% | 683 | 0 | 4 + 1,000 (69.3%) |

Sample: 3,641 syllables, 12,369 characters. The syllable lists for C were counted on the other 1,264 Lieder files (19,496 syllable types, 232,946 syllable tokens), not on the sample. On the PDMX multi-part smoke sample (772 systems) A costs +4.4% (9,876 syllables in 223,437 tokens) and B would cost +13.3% (29,749 characters).

A only moves the problem: the model still has to produce the text, so A is the structure of the label, not the cost of reading. Recommendation: B for the model (no out-of-vocabulary, any language, about 100 extra tokens, +13 to 22%); strip the characters and you have A for the structural score. C saves 9 points of tokens but needs a 4,000 syllable vocabulary and fails on one syllable in seven. Nothing exceeds the 1,510 token cap in this sample.

### Floors (true MusicXML -> LMX-multi -> MusicXML, scored by ops/score_manifest.py, which uses the frozen scorer's own comparison; no ledger row, not results)

| set | n | floor OMR-NED | note |
|---|---|---|---|
| OLiMPiC tuning, all lines | 1,396 | 0.0166514 | equals LMX-plus floor 0.0167 |
| OLiMPiC tuning, first 200 | 200 | 0.0094201 | LMX-plus on the same 200: 0.0094201 |
| Lieder camera dev pages | 24 | 0.0702 (part names from truth) / 0.0739 (generic names) | the truth is the PIANO part only, see below; LMX-plus 0.0719 |
| Quartets camera dev pages (4 parts) | 82 | 0.0253 | names make no difference here |
| Lieder voice+piano systems from OpenScore, with lyrics | 197 of 200 | 0.0231 | the same, lyrics left out of the output: 0.1683 |
| Quartets systems from OpenScore (2 to 6 parts) | 195 of 196 | 0.0238 | |

Converter failures, counted not hidden: Lieder 3 of 200 (one stock Linearizer assertion, one tuplet token outside the vocabulary "8in6", one part whose duration cannot be derived); quartets 1 of 196. Lieder floor n is therefore 197, not 200.

Two facts the lead should know:

- **The Lieder camera set has no voice and no lyrics in its truth.** data/eval/openscore-lieder-camera/gt/*.musicxml holds one part, "PIANO" (the HF card says "OpenScore Lieder (OMR Evaluation, Piano-Only)"), and the page image shows the piano staves only (checked p006). The Quartets dev truth has 4 parts but no lyrics. So no eval set in the repo scores a voice part or sung text. The first column of floors for it is a piano floor and equals LMX-plus.
- **The scorer counts lyrics.** Same 197 voice+piano systems, same truth: 0.0231 with the lyrics in the output, 0.1683 without. A model that does not read lyrics gives up 0.145 on any truth that has them. Part names cost about 0.004 on the 24 piano pages (generic name against the name in the truth); a model cannot know the name from one system.

## 2. Training data

The builder (ops/render_lines.py, T50) already does the hard part. It lays every part out (MuseScore half: page SVG staff lines, S staves per system with S the total over all parts; Verovio half: layout of the whole score, each system re-rendered alone), cuts one image per system with ALL parts and the sung text, and writes ekern for all spines. What limits it to piano: `select_scores` takes only `n_tracks == 1`, and `want_lmx = n_parts == 1 and staves <= 3`. No code of the builder was changed; ops/multipart_render_smoke.py replaces its labeller (ekern as before, LMX-multi in place of the single-part LMX) by monkeypatch and selects tracks 2 to 4.

PDMX pool (ops/multipart_counts.py, same filters as the builder: licence conflict False, valid, deduplicated arrangement, work not an eval work):

| tracks | all | after licence/valid | deduplicated | selectable (eval works out) | with lyrics |
|---|---|---|---|---|---|
| 1 (used today) | 188,113 | 182,845 | 42,411 | 42,409 | 6,652 |
| 2 | 33,455 | 14,580 | 10,958 | 10,953 | 5,720 |
| 3 | 6,185 | 4,384 | 3,936 | 3,935 | 1,449 |
| 4 | 10,489 | 8,306 | 7,655 | 7,648 | 4,298 |
| 5 | 5,939 | 4,978 | 4,748 | 4,748 | 3,099 |
| 6 | 2,523 | 1,980 | 1,940 | 1,940 | 951 |
| 7+ | 7,373 | 5,747 | 5,673 | 5,673 | 1,301 |

Tracks 2 to 4: 22,536 scores. Tracks 2 to 6: 29,224. Eval works excluded by the builder's key set: 13 scores in tracks 2 to 4. Caveat from the existing filter (train/pdmx_line_filter.py): two-track scores are often duets or melody pairs; nothing wrong for a multi-part target.

Other sources on disk: OpenScore Lieder, 1,462 mxl files (data/raw/github.com/OpenScore__Lieder@38c5db510224/scores, CC0, voice+piano or choir); 23 of them are removed because their IMSLP file id is one of the 16 eval works of the Lieder and Quartets camera sets (the builder's work-key test would remove a few more), leaving 1,439. OpenScore String Quartets, 196 mxl files (…/OpenScore__StringQuartets@9be3df2ace48/scores); I did not count its leak overlap. Both are in-distribution with the camera eval sets (same MuseScore engraving, same composers), so leaks by composer and work matter more here than for PDMX: the line-level check train/leak_check_lines.py against data/firewall/eval_grams.json must run on them (it reads the ekern column, which the multi-part rows have).

Smoke test (ops/multipart_render_smoke.py, artemis, 8 workers, cap 36 nested, MuseScore and Verovio halves as the builder; systemd MemoryMax 30G; machine load 40 to 300 during the runs):

| | PDMX tracks 2-4 | OpenScore Lieder |
|---|---|---|
| scores rendered | 120 | 60 |
| render wall time | 44.2 s (+ 10.7 s to extract the 120 members) | 51.5 s |
| lines kept with LMX-multi and ekern | 772 (Verovio 477, MuseScore 295) | 454 (Verovio 294, MuseScore 160) |
| lines per score | 6.43 | 7.57 |
| lines per hour at 8 workers | 62,860 | 31,750 |
| parts per line | 2: 291, 3: 152, 4: 329 | |
| lines with lyric tokens | 257 (33%) | 423 (93%) |
| mean LMX-multi tokens | 289 (max 898) | 377 |
| over 1,510 tokens | 0 | 0 |
| main drops | below 29 notes 167, ekern token outside vocabulary 37, kern spine mismatch 13, musicxml2hum crash 10, ambiguous system gaps 12 | ambiguous system gaps 20 scores (MuseScore half: lyric lines between staves enlarge the inner gap), ekern token outside vocabulary 18 |

Images checked by eye on one MuseScore and one Verovio line: all parts and all verses visible (MuseScore 4 staves with 4 verses; Verovio 3 parts, part names cut at the left edge, harmless). The smoke rows are in the scratchpad only; I did not run the leak chain or the floor on the PDMX lines (the floors above are on OpenScore).

Estimate for the pool (INFERRED from the smoke rates, not measured on the whole pool): 22,536 scores x 6.43 = about 145,000 lines before the leak check; about 123,000 if 15% go, as for the piano set (14.6%). Adding 5 and 6 tracks gives more but these lines are longer and the ekern cap (1,400 tokens) will cut some. Lieder: 1,439 scores x 7.57 = about 10,900 lines (the MuseScore half loses a third of its scores to ambiguous gaps; Verovio only would keep them). Quartets: about 190 scores, no render measured. Time: 22,536 scores at 120 scores per 44 s at 8 workers = 2.3 h wall, plus one streaming pass over mxl.tar.gz for the members (the 32k build measured 1 minute per 1,500 scores, so about 15 minutes), plus the leak chain (not timed; the single-part chain ran for hours at 128k). Reachable by 2026-12-01 12:00Z: the whole 2-4 track pool if the CPU run starts before about 06:00Z and the leak chain gets another 3 to 4 hours; this needs no GPU. I did not start the full run: it writes under data/datasets and the lead has not asked for it.

## 3. Plan: hero recipe with LMX-multi

Next model = hero 1 recipe (MuSViT encoder fine-tuned, our decoder, LMX-plus, 256k steps, batch 16, height 256) with the extended format. Training set: the 136,749 piano lines unchanged, plus the multi-part lines (about 120k PDMX, about 11k Lieder, quartets) with LMX-multi labels. Vocabulary: vocab_lmxplus.json ids unchanged, new tokens appended (part, 4 lyric markers, about 100 characters).

What must be true for the piano score not to fall:
1. Piano lines byte-identical to LMX-plus (proved above on 1,396 lines, floor 0.0167).
2. Same piano floor and the same frozen scorer; report OLiMPiC tuning, SMB dev2 and the drawn twins next to hero 1, same seeds.
3. Piano share of each batch stays at least 50% (sample by source, not uniform over the larger pool), or add steps: 320k instead of 256k. Open question, not measured: the multi-part lines are wider (about 2,000 x 740 px against OLiMPiC systems) so the image height of 256 gives a smaller scale for 4-staff systems; the quick test to run first is a 40k-step start on piano plus 20k multi-part lines against controls 0.3643 / 0.3897.
4. The first token tells the decoder what it is reading: no `part` means one part. A piano page read as one part must produce exactly today's string.

Eval (homr page cutter + our reader, ops/page_reader.py on exp/page-reader): Lieder dev 24 pages, Quartets dev 82 pages, SMB pages. Two cautions from section 1. For Lieder dev the truth is piano only: score the piano part of the multi-part output (the part with 2 staves) or the voice part will count as errors. For Quartets dev the page truth has 4 parts and no lyrics, so lyric tokens in the output must be dropped before scoring. There is no truth for voice and lyrics at all; to score them a voice+piano page set is needed, which can be cut from the OpenScore Lieder full scores by measure range (the same way the piano-only set was cut), a small job but not done here. System-level check on the OpenScore systems of ops/multipart_systems.py is available now with floor 0.023.

Cost (INFERRED from the hero 1 measurement of 6.8 steps/s on one Linz H100): 256k steps = about 10.5 H100-hours per start. Longer sequences (mean 290 to 380 against about 250 tokens) and wider images will lower the rate; assuming 5 steps/s, about 14 H100-hours per 256k start, 18 at 320k. One quick test of 40k steps = 2.2 to 3 H100-hours. Plan: one quick test (about 3 H100-hours), then 3 counted starts at 320k (about 55 H100-hours). The data is CPU-only, 3 to 4 hours of wall time before the run.
