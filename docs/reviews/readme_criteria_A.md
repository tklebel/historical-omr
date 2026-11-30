# Criteria for judging the new README (version A)

Each criterion is a yes/no question. A README passes when every item is yes, except where marked "(should)".
Check it with the file in front of you; for the newcomer and cold-reader items, use a reader who has not seen the project.

## Content

1. Does it say what optical music recognition (OMR) is in two sentences or fewer, with input (a picture of sheet music) and output (a score file)?
2. Does it say what this project does and why (old, damaged scans; training pictures made by rendering digital scores and damaging them; no new human labels)?
3. Does it describe the architecture we use when we build our own model (image encoder, text decoder, what goes in, what comes out, size in parameters, trained from scratch or fine-tuned), in one short paragraph or one diagram, with a link to a deeper file?
4. Does it say how we get to the goal (the steps from data to a model that beats the bar), as a short numbered list?
5. Does it give the bar to beat for each dataset: exact test set (name, part, number of items), metric (with "lower is better" stated), number, n = number of runs, and who holds it (for example homr 0.7.1)?
6. Does every bar and every result carry an audit mark ("audited" or "not audited") that a reader can see without opening another file?
7. Does it say what is not yet proven (for example: no model of ours has beaten the bar; which numbers rest on one run; which results have a training-data overlap with the test songs)?

## Order

8. Are the sections in this order: the task, what we are doing, how we get there, current results, what data we have, then links to deeper topics?
9. Does the first screen (about 25 lines) hold the task, the goal and the bar to beat, so a reader who stops there still knows where we stand?

## Newcomer test

10. Can a newcomer find, in the README alone, the copy-paste commands or the one link that starts a new experiment (clone, environment, where the issue template and run recipe are)?
11. Does it say how to pick up an earlier experiment (where the list of experiments is, how to see its issue, its run folder and its score) and how to start a new one, as two separate short paths?
12. Does it say who can run what (for example the need for a lab account or group; what runs without one) before the first command?

## Language

13. Is the language simple English (short sentences, common words), and is every technical term (for example OMR-NED, MusicXML, transformer, LoRA, random start) explained once, at first use?
14. Is it free of unexplained jargon and shorthand (gate, harness, arm, cell, pipeline, ledger, hash) and of ticket numbers that a newcomer cannot look up?

## Numbers

15. Does every number carry its unit or metric, its test set, and n?
16. Is there exactly ONE results table, with the same test set in every row and no more than about 8 rows (essentials only), and every other number linked to a file instead of repeated?
17. Is every number in the README typed by hand from a source file named beside it (no generated blocks, no "GEN" markers), and does a spot check of 3 numbers against that source match exactly?
18. Is any number without a finished audit labelled as such and kept out of the claim sentence (no "we beat", "best", "state of the art" resting on an unaudited or n = 1 number)?

## Visuals

19. Is there one small example image per dataset, each with source name and licence in its caption, and only where the licence allows it (and a line saying which datasets have no image because the licence does not allow it)?
20. Do all images render on GitHub (relative path, file in git, each under about 300 KB), and does the README say what each shows (input picture, and the expected output where possible)?

## Links

21. Do all links work (relative links point to files that exist in git; external links open), and does each deeper topic (data, experiments, recipe, architecture, protocol, limits, decisions) have exactly one link, with a one-line description of what the reader finds there?

## Length

22. Is it short: at most about 150 lines or 1,500 words, readable in 10 minutes, with all depth moved to linked files?
23. Does it avoid status that goes stale in days (running jobs, queue state, hand-over notes), pointing to one live file instead?

## Cold reader questions

A stranger reads only the README and answers these. Pass when 6 of 6 are answered correctly without opening another file (the answer to Q2 may end in "follow the one linked recipe").

- Q1. What is the task, and what goes in and what comes out?
- Q2. How do I run a new experiment, or pick up an earlier one? Give the first three steps.
- Q3. What is the best number so far, on which test set, with which metric and n, and which model or number must we beat?
- Q4. What data exists, which parts are for training, tuning and final testing, and which have images we may show?
- Q5. Where do I look next for the model architecture, the list of earlier experiments, and the rules I must follow?
- Q6. What is not yet proven or not yet audited?
