STRATA: edition year known for 71 of 100 songs (53 cached, 18 fetched); damage measures for 1,396 lines; per-stratum table for 83 systems; largest homr-vs-7B gap stratum: year 1850-1899 (homr-0.7.1 0.2057 vs 7B 0.2662, intervals overlap yes; paired difference +0.0605 [-0.0197, +0.1492] includes 0)

# Benchmark strata v0, OLiMPiC scanned TUNING-dev (T203), 2026-11-24
Scope: tuning tier only (1,396 lines, 100 songs). Confirm and sealed files not opened; only files named olimpic-scanned.tuning[.sN].json were read. Frozen harness not touched.
Labels: READ = read from a file, MEASURED = computed here, INFERRED = judgement.

## 1. Edition year (MEASURED, data/strata/edition_years.tsv)
- 71 of 100 songs have a year from the IMSLP "Publisher Info" line of the edition block that holds the song's IMSLP file id (yaml id in dev_scores.yaml). Range 1815-1927. Confidence: 33 high (plain year), 35 medium (IMSLP wrote "n.d.[1862]" or "ca.1890", an editor estimate), 3 low (a year range, midpoint taken).
- 53 came from pages already cached (data/olimpic-imslp/t58_cache). 18 came from 25 work pages fetched now through ingest/polite.py (imslp.org is on registry/allowed_hosts.txt, polite.py read robots first and did not refuse; api.php action=parse only, 1 req/s, page text only, no scan or PDF request). Fetch log data/strata/imslp_fetch_log.json, pages in data/strata/imslp_cache/.
- Helper check: his 53 years (song_year.json). I re-read 10 of them (random.seed 7) from the cached page text with a different extraction (text anchor "#<file id> - ... Pub lisher . Info."): 10 of 10 agree with the helper and with ops/strata_years.py (e.g. 6196782 Boosey 1920; 5077675 Hamelle "ca.1882"; 5015499 Breitkopf 1895). The script also gives the same 53 songs as the helper.
- 29 unknown: 17 have an edition block with a Publisher Info line but no year ("n.d." with a plate number: Heugel 22544, Leon Grus 4639, Peters 9535 and Peters (Wolf), Leduc 10,190, Chappell, Whistling, Heugel et fils, Realschul-Buchhandlung); 12 are songs whose IMSLP file id is not on the work page fetched (Brahms Op.3, 6, 7, 32, 58, 59, 63 songs, 2 Dichterliebe songs, Clara Schumann Op.12, Ellens Gesang; the file id in the OLiMPiC yaml is probably an old or merged file; or the title guess found a different page). Plate-number or publisher dating was NOT done: no plate table, so those stay unknown rather than guessed (a plate-based year would be INFERRED).
- Edition year is the year of the printing the scan comes from. It is not composition year. The year rule is in ops/strata_years.py (last year before "Plate"; composition spans like "1827-28 b.z." removed).
- Bands (data/strata/STRATA_DEF.md, written 2026-11-24T19:01Z before scoring): before 1850 12 songs / 92 lines; 1850-1899 32 / 586; 1900-1929 27 / 345; 1930 and later 0 songs (latest known year 1927, stratum is empty); unknown 29 / 373.

## 2. Damage measures (MEASURED, data/strata/line_damage.tsv, cuts data/strata/damage_cuts.json)
- Helper script copied verbatim to ops/strata_proxies_helper.py. On 50 lines (every 27th) my run equals his table to the last digit (5 columns, max abs difference 0). Caveat: same code, so this shows determinism and that his table came from this script, not that the measure is right. Then all 1,396 lines (cores 264-283, 4 threads).
- Measures and cuts (fixed before scoring): speckle (small ink specks per megapixel; terciles at 3.64 and 33.68); skew (absolute angle; 0.1 / 0.5 degrees, terciles collapse because 31% are exactly 0); staff gap (px at native size; terciles at 19 and 27); gray histogram (1,200 lines are two-level, 196 are gray scans, split at the median mid-gray share 0.0658).
- Limits (INFERRED): skew is quantised at 0.1 degrees; the gray measure leaves only 196 lines in the two gray strata (12 and 14 songs); damage measures describe the image, not whether the notation is hard (tuplets, density), see the check in section 5.

