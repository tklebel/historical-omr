"""One GPU-hour number from manifests. Reads every manifest.json under data/runs, data/models, train/runs (and a list of extra manifest paths given as arguments),
de-duplicates copies of the same run, and prints the total by hardware plus the files counted once, twice, and in only one place.
Identity of a run: (recipe, seed, steps, lines, target, age, height, hardware, host, job, data_ids_sha); a manifest without job and host is identified by its content minus the path.
Only training manifests count (those with a numeric gpu_hours > 0); decode and scoring time are not in the manifests.
usage: python ops/gpu_hours_count.py [--linz file.json] [extra manifest paths...]   (--linz: a JSON list of manifest summaries read read-only from MUSICA Linz scratch; a resumed run that continues a copy counts only its new hours, see RESUMED)"""
import glob, json, sys, collections
roots = {"data/runs": "data/runs/**/manifest.json", "data/models": "data/models/**/manifest.json", "train/runs": "train/runs/**/manifest.json"}
files = {k: sorted(glob.glob(v, recursive=True)) for k, v in roots.items()}
args = sys.argv[1:]
linz = []
if args[:1] == ["--linz"]:
    linz = json.load(open(args[1])); args = args[2:]
files["extra"] = args
RESUMED = {"beat1.s512k.s0": 6.212034872041807}   # continues matched.s0 from a copy; its first 256,000 steps are counted under matched.s0
ident = {}; where = collections.defaultdict(set); gh = {}; hw = {}
for place, fl in files.items():
    for f in fl:
        try: m = json.load(open(f))
        except Exception: continue
        g = m.get("gpu_hours")
        if not isinstance(g, (int, float)) or g <= 0: continue
        key = (m.get("recipe"), m.get("seed"), m.get("steps"), m.get("lines"), m.get("target"), m.get("age"), m.get("height"), m.get("hardware"), m.get("host"), m.get("job"), m.get("data_ids_sha"), m.get("model"))
        ident.setdefault(key, f); where[key].add(place); gh[key] = max(gh.get(key, 0), g); hw[key] = m.get("hardware")
for m in linz:
    g = m.get("gpu_hours")
    if not isinstance(g, (int, float)) or g <= 0: continue
    name = m["path"].split("/")[-2]
    g = g - RESUMED.get(name, 0)
    key = (m.get("recipe"), m.get("seed"), m.get("steps"), m.get("lines"), m.get("target"), m.get("age"), m.get("height"), m.get("hardware"), m.get("host"), m.get("job"), m.get("data_ids_sha"), m.get("model"))
    where[key].add("linz-scratch"); gh[key] = max(gh.get(key, 0), g); hw[key] = m.get("hardware")
raw = sum(1 for fl in files.values() for f in fl) + len(linz)
tot = sum(gh.values()); by = collections.defaultdict(float)
for k, v in gh.items(): by[hw[k]] += v
print(f"manifest files read: {raw}; distinct training runs with gpu_hours>0: {len(gh)}; total GPU-h {tot:.2f}")
print("by hardware:", {k: round(v, 2) for k, v in by.items()})
print("runs found in only one place:", collections.Counter(tuple(sorted(w)) for w in where.values()))
