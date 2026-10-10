# Second audit of the M0 guarantee proofs, 2026-10-10 ~03:30-05:00Z (opus auditor, repo HEAD 2587e24)

## Verdict

**M0 is not reached yet, but it is close.** The headline number holds: I re-ran all 157 deliberate breaks
myself and all 157 turn the tests red. What does not hold is the step from that number to "every guarantee
is proven". I wrote 24 new, plausible bugs that the 157 rows do not cover, and **19 of the 24 went undetected**.
I also found 6 real bugs in unmodified code. The rows mostly break the checks that the author had already
thought of. Locks, aggregation, version stamping, ordering and the integration between modules are mostly
untested.

The blocker list below is short and mechanical: roughly one test or one-line fix each. After it is done,
M0 as "built and proven at unit level on synthetic and small real data" would be fair to claim.

## 1. What I recomputed

- **Unmodified suite**: I ran each of the 13 test files separately in a scratch copy. 165 passed, 0 failed.
  Slowest files: G7 at 60 s, G6 at 46 s, G9 at 32 s. The machine load average was about 340 on 384 cores.
- **The 157 rows in ops/proofs.d**: I re-ran them with a copy of ops/mutate.sh that also prints the pytest
  exit code. 157 of 157 were red. 156 were real test failures with an assertion or error line; none came from
  a syntax or collection error. 1 was a timeout (exit 124): G4 `if st["consecutive_blocks"] >= TRIP_AFTER:` ->
  `if False:`. With the circuit breaker removed the client retries forever, so a timeout is a fair catch there.
  Note that ops/mutate.sh does not tell a timeout apart from a failed assertion. That should be fixed (F1).
- **Scorer aggregation versus musicdiff itself.** Three Bach chorales with notes shifted up an octave, run
  through the pinned musicdiff: its own Total row gives ED 786 / numsyms 4214 = 0.1865. The harness's pooled
  `_ned` gives the same number. A mean of per-page ratios would give 0.229. So the code is right today, but
  no test pins it (see N9a).

## 2. New plausible bugs (my mutations, run sequentially)

I ran these with the same procedure as ops/mutate.sh (copy the repo, apply the sed, run pytest with a 120 s
timeout). rc=0 means GREEN, i.e. the tests are blind to the bug. I re-ran N1a, N12a and N2a through the real
`ops/mutate.sh`; all three printed `GREEN (blind!)`.

