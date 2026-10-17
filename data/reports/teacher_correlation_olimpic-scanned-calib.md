# Teacher error correlation on olimpic-scanned-calib

| teacher | lines | without output | NED |
|---|---|---|---|
| olimpic-copista-2m | 2529 | 1 | 0.307 |
| olimpic-copista-28m | 2529 | 2 | 0.288 |
| olimpic-audiveris | 2529 | 217 | 0.680 |

## olimpic-copista-2m vs olimpic-copista-28m (2526 lines with output from both)

Spearman of per-line NED: 0.815 (95% CI 0.791-0.835)

| error category | lines with it (a / b) | phi (95% CI) |
|---|---|---|
| wrong note | 2093 / 1996 | 0.576 (0.534-0.616) |
| entire measure insert/delete | 768 / 677 | 0.706 (0.676-0.737) |
| entire staff insert/delete | 394 / 346 | 0.720 (0.681-0.758) |
| wrong accidental | 559 / 431 | 0.605 (0.567-0.642) |
| wrong articulation | 684 / 600 | 0.746 (0.716-0.776) |
| wrong barline | 144 / 130 | 0.700 (0.633-0.762) |
| wrong clef | 773 / 748 | 0.841 (0.819-0.865) |
| wrong crescendo | 863 / 878 | 0.843 (0.821-0.865) |
| wrong diminuendo | 845 / 804 | 0.841 (0.819-0.863) |
| wrong direction | 1128 / 1169 | 0.937 (0.924-0.951) |
| wrong dot | 345 / 328 | 0.618 (0.569-0.663) |
| wrong dynamic | 1583 / 1531 | 0.776 (0.751-0.800) |
| wrong flag/beam | 1515 / 1351 | 0.618 (0.587-0.648) |
| wrong keysig | 280 / 180 | 0.584 (0.528-0.635) |
| wrong note head | 324 / 279 | 0.575 (0.524-0.624) |
| wrong ornament | 426 / 376 | 0.750 (0.713-0.787) |
| wrong slur | 1737 / 1655 | 0.710 (0.679-0.738) |
| wrong staff group | 570 / 471 | 0.731 (0.698-0.763) |
| wrong staff group name/abbrev | 1988 / 2085 | 0.721 (0.687-0.755) |
| wrong tie | 806 / 811 | 0.681 (0.649-0.712) |
| wrong timesig | 145 / 127 | 0.816 (0.762-0.863) |
| wrong tuplet | 461 / 435 | 0.794 (0.762-0.825) |

## olimpic-copista-2m vs olimpic-audiveris (2311 lines with output from both)

Spearman of per-line NED: 0.184 (95% CI 0.144-0.225)

| error category | lines with it (a / b) | phi (95% CI) |
|---|---|---|
| wrong note | 1909 / 2290 | 0.052 (-0.000-0.107) |
| entire measure insert/delete | 665 / 1304 | 0.079 (0.038-0.120) |
| wrong accidental | 519 / 782 | 0.279 (0.238-0.321) |
| wrong articulation | 624 / 1651 | 0.177 (0.143-0.213) |
| wrong barline | 137 / 151 | 0.438 (0.366-0.507) |
| wrong clef | 689 / 652 | 0.382 (0.340-0.421) |
| wrong crescendo | 802 / 775 | 0.743 (0.714-0.771) |
| wrong diminuendo | 779 / 708 | 0.753 (0.724-0.782) |
| wrong direction | 1037 / 1777 | 0.385 (0.352-0.416) |
| wrong dot | 318 / 1091 | 0.236 (0.198-0.272) |
| wrong dynamic | 1455 / 1749 | 0.367 (0.327-0.407) |
| wrong flag/beam | 1378 / 1949 | 0.203 (0.162-0.244) |
| wrong keysig | 243 / 793 | 0.058 (0.015-0.101) |
| wrong note head | 293 / 678 | 0.057 (0.015-0.100) |
| wrong ornament | 404 / 625 | 0.302 (0.257-0.345) |
| wrong slur | 1597 / 2058 | 0.356 (0.317-0.397) |
| wrong staff group | 479 / 113 | 0.038 (-0.005-0.085) |
| wrong tie | 757 / 781 | 0.271 (0.231-0.312) |
| wrong timesig | 129 / 141 | 0.411 (0.333-0.486) |
| wrong tuplet | 421 / 532 | 0.525 (0.481-0.567) |

## olimpic-copista-28m vs olimpic-audiveris (2311 lines with output from both)

Spearman of per-line NED: 0.192 (95% CI 0.153-0.235)

| error category | lines with it (a / b) | phi (95% CI) |
|---|---|---|
| wrong note | 1808 / 2290 | 0.060 (0.009-0.112) |
| entire measure insert/delete | 580 / 1305 | 0.086 (0.046-0.123) |
| wrong accidental | 397 / 781 | 0.281 (0.238-0.321) |
| wrong articulation | 546 / 1651 | 0.196 (0.162-0.229) |
| wrong barline | 118 / 151 | 0.408 (0.334-0.479) |
| wrong clef | 658 / 651 | 0.415 (0.374-0.455) |
| wrong crescendo | 809 / 776 | 0.721 (0.690-0.750) |
| wrong diminuendo | 742 / 707 | 0.768 (0.740-0.797) |
| wrong direction | 1071 / 1777 | 0.400 (0.367-0.431) |
| wrong dot | 299 / 1091 | 0.240 (0.200-0.276) |
| wrong dynamic | 1397 / 1749 | 0.346 (0.308-0.384) |
| wrong flag/beam | 1223 / 1948 | 0.200 (0.161-0.238) |
| wrong keysig | 159 / 793 | 0.052 (0.010-0.095) |
| wrong note head | 246 / 678 | 0.080 (0.039-0.122) |
| wrong ornament | 353 / 624 | 0.308 (0.263-0.352) |
| wrong slur | 1509 / 2057 | 0.340 (0.302-0.380) |
| wrong staff group | 382 / 113 | 0.040 (-0.007-0.086) |
| wrong tie | 769 / 781 | 0.260 (0.217-0.302) |
| wrong timesig | 111 / 141 | 0.332 (0.254-0.409) |
| wrong tuplet | 400 / 532 | 0.538 (0.494-0.582) |
