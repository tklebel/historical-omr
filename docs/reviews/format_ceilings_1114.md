# Format ceilings (oracle OMR-NED), 2026-11-14 (ledger row F1)

Oracle = ground-truth MusicXML -> target format -> back to MusicXML -> musicdiff OMR-NED against the ground truth, a failed conversion scored as the harness placeholder (counts as all symbols wrong), as in ops/band/oracle.py. Lower is better. Scorer pieces are those of ops/band/full.py (musicdiff AnnScore + Comparison, DetailLevel.Default; NED = sum ed / sum numsyms, numsyms = GT + prediction symbols). eval/harness.py was not edited; harness.score, load_manifest and the ledger were not called for any set except olimpic-scanned tuning (load_manifest only, no scoring into the ledger). Seeds: deterministic conversion, n=1 run each, no sampling.

Sanity: the tuning-dev run reproduces the existing result files exactly (see Raw output: 0.03183983660958899 LMX, 0.10618679173485708 kern). The NED code was shown failing first: ground truth paired with another page gives NED 0.798 (assert > 0.5), identical files give 0.0 (tmp/f1/selftest.log).

Definitions. NED (placeholders in) = headline oracle. NED (converted only) = same without the items that failed to convert. Inexpressible share = ground-truth symbols (musicdiff classes of ops/band/classes.py) whose class count in the round-tripped file is smaller than in the ground truth, summed per class and item (max(0, gt - back)), over GT symbols of converted items; a lower bound (a class lost in one place and gained elsewhere cancels). "incl. failed" adds all GT symbols of items that did not convert.

## olimpic-scanned tuning-dev: 1396 items in manifest

| format | n scored | NED (placeholders in) | NED (converted only) | inexpressible share (converted items) | inexpressible share (incl. failed) | items failed to convert |
|---|---|---|---|---|---|---|
| LMX | 1396 | 0.0318 | 0.0318 | 0.0396 | 0.0396 | 0 |
| kern (ekern) | 1396 | 0.1062 | 0.0888 | 0.0775 | 0.1109 | 57 |

Failure reasons: kern: to-ekern failed: 1 kern spines: 39; kern: to-ekern failed: musicxml2hum failed: 18

## olimpic-scanned-calib (calibration): 2529 items in manifest

| format | n scored | NED (placeholders in) | NED (converted only) | inexpressible share (converted items) | inexpressible share (incl. failed) | items failed to convert |
|---|---|---|---|---|---|---|
| LMX | 2529 | 0.0308 | 0.0308 | 0.0383 | 0.0383 | 0 |
| kern (ekern) | 2529 | 0.1087 | 0.0883 | 0.0787 | 0.1177 | 109 |

Failure reasons: kern: to-ekern failed: 1 kern spines: 80; kern: to-ekern failed: musicxml2hum failed: 29

## MusiCorpus validation calibration: 206 items in manifest; 8 ground-truth pages cannot be parsed by musicdiff (keysig with no sharps value; the harness would refuse them) and are left out: c026, c030, c052, c054, c059, c075, c088, c154; scored items 198

| format | n scored | NED (placeholders in) | NED (converted only) | inexpressible share (converted items) | inexpressible share (incl. failed) | items failed to convert |
|---|---|---|---|---|---|---|
| LMX | 198 | 0.1249 | 0.1206 | 0.1766 | 0.1840 | 4 |
| kern (ekern) | 198 | 0.8524 | 0.1458 | 0.0481 | 0.9145 | 187 |
| note | | | | | | MusiCorpus kern 0.8524 is converter failure (187 of 198 pages do not convert, scored as placeholder), not a format ceiling |

Failure reasons: lmx: to-lmx failed: AttributeError("'NoneType' object has no attribute 'text'"): 4; kern: to-ekern failed: musicxml2hum failed: 168; kern: to-ekern failed: 3 kern spines: 5; kern: to-ekern failed: 0 kern spines: 1; kern: to-ekern failed: 6 kern spines: 3; kern: to-ekern failed: 1 kern spines: 5; kern: to-ekern failed: 20 kern spines: 1; kern: to-ekern failed: 5 kern spines: 1; kern: to-ekern failed: 10 kern spines: 1; kern: to-ekern failed: 17 kern spines: 2

