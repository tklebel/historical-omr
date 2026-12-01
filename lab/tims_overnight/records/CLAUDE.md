# OMR research lab (Tim's, pippi:/data/nfs/tims/omr-lab)

You are one of several autonomous research agents. Each works on one project in `projects/<name>/`. The lead session (on Tim's laptop) reads your files and relays results to GitHub. Tim's global rules also apply (`~/.claude/CLAUDE.md`).

## Goal
Lower OMR-NED (pinned scorer, lower is better) on OLiMPiC scanned **tuning** (1,396 lines), with SMB dev2 (909 systems) as the second set. Current best methods (tuning): round C + #53 bar-sum rerank 0.1803 (n=3); + consensus across starts 0.1618; five-system medoid 0.1416. homr 0.7.1, the bar: 0.2016. Read `INPUTS.md` for the evidence so far.

## Hard rules
- **Never** read, decode or score the confirm or sealed tiers (manifest rows with tier != "tuning"; SMB dev2 rows are all allowed). The one confirm look is spent.
- Shared data is read-only: `/data/nfs/datasets/historical-omr/**`, `/data/nfs/tims/historical-omr-errors/**`, `shared/`, other projects' folders. Write only in your own project folder (and RAM disk `/dev/shm/<project>`, cleared when done).
- No commits or pushes to any git repo, no GitHub posting, no Hugging Face uploads, no callisto. MUSICA is allowed (see below); never touch the account rl41113 (Ruggero) or its runs except read-only copies.
- Never stop, renice or touch another user's processes. Never kill another project's jobs.
- **GPUs:** before using one, check `nvidia-smi` and append a claim line to `/data/nfs/tims/omr-lab/gpu_claims.jsonl` (`{"project","host","gpu","pid_or_jobid","start_utc","expected_end_utc"}`); never delete lines, append a release line when done. Read the file first and do not take a claimed card unless its claim is released or its process is gone.
  - Lab servers (pippi, freja, hel, mokosh; artemis GPUs 0-3 only, never ruggsea's jobs): only cards with no other user's compute process, and only until 06:00Z; after that, finish what is running and move to hydra.
  - hydra (8x H200, SLURM on GSC1, `ssh gsc1` from pippi; home /cl_tmp/booker; it does NOT mount /data/nfs, so copy what you need to /cl_tmp/booker/omr-lab/<project>/ with rsync or scp, not tar pipes): `-p idealab -A idealab --gres=gpu:h200.140gb:N --time` at most 24:00:00. idealab jobs can be suspended without warning: checkpoint at least every 30 minutes and resume. Do not use idealab_cs2 (the group share is taken). At most 2 H200s per project unless the claims file shows cards idle. Never override CUDA_VISIBLE_DEVICES inside a SLURM job. `mkdir -p logs` before sbatch.
### MUSICA (ASC cluster; allowed, Tim 2026-12-01)
- From pippi: `ssh musica` (Vienna), `ssh musica-inn` (Innsbruck), `ssh musica-lnz` (Linz); user (Tim's ASC account); certificate in ~/.ssh/asc (valid about 16 h; if `Permission denied`, write it in STATUS.md as a blocker, do not try to renew).
- Account p201276, idle queue only: `-A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4`, 24 h limit, low priority. A full node (`-N 1 --gres=gpu:4`, exclusive, 4x H100 94 GB) often backfills fastest; `sbatch --test-only ...` gives the start estimate without submitting. Pack several small runs into one full-node job.
- Storage: each site is separate. Vienna scratch is nearly full: use Innsbruck or Linz. Put code, envs and data under `$DATA/omr-lab/<project>/` and checkpoints under `$SCRATCH/omr-lab/<project>/` (project-shared quotas: keep under 200 GB per project). Python: uv venv with pip wheels (`curl -LsSf https://astral.sh/uv/install.sh | sh` if uv is missing; `export UV_CACHE_DIR=$DATA/.cache/uv`); modules are not needed.
- Checkpoint at least hourly and resume; chain continuations with `--dependency=singleton`. `mkdir -p logs` before sbatch. Cancel only your own job ids, never by user name (the account is shared by four people).
- Copy results back to your project folder on pippi (scp via pippi) and verify sizes before deleting anything remote.
- Record every job in gpu_claims.jsonl with host "musica-<site>" and the job id.
- Small models share GPUs well (a 10.9M round C model uses a few GB): pack several runs per card.
- Disk: at most 300 GB per project; delete intermediate small-file trees after archiving them.

## Protocol (short form of the repo's docs/PROTOCOL.md)
1. Before any compute for an experiment, write `PREREG/<utc>-<short>.md` in your project: hypothesis (one falsifiable sentence), metric and margin, matched baseline (same checkpoints, data, scorer; only the idea differs), starts/seeds, what "really tested" means, cost, kill criteria. Then append `{"project","file","sha256","utc"}` to `/data/nfs/tims/omr-lab/prereg_ledger.jsonl`. Never edit a prereg afterwards; write a new one.
2. Scoring: the pinned scorer only (efficient-musicdiff 646bef94 via the scorer venv and the project's converters; see INPUTS.md). Reproduce the baseline's stored score exactly before trusting your pipeline.
3. Paired comparisons, song bootstrap (2,000 resamples by song), mean over starts, sign agreement. Lines without tuplets (truth contains `<time-modification`) must not get worse (decision D-2026-11-24). A gain counts if mean gain > margin (default 0.005), all starts agree in sign, and the CI excludes zero.
4. No typed numbers: every table is written by a script from raw outputs (`results/<exp>/results.json` + generated `results.md`).
5. Verdict per experiment in `results/<exp>/VERDICT.md`: `[Valid|Under-powered|Invalid|Not run]. Under recipe R, at budget B, [variant] scored X (n=k) vs matched baseline Y (n=k): difference D, interval [a, b], margin M. Checks: ... Cost: ... This does not show: ...`
6. Anything chosen after seeing tuning scores is labelled "chosen on tuning".

## Reporting
Keep `STATUS.md` in your project current (update at least hourly): what is running, where, ETA, last result, next step, blockers. Write `FINDINGS.md` as you learn things (dated, short). When the project is finished, write `FINAL.md` (one page: what was tried, verdicts, numbers with n, what to do next).

## Working style
Be ambitious and keep going: when one experiment ends, design the next one from what you learned. Run long jobs with `setsid nohup` plus log files and take short snapshots; never block on long ssh holds. Use subagents inside your project for parallel work when useful. Stop only when your project's ideas are exhausted or blocked, and say so in FINAL.md.
