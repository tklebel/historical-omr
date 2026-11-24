# C0 second draw: copista-28m as a teacher with the page-type filter F2 (T187)

Preregistration: docs/reviews/copista_teacher_prereg_draw2_1124.md (commit 71144ac9, written before the draw). First draw: docs/reviews/copista_teacher_measure_1124.md (VERDICT: STOP). Material: data/c0b-copista/ (pages.json sha256 493d07ca5d86d57bdb6a4d2ce68c5eeecbe46e1ba6aab55930a6a881e8565e81; private map in work/map.tsv, readers never saw it). Script ops/c0b_copista.py (worker, commit a517278d). CPU only, no GPU, nothing uploaded.

VERDICT: PASS (filed #41 rule met on the filtered set; C1 not started)
COUNTS: pages 300 lines 1170 kept 131 wrong_agent 19 of 100 wrong_author 5 of 20

## Draw and filters
- random.Random(2), one shuffle per library. Overlap check: 0 drawn pages in the T163 list, 0 in the 600 pages of the first draw (all 600 drawn pages distinct).
- Stopped at 300 pages (100+100, then 50+50): batch 0 gave 90 crops passing T177 and F2, batch 1 brought it to 131. One page failed in the detector.
- System crops found 1,170; after T177 147 (12.6%); after F2 131 (F2 dropped 16 of the 147, 10.9%). Pages with at least one crop: 53 after T177, 45 after F2, so 255 of 300 pages (85%) give nothing usable. Per 100 pages about 44 F2-passing crops. The library mix of the first 100 F2 crops: 60 internet_archive, 40 bsb_mdz. copista median 29.5 s per crop (machine load about 1,100; the first draw had 7.35 s at load 80), all returned MusicXML.

## Reads (blind: one shuffled order, summary without note or bar counts, no filter status; two sonnet readers, numbers 001-074 and 075-147)
- Agent, first 100 F2-passing crops (the primary set): wrong 19, plausible 77, cannot judge 4.
- Author, 20 crops drawn Random(3) from those 100; verdicts written to read/author20.tsv before I opened the agents' files: wrong 5, plausible 15.
- Rule (filed #41): continue only if wrong <= 30 of 100 by the agent AND <= 6 of 20 by me. Agent 19 passes; author 5 passes. The rule is met.
- Without F2 (the first 100 T177-kept crops in draw order): agent wrong 23, plausible 72, cannot judge 5: also within 30. My 20 were drawn from the F2 set; 19 of them lie in this set, with 5 wrong, so no unbiased author read exists for the unfiltered set.
- Agreement agent and author on my 20: 19 of 20 (the one difference: crop 66, a degraded manuscript that I called wrong and the agent could not judge). The borderline calls are marked: 115 (a stray very high note and rest in bar 1) and 43 (triplet marks on every group that the original does not carry); the agent also called both wrong. If both were reversed my count would be 3. (First draw: crops 47 and 5 stay as read.)
- Of the 16 crops F2 dropped, the agent found 12 wrong, 3 plausible, 1 cannot judge: F2 removed mostly bad crops and 3 plausible ones.

## What the 19 agent-wrong lines are (F2-passing set)
Mostly real reading errors of copista on modern or old printed music, not non-music: bar count wrong or notes invented (22, 46, 76, 93, 108, 113, 115), time or key signature (95, 91, 139), staff count (68, 117, 128), clef (83), rhythm or tuplet marks added (43, 135, 72), and a few merged or stacked systems that passed the line filter (14, 21). On the first draw the 7 wrong of 81 F2-like crops (8.6%) were mostly the text pages with an inset example (78, 79); on this draw the filtered set has 19% wrong. So the first-draw hope that the filter leaves a clean set (8.6%) is not borne out: the fresh draw gives about twice as many wrong lines among the kept ones.

## Limits
One fresh draw; one reader pair; one author with 20 crops; F2 designed on the first draw; the read looks at the first two bars and at structure, so 'plausible' is not 'correct' and the true label error is higher than 19%; the pool was not restricted to the open tier; the leak check on copista's output and conversion to LMX lines were not part of C0; 85% of pages give no usable crop, so any lines from copista would come from about 15% of pages (and only some 0.44 crops per page); copista needed 29.5 s per crop at this machine load.

## What follows
The filed rule allows a next step; nothing was started. Before any C1: the T175 embedding firewall of the pool (running), an amendment to #41 naming copista as the teacher and F2 as the filter, the open-tier restriction of internet_archive (590-item group), the leak check on copista's lines, the cost in CPU time (7 to 30 s per crop), and the Manager's decision. The measured yield (about 0.44 crops per page, 19% wrong among them) suggests a teacher set of tens of thousands of noisy lines at best, compared with 8,219 clean in-domain lines; whether that helps is exactly what the #41 arms would measure.
