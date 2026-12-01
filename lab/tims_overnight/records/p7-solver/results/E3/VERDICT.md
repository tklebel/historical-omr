# E3 verdict (prereg PREREG/20261201T0320Z-e3-smb-replication.md; ledgered 03:16:12Z)

**Valid (both hypotheses).** Nothing was chosen on SMB dev2: E1 and E2 ran with their frozen tuning settings (current code
reproduces the frozen E1 outputs byte for byte; only environment variables point to the SMB manifest and dirs).

H1. Under recipe "homr e12 greedy decode + E1 per-bar solver", at budget "CPU only", homr e12 + E1 scored **0.19476** on SMB
dev2 (909 systems, n=1) vs matched baseline homr e12 **0.21068** (n=1, decoded here with the e12 package; no stored SMB
score exists): difference **-0.01592**, song-bootstrap 95% interval **[-0.02005, -0.01208]**, margin 0.005. Lines without
tuplets -0.01181 [-0.01661, -0.00760]. Per-bar precision 0.730 (281 improved / 104 worse; 107 bars became correct).

H2. Under recipe "round C beam 8 + #53 samebars rerank + E2 (voice-block reset + homr-informed per-bar solver)", round C
scored **0.13343 / 0.13787 / 0.14633** (n=3) vs matched baseline **0.15163 / 0.15746 / 0.16314** (n=3, stored picks,
rescored exactly): mean difference **-0.01820**, interval of the 3-start mean **[-0.02355, -0.01282]**, all starts negative,
margin 0.005. Lines without tuplets -0.01378 [-0.01889, -0.00879]. Per-bar precision 0.87 / 0.92 / 0.88.
Decomposition: voice-block reset alone -0.01001 [-0.01404, -0.00650] (precision 0.96-0.99); the solver adds -0.0082 on SMB.

Cost: CPU only (homr e12 SMB decode ~4 min on 64 cores; solver + scoring ~1 min per run).

This does not show: confirm/sealed tiers (untouched); n>1 for homr (deterministic decode); SMB-specific tuning (none done,
so the SMB gains are a fair replication of settings chosen on OLiMPiC tuning half A).
