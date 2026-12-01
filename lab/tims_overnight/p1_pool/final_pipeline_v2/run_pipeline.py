"""P1 final pipeline v2 (FROZEN; see SPEC.md): v1 + P8 E3 combo models (p8c_s0..s2, CHOSEN ON TUNING) as pool systems. Clean seven-system pool reranker, two arms:
  reset   = E14: P7 voice-block reset on every LMX-system output (five beams + hero1), frozen model models/e14_reset.*
  noreset = E11c: no reset, frozen model models/e11c_noreset.*
Usage (stages run in order; each writes under --work; GPU stages need a CUDA host):
  python run_pipeline.py --manifest M.jsonl --work W --hero1-xml DIR --homr-xml DIR [--stages all|decode,hyp,...] [--nbest-from DIR]
                         [--score]   (only when the manifest's truth may be read)
Stages: decode (GPU) hyp reset extras cands forced (GPU) dist features rerank [score]
The manifest rows need page_id, image, song; gt only for --score. Do not run on an untouched set without the lead's decision."""
import argparse, json, os, subprocess, sys, shutil, base64, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = HERE / "code"
PY = {"scorer": "/data/nfs/tims/historical-omr-errors/.venv/bin/python",
      "lmx": "/data/nfs/tims/historical-omr-errors/lmx313/bin/python",
      "roundc": "/data/nfs/tims/historical-omr-errors/ceil_beam/env/venv/bin/python",
      "musvit": "/data/nfs/tims/historical-omr-errors/ceil_h53_musvit/env/venv/bin/python",
      "p8": "/data/nfs/tims/historical-omr-errors/ceil_beam/env/venv/bin/python",
      "p1": "/data/nfs/tims/omr-lab/projects/p1-reranker/.venv/bin/python"}
SYSTEMS = {  # name: (family, checkpoint) -- order = pool union order
    "rc_s0": ("roundc", "/data/nfs/tims/historical-omr-errors/ceil_beam/ckpt/beat2.agerender.s0.last.pt"),
    "rc_s1": ("roundc", "/data/nfs/tims/historical-omr-errors/ceil_beam/ckpt/beat3.agerender.s1/last.pt"),
    "rc_s2": ("roundc", "/data/nfs/tims/historical-omr-errors/ceil_beam/ckpt/beat3.agerender.s2/last.pt"),
    "mv_s0": ("musvit", "/data/nfs/tims/historical-omr-errors/ceil_h53_musvit/ckpt/musvit40k.ft.s0"),
    "mv_s1": ("musvit", "/data/nfs/tims/historical-omr-errors/ceil_h53_musvit/ckpt/musvit40k.ft.s1"),
    "p8c_s0": ("p8", "/data/nfs/tims/omr-lab/projects/p8-glyph-data/run/ckpt/ft-e3combo-s0/last.pt"),
    "p8c_s1": ("p8", "/data/nfs/tims/omr-lab/projects/p8-glyph-data/run/ckpt/ft-e3combo-s1/last.pt"),
    "p8c_s2": ("p8", "/data/nfs/tims/omr-lab/projects/p8-glyph-data/run/ckpt/ft-e3combo-s2/last.pt"),
}
MODELS = ["rc_s0", "rc_s1", "rc_s2", "mv_s0", "mv_s1"]   # the five forced-score models (pool systems may be more)
EXTRAS = ["hero1", "homrclean"]          # external predictions (one MusicXML per line); hero1 is an LMX-plus system (reset applies)
ARMS = {"reset": "v2_reset", "noreset": "v2_noreset"}
ENV = dict(os.environ, OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_WAIT_POLICY="PASSIVE", PYTHONWARNINGS="ignore")


def run(py, *args, env=None):
    cmd = [PY[py], *map(str, args)]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, env=env or ENV)


def jl(path):
    return [json.loads(l) for l in open(path)]


def wjl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")


