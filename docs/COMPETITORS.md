# COMPETITORS — the largest existing music datasets, measured

Grid: `data/sweep/competitors` (57 cells, `pi-grid.py`, engines liquid/local*). Status at
2026-10-28T17:13Z: **cells 57, accepted 44, failed 13, pending 0**, 278 attempts.
Written 2026-10-30 by the caretaker worker `omr-competitors-writeup` from the accepted TSVs in
`data/sweep/competitors/out/`; the session's STATE.md precondition ("spot-check competitors rows
when the retry ends") was met and this is its next written step.

Every number below is relayed verbatim from the cell's own output file. The count unit is the
dataset's own (`pairs` = image+transcription pair, `scores`/`files` = symbolic or MIDI file,
`pages` = scanned page). Four columns were asked for: `omr_pairs`, `symbolic`, `scans_only`,
`midi`. Rows are sorted by count within each column. The `cell` column names the accepted cell so
each row can be traced back to its evidence and its `count_url` in `data/polite/probe_log.jsonl`.

## omr_pairs — scanned/rendered pages WITH a symbolic transcription

| dataset | count | unit | licence | year | cell |
|---|---:|---|---|---:|---|
| DeepScores V2 | 255,385 | pairs | unknown | 2020 | c04-omr-DeepScores-V2 |
| PrIMuS | 87,678 | pairs | unspecified | 2018 | c05-omr-PrIMuS |
| Camera-PrIMuS | 87,678 | pairs | CC BY 4.0 | 2018 | c06-omr-Camera-PrIMuS |
| GrandStaff | 53,882 | pairs | MIT (dataset card) / CC BY-SA 4.0 (paper) | 2024 | c00-omr-GrandStaff, LARGEST-omr_pairs |
| OLiMPiC | 17,945 | pairs | CC BY-SA | 2024 | c02-omr-OLiMPiC |
| DoReMi | 6,432 | pages | not specified | 2021 | c03-omr-DoReMi |
| Lieder-OpenScore | 3,867 | pairs | CC0 | 2025 | c09-omr-Lieder-OpenScore-scanned |
| fp-GrandStaff | 688 | pairs | MIT | 2024 | c01-omr-fp-GrandStaff |
| BNF Gallica OMR | 199 | pairs | CC BY-NC-SA 4.0 | 2026 | c15-omr-BNF-Gallica-OMR |
| MUSCIMA++ (= "MUSCIMA") | 140 | pairs | CC-BY-NC-SA 4.0 | 2017 | c07-omr-MUSCIMA, c11-omr-MUSCIMA |
| Polish Scores | 112 | pairs | other (see-praig-upstream) | 2026 | c13-omr-Polish-Scores |

Largest: **DeepScores V2, 255,385 pairs** (Zenodo record 4012193). Note that the
`LARGEST-omr_pairs` cell itself answered **GrandStaff (53,882)**, which is 4.7x smaller than
DeepScores V2 in the same table — see "What the spot-check contradicted" below.

## symbolic — scores as data

| dataset | count | unit | licence | year | cell |
|---|---:|---|---|---:|---|
| PDMX | 254,077 | scores | CC-0 / Public Domain | 2024 | c17-sym-PDMX, c26-sym-MusicXML-corpora-on-Zenodo |
| PDMX (no_license_conflict subset) | 222,856 | scores | Public Domain | 2024 | c23-sym-MuseScore-com-derived-datasets |
| Lakh Pianoroll Dataset | 174,154 | scores | CC BY 4.0 | 2018 | c30-sym-Lakh-Pianoroll-MusicXML-conversions |
| CPDL | 27,800 | scores | open-source license (various) | 1998 | c21-sym-CPDL |
| GiantMIDI-Piano | 10,855 | files | CC BY 4.0 | 2020 | c24-sym-GiantMIDI-Piano-scores |
| Wikifonia | 6,675 | scores | MIT | 2021 | c31-sym-Wikifonia |
| Essen folksong collection | 6,255 | scores | custom (nonexclusive academic use) | 2024 | c29-sym-Essen-folksong-collection |
| KernScores (Humdrum) | 2,500 | scores | unspecified | 2019 | c18-sym-KernScores-Humdrum |
| Mutopia Project | 2,124 | scores | CC BY-SA / CC BY / PD | 2000 | c20-sym-Mutopia, LARGEST-symbolic |
| Josquin Research Project | 1,300 | scores | CC-BY-NC 4.0 | 2010 | c25-sym-Josquin-Research-Project |
| Nottingham Music Database | 1,037 | scores | not specified | 2003 | c27-sym-ABC-notation-corpora-thesession-abc- |
| OpenScore | 116 | scores | CC0 | 2026 | c19-sym-OpenScore |

