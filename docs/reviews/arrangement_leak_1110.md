# Arrangement leak probe (ledger T64, D-2026-11-10-e item 3), 2026-11-10

Worker report, unaudited. Question: how well does the leak chain (v1, v2, v1b, work key) catch other versions of eval works that sit in the no-dedup PDMX pool?

caught: 2 of 3

M is 3, not 50. I searched 221 eval works and only 3 have a hand-verified other version in the 182,842-score one-part pool (the 182,845 of D-2026-11-10-e minus the 3 rows the work key removes at selection, `pool_counts.json` below). The 50-work target cannot be met by title and composer search: the eval works are mostly obscure OpenScore Lieder, CollabScore pieces and quartets, PDMX is MuseScore.com uploads, and the multi-track versions (voice plus piano) are outside the one-part pool. To still get a measurement on 50 works I planted transformed eval lines (Table 3, 50 eval pages); that tests the transformations, not real arrangements.

## What was done

1. Eval works (221): the 180 OLiMPiC-scanned songs of data/eval/olimpic-scanned/manifest.jsonl (tuning 100, confirm 80), the 10 works of openscore-lieder-camera, the 7 of openscore-quartets-camera, and the 24 CollabScore works (eval/eval_works.jsonl). Sampling rule: none needed, all 221 are searched; the only seeded choice is the order and cap for rendering, md5("0"+work id+mxl) (not reached: 11 versions, no cap hit). The 309 musicorpus-test pages (Catalan manuscripts, 43 works with page-long titles) were not searched.
2. Pool: ops/render_lines.select_scores logic copied without the deduplication filter (ops/arrangement_probe/find_versions.py); counts check against D-2026-11-10-e. Candidates: composer surname (firewall.keys.surname) found in PDMX composer, artist or title, and difflib ratio >= 0.75 between the bare titles or all distinctive words contained; second pass title-only with >= 3 distinctive words; third looser pass (ratio >= 0.5 or one shared distinctive word, ops/arrangement_probe/loose_pass.py). I read the candidates and decided each by title, composer, bars, key and first pitches (Table 0). Search recall is limited to titles in the same language: a song under a translated title is not found, so M is a lower bound.
3. Lines: the hand-verified versions were rendered with the builder's own process_score (ops/render_lines.py imported, unchanged), both renderers, note threshold 29, into data/datasets/arrangement-leak-probe (scratch). The builder drops systems with fewer than 29 notes, which removes most lines of the short Wiegenlied copies before the chain sees them. The chain was run as ops/chain_render_lines.sh does after its build step: train/leak_check_lines.py (v1), ops/leak_check_lines_v2.py --merge, ops/leak_check_lines_v1b.py --merge, firewall/leak_record.py, 6 workers, under systemd-run MemoryMax=16G (ops/arrangement_probe/assemble_and_chain.sh, log out/chain.log). The work key is applied at selection (render_lines.select_scores), not per line; it is read from the pool listing.
4. Planted lines: 50 OLiMPiC-scanned eval pages (tuning and confirm; one system each) chosen by md5("0"+page id) order, each turned into one line per group through the builder's label_system (MusicXML to ekern). Transposition is exact on the MusicXML (pitches respelled, key signature moved), rhythm changes are on the ekern. Worked example for page o1117 (ident, +2, halved): ops/arrangement_probe/out/planted_example.txt; key signature `*k[b-e-a-]` becomes `*k[b-]`, G becomes A, 16th durations become 32nd. A 'top part only' group could not be built: the eval answers hold one score-part.

## Result in words