| id | file | sed | result | why it matters |
|---|---|---|---|---|
| N1a | ingest/store.py | `s/                    rows\[r\["item"\]\] = r/                    rows.setdefault(r["item"], r)/` | **GREEN (blind)** | "latest row wins" becomes "first row wins"; no test writes two rows for one item |
| N1b | ingest/store.py | `s/    _atomic_write(q \/ sha, data)/    pass/` | **GREEN (blind)** | quarantine keeps the reason but loses the bytes; tests count only the .json files |
| N1c | ingest/store.py | `s/    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")/    tmp = path/` | **GREEN (blind)** | the store write is no longer temp+rename; the core G1 promise is untested |
| N1d | ingest/store.py | `s/        if missing or extra or sum/        if missing or sum/` | RED | `assert 97 == 96` |
| N2a | ingest/budget.py | `s/        fcntl.lockf(f, fcntl.LOCK_EX)/        pass/` | **GREEN (blind)** | lock removed: two concurrent reservers can both pass. No concurrency test in G2 |
| N2b | ingest/budget.py | `s/^MEASURE_MAX_AGE_S = 600/MEASURE_MAX_AGE_S = 10**12/` | **GREEN (blind)** | usage cache never expires, so bytes written without a reservation are never seen |
| N2c | ingest/budget.py | `s/^PAUSE_AT = 0.80/PAUSE_AT = 0.95/` | RED | caught |
| N3a | ingest/canary.py | `s/    keys = \[i.get("phash_cluster") or i\["sha"\] for i in decoded\]/    keys = [i["sha"] for i in decoded]/` | **GREEN (blind)** | near-duplicate (pHash) dedup in the canary gate is not exercised by any test |
| N4a | ingest/polite.py | `s/            fcntl.lockf(f, fcntl.LOCK_EX)/            pass/` | **GREEN (blind)** | per-host rate-limit lock removed: N parallel crawlers each read the same "last" time and fire together. The interval test is sequential (test_g4_polite.py:115-120) |
| N4b | ingest/polite.py | `s/                wait = max(wait, float(retry_after))/                pass/` | **GREEN (blind)** | Retry-After is ignored; the only Retry-After test checks the upper cap, not that it is honoured |
| N4c | ingest/polite.py | `s/timeout=self.timeout_s, allow_redirects=False)$/timeout=self.timeout_s)/` | **GREEN (blind)** | robots.txt redirects get followed, possibly to an unlisted host |
| N5a | ir/score_ir.py | `s/"artic": sorted(a.name for a in el.articulations),/"artic": [],/` | **GREEN (blind)** | a converter that drops all staccatos and accents passes the round trip |
| N5b | ir/score_ir.py | `s/        if len(pa\["measures"\]) != len(pb\["measures"\]):/        if False:/` | **GREEN (blind)** | `zip` then truncates, so a converter that drops trailing measures passes |
| N6a | firewall/keys.py | `s/^SYM_THRESHOLD = 0.5/SYM_THRESHOLD = 0.99/` | **GREEN (blind)** | no noisy positive exists. Measured (my script, 5 seeds each): bwv66.6 with 1% / 3% / 5% / 10% note errors gives containment 0.95-0.98 / 0.80-0.84 / 0.68-0.74 / 0.38-0.53. At 0.99 even a 1% error rate leaks |
| N6b | firewall/keys.py | `s/        self.parent\[self.find(a)\] = self.find(b)/        self.parent[a] = b/` | RED | `KeyError: 'transposed'` |
| N6c | firewall/keys.py | `s/    if sn and not any(k.startswith(sn + "\|") for k in keys):/    if False:/` | **GREEN (blind)** | the whole composer+title key (the only work key for scans with no catalogue number) can be deleted unnoticed |
| N7a | eval/calibrate.py | `s/            bad = corrupt(usable\[i % len(usable)\], kind, rnd)/            bad = corrupt(usable[0], kind, rnd)/` | RED | caught |
| N7b | eval/calibrate.py | `s/    a, b = rounds\[-patience - 1\], rounds\[-1\]/    a, b = rounds[-2], rounds[-1]/` | **GREEN (blind)** | proxy tripwire `patience` is ignored |
| N8a | train/select.py | `s/        quota \*= 2/        quota *= 1/` | RED | caught |
| N9a | eval/harness.py | `s/    return sum(p\["ed"\] for p in pages) \/ tot if tot else 0.0/    return sum(p["ed"] \/ p["numsyms"] for p in pages) \/ len(pages) if tot else 0.0/` | **GREEN (blind)** | the headline metric definition is unpinned. 0.1865 becomes 0.229 on the 3-chorale check above |
| N9b | eval/harness.py | `s/    return h.hexdigest()\[:16\]/    return "constant"/` | **GREEN (blind)** | harness hash is constant: the "frozen, versioned" stamp is never tested |
| N9c | eval/harness.py | `s/"per_archive": {a: _ned(\[p for p in pages if p\["archive"\] == a\])/"per_archive": {a: _ned(pages)/` | **GREEN (blind)** | every archive gets the global number. The mandatory per-archive table and the worst-archive headline become meaningless |
| N10a | train/decide.py | `s/    best, second = ranked\[0\], ranked\[1\]/    best, second = ranked[0], ranked[-1]/` | **GREEN (blind)** | the CI is computed against the WORST arm, not the runner-up. Every test has exactly 2 arms |
| N12a | ops/heartbeat.py | `s/^KEEP = 500/KEEP = 1/` | **GREEN (blind)** | tests set `.samples` by hand and never go through `beat()` truncation. The real bug behind it is B1 |

Totals: 24 new mutations; 19 GREEN (blind), 5 RED.

## 3. Real bugs in unmodified code (shown by running it)

All probes ran in scratch with `OMR_DATA` in scratch. Scripts: scratchpad `probe.py`, `hb.py`, `sym.py`.

- **B1 (G12): escalation can never fire for a stuck worker that keeps beating.** `KEEP = 500`
  (heartbeat.py:139) caps the sample history. `last_progress` (heartbeat.py:180-181) then falls back to the
  oldest kept sample, so the measured age saturates at 500 x the beat interval. Probe: progress stops, then
  the worker beats every 5 s for 3 h. `report()` says `FLAT last_progress_age_s 2495 (true age 10800)` and
  `escalations(..., 2)` returns `[]`. So `ops/heartbeat.py --escalate` with the default 2 h, which the
  manager tick runs, is silent for exactly the timer-thread or retry-loop hang it exists to catch.
