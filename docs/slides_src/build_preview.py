import json,re,shutil,sys,os
src='../deck/project'; out=sys.argv[1]
os.makedirs(out,exist_ok=True)
for f in os.listdir('p9'):
    if f not in('index.html','deck.css') and not os.path.exists(f'{out}/{f}'):
        (shutil.copytree if os.path.isdir(f'p9/{f}') else shutil.copy)(f'p9/{f}',f'{out}/{f}')
shutil.copy(f'{src}/deck.css',f'{out}/deck.css')
ids={'55a624da27311a8ecacd14aec9c10a5e':'olimpic_scanned_line.png','7d2d4d3f1cde323ec3e93c1363ad9e9e':'olimpic_synthetic_line.png','8e39a48b319d1dc2937e8eb90c229fbe':'grandstaff_line.png','a1f77dad80e0ff3d52b719b0060d4792':'bsb_pool_page.jpg','90aa1095ee882fac6e2eea874ef63785':'prediction_vs_truth.png','dbd9d1cf1afe32f705e9f28aa2440f87':'damage_before_after.png','1135d9a2453089af0ce2c97951a34610':'pd_a_crop.jpg','9f046c196b45cd14a8c18bf830894cf1':'pd_b_web.jpg','a6a677dadaa80ea71f5998169a94682c':'pd_c.jpg','12ccd8cd931acd482b8ce377182d2b2a':'paper_patches_strip.png'}
shutil.copy('/data/nfs/ruggsea/historical-omr/docs/img/paper_patches_strip.png',out)
order=json.load(open(f'{src}/deck.json'))['order']
h='<!doctype html><meta charset=utf-8><style>*{margin:0;padding:0}body{width:1920px}section{width:1920px;height:1080px}aside{display:none}table{border-collapse:collapse}</style><link rel=stylesheet href=fonts/fonts.css><link rel=stylesheet href=deck.css>\n'
for s in order:
    t=open(f'{src}/slides/{s}.html').read()
    for k,v in ids.items(): t=t.replace('/_blob/'+k,v)
    h+=t
open(f'{out}/index.html','w').write(h)
