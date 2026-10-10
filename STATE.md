# STATE — historical-omr

Owner: Claude session in tmux window `historical-omr` on artemis. Reports to `ruggsea-fd` (manager).
Brief: `docs/PLAN_v2.md` (copy of handoff/PLAN_v2.md, 2026-10-09). Started 2026-10-10.

## Plan (what ends the work: M6 — sealed test opened once, generated claim table)
Phase 0 — guarantees G1–G12, each shown failing once on a case it should catch.   ← NOW
Phase 1 — frozen eval harness, eval sets ingested + firewalled, baselines rerun (M1).
Phase 2 — collect symbolic, paired, then unlabelled sources one canary at a time (M2).
Phase 3 — calibrate automatic signals (M3). Phase 4 — compare recipes on GSC1 (M4).
Phase 5 — scale + self-training (M5). Phase 6 — claim (M6).

## Now / next (F0, first 72 h)
- [x] repo + folders + remote + STATE.md
- [ ] G1 store + ledger, G2 budget, G4 politeness, G12 heartbeat — build + failing proof each
- [ ] G5 IR + converters on PDMX/OpenScore/Polish, round-trip suite
- [ ] G9 harness, pinned efficient-musicdiff; non-gated eval sets; LEGATO + Transcoda reproduction
- [ ] pi workers: registry rows from scouted candidates; RISM composer enumeration
- [ ] canaries: IA, BSB, Polona, NB Norway, NDL (only after G1/G2/G3/G4 proven)

## Guarantee proofs (G#, date, what was broken, what went red)
(none yet)

## Storage budget
Budget 1 TB under /data/nfs/ruggsea/historical-omr (Ruggero). Binding measure: `du -sb` of the project
dir (NFS export shows the whole 364 TB filesystem, 80% full on 2026-10-10 — `df` is not our number).
Also stop if filesystem free < 5%. Hard pause at 80% of budget (800 GB) + one email.

## RUGGERO_ASKS (waiting on him; the project works around these)
1. Email the IMSLP admin about a research mirror (until then: IMSLP MediaWiki metadata API + other sources).
2. Accept Hugging Face terms on gated eval sets: guangyangmusic/*, PRAIG/SMB, PRAIG/polish-scores.
3. Storage beyond 1 TB on the `data` server — only when measured survivors-per-TB justify it.
4. Requests in his name: Mozarteum eval set, Detmold MeasureDetector corpus, licence of Craig Sapp repos.

## Decisions log (date — decision — one-line why)
- 2026-10-10 — repo on NFS (artemis), private GitHub ruggsea/historical-omr — plan Part F.
