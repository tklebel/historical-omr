# M0 guarantees proof (T103)

Written 2026-11-22. Method: for each guarantee a copy of the code under data/tmp_m0/gN (tracked source never edited), one or a few lines broken on purpose, the guarantee's own test run there (fails), then the same test on the real repo (passes). All 12 lines have a real failing run; no guarantee had to be left without a failing run. Weaknesses are in the lines and in the notes at the end.

G1 FAILED-ONCE: in a copy of ingest/store.py the HTML-error-page check in verify() was switched off (`if False and kind == "html"...`) | FAILED: `cd data/tmp_m0/g1 && .venv/bin/python -m pytest tests/test_g1_store.py -q -k 'truncated_and_html or kill_at_half or unparseable'` -> exit 1, 1 failed 2 passed, test_truncated_and_html_quarantined `DID NOT RAISE Rejected` | PASSED: `cd . && .venv/bin/python -m pytest tests/test_g1_store.py -q -k 'truncated_and_html or kill_at_half or unparseable'` -> exit 0, 3 passed (truncated file, HTML-as-jpg, kill at 50% rerun, 3% unparseable in failure report)
G2 FAILED-ONCE: in a copy of ingest/budget.py the whole-budget refusal (`if nbytes > BUDGET`) was removed and PAUSE_AT set from 0.80 to 9.0 | FAILED: `cd data/tmp_m0/g2 && .venv/bin/python -m pytest tests/test_g2_budget.py -q -k 'two_gb_request or past_80_percent'` -> exit 1, 2 failed (test_two_gb_request_refused_on_one_gb_budget, test_filling_past_80_percent_pauses_and_mails_once) `DID NOT RAISE BudgetRefused` | PASSED: `cd . && .venv/bin/python -m pytest tests/test_g2_budget.py -q -k 'two_gb_request or past_80_percent'` -> exit 0, 2 passed
G3 FAILED-ONCE: in a copy of ingest/canary.py the duplicate-rate gate (`if m["duplicate_rate"] > gate["max_duplicate_rate"]`) was replaced by `if False` | FAILED: `cd data/tmp_m0/g3 && .venv/bin/python -m pytest tests/test_g3_canary.py -q -k 'ninety_percent'` -> exit 1, 1 failed (test_ninety_percent_duplicates_blocks_bulk) assert any(... FAIL) is False | PASSED: `cd . && .venv/bin/python -m pytest tests/test_g3_canary.py -q -k 'ninety_percent'` -> exit 0, 1 passed
G4 FAILED-ONCE: in a copy of ingest/polite.py the breaker (`if st["consecutive_blocks" >= TRIP_AFTER`) and the allowlist refusal were each replaced by `if False` | FAILED: `cd data/tmp_m0/g4 && .venv/bin/python -m pytest tests/test_g4_polite.py -q -k '429_backs_off_trips or unlisted_host_refused'` -> exit 1, 3 failed (test_429_backs_off_trips_and_stops, test_unlisted_host_refused, test_redirect_to_unlisted_host_refused), 43 s because the client never stops retrying | PASSED: `cd . && .venv/bin/python -m pytest tests/test_g4_polite.py -q -k '429_backs_off_trips or unlisted_host_refused'` -> exit 0, 3 passed in 1.9 s
G5 FAILED-ONCE: in a copy of ir/score_ir.py three lines were disabled: the voice_count difference, the tie field in the IR, the count of unrepresentable expressions | FAILED: `cd data/tmp_m0/g5 && .venv/bin/python -m pytest tests/test_g5_ir.py -q -k 'faulty_converter_is_caught or unrepresentable_symbols_are_counted'` -> exit 1, 3 failed (_drop_second_voice, _drop_ties, test_unrepresentable_symbols_are_counted) | PASSED: `cd data/tmp_m0/g5_ok && .venv/bin/python -m pytest tests/test_g5_ir.py -q -k 'faulty_converter_is_caught or unrepresentable_symbols_are_counted'` -> exit 0, 3 passed. CAVEAT: not on the real repo directory. In .venv, `from ir import score_ir` resolves to a third-party `ir` package in site-packages (ImportError, exit 2, see section G5), so the pass is on a pristine copy `data/tmp_m0/g5_ok` (byte-identical ir/, plus an empty ir/__init__.py)
G6 FAILED-ONCE: in a copy of firewall/keys.py find_links() lost its image-hash match, symbolic match and work-key link (`if False` on each) | FAILED: `cd data/tmp_m0/g6 && .venv/bin/python -m pytest tests/test_g6_firewall.py -q -k 'planted_leaks'` -> exit 1, 1 failed (test_planted_leaks_each_caught_by_their_key), caught set is missing (rescan,image_hash) (recrop,image_hash) (transposed,symbolic) | PASSED: `cd . && .venv/bin/python -m pytest tests/test_g6_firewall.py -q -k 'planted_leaks'` -> exit 0, 1 passed (about 13 s)
G7 FAILED-ONCE: in a copy of eval/calibrate.py filter_policy() trusts any FAR (`elif True`), measure_checker() counts no accepted corrupt label (`accepted += 0`), proxy_tripwire() never trips | FAILED: `cd data/tmp_m0/g7 && .venv/bin/python -m pytest tests/test_g7_calibrate.py -q -k 'octave_blind or known_false_accept or proxy_tripwire or refuses_octave_blind'` -> exit 1, 4 failed (octave-blind checker, known FAR measured back, filter policy refuses octave blind, proxy tripwire) | PASSED: `cd . && .venv/bin/python -m pytest tests/test_g7_calibrate.py -q -k 'octave_blind or known_false_accept or proxy_tripwire or refuses_octave_blind'` -> exit 0, 4 passed
G8 FAILED-ONCE: in a copy of train/select.py stop_rule() never fires and independent_agreement() counts every teacher pair including the correlated one | FAILED: `cd data/tmp_m0/g8 && .venv/bin/python -m pytest tests/test_g8_select.py -q -k 'stop_rule_fires or correlated_teachers_do_not_count'` -> exit 1, 2 failed (test_top_agreement_collapses_and_stop_rule_fires, test_correlated_teachers_do_not_count: 0.4597 where about 0.35 expected) | PASSED: `cd . && .venv/bin/python -m pytest tests/test_g8_select.py -q -k 'stop_rule_fires or correlated_teachers_do_not_count'` -> exit 0, 2 passed
G9 FAILED-ONCE: in a copy of eval/harness.py (the real file untouched, git status clean) the second-look refusal, the placeholder for crashed/empty/truncated predictions, the scored-count check and the reproduction verdict were each disabled | FAILED: `cd data/tmp_m0/g9 && .venv/bin/python -m pytest tests/test_g9_harness.py -q -k 'sealed_test_refuses_second_look or crash_truncated_empty or dropped_page_means_no_number or broken_baseline_fails'` -> exit 1, 4 failed (second look not refused; crash/truncated/empty not NED 1; dropped page: KeyError 2 instead of the refusal text; broken baseline judged reproduced) | PASSED: `cd . && .venv/bin/python -m pytest tests/test_g9_harness.py -q -k 'sealed_test_refuses_second_look or crash_truncated_empty or dropped_page_means_no_number or broken_baseline_fails'` -> exit 0, 4 passed
G10 FAILED-ONCE: in a copy of train/decide.py budget_audit() flags nothing (`if False`) and the tie-break takes the best arm instead of the cheaper | FAILED: `cd data/tmp_m0/g10 && .venv/bin/python -m pytest tests/test_g10_decide.py -q -k 'double_budget_is_flagged or tie_goes_to_cheaper_arm'` -> exit 1, 2 failed (test_double_budget_is_flagged assert 0 == 1, test_tie_goes_to_cheaper_arm picks big not cheap) | PASSED: `cd . && .venv/bin/python -m pytest tests/test_g10_decide.py -q -k 'double_budget_is_flagged or tie_goes_to_cheaper_arm'` -> exit 0, 2 passed
G11 FAILED-ONCE: in a copy of eval/claims.py a cell with no result gets verdict `win` instead of `not run`; second break `"win" if lo < 0` for the CI rule | FAILED: `cd data/tmp_m0/g11 && .venv/bin/python -m pytest tests/test_g11_claims.py -q -k 'all_wins_prints_claim or deleting_a_result_downgrades or tie_is_not_a_win'` -> exit 1, 1 failed (test_deleting_a_result_downgrades_the_claim: 'NO SOTA CLAIM' missing); the -k subset I ran does not catch the CI win-rule break (2 passed); the FULL file `tests/test_g11_claims.py` does catch it (Manager audit 11-22), so cite the full file: `.venv/bin/python -m pytest -q tests/test_g11_claims.py` -> 68 passed on real code, red on both breaks | PASSED: `cd . && .venv/bin/python -m pytest tests/test_g11_claims.py -q -k 'all_wins_prints_claim or deleting_a_result_downgrades or tie_is_not_a_win'` -> exit 0, 3 passed
G12 FAILED-ONCE: in a copy of ops/heartbeat.py report() never marks a running worker FLAT (`flat = False`, a liveness-only reading); independent of that, docs/reviews/g12_heartbeat_proof.md lines 8-10 and 22-23 show the real SIGSTOP run (stopped/w and stuck/w FLAT, beating/w running, FALSE-FLAT no) | FAILED: `cd data/tmp_m0/g12 && .venv/bin/python -m pytest tests/test_g12_heartbeat.py -q -k 'sigstopped_stage_is_flagged or alive_but_not_progressing_is_flat'` -> exit 1, 2 failed (test_sigstopped_stage_is_flagged, test_alive_but_not_progressing_is_flat: 'running' where 'FLAT' expected) | PASSED: `cd . && .venv/bin/python -m pytest tests/test_g12_heartbeat.py -q -k 'sigstopped_stage_is_flagged or alive_but_not_progressing_is_flat'` -> exit 0, 2 passed