## Not measurable here

Lieder camera, Quartets camera, Polish, MusiCorpus test and CollabScore have only a sealed 'test' tier in eval/eval_sets.jsonl and no calibration copy. Their ground truth cannot be opened through harness.load_manifest without looking at the sealed tier, so no number exists for them. Measuring them would be a sealed look; that decision is left to the Manager.

## Reading notes

- The MusiCorpus calibration kern ceiling (NED 0.85) is a conversion-coverage failure, not a symbol loss: 187 of 198 pages do not convert (the kern converter accepts exactly two spines, a grand staff; 168 are "musicxml2hum failed", the rest have 0, 1, 3, 5, 6, 10, 17 or 20 spines; why musicxml2hum fails on the 168 was not investigated). Converted pages only (11): 0.146. LMX covers 194 of 198 and gives 0.125 (0.121 converted only); its largest losses are note pitches, durations, beams and lyrics (see lost_by_class in Raw output), (inferred, not checked: lin_worker keeps one part, so multi-part pages would lose the others).
- OLiMPiC (synthetic piano lines): LMX 0.031-0.032, kern 0.106-0.109, same on tuning-dev and the 2,529-system calibration set. The kern gap is mostly its 4% (57/1396) and 4.3% (109/2529) of lines that fail to convert, which count as placeholders (single-spine lines and musicxml2hum failures); on converted lines kern is 0.088-0.089.
- Both formats drop all directions, pedal marks, dynamics, hairpins, barline extras; kern also drops articulations and slurs.

## Commands (from /data/nfs/ruggsea/historical-omr)

    .venv/bin/python tmp/f1/ceiling.py selftest
    for s in tuning olimpic-calib musicorpus-calib; do systemd-run --user --scope -p MemoryMax=16G .venv/bin/python tmp/f1/ceiling.py $s > tmp/f1/$s.log 2>&1; done

(Pool of 6 processes; no GPU. The first musicorpus-calib run crashed on the unscorable ground truths and was rerun after the script handled them; tuning and olimpic-calib ran on the earlier script version, which differs only in that error handling; their outputs contain no such error.)

## Raw output

### Reproduction (tmp/f1/repro.txt)

```
result file oracle.lmx-roundtrip: omr_ned 0.03183983660958899 n_pages 1396 placeholders 0
  this run (tmp/f1/tuning.json): ned_all_failed_as_placeholder 0.03183983660958899
result file oracle.kern-roundtrip: omr_ned 0.10618679173485708 n_pages 1396 placeholders 57
  this run (tmp/f1/tuning.json): ned_all_failed_as_placeholder 0.10618679173485708
tuning lmx top lost classes [lost, gt]: [('extra: direction', [4980, 4980]), ('extra: pedalmark', [4444, 4444]), ('extra: dynamic', [1780, 1780]), ('extra: crescendo', [569, 569]), ('extra: diminuendo', [532, 532]), ('extra: barline', [498, 498])]
tuning kern top lost classes [lost, gt]: [('note: articulations', [5232, 5232]), ('extra: direction', [4834, 4834]), ('extra: slur', [4551, 4551]), ('extra: pedalmark', [4264, 4264]), ('extra: dynamic', [1707, 1707]), ('note: expressions', [1303, 1305])]
olimpic-calib lmx top lost classes [lost, gt]: [('extra: direction', [9911, 9911]), ('extra: pedalmark', [5888, 5888]), ('extra: dynamic', [3284, 3284]), ('extra: crescendo', [1137, 1137]), ('extra: diminuendo', [1130, 1130]), ('extra: barline', [916, 916])]
olimpic-calib kern top lost classes [lost, gt]: [('extra: direction', [9472, 9472]), ('extra: slur', [9185, 9185]), ('note: articulations', [9172, 9172]), ('extra: pedalmark', [5632, 5632]), ('extra: dynamic', [3135, 3135]), ('note: pitches (+accidental)', [2071, 175544])]
musicorpus-calib lmx top lost classes [lost, gt]: [('note: pitches (+accidental)', [7757, 59178]), ('note: notehead/duration', [7191, 55723]), ('note: beams/flags', [6160, 29651]), ('lyric', [3015, 3015]), ('extra: direction', [1051, 1051]), ('note: tuplets', [1036, 2728])]
musicorpus-calib kern top lost classes [lost, gt]: [('note: articulations', [190, 190]), ('note: tuplets', [122, 140]), ('extra: direction', [71, 71]), ('note: expressions', [69, 69]), ('extra: clef', [62, 100]), ('extra: keysig', [56, 308])]
```