def st_decode(a, W):
    (W / "nbest").mkdir(parents=True, exist_ok=True)
    if a.nbest_from:   # reuse existing n-best files named <sys>.jsonl (used for the tuning check)
        for s in SYSTEMS:
            shutil.copy(Path(a.nbest_from) / f"{s}.jsonl", W / "nbest" / f"{s}.jsonl")
        return
    for s, (fam, ck) in SYSTEMS.items():
        procs = []
        for sh in range(a.shards):
            out = W / "nbest" / f"{s}.sh{sh}.jsonl"
            procs.append(subprocess.Popen([PY[fam], str(CODE / "decode.py"), fam, ck, a.manifest, "8", str(sh), str(a.shards), str(out)], env=ENV))
        for p in procs: assert p.wait() == 0
        rows = [r for sh in range(a.shards) for r in jl(W / "nbest" / f"{s}.sh{sh}.jsonl")]
        wjl(W / "nbest" / f"{s}.jsonl", sorted(rows, key=lambda r: r["page_id"]))


def st_hyp(a, W):
    for s in SYSTEMS:
        run("scorer", CODE / "hypstats.py", "lmx", W / "nbest" / f"{s}.jsonl", W / "xml" / "noreset" / s, W / "hyp" / "noreset" / f"{s}.jsonl", a.workers)


def st_reset(a, W):
    jobs, rows_by = [], {}
    for s in SYSTEMS:
        for r in jl(W / "hyp" / "noreset" / f"{s}.jsonl"):
            assert "error" not in r, r
            if r["ok"]:
                jobs.append({"src": str(W / "xml" / "noreset" / s / r["page_id"] / f"{r['k']}.musicxml"),
                             "dst": str(W / "xml" / "reset" / s / r["page_id"] / f"{r['k']}.musicxml")})
    wjl(W / "reset_jobs.jsonl", jobs)
    run("p1", CODE / "reset.py", W / "reset_jobs.jsonl", a.workers)
    sj = [{"id": j["dst"], "page_id": Path(j["dst"]).parent.name, "xml": j["dst"]} for j in jobs]
    wjl(W / "reset_stats_jobs.jsonl", sj)
    run("scorer", CODE / "hypstats.py", "xml", W / "reset_stats_jobs.jsonl", W / "reset_stats.jsonl", a.workers)
    new = {r["id"]: r for r in jl(W / "reset_stats.jsonl")}
    for s in SYSTEMS:   # as E13: the original row with np / bars / ts replaced for converted hypotheses
        out = []
        for r in jl(W / "hyp" / "noreset" / f"{s}.jsonl"):
            if r["ok"]:
                x = new[str(W / "xml" / "reset" / s / r["page_id"] / f"{r['k']}.musicxml")]
                assert "error" not in x
                r = dict(r, np=x["np"], bars=x["bars"], ts=x["ts"])
            out.append(r)
        wjl(W / "hyp" / "reset" / f"{s}.jsonl", out)