- Real versions: 3 of 11 verified versions (27%) have a line the chain excludes; 8 of 11 (73%) pass. Per line: 10 of 67 builder lines are matched, 57 pass. Per work: Danse macabre caught (both versions), Ave Maria caught through one of two versions (the 26-bar two-part copy; the 28-bar one-part copy passes), Brahms Wiegenlied (Op.49 No.4, in the camera Lieder set) not caught: 7 versions, 5 gave lines, none matched. v1 and v2 matched the same 10 lines; v1b matched none (it judges only the short lines v1 cannot judge).
- The work key removed none of the 11 verified versions at selection (they are in the pool by definition). Over the whole PDMX listing it removed 3 one-part rows: two false (Dichterliebe "Summer Rain", a pop piece) and one 'Berceuse de Brahms' I could not confirm as a version. Reason seen in the data: the Wiegenlied copies carry the composer text "Johannes Brahms (Op.49 No.4 1868)", from which firewall.keys.surname returns "1868"; the OLiMPiC eval keys use the set title ("Op.52" for Ave Maria), and the PDMX title "Ave Maria" has no opus number.
- 5 of the 11 versions are in the deduplicated 42,409 pool as well (Table 4), so the dedup curve already holds them: Lullaby (Brahms, not caught), both Ave Maria (one caught), both Danse macabre (caught). The other six (the Wiegenlied copies) are removed by dedup.
- Planted lines (Table 3): the chain is blind to the key and to the rhythm. +2 semitones, +7 semitones (another key) and halved rhythm give exactly the same numbers as the unchanged line, and doubled rhythm too. It errs toward exclusion for those changes: nothing transposed or retimed slipped through that the unchanged line did not. What passes is 2 of 50 unchanged eval lines (o0226, o2411; both multi-spine lines with `*^` splits; I did not find why, the eval pages are in eval_grams.json), so even an exact copy escapes about 4% of the time (n=1 build, 50 lines). v1b matches only 5 of 50 per group because the lines are long and v1 judges them.
- Which side it errs on: for transposition and rhythm, safe (excludes). For re-arrangement (other voicing, texture, melody-only, different part split) it errs the other way: the Brahms Wiegenlied copies, the 28-bar Ave Maria and the Lullaby carry the same tune in another layout and pass. The chain compares interval 6-grams of the melodic lines and 16-interval runs, so it needs the same melodic line cut the same way in both scores.

## What it means for the 512k no-dedup set (INFERRED, not measured at that size)

- Prevalence is small: 11 verified versions among 182,842 scores for 221 eval works, 57 uncaught lines of 67; scaled to a 512k-line set drawn from nearly the whole pool the same 11 versions give about 57 lines, 0.011% of the lines. That is a lower bound because title search misses translated titles and other spellings; recall of the search was not measured.
- The chain does not make the no-dedup pool arrangement-safe in principle (73% of the versions found pass), but the number of such lines found is tiny. D-2026-11-10-e item 3 condition ("the chain misses many arrangements, the no-dedup series is then not run") is not met in count of lines and is met in share of versions. The decision is the Manager's; I did not take it.
- Cheap hardening if the series is run: drop pool scores whose PDMX title or song name word-matches an eval title for the same composer or has no composer and matches by title (the 11 found here would go), and fix surname() for composer fields that end in a year or parenthesis. Both would be new code; none was written.
- Not tested: multi-track PDMX versions (outside the one-part pool), versions in other source sets (humdrum, IMSLP-derived), and arrangements of the musicorpus-test works.

## Tables (pasted from tool output)

### Table 0: hand review of candidate versions (out/versions_hand.tsv; verdict 'version' or 'discard' with the reason)

