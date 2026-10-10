"""q_NN.txt per batch: the grid brief + the countries + what the grid already holds for them (to extend, not repeat)."""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
grid = [json.loads(l) for l in open(R / "registry/grid.jsonl")]
KINDS = ["printed_scores", "manuscripts", "chant_liturgical", "tablature", "early_printed_partbooks",
         "opera_libretti_scores", "folk_ethnographic", "band_military", "publishers_archives",
         "machine_readable_scores", "omr_datasets"]
brief = (R / "registry/sweep/brief_grid.md").read_text()
for b in map(json.loads, open(R / "data/sweep/grid/batches.jsonl")):
    lines = []
    for c in b["countries"]:
        iso = c.split()[0]
        have = {g["kind"]: len(g["sources"]) for g in grid if g["country"] == iso}
        empty = [k for k in KINDS if k not in have]
        lines.append(f"{c}\n  kinds with NO source yet (search these hardest): {', '.join(empty) or 'none'}"
                     f"\n  kinds already covered (sources known): {', '.join(f'{k} ({n})' for k, n in have.items()) or 'none'}")
    (R / f"data/sweep/grid/q_{b['batch']:02d}.txt").write_text(brief + "\n".join(lines) + "\n")
