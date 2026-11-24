# C0: copista-28m as a teacher on fresh pool pages (T187)

Preregistration: docs/reviews/copista_teacher_prereg_1124.md (commit b4cdb523, written before the draw). Rule: the filed #41 rule. Material: data/c0-copista/ (work/pages.json sha256 3fcb79382b800990ae71c4a7789503609a5f025ebf846fdb1cdff2c4ce239b32, sample/, read/). Script ops/c0_copista.py (worker, commit 72ee9478). CPU only, no GPU, nothing uploaded.

VERDICT: STOP
COUNTS: pages 200 lines 818 kept 101 wrong_agent 26 of 100 wrong_author 8 of 20

## Counts at each step
- Pages drawn 200 (100 bsb_mdz + 100 internet_archive, Random(1), T163 pages excluded); 3 failed (unreadable image or detector error). Batch 1 was enough, no extra batches.
- System crops found 818; kept by the T177 filter (exactly 2 staves, width/height 2.5-6.5): 101 (12.3%). The first 100 kept in draw order were read: 30 bsb_mdz, 70 internet_archive (the draw order puts bsb first; the library mix is not even).
- copista-28m unmodified on CPU: 100 of 100 crops returned a MusicXML (return code 0); median 7.35 s per crop (5.6 to 14.0; 12 workers x 4 threads, machine load about 80).
- The leak check on copista's output was not part of C0 (prereg).

## Reads
- Agent (two sonnet readers, 50 crops each, same instructions, each looked at every image and its rendering): wrong 26, plausible 72, cannot judge 2 (048, 049), of 100.
- Author (20 crops, the Random(2) draw 8 12 11 47 22 95 86 40 33 78 28 5 75 88 21 56 82 51 93 66; verdicts written to read/author20.tsv before I opened the agents' files): wrong 8, plausible 12 of 20.
- Rule: continue only if wrong <= 30 of 100 (agent) AND <= 6 of 20 (author). Agent 26 passes. Author 8 does not. Both are needed: STOP.
- Agreement on the 20: 18 of 20. The two differences are my borderline calls (crop 47: invented triplet marks and the key change to 1 sharp at the end missing; crop 5: triplets that are not in the original), which the agent called plausible. On the agent's verdicts my 20 would have 6 wrong, exactly at the limit. So the verdict depends on those two judgement calls; under the rule as filed it is STOP, and I do not move the call to reach a pass.
- I looked at two of the weaker 'plausible' calls of the second reader (090, 091): both match in the first bars; 091 has an odd slur and rhythm in bar 4, which my rule (first two bars) does not count.

## What the 26 agent-wrong lines are
- 19: not modern printed music or no music: mensural/chant manuscripts (empty or one-bar output), blank staves, a book cover, a photo target, one manuscript page with three systems.
- 2: text pages with an inset example (single-staff output for a two-staff example).
- 5: real reading errors on modern music: staff count (003, 098), time signature (039), lower clef bass read as treble (056, 057 is a sliver).
So 19 of 26 are crops the line filter should not have let through, and have nothing to do with copista's reading. On the 81 crops that are modern printed music the agent found 7 wrong (8.6%). This is a count made after reading, not a rule: a page-type filter added now would be a new filter tuned on these 100 lines. It needs its own fresh draw before it counts as evidence.

## Limits
One draw of 200 pages; one agent pair; one author; 'plausible' is not 'correct' (a look at the first two bars, not note by note); the 101 kept crops are 12% of crops and mostly clean printed piano or hymn systems; copista on lines carries 'part' counts that were not checked; library mix 30/70; the pool was not restricted to the open tier (C1 would restrict it). The filters were tuned on the T163 lines, and this is the first draw they have not seen.

## What follows
C0 stops the teacher route under the filed rule. Not done and not started: C1. A possible next step for the Manager to decide: amend the line filter with a page-type check (chant, mensural, blank, cover, text page) and read a fresh draw with the same rule; it costs no GPU. Round A is unchanged.
