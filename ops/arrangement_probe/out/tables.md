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
