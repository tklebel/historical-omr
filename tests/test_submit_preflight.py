from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ops"))
from submit_preflight import check


def queue(tmp_path, name, rows="x.s0 --recipe r --steps 10\n"):
    p = tmp_path / name
    p.write_text(rows)
    return p


def test_height_384_queue_without_export_is_refused(tmp_path):
    q = queue(tmp_path, "queue_beat1_h384d.txt")
    assert check(q, ["-J", "beat1-h384d", "-t", "24:00:00", "jobs/musica/queue3.slurm", str(q)])   # the 11-28 miss: a 384 run trained at 256


def test_height_384_queue_with_export_passes(tmp_path):
    q = queue(tmp_path, "queue_beat1_h384d.txt")
    assert not check(q, ["--export=ALL,OMR_SMT_HEIGHT=384", "jobs/musica/queue3.slurm", str(q)])


def test_wrong_height_in_export_is_refused(tmp_path):
    q = queue(tmp_path, "queue_beat1_h384d.txt")
    assert check(q, ["--export=ALL,OMR_SMT_HEIGHT=512", "jobs/musica/queue3.slurm", str(q)])


def test_marker_in_the_queue_file_counts(tmp_path):
    q = queue(tmp_path, "queue_vlm.txt", "#height=512\nx.s0 --recipe r\n")
    assert check(q, ["jobs/musica/queue3.slurm", str(q)])
    assert not check(q, ["--export=ALL,OMR_SMT_HEIGHT=512", "jobs/musica/queue3.slurm", str(q)])


def test_height_256_queue_needs_nothing(tmp_path):
    q = queue(tmp_path, "queue_matched.s0.txt")
    assert not check(q, ["jobs/musica/queue3.slurm", str(q)])
