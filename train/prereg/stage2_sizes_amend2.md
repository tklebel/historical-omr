# Stage 2 sizes, amendment 2: put the 8,000-line column on one kind of hardware

Written 2026-11-08T02:39:58Z, before any of these runs exists. Issue #34. Manager 2026-11-08: if hel stays busy, rerun the 8,000-line rows that ran on hel at Linz so the column is on one kind of hardware.

## Which rows ran on hel (manifests, train/runs/format2.olimpic8k.*)
kern seeds 0-2, kern-then-LMX seeds 0-2 and kern+sep+LMX seeds 0-2 ran on RTX PRO 6000 Blackwell (hel); LMX seeds 0-4 and kern-then-LMX seeds 3-4 ran on H100. The kern rows are already replaced by the Linz rerun (kern.v226, 0.4464, n=3).
## Runs (6)
kern-then-LMX and kern+sep+LMX, 8,000 lines, seeds 0,1,2, Linz H100, same recipe (40,000 steps x 16), vocab 407. Names size.8k.<format>.sN. Same lines (nested subset, seed 0) and same training seeds as the hel runs, so the only differences are hardware and the 7 added vocabulary tokens.
## Pre-registered reading
Hel means (seeds 0-2): kern-then-LMX 0.3564 (sd 0.0035), kern+sep+LMX 0.3766 (sd 0.0108). If the Linz mean differs by less than the larger sd of the two means, hardware does not move the number and both are shown; else the Linz rows replace the hel rows in the size table and the hel rows are a footnote. In both cases the 8,000-line column of the size table uses the Linz rows (kern-then-LMX: Linz seeds 0-2 plus H100 seeds 3-4, n=5, all H100). Budget about 8 H100-h of the 320 GPU-h cap.