| work | PDMX title | PDMX composer | bars | key (sharps) | time | verdict | reason |
|---|---|---|---|---|---|---|---|
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | -3 | 3/4 | version | title Wiegenlied, composer Brahms (Op.49 No.4 in composer field), 17 bars, 3/4; key differs by copy |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | 1 | 3/4 | version | title Wiegenlied, composer Brahms (Op.49 No.4 in composer field), 17 bars, 3/4; key differs by copy |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | 1 | 3/4 | version | title Wiegenlied, composer Brahms (Op.49 No.4 in composer field), 17 bars, 3/4; key differs by copy |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | -3 | 3/4 | version | title Wiegenlied, composer Brahms (Op.49 No.4 in composer field), 17 bars, 3/4; key differs by copy |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | -1 | 3/4 | version | title Wiegenlied, composer Brahms (Op.49 No.4 in composer field), 17 bars, 3/4; key differs by copy |
| brahms_wiegenlied_op49_4 | Wiegenlied Jig | Johannes Brahms (Op.49 No.4 18 | 17 | 1 | 6/8 | version | Wiegenlied Jig: same tune, 6/8 rhythm (rhythm variant) |
| brahms_wiegenlied_op49_4 | LULLABY (Brahms) - Johannes Brahms | NA | 17 | -5 | 3/4 | version | LULLABY (Brahms), 17 bars, 3/4, key Db, 2 parts; PDMX group title 5 Lieder Op.49 |
| brahms_wiegenlied_op49_4 | Berceuse de Brahms | J. Brahms | 19 | 1 | 3/4 | discard | Berceuse de Brahms: 19 bars, first pitches do not follow the Wiegenlied; already work-key excluded; not counted |
| schubert_ave_maria_d839 | Ave Maria | Schubert | 28 | -2 | 4/4 | version | Ave Maria, Schubert, 28 bars, Bb |
| schubert_ave_maria_d839 | Ave Maria | Franz Schubert | 26 | -2 | 4/4 | version | Ave Maria D.839, Franz Schubert, 26 bars, Bb |
| saint_saens_danse_macabre | Danse Macabre | Camille Saint-Saëns | 113 | -2 | 3/4 | version | Danse Macabre, Camille Saint-Saens, 113 bars, 527 notes |
| saint_saens_danse_macabre | La danse macabre - melodía | Transcripción: Dario R. Hernán | 113 |  |  | version | La danse macabre melodia, transcription of the same piece, 113 bars, 531 notes |
| saint_saens_danse_macabre | Danse Bacchanale-VC | Saint-Saëns | 388 | -1 | 4/4 | discard | Danse Bacchanale (Samson et Dalila): other piece |
| beach_year_spring | Beach Spring | NA | 44 | 2 | 3/2 | discard | Beach Spring: composer NA, eval pages of that file are Op.44 No.3 not the Spring song; cannot confirm |
| barnby_beggar_maid | Barnby in A minor | J Barnby | 14 | 0 | 4/4 | discard | Barnby in A minor: cannot confirm it is The Beggar Maid |
| beethoven_op18_1 | Beethoven Rasumovsky Quartet I:iii Adagi | Beethoven | 86 |  |  | discard | Rasumovsky Op.59 No.1 Adagio arr. guitar: other quartet |

### Table 1: every hand-verified version, lines the builder produced and which rule excluded them

| work | PDMX title | PDMX composer | key (sharps) | bars | builder lines | work key at selection | v1 | v2 | v1b match | cannot judge | any match | version caught |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | -3 | 17 | 0 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 1 | 17 | 1 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 1 | 17 | 1 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | -3 | 17 | 0 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | -1 | 17 | 1 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied Jig | Johannes Brahms (Op.49 No.4 18 | 1 | 17 | 1 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | LULLABY (Brahms) - Johannes Brahms | NA | -5 | 17 | 4 | no | 0 | 0 | 0 | 0 | 0 | NO |
| schubert_ave_maria_d839 | Ave Maria | Schubert | -2 | 28 | 15 | no | 0 | 0 | 0 | 0 | 0 | NO |
| schubert_ave_maria_d839 | Ave Maria | Franz Schubert | -2 | 26 | 16 | no | 4 | 4 | 0 | 0 | 4 | yes |
| saint_saens_danse_macabre | Danse Macabre | Camille Saint-Saëns | -2 | 113 | 16 | no | 4 | 4 | 0 | 0 | 4 | yes |
| saint_saens_danse_macabre | La danse macabre - melodía | Transcripción: Dario R. Hernán |  | 113 | 12 | no | 2 | 2 | 0 | 0 | 2 | yes |

### Table 2: per eval work (M = works with at least one verified version)

| eval work | versions | with builder lines | versions caught | caught by work key at selection | work caught (any version) |
|---|---|---|---|---|---|
| brahms_wiegenlied_op49_4 | 7 | 5 | 0 | 0 | NO |
| schubert_ave_maria_d839 | 2 | 2 | 1 | 0 | yes |
| saint_saens_danse_macabre | 2 | 2 | 2 | 0 | yes |

caught: 2 of 3

per rule, works with at least one version line excluded by that rule: {"v1": 2, "v2": 2, "v1b": 0, "any line rule": 2}; works with a version excluded by the work key at selection: 0 of 3

versions: 11 verified, 9 gave at least one builder line, 3 caught (work key or a line); lines: 67 produced, matched by v1 10, v2 10, v1b 0, any rule 10, dropped as cannot judge 0

### Table 3: planted eval lines (50 OLiMPiC-scanned eval pages, one line per group per page)

| group | what was done | lines | v1 | v2 | v1b match | any match | cannot judge (dropped, no match) | passes the chain |
|---|---|---|---|---|---|---|---|---|
| ident | eval answer unchanged (control) | 50 | 48 | 48 | 5 | 48 | 0 | 2 |
| p2 | transposed up 2 semitones | 50 | 48 | 48 | 5 | 48 | 0 | 2 |
| p7 | transposed up 7 semitones (another key) | 50 | 48 | 48 | 5 | 48 | 0 | 2 |
| half | rhythm halved (durations x 1/2) | 50 | 48 | 48 | 5 | 48 | 0 | 2 |
| dbl | rhythm doubled (durations x 2) | 44 | 43 | 43 | 5 | 43 | 0 | 1 |

planted lines that PASS the chain (id, notes in line):
- planted/ident/o0226 (31 notes)
- planted/p2/o0226 (31 notes)
- planted/p7/o0226 (31 notes)
- planted/half/o0226 (31 notes)
- planted/ident/o2411 (53 notes)
- planted/p2/o2411 (53 notes)
- planted/p7/o2411 (53 notes)
- planted/half/o2411 (53 notes)
- planted/dbl/o2411 (53 notes)


### Table 4: which verified versions are in the deduplicated pool (out/dedup_flags.log)

```
brahms_wiegenlied_op49_4 M5i1Pzdp.mxl deduplicated=False
brahms_wiegenlied_op49_4 fsS7bMra.mxl deduplicated=False
brahms_wiegenlied_op49_4 EdFtBjUK.mxl deduplicated=False
brahms_wiegenlied_op49_4 8JPtyPYT.mxl deduplicated=False
brahms_wiegenlied_op49_4 XenZZpD5.mxl deduplicated=False
brahms_wiegenlied_op49_4 QeSPWDHE.mxl deduplicated=False
brahms_wiegenlied_op49_4 f2oUvzLm.mxl deduplicated=True
schubert_ave_maria_d839 jjwwRLqd.mxl deduplicated=True
schubert_ave_maria_d839 ujs4Li1m.mxl deduplicated=True
saint_saens_danse_macabre 824fSEPD.mxl deduplicated=True
saint_saens_danse_macabre cUDvGhaL.mxl deduplicated=True
in the deduplicated pool: 5 of 11
```

### Pool counts (out/pool_counts.json)

```
{
 "pdmx_rows": 254077,
 "tracks_ok": 188113,
 "excluded_eval_work": 3,
 "pool_no_dedup_after_wk": 182842,
 "dedup_flag_true_in_pool": 42409,
 "dropped_license_or_invalid": 5268
}
```

### Planted report (data/datasets/arrangement-leak-probe/planted_report.json)

```
{
 "pages_tried": 50,
 "pages_used": 50,
 "rows_by_group": {
  "ident": 50,
  "p2": 50,
  "p7": 50,
  "top": 0,
  "half": 50,
  "dbl": 44
 },
 "rejected": {}
}
```

## Files

ops/arrangement_probe/ (find_versions.py, loose_pass.py, composer_counts.py, evidence.py, render_versions.py, plant.py, assemble_and_chain.sh, analyze.py, dedup_flags.py; outputs in out/); scratch set data/datasets/arrangement-leak-probe (train.jsonl 311 rows, leak_check*.json). No existing file was edited; no commit.
