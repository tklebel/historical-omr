# Multi-part targets (kern_mp, lmx_mp)

Status: **working definition, 2026-11-01, to be confirmed.** docs/PLAN_v2.md does not define a target for scores with more than one
part or staff group, and Ruggero has not either. This is what `ops/convert_multipart.py` does today, so that other code can be written
against it. Nothing here changes `kern/`, `lmx/`, `results.jsonl`, `summary.json` or the vocabularies.

Run: `.venv/bin/python ops/convert_sources.py <source id> --multipart` (one source) or `.venv/bin/python ops/convert_all.py --multipart`
(all, systemd units `omr-mp-<n>`, same limits as the first run). Input is `data/converted/<id>/xml/*.musicxml` only; a source without it is
reported `unsupported` and nothing is made. Output per source: `kern_mp/<name>.ekern`, `lmx_mp/<name>.lmx`, `results_mp.jsonl`,
`summary_mp.json`. Resume = run the same command again (finished inputs are skipped; `--retry-failed` redoes failures).

## kern_mp: any number of spines

- `musicxml2hum` (humlib, 60 s limit) runs on every file; nothing is refused beforehand. All `**kern` spines it writes are kept, left to right as
  written (1, 2, 3, ...); other spine types are dropped. Header = `**ekern_1.0` once per kept spine. Records are rewritten exactly as in
  `train/kern_target.humdrum_to_ekern` (same note token order, `<b>`/`<t>`/`<s>` structure for `train_smt.tokens`). What is not carried over
  from that function: the check that the treble spine is not left of the bass spine (no meaning with 1 or 3+ spines).
- Spines are the staves musicxml2hum finds, in its order. There is no part marker and no instrument label, so a 4-spine file does not say
  which spine is which instrument.
- `.krn` sources: the original `.krn` goes through the same function (no musicxml2hum round trip), as in convert_sources.
- Two repairs to make musicxml2hum run at all, both reported in the row:
  - It segfaults on any `<note>` without `<voice>` (found by bisection; ABC/GABC/MIDI/music21 exports omit it). Such notes get `<voice>1</voice>`
    in a temporary copy (`kern_voices_added` = how many). The xml in `xml/` is not changed.
  - A crash costs ~4 s through the host crash reporter (apport), serialised. `ops/crash_exit.c` (built to `data/tools/crash_exit.so`, preloaded
    into musicxml2hum only) turns a crash signal into exit status 128+signal. Reason in the row: `musicxml2hum crashed (signal N)`.
- Failure reasons are kept as reported: crash/abort (with the C++ message), exit code, timeout, `0 kern spines`, `spine count mismatch`, `no note data`.
- Limits: no round trip to MusicXML was tested here (another worker builds it). Spines are not paired with parts. Very wide scores give very long
  lines; no length cut is applied (that is a training-time rule). Tokens outside `train/vocab_bekern.json` are counted per row (`kern_oov`,
  `kern_oov_top`), not mapped; the vocabulary is not edited (typical: `*clefGv2`, `*clefC3`, unusual `*M..` meters, durations like `1024`).
  `<unk>` will stand for them at training time.

## lmx_mp: scores without a piano part

- Piano part found by the `lmx` package (same rule as the first run) -> that part only (`lmx_mode` = `piano`).
- Otherwise (no piano part, or no `instrument-name` to tell): one part -> that part (`single`); several parts -> **all parts in file order**
  (`all_parts`). The `lmx` package linearises one part per call and has no part marker (checked: no such token in `lmx/linearization/vocabulary.py`,
  and `python -m lmx linearize` takes the piano part or the first one). So the parts are **concatenated with nothing between them**: part 1
  (starts `measure ...`, with its own clef/key/time tokens), then part 2, and so on. The boundary is only visible by the repeated clef/key/time at
  the next `measure`; `lmx_part_tokens` in the row gives the exact length of each part so the boundary can be recovered. If one part fails (e.g. a
  token not in the lmx vocabulary) the whole file fails; no partial output.
- A score with a piano part plus other parts (voice + piano) is linearised as the piano part only, as before.
- Repair: a `<key>` without `<fifths>` (SymbTr and other makam/ethnic exports write `key-step`/`key-alter` pairs) made lmx crash with
  `AttributeError: 'NoneType' object has no attribute 'text'`, which was the cause of the SymbTr (github.com-91a782ab) failures. A standard
  signature (F C G D A E B all sharp, or B E A D G C F all flat, from the start of that order) becomes `<fifths>n</fifths>`; anything else (e.g.
  microtonal alterations) cannot be written as fifths and that `<key>` is removed (no key token). Counts: `keys_repaired`, `keys_removed`. This is
  done on the in-memory tree inside this module; the lmx package is not edited.
- Limits: the lmx vocabulary itself still rejects what it cannot write, and those files stay failures: microtonal accidentals (`quarter-flat`,
  `quarter-sharp`, which most SymbTr pieces use), `beats:` above 16, tuplet ratios it does not know. Allowing unknown tokens to be dropped
  (`fail_on_unknown_tokens=False`) would change pitches silently, so it is not done. More than 3 staves in one part, non-partwise scores:
  failure. Tokens outside `train/vocab_lmx.json` are counted per row (`lmx_oov`, `lmx_oov_top`), e.g. `clef:C3`, `clef:C4`.
- Time limit 120 s per file.

## Row fields (`results_mp.jsonl`)

`input, route, sha256, n_measures, n_parts, kern_ok, kern_spines, kern_tokens, kern_oov, kern_oov_top, kern_reason, kern_voices_added, lmx_ok,
lmx_mode, lmx_tokens, lmx_part_tokens, lmx_oov, lmx_oov_top, lmx_reason, keys_repaired, keys_removed, status, reason`.
status = `ok` (both), `kern_only`, `lmx_only`, `failed`, `unreadable`. Tokens: kern = `train_smt.tokens` (copy in convert_sources checked equal on 185
outputs), lmx = whitespace tokens.

Tests: `.venv/bin/python -m pytest tests/test_convert_multipart.py` (4 cases, each shown failing once by a deliberate break).
