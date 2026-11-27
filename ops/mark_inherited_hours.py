"""Writes data/runs/hours_marks.tsv: which manifest gpu_hours are known or suspected to be inherited from another run (manifests are not edited).
Rules (2026-11-27, from the sacct comparison in docs/reviews/gpu_hours_plan_1127.md): (1) the same gpu_hours as another run = copied hours; (2) a run whose job
is in the sacct file and whose manifest hours exceed the sacct hours of all jobs of that run by more than 10% = hours above what its own jobs ran.
usage: python ops/mark_inherited_hours.py <omr_sacct.json>"""
import collections, glob, json, re, sys
sac = {r["id"]: r for r in json.load(open(sys.argv[1]))}
man = {}
for p in glob.glob("data/runs/*/manifest.json"):
    m = json.load(open(p))
    if m.get("gpu_hours") is not None:
        man[p.split("/")[-2]] = m
by_h = collections.defaultdict(list)
for k, m in man.items():
    by_h[round(m["gpu_hours"], 4)].append(k)
rows = []
for k, m in sorted(man.items()):
    job = re.sub(r"\D", "", str(m.get("job")))
    same = [x for x in by_h[round(m["gpu_hours"], 4)] if x != k]
    s = sac.get(job)
    note = ""
    if same:
        note = "same gpu_hours as " + ",".join(same) + " (copied hours)"
    elif s and not s["gpus"] == 0 and m["gpu_hours"] > 1.1 * s["h"] and not m.get("resumed_at"):
        note = f"manifest {m['gpu_hours']:.2f} h above its job's sacct {s['h']:.2f} h (single job: hours inherited from a run it was copied from, or a resume before 2026-11-27 whose earlier jobs are not in this job id)"
    if note:
        rows.append((k, job, round(m["gpu_hours"], 2), round(s["h"], 2) if s else "", note))
open("data/runs/hours_marks.tsv", "w").write("run\tjob\tmanifest_gpu_hours\tsacct_h_of_job\tmark\n" + "\n".join("\t".join(map(str, r)) for r in rows) + "\n")
print(len(rows), "of", len(man), "manifests marked")
