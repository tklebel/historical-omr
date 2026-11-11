# Hackathon 2026-11-30: plan back from 11-29 (written by hand 2026-11-11 for the Manager; dates are the ledger rows' etas; "guess" marks a number nobody measured)

Source of the ask: Ruggero 2026-11-10 23:17Z ("be maximalist we should get in a good state for the hackathon on the 30th"). I do not know what the hackathon asks us to show. My assumption, to be confirmed: a model reading real historical scans, one table with a number, and a short live demo on a few pages.

## What it can show (honest)
- Cannot claim: a model that beats every reproduced baseline (M5 is 2027-01-15) or any sealed-test number (M6 2027-01-22; the sealed set is opened once).
- Can show by 11-29: (1) OMR-NED on OLiMPiC scanned tuning-dev (1,396 lines, lower is better) with the bars in one table: Zeus 0.2494, Qwen2.5-VL-7B LoRA 0.2436 (n=3), SMT-40k 0.3396 (n=5), SMT-256k 0.2548 (n=3); (2) the first data-scaling points: the same SMT recipe on 8,000 / 32,000 / 128,000 rendered lines (128k set is built: 128,571 usable lines, leak-checked and audited); (3) the first real-scan lines result if step 1 yields lines; (4) the demo: the best checkpoint of (1)-(3) run on pages from our scan pool, shown with its failures. All on tuning-dev; the numbers carry seeds and the Part G rule decides "win".

## Plan back from 11-29 (ledger rows)
- 11-12 T2 tuning table to cold audit; T5 SOTA acquisition list as grid cells (swarm section below).
- 11-14 T65 input audit of the rendered lines (20 per renderer; needed before any step-2 run); T47 matcher; T76 IMSLP counting round; T77 Part G exit codes.
- 11-15 T48 real lines with LMX labels (whatever resolves).
- 11-16 T26 stage-2 format study decided (stays).
- 11-17 T42 SMB ingest; T73 JAZZMUS approval check.
- 11-19 T49 step 1e: SMT LMX 256k on 8,000 rendered + real lines, 3 seeds (about 19 H100-h, 3 x 6.4).
- 11-20 T33 M3 calibration (stays); T74 dev2 (or narrower goal written, with reason); T66 no-dedup set.
- 11-24 T75 refined leak step; 11-27 T51 step 2b: 32k / 128k, 3 seeds each (about 58 H100-h, plus up to 35% for T67 controls).
- 11-29 freeze: table, plots, demo; nothing new starts.
- T56 MuSViT (due 12-01, after the hackathon): weights are downloaded and access is granted; I propose a 1,000-step timing right after T65 (11-14) and, if the timing is under about 10 H100-h per run (guess from the plan), the 3 seeds before 11-27. Needs the T65 audit and a preregistration issue first.

## What the compute buys by then
Cap about 520 H100-h (ruling 2026-11-10). Spent about 145 on stage 2 (T16 text; the plan T16 is not yet written). Step 1e about 19 + step 2b about 58-78 + MuSViT about 30 (guess) = about 110-130. The cap is not the limit before 11-30; what limits us is the queue wait, a preregistration issue per run, the input audit and the cold audits. Reserve of about 250 H100-h goes to T52/T57 (handwriting) and a second seed set for whatever wins.

## Risks
1. Step 2 may not win: our PDMX piano result (0.8234 at 8,000 lines, n=3) shows more rendered lines can fail to help. The plan then says rendering stops and compute goes to steps 1, 3 and 5; the hackathon table would say so.
2. Real scanned lines may be few: IMSLP counting resolved 4 of 419 files (lenient reading 10 files / 34 scores, strict 3 files / 14 scores less); 71 askable files / 299 scores still to ask; 772 scores were never asked, which is not a no.
3. JAZZMUS approval is a person's (PRAIG); MusiCorpus and OSSQ-OMR not yet downloaded or licence-read.
4. dev2 may not exist by 11-20 (needs a real multi-staff scanned source with a leak-checked transcription).
5. MuSViT pretraining pages (9.7M IMSLP) may overlap our tuning-dev and test sets: unknown, written in LIMITATIONS; a final model with and without it.
6. Audit throughput: the last cold read took about 10 h to reach the Manager; every number that ships needs one.
7. Storage: /data/nfs is at 82% (not our line); our budget 33.5% of 1 TB; Linz /data 864.5G of 1000G (floor 920).
8. The chain over-excludes about 4,300 lines (L-2026-11-11-a) and transposed copies pass v1c alone 2.4% of the time: the leak side is conservative on lines, not complete on transpositions.

## Swarm work (Ruggero 2026-11-11: engines about 3-5% busy; there is swarmable work)
Stop 1 (no new symbolic-source searches) stays: sources already found finish the funnel; searching resumes only if the step-2 curve still falls at 512,000 lines. Inside it the swarm may still do everything below. I read searching for real scanned sources with a transcription (dev2, step 1) as outside stop 1 (it is not a symbolic-source search); please confirm.
A. Swarmable now, each cell with a deterministic check:
 1. IMSLP library counting of the 71 askable files (check: fetch log row, robots reading per host, resolved yes/no with the library record URL).
 2. Licence read per source: MusiCorpus, OSSQ-OMR, the 17 registry rows (check: a quoted licence sentence from a fetched 200 page, or "none stated").
 3. Transcription-to-scan pairing: per candidate pair, systems per page and bars per system equal the transcription (the T47 matcher; check: counts match).
 4. Leak-chain probe per candidate source: run the chain against the 3,620 eval answers (check: counts per step, the chain's own output).
 5. Funnel completion for already-found rows (the 70 deferred, 4 found rows to acquire, T6/T7/T8 re-judges): download, convert, round-trip (check: files, counts, sha256).
 6. Transposed and reversed variants of every eval answer through v1c and the refined step (T75) (check: matched counts per variant).
B. Research avenues nobody is doing, with the question each answers:
 1. Where do the 0.25 OMR-NED errors come from? Classify every error of the best model on the 1,396 lines by musicdiff class (tuplets 0.40-0.47 ratio found): which class would a data change fix?
 2. Does edition mismatch break pairing? For works with two editions, how often do bar counts agree: what share of IMSLP pairs is usable, strict vs lenient reading.
 3. Is OLiMPiC's own ground truth noisy? Re-read 200 lines against their images (T27 does 20 stitched pages): how much of the score floor is label noise?
 4. Does a scan-aging effect matter more than repertoire? A rendered-vs-aged render of the same 8,000 lines isolates it.
 5. Can a checker catch wrong pseudo-labels on the 240,378 unlabelled scans (step 5)? Measure on pages with known labels first.
C. Blocks: JAZZMUS approval; a fresh A07 stamp and pick-lane before each GPU submit; a preregistration issue per arm and the T65 audit before step 2; robots on IMSLP library hosts; cold-audit turnaround; swarm cells need a deterministic check and a request cap (briefs must write a stub file first); I have not yet put any cells in the grids (T5 open).
