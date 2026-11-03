# Where the eval pages come from, and whether the same works are in our training sources

G6E, 2026-11-03. Code: `ops/leak_origin_openscore.py` (subcommands meta, pdmx, sources, runs, report, musicorpus, extract, compare), tests `tests/test_leak_origin.py`
(5 pass; the 3 positive cases fail with the matcher switched off, shown 2026-11-03). Work table: `data/firewall/olimpic_work_meta.tsv`.
All numbers below are tool output from that script, the firewall code (`firewall/leak_v2.verdict_all`) or the files named; "read" means I opened the candidate and compared.

## Read depth per source

| Source | What I read | Not read |
|---|---|---|
| OLiMPiC paper, arXiv 2403.13763 | Sec. 3 (p. 8) was read by the session and handed to me as fact; I did not read the paper | all other sections |
| OLiMPiC release README (`data/datasets/olimpic-synthetic/raw/olimpic-1.0-synthetic/README.md`) | in full by the session (8 lines: licence CC BY-SA and the handle) | |
| OLiMPiC Lindat dataset card (hdl.handle.net/11234/1-5419) | not read: `ops/probe.py` refused, robots.txt disallows that path, respected | whole card |
| OpenScore Lieder repo, `github.com/OpenScore/Lieder` | file tree only (`api.github.com/repos/OpenScore/Lieder/git/trees/main?recursive=1`, 10,609 entries, not truncated, fetched 2026-11-03 15:29Z): path names `scores/<composer>/<set>/<title>/lc<MuseScore id>.*`; one `.txt` (lc6583512, 532 bytes, song lyrics) in full | the MSCX/MXL headers (so no IMSLP reference for the 180 OLiMPiC songs) |
| MusiCorpus paper, arXiv 2605.18436 (HTML, 553,378 bytes, 113,482 characters of text, fetched 2026-11-03) | title, abstract, start of Sec. 1, Sec. 2.2 (Dolores site), start of Sec. 2.3 (OmniOMR site), Sec. 4 with Table 1, start of Sec. 5, the contents list | Sec. 1.1-1.2, 2.1, 3, rest of 5, 6 and the appendix; the Lindat dataset card (not fetched) |
| PDMX | `PDMX.csv`: metadata fields only (title, song_name, subtitle, composer_name, artist_name, metadata id), all 254,077 rows; the MusicXML of 14 scores opened | the other rows' music |
| 31 converted sources | MusicXML header (work-title, movement-title, composer) and file name of every file, 60,601 files; the music of the 30 candidate files | all other music |

## 1. OLiMPiC (scanned): which songs the eval and calibration pages are

Origin (from the session, paper Sec. 3 p. 8): OpenScore Lieder corpus, snapshot 2023-10-30, 1,356 scores in 253 sets by 107 composers, 19th-century German and French songs;
the scanned variant cuts systems from the original IMSLP PDFs of 200 scores (dev and test); splits by score id.

What I verified locally: the `song` field of `data/eval/olimpic-scanned/manifest.jsonl` (and the `samples/<id>/` part of `source_filename` in
`data/calibration/olimpic-scanned-calib/manifest.jsonl`) is the MuseScore score id, and the OpenScore repo names every score `lc<same id>`.
All 180 ids are in the repo tree. `data/firewall/olimpic_work_meta.tsv` has 244 rows: 180 OLiMPiC songs with composer, set and title from the repo path, and the 64
`openscore-lieder-camera` pages from `eval/eval_works.jsonl` (these carry the IMSLP id; the 180 OLiMPiC songs do not: IMSLP reference not obtained).

- 244 of 244 rows have composer and title. All 5,001 page entries of the two OLiMPiC manifests map to a song.
- Uncatchable answers (`docs/UNCATCHABLE_EVAL.tsv`): 34 answer files, 54 manifest pages: 41 are OLiMPiC pages, 13 MusiCorpus pages; all 34 files have at least one page with composer and title
  (OLiMPiC: from the table; MusiCorpus: from `eval/eval_works.jsonl` / `calibration_works.jsonl`, where the title is the transcribed cover text).
