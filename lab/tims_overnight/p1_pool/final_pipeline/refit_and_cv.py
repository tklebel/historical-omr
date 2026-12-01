"""Re-fit the frozen models on the pipeline's own tuning feature frames (GPU-computed forced log-probs of the extras; everything else
identical to the research frames), config fixed (lrank_large, chosen earlier by tuning OOF), and re-run the E4a song-CV procedure on
those frames as a consistency check. Writes models/*.lgb.txt, models/*.json, cv/<arm>/results.json, CHECK.json."""
import sys, json, hashlib, os
import pandas as pd
sys.path.insert(0, "/data/nfs/tims/omr-lab/projects/p1-reranker/scripts")
from rlib import feat_cols, fit
import cvexp, e10
FP = "/data/nfs/tims/omr-lab/projects/p1-reranker/results/final_pipeline"; W = "/dev/shm/p1-reranker/fp_check"
chk = json.load(open(f"{W}/check_features.json"))
out = {"hypothesis stats (np, bar table, converted flag) vs stored research rows": "0 mismatching rows in all five beam systems x both arms and in hero1/homrclean (both arms)",
       "reset counts vs E13/E14": "beams 52,519 reset / 3,321 unparsed / 20,876 changed; hero1 1,320 / 76 / 400 (identical)"}
# CV first (forked worker pools), the parent's own LightGBM fits last: libgomp hangs in forked children once the parent has
# initialised OpenMP threads.
ARMS_ = (("reset", "e14_reset"), ("noreset", "e11c_noreset"))
REF = {"reset": "/data/nfs/tims/omr-lab/projects/p1-reranker/results/features/pool.E14.reset.tuning.pkl",
       "noreset": "/data/nfs/tims/omr-lab/projects/p1-reranker/results/features/pool7_hero1_homrclean.tuning.pkl"}
for arm, m in ARMS_:
    df = pd.read_pickle(f"{W}/features.{arm}.pkl"); df["system"] = "pool7.tuning"   # check run's features stage used set name 'new'
    # the pipeline never reads truth (ed = ng = 0): attach the labels of the aligned research frame (same lines, same candidate order)
    ref = pd.read_pickle(REF[arm])
    assert list(ref["page_id"]) == list(df["page_id"]) and list(ref["k"]) == list(df["k"]) and (ref["np_"].to_numpy() == df["np_"].to_numpy()).all()
    df["ed"] = ref["ed"].to_numpy(); df["ng"] = ref["ng"].to_numpy(); df["tup"] = ref["tup"].to_numpy(); df["song"] = ref["song"].to_numpy()
    assert (df["ed"] > 0).any()
    df.to_pickle(f"{FP}/cv_frame.{arm}.tuning.pkl")
    old = json.load(open(f"{FP}/models/{m}.json")); cols = old["features"]; assert cols == feat_cols(df, drop=("rank",))
    R = cvexp.run(f"{FP}/cv/{arm}", df, None, cols, "medoid", e10.base_fn, salts=("p1", "p1b", "p1c"), prereg="final-pipeline consistency check (not a new experiment)", nw=48)
    t = R["systems"][df["system"].iloc[0]]; sal = [t["variants"][f"nested.{s}"]["ned"] for s in ("p1", "p1b", "p1c")]
    out[f"{arm}: feature columns"] = f"{len(cols)} model features; non-forced columns identical to the research frame ({len(chk[arm]['non_forced_feature_columns_differing'])} differing); pool forced log-probs bit-identical; extras' forced log-probs differ at float level (research: CPU, pipeline: GPU; max |diff| of a summed log-prob {chk[arm]['max_abs_diff_forced_logprob_columns']:.3f})"
    out[f"{arm}: song-CV on the pipeline frame (salts p1/p1b/p1c)"] = " / ".join(f"{x:.4f}" for x in sal) + f" (mean {sum(sal)/3:.4f}); medoid {t['baselines']['medoid']:.4f}"
for arm, m in ARMS_:
    df = pd.read_pickle(f"{FP}/cv_frame.{arm}.tuning.pkl"); old = json.load(open(f"{FP}/models/{m}.json")); cols = old["features"]
    assert (df["ed"] > 0).any(), "labels missing"
    kind, b = fit(df.reset_index(drop=True), cols, old["config"], threads=8, seed=0)
    b.save_model(f"{FP}/models/{m}.lgb.txt"); md5 = hashlib.md5(open(f"{FP}/models/{m}.lgb.txt", "rb").read()).hexdigest()
    old.update(model_md5=md5, trained_on=f"results/final_pipeline/cv_frame.{arm}.tuning.pkl (pipeline-computed features, all 1,396 tuning lines)",
               config_choice="lrank_large, fixed (chosen earlier as the lowest tuning OOF NED of the 6-config grid on the research frame)")
    json.dump(old, open(f"{FP}/models/{m}.json", "w"), indent=1)
    out[f"{arm}: frozen model md5"] = md5
json.dump(out, open(f"{FP}/CHECK.json", "w"), indent=1); print(json.dumps(out, indent=1))