def st_extras(a, W):
    man = jl(a.manifest); src = {"hero1": a.hero1_xml, "homrclean": a.homr_xml}
    jobs = [{"id": f"{x}|{r['page_id']}", "system": x, "page_id": r["page_id"], "xml": str(Path(src[x]) / f"{r['page_id']}.musicxml")}
            for x in EXTRAS for r in man]
    for j in jobs:
        if not os.path.exists(j["xml"]): j["xml"] = None
    wjl(W / "extra" / "jobs.noreset.jsonl", jobs)
    run("scorer", CODE / "hypstats.py", "xml", W / "extra" / "jobs.noreset.jsonl", W / "extra" / "noreset.jsonl", a.workers)
    # reset arm: hero1 (LMX-plus) reset; homr (not an LMX system) unchanged
    rj = [{"src": j["xml"], "dst": str(W / "xml" / "reset" / "hero1" / f"{j['page_id']}.musicxml")} for j in jobs if j["system"] == "hero1" and j["xml"]]
    wjl(W / "extra" / "reset_jobs.jsonl", rj)
    run("p1", CODE / "reset.py", W / "extra" / "reset_jobs.jsonl", a.workers)
    jr = [dict(j, xml=str(W / "xml" / "reset" / "hero1" / f"{j['page_id']}.musicxml")) if (j["system"] == "hero1" and j["xml"]) else j for j in jobs]
    hero = [j for j in jr if j["system"] == "hero1"]
    wjl(W / "extra" / "jobs.reset_hero1.jsonl", hero)
    run("scorer", CODE / "hypstats.py", "xml", W / "extra" / "jobs.reset_hero1.jsonl", W / "extra" / "reset_hero1.jsonl", a.workers)
    nr = jl(W / "extra" / "noreset.jsonl"); hr = {r["page_id"]: r for r in jl(W / "extra" / "reset_hero1.jsonl")}
    # as E14: hero1 rows keep the parse flag of its original file, take np / bars / ts / xml from the reset file
    rs = [dict(r, np=hr[r["page_id"]]["np"], bars=hr[r["page_id"]]["bars"], ts=hr[r["page_id"]]["ts"], xml=hr[r["page_id"]]["xml"])
          if (r["system"] == "hero1" and r.get("xml")) else r for r in nr]
    wjl(W / "extra" / "reset.jsonl", rs)
    lj = [{"page_id": j["id"], "gt": j["xml"]} for j in jobs if j["xml"]]
    wjl(W / "extra" / "lin_jobs.jsonl", lj)
    run("lmx", CODE / "linearize.py", W / "extra" / "lin_jobs.jsonl", W / "extra" / "lmx.jsonl")


def st_cands(a, W):
    man = {r["page_id"]: r for r in jl(a.manifest)}
    nb = {s: {r["page_id"]: r["hyps"] for r in jl(W / "nbest" / f"{s}.jsonl")} for s in SYSTEMS}
    xl = {}
    for r in jl(W / "extra" / "lmx.jsonl"):
        x, p = r["page_id"].split("|", 1); xl[(x, p)] = r.get("lmx", "")
    pool, extra = [], []
    for p in sorted(man):
        c = []
        for s in SYSTEMS:
            for h in nb[s][p]:
                if h["lmx"] not in c: c.append(h["lmx"])
        pool.append({"page_id": p, "image": man[p]["image"], "cands": c})
        extra.append({"page_id": p, "image": man[p]["image"], "cands": [xl.get((x, p), "") for x in EXTRAS], "extras": EXTRAS})
    wjl(W / "cands.jsonl", pool); wjl(W / "cands_extra.jsonl", extra)


def st_forced(a, W):
    (W / "forced").mkdir(parents=True, exist_ok=True)
    procs = []
    for s in MODELS:
        fam, ck = SYSTEMS[s]
        for tag in ("pool", "extra"):
            cf = W / ("cands.jsonl" if tag == "pool" else "cands_extra.jsonl")
            procs.append(subprocess.Popen([PY[fam], str(CODE / "forced.py"), fam, ck, str(cf), str(W / "forced" / f"fs.{s}.{tag}.jsonl")], env=ENV))
    for p in procs: assert p.wait() == 0


def hyps_by(W, arm):
    """system -> page -> hyps (scored-row schema), as sel_common.load_scored / common.load_system build them."""
    nbl = {s: {r["page_id"]: r["hyps"] for r in jl(W / "nbest" / f"{s}.jsonl")} for s in SYSTEMS}
    out = {}
    for s in SYSTEMS:
        by = {}
        for r in jl(W / "hyp" / arm / f"{s}.jsonl"):
            h = nbl[s][r["page_id"]][r["k"]]
            r.update(tokens=h["lmx"].split(), lmx=h["lmx"], n_tokens=h.get("n_tokens", len(h["lmx"].split())), finished=h.get("finished", True),
                     ed=0, ng=0)   # labels unknown in the pipeline (filled only by the optional score stage)
            by.setdefault(r["page_id"], []).append(r)
        out[s] = by
    return out


