# Stage 1c input audit (issue #33), written 2026-10-30 evening. Status: parts 1-5 done by me, part 6 (outside reader) pending.

## 1. Field fates (one row of data/datasets/pdmx-piano-norm/train.jsonl)
| field | fate |
|---|---|
| id | selection key and data_ids_sha in the manifest; not shown to the model |
| image (PNG path) | read in grey, white rows added (STAFF_PAD 1.4), then for 1c-a/1c-b the scan look (train/degrade.py), then resized to height 256 (width scaled, cap 4096), then SMT augment() as in 1b |
| ekern (target text) | the only target; never touched by the degradation (the function takes no target) |
| score (work id) | used for the leak check and the eval-work exclusion; not shown |
| source | picks the STAFF_PAD value; not shown |
Silence check: the three arms differ only in the image function; the same 8,000 ids (data_ids_sha is compared across the six manifests by ops/check_plan_constants.py's manifest check).

## 2. Rendered inputs read
tmp/audit_1c/ holds 24 random lines plus the 5 longest, each in the three looks (none, page, page+text) exactly as load_image gives them to the model before augment(); targets in target_NN.txt. Made by train/render_audit.py (seed fixed). I looked at montages of the first 6 lines in none/page/page+text and 13 more in page+text, longest included.
Found and fixed by reading: (a) words printed on beams and on each other (first version placed words in the top and bottom 30% of rows, which in these tightly cropped lines is music); now words go only into free rows above and below the music, after allowing for rotation and blur, and never overlap. Both defects now have a test that was shown failing first.
Noted, not changed: neighbour-system ink at the top and bottom edges is a mirrored strip of this line's own staff, so it reads as bars and beams rather than a real next system. Accepted for this table; a real-neighbour version is a later change. On the 5 longest lines the words come out small (limited by the free rows); that is true to the margin available.
Not yet done: reading the 29 targets side by side with the images (I compared three by eye only). This is for the outside reader.

## 3. Same preprocessing on every arm
Same load_image, pad, resize and augment() for 1b and 1c; the look is the only addition, and `--age none` is tested bit-identical to the 1b path (tests/test_degrade.py::test_train_smt_age_none_is_bit_identical_and_age_on_changes_pixels). The eval images go through load_image with no look.

## 4. Window cuts
Context 1,512 target tokens: of the 8,000 lines, 0 are over the limit, longest 1,341 tokens. Width cap 4,096 after the height-256 resize: sample of 800 lines, median width 566, max 2,862, 0 over the cap. No line is cut or squeezed.

## 5. Smoke test shown failing
tests/test_degrade.py, 12 tests plus the train_smt one, run with .venv-gpu. Shown failing: stub module (collection error); constants file without the degrade block (test_ranges_in_constants_file_match_code failed); bleed range set to 0.08 (staff-visible test failed); a beam placed high above the staff (test_words_never_touch_the_music failed for the first version of the word placement); overlap test (failed with the missing placement function before it existed). ops/check_plan_constants.py shown failing on a missing block and on stain 0.15 vs 0.16.

## 6. Outside reader (opus-auditor, 2026-10-30, report in the session scratchpad, verdict QUALIFIED)
Verified by the reader: 8 lines compared with their targets note by note, all match; 0 word pixels land on music in 29 pairs; nothing cut off (music in rows 44-61 to 188-212 of 256); no code path touches a target; the 9 ranges in docs/CONSTANTS.md equal AGE_RANGES. Not checked: lines outside the 29 samples.
Four problems, all handled before any run:
1. Montage files were older than the code. Regenerated after the last change (tmp/audit_1c/montage_*.png, single PNGs too).
2. On long lines almost no words (rotation margin used up the free rows). Fixed together with 3.
3. Words were added after blur, rotation and JPEG, so they were sharper than the music. Now words go on the clean page and get the same blur, rotation and JPEG; the rotation margin is gone. Re-read 11 lines of the new output: words blurred like the music, none on music, long lines have words, two words no longer touch (gap added after the last look).
4. Weak tests: the strength-range test now also requires draws to cover 80% of every range; the staff test runs 30 seeds; the page-look test needs a mean pixel change above 3; the words test switches rotation, blur and neighbour ink off, includes a 3-row tip, and is exact. The words test was shown failing again by shrinking the margins.
Left as is, stated: neighbour-system ink is a mirrored strip of this line's own staff (not a real next system).
