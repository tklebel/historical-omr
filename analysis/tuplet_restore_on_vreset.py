"""T198 tuplet restore on top of averaged weights + rerank + voice reset.
Order as in the pipeline: rerank LMX -> ops/tuplet_restore.py (tokens) -> LMX-plus converter -> Tim's voice reset (MusicXML) -> scorer.
Only lines whose tokens T198 changes are converted and scored; the rest keep the .vreset result file's per-page values.
Check first: our converter reproduces the copied MusicXML of the rerank model byte for byte on the changed lines (same inputs).
usage: python analysis/tuplet_restore_on_vreset.py START SET   (START s0|s1|s2, SET olimpic-scanned|smb-dev2; LMX_PYTHON as for train/predict_smt.py; the SMB manifest path is the local fixed copy, see #146)"""
import json, sys, os, subprocess, tempfile, shutil
from pathlib import Path
sys.path.insert(0, '/home/mangermaier/historical_omr/repo')
from train.predict_smt import convert_lines
from eval import harness
NFS = '/data/nfs/datasets/historical-omr/'; REPO = '/home/mangermaier/historical_omr/repo'
MAN = {'olimpic-scanned': f'{REPO}/data/eval/olimpic-scanned/manifest.jsonl',
       'smb-dev2': '/data/scratch/mangermaier/omr_err/smbroot/repo/data/eval/smb-dev2/manifest.jsonl'}
s, es = sys.argv[1], sys.argv[2]
base = f'hero1.mix50.{s}.avgB.beam8rerank'; vr = base + '.vreset'
OUT = Path(f'/data/scratch/mangermaier/omr_err/tupfix/t198v.{s}.{es}'); shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True)
src = f'{NFS}runs/{base}/pred/{es}.tuning.jsonl'
subprocess.run([sys.executable, f'{REPO}/ops/tuplet_restore.py', src, str(OUT / 'fixed.jsonl')], check=True, capture_output=True)
a = {json.loads(l)['page_id']: json.loads(l)['lmx'] for l in open(src)}
b = {json.loads(l)['page_id']: json.loads(l)['lmx'] for l in open(OUT / 'fixed.jsonl')}
rf = [f for f in sorted(Path(f'{NFS}eval/results/{vr}').glob(f'{es}.tuning*.json'))][0]
pv = {p['page_id']: p for p in json.load(open(rf))['pages']}
man = [x for x in map(json.loads, open(MAN[es])) if x['tier'] == 'tuning']
ch = [x['page_id'] for x in man if b[x['page_id']] != a[x['page_id']]]
# check: converting the untouched rerank tokens reproduces the copied rerank MusicXML (same converter and inputs)
convert_lines('lmxplus', {p: a[p] for p in ch}, OUT / 'base_xml')
same = sum((OUT / 'base_xml' / f'{p}.musicxml').read_bytes() == (Path(f'{NFS}runs/{base}/pred/{es}.tuning') / f'{p}.musicxml').read_bytes() for p in ch)
convert_lines('lmxplus', {p: b[p] for p in ch}, OUT / 'xml')
subprocess.run([sys.executable, f'{REPO}/lab/tims_overnight/voice_reset/voice_reset.py', str(OUT / 'xml'), str(OUT / 'xml_vr'), '16'], check=True, capture_output=True)
gt = {x['page_id']: x['gt'] for x in man}
with tempfile.TemporaryDirectory() as w:
    w = Path(w)
    for sub in ('gt', 'pred', 'out'): (w / sub).mkdir()
    for i, p in enumerate(ch):
        shutil.copy(gt[p], w / 'gt' / f'{i}.musicxml'); f = OUT / 'xml_vr' / f'{p}.musicxml'
        if f.exists() and f.stat().st_size: shutil.copy(f, w / 'pred' / f'{i}.musicxml')
    r = subprocess.run([sys.executable, '-m', 'musicdiff', '--ml_training_evaluation', '--ground_truth_folder', 'gt', '--predicted_folder', 'pred', '--output_folder', 'out'], cwd=w, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-400:]
    rows = harness._parse_csv(w / 'out' / 'output.csv')
new = dict(pv)
for i, p in enumerate(ch): new[p] = rows[i]
tl = {x['page_id'] for x in man if '<time-modification' in open(x['gt']).read()}
ids = [x['page_id'] for x in man]
f = lambda d, S: sum(d[p]['ed'] for p in S) / sum(d[p]['numsyms'] for p in S)
r_ = lambda d, p: d[p]['ed'] / d[p]['numsyms']
bet = sum(r_(new, p) < r_(pv, p) for p in ch); wor = sum(r_(new, p) > r_(pv, p) for p in ch)
res = dict(start=s, set=es, before=f(pv, ids), after=f(new, ids), changed=len(ch), better=bet, worse=wor, conv_identical=same,
           tup_before=f(pv, [i for i in ids if i in tl]), tup_after=f(new, [i for i in ids if i in tl]),
           oth_before=f(pv, [i for i in ids if i not in tl]), oth_after=f(new, [i for i in ids if i not in tl]), n_tup=len(tl))
json.dump({'summary': res, 'pages_before': {p: pv[p] for p in ids}, 'pages_after': {p: new[p] for p in ids}}, open(OUT / 'result.json', 'w'))
print(json.dumps(res))
