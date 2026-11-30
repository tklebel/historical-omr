"""Where homr is right and a model is wrong, on true notes and rests, from analysis/error_atlas.py records.

usage: python analysis/error_atlas_complement.py RECORDS.jsonl [--manifest MANIFEST.jsonl] [--ref homr-0.7.1] [--models m1,m2]
Per model: its wrong true notes (rests separately), how many of them the reference gets right (with the model's kinds of
those notes), the reverse count, and the reference's base rate (share of all printed true notes it reads right), which is
what "right in the reference" would be if the two models' mistakes were independent. Lines where either model gave no
output are left out. MANIFEST (default: ATLAS_MANIFEST or the OLiMPiC one) is needed to tell rests from notes.
Pitch, length and beat only, as in the atlas: voices, ties and marks are not compared.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analysis.error_atlas import MANIFEST, read  # noqa: E402


def main():
    args = sys.argv[1:]
    opt = {"--ref": "homr-0.7.1", "--models": None, "--manifest": str(MANIFEST)}
    for k in list(opt):
        if k in args:
            i = args.index(k); opt[k] = args[i + 1]; args = args[:i] + args[i + 2:]
    ref, keep = opt["--ref"], opt["--models"].split(",") if opt["--models"] else None
    gt = {r["page_id"]: r["gt"] for r in map(json.loads, open(opt["--manifest"])) if r["tier"] == "tuning"}
    for path in args:
        wrong, failed = defaultdict(dict), defaultdict(dict)
        for line in open(path):
            r = json.loads(line)
            failed[r["page_id"]][r["model"]] = bool(r.get("failed"))
            wrong[r["page_id"]][r["model"]] = {g: e["k"] for e in r["errors"] for g in e["g"]}
        rests, n_notes = {}, {}
        for p in wrong:
            G = read(Path(gt[p]))
            rests[p] = {x["id"] for b in G["bars"] for x in b["rests"]}
            n_notes[p] = sum(len(b["notes"]) for b in G["bars"])
        models = keep or sorted({m for d in wrong.values() for m in d if m != ref})
        print(f"== {path}  (reference {ref})")
        print("model\twrong_notes\twrong_rests\tnotes_right_in_ref\tshare\tref_base_rate\trests_right_in_ref\t"
              "ref_wrong_notes_model_right\ttop_kinds_notes_right_in_ref\ttop_kinds_ref_wrong_model_right")
        for m in models:
            a, b = Counter(), Counter()
            wn = wr = rr = 0
            ref_ok = ref_all = 0
            for p, d in wrong.items():
                if m not in d or ref not in d or failed[p].get(m) or failed[p].get(ref):
                    continue
                R = rests[p]
                ref_all += n_notes[p]
                ref_ok += n_notes[p] - sum(1 for g in d[ref] if g not in R)
                for g, k in d[m].items():
                    if g in R:
                        wr += 1
                        rr += g not in d[ref]
                    else:
                        wn += 1
                        if g not in d[ref]:
                            a[k] += 1
                b.update(k for g, k in d[ref].items() if g not in d[m] and g not in R)
            s = sum(a.values())
            print(f"{m}\t{wn}\t{wr}\t{s}\t{100 * s / max(wn, 1):.0f}%\t{100 * ref_ok / max(ref_all, 1):.1f}%\t{rr}\t{sum(b.values())}\t"
                  + ", ".join(f"{k} {v}" for k, v in a.most_common(8)) + "\t" + ", ".join(f"{k} {v}" for k, v in b.most_common(6)))


if __name__ == "__main__":
    main()
