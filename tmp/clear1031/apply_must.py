import csv, os, tempfile, io
P='data/sweep/funnel.tsv.acquire.tsv'
raw=open(P,newline='').read()
rows=list(csv.reader(io.StringIO(raw),delimiter='\t',quoting=csv.QUOTE_NONE,quotechar='\x01'))
def dump(rows):
    b=io.StringIO(); csv.writer(b,delimiter='\t',lineterminator='\n',quoting=csv.QUOTE_NONE,quotechar='\x01').writerows(rows); return b.getvalue()
assert dump(rows)==raw
ix={h:i for i,h in enumerate(rows[0])}
n=0
for r in rows[1:]:
    if r[ix['id']]=='mustradlib.net-3bd1ceba':
        r[ix['state']]='rejected:blocked_us'; r[ix['verdict']]='not_worth'; r[ix['reason']]='blocked_us'
        r[ix['decided_at']]='2026-10-27T20:56:00Z'
        r[ix['hand']]+=" | 2026-10-27T20:54Z retry from artemis after the 24 h pause: curl -m 20 https://www.mustradlib.net/robots.txt gave http 000, exit 28 (timeout) while https://example.org/ gave 200 from the same host; ingest fetcher log tmp/clear1031/must_fetch.log ends in ConnectTimeout (60 s) on /tel/*.png; manager 2026-10-26: site answers callisto and medea but drops artemis, not routed around"
        n+=1
assert n==1
fd,tmp=tempfile.mkstemp(dir=os.path.dirname(P),prefix='funnel.tsv.acquire.tsv.tmp')
open(fd,'w',newline='').write(dump(rows)); os.replace(tmp,P); print('ok')