## 3. Per-stratum scores (MEASURED, full table for all 83 systems: data/strata/strata_scores.tsv; paired differences: data/strata/strata_diffs.tsv)
Pooled OMR-NED = sum(ed) / sum(numsyms) over lines, starts or seeds averaged. Interval = 95%, 2,000 resamples of songs with replacement (seed 1, only songs present in the stratum). No stratum has fewer than 10 songs (smallest: 12), so none is marked THIN. homr-main trained on our songs (D-2026-11-24-am): NOT a held-out number. oemer is near 0.91 everywhere (nearly all symbols wrong).

| stratum | lines | songs | homr-0.7.1 (1 run) | homr-main run 566 (1 run, NOT held out) | copista-28m-1.3.4 (1 run) | copista-28m-crop (1 run) | SMT matched 256k (3 starts) | 7B vlm.a3.lmx.bs4 (3 seeds) | oemer-0.1.8 (1 run) |
|---|---|---|---|---|---|---|---|---|---|
| all lines | 1396 | 100 | 0.2016 [0.1825, 0.2215] | 0.1274 [0.1052, 0.1493] | 0.2841 [0.2398, 0.3290] | 0.2459 [0.2077, 0.2836] | 0.2548 [0.2100, 0.3026] | 0.2436 [0.2003, 0.2889] | 0.9108 [0.9010, 0.9197] |
| year: before 1850 | 92 | 12 | 0.2486 [0.1841, 0.3104] | 0.1315 [0.0493, 0.2132] | 0.2360 [0.1386, 0.3302] | 0.2067 [0.1345, 0.2662] | 0.2812 [0.1796, 0.3649] | 0.2397 [0.1569, 0.3134] | 0.9344 [0.9150, 0.9504] |
| year: 1850-1899 | 586 | 32 | 0.2057 [0.1757, 0.2342] | 0.1260 [0.0877, 0.1645] | 0.3114 [0.2331, 0.3794] | 0.2577 [0.1867, 0.3269] | 0.2327 [0.1522, 0.3272] | 0.2662 [0.1794, 0.3519] | 0.9245 [0.9136, 0.9339] |
| year: 1900-1929 | 345 | 27 | 0.1949 [0.1524, 0.2389] | 0.1237 [0.0916, 0.1620] | 0.2356 [0.1722, 0.3054] | 0.2212 [0.1622, 0.2922] | 0.2375 [0.1716, 0.3015] | 0.2034 [0.1446, 0.2617] | 0.8952 [0.8693, 0.9168] |
| year: year unknown | 373 | 29 | 0.1870 [0.1526, 0.2256] | 0.1310 [0.0968, 0.1662] | 0.2929 [0.2129, 0.3794] | 0.2576 [0.1988, 0.3186] | 0.2919 [0.2139, 0.3767] | 0.2410 [0.1810, 0.3061] | 0.8949 [0.8763, 0.9135] |
| speckle: speckle low | 466 | 52 | 0.2030 [0.1722, 0.2358] | 0.1246 [0.0918, 0.1556] | 0.2544 [0.1783, 0.3339] | 0.2441 [0.1722, 0.3194] | 0.2664 [0.1804, 0.3602] | 0.2565 [0.1719, 0.3536] | 0.9186 [0.9053, 0.9296] |
| speckle: speckle mid | 465 | 51 | 0.1887 [0.1604, 0.2180] | 0.0911 [0.0664, 0.1183] | 0.2659 [0.2077, 0.3205] | 0.2171 [0.1793, 0.2550] | 0.1833 [0.1464, 0.2262] | 0.2075 [0.1529, 0.2615] | 0.9203 [0.9073, 0.9312] |
| speckle: speckle high | 465 | 46 | 0.2127 [0.1732, 0.2498] | 0.1669 [0.1264, 0.2074] | 0.3360 [0.2528, 0.4124] | 0.2764 [0.2105, 0.3363] | 0.3123 [0.2436, 0.3718] | 0.2644 [0.2107, 0.3191] | 0.8907 [0.8709, 0.9097] |
| skew: skew <=0.1deg | 610 | 90 | 0.2051 [0.1789, 0.2329] | 0.1288 [0.1014, 0.1564] | 0.2221 [0.1678, 0.2827] | 0.2139 [0.1581, 0.2736] | 0.2751 [0.2107, 0.3452] | 0.2525 [0.1872, 0.3233] | 0.9150 [0.9032, 0.9250] |
| skew: skew 0.2-0.4deg | 493 | 85 | 0.1834 [0.1602, 0.2101] | 0.1156 [0.0881, 0.1465] | 0.2569 [0.2170, 0.3024] | 0.2308 [0.1940, 0.2741] | 0.2255 [0.1819, 0.2722] | 0.2148 [0.1736, 0.2623] | 0.9081 [0.8947, 0.9200] |
| skew: skew >=0.5deg | 293 | 41 | 0.2245 [0.1846, 0.2637] | 0.1445 [0.1029, 0.1874] | 0.4769 [0.3737, 0.5708] | 0.3482 [0.2762, 0.4226] | 0.2572 [0.1908, 0.3208] | 0.2720 [0.2174, 0.3260] | 0.9049 [0.8825, 0.9264] |
| staff_gap: gap small | 489 | 39 | 0.2051 [0.1733, 0.2378] | 0.1411 [0.1058, 0.1825] | 0.2876 [0.2142, 0.3617] | 0.2526 [0.1863, 0.3229] | 0.2781 [0.2090, 0.3562] | 0.2362 [0.1701, 0.3087] | 0.9018 [0.8818, 0.9188] |
| staff_gap: gap mid | 456 | 26 | 0.1931 [0.1588, 0.2306] | 0.1227 [0.0860, 0.1664] | 0.2949 [0.2183, 0.3709] | 0.2273 [0.1793, 0.2793] | 0.2330 [0.1720, 0.2951] | 0.2532 [0.2004, 0.3068] | 0.9108 [0.8910, 0.9295] |
| staff_gap: gap large | 451 | 46 | 0.2056 [0.1736, 0.2392] | 0.1188 [0.0851, 0.1513] | 0.2714 [0.1978, 0.3437] | 0.2560 [0.1869, 0.3213] | 0.2503 [0.1648, 0.3415] | 0.2422 [0.1596, 0.3380] | 0.9183 [0.9054, 0.9294] |
| gray: two-level image | 1200 | 84 | 0.2048 [0.1828, 0.2258] | 0.1270 [0.1031, 0.1509] | 0.2880 [0.2395, 0.3355] | 0.2509 [0.2084, 0.2922] | 0.2528 [0.2027, 0.3051] | 0.2533 [0.2058, 0.3032] | 0.9174 [0.9081, 0.9258] |
| gray: gray scan, low mid-gray | 98 | 12 | 0.1331 [0.1095, 0.1667] | 0.0935 [0.0573, 0.1358] | 0.1781 [0.1158, 0.2525] | 0.1551 [0.1159, 0.2003] | 0.1704 [0.0990, 0.2240] | 0.1116 [0.0679, 0.1566] | 0.8295 [0.7734, 0.8753] |
| gray: gray scan, high mid-gray | 98 | 14 | 0.2114 [0.1157, 0.2942] | 0.1586 [0.0669, 0.2411] | 0.3135 [0.1664, 0.4617] | 0.2498 [0.1284, 0.3958] | 0.3266 [0.1562, 0.4450] | 0.2189 [0.0865, 0.3118] | 0.8776 [0.8409, 0.9164] |

