# E11b: which extra system carries the E11 gain? (ablation, secondary)

Written after E11's primary result (7-system pool reranker, tuning salt mean ~0.093 vs medoid7 0.1298; picks hero1's output on
~440 lines). hero1 writes LMX-plus, so its MusicXML can carry markings (dynamics, text) that the LMX systems cannot write
(markings cost ~0.018-0.020 NED per the ceilings report); part of the gain may be this format advantage.
Arms (same E4a procedure, salts p1/p1b/p1c, tuning only): 6-system pool = five beams + hero1; 6-system pool = five beams + homr e12.
Baselines: each pool's own medoid (#156 rule over its anchors) and the 5-system E4a (0.1133).
Reported as an explanation only; no new claim beyond E11 rests on it. Also reported: NED of all pools on the markings-free part is
not computable here; instead the share of hero1 picks per arm.
Cost: CPU minutes.