- **B2 (G1+G3): the canary cannot measure a stage run through `run_stage`.** `run_stage` writes only
  `_extras(meta)` (store.py:197-215): no sha, no seconds, no bytes. `measure_from_ledger` (canary.py:40-45)
  reads those fields. Probe: 300 PNGs stored through `run_stage`, then measured from the ledger, gave
  `duplicate_rate 0.9967, survivors_per_gb 0.0, seconds_per_item 0.0`. Two consequences: a real source fails
  the gate as "duplicates", and the s/item check passes vacuously at 0.0. The unit test only passes because
  it builds the metadata by hand (test_g3_canary.py:87-104).
- **B3 (G1): `Ledger.latest()` orders across worker files by FILE NAME, not time** (store.py:164-168). Probe:
  worker w1 records `failed`, later worker w0 records `done`; `latest()` returns `failed`. The module
  promises one file per (stage, worker) and "the latest row per item wins" (store.py:7-8).
- **B4 (G5): the corpus report's counts are wrong.** roundtrip_report.py:84 and :88 build
  `Counter({k: n for r in tried ...})`, a dict comprehension, so each category keeps the LAST file's count
  instead of the sum. Visible in data/reports/g5_roundtrip_music21corpus.md: "unrep:spanner:Diminuendo: 6
  (18 files)" claims a count smaller than the number of files it appears in. The "top unrepresentable
  classes" list has the same bug. Every per-class number in that report is unusable until it is regenerated.
- **B5 (G1): API error bodies are stored as good files.** `{"error": "Not Found", "status": 404}` is stored
  with no expected kind and also with `expected_kind="json"`. An OAI-PMH `<error code="badArgument">`
  response is stored as `xml`. The plain-text 404 case from audit 1 is fixed; this is its JSON/XML twin, and
  IIIF/OAI/JSON APIs are the main crawl route (PLAN Part B).
