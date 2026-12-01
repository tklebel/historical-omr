# E18: padded hero beams in the pool (both reset arms; SMB)

Written before any E18 compute, after the lead's ceil_h157pad results appeared (read-only): hero1 mix50 step 32,000, starts
s0/s1/s2, padded per-line beam 8 (LMX-plus target), tuning and SMB; per start samebars 0.2089 / 0.1946 / 0.2204 tuning,
0.1271 / 0.1555 / 0.1363 SMB.

## Pool
Five beams (round C s0-s2, MuSViT s0-s1) + three hero beams (h32_s0, h32_s1, h32_s2; all 8 hypotheses each). Hero hypotheses are
converted with the LMX-plus converter the lead's scoring used (ceil_h53_musvit/code train.lmxplus_target); check: my pinned edits of
every hero hypothesis must equal the stored out/s*_32.beamp.<set>.scored.jsonl rows (ed, np) exactly, else stop. Candidates are
identified by their token string (a hero string equal to an LMX string is one candidate). Forced log-probs under the five LMX
models: tokens unknown to the scoring model (LMX-plus markings) are dropped from the teacher-forced sequence (as P2 did for LMX
judges) instead of being charged -20. Same feature builder and procedure as E17 (anchors: the five LMX samebars picks; no extras).
Matched baseline in the same run: the five-beam pool alone, same builder.

## Arms
noreset and reset (P7 cursor reset on every candidate's MusicXML, LMX and LMX-plus alike).

## Hypothesis (falsifiable)
noreset arm: the 8-system pool beats the matched five-beam pool by more than 0.005 on the tuning salt mean (salts same sign, CI
excludes zero for p1, tuplet-free not worse); SMB (trained on tuning) same direction. Reset arm reported the same way.

## Cost
CPU: ~2 x 55k LMX-plus conversions + labels, pinned distances for ~60-candidate pools; GPU: forced log-probs of ~55k hero strings
x 5 models: MUSICA (idle queue, account p201276, Innsbruck/Linz storage; recorded in gpu_claims.jsonl) since lab cards end 06:00Z.