## Raw outputs (tails of pytest, last 8 lines)

Break scripts: data/tmp_m0/mk.sh (copy), brk.py (one exact-string replace, asserts one occurrence), t.sh (run). Sandboxes `data/tmp_m0/gN` hold the broken copies; `diff -r` against the real files shows only the listed lines.

### G1

Failing run on the broken copy:
```
$ cd g1 && .venv/bin/python -m pytest tests/test_g1_store.py -q -k truncated_and_html or kill_at_half or unparseable ; echo exit $?
        for name, (data, kind, clen, why) in cases.items():
>           with pytest.raises(store.Rejected, match=why):
E           Failed: DID NOT RAISE Rejected

tests/test_g1_store.py:46: Failed
=========================== short test summary info ============================
FAILED tests/test_g1_store.py::test_truncated_and_html_quarantined - Failed: ...
1 failed, 2 passed, 60 deselected in 1.60s
exit 1
```

Same command after restoring (real code):
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g1_store.py -q -k truncated_and_html or kill_at_half or unparseable ; echo exit $?
...                                                                      [100%]
3 passed, 60 deselected in 1.55s
exit 0
```

### G2

Failing run on the broken copy:
```
$ cd g2 && .venv/bin/python -m pytest tests/test_g2_budget.py -q -k two_gb_request or past_80_percent ; echo exit $?
>           with pytest.raises(budget.BudgetRefused):
E           Failed: DID NOT RAISE BudgetRefused

