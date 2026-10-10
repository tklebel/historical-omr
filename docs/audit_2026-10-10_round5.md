# Fifth audit, 2026-10-10 ~16:50Z (opus-auditor "audit5", code 5f5ca77)

Verdict: QUALIFIED. Every guarantee has at least one proof row that fails on a real assertion, but M0 is not
claimed: a robots-rule break remains, the claim generator can print "beats every competitor" from bad inputs, and the
storage budget can be overrun by a measuring race. Probes: docs/audit_probes_round5/ (mut/ holds every R-row with its
exact sed; results.txt / results2.txt the outcomes).

## Proof run (data/logs/round4_proofs.log)
caught 319, blind or not applied 13, EXIT 0; suite 384 passed (also in reversed and shuffled order, seeds 5 and 11).
- 9 rows MUTATION DID NOT APPLY (stale after round 4): G12 x1, G1 x6, G4 x1, G6 x1.
- G1 `<Error>` row GREEN but equivalent (the lowercase "error" tag rule catches it).
- 3 G9 rows GREEN, a real gap: the note-count guard runs first and hides the musicdiff 0-symbol guard in every test,
  but the guard is reachable: MusicXML ground truth whose notes are all print-object="no" passes the note count; with
  the guard off it is scored (`SCORED gt_numsyms=0 ed=763 numsyms=763`). Needs that case as a test.

## New bugs
- B20 polite: a robots.txt starting with a UTF-8 BOM is ignored entirely; the disallowed path was fetched.
- Claims still print `CLAIM: beats every listed competitor` when:
  C11 a "reproduced" competitor's result file is missing (compared like a quoted one);
  C7 a quoted ned of 52.40 (percent) is compared with our fraction (no [0,1] check);
  C3b verdict time is the result's scored_at, so a later "unreproduced" verdict is ignored;
  C4 tolerance shopping (re-gate at tolerance 0.5); tolerance not fixed per competitor in advance;
  C1 a reproduced verdict made under another harness hash is accepted;
  C2/C2b/C9/C10 claims trust file names, not contents (tuning result / other set / 1 of 40 pages named confirm or
  test); a test-tier claim passes with no sealed_access.jsonl.
  Also: paired comparison accepted against a competitor scored on another ground-truth version (no GT hash in results).
- B21 budget: a du started before a release and finished after it writes a stale number into the cache for 10 min
  (cached 0 MB vs true 500 MB -> 450 MB granted -> 950 MB vs 800 MB pause line).
- B22 `.gt_facts.json` sidecar: keyed by bytes only (not parser/code version); temp name pid-only (8 threads: 2
  FileNotFoundError, 2 of 8 entries kept); written inside the ground-truth folder, which breaks the next repo_fetch
  of that folder.
- Mutation gaps (real): R21 paired_bootstrap interval 25-75%; R49 decide.py gap interval 25-75%; R34 select.py
  unmeasured teacher-pair correlation defaults to independent; R33 keys.py titles with no composer still form
  title-word links; R09 polite crawl_delay("*") ignores a delay set for our user-agent; R51 heartbeat
  CHECKPOINT_EVERY_S 60 -> 3600.

## Fixed and confirmed
B16 robots (22 server answers), B15 repo_fetch (6 patterns), B18 budget (threads and processes, 5 runs each), B11
heartbeat, B12 empty GT (8/8 refused), B17 order independence (50 relabelings, 1 outcome), the 16 previously blind
rows 16/16 RED, 48/56 new breaks RED.

## Second tier
GT/manifest hash in results for paired comparisons; drop rests from the content key (kern vs MusicXML of the same
page: 86/112 equal keys, 26 differ only by rests); title over-links (Anonymous "Kyrie" vs "Kyrie", Hungarian
Rhapsody 2 vs 6, Hungarian Dance 5 vs 1, Eroica Symphony vs Variations, Wachet auf cantata vs chorale); oe/ö
spellings; zero-file fetch returns success; heartbeat resume under the same id wipes history, under a new id leaves
a false FLAT; error bodies: 5 of 19 error shapes stored, 2 of 10 real shapes rejected (`{"message": "Allegro con
brio"}`, `{"id":1,"ok":false,...}`).
