# Fourth audit (opus-auditor), 2026-10-10, on d0b3c68

## Verdict

**M0 is not reached as worded.** The round-3 fixes work, but I found 8 new real bugs, and 16 of my 44 new deliberate breaks went undetected (n=44). Four of the bugs matter most:
- the crawler fetches pages that robots.txt disallows;
- the claim generator can print "beats every competitor" from invalid comparisons (two separate ways);
- `repo_fetch` downloads files that are never checked and never counted against the budget;
- the storage budget loses reservations when several threads reserve at once.

What did hold:
- B7, B8 and B10 are fixed. B9 is fixed for the exact case I reported last round, but the work-title key still misses 7 of 15 realistic pairs.
- All 15 previously undetected breaks from round 3 are now caught (15/15).
- Every round-3 harness refusal works on my own cases.

## Evidence (all recomputed by me)

**Proof regeneration** (`data/logs/round3_proofs.log`, run on d0b3c68):
```
caught: 274
blind or not applied: 5
  of which caught only by timeout: 0
EXIT 0
```
The suite line in `data/proofs/PROOFS.md` reads `292 passed, 3 warnings in 229.97s`. `pytest --collect-only` on d0b3c68 also gives `292 tests collected`. STATE.md says "suite 296 passed", which is a small wrong number.

The 5 rows that did not count:
```
G12  MUTATION DID NOT APPLY: s/in_window = total - (before\[-1\] if before else 0)/in_window = total/
G12  GREEN (blind!)  ops/heartbeat.py  s/^KEEP = 500/KEEP = 1/
G1   MUTATION DID NOT APPLY: s/"error" in doc or "errors" in doc or //
G4   MUTATION DID NOT APPLY: s/            fcntl.lockf(f, fcntl.LOCK_EX)/            pass/
G6   MUTATION DID NOT APPLY: s/    if sn and not any(k.startswith(sn + "\|") for k in keys):/    if False:/
```

