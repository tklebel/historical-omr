# WORKER_STATE TUPRULE (T198)
Goal: ops/tuplet_restore.py post-rule, apply to SMT matched.s0-2 and 7B bs4.s0-2 tuning preds, score, report docs/reviews/tuplet_restore_rule_1124.md.
Inputs: data/runs/lenient/{matched,bs4}.s{0,1,2}/pred/olimpic-scanned.tuning.jsonl. Outputs: data/runs/tupfix/<src>.s<k>/ (manifest+decode.log copied, pred jsonl).
Definitions: true tuplet tokens 15,772 = nin + tuplet:start + tuplet:stop over all 1,396 truth lines (tmp/band/lmx); 287 tuplet lines = lines with tuplet:start (314 have any nin token).
Scratch scripts: scratchpad/{analyse,evalfix,val_truth}.py.
Status: DONE. Report docs/reviews/tuplet_restore_rule_1124.md; v1 and v3 (minwin 3) scored. Manager message pending.
