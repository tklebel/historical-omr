# Constants the results rest on (checked daily against code and run manifests)

Written 2026-10-26. PLAN_v2.md is Ruggero's file and is not edited; this file holds the numbers.
`ops/check_plan_constants.py` reads the JSON block below and compares it with the code and with train/runs/stage1b.*/manifest.json.

```json
{
 "train_smt.py": {"HEIGHT": 256, "MAX_W": 4096, "MAX_LEN": 1512, "batch_default": 16, "lr_default": 0.0001},
 "model": {"d_model": 256, "dim_ff": 256, "num_dec_layers": 8, "attn_heads": 4, "use_flash_attn": true},
 "predict_smt.py": {"BATCH": 48},
 "stage2": {"lines": 8000, "steps": 40000, "batch": 16, "dev_set": "olimpic-scanned", "tuning_tier": "tuning", "metric": "omr_ned", "seeds": [0, 1, 2], "switch_frac": "2/3", "vocab_sizes": {"bekern": 226, "lmx": 184, "both": 407}, "next_stage_vocab_sizes_set_2026-11-08": {"bekern": 227, "both": 408, "files": "train/vocab_bekern_v2.json, train/vocab_both_v2.json", "note": "not used by the size grid"}, "max_len": 1512, "lines_dropped_of_8000": {"kern": 14, "lmx": 0, "kern_lmx": 14, "both": 37}},
 "stage1b": {"recipe": "pdmx-piano-norm:1", "sizes": [8000, 16000, 32000], "seeds": [0, 1, 2], "steps": 40000, "batch": 16, "lr": 0.0001, "dev_set": "olimpic-scanned", "tuning_tier": "tuning", "metric": "omr_ned", "smt_commit": "20d8240"},
 "harness": {"SCORER_COMMIT": "646bef943f58aba093d467900908a3a455e1beed", "TIERS": ["tuning", "confirm", "test"]},
 "pdmx_staff_pad": {"STAFF_PAD": {"pdmx-piano-norm": 1.4}},
 "pdmx_line_filter": {"MAX_BARLINES": 8},
 "select": {"PSEUDO_LABEL_SYM_THRESHOLD": 0.25},
 "kern_target": {"KEEP_BEAMS": true, "KEEP_NATURALS": false, "MERGE_PARTS": true},
 "degrade": {"AGE_RANGES": {"paper_grey": [0.78, 1.0], "stain": [0.0, 0.15], "ink_unevenness": [0.0, 0.5], "bleed_frac": [0.0, 0.004], "blur_frac": [0.0, 0.006], "jpeg_quality": [35, 90], "rotation_deg": [-1.0, 1.0], "neighbour_ink_prob": [0.0, 1.0], "neighbour_frac": [0.03, 0.12]}},
 "budget": {"project_cap_gb": 1000, "pause_fraction": 0.8},
 "partg_climb": {"CLIMB_SHARE": 0.3333333333333333, "MAX_GPU_H_PER_001_NED": 10, "MIN_TICKS_BETWEEN_CONFIRM": 5, "MAX_FAILED_CANDIDATES": 3, "MAX_GPU_H_WITHOUT_WIN": 20, "CONFIRM_MIN_GAP_FRACTION": 0.5, "win_gap": 0.02, "win_gap_after_30_candidates": 0.03, "ratio_band": [0.97, 1.03], "slack": 5, "file": "eval/partg_climb.py"}
}
```

STAFF_PAD 1.4 (PDMX images get white rows before the resize so staff-line gaps match OLiMPiC scanned dev: 11.8 px vs 8.5 px at height 256). Decided 2026-10-25 by the historical-omr session after the opus-auditor measurement; amended into train/prereg/stage1b.md on 2026-10-27.
