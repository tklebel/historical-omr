# P7 E10: clean bar solver on round C (evidence only from clean systems)

Written 2026-12-01 05:06Z (ledger UTC authoritative), before any E10 solver output exists. Requested by the lead: E2 is not
clean because it uses homr e12 with the released staff nets (which saw test songs) as x and duration evidence.

## Hypothesis
The E2 solver (scripts/rcsolver.py, code unchanged) using only clean systems as evidence -- x positions and durations from
homr e12 with the clean nets (stored decodes runs/homr-dec/epoch_12cleannets_18b5ef9f.n1396, 1,386 of 1,396 files;
stored score 0.3520), optionally extra durations from hero1 (mix50 s0 step96000 greedy, the only hero1 prediction files on
pippi) and MuSViT 40k (#53 picks, s0/s1) -- lowers OMR-NED of round C + #53 rerank (samebars picks, 3 starts) on held-out
half B by more than 0.005 (mean over 3 starts, all starts negative, song-bootstrap CI excluding zero), lines without
tuplets not worse.

## Matched baseline
Round C #53 samebars picks of the same starts, rescored exactly (results/rc_baseline; tuning all 0.1803 mean). Same
pinned scorer, same lines. Secondary comparison (reported with the same rule): the parameter-free voice-block reset alone
(rcsolver mode "cursor") on the same picks, i.e. does the clean solver add anything beyond the reset.

## Design
- Fixed: E2 frozen parameters (params/E2_frozen.json: c_homr 0.5, c_dot 8, c_len 3; x weights w_same = w_order = 2),
  with P7_HOMR = the clean-nets decodes (x tolerance learned per line from their chords, as in E2). Notes are matched to
  clean homr notes per staff by pitch LCS in (bar, onset, pitch) order; the match rate is reported.
- Chosen on development half A (769 lines; song md5 parity, as E1/E2), mean of 3 starts ("chosen on tuning"):
  C0 clean homr only; C1 C0 + hero1 durations (E6 evidence option) with c_ev in {0.5, 1, 2};
  C2 C0 + hero1 + MuSViT s0/s1 picks with c_ev in {0.5, 1, 2}. Lowest A mean NED wins (ties: simpler).
- Held-out half B (627 lines) run once with the frozen choice; all 1,396 lines reported as well (A part not held out).
- Per-bar repair precision (changed bars, truth notes matched by onset/pitch/duration) reported before line rescoring.

## Decision rule
Valid gain on B vs the #53 baseline: mean gain > 0.005, all 3 starts negative, CI excludes zero, no-tuplet lines not worse.
Beyond-reset claim only if the same rule holds vs reset-alone on B (margin 0.005); otherwise report the solver as adding
nothing beyond the reset under clean evidence.

## Cost
CPU only (~10 min per configuration and start on 24 workers). No GPU.
