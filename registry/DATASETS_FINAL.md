# Final dataset list — frozen 2026-10-11

This is the list of what trains the model, what checks it, and what was rejected. It was frozen on 2026-10-11 from:
- `registry/sweep/ground_truth.jsonl` (50 rows);
- `registry/sources/*.yaml` (27 rows);
- `registry/group_*.jsonl`;
- `docs/PLAN_v2.md`.

A source may be added after the freeze only through a new dated section at the bottom of this file, with its reason.

**Not searched.** `registry/grid_empty.tsv` lists 2,356 country × kind slots with no source found. In 2,068 of them, the country was searched in general but that kind of source was never looked for specifically. A source in an unsearched slot is not on this list because nobody has looked for it yet. That is not a decision that it does not exist.

How to read the columns:
- **Pages.** For sources with transcriptions, this is the number of page images. For scan libraries, it is ITEMS (scores or volumes), as measured by each source's search API on 2026-10-10. The page count is unknown until download. "?" means not counted.
- **Exact.** "yes" means a human transcription of that very page image exists. "other ed." means a transcription exists, but of a different edition of the work, not this scan. "no" means nothing.
- **Access.** "now" means downloadable today without asking anyone. "access" means it needs a sign-up approval, an e-mail to the owner, or a dump. "none" means no download route was found.
- **Licence.** As read at the source. "not read" means nobody has read it yet. Each licence is re-read before download, and non-commercial licences are kept as non-commercial.

## 1. Training: clean symbolic scores (rendered to synthetic pages, then aged)

| Source | Pages | Exact | Access | Licence |
|---|---|---|---|---|
| PDMX (MuseScore public-domain/CC scores) | ~250k scores (to recount) | rendered | now | not read |
| OpenScore Lieder + String Quartets corpora | 1,462 + 196 listed scores | rendered | now | CC0 |
| KernScores / Humdrum repos (incl. Polish Heritage) | ? | rendered | now | per collection |
| Mutopia | ? | rendered | now | not read |
| RISM incipits (monthly dump, 568 MB, downloaded) | incipits | rendered | now | not read |
| GregoBase gabc, CantusCorpus, Liber Usualis gabc | ? | rendered | now | not read |
| Josquin Research Project, DCML corpora | ? | rendered | now | varies |
| Existing synthetic sets: GrandStaff/Camera-GrandStaff, FP-GrandStaff (688 pages), OLiMPiC synthetic | 688 + ? | yes (synthetic) | now | MIT / MIT / CC BY-SA 4.0 |
| PrIMuS / Camera-PrIMuS | ? | yes (synthetic) | access (manual approval) | CC-BY-NC-4.0 |

## 2. Training: real scans with an exact transcription

| Source | Pages | Exact | Access | Licence |
|---|---|---|---|---|
| MusiCorpus (minus its 319-page test split) | 1,309 | yes | now (15.1 GB zip) | CC BY-NC-SA 4.0 |
| PRAIG SMB, Sheet Music Benchmark (minus test) | 685 | yes | access (requested 2026-10-10, pending) | CC-BY-NC-4.0 |
| JAZZMUS real lead sheets | 163 | yes | access (manual approval) | CC-BY-NC-4.0 |
| AMNLT chant: Einsiedeln, Salzinnes, Solesmes | ? (staff-level) | yes | access (manual approval) | not shown |
| Cantus Ultimus / Neon Salzinnes MEI on IIIF | ? | yes | now (MEI download not yet confirmed) | not read |
| SEILS / Il Lauro Secco (mensural print) | 151 | yes | none (GT paper on Zenodo 3527868) | not stated |
| Capitan b59-850 (mensural manuscript) | 100 | yes | none | not stated |
| Guatemala choirbook OMR pages | 383 | yes | none | not stated |
| BNE printed polyphony books | 1,006 | yes | none | not stated |
| Zaragoza mensural manuscripts | 172 | yes | none | not stated |
| FMT-C / FMT-M (Fondo de Música Tradicional) | 86 + 205 | yes | none | not found |
| SMT++ Mozarteum pages | 101 | yes | access (on request) | not stated |

Rows with Access "none" are kept on the list. We e-mail the owners only through Ruggero (see the end of this file).

## 3. Training: real scans matched to an existing transcription of the same edition

These are aligned per system and kept only if the checker passes, as section 3 of the plan says.

