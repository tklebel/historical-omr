# DHinfra (CRASH hackathon) request, written 2026-11-23T22:2xZ for the Manager

## 1. Test project description (paste text)
We train small models that read one line of a music score image and write the notes as text (optical music recognition). Model: SMT-style image-to-text transformer, about 100 M parameters, trained from scratch. Data: 32,000 lines (src-mix-32k, 27 MB) built from 19 public sources, plus synthetic OLiMPiC lines; no personal data. First test: the same model at 8,000 lines and 40,000 steps with 4 output formats, 3 random starts each, then the 256,000-step version. Rough size: 12 runs of about 6.4 GPU-hours on one H100-class card, about 75 GPU-hours in total, one card at a time, free capacity only. Results are scored with one frozen script on a held-out set (OLiMPiC scanned tuning-dev, 1,396 images).

## 2. What the run needs from the cluster (to check against their docs after Ruggero signs in)
- GPU: one card with at least 40 GB (we use H100 94 GB on MUSICA; an A100 40/80 GB would also work at a smaller batch; bf16). Multi-GPU not needed.
- Storage: about 50 GB for data and runs (src-mix-32k 27 MB, OLiMPiC images about 10 GB, saved models about 2 GB each, kept on the cluster, never committed).
- Software: Python 3.11 venv built with uv (torch, transformers, pyarrow, our own repo code), or a container if their docs require one. Internet from compute nodes not needed if data is copied in first.
- Data in: rsync from artemis (src-mix-32k, OLiMPiC tuning-dev, 1,396 images). Data out: small score files (json) and logs only; saved models stay there. No Hugging Face upload.
- Jobs: resumable (they save every few thousand steps, restart from the last one), so preemption or free-capacity-only is fine.
- To read in their policy before any run: job length limit, free-capacity rules, logging of use, whether data in may be third-party scores with mixed licences.

## 3. Link to the hackathon licence question (due 2026-11-25)
Of 22 sources in the training data, only 5 have a stated open licence (MIT, CC BY 4.0, BSD 2-Clause; 7,105 of the 32,000 mix lines, per docs/reviews/hackathon_licences_1120.md). 4 are non-commercial (5,715 lines), 2 custom (5,549), 2 not read (764), 9 none stated (12,867). Consequence for the cluster: the shared CRASH group and toy datasets are open to others, so only the 5 open-licence sources should be placed in shared space or linked; the rest stay in our own project area, if their policy allows third-party data at all. Open for Ruggero: whether "no licence stated" sources may be linked (his call, per the 11-18 rule). If the policy bars mixed-licence data, the first test runs on the 5 open sources plus synthetic lines only (about 7,100 real lines).
