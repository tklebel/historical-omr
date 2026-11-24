"""T177: detector filter (n_staves == 2 and 2.5 <= width/height <= 6.5) on the T163 pages; read-only, prints numbers (docs/reviews/detector_filter_1124.md)."""
import json, re, glob, collections
W = 'data/tmp-pl-sample/work/'
LO, HI = 2.5, 6.5
sy = {}
for f in sorted(glob.glob(W + 'decode.*.jsonl')):
    for l in open(f):
        p = json.loads(l)
        for s in p.get('systems', []):
            sy[f"{p['sha'][:16]}_{s['k']}"] = s
lines = [json.loads(l) for l in open(W + 'lines.jsonl')]
read = {m[1]: m[2] for l in open('docs/reviews/pseudo_label_sample_read_1124.md') if (m := re.match(r'\| \d+ \| (\w+) \|.*\| (wrong|plausible|cannot judge) \|', l))}
def reason(i):
    s = sy[i]; h, w = s['crop_hw'][:2]
    bad_n, bad_a = s['n_staves'] != 2, not (LO <= w / h <= HI)
    return "both" if bad_n and bad_a else "staff count" if bad_n else "aspect ratio" if bad_a else None
r = {l['id']: reason(l['id']) for l in lines}
kept = [i for i, x in r.items() if x is None]
print("lines", len(r), "kept", len(kept), "removed", len(r) - len(kept), dict(collections.Counter(x for x in r.values() if x)))
acc = [l['id'] for l in lines if l['stage'] == 'accepted']
print("accepted(T163)", len(acc), "kept among them", sum(r[i] is None for i in acc))
print("by stage kept", dict(collections.Counter(l['stage'] for l in lines if r[l['id']] is None)))
for v in ["wrong", "plausible", "cannot judge"]:
    ids = [i for i, x in read.items() if x == v]
    print(v, len(ids), "removed", sum(r[i] is not None for i in ids), "kept", sum(r[i] is None for i in ids), dict(collections.Counter(r[i] for i in ids if r[i])))
ks = [i for i in read if r[i] is None]
print("kept sample", len(ks), "plausible", sum(read[i] == "plausible" for i in ks))
print("kept sample ids/verdicts", [(i, read[i]) for i in ks])
