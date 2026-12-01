# PREREG amendment to PREREG/20261201T0557Z-hero-rs-and-consensus.md, part (A) (written before any (A) compute)

The padded beam-8 n-best of hero1 (ceil_h157pad/out) was removed by its owner at 05:34Z, before (A) started; only the #53 picks are
kept here (work/inputs_hero). So (A)'s target bars are ALL bars of the padded #53 pick that are invalid under the reset's semantics
(the condition "no beam-8 hypothesis valid there" cannot be checked). On round C, 95% of such invalid bars were targets anyway
(1,996 of 2,094 tuning). Everything else in (A) is unchanged.
