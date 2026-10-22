"""W&B logging for training runs. Entity is always ruggero (the personal entity ruggsea is out of storage); one project."""
import sys
from pathlib import Path

ENTITY, PROJECT = "ruggero", "historical-omr"


class Tracker:
    def __init__(self, run, state):
        self.run, self.state = run, state

    def log(self, step, **values):
        if self.run:
            self.run.log(values, step=step)

    def finish(self):
        if self.run:
            self.run.finish()


def start(out, config, group, off=False):
    """Fixed run id (the output folder name), so a resume from last.pt continues the same W&B run."""
    if off:
        return Tracker(None, "off")
    try:
        import wandb
    except ImportError:
        wandb = None
    if wandb is None:
        sys.exit("wandb is not installed here; install it or pass --no-wandb (recorded in the manifest as wandb: off)")
    name = Path(out).name
    run = wandb.init(entity=ENTITY, project=PROJECT, id=name, name=name, group=group, config=config, resume="allow")
    return Tracker(run, "on")
