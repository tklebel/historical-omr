# F1: oracle round trip GT MusicXML -> LMX|ekern -> MusicXML, NED vs GT with the frozen harness' own scorer pieces
# (musicdiff AnnScore/Comparison exactly as ops/band/full.py, which matched the harness result JSON line by line; _ned from eval.harness).
# usage: ceiling.py <tuning|olimpic-calib|musicorpus-calib|selftest>; writes tmp/f1/<name>.json. Never calls harness.score / load_manifest except olimpic-scanned tuning.
import sys, json, os, subprocess, collections
from pathlib import Path
from multiprocessing import Pool
sys.path.insert(0, "."); sys.path.insert(0, "ops/band")
from eval import harness
from full import ann, Comparison
from classes import count_ann
from train.lmx_target import lmx_to_musicxml, LMX_PYTHON
from train.kern_target import musicxml_to_ekern_or_reason, ekern_to_musicxml
F = Path("tmp/f1"); name = sys.argv[1]; W = F / name; W.mkdir(exist_ok=True)

def convert(a):
    kind, pid, gt = a; out = W / f"{kind}_{pid}.musicxml"; out.unlink(missing_ok=True)
    if kind == "lmx":
        lm = W / f"lmx_{pid}.lmx"
        if not lm.exists():
            lw = W / f"lmx_{pid}.err"; lw.unlink(missing_ok=True)
            subprocess.run([LMX_PYTHON, "ops/band/lin_worker.py", str(W / "_lin")], input=f"{pid} {gt}\n", text=True, capture_output=True)
            os.replace(W / "_lin" / f"{pid}.lmx", lm) if (W / "_lin" / f"{pid}.lmx").exists() else None
            for e in (W / "_lin").glob(f"{pid}.err"): lw.write_text(e.read_text()); e.unlink()
            for e in (W / "_lin").glob(f"{pid}.warn"): e.unlink()
        if not lm.exists():
            return kind, pid, "to-lmx failed: " + (W / f"lmx_{pid}.err").read_text()[:90], None
        how = lmx_to_musicxml(lm.read_text(), out)
    else:
        ek, why = musicxml_to_ekern_or_reason(gt)
        how = ("to-ekern failed: " + why) if ek is None else ekern_to_musicxml(ek, out)
    return kind, pid, how, (out if out.exists() and out.stat().st_size else None)

def score(a):
    kind, pid, gt, pred = a
    try: g = ann(gt, False)
    except Exception as e: return {"kind": kind, "page_id": pid, "gt_unscorable": repr(e)[:100]}
    err = None
    if pred is None: pass
    else:
        try: p = ann(pred, True); _, ed = Comparison.annotated_scores_diff(p, g)
        except Exception as e:  # musicdiff cannot score the converted file: counted as a failed conversion (placeholder), reason kept
            p = None; pred = None; err = "musicdiff error on converted file: " + repr(e)[:80]
    if pred is None:
        Path("tmp/f1/placeholder.musicxml").write_text(harness.PLACEHOLDER); p = ann("tmp/f1/placeholder.musicxml", True)
        _, ed = Comparison.annotated_scores_diff(p, g)
    return {"kind": kind, "page_id": pid, "ed": ed, "numsyms": p.notation_size() + g.notation_size(), "gt_numsyms": g.notation_size(),
            "failed": pred is None, "err": err, "gt_classes": dict(count_ann(g)), "pred_classes": dict(count_ann(p)) if pred else {}}

def rows_for(n):
    if n == "tuning": return [{"page_id": r["page_id"], "gt": r["gt"]} for r in harness.load_manifest("olimpic-scanned", "tuning")]
    d = {"olimpic-calib": "olimpic-scanned-calib", "musicorpus-calib": "musicorpus-calib"}[n]
    return [{"page_id": r["page_id"], "gt": r["gt"]} for r in map(json.loads, open(f"data/calibration/{d}/manifest.jsonl")) if r["tier"] == "calibration"]

def ned(L): return sum(x["ed"] for x in L) / sum(x["numsyms"] for x in L)

if __name__ == "__main__":
    (W / "_lin").mkdir(exist_ok=True)
    if name == "selftest":  # the scorer must see a wrong ground truth: pair every calibration page with ANOTHER page's file
        rows = rows_for("olimpic-calib")[:40]
        res = [score(("wrong", r["page_id"], r["gt"], Path(rows[(i + 7) % 40]["gt"]))) for i, r in enumerate(rows)]
        same = [score(("same", r["page_id"], r["gt"], Path(r["gt"]))) for r in rows]
        a, b = ned(res), ned(same); print("wrong-GT NED", a, "identical NED", b); assert a > 0.5 and b == 0.0; print("SELFTEST OK"); sys.exit()
    rows = rows_for(name); out = {"set": name, "n_items": len(rows)}
    with Pool(6) as pool:
        conv = pool.map(convert, [(k, r["page_id"], r["gt"]) for k in ("lmx", "kern") for r in rows], chunksize=4)
        gts = {r["page_id"]: r["gt"] for r in rows}
        sc = pool.map(score, [(k, p, gts[p], f) for k, p, h, f in conv], chunksize=4)
    for k in ("lmx", "kern"):
        bad = [x for x in sc if x["kind"] == k and "gt_unscorable" in x]; out[k + "_gt_unscorable"] = [(x["page_id"], x["gt_unscorable"]) for x in bad]
        S = [x for x in sc if x["kind"] == k and "gt_unscorable" not in x]; C = [c for c in conv if c[0] == k]
        ok = [x for x in S if not x["failed"]]
        errs = {x["page_id"]: x["err"] for x in S if x["err"]}
        why = collections.Counter(errs.get(c[1], c[2] if c[3] is None else "ok") for c in C if c[1] not in {b["page_id"] for b in bad})
        gtc = collections.Counter(); lost = collections.Counter()
        for x in ok:
            for c, v in x["gt_classes"].items():
                gtc[c] += v; lost[c] += max(0, v - x["pred_classes"].get(c, 0))
        tot_gt = sum(x["gt_numsyms"] for x in S)
        out[k] = {"ned_all_failed_as_placeholder": ned(S), "ned_converted_only": ned(ok) if ok else None, "n_converted": len(ok), "n_failed": len(S) - len(ok),
                  "failure_reasons": {a[:110]: b for a, b in why.items() if a != "ok"},
                  "gt_symbols_all": tot_gt, "gt_symbols_in_failed_items": sum(x["gt_numsyms"] for x in S if x["failed"]),
                  "inexpressible_share_converted_items": sum(lost.values()) / sum(gtc.values()) if gtc else None,
                  "inexpressible_share_incl_failed_items": (sum(lost.values()) + sum(x["gt_numsyms"] for x in S if x["failed"])) / tot_gt,
                  "lost_by_class": {c: [lost[c], gtc[c]] for c in sorted(gtc, key=lambda c: -lost[c]) if lost[c]}}
    (F / f"{name}.json.tmp").write_text(json.dumps(out, indent=1)); os.replace(F / f"{name}.json.tmp", F / f"{name}.json"); print(json.dumps(out, indent=1))
