Round A of the plan to beat homr (issue #42, docs/reviews/beat_homr_plan_1124.md). S1-S3 not submitted until the Manager clears the fixed plan; S4 held.
Order at submit: pick-lane, fresh A07 stamp (T17), sync train/train_smt.py to Linz (only the OMR_SMT_HEIGHT line differs from the file used for the matched 256k runs; diffed 11-24).
  S1: sbatch -t 08:00:00 jobs/musica/queue.slurm jobs/musica/queue_beat1_age.txt
  S2: sbatch -t 20:00:00 --export=ALL,OMR_SMT_HEIGHT=384 jobs/musica/queue.slurm jobs/musica/queue_beat1_h384.txt   (train and decode both read the variable)
  S3: first copy last.pt and manifest.json of /scratch/fs201045/rl41113/omr-runs/smt.matched.lmx.s0 into /scratch/fs201045/rl41113/omr-runs/beat1.s512k.s0 (md5 both ends; the original stays untouched), then
      sbatch -t 08:00:00 jobs/musica/queue.slurm jobs/musica/queue_beat1_s512k.txt   (train_smt resumes at step 256000 with the saved optimizer state; constant learning rate)
