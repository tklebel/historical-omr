# Data we hold on disk (2026-10-30)

Written from SIZE.json (2026-10-28T04:57Z), data/sweep/funnel.tsv, funnel_stage.tsv, data/pools/*.summary.json, data/datasets/*/train.jsonl and data/eval/*/manifest.jsonl. "pages" = measured unless marked. Symbolic pages = measures / 24 (SIZE.json). "n.m." = not measured. Licence "unknown" = the funnel row has no licence text; nothing was assumed.

## Kind 1: scans with an exact transcription

Held as evaluation or tuning sets (images + MusicXML/kern). Most are test sets and are not training data.

| Source | Pages | Format | Licence | Link |
|---|---|---|---|---|
| OLiMPiC 1.0 Scanned (dev+test) | 2,529 printed piano systems (lines, not pages; 2,472 in the eval manifest) | image + MusicXML | CC BY-SA | https://lindat.mff.cuni.cz/repository/xmlui/handle/11234/1-5419 |
| MusiCorpus 1.0 (test part) | 309 pages in the eval manifest; archive itself 15.1 GB, full page count n.m. | image + MusicXML | n.m. | https://lindat.mff.cuni.cz/repository/xmlui/handle/20.500.12800/1-6147 |
| CollabScore (BnF/Gallica pages + MEI) | 172 pages in the eval manifest; repo also converted: 1,499 symbolic pages (68 of 128 files round-trip) | image + MEI/MusicXML | unknown | https://github.com/collabscore/dataset |
| OpenScore Lieder, camera set | 64 pages | image + MusicXML | CC BY 4.0 (HF tag) | https://huggingface.co/datasets/guangyangmusic/OpenScore-Lieder |
| OpenScore String Quartets, camera set | 252 pages | image + MusicXML | CC BY 4.0 (HF tag) | https://huggingface.co/datasets/guangyangmusic/OpenScore-StringQuartets |
| Polish scores (Transcoda copy) | 112 pages | image + kern | "other, evaluation only" (HF tag) | https://huggingface.co/datasets/btrkeks/polish-scores |
| GrandStaff (PRAIG) | 41,598 lines (rendered, not scans); pages n.m. | image + kern | MIT (HF tag) | https://huggingface.co/datasets/PRAIG/grandstaff |
| FP-GrandStaff (PRAIG) | n.m. (downloaded 0.21 GB) | image + kern | MIT (HF tag) | https://huggingface.co/datasets/PRAIG/fp-grandstaff |

Total kind 1: about 3,400 real-scan pages/systems in the eval sets above (2,529 + 309 + 172 + 64 + 252 + 112 = 3,438; mixes pages and systems), plus 41,598 rendered GrandStaff lines.

## Kind 2: scans only, no transcription

Page images listed in data/pools/scans.jsonl (240,378 rows, each with sha256 and a rights string). I did not re-check this session that every image file is present in data/store; the pool summary is the count.

| Source | Pages | Format | Licence | Link |
|---|---|---|---|---|
| Bayerische Staatsbibliothek (bsb_mdz), 1,152 items | 72,594 | JPEG | 43,292 pages Public Domain Mark; 29,302 pages CC BY-NC-SA 4.0 | https://www.digitale-sammlungen.de |
| Internet Archive music scores, 1,887 items | 75,959 | JPEG | mostly Public Domain Mark (about 62,300 pages); 3,248 pages CC BY-NC; rest other strings | https://archive.org |
| Moravian Library Kramerius (mzk-kramerius), 2,117 items | 91,520 (2,968 more dropped as excluded items) | JPEG | "public" access; 858 pages "mzk_public-muo", 6,318 with no licence text | https://kramerius5.nkp.cz / https://www.digitalniknihovna.cz |
| SLUB Dresden (slub-oai), 5 items | 305 | JPEG | Public Domain Mark | https://digital.slub-dresden.de |
| Pepi-Frommelt Stiftung music archive (Liechtenstein) | the funnel row says images only; SIZE.json counts 1,618 pages from 170 MusicXML files (same numbers for both rows, one source counted twice) | PDF + MusicXML | unknown | https://www.pepi-frommelt-stiftung.li/musikarchiv |

Total kind 2: 240,378 pages (pool rows). Pepi-Frommelt not added here, it has MusicXML (see kind 3 note).

## Kind 3: symbolic only (rendered later)

SIZE.json, converted to MusicXML and measured: 22 sources, 53,481 files, 41,385 pages. Pepi-Frommelt appears twice in SIZE.json (a4712af2 and 80913464, identical 1,618 pages); counted once below, so the sum of the lines is 39,767 pages, not 41,385.

| Source | Pages | Format | Licence | Link |
|---|---|---|---|---|
| British Folk Database (BFDB) | 10,846 | ABC | unknown | https://zenodo.org/records/14692025 |
| Humdrum Austrian folk songs (Essen) | 5,248 | kern | unknown | https://www.humdrum.org/Humdrum/Music824/databases.index.html |
| SymbTr Turkish makam (GitHub) | 4,434 | MusicXML, MIDI | unknown | https://github.com/MTG/SymbTr |
| Norbeck ABC tunes | 3,512 | ABC | unknown | http://norbeck.nu/abc/ |
| SEILS mensural OMR | 3,276 | MEI mensural | unknown | https://github.com/SEILSdataset/SEILSdataset |
| Bach Chorales Figured Bass (BCFB) | 2,284 | MusicXML, kern, MEI | unknown | https://zenodo.org/records/5084914 |
| Pepi-Frommelt Stiftung | 1,618 | MusicXML (+PDF) | unknown | https://www.pepi-frommelt-stiftung.li/musikarchiv |
| Midis101 (national anthems) | 1,569 | MIDI | unknown | https://midis101.com |
| (CollabScore symbolic, see kind 1) | 1,499 | MEI | unknown | https://github.com/collabscore/dataset |
| Nottingham Folk Song Dataset (ifdo.ca) | 953 | ABC | unknown | https://ifdo.ca/~seymour/nottingham/nottingham.html |
| Nottingham Music Database (ABC) | 959 | ABC | unknown | https://abc.sourceforge.net/NMD/ |
| Australian Traditional Music Archive | 940 | ABC | CC BY-NC-SA 4.0 | https://austradmusic.au/ |
| Brazil Gregorian Chants Project | 814 | GABC | MIT | https://github.com/ruantos/Brazil-Gregorian-Chants-Project |
| iFolk (EA-Digifolk) | 535 | MEI | unknown | https://github.com/EA-Digifolk/iFolk |
| Measuring Polyphony | 451 | MusicXML | CC BY 3.0 | https://github.com/MeasuringPolyphony/mp-music-files |
| MuseTrainer library | 262 | MusicXML | unknown | https://github.com/musetrainer/library |
| Slovenian folk ballads (repozitorij.uni-lj.si) | 224 | MusicXML | unknown | https://repozitorij.uni-lj.si/IzpisGradiva.php?id=179031 |
| Slovenian Folk Song Ballads (Zenodo) | 154 | MusicXML | CC BY-NC-SA 4.0 | https://zenodo.org/records/10958961 |
| ArmTunes | 120 | ABC | unknown | https://github.com/topchyan/ArmTunes |
| ChineseMusicScore | 64 | unknown | unknown | https://github.com/ujfjhz/ChineseMusicScore |
| Cantus Ultimus Aquitanian neumes | 5 | MEI | unknown | https://echoes.fcsh.unl.pt/project-outcomes/ |
| PDMX (training pool for the piano runs) | 253,661 scores in the pool (n.m. in pages); 80,002 piano lines built into data/datasets/pdmx-piano | MusicXML | per-score, mixed; rows with a bad licence dropped (19,165) | https://zenodo.org/records/15571083 |
| OLiMPiC synthetic (rendered) | 14,390 lines | image + kern | CC BY-SA | https://lindat.mff.cuni.cz/repository/xmlui/handle/11234/1-5419 |

Held but not converted or not measured: E-LAUTE (MEI, 9 files), lute-manuscripts (GPL-3.0, 1,127 files), Izvor Music (40 files), SymbTr on Zenodo (f5fd4fea, 598 MB, does not convert), IMF Spain (about 1,000 pieces fetched, pages n.m.).

Totals per kind:
- Kind 1: about 3,438 real-scan pages/systems in eval sets, plus 41,598 rendered GrandStaff lines.
- Kind 2: 240,378 page images.
- Kind 3: 39,767 pages measured in the 22 converted sources (counted once each), plus 253,661 PDMX scores (pages n.m.).

## Known but not held (needs access)

PRAIG Solesmes_staffLevel (access requested as ruggsea 10-25, pages n.m.); Zenodo 6900390 (needs Ruggero's Zenodo login, n.m.); jaCappella (HF, mostly audio, 50 songs); HamieNET Djibouti (listed to_download, 1 row, n.m.); about 8 further sources estimated at 9,204 items, roughly 7,122 pages (SIZE.json potential_found: an estimate from item counts, not measured). RISM and BNE: not verified.

## Metrics per set (2026-11-18, D-2026-11-18-c)
Only the Polish set has a page-level OMR-NED. Mensural and chant sets are SER on staves only, so competitor bars exist there only for SER. Competitors trained on PDMX carry the PDMX-clean flag per set.
