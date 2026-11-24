LINEREAD: olimpic-synthetic 8,000 (scratch-v1c-train8000): 20/20 match; rendered-128k-lmx: musescore 10/10, verovio 10/10 match; rendered-32k-lmx: 20/20 match; src-mix-32k: 20/20 match; 0 mismatch, 0 cannot tell in 80 lines (music agrees; 32 images also carry text/lyrics/names the label lacks, 5 have a neighbouring-system fragment at the crop edge)

# T196 synthetic line read (2026-11-24)

## Method (READ/MEASURED)
- Draw: `random.Random(7).sample(range(len(rows)), n)` per set, script `ops/lineread_sample.py`, output `data/lineread/sample.json` (idx = row index in the named file). Pools: `data/datasets/scratch-v1c-train8000/train.jsonl` (8,000 rows: the OLiMPiC synthetic set the best runs train on; `olimpic-synthetic-lmx/train.jsonl` has 14,390 rows, so I read the 8,000 subset), `data/datasets/rendered-128k-lmx/train.jsonl` (156,290 rows, filtered by id prefix musescore / verovio, 10 each), `rendered-32k-lmx/train.jsonl` (32,000), `src-mix-32k/train.jsonl` (32,000; label is `ekern` only, no LMX field, so I read the kern text).
- Read: each image viewed with the Read tool (downscaled to 1800 px wide in `data/lineread/v/`), compared with label: clefs, key, time, notes and rhythm of the first measure (second measure where short), measure count. Pitch-level comparison of the first measure done fully on simple lines and on olimpic 6, 7 and several rendered lines; on dense piano lines (16ths, tuplets) I compared clef, key, time, rhythm pattern and measure count, not every pitch. This is a human-style read by one model, not an automatic check.
- Measure count: LMX counted as tokens equal to `measure` (an earlier count of the substring also hit `rest:measure`; corrected). Kern: `=` lines.
- Per-line table: `data/lineread/per_line.tsv` (also below).

## Result
| set | n | match | mismatch | cannot tell |
|---|---|---|---|---|
| olimpic-synthetic 8,000 (v1c train set) | 20 | 20 | 0 | 0 |
| rendered-128k-lmx musescore | 10 | 10 | 0 | 0 |
| rendered-128k-lmx verovio | 10 | 10 | 0 | 0 |
| rendered-32k-lmx | 20 | 20 | 0 | 0 |
| src-mix-32k | 20 | 20 | 0 | 0 |

Mismatch types found: none (no wrong key, missing staff, blank image, label with symbols absent from the image, or label longer than the image). With n=20 per set, a true mismatch rate of 10% would be missed 12% of the time (0.9^20); the data support "mismatch rate below about 14% (95% upper bound, 0 of 20)", not "zero".

