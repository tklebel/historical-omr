"""Consensus across the three starts (Tim, #162: per line the start closest to the other two) on averaged + rerank + voice reset,
and the T198 tuplet restore before or after it.
Distance between two starts on a line = musicdiff edit count (ml_training_evaluation, one start as 'truth'), summed over the other two.
usage: python analysis/tuplet_restore_consensus.py SET   (after analysis/tuplet_restore_on_vreset.py for s0, s1, s2 on that SET;
the voice-reset predictions of the three starts are rebuilt under /data/scratch/mangermaier/omr_err/hruns, see #143)"""
import json, sys, subprocess, tempfile, shutil, random
from pathlib import Path
from collections import defaultdict
from itertools import combinations
sys.path.insert(0, '/home/mangermaier/historical_omr/repo')
from eval import harness
O = Path('/data/scratch/mangermaier/omr_err'); T = O / 'tupfix'   # outputs of analysis/tuplet_restore_on_vreset.py (t198v.<start>.<set>/)
NFS = '/data/nfs/datasets/historical-omr/'
MAN = {'olimpic-scanned': '/home/mangermaier/historical_omr/repo/data/eval/olimpic-scanned/manifest.jsonl',
       'smb-dev2': str(O / 'smbroot/repo/data/eval/smb-dev2/manifest.jsonl')}
es = sys.argv[1]
man = [x for x in map(json.loads, open(MAN[es])) if x['tier'] == 'tuning']
ids = [x['page_id'] for x in man]; song = {x['page_id']: x['song'] for x in man}
S = ['s0', 's1', 's2']
vr_dir = {s: O / f'hruns/hero1.mix50.{s}.avgB.beam8rerank.vreset/pred/{es}.tuning' for s in S}
# T198 + voice reset: changed lines from t198v, the rest as voice reset
t198 = {s: json.load(open(T / f't198v.{s}.{es}/result.json')) for s in S}
tdir = {}
for s in S:
    d = T / f'cons.{es}.{s}.t198'; shutil.rmtree(d, ignore_errors=True); shutil.copytree(vr_dir[s], d)
    for f in (T / f't198v.{s}.{es}/xml_vr').glob('*.musicxml'):
        shutil.copy(f, d / f.name)
    tdir[s] = d


def pair_ed(da, db):
    with tempfile.TemporaryDirectory() as w:
        w = Path(w)
        for sub in ('gt', 'pred', 'out'): (w / sub).mkdir()
        for i, p in enumerate(ids):
            for src, sub in ((da, 'gt'), (db, 'pred')):
                f = src / f'{p}.musicxml'
                if f.exists() and f.stat().st_size: shutil.copy(f, w / sub / f'{i}.musicxml')
        r = subprocess.run([sys.executable, '-m', 'musicdiff', '--ml_training_evaluation', '--ground_truth_folder', 'gt',
                            '--predicted_folder', 'pred', '--output_folder', 'out'], cwd=w, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-300:]
        rows = harness._parse_csv(w / 'out' / 'output.csv')
    return {p: rows[i]['ed'] if i in rows else 10 ** 6 for i, p in enumerate(ids)}


def consensus(dirs):
    D = {}
    for a, b in combinations(S, 2):
        D[(a, b)] = D[(b, a)] = pair_ed(dirs[a], dirs[b])
    pick = {}
    for p in ids:
        tot = {s: sum(D[(s, o)][p] for o in S if o != s) for s in S}
        pick[p] = min(S, key=lambda s: (tot[s], S.index(s)))
    return pick


def pages_vr(s):
    f = sorted(Path(f'{NFS}eval/results/hero1.mix50.{s}.avgB.beam8rerank.vreset').glob(f'{es}.tuning*.json'))[0]
    return {p['page_id']: p for p in json.load(open(f))['pages']}


PV = {s: pages_vr(s) for s in S}; PT = {s: t198[s]['pages_after'] for s in S}
ned = lambda L: sum(p['ed'] for p in L) / sum(p['numsyms'] for p in L)
pick_vr = consensus(vr_dir)
pick_t = consensus(tdir)
out = {'consensus (Tim)': {p: PV[pick_vr[p]][p] for p in ids},
       'consensus, then T198 on the picked start': {p: PT[pick_vr[p]][p] for p in ids},
       'T198 on every start, then consensus': {p: PT[pick_t[p]][p] for p in ids}}
base = out['consensus (Tim)']
songs = defaultdict(list)
for p in ids: songs[song[p]].append(p)
keys = sorted(songs)
tl = {x['page_id'] for x in man if '<time-modification' in open(x['gt']).read()}
res = {}
for name, d in out.items():
    rng = random.Random(0); bs = []
    for _ in range(2000):
        ss = [i for k in (rng.choice(keys) for _ in keys) for i in songs[k]]
        bs.append(ned([d[i] for i in ss]) - ned([base[i] for i in ss]))
    bs.sort()
    res[name] = dict(ned=ned(d.values()), diff=ned(d.values()) - ned(base.values()), ci=[bs[50], bs[1949]],
                     tup=ned([d[p] for p in ids if p in tl]), other=ned([d[p] for p in ids if p not in tl]))
    print(f"{es}\t{name}\t{res[name]['ned']:.4f}\tdiff {res[name]['diff']:+.4f} [{bs[50]:+.4f}, {bs[1949]:+.4f}]\ttuplet lines {res[name]['tup']:.4f}\tother {res[name]['other']:.4f}", flush=True)
from collections import Counter
print(es, 'picks', dict(Counter(pick_vr.values())), 'picks after T198', dict(Counter(pick_t.values())))
json.dump(res, open(T / f'cons.{es}.json', 'w'), indent=1)
