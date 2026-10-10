# historical-omr

Optical music recognition for messy historical score scans → clean machine-readable scores, trained
without new human labelling. Plan: `docs/PLAN_v2.md`. Live state and next steps: `STATE.md`.

| folder | what |
|---|---|
| `registry/` | one YAML row per data source + scouted candidates |
| `ingest/` | fetch, verify, store (G1), storage budget (G2), politeness (G4), canaries (G3) |
| `ir/` | canonical score representation + converters + round-trip tests (G5) |
| `firewall/` | train/test leakage detection (G6) |
| `eval/` | frozen evaluation harness (G9) and generated claim table (G11) |
| `synth/` | fake-scan generation |
| `train/` | training code (each GPU run = a GitHub issue) |
| `ops/` | heartbeat (G12), budget reports |
| `handoff/` | inbox from the laptop session: plan, survey, registry rows as delivered |
| `data/` | bulk data, never committed |