Largest: **PDMX, 254,077 scores**. The `LARGEST-symbolic` cell itself answered
**Mutopia (2,124)**, which is not even the largest by an order of magnitude — see below.

## scans_only — score scans without transcription

| dataset | count | unit | licence | year | cell |
|---|---:|---|---|---:|---|
| IMSLP (Petrucci Music Library) | 885,000 | scores | CC BY-SA 4.0 (site licence) | 2006 | c32-sca-IMSLP |
| Biblioteca Nacional de España | 300,000 | pages | unspecified | 2021 | c39-sca-Biblioteca-Nacional-de-Espana-music |
| RISM digitised incipits and scans | 193,000 | pages | unspecified | 2023 | c38-sca-RISM-digitised-incipits-and-scans |
| DIAMM (Digital Image Archive of Medieval Music) | 67,634 | pages | rights agreements, research/non-commercial | 1998 | c43-sca-Bibliotheca-Augusta-DIAMM |
| BSB Munich music digitisation | 0 | pages | CC0 | 2022 | c35-sca-BSB-Munich-music-digitisation |
| Europeana music scores | 0 | pages | varies | 2008 | c37-sca-Europeana-music-scores |
| British Library Music Collections | 0 | pages | Open Data Institute licence | 2024 | c40-sca-British-Library-music-collections |
| Hathitrust music scores | 0 | pages | various | 2008 | c44-sca-Hathitrust-music-scores |

**The `scans_only` column is the weakest in the table.** Only four of eight rows carry a number,
and the `LARGEST-scans_only` cell failed outright. The four `0` rows are honest placeholders (the
worker found no count and said so), not measurements. IMSLP's 885,000 is its own live homepage
counter of score PDFs, not a page count.

## midi — MIDI files (reference column)

| dataset | count | unit | licence | year | cell |
|---|---:|---|---|---:|---|
| GigaMIDI | 2,100,000 | files | CC BY-NC 4.0 | 2025 | c46-mid-GigaMIDI, c52-mid-...-SymphonyNet |
| Aria-MIDI | 1,186,253 | files | CC-BY-NC-SA 4.0 | 2025 | c48-mid-Aria-MIDI, LARGEST-midi |
| Los Angeles MIDI Dataset | 1,000,000 | files | CC-BY-NC-SA 4.0 | 2022 | c51-mid-Los-Angeles-MIDI-Dataset |
| MetaMIDI | 436,631 | files | unspecified | 2021 | c50-mid-MetaMIDI, c52-mid-... |
| Lakh MIDI | 176,581 | files | CC-BY 4.0 | 2016 | c47-mid-Lakh-MIDI, c49-mid-MAESTRO, c52 |
| GiantMIDI-Piano | 10,855 | files | unspecified | 2020 | c52-mid-... |
| MAESTRO | 1,282 | files | CC BY-NC-SA 4.0 | 2019 | c52-mid-... |

Largest: **GigaMIDI, ~2.1 million files** ("over 2.1 million", rounded to 2,100,000 in the row).
`LARGEST-midi` answered Aria-MIDI (1,186,253), which is the second-largest, not the largest — a
third LARGEST cell that does not agree with its own column (GigaMIDI, 2.1M, sits in the same table).

## The 13 failed cells — why

