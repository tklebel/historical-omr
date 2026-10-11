"""Issue #22: lets Transcoda's SMT++ adapter (src/benchmark/adapters.py) run the PUBLIC SMT code.

Transcoda's adapter calls `predict(batch, image_sizes=..., convert_to_str=True)`, a signature from its own copy of the
SMT code, which is not published. The public code that matches the checkpoint PRAIG/smt-fp-grandstaff is
github antoniorv6/SMT @20d8240c (data/raw/git/smt; 0 missing / 0 unexpected weights; antoniorv6/SMT-plusplus leaves
the whole decoder randomly initialised). Its predict() takes one image and no image_sizes. With one page per batch
(Transcoda's CPU default) image_sizes carries nothing, so this wrapper drops it and refuses larger batches.
Placed at transcoda/models/external/praig-smt, the path the adapter puts on sys.path.
"""
import importlib.util
from pathlib import Path

_UPSTREAM = Path(__file__).resolve().parents[3] / "data" / "raw" / "git" / "smt" / "smt_model"
_spec = importlib.util.spec_from_file_location("smt_model_upstream", _UPSTREAM / "__init__.py",
                                               submodule_search_locations=[str(_UPSTREAM)])
_upstream = importlib.util.module_from_spec(_spec)
import sys  # noqa: E402
sys.modules["smt_model_upstream"] = _upstream
_spec.loader.exec_module(_upstream)

SMTConfig = _upstream.SMTConfig


class SMTModelForCausalLM(_upstream.SMTModelForCausalLM):
    def predict(self, input, image_sizes=None, convert_to_str=False):
        if input.shape[0] != 1:
            raise ValueError(f"batch of {input.shape[0]} pages: the public predict() decodes one page; use --batch-size 1")
        return super().predict(input, convert_to_str=convert_to_str)