## Things that are not mismatches under the music-only rule but you may want to count (READ)
- Text on image, not in label: 32 of 80 images. OLiMPiC: 16 of 20 (lyrics in 14, tempo words in 3, instrument name "Klavier/Piano"); verovio renders 7 of 10 carry an instrument name ("Grand Piano", "Piano", one in Cyrillic); musescore 2 of 10 (tempo mark, composer name "Charles Bentley"); 32k 7 of 20 (title, URL "Questions or mistakes: motrans@..." overlapping the staff on 32k #3, chord symbols, rehearsal marks "Intro", "A", tempo marks). Under a stricter rule (text counts) these are label-has-less-than-image cases; the music itself agrees.
- Fragment of a neighbouring system at the crop edge: olimpic #2, #11, #13, #14 and 128k-musescore #8 (notes or a clef cut at the top or bottom edge; not in the label). Not music of this line, but it is image content the label lacks.
- Render oddity: 128k-verovio #0 has notes far above the bass staff drawn without ledger lines; label (G4, B4, C5 in F clef) is consistent with the notes, the picture is hard to read.
- Same line in two sets: musescore score QmSzgLogZEQej3UmP9t6wyhFsikUSrGediTghXryaUomYj s4 is 128k-musescore #4 and 32k #19 (the 32k set is a subset-style redraw of the same renders). olimpic #5 and #15 are two pages of score 5079629; #3 and #6 two of 6583966.
- Chant lines in src-mix (#3, #10, #18, #19): one staff, no barlines, 36 to 43 quarter notes in a C clef, label is the same note sequence; fine as notation, but these lines are very long and uniform (all quarter notes).
- Key or meter changes inside a line are present in the labels (olimpic #5 trailing key signature not in label but only after the last barline; 128k-ms0, verovio #0, #2, src-mix #6, #17).

## What I did not do
- No note-by-note pitch check of every dense line; no automatic render of the label to compare. Mistakes in individual pitches or accidentals in the 16th-note piano lines could be missed.
- Did not read `olimpic-synthetic-lmx/train.jsonl` rows outside the 8,000 subset, nor the 128k rows that are not in the "usable" 128,582 (train.jsonl has 156,290 rows; I did not check which are usable).
- Fable consultant counts from a fourth helper were not used.

## Per-line table (verdict, reason; file `data/lineread/per_line.tsv`)
| set | n | id | verdict | notes |
|---|---|---|---|---|
| olimpic8000 | 0 | samples/5080752/p1-s4 | match | first-measure rhythm and measure count agree |
| olimpic8000 | 1 | samples/5077482/p4-s1 | match | first-measure rhythm and measure count agree; text: tempo words |
| olimpic8000 | 2 | samples/5079527/p6-s4 | match | first-measure rhythm and measure count agree; text: tempo words+lyric fragment; crop: top-edge fragment |
| olimpic8000 | 3 | samples/6583966/p3-s3 | match | first-measure rhythm and measure count agree; text: lyrics |
| olimpic8000 | 4 | samples/6548330/p3-s3 | match | first-measure rhythm and measure count agree; text: lyrics |
| olimpic8000 | 5 | samples/5079629/p2-s1 | match | first-measure rhythm and measure count agree; text: lyrics (2 languages) |
| olimpic8000 | 6 | samples/6583966/p5-s3 | match | first-measure rhythm and measure count agree; text: lyrics |
| olimpic8000 | 7 | samples/6601006/p2-s5 | match | first-measure rhythm and measure count agree; text: lyrics |
| olimpic8000 | 8 | samples/6990957/p1-s3 | match | first-measure rhythm and measure count agree; text: lyrics |
| olimpic8000 | 9 | samples/6482928/p2-s2 | match | first-measure rhythm and measure count agree; text: lyrics+tempo words |
| olimpic8000 | 10 | samples/4945676/p4-s1 | match | first-measure rhythm and measure count agree |
| olimpic8000 | 11 | samples/6661509/p2-s2 | match | first-measure rhythm and measure count agree; text: lyrics; crop: bottom-edge fragment of next staff |
| olimpic8000 | 12 | samples/5079502/p2-s3 | match | first-measure rhythm and measure count agree; text: lyrics |
| olimpic8000 | 13 | samples/6626468/p7-s1 | match | first-measure rhythm and measure count agree; crop: top-edge fragment of other staff |
| olimpic8000 | 14 | samples/6603244/p3-s4 | match | first-measure rhythm and measure count agree; crop: top-edge fragment |
| olimpic8000 | 15 | samples/5079629/p5-s4 | match | first-measure rhythm and measure count agree; text: lyrics |
| olimpic8000 | 16 | samples/6126574/p4-s2 | match | first-measure rhythm and measure count agree; text: lyrics |
| olimpic8000 | 17 | samples/5101361/p1-s3 | match | first-measure rhythm and measure count agree; text: lyrics |
| olimpic8000 | 18 | samples/4999309/p5-s1 | match | first-measure rhythm and measure count agree; text: lyrics |
| olimpic8000 | 19 | samples/6595529/p1-s1 | match | first-measure rhythm and measure count agree; text: lyrics+molto legato+instrument name |
| 128k-musescore | 0 | musescore/QmcXW8aS8SNQduY4ttgQLnPo7nzXLnmdWgpoL7VUrEVe4v/s0 | match | first-measure rhythm and measure count agree; text: tempo mark |
| 128k-musescore | 1 | musescore/QmYVn75ZaKSeL5obpcCTrf4QypoiR3apLmiSCHqJqTcmEM/s1 | match | first-measure rhythm and measure count agree |
| 128k-musescore | 2 | musescore/QmZkTZ4ZJbo91vGWi28zuBoUWBFHjKbGVQfcp8AGScMSHG/s0 | match | first-measure rhythm and measure count agree; text: tempo mark+composer name |
| 128k-musescore | 3 | musescore/Qme8fXXgkCxFEgZfigf36DASCVtmwYNyUL4SFtspMDQsm1/s8 | match | first-measure rhythm and measure count agree |
| 128k-musescore | 4 | musescore/QmSzgLogZEQej3UmP9t6wyhFsikUSrGediTghXryaUomYj/s4 | match | first-measure rhythm and measure count agree |
| 128k-musescore | 5 | musescore/QmaaPA6WTEcTTygNNpbXL5yVNDt9WeF8jWVnVfATrb9U7J/s12 | match | first-measure rhythm and measure count agree |
| 128k-musescore | 6 | musescore/QmPHGEBbyNghxdwCGgHGocqASdcBBeh1EoxChnJNAFpe5E/s0 | match | first-measure rhythm and measure count agree |
| 128k-musescore | 7 | musescore/QmbBe4rGhJ6iNGzFtNirCh4MsHvydRgMTv9jfSn5LayiTt/s2 | match | first-measure rhythm and measure count agree |
| 128k-musescore | 8 | musescore/QmQXD1iyBja326oSmXwkRqdJQXfSoNvu4HJhhB98T4Qr3n/s18 | match | first-measure rhythm and measure count agree; crop: top-edge fragment of other system |
| 128k-musescore | 9 | musescore/Qmd8TkJ7Jd7Xr6t4jzAhgm9GrKXq3rXuDDTPnmZtxmhe6U/s1 | match | first-measure rhythm and measure count agree |
| 128k-verovio | 0 | verovio/QmRcahQbMC3jDZ68zDgw1J9dnVNfKfx2SPkvkoa3qXjMdt/s4 | match | first-measure rhythm and measure count agree; text: instrument name; render: ledger lines not drawn on top staff |
| 128k-verovio | 1 | verovio/QmeWWekiL7gz3HUdQVLXqApQnJrRTVYh5HsmkBcAS9ZBQ7/s82 | match | first-measure rhythm and measure count agree |
| 128k-verovio | 2 | verovio/QmZsRjcAvsQ7wpSvcehoNASm67UdoY71raqUonewAB3Jhi/s1 | match | first-measure rhythm and measure count agree; text: instrument name |
| 128k-verovio | 3 | verovio/QmRbPEYpT8dTqWrFcXH9S39inybr9nJMuvTjL22b5phRfv/s1 | match | first-measure rhythm and measure count agree; text: instrument name |
| 128k-verovio | 4 | verovio/QmatXHzSpN6ABi3DugupV7JjrcWP6DVb62NzTdwu3mABmQ/s38 | match | first-measure rhythm and measure count agree; text: instrument name |
| 128k-verovio | 5 | verovio/QmThiQ2oHZHvws1rkg47BHUCpqDBhQHA1LxvdYCRvvcoPa/s3 | match | first-measure rhythm and measure count agree; text: instrument name |
| 128k-verovio | 6 | verovio/QmW42TS3WBtocVPJgbxN79t1a87WStLysMDgv2L6eUSoK4/s151 | match | first-measure rhythm and measure count agree |
| 128k-verovio | 7 | verovio/QmZ76eSukFM4HemdxDQQbJkRkw34sjbvHBzDBrG19mpVJQ/s5 | match | first-measure rhythm and measure count agree; text: instrument name (Cyrillic) |
| 128k-verovio | 8 | verovio/QmNyXKLF6DgGRi82547ZtZqENWEvaiQAv3tCTcbBBtfsWh/s0 | match | first-measure rhythm and measure count agree |
| 128k-verovio | 9 | verovio/QmWuYF5mf63C8dncEiHXkAXkQLjk8ppCFknjja8hBNCooy/s5 | match | first-measure rhythm and measure count agree; text: instrument name |
| 32k | 0 | verovio/QmZvGQodXm7ECYVqDj3N2PhEiKinVJTsQztWt5Miik8UA2/s0 | match | first-measure rhythm and measure count agree |
| 32k | 1 | verovio/QmcH9xjEKE1eJRHpmHmN3xBm8jznNkQ2YtZHr8AR6C9gSt/s1 | match | first-measure rhythm and measure count agree |
| 32k | 2 | musescore/QmU5dWWLqPhChA9gpeFH1fbKi21c5oGWzQWJ4tvYFvLhRc/s0 | match | first-measure rhythm and measure count agree; text: tempo mark |
| 32k | 3 | musescore/QmY5mvJ8WGxEJwJ7KXULj1fBhN5J5uKG8ARj1qbqbmcvzL/s0 | match | first-measure rhythm and measure count agree; text: title, URL, note-name letters (overlap staff) |
| 32k | 4 | musescore/QmPEE6pCuQr2TxkQj3EHTNvwsjB6QxYgSNG87csaVy5kKS/s0 | match | first-measure rhythm and measure count agree; text: tempo mark |
| 32k | 5 | musescore/QmYeFcQ3aMo9rW2QnjztbZ1UFLTKDP6v9nKa7iYircAXNH/s9 | match | first-measure rhythm and measure count agree |
| 32k | 6 | verovio/QmV2UnzGZ6AMkKrf4UQnbPs3QfNPxLGKEJ5XLWezJqB785/s2 | match | first-measure rhythm and measure count agree; text: instrument name |
| 32k | 7 | musescore/QmbXA9DqyUKv58LbHt8KDk3SxjgsWmKJPhCDKr4JiteygE/s0 | match | first-measure rhythm and measure count agree; text: title, chord symbols |
| 32k | 8 | verovio/QmW42TS3WBtocVPJgbxN79t1a87WStLysMDgv2L6eUSoK4/s147 | match | first-measure rhythm and measure count agree |
| 32k | 9 | verovio/QmYhycfz7KDYA7DWe4zUD3RCz2s6hs62hBYa3f2XVkgw3J/s2 | match | first-measure rhythm and measure count agree |
| 32k | 10 | verovio/QmUmxQwkCwPKR1sC1JxwjL16HZ7ws8qHwyhW26utrpLk9X/s2 | match | first-measure rhythm and measure count agree |
| 32k | 11 | musescore/QmceMwfdTAeFzEwhoN9BVS1MCYJ9WC8Y9sdMYDpfpMEPXS/s0 | match | first-measure rhythm and measure count agree |
| 32k | 12 | verovio/QmedsXoJWNH1VqAM7mrte4wDqg2W495aDHcDMhQACPPexw/s4 | match | first-measure rhythm and measure count agree |
| 32k | 13 | musescore/QmXVDzZEQFK4udkxBwDnRhVyFodUByGiwQN9AicG3YAobk/s3 | match | first-measure rhythm and measure count agree |
| 32k | 14 | verovio/QmcfV21JtqpAdjB8M25Y8Q8wtkmgrthvZb9xwmip5L1s2X/s0 | match | first-measure rhythm and measure count agree; text: rehearsal marks Intro/A, chord C |
| 32k | 15 | musescore/QmNPFpE7aywkQYGtLK9zUeg7YoB92BsEBj9VsenwdieBkq/s1 | match | first-measure rhythm and measure count agree |
| 32k | 16 | verovio/QmTsEhJCQQc9eLBDqzhDVNjwL6DyCM5jriUEaBccmfVTVJ/s1 | match | first-measure rhythm and measure count agree; text: instrument name |
| 32k | 17 | verovio/QmNYAQj9JYWYczzuQCDR97MzJdLunnHp91Qvsj6HHLBnD3/s9 | match | first-measure rhythm and measure count agree |
| 32k | 18 | verovio/QmQTpzZ2Bm1uDPfib8CffcWTijoKYyMrQ5dtY9u1FSfM35/s2 | match | first-measure rhythm and measure count agree |
| 32k | 19 | musescore/QmSzgLogZEQej3UmP9t6wyhFsikUSrGediTghXryaUomYj/s4 | match | first-measure rhythm and measure count agree |
| srcmix32k | 0 | src-abc.sourceforge.net-b3af50ff/hpps_tune40_eaa587_02 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 1 | src-zenodo.org-ea238335/tune_abc_files_1756_Pretty_Bell_Ru1_054_abc_79098a_01 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 2 | src-musicatradicional.imf.csic.es-505417d5/65358_ocpc_m06_110_musicxml_846676_01 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 3 | src-github.com-7e8f1aeb/gregobase_gabc_Ex_Aegypto_Solesmes_1961_gabc_a0922a_00 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 4 | src-humdrum.org-afb95972/europa_deutschl_altdeu1_deut4020_krn_80a6f3_04 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 5 | src-openhymnal.org-b6c61f61/0251_X272_abc_3f22f6_04 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 6 | src-github.com-abbf86d6/Guqin_Dataset_v1_xml_no_split_1_xml_f09d33_03 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 7 | src-norbeck.nu-3ec8c984/i_hnj0_abc_x86_37cb72_01 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 8 | src-zenodo.org-c9e653af/unpacked_hromerovelo_fuga_id_a4678a3_fuga_id_scores_data_ori_a250a7_03 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 9 | src-github.com-abbf86d6/Guqin_Dataset_v1_xml_3_xml_8b5518_03 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 10 | src-github.com-7e8f1aeb/gregobase_gabc_Rex_noster_adveniet_Sandhofe_gabc_cc84bc_00 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 11 | src-humdrum.org-afb95972/europa_deutschl_erk_deut1901_krn_623870_01 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 12 | src-openhymnal.org-b6c61f61/0246_X267_abc_466ffd_02 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 13 | src-zenodo.org-ea238335/tune_abc_files_1810_Giga_TS_017_abc_5cb65d_01 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 14 | src-zenodo.org-c9e653af/unpacked_hromerovelo_fuga_id_a4678a3_fuga_id_scores_data_ori_42c81d_04 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 15 | src-austradmusic.au-f791b266/tune_0262_flotsam_and_jetsam_01e872_01 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 16 | src-raw.githubusercontent.com-8f033a60/Spanish_ES_1948_CB_CO_065_mei_6c057c_00 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 17 | src-github.com-abbf86d6/Guqin_Dataset_v1_xml_no_split_xml_c0b2cf_11 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 18 | src-github.com-7e8f1aeb/gregobase_gabc_Tibi_revelavi_Solesmes_1961_gabc_357249_00 | match | first-measure notes and measure count agree (ekern label) |
| srcmix32k | 19 | src-github.com-7e8f1aeb/gregobase_gabc_Gratia_Dei_in_me_Solesmes_1934_gabc_c6d0a8_00 | match | first-measure notes and measure count agree (ekern label) |