### Self-test (tmp/f1/selftest.log)

```
wrong-GT NED 0.7977911098991001 identical NED 0.0
SELFTEST OK
```

### tmp/f1/tuning.json

```
{
 "set": "tuning",
 "n_items": 1396,
 "lmx": {
  "ned_all_failed_as_placeholder": 0.03183983660958899,
  "ned_converted_only": 0.03183983660958899,
  "n_converted": 1396,
  "n_failed": 0,
  "failure_reasons": {},
  "gt_symbols_all": 340112,
  "gt_symbols_in_failed_items": 0,
  "inexpressible_share_converted_items": 0.039560497718398646,
  "inexpressible_share_incl_failed_items": 0.039560497718398646,
  "lost_by_class": {
   "extra: direction": [
    4980,
    4980
   ],
   "extra: pedalmark": [
    4444,
    4444
   ],
   "extra: dynamic": [
    1780,
    1780
   ],
   "extra: crescendo": [
    569,
    569
   ],
   "extra: diminuendo": [
    532,
    532
   ],
   "extra: barline": [
    498,
    498
   ],
   "note: articulations": [
    287,
    5391
   ],
   "extra: repeat": [
    160,
    160
   ],
   "extra: ottava": [
    98,
    98
   ],
   "extra: ending": [
    54,
    54
   ],
   "note: expressions": [
    29,
    1388
   ],
   "note: dots": [
    14,
    5589
   ],
   "lyric": [
    6,
    6
   ],
   "extra: clef": [
    2,
    3240
   ],
   "extra: tempo": [
    2,
    2
   ]
  }
 },
 "kern": {
  "ned_all_failed_as_placeholder": 0.10618679173485708,
  "ned_converted_only": 0.08882227345408213,
  "n_converted": 1339,
  "n_failed": 57,
  "failure_reasons": {
   "to-ekern failed: 1 kern spines": 39,
   "to-ekern failed: musicxml2hum failed": 18
  },
  "gt_symbols_all": 340112,
  "gt_symbols_in_failed_items": 12320,
  "inexpressible_share_converted_items": 0.07749426465563528,
  "inexpressible_share_incl_failed_items": 0.11091052359222844,
  "lost_by_class": {
   "note: articulations": [
    5232,
    5232
   ],
   "extra: direction": [
    4834,
    4834
   ],
   "extra: slur": [
    4551,
    4551
   ],
   "extra: pedalmark": [
    4264,
    4264
   ],
   "extra: dynamic": [
    1707,
    1707
   ],
   "note: expressions": [
    1303,
    1305
   ],
   "note: pitches (+accidental)": [
    758,
    93953
   ],
   "note: tuplets": [
    646,
    22380
   ],
   "extra: crescendo": [
    541,
    541
   ],
   "extra: diminuendo": [
    509,
    509
   ],
   "extra: barline": [
    314,
    478
   ],
   "extra: tremolo": [
    254,
    254
   ],
   "extra: ottava": [
    96,
    96
   ],
   "extra: keysig": [
    92,
    7674
   ],
   "note: beams/flags": [
    83,
    73171
   ],
   "staff groups": [
    75,
    12051
   ],
   "extra: repeat": [
    72,
    160
   ],
   "extra: ending": [
    54,
    54
   ],
   "extra: clef": [
    15,
    3118
   ],
   "extra: tempo": [
    2,
    2
   ]
  }
 }
}
```

### tmp/f1/olimpic-calib.json

