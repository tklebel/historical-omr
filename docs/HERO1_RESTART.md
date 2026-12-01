# Hero 1 (#140): how to restart anything, for whoever is awake (written 2026-11-30 22:40Z)

Any Claude session or person with the artemis -> musica-lnz ssh connection can do every step below. No step needs the author of the runs.

## 1. Is training alive? (Linz)
    ssh musica-lnz '/opt/slurm/rocky-10.2/25-11-8-1/bin/squeue -u $USER -h -o "%i %T %M %j"'
    ssh musica-lnz 'for n in hero1.musvitplus.s0 hero1.musvitplus.s1 hero1.musvitplus.s2 hero1.musvitlmx.s0 hero1.musvitwide.s0 hero1.musvitcombo.s0; do printf "%-22s " $n; tail -1 /scratch/fs201276/rl41113/omr-runs/$n/metrics.jsonl | cut -c1-40; done'
Each run has a running job plus two chained follow-ons (--dependency=afterany), so a 16-h limit or a crash resumes by itself from last.pt. Chains as of 22:30Z: plus.s0 237021 -> 237139 -> 237140; plus.s1 237022 -> 237137 -> 237138; plus.s2 237023 -> 237135 -> 237136; lmx.s0 237062 -> 237133 -> 237134; wide.s0 237025 -> 237143 -> 237144; combo.s0 237027 -> 237141 -> 237142; mix25.s0 237163 -> 237164; mix50.s0 237165 -> 237166 (hedge starts, OLiMPiC share 25% and 50%).

## 2. A run has no job left (chain exhausted or all cancelled): resubmit, it resumes
    ssh musica-lnz 'cd /data/fs201045/rl41113/historical-omr && /opt/slurm/rocky-10.2/25-11-8-1/bin/sbatch -t 16:00:00 --export=ALL,OMR_SMT_HEIGHT=256 jobs/musica/queue3.slurm jobs/musica/queue_hero1_<name>.txt'
with <name> one of musvitplus_s0, musvitplus_s1, musvitplus_s2, musvitlmx_s0, musvitwide_s0, musvitcombo_s0. Add a second chained job: `--dependency=afterany:<the job id just printed>`. Never edit the queue files or train/ on Linz while a job runs.

## 3. A run repeats the same crash twice (read train.log on Linz)
A cuDNN / flash-attention error ("mha_graph.execute ... is_good()") is a node hiccup: resubmit (step 2). Anything else: stop that run, leave the other five, write the error in DECISIONS, do not change code under the running jobs.

## 4. Kept weights and curves
Weights step_<N>.pt every 32,000 steps in each run folder. Scoring: on artemis, tmux session omr-curves runs ops/curve_watch.py (pulls each step file, decodes on a card with >= 12 GB free, scores OLiMPiC tuning, SMB dev2 and the drawn twins, writes the scratchpad curves.json the run board reads). If it is dead:
    tmux new-session -d -s omr-curves
    # three watchers on disjoint runs (00:15Z 2026-12-01: one sequential watcher fell behind, 24 run x set items per 32k step level at ~10 min each)
    S=/tmp/claude-1004/-data-nfs-ruggsea-historical-omr/5a63dbab-6a9d-4e7a-9d6e-6b03501f8e05/scratchpad; PY=/data/nfs/ruggsea/historical-omr/.venv-gpu/bin/python; i=1
    for runs in "hero1.musvitplus.s0 hero1.musvitplus.s1 hero1.musvitplus.s2" "hero1.mix50.s0 hero1.mix25.s0 hero1.musvitlmx.s0" "hero1.musvitwide.s0 hero1.musvitcombo.s0"; do
      tmux new-window -t omr-curves -n w$i; tmux send-keys -t omr-curves:w$i "cd $S/integ && CURVE_GPUS=0,1,2,3 $PY ops/curve_watch.py $runs --sleep 300 2>&1 | tee -a $S/curve_watch.w$i.log" Enter; i=$((i+1)); done
    Check: `pgrep -f "python ops/curve_watch.py"` lists three PIDs; logs curve_watch.w1..3.log in the scratchpad. Never run two watchers on the same run (they would decode into the same folder).
(ops/curve_watch.py is also on main after #139; the worktree above holds the curves.json the board reads.) Backup when artemis or the network is down: a Linz-side job, jobs/musica/curve_decode.slurm, loops every 10 min over the six hero1.musvit* runs (chain 237145 -> 237146 -> 237147) and over hero1.mix25.s0 and hero1.mix50.s0 (chain 237167 -> 237168 -> 237169), newest step first. Per step it writes /scratch/fs201276/rl41113/omr-runs/<run>/curve/step_<N>/pred/<set>.tuning.jsonl and decode.<set>.log (EXIT_CODE 0 = complete) for olimpic-scanned, smb-dev2 and olimpic-drawn (eval sets live under .../omr-runs/evalroot because the Linz data fileset was over quota). Check: `ssh musica-lnz '/opt/slurm/rocky-10.2/25-11-8-1/bin/squeue -u rl41113 -n curve_decode.slurm'`. If a chain is gone, resubmit from /scratch/fs201276/rl41113/omr-runs: `sbatch curve_decode.slurm` (six musvit runs) or `sbatch --export=ALL,HEROES="hero1.mix25.s0 hero1.mix50.s0" curve_decode.slurm`.
Decode one named step file by hand on Linz (example hero1.mix50.s0 step_96000; predictions land in <run>.step<N>/pred/):
    ssh musica-lnz 'export PATH=$PATH:/opt/slurm/rocky-10.2/25-11-8-1/bin; R=/scratch/fs201276/rl41113/omr-runs; run=hero1.mix50.s0; N=96000; d=$R/$run.step$N; mkdir -p $d && ln -sfn ../$run/step_$N.pt $d/last.pt && cp $R/$run/manifest.json $d/ && cd $R && sbatch decode_sets.slurm $run.step$N olimpic-scanned,smb-dev2,olimpic-drawn'
Result: $d/pred/<set>.tuning.jsonl and $d/decode.<set>.log; a set whose log already ends in EXIT_CODE 0 is skipped, so the command can be repeated. Score later on artemis CPU: copy pred/<set>.tuning.jsonl and decode.<set>.log into train/runs/<folder>/ (pred/ subfolder; append the log's EXIT_CODE line to decode.log, which is the file the scorer reads) and run train/predict_smt.py score train/runs/<folder> <set> tuning <model> <seed>.

## 5. The run board
Regenerated every 5 minutes by the scratchpad watcher.sh (http.server on 127.0.0.1:18790 + cloudflared quick tunnel). Stale during a network outage; catches up by itself. If dead: `bash <scratchpad>/watcher.sh &` then a new `cloudflared tunnel --config /dev/null --protocol http2 --url http://127.0.0.1:18790` and post the new address to Ruggero.

## 6. Who decides what
Pick of the final checkpoint: the rule in #140 (last kept weight unless the OLiMPiC curve turns up; then the pick on the first 200 tuning lines, reported on the other 1,196). Stopping a run early: only if its curve is flat for 128,000 steps on all three sets. Anything else about the hero: the Manager, then Ruggero.
