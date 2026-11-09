# Harness fixes, 2026-11-09 (review findings 1-5, PLAN_v2 Part G rule 2)

Edit: eval/harness.py (atomic replace; no scorer process was running: `systemctl --user list-units 'omr-*'` showed 4 failed units, none active; ps showed no scorer).

## Hash
- old harness_hash (formula and files at HEAD): a54b911a7e2d358b (reproduced)
- new harness_hash: 6150e6e287ff504a
- hum2xml: version 3 July 1998, compiled Oct 10 2026, binary sha256 7dd0de89...; Delinearizer: linearized-musicxml 1.0.0, python 3.13.14, source hash 2ae465bd...; BATCH=48
- Every result stamped a54b911a is old-scorer: paired_bootstrap refuses to compare it with a 6150e6e2 result; rescore first.

## Red (new/updated tests against the unchanged harness.py; 16 failed, 53 passed)
Failure lines (tests/test_g9_harness.py, `--tb=line`):
tests/test_g9_harness.py:150: Failed: DID NOT RAISE HarnessRefused
tests/test_g9_harness.py:157: Failed: DID NOT RAISE HarnessRefused
tests/test_g9_harness.py:172: Failed: DID NOT RAISE HarnessRefused
tests/test_g9_harness.py:341: AssertionError: editing train/kern_target.py left harness_hash unchanged
tests/test_g9_harness.py:341: AssertionError: editing train/lmx_target.py left harness_hash unchanged
tests/test_g9_harness.py:341: AssertionError: editing eval/convert_kern.py left harness_hash unchanged
tests/test_g9_harness.py:341: AssertionError: editing train/predict_smt.py left harness_hash unchanged
tests/test_g9_harness.py:349: AssertionError: _hum2xml_version is not part of harness_hash
tests/test_g9_harness.py:349: AssertionError: _lmx_version is not part of harness_hash
tests/test_g9_harness.py:353: AttributeError: module 'eval.harness' has no attribute '_hum2xml_version'
tests/test_g9_harness.py:558: assert (0.175, 0.4) == (0.12666666666666668, 0.45)
tests/test_g9_harness.py:566: TypeError: bootstrap_ci() got an unexpected keyword argument 'legacy_line_level'
tests/test_g9_harness.py:576: Failed: DID NOT RAISE HarnessRefused
tests/test_g9_harness.py:586: KeyError: 'song'
tests/test_g9_harness.py:653: assert [-0.036666666...3333333333334] == [-0.040000000...0000000000001]
tests/test_g9_harness.py:854: AssertionError: the first result file was replaced in place
16 failed, 53 passed in 29.81s

Failed tests (names):
test_confirm_is_one_look_per_set_and_checkpoint_whatever_the_stage_is_called
test_confirm_stage_must_be_listed_in_the_committed_file_and_has_one_look
test_sealed_test_opens_only_for_a_listed_final_candidate
test_harness_hash_covers_the_prediction_converters_and_the_decode_batch[train/kern_target.py-<lambda>]
test_harness_hash_covers_the_prediction_converters_and_the_decode_batch[train/lmx_target.py-<lambda>]
test_harness_hash_covers_the_prediction_converters_and_the_decode_batch[eval/convert_kern.py-<lambda>]
test_harness_hash_covers_the_prediction_converters_and_the_decode_batch[train/predict_smt.py-<lambda>]
test_harness_hash_covers_the_hum2xml_and_delinearizer_versions[_hum2xml_version]
test_harness_hash_covers_the_hum2xml_and_delinearizer_versions[_lmx_version]
test_the_real_converter_versions_are_readable
test_bootstrap_ci_is_the_2_5_to_97_5_percentile_interval_over_songs
test_song_level_ci_is_wider_than_the_line_level_one_and_line_level_is_named_legacy
test_bootstrap_without_a_song_on_every_page_is_refused
test_a_result_carries_songs_and_says_its_ci_is_over_songs
test_paired_bootstrap_interval_is_the_2_5_to_97_5_percentile_of_the_resampled_differences
test_every_tuning_score_is_appended_to_the_tuning_ledger_and_no_result_is_overwritten

## Green (same tests, fixed harness.py)
`python -m pytest tests/test_g9_harness.py tests/test_g11_claims.py tests/test_g10_decide.py -q`: 161 passed (test_g9_harness.py alone: 69 passed).
tests/test_target_lmx.py cannot be collected in .venv (no `transformers`); unrelated to this change.

## Tests added or changed (tests/test_g9_harness.py)
- test_harness_hash_covers_the_prediction_converters_and_the_decode_batch[x4]: editing kern_target, lmx_target, convert_kern, BATCH changes the hash
- test_harness_hash_covers_the_hum2xml_and_delinearizer_versions[x2], test_the_real_converter_versions_are_readable
- test_confirm_is_one_look_per_set_and_checkpoint_whatever_the_stage_is_called (replaces the test that enshrined a second look under a new stage)
- test_confirm_stage_must_be_listed_in_the_committed_file_and_has_one_look
- test_sealed_test_opens_only_for_a_listed_final_candidate (unlisted, >2 entries, missing file; refusals write no ledger row)
- test_bootstrap_ci_..._over_songs, test_song_level_ci_is_wider_..._legacy, test_bootstrap_without_a_song_on_every_page_is_refused, test_a_result_carries_songs_..., R21 paired test over songs
- test_every_tuning_score_is_appended_to_the_tuning_ledger_and_no_result_is_overwritten, test_a_refused_tuning_score_adds_no_ledger_row (the second passes on old code too: a guard, not a red test)
- fixture: manifests carry "song"; allow-lists in tmp. tests/test_g11_claims.py:12 fake pages carry a song.

## Behaviour
- confirm: stage must be in eval/confirm_stages.json (now stage1b, stage1c, both used); refused if (set, checkpoint) already scored under any stage or the stage already has its look on that set.
- sealed: checkpoint hash must be in eval/final_candidates.json (now empty: sealed is closed; max 2 entries). The listing file sha256 is written on each ledger row.
- CI resamples songs. A manifest without `song` (all sealed sets: quartets, lieder, polish, musicorpus, collabscore) gives ci95 None; only olimpic-scanned has songs. Line-level only via legacy_line_level=True.
- tuning: every score appends a row to data/eval/tuning_ledger.jsonl; a result file is never replaced (os.link; rescore goes to <name>.rescore-<time>-<token>.json, ledger row holds the path).
