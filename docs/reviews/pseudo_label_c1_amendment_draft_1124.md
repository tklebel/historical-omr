# DRAFT (not filed, not run): amendment to preregistration #41 for a copista teacher, and what C1 would test

Draft 2026-11-24 for the Manager. The Manager holds C1 until S2 and S4 are read (about 11-26). Nothing here is submitted. Sources: docs/reviews/copista_teacher_measure_1124.md (STOP), docs/reviews/copista_teacher_measure_draw2_1124.md (PASS with F2), docs/reviews/pseudo_label_amendment_1124.md (filed), docs/reviews/scan_pages_tiers_1124.md.

## What changes against the filed amendment
1. Teacher: copista-28m v1.3.4 (Apache-2.0 weights and code, NOTICE to keep: credit and link github.com/kobimusic/copisteria, state our changes) on CPU, in place of the SMT 256k teacher whose lines were 88 of 100 wrong (T163). Weights md5 ab5d420ac94c5cddd7b392a4dd93281f (detector file).
2. Line filter: the filed T177 rule (exactly 2 staves, width/height 2.5-6.5) plus F2 on copista's output (at least 10 notes and 2 to 16 measures), as preregistered in copista_teacher_prereg_draw2_1124.md. Plus a layout rule for conversion: keep only crops where copista wrote 1 part with 2 staves (97 of the 131 F2 crops of the second draw, 74%; the 28 crops with 2 parts of 1 staff each are not used until a part-to-staff mapping is tested).
3. Pool: open tier only. BSB Public Domain Mark pages 71,203 (tier A) and the Internet Archive pages whose mark is licence-grade and set by the contributor or sponsor: 1,406 (PDM 1,046, CC0 6, CC public-domain dedication 116, CC BY 4.0 238). The 9,354 other IA pages (library statement or status flag) and the 5,559 pages of the 341 institutional-uploader items stay out, as ruled. SLUB (305) only if its terms are read. Transcriptions follow the page's terms (D-2026-11-24-h): lines from tier A pages are tier A.
4. Firewall: the cross-library embedding check (T175, threshold cosine 0.98, 1,212,679,472 pairs, prereg 73a8014b) must be finished and its excluded items removed (data/pools/scans_excluded_emb.jsonl) before any line is built.
5. Leak check on the converted lines: the min9 rule as filed (containment >= 0.25 and at least 9 shared interval 6-grams, 20-gram floor) on the LMX interval sequence, on copista's MusicXML converted to LMX with the project linearizer (data/tools/lmxenv); lines that cannot be converted are dropped and counted.
6. Draw and read: the filed fresh-read rule is replaced by what C0 already did (two draws, both read; draw 2 met the rule). A further read is taken on the converted, leak-checked lines of the final set: 100 lines, agent and author, same limits (at most 30 wrong by the agent and 6 of 20 by me), before any arm is built.

## Expected size (estimates from the second draw, labelled)
Per page: 0.49 crops after T177, 0.44 after F2, about 0.32 in the 1-part-2-staff layout (97 of 131). Open-tier pages 72,609 (BSB 71,203 + IA 1,406): about 23,000 lines before the leak check (estimate; the draw sampled both libraries, the open-tier mix is different). Cost: copista 7 to 30 s per crop on CPU (7.35 s at load 80, 29.5 s at load 1,100) for about 35,000 crops after T177: 70 to 290 CPU-slot hours, 6 to 24 h of wall time with 12 workers. Noise: 19% of the filtered lines wrong by structure or first-two-bar reading in draw 2 (agent), more by note-by-note reading; no estimate of the converted-line error.

## What C1 would test
Question: do about 20,000 copista-written lines of real scans (noisy, about 19% or more wrong), added to the 8,000 OLiMPiC lines, lower tuning-dev OMR-NED more than the same number of clean synthetic lines added to the same 8,000?
Arms (SMT LMX, 256k steps, batch 16, as the matched control; the starts are run one first, three for any signal; 6.2 H100-h each, about 56 H100-h for 3 arms x 3 starts):
- arm 1 (control): 8,000 OLiMPiC lines (existing: mean 0.2548, n=3).
- arm 2: 8,000 OLiMPiC + K copista lines (K = the number surviving the leak check, capped at 20,000).
- arm 3: 8,000 OLiMPiC + K lines of rendered-128k restricted to the two-spine layout (74,274 of its 128,571 survivors; MuseScore 35,187, Verovio 39,087), same K.
Signal rule as in round A: SMT mean below the comparison by more than 0.03 (two SD of the starts 0.0147).

## What each outcome would change (decided now)
- Arm 2 below arm 3 by more than 0.03: noisy real-scan lines beat clean synthetic lines: scale the teacher route (more pages, a second system that must agree with copista, 20,000 to 60,000 lines), and the hackathon recipe takes real-scan lines.
- Arm 2 within 0.015 of arm 3: the noise cancels the domain gain: only an agreement filter (copista and the 7B, or homr) is worth a further step; otherwise drop the teacher route.
- Arm 2 worse than arm 3 by more than 0.015: the noise hurts: close the teacher route.
- Arm 3 below arm 1 by more than 0.03: the unused rendered-128k lines help by themselves (a data result independent of the teacher), and that is the cheaper mixture to scale.
- Arm 3 within 0.015 of arm 1: more clean lines of this kind do not help at this size; the limit is elsewhere (resolution, the real-scan domain).
S2 (height 384) and S4 (7B at 512) may change what data is worth: if resolution is the limit, arms should be rerun at the winning height before any claim.

## Open items before filing
Conversion of copista's MusicXML to LMX not yet tested on the C0 crops (the worker built MusicXML only); part-to-staff mapping for the 2-part crops; the NOTICE and credit text for the model card; cold read of the converted lines; IA open-tier list file; T175 result; whether the arms use the early-stopped or the full 256k recipe after S3.