Categorised from the final attempt of each cell in `data/sweep/competitors/ledger.jsonl`
(`verdict: rejected`, `reasons` verbatim in quotes):

| reason | cells | detail |
|---|---|---|
| engine 404 — `local4-engine` does not exist | c12 AudioLabs MuseScore, c14 SEILS/Mensural Capitan, c36 Gallica music scores, c41 Sibley Eastman | `rc 3`, `secs 1`: "model error: 404: The model `local4-engine` does not exist". A missing engine, not a missing count — nothing was ever fetched for these four. |
| count_url not fetched with 200 | c34 Library of Congress, c42 Digital Library of Mensural Sources, c45 Danish Royal Library, LARGEST-scans_only | The worker cited a URL the cell never got a 200 for (robots-blocked, or an `r.jina.ai` proxy URL: c45). LoC and the Danish library are robots-blocked; the LARGEST cell cited archive.org and gallica.bnf.fr without fetching them. |
| count_quote empty / not a real sentence | c16 MuscleVerse, c33 Internet Archive sheet music | c16 wrote `[]` (HF API empty result) as the quote; c33 left the quote blank while putting "No page count provided" in the note. |
| worker wrote no output file | c22 DCML corpora, c28 MusicBrainz-derived | "the worker did not write …out/<id>.tsv.part (or it is empty)" after 8 attempts (c28 ran 14,201 s). |
| empty table (header only) | c08 Capitan | "no rows"; the file is the header line and nothing else. |

Note the split: **4 of the 13 failures are infrastructure** (a `local4-engine` endpoint that does
not exist — all four died in 1 second, 8 times each), 4 are robots/proxy fetch failures, and 5 are
worker-quality failures. Only the robots-blocked ones (LoC, Danish Royal Library) are genuinely
hard; the `local4-engine` four are worth a plain retry on a working engine.

## What the spot-check contradicted

**Sample checked: 14 accepted rows re-fetched by me through `ops/probe.py` (the sanctioned
robots-aware route), plus a structural check over all 48 rows of the 44 accepted files.**

- **All 48 rows pass the evidence check.** Every row's `count_url` has a `status: 200` entry in
  `data/polite/probe_log.jsonl` under the cell id that produced the row — no row cites a page its
  own cell never fetched. (This is what the grid's `check.py` already enforces; I re-ran it
  independently over the ledger.)
- **14 of 14 re-fetched rows reproduce exactly** — the quoted sentence is on the page and states
  the stated number, verbatim: GrandStaff 53,882; PrIMuS 87,678; DoReMi 6,432; Polish Scores 112;
  Lieder-OpenScore 3,867; Essen 6,255; Lakh MIDI 176,581; Mutopia 2,124; IMSLP 885,000 (+ the
  "29 September 2026" date); Aria-MIDI 1,186,253; GiantMIDI-Piano 10,855; DIAMM 67,634; Wikifonia
  6,675; OpenScore 116 (arXiv 2608.10978); GigaMIDI "over 2.1 million". **Nothing in the sample was
  contradicted.**
- **But the three `LARGEST-*` column cells are unreliable, and one of them is plainly wrong:**
  - `LARGEST-omr_pairs` names GrandStaff (53,882) while **DeepScores V2 (255,385)** is in the same
    table and larger. The cell searched for the largest *existing* omr_pairs dataset but did not
    compare against the rows the grid itself collected.
  - `LARGEST-symbolic` names Mutopia (2,124) while **PDMX (254,077)** and CPDL (27,800) are in the
    same column. Wrong by two orders of magnitude.
  - `LARGEST-midi` names Aria-MIDI (1,186,253) while **GigaMIDI (~2.1M)** is in the same column.
    Second place, not first.
  - `LARGEST-scans_only` **failed** entirely (cited unfetched URLs). So no LARGEST cell in this grid
    is trustworthy; each must be recomputed from the accepted rows, not taken from the cell output.
  - The same LARGEST-cell weakness recurs across other grids and is worth a brief-level fix: a
    LARGEST cell should be told to read the sibling cells' accepted rows (or be run last) rather
    than search the open web in isolation.
