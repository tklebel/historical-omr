# Third audit (opus-auditor), 2026-10-10 ~14:10Z, commit a771549

## Verdict

**QUALIFIED. M0 is not reached as worded yet, but it is close.**

- All six round-2 bugs (B1-B6) are fixed. I checked each one with my own case.
- The regenerated proof file (`data/proofs/PROOFS.md`, commit a771549) shows the suite passing and all 225 deliberate breaks caught.
- The suite passes in reversed order and in two shuffled orders, so I found no order or shared-state dependence.
- But 15 of my 40 new breaks went undetected.
- I found 4 new real bugs in unmodified code. Two of them would let a wrong number ship (G12) or let eval data leak into training (G6).

## Evidence (all recomputed by me)

**1. The regenerated proofs.** `data/proofs/PROOFS.md`, generated 2026-10-10T05:31:29Z at commit a771549. From `round2_proofs.log`:
```
230 passed, 3 warnings in 217.77s (0:03:37)
caught: 225
blind or not applied: 0
  of which caught only by timeout: 0
```

**2. Order and shared state (n=3 full-suite runs, each in its own copy).**
- Reversed order: `230 passed ... in 204.70s`
- Shuffle seed 1: `230 passed ... in 270.67s`
- Shuffle seed 2: `230 passed ... in 285.41s`

No order dependence found.

One leftover risk:
- `firewall/embed.py` hard-codes `TORCH_HOME` to the real repo's `data/torch-cache`, so every scratch copy shares that one cache.

**3. B1-B6, each checked with my own case**

| bug | my check | result |
|---|---|---|
| B1 heartbeat | 100 beats with progress, then 3 h of beats every 5 s with no progress | `last_progress_age_s 10805`, the 2 h escalation fires. **Fixed** |
| B2 canary from `run_stage` | 300 PNGs through `run_stage`, 6 rejected | `decode_rate 0.98, duplicate_rate 0.146` (correct for the repeated colours), `survivors_per_gb 9.8e6`, `s/item 0.0012`. **Fixed** |
| B3 ledger order | w1 `failed`, later w0 `done`, both 1.1 s apart and in the same second | latest = `done` both times. **Fixed** |
| B4 report sums | re-summarised the stored 400-file JSON | matches the regenerated report from 04:29; Diminuendo now `47 (18 files)`. **Fixed** |
| B5 API error bodies | 13 bodies | Named cases rejected: JSON `{"error"...}`, OAI `<error code>`, Europeana, HF. **Still stored as good files:** GitHub rate-limit body `{"message","documentation_url"}`, S3/CloudFront `<Error><Code>NoSuchKey</Code>`, `[{"error":...}]`. **Wrongly rejected:** a valid JSON with `"errors": []`. **Fixed for the named cases, partial overall** |
| B6 `repo_fetch` verifies files | fake snapshot with 6 files | Truncated PNG and parquet are failed. **Fixed.** New problems: (a) a JSON-Lines file named `.json`, which is common on HF, is failed (`Extra data`); (b) a second fetch of the same repo with different `allow_patterns`, or a new revision, raises `RuntimeError ... does not reconcile ... 4 rows not in inputs`, because the ledger stage is keyed by repo only |

**4. 40 new deliberate breaks through `ops/mutate.sh`: 25 caught, 15 blind (n=40).**

I confirmed 8 of the fastest catches by hand. All 8 were real assertion failures, not import errors. One of them, M14, is caught only by a timing assertion: `assert 0.0130 > (0.0120 * 3)`. That could flip under machine load.

