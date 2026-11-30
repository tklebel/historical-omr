"""Where homr is right and a model is wrong, on true notes, from analysis/error_atlas.py records.

usage: python analysis/error_atlas_complement.py RECORDS.jsonl [RECORDS.jsonl ...] [--ref homr-0.7.1] [--models m1,m2]
Prints, per records file and model: the model's wrong true notes, how many of them the reference gets right (with the
model's kinds of those notes), and the reverse count. Lines where either model gave no output are left out.
"""
import json
import sys
from collections import Counter, defaultdict


def main():
    args = sys.argv[1:]
    ref, keep = "homr-0.7.1", None
    if "--ref" in args:
        i = args.index("--ref"); ref = args[i + 1]; args = args[:i] + args[i + 2:]
    if "--models" in args:
        i = args.index("--models"); keep = args[i + 1].split(","); args = args[:i] + args[i + 2:]
    for path in args:
        wrong, failed = defaultdict(dict), defaultdict(dict)
        for line in open(path):
            r = json.loads(line)
            failed[r["page_id"]][r["model"]] = bool(r.get("failed"))
            wrong[r["page_id"]][r["model"]] = {g: e["k"] for e in r["errors"] for g in e["g"]}
        models = keep or sorted({m for d in wrong.values() for m in d if m != ref})
        print(f"== {path}  (reference {ref})")
        print("model\twrong_true_notes\tright_in_ref\tshare\tref_wrong_model_right\ttop_kinds_right_in_ref\ttop_kinds_ref_wrong_model_right")
        for m in models:
            a, b, n_m = Counter(), Counter(), 0
            for p, d in wrong.items():
                if m not in d or ref not in d or failed[p].get(m) or failed[p].get(ref):
                    continue
                n_m += len(d[m])
                a.update(k for g, k in d[m].items() if g not in d[ref])
                b.update(k for g, k in d[ref].items() if g not in d[m])
            s = sum(a.values())
            print(f"{m}\t{n_m}\t{s}\t{100 * s / max(n_m, 1):.0f}%\t{sum(b.values())}\t"
                  + ", ".join(f"{k} {v}" for k, v in a.most_common(8)) + "\t" + ", ".join(f"{k} {v}" for k, v in b.most_common(6)))


if __name__ == "__main__":
    main()