- Tiers: 100 songs have pages in tuning and calibration, 80 songs in confirm and calibration. Every song has calibration pages, so calibration and tuning/confirm pages are of the same 180 songs.
  Page `o0000` is in both manifests with the same `image_sha256`.

## 2. Work-key search, OLiMPiC / OpenScore Lieder works against our data

Matching: MuseScore id; `firewall.keys.work_keys` of composer + title (song key); title phrase + composer surname; title phrase of 3+ words; the opus key of the set (set level).
Each candidate was then classified by reading its title and composer (all 133 non-id, non-set candidate pairs were read), and the rule in `classify()` reproduces that reading.

### (a) PDMX, all rows of `PDMX.csv` (254,077 rows, 254,059 with a title); `data/pools/pdmx.jsonl` has 253,661

Output of `ops/leak_origin_openscore.py report`:

    same_set_other_song: 467 pairs, 239 PDMX scores, 69 works
    same_song_other_upload: 100 pairs, 57 PDMX scores, 70 works
    same_score_id: 79 pairs, 79 PDMX scores, 79 works
    alias_collision: 54 pairs, 32 PDMX scores, 14 works
    title_collision: 43 pairs, 32 PDMX scores, 20 works
    title_only_no_composer: 2 pairs, 1 PDMX scores, 2 works
    same song (id or title+composer): 136 PDMX scores, 124 of 244 eval works (91 of 180 OLiMPiC songs, 33 of 64 lieder-camera pages)

- **Same MuseScore id (79 PDMX scores = 79 of the 180 OLiMPiC songs).** PDMX contains OpenScore Lieder scores themselves. I checked composer surname and title of all 79 against the repo path (the 9 my crude check flagged differ only by accents, e.g. Holmès, Jaëll).
  72 of the 79 are not in `data/pools/pdmx.jsonl` (reason not checked; `pdmx.summary.json` says 416 rows were dropped as "work of an eval set"). 7 are in the pool.
  **None of the 79 has a line in `data/datasets/pdmx-piano-norm/train.jsonl`** (0 lines; voice+piano scores are not in the piano set).
  The 7 in the pool, tested with `firewall.leak_v2.verdict_all` on the extracted MusicXML today: 6 flagged (`run` or `file_run`, run lengths 14 to 52, against `olimpic-scanned-calib` pages), 1 not flagged
  (Kinkel, Abreise, 6141796: same id, but 0 of 86 file 6-grams occur in the 249 answer 6-grams; the PDMX file has different content, unresolved). Interval 6-gram containment of the song answers in the file is 1.000 for three of them.
  `data/pools/pdmx_leak_check_v2.jsonl` (written 15:17Z) lists all 7 as kept (null), while `verdict_all` run after the later edit of `firewall/leak_v2.py` (15:32Z) flags 6: that file is another worker's, probably stale; I did not rerun it.
- **Same song, other upload or arrangement (title + composer, read):** 57 more PDMX scores (e.g. Brahms Op.49 No.4 Wiegenlied uploads against lieder-camera p063; Satie Socrate against p006-p019; Butterworth, Holmès, Hensel, Schubert Schwanengesang).
  Judged on title and composer only; the music was opened only for the cases below.
- **Same set, other song:** 239 PDMX scores share the opus/set of an eval song (set-independence is not given for PDMX).
- **Title collisions (read, different work):** 32 + 32 scores. Examples: "Lakota Lullaby" (Traditional) vs Brahms Geistliches Wiegenlied (0 shared 6-grams); "Just for Today" by Conant, Stebbins, Palmer, Gabriel, Benke vs Abbott (0 shared);
  "A Sad Song (Alex's Theme)" vs Warlock (0 shared); Brahms Op.49 No.1 "Am Sonntag Morgen" vs "Sonntag" Op.47; Somervell's and Butterworth's settings of the same Housman poem; "In der Ferne" by Schubert, Brahms, Silcher, Zumsteeg, Baumgartner vs Cornelius.
  Weak point: "Go Down Moses" (NA, Traditional) vs Burleigh's arrangement is the same tune, a different arrangement, filed as collision.

### (b) Lines that the stage1b/1c runs trained on (recipe `pdmx-piano-norm:1`, selection code of `train/train_smt.py` with `leak_check.json.v1` + `work_exclusion.json`, ids reproduced: sha256 equal to `data_ids_sha` of the manifests for all three)

