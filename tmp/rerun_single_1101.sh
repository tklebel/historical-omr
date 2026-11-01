#!/bin/bash
# single-spine path after the kern_target fix (rational durations, transpose/tremolo): move old outputs aside, convert again, round trip
cd /data/nfs/ruggsea/historical-omr
for sid in github.com-5d86e302 musicatradicional.imf.csic.es-505417d5 pepi-frommelt-stiftung.li-80913464 pepi-frommelt-stiftung.li-a4712af2 repozitorij.uni-lj.si-7ca1462a; do
  d=data/converted/$sid
  for f in results.jsonl summary.json roundtrip.json kern; do [ -e $d/$f ] && [ ! -e $d/$f.before_fix ] && mv $d/$f $d/$f.before_fix; done
  .venv/bin/python ops/convert_sources.py $sid --workers 2 > data/logs/rerun_single_$sid.log 2>&1; echo "$sid convert exit $?"
  .venv/bin/python ops/roundtrip_check.py $sid --workers 2 >> data/logs/rerun_single_$sid.log 2>&1; echo "$sid roundtrip exit $?"
done
echo ALL_DONE