def loc_of(W, arm, cands_rows):
    """candidate -> (MusicXML path, converted) taken from the first system (union order) whose beam holds it, as pool_dist.LOC."""
    loc = {}
    nbl = {s: {r["page_id"]: r["hyps"] for r in jl(W / "nbest" / f"{s}.jsonl")} for s in SYSTEMS}
    for s in SYSTEMS:
        rows = sorted(jl(W / "hyp" / "noreset" / f"{s}.jsonl"), key=lambda r: (r["page_id"], -(r["logp"] if r["logp"] is not None else 0)))
        for r in rows:
            key = (r["page_id"], nbl[s][r["page_id"]][r["k"]]["lmx"])
            if key not in loc:
                loc[key] = (str(W / "xml" / arm / s / r["page_id"] / f"{r['k']}.musicxml"), bool(r["ok"]))
    return loc


def st_dist(a, W):
    cands = jl(W / "cands.jsonl")
    for arm in ARMS:
        loc = loc_of(W, arm, cands)
        ex = {(r["system"], r["page_id"]): r for r in jl(W / "extra" / f"{arm}.jsonl")}
        jobs = []
        for c in cands:
            p = c["page_id"]; L = [loc[(p, x)] for x in c["cands"]]
            X = [ex[(x, p)] for x in EXTRAS]
            jobs.append({"page_id": p, "xml": [l[0] for l in L], "ok": [l[1] for l in L],
                         "xml_x": [r.get("xml") for r in X], "ok_x": [bool(r["ok"]) and r.get("xml") is not None for r in X]})
        wjl(W / "dist" / f"jobs.{arm}.jsonl", jobs)
        run("scorer", CODE / "distances.py", W / "dist" / f"jobs.{arm}.jsonl", W / "dist" / f"{arm}.jsonl", a.workers)


def st_features(a, W):
    run("p1", HERE / "run_pipeline.py", "--_features", "--manifest", a.manifest, "--work", W, "--workers", a.workers, "--set-name", a.set_name)


def features_worker(a, W):
    import numpy as np, pandas as pd
    from multiprocessing import Pool
    sys.path.insert(0, str(CODE))
    import poolfeat as PF
    man = {r["page_id"]: r for r in jl(a.manifest)}
    for arm in ARMS:
        SYS = hyps_by(W, arm)
        for s in SYS:
            for p, hs in SYS[s].items():
                hs.sort(key=lambda r: -(r["logp"] if r["logp"] is not None else 0))
                E = PF.expected(hs)
                for i, h in enumerate(hs):
                    h["rank"] = i; h["valid"] = PF.validity(h, E); h["E"] = E
        def fs(tag):
            F = {}
            for s in MODELS:
                F[s] = {}
                for r in jl(W / "forced" / f"fs.{s}.{tag}.jsonl"):
                    a_ = np.frombuffer(base64.b64decode(r["tok"]), np.float32); o = np.cumsum([0] + r["lens"])
                    F[s][r["page_id"]] = [a_[o[i]:o[i + 1]] for i in range(len(r["lens"]))]
            return F
        dist = {r["page_id"]: r for r in jl(W / "dist" / f"{arm}.jsonl")}
        EX = {}
        for r in jl(W / "extra" / f"{arm}.jsonl"):
            EX.setdefault(r["page_id"], {})[r["system"]] = dict(r, ed=0, ng=0)
        XL = {}
        for r in jl(W / "extra" / "lmx.jsonl"):
            x, p = r["page_id"].split("|", 1); XL[(x, p)] = r.get("lmx", "")
        PF.G.clear()
        PF.G.update(st=a.set_name, CANDS={r["page_id"]: r["cands"] for r in jl(W / "cands.jsonl")}, SYS=SYS,
                    D={p: d["D"] for p, d in dist.items()}, DX={p: dict(d, extras=EXTRAS) for p, d in dist.items()}, DXORDER=EXTRAS,
                    EX=EX, XL=XL, FS=fs("pool"), FSX=fs("extra"), FSXORDER=EXTRAS, man=man, tup={p: 0 for p in man})
        PF.BEAMS = list(SYSTEMS); PF.EXTRA[:] = EXTRAS
        PF.ORDER[:] = ["mv_s1", "mv_s0", "rc_s0", "rc_s1", "rc_s2"] + EXTRAS
        with Pool(int(a.workers)) as pool:
            rows = [r for rs in pool.map(PF.line_rows, sorted(PF.G["CANDS"]), chunksize=4) for r in rs]
        df = pd.DataFrame(rows).sort_values(["page_id", "k"], kind="stable").reset_index(drop=True)
        df["gid"] = df.groupby("page_id", sort=False).ngroup()
        df.to_pickle(W / f"features.{arm}.pkl")
        print(arm, df.shape, flush=True)