Runs with the same ids: n8000 = 9 runs (stage1b s0-s2, stage1c 6), n16000 = 3, n32000 = 3. Output:

    8000 lines selected, 5534 scores:  4 candidate lines (2 same song, 2 collision); no title 1, no composer 307
    16000 lines selected, 8144 scores: 6 candidate lines (2 same song, 4 collision); no title 1, no composer 575
    32000 lines selected, 10208 scores: 12 candidate lines (3 same song, 9 collision); no title 7, no composer 1204

- Selected lines whose PDMX score has the same MuseScore id as an OLiMPiC page: **0** in all three. Same set: 0.
- Same song by title + composer: **2 / 2 / 3 lines**, all from one score: `QmWkvjEfXH43QWggnHznD6w7mDmBCuj8FeVmrnujs4Li1m`, "Ave Maria", Franz Schubert, lines _01 and _02 (and _05 at n32000).
  Eval song 6389103 = Schubert, Ellens Gesang III, D.839 (Ave Maria), 16 answer files (tuning + calibration). Read: the PDMX file shares 34 of the 211 answer interval 6-grams (answer-in-file 0.161, below the 0.3 / 0.4 thresholds and inside the 0.18 maximum of different songs),
  the file is a different key/arrangement. So it is the same song in another arrangement that the n-gram rules cannot see; 2 to 3 lines per run, 0.025 % / 0.0125 % / 0.009 % of the lines.
- Collisions in the selections, all read with the music: Lakota Lullaby (vs Brahms Op.91/2 and Wiegenlied p063: 0 shared), Just for Today by Conant (`QmcYqdqt7pU5h8…`) and Stebbins (`QmSbLD1MrUrr46…`) vs Abbott (0 shared each), A Sad Song (Stardew Valley) vs Warlock (0 shared).
- Lines with no title in PDMX metadata: 1 / 1 / 7 (of 8,000 / 16,000 / 32,000). Lines with no composer: 307 / 575 / 1,204. For those the title alone only matches when it has 3+ words, so a short title without composer (e.g. only "Ave Maria") is invisible to this check.

### (c) The other pool and the 31 converted sources

- `data/pools/scans.jsonl` (240,378 rows): library, item_id, page index, sha only; no title or composer, so no work key is possible. Not checked.
- 31 converted sources (`tmp/g6_sources_1103.txt` + `zenodo.org-c9e653af`, `danbinaerin.com-d598873e`; 60,601 MusicXML files): 30 candidate rows, 4 distinct groups, read:
  - **github.com-dfdab85d (CollabScore BnF/Gallica pages, symbolic):** Debussy "Les cloches" (2 Romances; OLiMPiC 7086632) in 10 files and Debussy "La flûte de Pan" (Trois Chansons de Bilitis; 5079442) in 13 files.
    Same songs, a different edition (BnF print vs the IMSLP edition behind OpenScore). Union of song answers vs whole-page file: Les cloches f5 98 shared 6-grams (answer-in-file 0.462), f4 83 (0.392); La flûte de Pan f9 73 (0.384), f8 43 (0.226).
    The system-level files are pieces of it (file-in-answer up to 1.000). The per-page source check reported 0 hits; mine uses the union of all pages of a song, a different measure.
  - **raw.githubusercontent.com-2f40d99e:** `kern__T405_Web-w6p3m2-5.krn.musicxml`, Webern "Fünf Lieder aus Der siebente Ring" (Op. 3): same set as lieder-camera p000-p005; 24 of its 72 6-grams occur in those six pages (file-in-answer 0.333). Same work, other edition, partly overlapping; not resolved to the song.
  - **humdrum.org-afb95972:** "WAS BLINKT SO FREUNDLICH IN DER FERNE" (Erk folk tune) vs Cornelius "In der Ferne": title collision, 0 shared 6-grams.
  - No other source file matches. Files with a header title: all 31 sources have a title or composer field in every file, but many composers are the placeholder "Music21", so a work key is weak for them.

## 3. MusiCorpus (eval sets musicorpus-test and musicorpus-calib)