tests/test_g2_budget.py:41: Failed
=========================== short test summary info ============================
FAILED tests/test_g2_budget.py::test_two_gb_request_refused_on_one_gb_budget
FAILED tests/test_g2_budget.py::test_filling_past_80_percent_pauses_and_mails_once
2 failed, 27 deselected in 0.38s
exit 1
```

Same command after restoring (real code):
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g2_budget.py -q -k two_gb_request or past_80_percent ; echo exit $?
..                                                                       [100%]
2 passed, 27 deselected in 0.08s
exit 0
```

### G3

Failing run on the broken copy:
```
$ cd g3 && .venv/bin/python -m pytest tests/test_g3_canary.py -q -k ninety_percent ; echo exit $?
E         
E           FAIL and False)
E        +  where False = any(<generator object test_ninety_percent_duplicates_blocks_bulk.<locals>.<genexpr> at 0x7d08806f0a00>)

tests/test_g3_canary.py:24: AssertionError
=========================== short test summary info ============================
FAILED tests/test_g3_canary.py::test_ninety_percent_duplicates_blocks_bulk - ...
1 failed, 17 deselected in 0.46s
exit 1
```

Same command after restoring (real code):
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g3_canary.py -q -k ninety_percent ; echo exit $?
.                                                                        [100%]
1 passed, 17 deselected in 0.03s
exit 0
```

### G4

Failing run on the broken copy:
```
$ cd g4 && .venv/bin/python -m pytest tests/test_g4_polite.py -q -k 429_backs_off_trips or unlisted_host_refused ; echo exit $?
E         Actual message: 'localhost:42365: robots unreadable (redirect to localhost:42365, not usable); cannot read the rules, not fetching'

