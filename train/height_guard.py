"""Decode must use the image height the model was trained at. The height comes from OMR_SMT_HEIGHT (train_smt.HEIGHT), the saved model does not store it
and the position tables are not saved (modeling_smt.py:24, persistent=False), so a model trained at 384 or 512 and decoded with the variable unset would run
at 256 with no error (found 11-24 by a research helper, confirmed in code). Refuse instead. A manifest without 'height' is a 256 run."""
import json
from pathlib import Path


def check_height(run: Path, current: int):
    m = json.loads((Path(run) / "manifest.json").read_text())
    trained = int(m.get("height", 256))
    if trained != int(current):
        raise SystemExit(f"REFUSED: {run} was trained at image height {trained} but this decode runs at {current}; set OMR_SMT_HEIGHT={trained} (the manifest is the source of truth)")
    return trained