Origin (arXiv 2605.18436, Sec. 1, 2.2, 2.3, 4, Table 1; Lindat handle 20.500.12800/1-6147, CC BY-NC-SA 4.0): MusiCorpus v1.0, 1,309 pages (1,209 from the Dolores site, 100 from the OmniOMR site), "primarily handwritten", mixed with typeset pages.
Test split: 299 Dolores + 20 OmniOMR pages (Table 1). It is **not Spanish or Polish**:
- **Dolores:** Catalan musical heritage, selected jointly with the Xarxa d'Arxius Comarcals de Catalunya, the Societat del Gran Teatre del Liceu, IMF-CSIC and the CEDOC of the Palau de la Música Catalana; works 1700-1950, mostly by Catalan composers; transcribed by hand in MuseScore (Sec. 2.2).
- **OmniOMR:** pages chosen by curators of the Moravian Library (Brno), about 2 pages per source (Sec. 2.3).
- Our test manifest (309 pages): Arxiu Comarcal de l'Anoia 91, de la Garrotxa 86, Liceu 78, Orfeó Català 30, Moravian Library 19, Urgell 4, National Library of the Czech Republic 1; 43 distinct composer + title; main composers Baguer 119 pages, Jurch 45, Obiols 23, Barba 22, Llonell 22, Ferrer 21.

Search (`ops/leak_origin_openscore.py musicorpus`, composer surname as whole word in PDMX composer/artist/title and in the headers of the 31 sources): 825 PDMX scores (818 in the pool, 37 with lines in `pdmx-piano-norm`) carry one of the surnames,
almost all namesakes (Haydn 395, Valls 124, "Marc" 109, Strauss 76, Martini 40). The 14 Catalan/Czech composers with unusual surnames (Baguer, Jurch, Obiols, Barba, Llonell, Dalmau, Llubes, Carnicer, ...) have 0 PDMX and 0 source hits. Title keywords were checked for the works by better-known composers:
- **Valls, "O sacrum convivium"** (musicorpus-test p000-p003 + calibration c000): PDMX `QmTmbGoGrhySw1gYhrfqyhzSsJQCK11LqP91qPU1S9RWz1` "O sacrum convivium - Francisco Valls": same work; read: 301 shared 6-grams, answer-in-file 0.534, file-in-answer 0.281. In the pool. Already flagged by `pdmx_leak_check_v2.jsonl` (`file_run`, 29, musicorpus-test/p001). No line in `pdmx-piano-norm` (choral).
- **Haydn, Theresienmesse in B flat major, Hob XXII:12** (p312): PDMX `QmcSiNDmoMoBoD11fc8SpYj139SkBQWMBfNgFrHQehHwBQ` "Theresienmesse - Joseph Haydn": same work by title and composer; only 2 shared 6-grams (0.013): a different part/passage or edition. In the pool, no line in `pdmx-piano-norm`.
- No title hit for Martini (Dies irae), Rolle, Lalo (Symphonie espagnole), Hiller, Graun (Der Tod Jesu), Koschat, Bühler, Suppè, Führer, Reicha, Neefe, Binder. Valls's "Missa a 6 voces" is not among the PDMX Valls masses by title (a 5, a 11, regalis, Haec est virgo).
- Not searched: Jurch's piece is a galop on Rossini's *Guillaume Tell*; its key is Jurch's, so a Rossini score would not be found.

## 4. What stays unchecked

- Same-song labels for the 57 "other upload" PDMX scores rest on title + composer; music opened only for Ave Maria and the 7 pool scores.
- The IMSLP reference of the 180 OLiMPiC songs (needs the MXL headers of the repo); `registry/funnel.tsv` names/URLs (file not located without a tree search, not looked for); `data/pools/scans.jsonl` (no metadata); the OLiMPiC synthetic training split against OpenScore sets of the held-out songs (not part of this task).
- The stale-looking `pdmx_leak_check_v2.jsonl` (7 id-matches shown as kept) belongs to the other workers; rerun it after `leak_v2.py` is final.
- Title-based matching cannot see short titles without a composer, nor arrangements under a different title.
- Page-level MusiCorpus titles are cover-page transcriptions, so MusiCorpus matching is by composer plus a manual title check, not by work key.
