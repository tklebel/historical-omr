# Is there a formally verified bar-sum checker, and what should we use instead (2026-12-01)

Question (Ruggero): has anyone encoded music notation rules formally, so rerank and the RL reward can share one verified bar-sum? If not, which is the best complete checker?

## Short answer
- No formally verified checker of measure durations exists in Lean, Coq, Isabelle, Agda, SMT or ASP that we could call on MusicXML or LMX. I found Lean and Agda libraries for music theory, but none has a theorem about voices summing to the bar.
- No widely used library validates measure durations either. music21 reads and repairs. The MusicXML schema cannot express the rule. The closest working checker is the research code of Léo et al. (2025), which is partial and its licence is unconfirmed.
- Best option: one shared Python function over exact fractions, written from a short written spec, tested against a second independent implementation on delinearised MusicXML. The existing parser and rules in `ops/lmx_rewards_145.py` are the base. Lean for the spec core is possible but is not what gets the checker right.

## What exists (per lead)

### Formal / mechanised
| Source | What it formalises | Bar-sum theorem? | Usable on our output? |
|---|---|---|---|
| Prismriver, Lean 4 (arXiv 2606.19936, code https://codeberg.org/aniva/Prismriver) | Pitches, scales, chords, durations as pairs, `MeasuredTime` (bar number + rational offset, negative offset for pickups), parts, DSL with MusicXML export | None found. Proved results are about transposition and dihedral action. First-species counterpoint rules are defined, with the authors saying the proof "remains incomplete". Bar length is a parameter, not derived from a time signature. | No. Export only, no MusicXML import, no tuplets, ties or grace in what I read. Licence not stated in what I read. |
| Music Tools, Agda (Cong and Leo, 2019, https://dl.acm.org/doi/10.1145/3331543.3342578; project page https://prg.is.titech.ac.jp/projects/formalization/dependently-typed-music/) | Counterpoint rules by dependent types | Not seen | No. Only abstracts and the project page read. |
| Counterpoint analysis and synthesis, SMT (Leo, 2022, https://icfp22.sigplan.org/details/farm-2022-papers/2/Demo-Counterpoint-Analysis-and-Synthesis) | Counterpoint rules compiled to SMT | Not seen | No. Pitch rules, not durations. Only the title page was seen. |
| Mezzo, Haskell (Szamozvancev and Gale, 2017, https://dl.acm.org/doi/10.1145/3156695.3122964); Euterpea | Composition rules enforced by types | Not seen | No. Cited by Prismriver; not read. |
| ANTON, answer set programming (arXiv 1006.4948, https://arxiv.org/pdf/1006.4948.pdf) | Renaissance counterpoint in AnsProlog | Rhythm handled with difficulty, no notation validity | No. Search snippets only. |
| Axiomatic Music Theory (Nemati, arXiv 1912.12877) | Pitch and harmony axioms in informal first-order logic, no proof assistant | No measures or voices in what I read | No. |
| 8+8=4 (Karystinaios et al., arXiv 2310.14952) | Duration algebra: two semirings, tuplets as repeat(a, 2/gamma), dots, ties, grace as null duration. Reference implementation inside Partitura. | No. It never states or checks that a bar sums to the meter. My inference: sum of reciprocals in the absolute form gives bar sums, which our exact-fraction code already does. | Arithmetic only. Authors call it "mostly of theoretical interest". Code not checked. |
| plumdrum, SWI-Prolog (https://www.swi-prolog.org/pack/file_details/plumdrum/prolog/humdrum/kern_rules.pl) | Declarative **kern predicates, `metre_to_bar_duration/2` | No checker; building block only | **kern only. Licence not seen. |
| Coq, Isabelle, Alloy, TLA+ | Searched; nothing on notation or measure rules found | none | none. An empty result from search snippets, not an exhaustive survey. |

Lean/Zulip: a 2021 thread mentions an early "LeanMusic" idea (https://leanprover-community.github.io/archive/stream/270676-lean4/topic/formalizing.20music.20theory.html). Not read beyond the snippet.

### Validators and checkers in practice
| Tool | What it checks | Complete? | Licence, language | Callable on LMX/MusicXML |
|---|---|---|---|---|
| MusicXML XSD | Syntax only. Cannot express duration sums. | No | W3C | n/a |
| W3C MusicXML Schematron tests (issue https://github.com/w3c-cg/musicxml/issues/621, tests README https://github.com/w3c-cg/musicxml/blob/gh-pages/tests/README.md) | Use case list names "number of beats in a measure corresponds to the time signature" and "backup/forward don't cross measure boundaries". Only a repeats and jumps rule was implemented as of a July 2026 comment. A comment notes the time signature is "a funny decoration" that works even when wrong. | No duration rule seen | Schematron | Possible later. Not available now. I did not list the `validations/` folder. |
| MEI Schematron | `customizations/` holds XML only, no `.sch`. Verovio has a 2017 idea of a Schematron for Verovio support (https://lists.uni-paderborn.de/pipermail/mei-l/2017/002137.html). | No duration rule found | ECL-2.0 | No |
| Verovio / humlib | I could not confirm any "measure not the right duration" check. `iohumdrum.cpp` read only to the first 40k of 1.08M characters. humlib README lists no check tool. | Unknown | BSD-2 (humlib) | Unverified. To settle: `grep -n "duration" src/iohumdrum.cpp` in a clone. |
| music21 10.5.0 (BSD, Python; I read the installed source and ran it) | See below. Reader that repairs, not a validator. | No | BSD | Yes via MusicXML |
| LilyPond bar check `|` | Doc page returned 404, so nothing read. From general knowledge only: a bar check warns when a bar line falls off the meter. Not verified here. | n/a | GPL | No (wrong format) |
| homr (https://github.com/liebharc/homr, AGPL-3.0) | Passes: rebalance voices, ties, accidentals, stems, beams, tuplets, and shortening whole-bar rests in a pickup. I found no bar-sum check in the two files read. `builder.py`, `tokens.py`, `system_repair.py` unread. | No evidence | AGPL, avoid copying | No |
| OLiMPiC / LMX delinearizer (https://github.com/ufal/olimpic-icdar24, MIT) | The paper and docs state: "the encoding does not enforce measure durations explicitly". `Delinearizer.py` read in full: never compares note sums to the bar. It logs errors for bad tokens and keeps going. `_fractional_measure_duration` only sizes whole-bar rests. Probable crash bug (not run): a token before the first `measure` calls the error helper with a string. | No | MIT | Yes, but it is a decoder, not a checker |
| Detecting Notational Errors in Digital Music Scores (Léo, Audebert, Jacquemard, TENOR 2025, arXiv 2510.02746, code https://github.com/leleogere/detecting-notational-errors-in-digital-music-scores) | Closest to what we need. Per element: `type`+`dot`+`time-modification` vs `duration`. Backup/forward must decompose into rests. Per bar a token state machine: all voices complete and in sync at a bar; overflow only is an error (shorter bars allowed for pickups); chord members share duration; tuplets must fit the remaining voice; rest/chord rules. | Partial: no grace chords, no nested tuplets, tie guard unconfirmed, two-part scores unsupported. About 40% of 235 scores flagged, causes mostly bad `divisions` rounding and invisible MIDI-only notes. No precision or recall reported. | Python on Partitura. Licence not checked. | MusicXML only. Our LMX would first go through the delinearizer. |

### OMR work that uses bar durations in decoding
- Xu, Li, Hou (arXiv 2604.20522): voice and tick consistency by a learned search policy with hand-weighted losses, not a formal rule set. Perfect-measure rate on 5,317 LilyPond measures: greedy 50.54%, equations 65.94%, BeadSolver 83.04%. The authors say "score regulation still lacks a universal rule standard". No licence seen.
- Transcoda (arXiv 2605.10835, code https://github.com/btrkeks/transcoda): grammar (GBNF through xgrammar) plus a logits processor for spine count and line width. It does not enforce bar sums at decode time. Bar arithmetic is used only to filter training files. Effect of constrained decoding on error is negligible to small.
- Cecilia (arXiv 2611.27465): grammar-prefix candidate selection by whether the output compiles to MusicXML. No bar-sum rule described in the part I read.
- Calvo-Zaragoza and Ríos-Vila style syntax work: searched, no paper found that enforces bar sums. Not exhaustive.

## music21: what I measured
Read in the installed source `music21/musicxml/xmlToM21.py` (`adjustTimeAttributesFromMeasure`, lines 2211-2330) and `music21/stream/base.py` (`isWellFormedNotation` line 9990, `barDurationProportion` line 13188). Ran five tiny crafted MusicXML files (script in the session scratchpad).
- `isWellFormedNotation()` is structural only: measures exist and notes sit inside measures or voices. It never looks at durations. It returned True on an over-full bar and a short bar.
- `Measure.barDurationProportion()` is `highestTime / barDuration`: the latest end over all elements, not a per-voice sum. A short voice hides behind a full voice. An over-full bar gave 1.125 with no warning.
- The importer decides repairs itself: an over-full bar is "assumed intended" if it overshoots by more than half a quarter or by a multiple of 1/16 or 1/12 of a quarter; otherwise it warns and clips. A first short bar becomes an anacrusis. A short bar after a short bar becomes a pickup. An empty bar becomes a whole-bar rest. A tolerant reader cannot be a strict reward.
- Staves become separate `PartStaff` parts, so the per-staff view is natural but cross-staff voices are split.
- Speed: about 0.02 s for a one-bar file. No timing on real scores, so I cannot say whether a full RL loop is affordable.
- My own tuplet test case was malformed, so I have no clean result on tuplets in music21.

## Recommendation

(a) Formally verified checker: no. Evidence: no Lean/Coq/Isabelle/Agda/SMT/ASP artefact with a measure-duration theorem found; Prismriver is the nearest and has none; the LMX paper itself says durations are not enforced. The search was by web search and short fetches, not a systematic survey. Pitch and counterpoint rules are formalised; rhythm and layout validity are not.

(b) Best existing library: none gives us per-voice, per-staff bar sums with backup/forward, grace, tuplets and pickups.
- music21 is the wrong tool for a reward: it repairs, and `highestTime` hides a short voice. Exact call, if used only as an oracle for staff-level totals: `s = converter.parse(path)`, then for each `PartStaff` measure `m.barDurationProportion()`. Known failures: short voices hidden, silent acceptance of over-full bars, pickup guessing.
- The Léo et al. code is the most complete published rule set (bar-synchronised voices, chords, tuplets), so it is the best independent second implementation to compare against. Check its licence before copying anything, and it takes MusicXML, not LMX.
- For the shared function itself, the base is our parser in `ops/lmx_rewards_145.py` (exact `Fraction`, handles forward, grace, chord, whole-bar rest, dotted tuplets). The two implementations disagree today in these ways (read in `ops/lmx_rewards_145.py` `bar_sum` and `ops/beam_rerank.py` `tim_share`):
  - Alina's `bar_sum` skips the first and last bars (`ms[1:-1]`) and is a hard count of violations (overfull if any voice is longer than the bar, underfull if any staff's fullest voice is short).
  - Tim's `tim_share` includes all bars, is a share (valid bars over all bars), accepts a short first bar as a pickup, and demands every staff equal the bar.
  - Neither handles a pickup in the middle, ties across bars, or a measure by measure change of time signature beyond "the one in force".
  - Per `docs/reviews/barsum_measure_1124.md`, the rule fails on about 6% of true-answer measures (voices that are partial by design), so any checker needs the reward to count differences from the ground truth, or an allowance for partial voices, not a bare pass/fail.

(c) Small formal specification (what the two colleagues could both implement):
1. A measure has a bar length B, the time signature in force, as an exact rational of a whole note (a mid-line change takes effect at the next measure start).
2. The duration of a note or rest is `base * (2 - 2^-dots) * (normal/actual)` for a tuplet ratio, exact `Fraction`, never float.
3. A chord member after the first adds nothing: all notes of a chord share a duration and count once.
4. A grace note adds 0 to its voice.
5. A `forward` of d adds d to its voice, as an invisible rest. A `backup` of d subtracts d from the running time and may not take the cursor below the bar start.
6. A voice's length in a bar is its sum under rules 2-5. A whole-bar rest counts as B.
7. Each voice (and each staff via the fullest voice of that staff, as in `staff_lengths`) must have length at most B; none may overrun.
8. A staff is complete when its voices cover B; a staff missing time is "underfull".
9. Exception: the first bar of a line may be shorter than B if all its staves agree (pickup), and the last bar of a piece may be short.
10. Ties across a barline and tuplets spanning bars are checked by the next bar not carrying a tie stop with no open tie start (a separate rule, not a bar sum).
The score the RL reward and the rerank both read is the fraction of bars passing rules 6-9 (or a count of violations). One shared function with one unit-test file would remove the difference between colleagues.

Lean 4: writing rules 1-9 over a small abstract event list, with rationals from Mathlib, and proving a few properties (the sum is additive under concatenation of bars, a tuplet of n notes of ratio a/b sums as expected, bar-complete implies underfull and overfull are false, a pickup rule is monotone) is plausible in a day by someone who knows Lean and Mathlib. Lean is not installed on this machine and I did not try it, so this is an estimate. It would not give a verified checker of our Python or of the real LMX token stream: the parse of `<backup>`, `<forward>`, `chord` and `grace` tokens is where the 6% disagreement and the bugs live, and a Lean proof says nothing about the Python port. A useful middle step that is realistic and checkable today is `z3-solver` (already in the venv): state rules 1-9 in two forms and ask Z3 for a counterexample for bounded sequences, or just differential test the two Python implementations on random token sequences against the delinearised MusicXML. I did not try either.

## What I read and how
- Read in full, as arXiv HTML text (the PDF fetch returned binary): 8+8=4 (2310.14952), the LMX paper (2403.13763), Xu et al. (2604.20522, main text; appendices by summary), `Delinearizer.py` and `LmxFile.py`.
- Read the first part verbatim, the rest by tool summary: Prismriver (about 44% verbatim; Reservoir page and Codeberg repo not reached, so no stars, last commit, or licence), Léo et al. 2510.02746 (sections 1-4.2.2 verbatim, appendix B not read), Transcoda and Cecilia (first about 40k characters verbatim; appendices and the last part of Cecilia not read).
- Read directly myself: installed music21 10.5.0 source, `ops/lmx_rewards_145.py`, `ops/beam_rerank.py`, `docs/reviews/barsum_measure_1124.md`, and a five-case run of music21.
- Skimmed from search snippets or titles only: ANTON, Music Tools, Counterpoint-SMT, Mezzo, Axiomatic Music Theory (full text read but only to the middle), the Lean Zulip thread, the Verovio and MEI Schematron lead.
- Failed or unread: LilyPond bar-check docs (404), Verovio `iohumdrum.cpp` beyond 40k, humlib `cli/` tools (`rid`, `ridx`, `hmx`), homr `builder.py`, W3C `tests/validations/` folder, licences of Léo et al., Xu et al., Transcoda, Cecilia code.

VERDICT: No formally verified bar-sum checker exists, music21 is a repairing reader and a poor reward, so adopt one exact-fraction function from the written ten-rule spec (starting from `ops/lmx_rewards_145.py`) with the Léo et al. code as an independent cross-check, and treat a Lean proof of the spec core as a nice-to-have that would not verify the Python.