- **Unit inconsistency to keep in mind when summing:** `omr_pairs` mixes `pairs` and `pages`
  (DoReMi is in pages); `scans_only` mixes IMSLP's own `scores` count with library `pages`. The
  table's total is therefore a set of column maxima, not a single summable page count.
- **Zenodo is tripped** (`data/polite/zenodo.org.json`), so three rows whose evidence is a Zenodo
  record (DeepScores V2, Camera-PrIMuS, MetaMIDI) could not be re-fetched by me today. Their rows
  passed the ledger check when written; I flag them as **evidence not re-verified in this pass**,
  not as wrong.
- **`ufal.mff.cuni.cz` timed out** on my re-fetch (>120 s), so MUSCIMA++/MUSCIMA (140) is
  **evidence not re-verified in this pass** either, though the same page was fetched 200 when the
  cell ran.

## Counts

- cells 57 — **accepted 44**, **failed 13**, pending 0; 278 attempts (234 rejected, 44 accepted).
- accepted rows in the table: **48** (four cells returned multi-row LARGEST/collection tables).
- spot-checked: **14 rows re-fetched** (all reproduced), **48/48 rows** structurally checked against
  the polite log.
- failed cells: 13 — 4 engine-404, 4 fetch/robots, 5 worker-quality (2 no output file, 2 bad quote,
  1 empty table).
- column maxima: omr_pairs 255,385 (DeepScores V2) · symbolic 254,077 (PDMX) · scans_only 885,000
  (IMSLP, its own score counter) · midi ~2,100,000 (GigaMIDI).

## TARGET (session, 2026-10-30, from SIZE.json at 2026-10-28T04:57Z)
We hold 41,385 converted pages (53,481 files, 26 downloaded sources), all symbolic, none yet paired with a scan. Largest competitor in each column: omr_pairs DeepScores V2 255,385 pairs (synthetic-heavy; GrandStaff 53,882 is the largest real-engraving-style set), symbolic PDMX 254,077 scores, scans_only IMSLP 885,000 scores. Our edge is not raw count but historical notation (mensural, early keyboard, tablature, chant) that none of the rows above cover; the count target for historical pairs is set in docs/PLAN_v2.md, not here. Zeus (Flownium/zeus-dataset) removed from omr_pairs on 2026-10-30: its dataset card (README.md, fetched through ops/probe.py) says synthetic text, tool-use and reasoning mixture (tags structured-decisions, tool-use), not music. Cell c10 was a false accept; the largest real omr_pairs rows are now PrIMuS/Camera-PrIMuS 87,678 after DeepScores V2.

## Top-10 verification by the session (2026-10-30, manager request)
Method: each row's count_url fetched again through ops/probe.py; music terms in the page counted and the stated count looked for in the text.
Confirmed on the page (music dataset, count as stated): GigaMIDI (over 2.1 million MIDI files, 306 music terms), Aria-MIDI (1,186,253 MIDI files), IMSLP (885,000 scores on the home page), PDMX (254,077 MusicXML files, arXiv 2409.10831v2), Lakh MIDI (176,581 files), Lakh Pianoroll (174,154).
NOT confirmed, do not quote yet:
- DeepScores V2 255,385, Los Angeles MIDI ~1,000,000, MetaMIDI 436,631: all on zenodo.org, whose per-host breaker was tripped on 2026-10-28 (5 blocks); not retried. The cell outputs carry quotes, but the pages were not re-read.
- RISM 193,000 with a digital image: the cited file is a PDF; the probe read no music term from it, so the quote was not found in text.
- Biblioteca Nacional de España 300,000: the source is a radio programme page (rtve.es) saying the library holds "más de trescientos mil partituras"; a holding count, not a digitised or scan count, and not from the library. Treat as unverified.
Check change: ops/probe.py now logs music_terms per fetch; data/sweep/competitors/check.py rejects a row whose count_url was fetched with 0 music terms. Shown failing on the Zeus page (exit 1) and passing on the GigaMIDI page (exit 0).
