# README cold-read pick-up check, 2026-12-01

Question put to two readers that had not seen the project (one sonnet, one haiku, each allowed to read only README.md): "what is the model, what does it score, on what, with which caveats?" Both read the first version (commit d155bbdb). Their answers are kept here, trimmed to the substance; the fixes made after them follow.

## Reader 1 (sonnet)

Model: image-to-text network for OMR; reads one system of piano music, writes LMX-plus, converted to MusicXML; MuSViT ViT-B/16 encoder, 8-layer decoder; the pick is hero1.mix50 step 96,000, three random starts. Score: OMR-NED (lower is better), frozen scorer, on 1,396 OLiMPiC scanned tuning lines, plus SMB dev2 (909) and drawn twins (1,392); greedy 0.157, 0.139, 0.162; beam 8 + rerank mean 0.1316; homr 0.7.1 0.2016. Caveats it named: mix and step chosen on the same lines, converter outside the scorer hash, rerank one run tuned on these lines, encoder pretrained on IMSLP, homr probably saw the test songs, SMB not called clean, systems only (no pages). It got everything right.
Confusing: (1) "50%-mix" used before it is defined; (2) "the target" in section 2 has no value until section 5; (3) "bar" meant both homr's score and the bar sum of the rerank; (4) which numbers are the headline, greedy or rerank; (5) three different drawn-line counts; (6) rerank gain range 0.019 to 0.023 looked wrong against the beam column (it is against greedy); (7) planned runs 0.2131 on OLiMPiC but 0.115 on SMB, explained only as "likely".

## Reader 2 (haiku)

Model, score, set and caveats as above, also all correct, including "confirm part not opened". It added: trained on 50% OLiMPiC synthetic and 50% own drawn lines.
Confusing: (1) target value only in section 5; (2) greedy or rerank as headline; (3) "hero", "mix50", "start", "round C" never defined; (4) why step 96k and not a later one; (5) drawn-line count differs by line; (6) sources are lab paths outsiders cannot open; (7) rerank command "not on main", author not named; (8) "hero integration branch" not named.

## Fixes made (commit after this file)

- Added a short word list at the top of section 2 (hero 1, start, 50%-mix, planned runs with their target 0.1816, round C) and a sentence saying the headline numbers are greedy and the talk adds beam and rerank.
- Replaced "bar" by "score to compare with" or "comparison".
- Added the reason for step 96,000 in section 3 and the per-start rerank gains against greedy in section 4.
- Stated which line counts belong to which run (16,438 for the 50% mix; 136,749 for the planned runs).
- Marked the sources as lab paths and said who to ask for the rerank command.
- Not fixed: the unreconciled drawn-line count 156,290 / 128,571 (a known open item, LIMITATIONS.md L-2026-11-11-a, stated in section 6); the planned runs' gap between OLiMPiC and SMB stays "likely, not proven" because that is what the evidence supports.