def st_rerank(a, W):
    for arm, m in ARMS.items():
        run("p1", CODE / "rerank.py", W / f"features.{arm}.pkl", HERE / "models" / f"{m}.lgb.txt", HERE / "models" / f"{m}.json", W / "out" / arm / "picks.jsonl")
        cands = {r["page_id"]: r["cands"] for r in jl(W / "cands.jsonl")}
        loc = loc_of(W, arm, None)
        ex = {(r["system"], r["page_id"]): r for r in jl(W / "extra" / f"{arm}.jsonl")}
        sel = []
        for r in jl(W / "out" / arm / "picks.jsonl"):
            p, k = r["page_id"], r["k"]; n0 = len(cands[p])
            if k < n0:
                path, ok = loc[(p, cands[p][k])]; src = f"pool:{k}"
            else:
                x = EXTRAS[k - n0]; e = ex[(x, p)]; path, ok = e.get("xml"), bool(e["ok"]); src = x
            dst = W / "out" / arm / f"{p}.musicxml"
            if path and ok and os.path.exists(path): shutil.copy(path, dst)
            sel.append({"page_id": p, "k": k, "source": src, "xml": str(dst) if (path and ok) else None})
        wjl(W / "out" / arm / "selected.jsonl", sel)


def st_score(a, W):
    # optional: pinned-score the selected outputs against the manifest's truth (only when allowed)
    for arm in ARMS:
        jobs = [{"page_id": r["page_id"], "xml": r["xml"] or "/nonexistent", "id": r["page_id"]} for r in jl(W / "out" / arm / "selected.jsonl")]
        wjl(W / "out" / arm / "score_jobs.jsonl", jobs)
        run("scorer", CODE / "score_truth.py", a.manifest, W / "out" / arm / "score_jobs.jsonl", W / "out" / arm / "scored.jsonl", a.workers)
        rows = jl(W / "out" / arm / "scored.jsonl")
        ned = sum(r["ed"] for r in rows) / sum(r["ng"] + r["np"] for r in rows)
        json.dump({"arm": arm, "lines": len(rows), "omr_ned": ned}, open(W / "out" / arm / "score.json", "w"), indent=1)
        print(arm, "OMR-NED", round(ned, 4), flush=True)


STAGES = {"decode": st_decode, "hyp": st_hyp, "reset": st_reset, "extras": st_extras, "cands": st_cands, "forced": st_forced,
          "dist": st_dist, "features": st_features, "rerank": st_rerank, "score": st_score}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True); ap.add_argument("--work", required=True)
    ap.add_argument("--hero1-xml"); ap.add_argument("--homr-xml"); ap.add_argument("--nbest-from")
    ap.add_argument("--stages", default="decode,hyp,reset,extras,cands,forced,dist,features,rerank")
    ap.add_argument("--score", action="store_true"); ap.add_argument("--workers", default="64"); ap.add_argument("--shards", type=int, default=8)
    ap.add_argument("--set-name", default="new"); ap.add_argument("--_features", action="store_true")
    a = ap.parse_args(); W = Path(a.work); W.mkdir(parents=True, exist_ok=True)
    if a._features:
        features_worker(a, W); sys.exit(0)
    stages = list(STAGES) if a.stages == "all" else a.stages.split(",")
    if a.score and "score" not in stages: stages.append("score")
    for s in stages:
        print(f"=== stage {s}", flush=True); STAGES[s](a, W)