Whole-set values equal the helper's and the result files (homr-0.7.1 0.2016, copista 0.2841, 7B 0.2436 over 3 seeds, homr-main 0.1274).

## 4. Reading
- Overall (paired song resample, 7B minus system): 7B minus homr-0.7.1 +0.0421 [+0.0042, +0.0848] (7B worse); 7B minus copista-28m-1.3.4 -0.0405 [-0.0753, -0.0088] (7B better).
- Versus homr-0.7.1, by year band, 7B minus homr: before 1850 -0.0089 [-0.0414, +0.0160]; 1850-1899 +0.0605 [-0.0197, +0.1492]; 1900-1929 +0.0085 [-0.0226, +0.0391]; unknown +0.0540 [+0.0045, +0.1067]. Only the unknown-year group has an interval clear of 0. The year bands do not show a year effect: each band's interval for the difference includes 0, and the bands are 12, 32, 27 songs.
- Versus homr-0.7.1, by damage: 7B is worse with the paired interval clear of 0 in speckle high (+0.0517 [+0.0134, +0.0904]), staff gap mid (+0.0601 [+0.0090, +0.1143]) and two-level images (+0.0485 [+0.0043, +0.0966]); in every other damage stratum the interval includes 0. In no stratum is 7B better than homr-0.7.1 with an interval clear of 0. Seventeen strata were compared, so one or two of these could be chance (INFERRED).
- Versus copista-28m-1.3.4: 7B is better with an interval clear of 0 in speckle mid and high, skew 0.2-0.4 and >=0.5 degrees (-0.2048 [-0.3133, -0.0890]; copista 0.4769 vs 7B 0.2720), gap small, both gray strata. 7B is worse than copista in one stratum: skew <=0.1 degrees (+0.0304 [+0.0041, +0.0554]). Copista error rises with skew (0.2221, 0.2569, 0.4769); homr-0.7.1 and the 7B change little (7B 0.2525, 0.2148, 0.2720).
- Tuplets (side check, ops/strata_tuplet_check.py, MEASURED, no interval computed so no claim): 30% of 1850-1899 lines contain a tuplet (13% before 1850, 17% in 1900-1929). On lines without a tuplet, 7B and homr in that band are 0.1312 and 0.1659; on all lines 0.2662 and 0.2057. So the point gap in 1850-1899 comes from tuplet lines; this agrees with the helper's earlier finding but is not tested here.
- homr-main (0.1274, not held out) is lowest in every stratum, so it carries no information about where homr generalises.
- What 71/100 supports: a comparison of bands that each hold 12 to 32 songs, with wide intervals (7B before 1850: 0.2397 [0.1569, 0.3134]). It cannot support: any statement about 1930 and later (no songs), any statement about the 29 unknown songs being like the known ones (they are editions with no printed year plus files not found on the page; the unknown group is the only year group where 7B is clearly worse than homr, so it is not a random remainder), or a trend inside a band. Year is also tied to publisher and to song set (e.g. the Schubert Breitkopf editions give 5 songs at 1895); songs from the same edition move together, which the song resample does not remove (INFERRED).

## 5. Not done
- No plate-number dating, no further fetch for the 12 songs whose file id is not on the work page (no allowed route to the file id; IMSLP /Special: pages are disallowed by robots and were not requested).
- Damage-measure terciles are computed on these 1,396 lines, not on a reference set.
- No interval for the non-tuplet comparison; no correction for the 17 x 2 comparisons.
- Bootstrap resamples songs only, not the random starts.

Files: ops/strata_damage.py, ops/strata_proxies_helper.py, ops/strata_imslp.py, ops/strata_years.py, ops/strata_bins.py, ops/strata_score.py, ops/strata_tuplet_check.py; data/strata/ (edition_years.tsv, line_damage.tsv, STRATA_DEF.md, strata_scores.tsv, strata_diffs.tsv, headline_table.md; not committed, data).
