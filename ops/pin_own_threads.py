"""Pin every thread of this user's homr and T175 processes under historical-omr: homr keeps the cores its main thread was started on, T175 avoids cores 348-355 (vic2-sim's chain, Manager 2026-11-24).
Own processes only (uid, cwd under the project, cmdline checked); never kills. usage: python ops/pin_own_threads.py"""
import os, subprocess
uid = os.getuid(); moved = 0
for p in os.listdir('/proc'):
    if not p.isdigit(): continue
    try:
        cmd = open(f'/proc/{p}/cmdline', 'rb').read().replace(b'\0', b' ').decode(errors='ignore'); cwd = os.readlink(f'/proc/{p}/cwd'); st = os.stat(f'/proc/{p}')
    except Exception: continue
    if st.st_uid != uid or not cwd.startswith('/data/nfs/ruggsea/historical-omr'): continue
    if 'homr' in cmd and '--no-title' in cmd:
        try: main = [l.split()[1] for l in open(f'/proc/{p}/status') if l.startswith('Cpus_allowed_list')][0]
        except Exception: continue
        target = main if '-' in main and ',' not in main and len(main) < 8 else None
    elif 't175_embed_check' in cmd and 'systemd' not in cmd: target = '0-347,356-383'
    else: continue
    if target: moved += subprocess.run(['taskset', '-a', '-cp', target, p], capture_output=True, text=True).stdout.count('new affinity')
print('threads set', moved)