**Commit 0e48b19 (your note).** I re-ran the replacement rows and confirmed each fails on a real assertion. Note: the "G4" label below is wrong for R11, R22 and R33 (my script's fault); they are G1 and G12 rows.
```
R11 G4 [rc=0, 3 s] RED (caught)    ingest/store.py  s/return bool(doc.get("error")) or /return /
R22 G4 [rc=0, 4 s] RED (caught)    ops/heartbeat.py  s/in_window = round(total - _total_at(points, now - window_s))/in_window = total/
R46 G4 [rc=0, 5 s] RED (caught)    ingest/polite.py  s/            fcntl.flock(f, fcntl.LOCK_EX)  # flock.*$/            pass/
R47 G4 [rc=0, 6 s] RED (caught)    ingest/polite.py  s/fcntl.flock(f, fcntl.LOCK_EX)  # flock is per open file.*$/fcntl.lockf(f, fcntl.LOCK_EX)/
R33 G4 [rc=0, 15 s] RED (caught)    ops/heartbeat.py  s/^KEEP = 500/KEEP = 1/
R44 G4 [rc=0, 16 s] RED (caught)    ingest/polite.py  s/fcntl.flock(l.f, fcntl.LOCK_EX)/pass/
R45 G4 [rc=0, 16 s] RED (caught)    ingest/polite.py  s/                fcntl.flock(l.f, fcntl.LOCK_EX)/                pass/
```
- R44 and R45 test the same lock twice.
- **The stale G6 row is still in HEAD** (`ops/proofs.d/G6.tsv:17`) and still does not apply. 0e48b19 did not touch it.

**Round-3 items, my own cases**

B7, heartbeat items-in-window:
```
a steady 4h, w=1h: reported done_in_window=720 total=2879 truth=720
b bursty 5h, w=1h: reported done_in_window=200 total=1075 truth=200
e sparse 7-min beats, w=1h: reported done_in_window=26 total=150 truth=27
f progress then 3h stuck, w=1h: reported done_in_window=0 total=1439 truth=0 state=FLAT
g random 8h, w=2h: reported done_in_window=806 total=2647 truth=806
c resumed at 5000, 30 min, w=1h: reported done_in_window=5359 total=5359 truth=359      <- new bug B11
h steady 30h, w=27h: reported done_in_window=1799 total=1799 truth=1620                 <- B11, window >24 h not refused
```
- Fixed for the case I reported.
- New problem (B11): a worker that resumes and reports its cumulative count is credited with all of it as "done in this window". Windows longer than 24 h silently overstate instead of being refused.

B8, held-out splits: the training copy is removed for every non-"train" split. Same output line for each:
```
B8 heldout split='dev': train kept ['u'] removed ['t']   (same for confirm, tuning, calibration, test, 'Train', '', None)
```
**Fixed.**

B9, work identity across catalogue and title: my original pair now links. 7 of 15 realistic pairs still do not, for example:
```
MISSED  'Winterreise' ['schubert|title:winterreise']  ||  'Die Winterreise' ['schubert|title:die winterreise']
MISSED  'Grande Sonate pathétique' ['beethoven|title:grande pathetique']  ||  'Sonate pathétique' ['beethoven|title:pathetique']
MISSED  'Sonata Hob. XVI:52' ['haydn|hob:xvi.52']  ||  'Sonate Hob XVI 52' ['haydn|title:hob xvi']
MISSED  'Piano Sonata No.8, Op.13' ['beethoven|op:13']  ||  'Sonate pathétique' ['beethoven|title:pathetique']
```
- Articles in other languages ("die", "la", "le") are not stripped.
- One extra distinctive word breaks the match.
- "Hob XVI 52" without a colon is not parsed.
- The image and symbolic keys remain the backstop. Winterreise is on the planned calibration list.

B10, per-host rate limit: 2 processes x 3 threads plus 2 in-process instances x 3 threads:
```
requests 24 (incl robots 12), min gap 0.998 s
```
**Fixed.** Side effect: each thread fetches robots.txt itself (12 of the 24 requests), but they are still paced at 1 request/s.

`repo_fetch`: the stage is now keyed by revision and allow-patterns, and JSON-Lines files are accepted (the proof rows are red). But see B15 below.

Error bodies, 17 realistic cases:
- 11 correctly rejected.
- 5 still stored as good files: Internet Archive's `{}` for a missing item, `{"success": false, "message": ...}`, `{"code": 429, "msg": ...}`, an Apigee `fault` body, AWS `{"Message": ...}`.
- An XML `<error>` with no code attribute is also stored.
- `{"title": "Sonata in C", "status": "published"}` is wrongly rejected.
- **Partial.**

Harness refusals:
```
1a unknown id 't9': REFUSED ... predictions for pages that are not in the manifest
2 same page tuning+test via symlink: REFUSED   | via relpath: REFUSED
2 same page tuning+test via comment: ACCEPTED  | via crlf: ACCEPTED | via date: ACCEPTED | via mxl: ACCEPTED
3 GT kern only clef: REFUSED ... 0 symbols     | whitespace-only: REFUSED (dropped page)
3 GT musicxml no notes: ACCEPTED (gt_numsyms=2 per page, scored NED 1)
4a test via dir: ACCEPTED | 4b weights file inside same dir: ACCEPTED | 4c same dir + junk file: ACCEPTED | 4d copy of weights: REFUSED
ledger scored rows: 3
5b paired across different harness hashes: ACCEPTED
```
- **Page in two tiers:** only byte-identical ground truths are caught. The test fixture's own sealed copies are made by appending a comment, which is exactly the variant that passes.
- **Ground truth with 0 symbols:** caught for kern only. An empty MusicXML ground truth counts as 2 symbols and is scored.
- **Checkpoint directories:** the same weights got 3 sealed-test looks (whole directory, the file inside it, directory plus a junk file). The docstring documents this as a known limit.

Claims "reason" field: whitespace-only reasons are refused (`'\xa0\u2003'` and `'\t\n'` → False). Placeholders `'-'` and `'n/a'` are accepted; code cannot judge content, so this is minor.

**Deliberate breaks** (`ops/mutate.sh` on the live tree, which matched d0b3c68 code; only STATE.md differed)

The 15 previously undetected rows: all RED.
```
M01 G1 RED  M04 G1 RED  M06 G1 RED  M07 G2 RED  M10 G2 RED  M11 G3 RED  M12 G3 RED  M13 G4 RED
M15 G4 RED  M16 G5 RED  M18 G5 RED  M20 G6 RED  M31 G9 RED  M34 G9 RED  M37 G11 RED
```
(Each is a `[rc=0] RED (caught)` line with the same seds as the proofs.d rows; full lines are in `results.txt`.)

44 new breaks: 28 caught, 16 undetected. Verbatim, undetected only:
```
N03 G1 [rc=1, 0 s] GREEN (blind!)  ingest/repo_fetch.py  s/if store.sniff(head) != kind and kind != "json":/if False:/
N06 G1 [rc=1, 3 s] GREEN (blind!)  ingest/store.py  s/            rows\[item\] = r$/            rows[item] = r if r["status"] != "failed" or item not in rows else rows[item]/
N09 G2 [rc=1, 5 s] GREEN (blind!)  ingest/budget.py  s/^            _save(res)$/            pass/
N10 G2 [rc=1, 4 s] GREEN (blind!)  ingest/budget.py  s/return st.f_bavail \/ st.f_blocks/return st.f_bfree \/ st.f_blocks/
N15 G3 [rc=1, 0 s] GREEN (blind!)  ingest/rism_dump.py  s/h = urlsplit(u.strip()).netloc.lower()/h = urlsplit(u.strip()).netloc/
N16 G4 [rc=1, 27 s] GREEN (blind!)  ingest/polite.py  s/rp.can_fetch(USER_AGENT, url)/rp.can_fetch("*", url)/
N21 G5 [rc=1, 6 s] GREEN (blind!)  ir/score_ir.py  s/"tie": \[(n.tie.type if n.tie else "") for n in notes\],/"tie": [(n.tie.type if n.tie else "") for n in notes[:1]],/
N24 G5 [rc=1, 5 s] GREEN (blind!)  ir/score_ir.py  s/    "kern": {"orn"},/    "kern": {"orn", "tie", "artic"},/
N27 G6 [rc=1, 37 s] GREEN (blind!)  firewall/keys.py  s/            if da.get("grams") and db.get("grams"):/            if da.get("grams") and db.get("grams") and da["split"] != db["split"]:/
N30 G7 [rc=1, 39 s] GREEN (blind!)  eval/calibrate.py  s/    n1_, n_1 = sum(errs_a), sum(errs_b)/    n1_, n_1 = sum(errs_a), sum(errs_a)/
N32 G8 [rc=1, 0 s] GREEN (blind!)  train/select.py  s/worst_archive_by_round\[-2\], worst_archive_by_round\[-1\]/worst_archive_by_round[0], worst_archive_by_round[-1]/
N33 G9 [rc=1, 36 s] GREEN (blind!)  eval/harness.py  s/    return \[stats\[int(0.025 \* n)\], stats\[int(0.975 \* n)\]\]/    return [stats[int(0.25 * n)], stats[int(0.75 * n)]]/
N38 G10 [rc=1, 1 s] GREEN (blind!)  train/decide.py  s|        r = json.loads((d / f"{pr\['dev_set'\]}.{pr\['tier'\]}.json").read_text())|        r = json.loads(sorted(d.glob("*.json"))[-1].read_text())|
N40 G11 [rc=1, 4 s] GREEN (blind!)  eval/claims.py  s/                lo, hi = (x - c\["ned"\] for x in ours\["ci95"\])/                lo, hi = ours["omr_ned"] - c["ned"], ours["omr_ned"] - c["ned"]/
N41 G11 [rc=1, 3 s] GREEN (blind!)  eval/claims.py  s/    first_run = min(datetime.fromisoformat/    first_run = max(datetime.fromisoformat/
N42 G12 [rc=1, 17 s] GREEN (blind!)  ops/heartbeat.py  s/        while len(self.checkpoints) > 1 and self.checkpoints\[1\]\[0\] <= cutoff:/        while self.checkpoints and self.checkpoints[0][0] <= cutoff:/
```
Caught (28): N01 N02 N04 N05 N07 N08 N11 N12 N13 N14 N17 N18 N19 N20 N22 N23 N25 N26 N28 N29 N31 N34 N35 N36 N37 N39 N43 N44. Every line is in `results.txt`.

Spread by guarantee:

| guarantee | caught / tried |
|---|---|
| G1 | 5/7 |
| G2 | 2/4 |
| G3 | 3/4 |
| G4 | 3/4 |
| G5 | 3/5 |
| G6 | 2/3 |
| G7 | 1/2 (N30 blind, N28 and N29 count as G7 here, see note) |
| G8 | 1/2 |
| G9 | 3/4 |
| G10 | 1/2 |
| G11 | 1/3 |
| G12 | 2/3 |

I checked 10 of the fast catches by hand (N02 N04 N11 N12 N13 N14 N19 N20 N31 N39). All 10 failed on real assertions, not import errors.

Two extra rows re-creating checks deleted in round 3:
- N45 (put the path into the checkpoint hash): RED.
- N46: GREEN, but it is an equivalent mutant (the "no files" branch still refuses), so it is not a gap.

The undetected breaks that would let a wrong number ship:
- N33: a 50% interval labelled as the 95% CI.
- N40: a quoted competitor compared point against point, so "slightly better" counts as a win.
- N41: an eval set can be declared unusable after baselines have run.
- N38: model selection can read a confirm or test result.
- N30: wrong teacher error correlation.
- N27: symbolic links not followed within training, so the leak chain is broken.
- N16: robots.txt rules that name our crawler are ignored.

**New real bugs (each has a probe script)**

1. **B16, robots rule broken.** A robots.txt that redirects, even on the same host, is treated as "unreachable, assume open". So is a 429 answer.
   ```
   robots mode=301: FETCHED disallowed path (status 200, body 'secret'); server saw ['/robots.txt', '/private/score.pdf']
   robots mode=429: FETCHED disallowed path (status 200, body 'secret'); server saw ['/robots.txt', '/private/score.pdf']
   ```
   - `test_robots_redirect_is_not_followed` locks this behaviour in: robots.txt redirects to "Disallow: /" and the test asserts the fetch succeeds.
   - Your rule says only an absent answer means proceed; a redirect is an answer.
   - On the 6 live hosts recorded as "assumed open" (one request each, as of today): 2 redirect to non-robots pages and 3 return 403 (cpdl, hathitrust, gallica; all three are already stopped). None was a hidden disallow, so nothing has actually been crawled against a rule yet.
2. **B15, `repo_fetch` checks a different file set from the one it downloads.** It filters with `Path.match`; huggingface_hub uses `fnmatch` (hub 2.2.0).
   ```
   ['images/']: reserved 1 bytes; on disk ['images/a/cut.png', 'images/a/ok.png']; .fetch.json {... 'files': 0, 'bytes': 0, 'ledger': {'done': 0, 'skipped': 0, 'failed': 0}}
   ```
   - A truncated PNG is stored unchecked, 1 byte is reserved, and the ledger reconciles cleanly.
   - `data/*.parquet` and `train*` also diverge.
3. **B13, claims ignore the reproduction gate.** A competitor recorded as `unreproduced` in `baselines.jsonl` but listed as `reproduced` in `competitors.jsonl` still counts as a bar:
   ```
   UNREPRODUCED: [... 'win' ..., 'CLAIM: beats every listed competitor on every usable eval set.']
   ```
4. **B14, claims and paired comparisons ignore the harness version.** Our result scored with hash `aaaa` against theirs with `bbbb` still produces `CLAIM: beats every...`. This is live today: the only stored competitor results (Transcoda, 52.40) carry harness hash `d1709b9dcd54dc5f`, while the current harness is `563423b9b450e87f`.
5. **B18, budget reservations race across threads.** This answers your question: yes, `reserve()` races, and badly. The lock is `fcntl.lockf`, which is per process, and the temp file name depends only on the process id, so threads collide. 8 threads x 150 MB on a 1 GB budget, no artificial delay, n=5 runs:
   - `reserve()` returned 4, 6, 5, 3 and 4 reservation ids;
   - `reservations.json` held only 2, 2, 3, 2 and 2 of them;
   - every run also crashed threads with `FileNotFoundError` on the temp-file rename, and one run hit a `JSONDecodeError`.

   Granted reservations are lost, so later checks undercount and the budget can be overrun.
6. **B11, heartbeat.** Resumed workers and windows over 24 h are miscounted (numbers above).
7. **B12, empty ground truth.** The 0-symbol guard catches kern only; an empty MusicXML ground truth (2 symbols) is scored.
8. **B17, leak count depends on page-id order.** Same pool, same 4 training pages removed:
   ```
   test page id 'zz_test': removed 4 training items, per_key leaks reported {'work': 1}
   test page id 'aa_test': removed 4 training items, per_key leaks reported {'work': 4}
   ```
   This is the "real leaks found" number the plan's G6 proof requires and the M2 corpus card would report.

## What blocks M0, most important first

1. B16, robots redirects and 429s. Fix it and invert `test_robots_redirect_is_not_followed`.
2. B13 and B14, claim validity: require a `reproduced` gate verdict and a matching `harness_hash`. Also add tests for N33, N40 and N41.
3. B15: build the expected file list with `huggingface_hub.utils.filter_repo_objects`.
4. B18: switch `budget._locked` to `flock` and give temp files per-thread names. `store._atomic_write` and the heartbeat use the same per-process temp naming.
5. The stale G6 row in HEAD, so the next proof run shows 0 not-applied.
6. Tests for the remaining undetected breaks: N16, N27, N30, N38 first; then N03, N21, N24, N32, N42.
7. Second tier (could be deferred if you choose): B11, B12, B17, the remaining B9 title misses, near-duplicate pages across tiers, and the remaining error-body shapes.

The real-data parts (real eval sets, real calibration set, G5 on the real corpus) are pending by design and are not counted as blockers.

## Caveats

- The proof run and my mutations ran on d0b3c68 code. 0e48b19 changes only proof rows and one test, and I verified its rows separately. I did not look at later commits (7df545d, 53d8fa0: registry work).
- My 44 breaks are a sample I chose, so "16 of 44 undetected" is not a coverage rate.
- B15 is shown with a fake download that calls hub's real filter function, not with a live Hugging Face download.
- Not checked: `ir/roundtrip_report.py` beyond the existing rows, `synth/`, order and shuffle reruns of the suite (done last round), and the full registry and allowlist contents.
- Probe scripts are in `/tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/r4/probes/`: b7.py, b89.py, g9.py, g9b.py, b10.py, robots.py, g2threads.py, g2threads_nosleep.py, test_claims_probe.py, zz_probe_rf.py.
- Mutation rows and results are in `.../scratchpad/r4/mut/` (rows.tsv, rows2.tsv, rows3b.tsv, results.txt).