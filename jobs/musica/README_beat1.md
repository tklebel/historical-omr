Round A of the plan to beat homr (issue #42, docs/reviews/beat_homr_plan_1124.md). Not submitted until the Manager's audit.
Submit at Linz, after pick-lane and a fresh A07 stamp, one job per queue file (queue.slurm is resumable; walltime cap of the idle QoS is 24 h):
  sync train/train_smt.py to Linz first (only the OMR_SMT_HEIGHT line differs from the file used for the matched 256k runs; checked 11-24 by diff).
  S1: sbatch -t 08:00:00 jobs/musica/queue.slurm jobs/musica/queue_beat1_age.txt
  S2: sbatch -t 20:00:00 --export=ALL,OMR_SMT_HEIGHT=384 jobs/musica/queue.slurm jobs/musica/queue_beat1_h384.txt   (train and decode both read the variable)
  S3: sbatch -t 14:00:00 jobs/musica/queue.slurm jobs/musica/queue_beat1_s512k.txt
