# ARCHE Mahler scans through the page reader (2026-12-01)

Scripts behind `docs/reviews/arche_mahler_1201.md`. They are a one-off run, kept for the record; paths in `run_sets.sh` and `make_examples.py` point at the folders of that run on mokosh.

| File | What it does | Environment |
|---|---|---|
| `fetch_sets.py` | lists the TIFF files of chosen ARCHE collections through the ARCHE search API and downloads a few pages of each | system python |
| `prep_pages.py` | TIFF to PNG pages and a `manifest.jsonl` (`page_id`, `image`) | reader venv |
| `find_units.py` | homr 0.7.1 staff finder as in `ops/page_reader.py find` (branch `exp/page-reader`), but it keeps every unit of a system (single staff or braced pair) with its own box | homr venv |
| `piano_systems.py` | writes `systems.piano.json` with only the braced pair of each system, in the page reader's format; also the ink in the sung-text band per system | reader venv |
| `page_beam_rerank.py` | beam 8 + bar-sum rerank per system crop: crops of `ops/page_reader.py`, `train/beam_decode.beam_decode_nbest`, `pick()` of `ops/beam_rerank.py` | reader venv, GPU |
| `render_compare.py`, `make_examples.py` | scan crop above, the reading engraved by Verovio below | reader venv |
| `run_sets.sh` | the whole chain for the five piano sets | |

Join is `ops/page_reader.py join` from branch `exp/page-reader`, unchanged. `page_beam_rerank.py` stands in for `ops/page_reader_beam.py`, which was not on the remote on 2026-12-01.

Environments (uv): reader = `requirements.txt` with the CUDA build of torch 2.14.1, plus `transformers==4.49.0`, `huggingface-hub<1`, `loguru`; homr = Python 3.11 with `homr==0.7.1` and `onnxruntime` (CPU); lmx = a copy of the `lmx` package from `data/tools/lmxenv`, passed as `LMX_PYTHON`.
