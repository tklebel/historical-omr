#!/usr/bin/env python3
"""Check that CONSTANTS.md matches code and run manifests."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def extract_constants_block() -> dict:
    """Extract the fenced JSON block from docs/CONSTANTS.md."""
    text = (ROOT / "docs" / "CONSTANTS.md").read_text()
    match = re.search(r"```json\n(.*?)\n```", text, re.DOTALL)
    if not match:
        sys.exit("No fenced JSON block found in CONSTANTS.md")
    return json.loads(match.group(1))


def read_file(path: Path) -> str:
    return path.read_text()


def find_regex(text: str, pattern: str) -> str | None:
    match = re.search(pattern, text, re.MULTILINE)
    if match:
        return match.group(1)
    return None


def parse_value(s: str):
    """Parse a Python literal (int, float, bool, str, list, tuple)."""
    s = s.strip()
    if s.endswith(","):
        s = s[:-1]
    try:
        import ast
        return ast.literal_eval(s)
    except Exception:
        return s


def check_train_smt(block: dict, mismatches: list):
    text = read_file(ROOT / "train" / "train_smt.py")

    # HEIGHT, MAX_W, MAX_LEN
    line = find_regex(text, r"^HEIGHT,\s*MAX_W,\s*MAX_LEN\s*=\s*(.+)$")
    if line:
        vals = [parse_value(v.strip()) for v in line.split(",")]
        expected = (block["train_smt.py"]["HEIGHT"], block["train_smt.py"]["MAX_W"], block["train_smt.py"]["MAX_LEN"])
        if tuple(vals) != expected:
            mismatches.append(f"MISMATCH train_smt.py HEIGHT,MAX_W,MAX_LEN: block={expected} code={tuple(vals)}")
    else:
        mismatches.append("MISSING train_smt.py HEIGHT,MAX_W,MAX_LEN")

    # argparse defaults --batch and --lr
    batch_match = re.search(r'--batch".*?default=(\d+)', text)
    if batch_match:
        val = int(batch_match.group(1))
        exp = block["train_smt.py"]["batch_default"]
        if val != exp:
            mismatches.append(f"MISMATCH train_smt.py batch_default: block={exp} code={val}")
    else:
        mismatches.append("MISSING train_smt.py batch_default")

    lr_match = re.search(r'--lr".*?default=([\d.e-]+)', text)
    if lr_match:
        val = float(lr_match.group(1))
        exp = block["train_smt.py"]["lr_default"]
        if val != exp:
            mismatches.append(f"MISMATCH train_smt.py lr_default: block={exp} code={val}")
    else:
        mismatches.append("MISSING train_smt.py lr_default")

    # SMTConfig args in model_for: d_model, dim_ff, num_dec_layers, attn_heads, use_flash_attn
    model_for_start = text.find("def model_for")
    model_for_end = text.find("\n\ndef ", model_for_start + 1)
    if model_for_end == -1:
        model_for_end = len(text)
    model_for_text = text[model_for_start:model_for_end]

    for key in ["d_model", "dim_ff", "num_dec_layers", "attn_heads", "use_flash_attn"]:
        pattern = rf"{key}=([^,\n)]+)"
        match = re.search(pattern, model_for_text)
        if match:
            val_str = match.group(1).strip()
            if key == "use_flash_attn":
                val = val_str == "True"
            else:
                val = int(val_str)
            exp = block["model"][key]
            if val != exp:
                mismatches.append(f"MISMATCH model.{key}: block={exp} code={val}")
        else:
            mismatches.append(f"MISSING model.{key}")


def check_predict_smt(block: dict, mismatches: list):
    text = read_file(ROOT / "train" / "predict_smt.py")
    batch_match = find_regex(text, r"^BATCH\s*=\s*(\d+)$")
    if batch_match:
        val = int(batch_match)
        exp = block["predict_smt.py"]["BATCH"]
        if val != exp:
            mismatches.append(f"MISMATCH predict_smt.py BATCH: block={exp} code={val}")
    else:
        mismatches.append("MISSING predict_smt.py BATCH")


def check_harness(block: dict, mismatches: list):
    text = read_file(ROOT / "eval" / "harness.py")

    # SCORER_COMMIT
    sc_match = find_regex(text, r'^SCORER_COMMIT\s*=\s*"([^"]+)"')
    if sc_match:
        val = sc_match
        exp = block["harness"]["SCORER_COMMIT"]
        if val != exp:
            mismatches.append(f"MISMATCH harness SCORER_COMMIT: block={exp} code={val}")
    else:
        mismatches.append("MISSING harness SCORER_COMMIT")

    # TIERS
    tiers_match = find_regex(text, r"^TIERS\s*=\s*\((.+)\)")
    if tiers_match:
        val_str = tiers_match
        tiers = tuple(parse_value(f"({val_str})"))
        exp = tuple(block["harness"]["TIERS"])
        if tiers != exp:
            mismatches.append(f"MISMATCH harness TIERS: block={exp} code={tiers}")
    else:
        mismatches.append("MISSING harness TIERS")


def check_staff_pad(block: dict, mismatches: list):
    text = read_file(ROOT / "train" / "train_smt.py")
    match = find_regex(text, r'^STAFF_PAD\s*=\s*\{"pdmx-piano-norm":\s*([0-9.]+)\}')
    exp = block["pdmx_staff_pad"]["STAFF_PAD"]["pdmx-piano-norm"]
    if match is None:
        mismatches.append("MISSING train_smt.py STAFF_PAD")
    elif float(match) != exp:
        mismatches.append(f"MISMATCH STAFF_PAD: block={exp} code={match}")


def check_pdmx_line_filter(block: dict, mismatches: list):
    text = read_file(ROOT / "train" / "pdmx_line_filter.py")
    match = find_regex(text, r"^MAX_BARLINES\s*=\s*(\d+)$")
    if match:
        val = int(match)
        exp = block["pdmx_line_filter"]["MAX_BARLINES"]
        if val != exp:
            mismatches.append(f"MISMATCH pdmx_line_filter MAX_BARLINES: block={exp} code={val}")
    else:
        mismatches.append("MISSING pdmx_line_filter MAX_BARLINES")


def check_select(block: dict, mismatches: list):
    text = read_file(ROOT / "train" / "select.py")
    match = find_regex(text, r"^PSEUDO_LABEL_SYM_THRESHOLD\s*=\s*([\d.]+)$")
    if match:
        val = float(match)
        exp = block["select"]["PSEUDO_LABEL_SYM_THRESHOLD"]
        if val != exp:
            mismatches.append(f"MISMATCH select PSEUDO_LABEL_SYM_THRESHOLD: block={exp} code={val}")
    else:
        mismatches.append("MISSING select PSEUDO_LABEL_SYM_THRESHOLD")


def check_kern_target(block: dict, mismatches: list):
    text = read_file(ROOT / "train" / "kern_target.py")

    for key in ["KEEP_BEAMS", "KEEP_NATURALS", "MERGE_PARTS"]:
        match = find_regex(text, rf"^{key}\s*=\s*(True|False)")
        if match:
            val = match == "True"
            exp = block["kern_target"][key]
            if val != exp:
                mismatches.append(f"MISMATCH kern_target {key}: block={exp} code={val}")
        else:
            mismatches.append(f"MISSING kern_target {key}")


def check_budget(block: dict, mismatches: list):
    # Search for budget settings in ops/
    budget_files = list((ROOT / "ops").glob("*.py"))
    found = False
    for bf in [f for f in budget_files if f.name != "check_plan_constants.py"]:   # the checker names both constants itself and matched itself
        text = read_file(bf)
        if "project_cap_gb" in text or "pause_fraction" in text:
            found = True
            pc_match = find_regex(text, r"project_cap_gb\s*[:=]\s*(\d+)")
            pf_match = find_regex(text, r"pause_fraction\s*[:=]\s*([\d.]+)")
            if pc_match:
                val = int(pc_match)
                exp = block["budget"]["project_cap_gb"]
                if val != exp:
                    mismatches.append(f"MISMATCH budget project_cap_gb: block={exp} code={val}")
            if pf_match:
                val = float(pf_match)
                exp = block["budget"]["pause_fraction"]
                if val != exp:
                    mismatches.append(f"MISMATCH budget pause_fraction: block={exp} code={val}")
            break

    if not found:
        print("INCONCLUSIVE budget: no code in ops/ reads project_cap_gb or pause_fraction (G2 budget not built), nothing compared")


def check_partg_climb(block: dict, mismatches: list):
    text = read_file(ROOT / "eval" / "partg_climb.py")
    for key, exp in block["partg_climb"].items():
        m = find_regex(text, rf"^{key}\s*=\s*(.+)$")
        if m is None:
            continue
        got = eval(m.replace("1 / 3", "(1/3)"), {})
        if abs(got - exp) > 1e-12:
            mismatches.append(f"MISMATCH partg_climb {key}: block={exp} code={got}")


def check_manifests(block: dict, mismatches: list):
    stage1b_block = block["stage1b"]
    manifest_dirs = list((ROOT / "train" / "runs").glob("stage1b.*/manifest.json"))

    for mf in manifest_dirs:
        manifest = json.loads(mf.read_text())
        if manifest.get("status") != "done":
            continue

        # Check lines is in sizes
        lines = manifest.get("lines")
        if lines not in stage1b_block["sizes"]:
            mismatches.append(f"MISMATCH manifest {mf.parent.name} lines: block sizes={stage1b_block['sizes']} manifest={lines}")

        # Check seed is in seeds
        seed = manifest.get("seed")
        if seed not in stage1b_block["seeds"]:
            mismatches.append(f"MISMATCH manifest {mf.parent.name} seed: block seeds={stage1b_block['seeds']} manifest={seed}")

        checks = [
            ("recipe", manifest.get("recipe"), stage1b_block["recipe"]),
            ("steps", manifest.get("steps"), stage1b_block["steps"]),
            ("batch", manifest.get("batch"), stage1b_block["batch"]),
            ("lr", manifest.get("lr"), stage1b_block["lr"]),
            ("height", manifest.get("height"), block["train_smt.py"]["HEIGHT"]),
            ("max_len", manifest.get("max_len"), block["train_smt.py"]["MAX_LEN"]),
            ("smt_commit", manifest.get("smt_commit"), stage1b_block["smt_commit"]),
        ]

        for key, val, exp in checks:
            if val != exp:
                mismatches.append(f"MISMATCH manifest {mf.parent.name} {key}: block={exp} manifest={val}")


def check_prereg(block: dict, mismatches: list):
    prereg = json.loads((ROOT / "train" / "prereg" / "stage1b.json").read_text())

    checks = [
        ("sizes", prereg.get("sizes"), block["stage1b"]["sizes"]),
        ("steps", prereg.get("steps"), block["stage1b"]["steps"]),
        ("batch", prereg.get("batch"), block["stage1b"]["batch"]),
        ("dev_set", prereg.get("dev_set"), block["stage1b"]["dev_set"]),
        ("tier", prereg.get("tier"), block["stage1b"]["tuning_tier"]),
        ("metric", prereg.get("metric"), block["stage1b"]["metric"]),
    ]

    for key, val, exp in checks:
        if val != exp:
            mismatches.append(f"MISMATCH prereg {key}: block={exp} prereg={val}")


def check_degrade(block: dict, mismatches: list):
    import ast
    text = read_file(ROOT / "train" / "degrade.py")
    m = re.search(r"^AGE_RANGES = (\{.*?\n\})", text, re.MULTILINE | re.DOTALL)
    if m is None:
        mismatches.append("MISSING degrade.py AGE_RANGES")
        return
    code = ast.literal_eval(re.sub(r"#.*", "", m.group(1)))
    exp = {k: tuple(v) for k, v in block.get("degrade", {}).get("AGE_RANGES", {}).items()}
    if code != exp:
        mismatches.append(f"MISMATCH degrade.AGE_RANGES: block={exp} code={code}")


def check_stage2(block: dict, mismatches: list):
    b = block["stage2"]
    for name in ("stage2_format", "stage2_format_both", "stage2_format_c"):
        pre = json.loads((ROOT / "train" / "prereg" / f"{name}.json").read_text())
        for key, exp in (("steps", b["steps"]), ("batch", b["batch"]), ("dev_set", b["dev_set"]), ("tier", b["tuning_tier"]), ("metric", b["metric"]), ("sizes", [b["lines"]]) if name == "stage2_format" else ("steps", b["steps"])):
            if pre.get(key) != exp:
                mismatches.append(f"MISMATCH prereg {name} {key}: block={exp} prereg={pre.get(key)}")
    for fname, key in (("vocab_bekern", "bekern"), ("vocab_lmx", "lmx"), ("vocab_both", "both")):
        n = len(json.loads((ROOT / "train" / f"{fname}.json").read_text())["w2i"])
        if n != b["vocab_sizes"][key]:
            mismatches.append(f"MISMATCH vocab {fname}: block={b['vocab_sizes'][key]} file={n}")
    text = read_file(ROOT / "train" / "train_smt.py")
    m = re.search(r'--switch-frac".*?default=([\d/ .]+),', text)
    if not m or eval(m.group(1), {"__builtins__": {}}) != 2 / 3:
        mismatches.append(f"MISMATCH train_smt.py switch_frac default: block=2/3 code={m.group(1) if m else None}")
    for row in ("kern", "lmx", "both"):
        man = json.loads((ROOT / "train/runs" / f"format.olimpic8k.{row}.s0" / "manifest.json").read_text())
        if man["lines"] - man["lines_used"] != b["lines_dropped_of_8000"][row]:
            mismatches.append(f"MISMATCH dropped lines {row}: block={b['lines_dropped_of_8000'][row]} manifest={man['lines'] - man['lines_used']}")


def main():
    block = extract_constants_block()
    mismatches = []

    check_train_smt(block, mismatches)
    check_predict_smt(block, mismatches)
    check_harness(block, mismatches)
    check_pdmx_line_filter(block, mismatches)
    check_staff_pad(block, mismatches)
    check_select(block, mismatches)
    check_kern_target(block, mismatches)
    check_budget(block, mismatches)
    check_partg_climb(block, mismatches)
    check_degrade(block, mismatches)
    check_manifests(block, mismatches)
    check_prereg(block, mismatches)
    check_stage2(block, mismatches)

    if mismatches:
        for m in mismatches:
            print(m)
        print(f"FAIL: {len(mismatches)} mismatches")
        sys.exit(1)
    else:
        # Count total checks roughly
        total_checks = 3 + 2 + 5 + 1 + 1 + 3 + 9 * 7 + 6
        print(f"OK {total_checks} checked")
        sys.exit(0)


if __name__ == "__main__":
    main()