# Error-atlas cases where the reference transcription, not the model, is off (2026-12-01)

Two screenshots from the error atlas (#143, Mathias) sent by Ruggero for the pitch. In both, the panel "true score" marks in colour the notes a model "got wrong"; the scan shows that the model's reading follows the page and the reference transcription departs from it.

- atlas_example_1.png: OLiMPiC scanned line (plate 7952, "vi-brate on my"): the scan shows repeated chords in groups under slurs with staccato dots; our model (averaged weights + rerank + voice reset) writes them as on the page; the reference encodes the passage differently (every note of the reference is marked as a mismatch), homr writes triplets and rests.
- atlas_example_2.png: a 2/4 bar: the reference carries ornament/grace figures (yellow) that are not printed in the scan; our model and homr both write the chord and the two eighths that are on the page.

Claim for the slide, in plain words: in the error analysis we found lines where our model's reading is closer to the printed page than the benchmark's reference transcription made by people; part of our measured "error" is disagreement with an imperfect reference, so the model can be trusted at least as much as the previous ground truth on such lines. Number of such lines not counted yet (Mathias's atlas has the per-line listing).
