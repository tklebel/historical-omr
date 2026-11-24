"""T174: classify who set the rights mark of each fetched IA item (see docs/reviews/ia_mark_setters_1124.md section 5)."""
import json, re, glob, os, collections
R = '/data/nfs/ruggsea/historical-omr/'
pages = json.load(open(R + 'tmp/t174_pagecount.json'))
def L(v):
    if v is None: return ''
    return ' ; '.join(map(str, v)) if isinstance(v, list) else str(v)
INST = re.compile(r'(@[^@]*\.(edu|gov|ac\.[a-z]{2})$)|(@(si\.edu|utoronto\.ca|mhnsw\.au)$)|(^(music\.)?library[-a-z.]*@)', re.I)
cls, ex, sub = {}, collections.defaultdict(list), collections.Counter()
for i in sorted(pages):
    p = R + f'data/scans/internet_archive/meta/{i}.json'
    if not os.path.exists(p): continue
    m = json.load(open(p)).get('metadata', {})
    contrib, sponsor, scc, up = L(m.get('contributor')), L(m.get('sponsor')), L(m.get('scanningcenter') or m.get('scanningcentre')), L(m.get('uploader'))
    mark = ' | '.join(f'{k}={L(m[k])}' for k in ('licenseurl', 'possible-copyright-status', 'rights') if m.get(k))
    if contrib or sponsor: c, why = 'library', 'contributor/sponsor set'
    elif scc: c, why = 'scanning centre', 'scanningcentre set, no contributor/sponsor'
    elif up and INST.search(up) and mark: c, why = 'library', 'institutional uploader account'
    elif up and mark: c, why = 'uploader', 'user account, mark in metadata'
    else: c, why = 'unknown', 'no mark or no uploader'
    sub[(c, why)] += 1
    cls[i] = c
    ex[c].append((i, pages[i], contrib, sponsor, scc, up, L(m.get('collection')), mark))
pg = collections.Counter(); it = collections.Counter()
for i, c in cls.items(): pg[c] += pages[i]; it[c] += 1
out = []
for c in ('library', 'scanning centre', 'uploader', 'unknown'): out.append(f'{c}: {it[c]} items, {pg[c]} pages')
out.append('sub-rules: ' + '; '.join(f'{c}/{w}={n}' for (c, w), n in sorted(sub.items())))
for c in ('library', 'scanning centre', 'uploader', 'unknown'):
    out.append(f'\nexamples {c}')
    step = max(1, len(ex[c]) // 5)
    for e in ex[c][::step][:5]: out.append('  ' + ' | '.join(map(str, e)))
out.append(f"\nMARKS2: library {pg['library']} pages; scanning centre {pg['scanning centre']}; uploader {pg['uploader']}; unknown {pg['unknown']}; items fetched {len(cls)} of 2876")
print('\n'.join(out))
