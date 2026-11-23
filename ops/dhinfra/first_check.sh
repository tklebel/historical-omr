# First checks after SSH login (UNTESTED; commands from the console docs, via the Manager). Run by hand, one at a time.
srun -p compute --ntasks=1 --time=00:10:00 hostname                       # docs quick check (short job, under 5 min is not scored)
sinfo -N -O "NodeHost:16,Partition:12,Gres:34,GresUsed:38,StateLong:10"   # shows the real gres string for the L40S (we assume gpu:l40s:1)
squeue -u $USER
# after the smoke job:  sacct -j <jobid> -o JobID,ReqTRES%40,MaxRSS,Elapsed,State     (no -X, or MaxRSS is empty)
# CT per job: console dashboard "Efficiency" table (jobs under 5 min not listed; GPU numbers about 1 h after the end)
# cancel: scancel <jobid>   (only our own job id)