Verbatim output, sorted:
```
M01 G1 [rc=1, 3 s] GREEN (blind!)  ingest/store.py  s/len(data) != content_length/len(data) < content_length/
M02 G1 [rc=0, 3 s] RED (caught)    ingest/store.py  s/k = f"{r.get(key, '?')}: /k = f"{r.get('source', '?')}: /
M03 G1 [rc=0, 3 s] RED (caught)    ingest/store.py  s/                    bad += 1/                    pass/
M04 G1 [rc=1, 3 s] GREEN (blind!)  ingest/store.py  s/meta = dict(record, sha256=sha/meta = dict(sha256=sha/
M05 G1 [rc=0, 1 s] RED (caught)    ingest/store.py  s/reason=reason, at=_now()/at=_now()/
M06 G1 [rc=1, 3 s] GREEN (blind!)  ingest/store.py  /b"MM\\x00\*": "tiff",/d
M07 G2 [rc=1, 6 s] GREEN (blind!)  ingest/budget.py  s/now - v\["at"\] <= limit}/now - v["at"] <= limit * 1000}/
M08 G2 [rc=0, 1 s] RED (caught)    ingest/budget.py  s/if used + held + nbytes > BUDGET \* PAUSE_AT:/if used + held > BUDGET * PAUSE_AT:/
M09 G2 [rc=0, 1 s] RED (caught)    ingest/budget.py  s/                    f.write(json.dumps(dict(v, id=k, purged_at=time.time())) + "\\n")/                    pass/
M10 G2 [rc=1, 6 s] GREEN (blind!)  ingest/budget.py  s/ and c\["root"\] == str(root)//
M11 G3 [rc=1, 2 s] GREEN (blind!)  ingest/canary.py  s/ if i.get("checker_pass") is not False})/})/
M12 G3 [rc=1, 2 s] GREEN (blind!)  ingest/canary.py  s/r\["source"\] == source and r\["stage"\] == stage/r["source"] == source/
M13 G4 [rc=1, 23 s] GREEN (blind!)  ingest/polite.py  s/                self._count_ok(host)/                pass/
M14 G4 [rc=0, 1 s] RED (caught)    ingest/polite.py  s/wait = BACKOFF_BASE_S \* 2 \*\* (st\["consecutive_blocks"\] - 1)/wait = BACKOFF_BASE_S/
M15 G4 [rc=1, 22 s] GREEN (blind!)  ingest/polite.py  s/        if parts.scheme not in ("http", "https"):/        if False:/
M16 G5 [rc=1, 7 s] GREEN (blind!)  ir/score_ir.py  s/"offset": _frac(el.offset),/"offset": "0\/1",/
M17 G5 [rc=0, 5 s] RED (caught)    ir/score_ir.py  s/ignore=DECLARED_LOSSES\[view\])/ignore=DECLARED_LOSSES["kern"])/
M18 G5 [rc=1, 5 s] GREEN (blind!)  ir/score_ir.py  s/                    out\["event_count"\] += 1/                    pass/
M19 G5 [rc=0, 1 s] RED (caught)    ir/score_ir.py  /        if name not in {"Tie"}:/{s/.*/        if False:/}
M20 G6 [rc=1, 55 s] GREEN (blind!)  firewall/keys.py  s/        for x in m\[1:\]:/        for x in m[1:2]:/
M21 G6 [rc=0, 27 s] RED (caught)    firewall/keys.py  s/return len(a & b) \/ min(len(a), len(b))/return len(a \& b) \/ max(len(a), len(b))/
M22 G6 [rc=0, 24 s] RED (caught)    firewall/keys.py  s/and uf.find(i) not in test_roots}/and i not in test_roots}/
M23 G6 [rc=0, 25 s] RED (caught)    firewall/keys.py  s/        if items\[a\]\["split"\] != items\[b\]\["split"\]:/        if True:/
M24 G7 [rc=0, 37 s] RED (caught)    eval/calibrate.py  s/z: float = 1.96/z: float = 0.0/
M25 G7 [rc=0, 54 s] RED (caught)    eval/calibrate.py  s/m21.pitch.Accidental(alter + 1 if alter <= 0 else alter - 1)/m21.pitch.Accidental(alter)/
M26 G7 [rc=0, 42 s] RED (caught)    eval/calibrate.py  s/        n.duration.quarterLength \*= 2/        n.duration.quarterLength *= 1/
M27 G7 [rc=0, 24 s] RED (caught)    eval/calibrate.py  s/    for kind in ERROR_TYPES:/    for kind in ERROR_TYPES[:5]:/
M28 G8 [rc=0, 1 s] RED (caught)    train/select.py  s/else 0.3)/else 0.0)/
M29 G8 [rc=0, 0 s] RED (caught)    train/select.py  s/    return ci\[0\] > prev/    return ci[1] > prev/
M30 G9 [rc=0, 41 s] RED (caught)    eval/harness.py  s/    rows = \[r for r in rows if r\["tier"\] == tier\]/    pass/
M31 G9 [rc=1, 49 s] GREEN (blind!)  eval/harness.py  s/    if set(predictions) - {r\["page_id"\] for r in rows}:/    if False:/
M32 G9 [rc=0, 28 s] RED (caught)    eval/harness.py  s/ and pred.stat().st_size > 0//
M33 G9 [rc=0, 16 s] RED (caught)    eval/harness.py  s/            _append_ledger(tier, {"event": "failed".*/            pass/
M34 G9 [rc=1, 53 s] GREEN (blind!)  eval/harness.py  s/    if pa.keys() != pb.keys():/    if False:/
M35 G10 [rc=0, 2 s] RED (caught)    train/decide.py  s/my + slope \* (math.log(target) - mx)/my - slope * (math.log(target) - mx)/
M36 G11 [rc=0, 1 s] RED (caught)    eval/claims.py  s/lo, hi = (x - c\["ned"\] for x in ours\["ci95"\])/lo, hi = (c["ned"] - x for x in ours["ci95"])/
M37 G11 [rc=1, 3 s] GREEN (blind!)  eval/claims.py  s/ and u.get("reason")}/}/
M38 G12 [rc=0, 4 s] RED (caught)    ops/heartbeat.py  s/flat = d\["state"\] == "running" and /flat = /
M39 G12 [rc=0, 4 s] RED (caught)    ops/heartbeat.py  s/>= flat_hours \* 3600/>= flat_hours * 60/
M40 G12 [rc=0, 4 s] RED (caught)    ops/heartbeat.py  s/        if self.samples and total_done > self.samples\[-1\]\[1\]:/        if True:/
```

