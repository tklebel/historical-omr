Valid. Under recipe 'reward B f12 (Verovio render, deskewed staff frame, DTW, ink F1 tol 2 px)', at budget 'stored s0 beam-8 n-best, CPU only', reward B scored a within-line Spearman with line NED of -0.289 (95% CI [-0.341, -0.238], 718 lines of the held-out half) and an across-line Spearman of -0.442; reranking the 8 hypotheses by B alone changed pooled NED by -0.0104 [-0.0184, -0.0011] vs the beam top-1 (gate margin +0.005). Gate PASSED.

Checks: variant and constants chosen on the design half only (FINDINGS 02:35Z); held-out half scored once with the frozen code after a memory/crash fix that did not change the score definition; hacking probes (first bar only, notes to rests, pitches up a third) score below the real output on 0.978, 0.999, 0.975 of lines.

Cost: about 25k Verovio renders, a few CPU-minutes per half with 64 workers.

This does not show: that B improves a reranker beyond log-prob + bar validity (on the beam it adds little: see combo tables, chosen on tuning), that B is safe as an RL reward under strong optimisation pressure (the probes are hand-made), or anything about SMB. Labelled 'chosen on tuning'.

Reset arm (added 2026-12-01 after the lead's rule; not part of the gate): with P7's voice-block reset on every hypothesis, within-line Spearman -0.255 [-0.303, -0.210], across-line -0.421, rerank by B -0.0044 [-0.0119, +0.0034] vs top-1.