```
{
 "set": "olimpic-calib",
 "n_items": 2529,
 "lmx_gt_unscorable": [],
 "lmx": {
  "ned_all_failed_as_placeholder": 0.0308332964530645,
  "ned_converted_only": 0.0308332964530645,
  "n_converted": 2529,
  "n_failed": 0,
  "failure_reasons": {},
  "gt_symbols_all": 610387,
  "gt_symbols_in_failed_items": 0,
  "inexpressible_share_converted_items": 0.0382953765398018,
  "inexpressible_share_incl_failed_items": 0.0382953765398018,
  "lost_by_class": {
   "extra: direction": [
    9911,
    9911
   ],
   "extra: pedalmark": [
    5888,
    5888
   ],
   "extra: dynamic": [
    3284,
    3284
   ],
   "extra: crescendo": [
    1137,
    1137
   ],
   "extra: diminuendo": [
    1130,
    1130
   ],
   "extra: barline": [
    916,
    916
   ],
   "note: articulations": [
    450,
    9551
   ],
   "extra: repeat": [
    242,
    242
   ],
   "extra: ottava": [
    206,
    206
   ],
   "extra: ending": [
    128,
    128
   ],
   "note: expressions": [
    51,
    2169
   ],
   "note: dots": [
    19,
    11912
   ],
   "lyric": [
    6,
    6
   ],
   "extra: clef": [
    4,
    5843
   ],
   "extra: tempo": [
    3,
    3
   ]
  }
 },
 "kern_gt_unscorable": [],
 "kern": {
  "ned_all_failed_as_placeholder": 0.10871753625820513,
  "ned_converted_only": 0.08832107683774452,
  "n_converted": 2420,
  "n_failed": 109,
  "failure_reasons": {
   "to-ekern failed: 1 kern spines": 80,
   "to-ekern failed: musicxml2hum failed": 29
  },
  "gt_symbols_all": 610387,
  "gt_symbols_in_failed_items": 25869,
  "inexpressible_share_converted_items": 0.07868363335260847,
  "inexpressible_share_incl_failed_items": 0.11773022688884265,
  "lost_by_class": {
   "extra: direction": [
    9472,
    9472
   ],
   "extra: slur": [
    9185,
    9185
   ],
   "note: articulations": [
    9172,
    9172
   ],
   "extra: pedalmark": [
    5632,
    5632
   ],
   "extra: dynamic": [
    3135,
    3135
   ],
   "note: pitches (+accidental)": [
    2071,
    175544
   ],
   "note: expressions": [
    2017,
    2020
   ],
   "note: tuplets": [
    1346,
    30268
   ],
   "extra: crescendo": [
    1084,
    1084
   ],
   "extra: diminuendo": [
    1081,
    1081
   ],
   "extra: barline": [
    588,
    874
   ],
   "extra: tremolo": [
    388,
    388
   ],
   "extra: ottava": [
    184,
    184
   ],
   "note: beams/flags": [
    162,
    126043
   ],
   "staff groups": [
    145,
    21780
   ],
   "extra: ending": [
    116,
    116
   ],
   "extra: repeat": [
    94,
    234
   ],
   "extra: keysig": [
    92,
    12882
   ],
   "extra: clef": [
    21,
    5596
   ],
   "extra: timesig": [
    4,
    1326
   ],
   "extra: tempo": [
    3,
    3
   ]
  }
 }
}
```

### tmp/f1/musicorpus-calib.json