| Source | Pages | Exact | Access | Licence |
|---|---|---|---|---|
| OpenScore Lieder ↔ its IMSLP source scans | 576 scans (pages not counted) | yes, scan-level | access (IMSLP id→page lookup is disallowed by robots; needs a dump or IMSLP's permission) | CC0 |
| OpenScore String Quartets ↔ IMSLP scans | 174 scans | yes, scan-level | access (same) | CC0 |
| Freischütz Digital / Beethovens Werkstatt / DME (Edirom MEI) | ? | yes if zones exist (not seen) | access / now | not read |
| Lost Voices / Du Chemin, Gesualdo Online | ? | yes, not page-aligned | now | not read |
| KernScores, Guatemala symbolic corpus, Josquin | ? | other ed. | now | various / CC-BY-4.0 |

## 4. Training without labels: unlabelled real scans (machine transcriptions from a panel of existing OMR models, plus encoder pretraining)

| Source | Items | Exact | Access | Licence |
|---|---|---|---|---|
| IMSLP | 262,415 | no | access (click-through on PDFs; mirror program) | public domain, per file |
| SLUB Dresden (OAI) | 17,811 | no | now | not read |
| Internet Archive "sheet music" | 15,446 | no | now | mixed; filtered to public domain |
| BLB Karlsruhe | 13,424 | no | now | not read |
| Brown BDR sheet music | 1,554 | no | now | not read |
| Commons sheet music | 1,295 | no | now | per file |
| NKP Kramerius (Czech) | 1,231 | no | now for public-domain items (full size 403 on the sampled item) | per item |
| Oregon Digital | 1,137 | no | now (OAI + IIIF) | not read |
| Münster | 397 | no | now | not read |
| dilibri | 385 | no | now | not read |
| NB Norway noter | 274 (API sample; plan cites 25,651 public) | no | now | per item |
| Frankfurt | 106 | no | now | not read |
| Leiden (via Europeana + IIIF) | 16 | no | now | not read |
| BSB/MDZ, NDL Japan, Polona, Library of Congress, ONB, Berlin SBB, BNE BDH, Europeana | ? | no | now (API) | not read |
| e-rara, e-manuscripta (ETH) | 1,377 + 1,461 | no | access (robots disallow all but search engines; ask ETH) | not read |

## 5. Never trains: calibration (measures our automatic checkers)

Per guarantee G7 of the plan, these sets are only used to measure the checkers.

| Source | Pages | Exact | Access | Licence |
|---|---|---|---|---|
| OLiMPiC scanned (dev + test) | ? (systems) | yes | now | CC BY-SA 4.0 |
| OSSQ-OMR scans | ? | yes | none (not yet published) | CC0 source |
| CollabScore, Winterreise, BPSD, DDMAL MEI | ? | yes | not yet probed | not read |
| A held-out share of MusiCorpus and Polish Heritage pages | split at ingest | yes | — | as above |

## 6. Never trains: sealed test sets (scored once per model)

| Source | Pages | Exact | Access | Licence |
|---|---|---|---|---|
| Polish scores (PRAIG 117 / btrkeks 112) | 112 on disk | yes | now (downloaded) | non-commercial form |
| OpenScore Lieder camera pages (Legato eval) | 64 | yes | downloaded | CC-BY-4.0 |
| OpenScore String Quartets camera pages | 252 | yes | downloaded | CC-BY-4.0 |
| IMSLP piano pages (Legato eval) | 32 | yes, but private | none (the answers are not public) | CC-BY-4.0 images |
| MusiCorpus test split | 319 | yes | now | CC BY-NC-SA 4.0 |
| SMB test split | part of 685 | yes | access | CC-BY-NC-4.0 |

## 7. Rejected

| Source | Why |
|---|---|
| AudioLabs measure boxes (940 pages) | Bar boxes only, no notes. |
| DeepScoresV2 (255,385 pages), DeepScores v1 | Symbol boxes on rendered pages. Not page transcriptions; our own renders cover the same ground. |
| DoReMi (6,400 pages) | Rendered, boxes. Same reason. |
| MUSCIMA++ (140 pages) | A symbol graph, not a score; modern handwriting with staff lines removed. |
| HOMUS, Capitan symbols, Universal Music Symbol Collection, Byzantine neume classification | Isolated symbols, not pages. |
| Baro single-stave | Source page returns 404; very small. |
| Beethoven-Haus archive, Bach digital | No transcription pairing; Bach digital is walled to scripts. |
| Neuma, Global Chant Database, Essen, The Session, When in Rome, ASAP, DadaGP | No page images. ASAP and DadaGP do not fit as notation sources either. |
| Jianpu sets, OrpheusNet, byzantine-chant-ocr | Different notation system; out of scope. |
| VWML, Hymnary, Finna, Library Hub, BASE, FBC | Walled to scripts; not going through anti-bot walls. |
| zzsi/openscore, zzsi/deep-scores-v2 mirrors | Duplicates of sources already listed. |
| btrkeks/transcoda zero-shot model repo | A model, not data (used only as a competitor). |

## Needs Ruggero (access only he can request)
- **"access" rows from manual-approval gates:** SMB, JAZZMUS, AMNLT and PrIMuS. The SMB request was filed on 2026-10-10 and is pending.
- **"none" rows:** an e-mail to the authors (PRAIG/Alicante for the mensural sets, IMF-CSIC for FMT, Mozarteum, ETH Library).
- **IMSLP:** joining the mirror program, or asking for a dump.
