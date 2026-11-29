# Deletion log

Every deletion of data or files made by this project is listed here before it happens: path, size, why, who allowed it.

## 2026-11-29, Linz fileset fs201045 (full), 5 files
Allowed by: Ruggero, relayed by the Manager at 2026-11-29 (message to this session: "Ruggero gave me his word to clear space. Delete your 3 stray logs and the two code_before_sync_*.tar ... Nothing else."). All five were created by this project.

| path (Linz) | bytes | what it is |
|---|---|---|
| /data/fs201045/rl41113/historical-omr/jobs/musica/queue.231896.log | 72 | Slurm log of the height-384 rerun, written to fs201045 by the old job header |
| /data/fs201045/rl41113/historical-omr/jobs/musica/queue.235091.log | 123 | Slurm log of cancelled round C submit 235091 |
| /data/fs201045/rl41113/historical-omr/jobs/musica/queue.235092.log | 123 | Slurm log of cancelled round C submit 235092 |
| /data/fs201045/rl41113/historical-omr/code_before_sync_09bfa4eb.tar | 122,880 | backup of the 25 Slurm scripts replaced by the 11-29 jobs sync |
| /data/fs201045/rl41113/historical-omr/code_before_sync_9fdb9144.tar | 1,495,040 | backup of train/eval/ir replaced by the 11-27 sync to commit 9fdb9144 |

Total 1,618,238 bytes. The files the backups held are in git (the repo commits before 9fdb9144 and the Slurm scripts at their old commits). Nothing else was touched.
