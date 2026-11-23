# DHinfra plan after the Test project (ref DH-2026-0048), written 2026-11-24 for the Manager
Console figures are the Manager's relay (not read by me). Nothing submitted or asked on the console by this session.

## 1. Compute need in Compute-Tokens (CT)
Rates: H200 4 CT/GPU-h, RTX-6000 Pro 2, L40S 1.
- Run lengths, from this project's notes: 8,000-line, 40,000-step run = 64-72 min including scoring (notes page; ~1.1 h). The 256,000-step run = about 6.4 H100-h (hackathon_plan_1111.md, a guess, not measured).
- First 8k-line format check (1 run, 40k steps): about 1.1 h = about 4.5 CT on H200, about 2.3 CT on RTX-6000 Pro. The Manager's ~26 CT assumed a 6.4 h run; that is the 256k run, not the 8k check. The starter 2 CT of a Test project (30 min on H200) is too small for even this one, so the check needs a standard project budget.
- F2 (8k lines, 4 more runs of 1.1 h) about 5 H100-h = about 20 CT on H200.
- F3 (256k steps, 9 runs x 6.4 h) about 58 h = about 230 CT on H200, about 115 CT on RTX-6000 Pro.
- Whole plan (F2 + F3, plan says about 65 h; 75 h with room): about 260 CT (65 h) to 300 CT (75 h) on H200; about 130 to 150 CT on RTX-6000 Pro. The Manager's 12 x 6.4 h = 307 CT is the upper bound.
- Does the 96 GB RTX-6000 Pro fit and how fast is it? Unknown. Our runs were on 94 GB H100 cards and the model is small, so memory probably fits, but I have not measured memory use. Speed unknown: if it is more than 2x slower than the H200, the H200 is cheaper in CT per run. The first 8k check should run on both card types (about 7 CT in total) and log steps per second; it also settles the "different cards" question already open on the notes page.
- Ask for: 320 CT (about 80 H200-h), which covers F2 + F3 with margin; if the console allows a smaller first request, 40 CT for the card check first.

## 2. Standard project request text -- NOT TO FILE (decision 2026-11-24: only the Test project DH-2026-0048 stays; unused draft)
Draft: "Project historical-omr: we train small image-to-text models that read one line of a music score image and write the notes as text (optical music recognition, for historical printed scores). Model: SMT-style transformer, about 100 M parameters, trained from scratch (no pretrained weights, no LLM). Data: 8,000 synthetic OLiMPiC lines, then 32,000 lines from 19 public sources; scored on 1,396 OLiMPiC scanned test images with one frozen scoring script. Plan: 4 output formats x 3 random starts, first at 40,000 steps, then 256,000 steps, about 13 runs. Needs: one GPU per job (H200 or RTX-6000 Pro, at least 40 GB), jobs of 1 to 7 hours, resumable, about 260 to 320 Compute-Tokens, 100 GiB project storage, expected 2 members, project length 6 weeks. Data licences: the 32,000-line set mixes sources; 5 have an open licence (MIT, CC BY, BSD), 4 non-commercial, 2 custom terms, 2 unread, 9 none stated (docs/reviews/hackathon_licences_1120.md). No personal data. We will not publish this data or redistribute it; only scores and code leave the cluster. We ask the admins to say whether the non-commercial and no-licence sources may be processed here (service policy s7/s8). We will credit Digital Humanities Infrastructure Austria (DHinfra.at) and cite Atzenhofer-Baumgartner et al. 2026."
Storage use (my sizes, du on artemis): OLiMPiC synthetic 2.1 GB (norm 41 MB, LMX 77 MB), 8,000-line training set 25 MB, src-mix-32k 27 MB, saved models about 2 GB each (an estimate) x 13 = about 26 GB, tuning-dev manifest 1 MB. The tuning-dev scan images (about 10 GB, the Manager's figure; I have not measured them) are the part that does not fit 10 GiB with the rest. Total about 45 GiB, so 100 GiB is enough.

## 3. Copies on artemis
Everything made on the cluster (scores, logs, saved models, configs) is rsynced back to artemis NFS after each run before the next starts. Project storage is purged after archive (/policy/technical 6, 10); nothing exists only there. The cluster copy is never the only copy.

## 4. Credit and citation (/policy/service 14)
Every output that DHinfra compute substantially supported carries the string "Digital Humanities Infrastructure Austria (DHinfra.at)" and cites Atzenhofer-Baumgartner, Fleischhacker, Resch, Waldhofer, Otto 2026, ASHPC26 Booklet, doi 10.25365/phaidra.765. Goes into PAPER.md, the paper acknowledgements and each result file that names a run made there. Not yet written into PAPER.md (needs a run to exist).

## Not done, needs a person
Submit or change anything on the console (Ruggero or the laptop session); "Request access" for SSH; reading the docs pages (ssh-access, faq, using-the-api, efficiency, projects); copying data in (only after SSH access and an approved budget).