tests/test_g4_polite.py:200: AssertionError
=========================== short test summary info ============================
FAILED tests/test_g4_polite.py::test_429_backs_off_trips_and_stops - Failed: ...
FAILED tests/test_g4_polite.py::test_unlisted_host_refused - AssertionError: ...
FAILED tests/test_g4_polite.py::test_redirect_to_unlisted_host_refused - Asse...
3 failed, 78 deselected in 43.16s
exit 1
```

Same command after restoring (real code):
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g4_polite.py -q -k 429_backs_off_trips or unlisted_host_refused ; echo exit $?
...                                                                      [100%]
3 passed, 78 deselected in 1.87s
exit 0
```

### G5

Failing run on the broken copy:
```
$ cd g5 && .venv/bin/python -m pytest tests/test_g5_ir.py -q -k faulty_converter_is_caught or unrepresentable_symbols_are_counted ; echo exit $?
E        +    where <built-in method get of dict object at 0x7fc9ec5efec0> = {'Dynamic': 1, 'spanner:StaffGroup': 1}.get

tests/test_g5_ir.py:66: AssertionError
=========================== short test summary info ============================
FAILED tests/test_g5_ir.py::test_faulty_converter_is_caught[_drop_second_voice-voice_count]
FAILED tests/test_g5_ir.py::test_faulty_converter_is_caught[_drop_ties-tie]
FAILED tests/test_g5_ir.py::test_unrepresentable_symbols_are_counted - Assert...
3 failed, 33 deselected in 1.80s
exit 1
```

Same command after restoring (real code):
```
$ cd g5_ok && .venv/bin/python -m pytest tests/test_g5_ir.py -q -k faulty_converter_is_caught or unrepresentable_symbols_are_counted ; echo exit $?
...                                                                      [100%]
3 passed, 33 deselected in 2.74s
exit 0
```

### G6

Failing run on the broken copy:
```
$ cd g6 && .venv/bin/python -m pytest tests/test_g6_firewall.py -q -k planted_leaks ; echo exit $?
E         ('transposed', 'symbolic')
E         ('recrop', 'image_hash')
E         ('rescan', 'image_hash')

tests/test_g6_firewall.py:80: AssertionError
=========================== short test summary info ============================
FAILED tests/test_g6_firewall.py::test_planted_leaks_each_caught_by_their_key
1 failed, 128 deselected in 11.68s
exit 1
```

Same command after restoring (real code):
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g6_firewall.py -q -k planted_leaks ; echo exit $?
.                                                                        [100%]
1 passed, 128 deselected in 12.79s
exit 0
```

### G7

Failing run on the broken copy:
```
$ cd g7 && .venv/bin/python -m pytest tests/test_g7_calibrate.py -q -k octave_blind or known_false_accept or proxy_tripwire or refuses_octave_blind ; echo exit $?

