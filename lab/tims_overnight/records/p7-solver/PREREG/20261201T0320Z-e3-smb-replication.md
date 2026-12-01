# P7 E3: SMB dev2 replication of E1 and E2 with frozen settings

Written 2026-12-01 ~03:20Z (ledger UTC authoritative), before any solver output on SMB exists. Done before this prereg:
homr e12 decoded on SMB dev2 (909/909 lines, with the same dump wrapper as E1), scored with the pinned scorer: 0.21068 (new
baseline, n=1; no stored reference exists); round C #53 samebars picks on SMB materialised from shared/inputs and rescored
exactly (0.15163 / 0.15746 / 0.16314, 0 mismatches).

## Hypotheses
H1 (E1 on SMB): homr e12 + E1 solver (params/E1_frozen.json, unchanged) lowers OMR-NED of homr e12 on SMB dev2 by more
than 0.005 (CI excluding zero), lines without tuplets not worse.
H2 (E2 on SMB): round C + #53 rerank + E2 (params/E2_frozen.json, unchanged; x and durations from homr e12+E1 on SMB) lowers
OMR-NED on SMB dev2 by more than 0.005 (mean of 3 starts, all starts negative, CI of the mean excluding zero), lines
without tuplets not worse. The voice-block reset alone is reported as a decomposition.

## Design
No parameter is chosen on SMB. Same code (frozen script hashes in results/E1 and results/E2 FROZEN.sha256; only
environment variables point to SMB manifest/dirs). All 909 SMB dev2 systems (all rows allowed).
Bootstrap by the manifest's song field (2,000 resamples). Per-bar precision reported with the same classes.

## Matched baselines
H1: homr e12 on SMB as decoded here (n=1). H2: round C + #53 samebars on SMB, 3 starts, as stored.

## Kill criteria
None beyond the decision rules; each hypothesis is run once.

## Cost
CPU only, minutes.
