"""W&B logging for training runs: always entity ruggero, one project, resumable run id, off only when asked and recorded."""
import sys
import types

import pytest

from train import tracking


class FakeWandb(types.SimpleNamespace):
    def __init__(self):
        super().__init__(inits=[], logged=[], finished=0)

    def init(self, **kw):
        self.inits.append(kw)
        return types.SimpleNamespace(log=lambda d, step=None: self.logged.append((step, d)),
                                     finish=lambda: setattr(self, "finished", self.finished + 1))


@pytest.fixture
def fake(monkeypatch):
    f = FakeWandb()
    monkeypatch.setitem(sys.modules, "wandb", f)
    return f


def test_entity_is_ruggero_even_if_env_says_personal(fake, monkeypatch):
    monkeypatch.setenv("WANDB_ENTITY", "ruggsea")
    tracking.start("train/runs/stage1b.pdmx.n8000.s0", {"lines": 8000}, group="stage1b")
    assert fake.inits[0]["entity"] == "ruggero" and fake.inits[0]["project"] == "historical-omr"


def test_run_id_is_stable_so_a_resume_continues_the_same_run(fake):
    tracking.start("train/runs/a.b.s0", {}, group="g")
    tracking.start("train/runs/a.b.s0", {}, group="g")
    assert fake.inits[0]["id"] == fake.inits[1]["id"] and fake.inits[0]["resume"] == "allow"


def test_log_passes_step(fake):
    t = tracking.start("train/runs/x", {}, group="g")
    t.log(300, loss=1.5)
    assert fake.logged == [(300, {"loss": 1.5})]


def test_missing_wandb_fails_loudly_not_silently(monkeypatch):
    monkeypatch.setitem(sys.modules, "wandb", None)
    with pytest.raises(SystemExit, match="wandb"):
        tracking.start("train/runs/x", {}, group="g")


def test_off_is_explicit_and_returns_a_noop(monkeypatch):
    monkeypatch.setitem(sys.modules, "wandb", None)
    t = tracking.start("train/runs/x", {}, group="g", off=True)
    t.log(1, loss=0.1)
    assert t.state == "off"