- **B6 (repo adapter): the docstring promises what the code does not do.** repo_fetch.py:3-5 says "verify
  every file (G1 sniff/decode rules)". Lines 55-63 only compare sizes; `store.verify` is never called. Also
  `snapshot_download` (line 53) bypasses `Polite`, so G4 does not cover the actual download. This is the
  adapter Phase 1 is about to use for Transcoda / polish-scores (STATE.md, issue #4).

## 4. First-audit findings: status (checked in code, not from commit messages)

| G | finding (audit 1) | status | evidence |
|---|---|---|---|
| G1 | PDF %%EOF break missed | fixed | store.py:83; test 125-129; G1 row 6 |
| G1 | expected-kind mismatch break missed | fixed | store.py:63; test 132-136 |
| G1 | "404 Not Found" text stored | fixed for text; **partial** overall | store.py:65-66; JSON/XML error bodies still stored (B5) |
| G1 | torn ledger line breaks latest() | fixed | store.py:151-154, 160-172; test 139-148 |
| G1 | killed between rename and sidecar | fixed | store.py:103-110; test 151-158 |
| G1 | failures by era | fixed | failure_report(key) store.py:188; test 161-168 |
| G1 | "skipped" never produced | **not fixed** | no code path writes `skipped` (grep) |
| G2 | release() no-op missed | fixed | G2 row 7; test 52-56 |
| G2 | nothing reads PAUSED | **partial** | only `reserve()` reads it (budget.py:108); Polite and any job already holding a reservation keep going |
| G2 | reservations never expire | fixed | 48 h expiry budget.py:29-30, 83-86, 110-115; test 71-78 |
| G2 | full du under lock every call | **partial** | cached 600 s (budget.py:65-71), but when stale it still runs `du -sb` over the whole tree under the lock (budget.py:107-116) |
| G2 | du exit 1 crashes | fixed | budget.py:74; test 99-107 |
| G3 | systematic discovery not built | **partial** | RISM only (discover_rism.py); no Europeana/DDB; no ledger, not resumable, HTTP status not checked before `.json()` (line 35, 62) |
| G3 | no bulk runner calls bulk_allowed | **not fixed** | no caller outside canary.py (grep); repo_fetch.py does not call it |
| G3 | inputs hand-made, not measured | **partial** | measure_from_ledger exists but does not work with run_stage (B2) |
| G3 | min-items / checker / s-per-item breaks missed | fixed | G3 rows 8-10 |
| G3 | gate as caller argument | fixed | canary.py:69-75; gate_hash checked in bulk_allowed :98-103 |
| G4 | BLOCKING={429}, UA removed, cap 1e9 missed | fixed | rows 8-10; tests 123-142 |
| G4 | 302 to unlisted host followed | fixed | manual redirects polite.py:151-159; tests 145-164 |
| G4 | block counter without lock | fixed | flock polite.py:77-97; test 167-178 |
| G5 | diff() ignores unrepresentable counts | fixed | score_ir.py:146-149; rows 7-8 |
| G5 | octave clef / tuplet / grace / dur / clef-key-time breaks missed | fixed | G5 rows 9-16 |
| G5 | only 3 files | **partial** | 400-file music21 corpus report exists, but its counts are wrong (B4). MusicXML self-round-trip is identical on only 347 of 399 files, kern on 211 |
| G5 | per-era counts | **not fixed** | report groups by parent folder (composer), not era |
| G5 | ABC / linearised MusicXML views | **not fixed** | DECLARED_LOSSES has only musicxml and kern (score_ir.py:117-120) |
| G6 | whole-opus volume vs single piece | fixed | opus-level key keys.py:65-66; test case line 109 |
| G6 | no composer -> no key | fixed for BWV/RV/Hob | keys.py:30, 62; K./D. are left unkeyed and reported by `unkeyed()` |
| G6 | 1-n-gram excerpt matches 1.0 | fixed | MIN_GRAMS keys.py:26, 98; tests 130-150 |
| G6 | O(n^2), no LSH | **not fixed** | the docstring at keys.py:147 says "the bulk pool uses LSH". No LSH code exists |
| G6 | image-embedding key untested | built, **weak** | embed.py; admitted no gap (embed.py:10): negatives up to 0.977 against a 0.98 threshold, a 0.003 margin measured on 406 synthetic pairs |
| G6 | applied at ingest / before self-training; teacher flag | **not fixed** | find_links has no caller outside tests |
| G6 | embedding / RISM breaks missed | fixed | G6 rows 8-9 |
| G6 | negatives were 9 chorales, one renderer | **partial** | 29 works, 3 Verovio fonts, still synthetic renders, no real scans |
| G7 | 5 of 8 error types | fixed | 9 types calibrate.py:19 |
| G7 | coin-flip "known FAR" test | fixed | real part-0 checker, test 73-89 |
| G7 | calibration set is Bach chorales | **not fixed** (real data, Phase 1) | test 48-59 |
| G7 | no policy consumes trusted_types | **not fixed** | no caller outside tests (grep) |
| G7 | per-tier noise, shortcut probes | **not fixed** | absent |
| G7 | FRR forced to 0 missed | fixed | G7 row 11 |
| G8 | worst-archive scores hard-coded | **not fixed** | test_g8_select.py:34-36 (needs training; acceptable at M0) |
| G8 | strata reduced to archive missed; pop(0) | fixed | G8 rows 7-8; select.py:37 |
| G9 | confirm tier "once per stage" | fixed | harness.py:96-106, 122-134; test 97-105 |
| G9 | TEDn untested | **not fixed** | TODO at harness.py:25; not implemented |
| G9 | bootstrap [0,0], paired always -1, per-error zeroed missed | fixed | rows 15-17; tests 113-133, 172-177 |
| G9 | sealed row written before scoring | fixed | attempted/scored/failed harness.py:127-133; test 65-76 |
| G9 | read-then-append without lock | fixed | flock harness.py:123-124; test 79-94 |
| G9 | renamed model gets a fresh look | fixed in form | keyed on checkpoint_sha256, but the sha is a caller string checked only by regex (harness.py:103). The harness never hashes the weights, so a different 64-hex string buys a new look |
| G10 | slack 1.10 -> 1.99 missed | fixed | row 8; test 154-158 |
| G10 | --diff-filter=A gaming | fixed | `log -1` + uncommitted check decide.py:41-56; tests 116-137. Residual: committer dates are settable (the test itself uses GIT_COMMITTER_DATE) |
| G10 | arm without manifest never audited | fixed | decide.py:68-70; test 146-151 |
| G10 | seeded order, temp+rename checkpoints, 3 seeds | built as helpers | decide.py:74-98; no training code calls them; `decide()` does not call `needs_more_seeds` |
| G10 | issue-before-GPU | **not fixed** | absent (grep) |
| G11 | deleted competitor row still claims | fixed for committed rows | git history check claims.py:51-62; test 100-109 |
| G11 | "unusable" entry dated 2099 accepted | **partial** | refused only when no baselines.jsonl exists (claims.py:45-47). With baselines present the date is self-declared text compared as a string (claims.py:49), so a backdated entry passes |
| G12 | report() not wired to the manager | **partial** | `--escalate` CLI added, but escalation is broken (B1). Nothing in code calls it; STATE.md says the manager tick does |
| G12 | two workers share one file | fixed | per-(stage, worker) files heartbeat.py:142-145; test 64-74 |

Tally of the 56 rows: 30 fixed, 6 fixed or built but with a hole, 8 partial, 12 not fixed. Most of the "not fixed" rows
are parts of the plan that need real data or training, which is acceptable at M0 if listed as such. The
exceptions are G3 (no bulk caller) and G12 (escalation), which are infrastructure.

## 5. Spec claims checked against the tests

- **G6 embedding threshold 0.98, "no gap".** The test is honest (test_g6_firewall.py:210-226). It asserts
  `max(neg) < 0.98` and recall above 0.5 on mild copies. Measured on 29 synthetic renders and 406 pairs, the
  largest negative is 0.977, so the margin is 0.003. On a pool of millions of pages the largest
  different-work cosine will be higher, so the "0 false links" claim will not hold at scale. False links
  only remove training data, so this is the safe direction. The embedding also adds almost nothing: it fires
  only on near-identical re-encodings, which the 256-bit hash already catches (pHash positives up to 38,
  threshold 60). Treat key 2 as "pHash" until a real-scan negative set exists.
- **G6 symbolic key against pseudo-labels.** PLAN G6(3) wants this key checked against pseudo-labels. My
  measurement (5 seeds): at 10% note errors, bwv66.6 containment is 0.38-0.53, Beethoven Op. 18/1 mvt 1 is
  0.57-0.61. Teacher pseudo-labels on historical scans will have error rates at or above that. So the
  current 0.5 threshold will miss some pseudo-labelled copies of test pieces, and no test covers a noisy
  positive (N6a).
- **G6 work identity on real metadata** (probe). "Mendelssohn Bartholdy, Felix" vs "Felix Mendelssohn", same
  Op. 19: no shared key. "Tchaikovsky" vs "Tschaikowsky" Op. 39: no key. "Chopin Nocturne in E-flat major"
  vs "Chopin Nocturne Op. 9 No. 2": no key. Meanwhile "Nocturne in C minor" and "Nocturne in B major" share
  `chopin|title:nocturne`, so different works merge (the safe direction). Surname spelling variants are a
  real leak path; a name-authority mapping (RISM / VIAF id) is needed before Phase 2.
- **G2 `du -sb` as the binding quota.** This is acceptable here. The 1 TB is a policy allowance on a shared
  NFS volume (measured now: 399 TB, 20.9% free; project dir 1,256,551,342 B). The plan says "du on the
  project dir — never df on a mount", and the 5% statvfs floor guards the volume itself. Caveats: `-b` is
  apparent size, not allocated blocks. The cached stale-measure path runs `du` over the whole tree under the
  global lock, which on millions of NFS files can block every reserver for minutes. A cache of 10**12 s goes
  unnoticed (N2b).
- **G9 "refuses on count mismatch".** True and tested, by monkeypatching `_parse_csv` to drop a page
  (test 151-155). Crashed, truncated and empty predictions are tested end to end through real musicdiff:
  `ed == numsyms`, which is NED 1 (test 135-148). Correct at unit level.
- **G9 sealed test tier.** One look per (eval set, checkpoint sha) under a flock, and a crash does not burn
  the look; all of this is tested. The hole is that the sha is self-declared (see the table).
- **G10.** `load_prereg` never checks `pr["tier"]` (decide.py:33-38), so a prereg with `"tier": "test"`
  makes `decide()` select on the sealed tier. The prereg's `rule` and `metric` fields are never read either;
  `decide()` hard-codes one rule. That is fine only if the rule text is generated from the code.
- **G11.** test_g11_claims.py:112-117 asserts that editing a competitor's `ned` is fine. So a quoted number
  can be moved in our favour without any trace in the claim. `cells()` also never checks that a
  `kind: reproduced` competitor actually passed `reproduction_gate` (baselines.jsonl status), and never checks
  that ours and theirs share a `harness_hash`.

## 6. Blockers (fix before the M0 email)

Each needs a test that is first shown failing.

1. **B1 heartbeat escalation saturation.** Store the last-progress time in the file instead of deriving it
   from truncated samples. Add a test that goes through `beat()` for more than KEEP beats (kills N12a).
2. **B2 canary <-> ledger.** `run_stage` must record sha, bytes and seconds, e.g. `fn` returns a dict that
   is stored as extras. Add a test that runs a canary from a real `run_stage` ledger. Also add a test with
   `phash_cluster` (N3a).
3. **B3 ledger ordering across workers.** Order rows by `at` or by a sequence number, not by file name. Add
   a test with two rows per item, which also kills N1a.
4. **Locks unproven: N2a (budget) and N4a (per-host rate limit).** Multi-process crawling is the bulk case
   these exist for. Add a fork test like the one for the harness (test_g9_harness.py:79-94).
5. **G9 scorer integrity: N9a, N9b, N9c.** Pin pooled NED against musicdiff's own `Total:` row. Test that
   the harness hash changes when score_ir.py, harness.py or the pinned commit changes. Use two archives
   with different scores in a test, so per-archive numbers and the worst-archive headline are checked.
   Compute `checkpoint_sha256` inside the harness from a weights path instead of accepting a string.
6. **G10: refuse `tier != "tuning"` in load_prereg.** Add a 3-arm test (N10a).
7. **G1 store atomicity and quarantine bytes (N1b, N1c), and B5.** Reject JSON/XML bodies that are API
   error envelopes, at least per adapter via an `expected` check hook.
8. **B6 repo_fetch.** Call `store.verify`, or remove the claim from the docstring, before issue #4 uses it.
9. **ops/mutate.sh.** Print RED-by-timeout separately from RED-by-assertion (F1 below). Then add the 19
   blind rows above to ops/proofs.d once each is caught.

## 7. Follow-ups (not M0 blockers; due before the phase named)

- G5 (before Phase 2): fix the report aggregation (B4) and regenerate. Add `artic` and measure-count tests
  (N5a, N5b). Per-era counts. ABC / linearised views. The 52 / 399 musicxml and 188 / 399 kern files that do
  not round-trip are real converter losses to triage.
- G6 (before Phase 2 ingest): LSH (or remove the docstring claim at keys.py:147). Composer name authority.
  A noisy-symbolic positive and a decision on the threshold for pseudo-labels (N6a). A title-key test (N6c).
  Wire find_links into ingest and self-training. Teacher-trained-on-test flag. Real-scan negatives for both
  image keys.
- G7 (Phase 3): real calibration set, a policy that consumes `trusted_types`, per-tier noise, shortcut
  probes, and a `patience` test (N7b).
- G8: a stop rule on measured worst-archive numbers (needs training).
- G9: TEDn.
- G10: issue-before-GPU; wire `seeded_order`, `save_checkpoint_atomic` and `needs_more_seeds` into the
  training entry point; note that committer dates can be forged.
- G11: track `ned`/`kind` edits in git history like row deletions. Date unusable entries by their git
  commit, not by a text field. Require `reproduced` status from baselines.jsonl and a matching harness_hash.
- G2: make Polite (and long jobs) honour PAUSED. Measure `du` outside the lock.
- G3: discovery resumable with a ledger; check HTTP status before `.json()`; Europeana / DDB.
- G4: Retry-After honoured test (N4b); robots-redirect test (N4c).
- F1: ops/mutate.sh should report exit 124 as "RED (timeout)", so a slow test file under load cannot pass
  as a catch. Today the G7 file takes 60 s at load ~340, half of the 120 s limit.

## 8. What is explicitly NOT proven yet (real-data parts)

None of these is required for unit-level M0, but none may be claimed as done:
- G6 thresholds on real re-scans and real different-edition pages (all evidence is Verovio renders of the
  music21 corpus).
- G7 FAR/FRR on published human transcriptions (Bach chorales only so far).
- G3 gate numbers on any real source (no canary has run; data/canary does not exist).
- G2 behaviour of `du` at millions of files on NFS.
- G9 reproduction gate on a real baseline (issue #4, Transcoda on polish-scores, not yet run).
- G5 identity on the training and eval corpora (only the music21 corpus, with the failures above).
- G8 / G10 decisions on real training curves.

## Caveats on this audit

- My 24 mutations are a sample chosen by me. "19 of 24 blind" tells you the existing rows are not
  exhaustive. It does not give a coverage rate.
- The rerun of the 157 rows and my mutations used a wrapper script identical to ops/mutate.sh except that it
  prints the exit code and elapsed time. Three of my blind results were confirmed with ops/mutate.sh itself.
- The test timings and the timeout margin were measured at load average ~340. Under heavier load the G7 and
  G6 files could approach the 120 s timeout.