tests/test_g7_calibrate.py:131: AssertionError
=========================== short test summary info ============================
FAILED tests/test_g7_calibrate.py::test_octave_blind_checker_is_measured_and_refused_for_octaves
FAILED tests/test_g7_calibrate.py::test_known_false_accept_rate_is_measured_back
FAILED tests/test_g7_calibrate.py::test_filter_policy_refuses_octave_blind_checker_with_reason
FAILED tests/test_g7_calibrate.py::test_proxy_tripwire - AssertionError: asse...
4 failed, 20 deselected in 21.08s
exit 1
```

Same command after restoring (real code):
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g7_calibrate.py -q -k octave_blind or known_false_accept or proxy_tripwire or refuses_octave_blind ; echo exit $?
....                                                                     [100%]
4 passed, 20 deselected in 18.32s
exit 0
```

### G8

Failing run on the broken copy:
```
$ cd g8 && .venv/bin/python -m pytest tests/test_g8_select.py -q -k stop_rule_fires or correlated_teachers_do_not_count ; echo exit $?
E        +    where 0.45970064725116705 = <function independent_agreement at 0x77e9645d58a0>({'id': 'chant0', 'archive': 'chant', 'era': 'x', 'notation': 'cwmn', ...}, {('legato', 'rokot'): 0.9, ('legato', 'transcoda'): 0.1, ('legato', 'smtpp'): 0.1, ('rokot', 'transcoda'): 0.1, ...}, 0.5)
E        +      where <function independent_agreement at 0x77e9645d58a0> = sel.independent_agreement

tests/test_g8_select.py:48: AssertionError
=========================== short test summary info ============================
FAILED tests/test_g8_select.py::test_top_agreement_collapses_and_stop_rule_fires
FAILED tests/test_g8_select.py::test_correlated_teachers_do_not_count - Asser...
2 failed, 9 deselected in 0.54s
exit 1
```

Same command after restoring (real code):
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g8_select.py -q -k stop_rule_fires or correlated_teachers_do_not_count ; echo exit $?
..                                                                       [100%]
2 passed, 9 deselected in 0.08s
exit 0
```

### G9

Failing run on the broken copy:
```
$ cd g9 && .venv/bin/python -m pytest tests/test_g9_harness.py -q -k sealed_test_refuses_second_look or crash_truncated_empty or dropped_page_means_no_number or broken_baseline_fails ; echo exit $?

tests/test_g9_harness.py:252: AssertionError
=========================== short test summary info ============================
FAILED tests/test_g9_harness.py::test_sealed_test_refuses_second_look - Faile...
FAILED tests/test_g9_harness.py::test_crash_truncated_empty_keep_the_denominator
FAILED tests/test_g9_harness.py::test_dropped_page_means_no_number - KeyError: 2
FAILED tests/test_g9_harness.py::test_broken_baseline_fails_reproduction_gate
4 failed, 68 deselected in 6.87s
exit 1
```

Same command after restoring (real code):
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g9_harness.py -q -k sealed_test_refuses_second_look or crash_truncated_empty or dropped_page_means_no_number or broken_baseline_fails ; echo exit $?
....                                                                     [100%]
4 passed, 68 deselected in 7.11s
exit 0
```

### G10

Failing run on the broken copy:
```
$ cd g10 && .venv/bin/python -m pytest tests/test_g10_decide.py -q -k double_budget_is_flagged or tie_goes_to_cheaper_arm ; echo exit $?
E         - cheap
E         + big)

tests/test_g10_decide.py:46: AssertionError
=========================== short test summary info ============================
FAILED tests/test_g10_decide.py::test_double_budget_is_flagged - assert (0 == 1)
FAILED tests/test_g10_decide.py::test_tie_goes_to_cheaper_arm - AssertionErro...
2 failed, 22 deselected in 0.53s
exit 1
```