```
{
 "set": "musicorpus-calib",
 "n_items": 206,
 "lmx_gt_unscorable": [
  [
   "c026",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c030",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c052",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c054",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c059",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c075",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c088",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c154",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ]
 ],
 "lmx": {
  "ned_all_failed_as_placeholder": 0.12491678690759445,
  "ned_converted_only": 0.12062569417548756,
  "n_converted": 194,
  "n_failed": 4,
  "failure_reasons": {
   "to-lmx failed: AttributeError(\"'NoneType' object has no attribute 'text'\")": 4
  },
  "gt_symbols_all": 171478,
  "gt_symbols_in_failed_items": 1532,
  "inexpressible_share_converted_items": 0.176603156296706,
  "inexpressible_share_incl_failed_items": 0.18395945835617397,
  "lost_by_class": {
   "note: pitches (+accidental)": [
    7757,
    59178
   ],
   "note: notehead/duration": [
    7191,
    55723
   ],
   "note: beams/flags": [
    6160,
    29651
   ],
   "lyric": [
    3015,
    3015
   ],
   "extra: direction": [
    1051,
    1051
   ],
   "note: tuplets": [
    1036,
    2728
   ],
   "extra: keysig": [
    650,
    4780
   ],
   "note: dots": [
    590,
    5289
   ],
   "extra: repeat": [
    454,
    454
   ],
   "extra: barline": [
    378,
    378
   ],
   "extra: clef": [
    370,
    1816
   ],
   "note: articulations": [
    293,
    2327
   ],
   "staff groups": [
    285,
    465
   ],
   "note: expressions": [
    184,
    1239
   ],
   "extra: timesig": [
    153,
    617
   ],
   "extra: slur": [
    144,
    263
   ],
   "extra: tremolo": [
    98,
    132
   ],
   "note: grace": [
    96,
    732
   ],
   "extra: dynamic": [
    65,
    65
   ],
   "extra: crescendo": [
    21,
    21
   ],
   "extra: ending": [
    12,
    12
   ],
   "extra: diminuendo": [
    7,
    7
   ],
   "extra: arpeggio": [
    3,
    3
   ]
  }
 },
 "kern_gt_unscorable": [
  [
   "c026",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c030",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c052",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c054",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c059",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c075",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c088",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ],
  [
   "c154",
   "TypeError(\"'<' not supported between instances of 'NoneType' and 'int'\")"
  ]
 ],
 "kern": {
  "ned_all_failed_as_placeholder": 0.8523717918143903,
  "ned_converted_only": 0.14580522507052618,
  "n_converted": 11,
  "n_failed": 187,
  "failure_reasons": {
   "to-ekern failed: musicxml2hum failed": 168,
   "to-ekern failed: 3 kern spines": 5,
   "to-ekern failed: 0 kern spines": 1,
   "to-ekern failed: 6 kern spines": 3,
   "to-ekern failed: 1 kern spines": 5,
   "to-ekern failed: 20 kern spines": 1,
   "to-ekern failed: 5 kern spines": 1,
   "to-ekern failed: 10 kern spines": 1,
   "to-ekern failed: 17 kern spines": 2
  },
  "gt_symbols_all": 171478,
  "gt_symbols_in_failed_items": 156085,
  "inexpressible_share_converted_items": 0.04807379977912038,
  "inexpressible_share_incl_failed_items": 0.9145488050945311,
  "lost_by_class": {
   "note: articulations": [
    190,
    190
   ],
   "note: tuplets": [
    122,
    140
   ],
   "extra: direction": [
    71,
    71
   ],
   "note: expressions": [
    69,
    69
   ],
   "extra: clef": [
    62,
    100
   ],
   "extra: keysig": [
    56,
    308
   ],
   "extra: slur": [
    56,
    56
   ],
   "note: beams/flags": [
    21,
    3303
   ],
   "extra: repeat": [
    20,
    44
   ],
   "extra: dynamic": [
    19,
    19
   ],
   "extra: tremolo": [
    16,
    16
   ],
   "extra: barline": [
    12,
    28
   ],
   "extra: ending": [
    12,
    12
   ],
   "staff groups": [
    11,
    105
   ],
   "note: pitches (+accidental)": [
    3,
    5393
   ]
  }
 }
}
```

## Cause of the MusiCorpus cells (added 2026-11-11 by the session; partly checked, rest open)
Checked: of the 206 MusiCorpus validation ground-truth files, 172 have one <part>, 34 have 2 to 20 (counts: 2:7, 3:1, 4:1, 5:4, 7:4, 9:2, 10:1, 17:2, 20:12); 181 have one staff, 25 two. ops/band/lin_worker.py linearises ONE part (get_piano_part(), else the first <part>), so every other part of a multi-part page is dropped from the LMX oracle; the kern route takes exactly two spines. Not checked: how much of the LMX loss (0.1249) and of the kern failures (187 of 198) these 34 pages account for (needs the ceiling split by part count: row T86). Until then both MusiCorpus cells read "converter limit, cause unchecked"; the number is unaudited (cold read on sonnet, row T87).
