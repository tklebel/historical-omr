# Sixth audit, 2026-10-10 ~19:37Z (opus-auditor "audit6", code 2b968c5)

Verdict on 2b968c5: M0 NOT REACHED under the stop rule (5 must-fix findings). Probes: docs/audit_probes_round6/.

## Proof run (data/logs/round5_proofs.log)
caught 411, blind or not applied 3, EXIT 0; suite 464 passed. The 3 are stale sed rows (code renamed in round 5); re-aimed, all RED (fixed in ca7aecc and 1e5f85e).

## Round-5 fixes re-tested, all hold
Complete test-tier claims fixture prints CLAIM, and each of C1, C2, C2b, C9, C10, C10b, C3b, C4, C7, C11, gt_hash mismatch and old harness hash flips it to NO CLAIM; robots BOM (LF and CRLF); B21 (cached 500 MB, true 500 MB, refused); GT cache (16 threads, 4 processes, no leftovers, version change re-parses). Auditor's own 50 breaks: 48 RED, 2 blind (became issues #8, #9).

## Must-fix (stop-rule classes) and what was done
- S1 class 1: round-5 title-conflict rule unlinked true same-work pairs (years, "4 hands", movements, genres). On 21 same-work pairs (arrangement_pairs.jsonl): 8ecaca7 linked 18, 2b968c5 linked 11. Fixed 5ca79b2: only a "No. N" clash blocks. Merged main links 20 of 21 (checked 20:00Z).
- S1b class 1 (the 21st pair, leaked on both commits): translated titles ("The Four Seasons: Spring" vs "Spring (Le quattro stagioni)"). Fix in progress: alias table (worker r6b_titles).
- S2 class 1 (latent): a page could be TEST in one eval set and TUNING in another. Fixed 1e5f85e: load_manifest checks every data/eval/*/manifest.jsonl.
- S3 class 2: urllib.robotparser ignored * and $ and used first match. Fixed 53a6ddd: RFC 9309 matcher. Re-check of the 396 logged 200 fetches against today's robots.txt: 4 were disallowed (bibliotecadigital.carm.es x2, corpus-musicae-ottomanicae.de, github.com/OpenScore/Lieder/tree/main/data), all single discovery page reads, nothing stored.
- S4 class 3 (narrow): release between changed_at read and usage.json write left a stale cache (950 MB granted vs 800 MB line). Fixed 1e5f85e.
- S5 class 4: a reproduced verdict was not tied to the current gt_hash, published number or competitor score. Fixed b94befe.
All merged in 6b7271a; suite 513 passed on main.

## Lower findings -> GitHub issues #5-#16
L1 #5 UTF-16/double-BOM robots; L2 #6 versioned UA token; L3 #7 robots cache per scheme; L4 #8 no test of ops/probe.py; L5 #9 real composer as anonymous; L6 #10 anonymous items no title key; L8 #11 rism_dump reservation cap; L9 #12 zero-size files in repo_fetch; L10 #13 48 h reservation expiry; L11 #14 git commit dates trusted; L12 #15 decide.py hash mix; L13 #16 CLAIM tier. L7 (two pairs leaking on both commits) is S1b above plus the "Symphony No. 9 (arr. for 2 pianos)" pair, fixed by 5ca79b2.
