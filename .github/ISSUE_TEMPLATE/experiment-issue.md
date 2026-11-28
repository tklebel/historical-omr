---
name: Experiment
about: Experiment proposal (filed BEFORE any compute; no issue = no GPU). Fields from docs/PROTOCOL.md section 5
title: "EXP: <short name>"
labels: experiment
---

## Hypothesis
<one falsifiable sentence>

## Metric and win margin
<official-path metric (OMR-NED on OLiMPiC scanned tuning-dev, scoring-code hash from eval.harness.harness_hash()) and the margin that counts as a win, written now; larger than the seed spread of the reference (docs/RECIPE.md). Proxy metrics are advisory only.>

## Matched baseline, side by side
| setting | baseline | this experiment |
|---|---|---|
| <data, steps, batch, lr, height, target, decode, ...> | | |

## Can the effect be seen
<expected size against seed spread; seeds and steps needed>

## What "really tested" means here
<the component is used, trained and not masked: how you will show it>

## Cost and kill criteria
Planned: <X> H100-h (measured or inferred). Project cap: <Y>. Stop early if: <...>

## Parents
<issue refs this builds on and whether they are still valid, or "none">

## Run id
<date, project, short name, random suffix; one per run>

## Verdict (filled by the auditor at close; template in docs/PROTOCOL.md section 12)
[valid / under-powered / invalid / not run]. Under recipe R, at budget B (steps, seeds), <variant> scored X (n=k) vs matched baseline Y (n=k): difference D, interval [a, b], margin M. Checks: section 9 <pass/fail>, section 11 <pass/fail>. Cost: planned P H100-h (measured/inferred), actual A H100-h. This does not show: <...>
