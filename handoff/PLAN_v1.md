# Historical OMR — plan v1 (2026-10-09)

Goal: an OMR model that beats every competitor on every usable evaluation set, for messy historical
score scans -> clean machine-readable scores. Training data built WITHOUT human labelling.
Research use under the EU research TDM exception; licences are not a blocker. Access only through
legitimate download routes (no breaking anti-bot walls).

## Data engine (all automatic)
1. Fake scans from real scan material: render clean scores (PDMX ~250k, OpenScore, KernScores, Mutopia,
   Polish Heritage, RISM incipits) with Verovio/LilyPond/MuseScore, randomised layout + fonts; composite on
   real paper cut / notation-erased from real old scans (darker-pixel); real-ink glyphs harvested from old
   engravings; render non-target markings (dynamics, titles) not in the label; Augraphy-style degradation
   auto-tuned by a real-vs-fake classifier.
2. Optional diffusion "make it old" pass on paper/texture only, gated: binarised ink must match rendered
   mask AND a strong OMR model must read it the same as the clean render.
3. Real scans matched to existing transcriptions: OpenScore/MuseScore <-> IMSLP edition, Polish Heritage
   (8,918 kern, 1,137 with IIIF system boxes), Sapp reference editions, chant MEI (DDMAL 3,321 folios),
   GregoBase, Cantus; aligned system by system, kept only if the checker agrees.
4. Self-training on ~20M unlabelled pages. Round 0: panel of open specialist teachers (LEGATO,
   rokot-omr-2b, Transcoda, SMT++); keep pages where >=2 agree (low pairwise OMR-NED) and the re-render
   check passes. Later rounds: our student labels, checker filters, retrain. MAE-style encoder pretraining
   on the pile.
The checker (render prediction with Verovio, compare to scan) is load-bearing for 2-4; must be proven to
reject corrupted transcriptions before use.

## Sources
- Unlabelled scans: IMSLP (~16M pages, mirror program), Internet Archive (~3.8M, ia CLI), HathiTrust
  (negotiated), BSB/MDZ IIIF (~60k items), Gallica (walled), Polona API (43,791), BNE, SLUB/SBB/ONB,
  LoC (20 req/min), Europeana API, US sheet-music collections, RISM as harvest index (75k digitised
  sources). ~20-25M unique pages, ~40 TB at full harvest. (Being extended by regional scouts.)
- Clean symbolic: PDMX, OpenScore, KernScores/Humdrum repos, Mutopia, RISM incipits, GregoBase, Cantus.
- Paired: as in engine layer 3, plus MusiCorpus, OSSQ-OMR, OLiMPiC, CollabScore, Winterreise, BPSD.

## Evaluation
Standardised frozen dev/test suite: IMSLP Piano (32 pages), OpenScore Lieder camera (64), OpenScore
Quartets camera (252), Polish Scores (102-117), Mozarteum (101), OLiMPiC scanned (1,493 systems),
OSSQ-OMR, MusiCorpus (handwritten), Sheet Music Benchmark (685), mensural sets (Capitan, SEILS,
Guatemala, Mottecta). One scorer: efficient-musicdiff OMR-NED at the leaderboard's pinned commit, plus
TEDn. Rerun competitors ourselves: LEGATO, Transcoda, SMT/SMT++, Zeus, oemer, Audiveris, homr, rokot.
Quote-only (no code): LEGATO 2, LA-SMT, clefscan, singkumodel. Report per archive, worst archive as
headline, seed counts.

## Phases
1. Collect: mirror/download all sources to storage via official routes; raw immutable.
2. Standardise: one record per system (pages kept), same schema for all tiers: image, boxes, MusicXML
   target (source of truth) -> derived kern/LMX/ABC; provenance tier; archive, IDs, era, printed/hand,
   notation family, checker score; split by work and archive; test exclusion list (IMSLP IDs, work IDs,
   image hashes) applied at ingest. Sharded parquet/WebDataset.
3. Compare (small/medium, fixed budget per arm on GSC1 4xH200): staged — data recipe; target encoding;
   system vs page; small from-scratch vs fine-tuned VLM (+/- encoder pretraining); each arm at 2-3 data
   sizes, pick by slope; finalists n=3 seeds.
4. Scale the winner (Leonardo/GSC1), self-training rounds, then render-reward RL (GRPO) from SFT, then
   decoding tuning.

## Known traps
Test leakage via the crawl; anti-bot walls; checker grading its own homework; Transcoda-style selection on
test; competitor leaderboard moving (best 0.345 OMR-NED on IMSLP Piano as of 2026-10-01).

## Compute / ops
Artemis (loop host, 4x L40S), GSC1 (8xH200, idealab_cs2 4 GPUs never suspended), Leonardo (150k A100 h),
MUSICA (idle queue only). Lab storage server `data` (500 TB) + NFS. Claude loop on artemis drives it,
reports to manager, emails only at milestones.
