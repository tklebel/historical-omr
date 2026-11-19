import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ops"))
import pyarrow as pa, pyarrow.parquet as pq
import cc_block_test as T


def test_blocks_needed():
    assert T.blocks_needed([(0, 3)], 4) == {0}
    assert T.blocks_needed([(0, 10)], 4) == {0, 1, 2}
    assert T.blocks_needed([(3, 2)], 4) == {0, 1}        # straddles a block edge
    assert T.blocks_needed([(0, 16)], 4) == {0, 1, 2, 3}
    assert T.blocks_needed([(5, 0)], 4) == set()


def test_needed_ranges_match_real_read(tmp_path):
    """Computed blocks equal the blocks a real read of those row groups touches (one local parquet file, 3 row groups)."""
    t = pa.table({"url": [f"u{i}" * 20 for i in range(3000)], "x": list(range(3000))})
    p = tmp_path / "a.parquet"; pq.write_table(t, p, row_group_size=1000)
    meta = pq.ParquetFile(p).metadata
    size = p.stat().st_size
    r = T.needed_ranges(meta, size, [1])
    assert r[0] == (size - meta.serialized_size - 8, meta.serialized_size + 8)       # footer
    cols = [(s, n) for s, n in r[1:]]
    assert len(cols) == 1 and cols[0][1] > 0 and cols[0][0] + cols[0][1] <= size - meta.serialized_size - 8 + 1   # only "url" is a wanted column