What the blind ones mean in practice:

- **G1**
  - M01: a file *longer* than its Content-Length is accepted.
  - M04: the stored record loses its source and URL.
  - M06: big-endian TIFFs are wrongly rejected.
- **G2**
  - M07: reservations effectively never expire.
  - M10: the cached disk-usage number is not tied to which directory was measured.
- **G3**
  - M11: pages that failed the checker still count as survivors.
  - M12: a canary PASS for one stage unlocks the bulk run for every stage of that source.
- **G4**
  - M13: the block counter never resets, so a host trips after 5 *scattered* 403/429s rather than 5 in a row.
  - M15: the http/https-only check can be deleted unnoticed.
- **G5**
  - M16: a converter that shifts notes in time passes the round trip.
  - M18: a converter that drops one note inside a voice passes the round trip.
- **G6**
  - M20: only the first two items sharing a work key get linked, so a third copy of a test work stays in training unless another key catches it.
- **G9**
  - M31: predictions for pages not in the manifest are accepted.
  - M34: a paired comparison over different page sets is accepted.
- **G11**
  - M37: an "unusable set" entry with no reason is accepted.

**5. New real bugs in unmodified code (my probes).** Scripts are in `/tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/probes/`.

- **B7 (G12): the heartbeat reports wrong item counts.** `report()` computes "items in the last window" from the capped history of 500 beats. When the window is longer than that history, it reports the whole running total.
  - Probe: a worker doing 1 item per 5 s; the true count in the last 3600 s is 720. Output: `reported done_in_window = 1999 total 1999`.
  - Worse: a worker stuck for 3 h, whose escalation line reads `FLAT, +99 items (total 99)` over 60 min, when it actually did 0.
  - This is exactly the "as of T over window W" number G12 exists to get right.
- **B8 (G6 leak): `clean_split` only protects items marked `split == "test"`.** Probe: a training item sharing `bach|bwv:66` with a `dev` item was kept (`train kept ['tr2', 'x'] removed []`). Tuning-dev, confirm-dev and the calibration set are not shielded unless every caller labels them "test".
- **B9 (G6 leak): the same work with and without a catalogue number gets no shared work key.** Probe: "Piano Sonata Op. 13 Pathetique" → `{'beethoven|op:13'}`, while "Sonate pathetique" → `{'beethoven|title:pathetique sonate'}`. No link. The title key is only added when no catalogue key exists. Library scans often carry only a title.
- **B10 (G4): the per-host rate limit does not hold across threads.** `_wait_turn` uses `fcntl.lockf`, which is per-process. Probe: 4 threads, 1 s minimum interval; the gaps between requests were `[1.0, 0.0, 0.0]`, so three requests fired at once. The docstring of `_host_lock` shows the author knew `flock` is the right call; `_wait_turn` didn't get it.
- **G9, from reading the code, no probe:**
  - Nothing refuses a manifest that lists the same page in two tiers (tuning and test).
  - The sealed-test look is still bought by any *different file* passed as `checkpoint`. Nothing ties the predictions to that file.
  - A Hugging Face model directory is refused (`is_file()`), so callers will pass a single shard or config file.

## What blocks M0

Each needs a test first shown failing:

1. B7 (heartbeat window count).
2. B8 and B9 (firewall leak paths).
3. B10 (thread-safe rate limit).
4. The 15 blind rows, or at least the ones that matter most:
   - G9: M31, M34
   - G6: M20
   - G3: M11, M12
   - G5: M16, M18
   - G4: M13
   - G1: M01, M04
5. `repo_fetch`: key the ledger stage by revision and allow patterns, and accept JSON-Lines files.

The real-data parts (real eval sets, real calibration set, real-corpus G5) are pending by design, as the M0 wording says. They are not blockers.

## Caveats

- The mutations ran through the live repo's `ops/mutate.sh`, which copies the current working tree. That tree is a771549 plus the later `polite.py` change, which only affects M13-M15.
- Order checks, B1-B6 probes and the new-bug probes ran on a scratch copy of the tree at 9fafc54 (a771549 plus STATE.md only).
- My 40 breaks are a sample I chose. "15 of 40 blind" means the existing rows are not exhaustive; it is not a coverage rate.
- NOT CHECKED: this round's G8/G10 code beyond the mutations, `discover_rism.py`, `eval/run_issue4.py` (new), and a fork-based concurrency check of the budget lock.