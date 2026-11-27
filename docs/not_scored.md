**Not scored on this test set, and why:**
- [Legato 1](https://huggingface.co/guangyangmusic/legato) (#18): needs Llama-3.2-11B-Vision, which Meta does not license to users in the EU; skipped.
- [Legato 2](https://huggingface.co/guangyangmusic/legato-2) (#21): weights are gated and its code is not public; #23 is the plan to rebuild it from its paper (not started).
- [SMT++ mozarteum](https://huggingface.co/antoniorv6/smtpp_mozarteum) (#19): gated on Hugging Face; the request form was filed 2026-10-10 and was still pending at the last check we recorded.
- SMT++ fp-grandstaff (#36 names it as a bar): public (PRAIG/smt-fp-grandstaff) and needs no training, but it has not been scored on this set yet (row T9, not started). Hackathon issue #58.
- Audiveris 5.9.0 (#17): scored on the camera OpenScore sets only. Whether it can read single lines of this set has not been tried. Hackathon issue #59.
- [rokot-omr-2b](https://huggingface.co/rokotmidi/rokot-omr-2b) (#26): needs a system detector in front of it (it reads whole systems cut from pages); not run.
- [Transcoda-59M](https://github.com/btrkeks/transcoda) (#4): scored on the Polish scans only.