Same command after restoring (real code):
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g10_decide.py -q -k double_budget_is_flagged or tie_goes_to_cheaper_arm ; echo exit $?
..                                                                       [100%]
2 passed, 22 deselected in 0.14s
exit 0
```

### G11

Failing run on the broken copy:
```
$ cd g11 && .venv/bin/python -m pytest tests/test_g11_claims.py -q -k all_wins_prints_claim or deleting_a_result_downgrades or tie_is_not_a_win ; echo exit $?
        text = cl.render("ours", "confirm")
>       assert "NO SOTA CLAIM" in text and "1 not run" in text
E       AssertionError: assert ('NO SOTA CLAIM' in '# Claim table: ours, tier confirm (generated; do not edit)\n\n| eval set | competitor | kind | theirs | ours (95% CI)...n every usable eval set. Tier: confirm.\n\nSets excluded as unusable (committed before the first baseline run): none\n')

tests/test_g11_claims.py:90: AssertionError
=========================== short test summary info ============================
FAILED tests/test_g11_claims.py::test_deleting_a_result_downgrades_the_claim
1 failed, 2 passed, 65 deselected in 1.26s
exit 1
```

Same command after restoring (real code):
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g11_claims.py -q -k all_wins_prints_claim or deleting_a_result_downgrades or tie_is_not_a_win ; echo exit $?
...                                                                      [100%]
3 passed, 65 deselected in 0.79s
exit 0
```

### G12

Failing run on the broken copy:
```
$ cd g12 && .venv/bin/python -m pytest tests/test_g12_heartbeat.py -q -k sigstopped_stage_is_flagged or alive_but_not_progressing_is_flat ; echo exit $?
E         - FLAT
E         + running)

tests/test_g12_heartbeat.py:61: AssertionError
=========================== short test summary info ============================
FAILED tests/test_g12_heartbeat.py::test_sigstopped_stage_is_flagged - Assert...
FAILED tests/test_g12_heartbeat.py::test_alive_but_not_progressing_is_flat - ...
2 failed, 24 deselected in 3.48s
exit 1
```

Same command after restoring (real code):
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g12_heartbeat.py -q -k sigstopped_stage_is_flagged or alive_but_not_progressing_is_flat ; echo exit $?
..                                                                       [100%]
2 passed, 24 deselected in 3.05s
exit 0
```

### G5 extra: the real repo directory cannot import its own ir package under .venv

Run on the real repo (same test, no break), .venv:
```
$ cd /data/nfs/ruggsea/historical-omr && .venv/bin/python -m pytest tests/test_g5_ir.py -q -k faulty_converter_is_caught or unrepresentable_symbols_are_counted ; echo exit $?
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/test_g5_ir.py:8: in <module>
    from ir import score_ir as ir
E   ImportError: cannot import name 'score_ir' from 'ir' (/data/nfs/ruggsea/historical-omr/.venv/lib/python3.12/site-packages/ir/__init__.py)
=========================== short test summary info ============================
ERROR tests/test_g5_ir.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.59s
exit 2
```

## Addendum 2026-11-22 (G5 on the real repo, and open weak points)
G5 PASSED on the real repo after adding an empty ir/__init__.py (a third-party `ir` package in site-packages had shadowed it): `.venv/bin/python -m pytest -q tests/test_g5_ir.py tests/test_g5_report.py` -> 39 passed. Before the file existed the same command gave an ImportError.
Corrected 11-22 after the Manager's cold audit (29 mutants, 28 caught): (1) G11: the full file tests/test_g11_claims.py catches the CI win-rule break; only my -k subset missed it. (2) G9: the KeyError is only what follows when the guard is deleted; the test matches the exact refusal message. (3) G5: removing the part_count early return in ir/score_ir.py diff() left all 36 tests green; added tests/test_g5_ir.py::test_converter_dropping_a_whole_part_is_caught (fails with the return removed, 1 failed 36 passed; passes with it, 37 passed). Still open: Several breaks changed more than one line, so the single line each test catches is not separated.
