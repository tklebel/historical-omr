# Audit of guarantee proofs, 2026-10-10 ~01:50Z (opus auditor, before M0)
Verdict: M0 NOT reached. Each guarantee has code + tests that catch the breaks in ops/proofs.d, but the
auditor found 22 breaks the tests miss, real bugs, and promised parts not built. Findings, per guarantee:

G1 — missed breaks: PDF %%EOF check off; expected-kind mismatch check off. Bugs: with no expected_kind a
plain-text "404 Not Found" body is STORED; a torn last ledger line followed by the next run's append makes
Ledger.latest() raise JSONDecodeError (whole stage unreadable); killed between rename and sidecar write ->
file without its metadata forever (put returns early when the file exists). Not covered: failures by era;
"skipped" status never produced.
G2 — missed break: release() no-op. Not covered: nothing reads PAUSED; reserve() still grants under the line
while paused. Bugs: reservations never expire (crashed job leaks bytes); reserve() runs full du -sb under the
lock every call (won't scale on NFS); du exits 1 when a file vanishes mid-walk -> check=True crashes reserve.
G3 — not built: systematic discovery (RISM/Europeana/DDB enumeration); no bulk runner calls bulk_allowed;
inputs are hand-made dicts, not measured from ledger/store. Missed breaks: min-items, checker-pass-rate,
seconds-per-item checks can each be switched off. Gaming: gate is a caller argument, so a PASS under a
looser gate counts.
G4 — missed breaks: BLOCKING={429} (403/503 no longer trip); User-Agent removed; backoff cap 1e9. Bug: a 302
from an allowlisted host to an unlisted host is FOLLOWED (requests follows redirects). Per-host block counter
updated without a lock across processes.
G5 — diff() never compares unrepresentable counts (a converter dropping slurs/dynamics passes). Missed breaks
(blind on both sides of a round trip): octave clefs dropped, tuplets, grace notes, durations, clef/key/time
comparison switched off. Only 3 files; no per-era counts; no ABC / linearised-MusicXML views.
G6 — "24 Preludes, Op. 28" vs "Prelude Op. 28 No. 4" share no key (a whole-opus volume leaks a test piece);
no composer -> no work key; containment divides by the smaller set, so a 1-n-gram excerpt matches 1.0;
O(n^2) pairs, no LSH. Not built: image-embedding key (path exists, no model, untested); applying at ingest
and before each self-training round; flagging teachers trained on a test archive. Missed breaks: embedding
match off; RISM key removed. Negatives were only 9 Bach chorales from one renderer.
G7 — only 5 of 8 error types (enharmonic, voice, clef, ornament missing); the "measured FAR matches planted
rate" test uses a coin-flip checker that ignores its input; calibration set is Bach chorales not published
human transcriptions; no policy consumes trusted_types; no per-tier noise; no shortcut probes. Missed break:
FRR forced to 0.
G8 — worst-archive scores hard-coded; missed break: strata reduced to archive only; s.pop(0) quadratic.
G9 — confirm tier "once per stage" not enforced; TEDn, paired bootstrap, per-error-type scores untested.
Missed breaks: bootstrap_ci returns [0,0]; paired_bootstrap always -1 (always a win); per-error counts zeroed.
Bugs: sealed-access row written BEFORE scoring (a musicdiff crash burns the one look); read-then-append
without a lock (two concurrent calls both pass); a renamed model gets a fresh look.
G10 — missed break: budget slack 1.10 -> 1.99. Gaming: --diff-filter=A checks only when the prereg was first
added, so editing the rule after results passes; an arm with no manifest.json is never audited. Not built:
seeded data order, checkpoint temp+rename, 3 seeds for the two closest arms, issue-before-GPU.
G11 — deleting the competitor row for a set we lose on still prints the claim (cells come only from the
hand-edited competitors.jsonl); with no baselines.jsonl an "unusable" entry dated 2099 is accepted
(first-run default "9999").
G12 — report() called directly; nothing makes the manager check it or escalates. Bug: two workers on one
stage share one file, so one stuck worker reads as running while the other beats.
