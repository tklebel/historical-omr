# historical-omr project instructions

Records (rules/project-records.md): STATE.md (top block, then log), DECISIONS.md, LIMITATIONS.md, docs/PAPER.md. Older log (local, not tracked): STATE_ARCHIVE.md.

## Read and grep rule (Ruggero, 2026-11-02, verbatim, via the manager)
"incoraggi modelli a greppare cose in questi file ... far sì che le cose vengano ricordate ... le ultime N decisioni limiti più tutte le cose che sono rilevanti, usando grep o semantic grep"
- At session start and after every compaction read the STATE top block and the newest decisions and limitations (the last week), plus every older entry relevant to the task, found with grep (ids, source ids, model and dataset names).
- Before any decision, grep DECISIONS.md and LIMITATIONS.md for the same fork.
- A decision made (including Ruggero's answer): DECISIONS entry in the same turn, his words verbatim. A limit accepted or a check dropped: LIMITATIONS entry in the same turn with paper wording.
- Numbers Ruggero reads are written by hand from script output and reviewed, never automatic reports ("Non voglio report automatici"). Paper numbers need opus-auditor first.
- Worker briefs that touch a choice of this project name these files and the grep.

## Experiments follow the protocol (Ruggero, 2026-11-28: "can u for example start adopting it in omr?")
Every experiment follows docs/PROTOCOL.md (the lab copy is ~/claude-code-config/rules/experiment-protocol.md) and starts from docs/RECIPE.md: issue with the section-5 fields before any GPU, run folder, run check, verdict in the section-12 form; the Manager is the auditor who closes issues.
