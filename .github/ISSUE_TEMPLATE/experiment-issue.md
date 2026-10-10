---
name: Experiment
about: Preregistered GPU experiment (filed BEFORE any compute; no issue = no GPU)
title: "EXP: <short name>"
labels: experiment
---

## Hypothesis
<one falsifiable sentence>

## Metric + gate
<official-path metric> wins if <threshold>. Proxy/dev metrics are advisory only.

## Budget cap
Projected replay: <X> H100h (teacher inference counts). Project cap: <Y>.

## Parents
<issue refs this builds on, or "none">

## Config
<pool/data refs, seeds, LR, steps, lane/GPU allocation>

## Kill criteria
<stop early if...>

## Verdict (filled by auditor at close)
- Result: <confirmed/rejected> <numbers, n, eval path>
- Budget actuals: <X> H100h
- Artifacts: <paths to RESULTS.md, manifest.json, eval JSONs>
