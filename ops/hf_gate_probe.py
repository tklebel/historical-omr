"""Is a gated Hugging Face repo open to us? Asks for the repo's largest file (the weights or the data), never a card.

Gated repos serve some files to anyone (README.md, .gitattributes, and in Meta's repos LICENSE.txt), so reading one
of those says nothing about access: on 2026-10-11 a README read was taken as "PRAIG/SMB granted" while every data file
still answered 403, and a first fix that only skipped README/.gitattributes reported Llama-3.2-11B-Vision open off its
LICENSE.txt. This probe asks for the headers (no download) of the largest listed file and prints one line per repo
with the time of the check. 1 s between repos.

usage: uv run python ops/hf_gate_probe.py dataset:PRAIG/SMB model:guangyangmusic/legato-2 ...
"""
import sys
import time
from datetime import datetime, timezone

from huggingface_hub import HfApi, get_hf_file_metadata, hf_hub_url
from huggingface_hub.utils import GatedRepoError


def content_file(sizes: dict[str, int | None]) -> str:
    """The largest file: a model's weights or a dataset's data, never a card or licence that may be public."""
    if not sizes:
        raise ValueError("repo lists no files; access cannot be tested")
    return max(sizes, key=lambda f: sizes[f] or 0)


def probe(kind: str, repo: str) -> str:
    info = HfApi().repo_info(repo, repo_type=kind, files_metadata=True)
    f = content_file({s.rfilename: s.size for s in info.siblings})
    try:
        get_hf_file_metadata(hf_hub_url(repo, f, repo_type=kind))
        return f"OPEN ({f})"
    except GatedRepoError:
        return f"GATED ({f})"


def main():
    for arg in sys.argv[1:]:
        kind, repo = arg.split(":", 1)
        at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        print(at, f"{kind}:{repo}", probe(kind, repo), flush=True)
        time.sleep(1)


if __name__ == "__main__":
    main()
