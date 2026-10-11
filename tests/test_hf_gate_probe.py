import pytest

from ops.hf_gate_probe import content_file


def test_picks_the_weights_not_the_public_files():
    sizes = {"README.md": 5000, ".gitattributes": 1500, "LICENSE.txt": 7700, "config.json": 2000,
             "model.safetensors": 1_900_000_000}
    assert content_file(sizes) == "model.safetensors"


def test_unknown_sizes_do_not_crash():
    assert content_file({"README.md": None, "data.parquet": 10}) == "data.parquet"


def test_empty_repo_is_untestable():
    with pytest.raises(ValueError):
        content_file({})
