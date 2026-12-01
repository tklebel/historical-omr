# README criteria (reader C: ML student, 2-day hackathon, README only)

Each item is checkable with yes/no after one read of about 10 minutes.

## Structure and length
1. The README fits in about 2 screens before the first link-out (roughly 80 lines, 600-900 words). Longer detail lives on linked pages.
2. The sections come in this order: the task, what the team is doing, how the team gets there, current results, what data exists. A reader can find each by its heading.
3. There is exactly ONE results table in the README. Other numbers sit in linked pages.
4. Every deeper topic has a link with a label that says what is behind it (not "here" or "docs"). Each link resolves to a file that exists.
5. The first paragraph says, in plain words and without a term I must look up, what goes in (a picture of sheet music) and what comes out (the score as text). It names the output format.

## Language
6. No unexplained jargon. Every technical term (CER, SER, token, beam, checkpoint, OMR format names) is explained in the same sentence or on first use. Test: mark every word I had to search; the target is 0 to 2.
7. Sentences are short (most under 20 words), active voice, one idea each. No internal ticket numbers, run ids, arm or cell names, or lab slang.
8. Metrics are defined once, in a sentence: what is counted, lower or higher is better, and what a bad value means (for example "0.17 means 17 symbols in 100 are wrong").

## Model and method
9. The model architecture is described in one short paragraph or one small diagram: input size, image encoder, text decoder, output vocabulary, parameter count. I could redraw it on paper.
10. "How they get there" names the actual steps (data used for training, training stages, decoding, evaluation) in order, with a link for each. It says what is already done and what is still open.

## Results and the number to beat
11. Each dataset has a row with: test set name, metric, our number, the number of runs behind our number, and the date or version.
12. For each dataset the best published result is listed with: test set, metric, number, number of runs (or "not stated"), who holds it (authors, year, link). If the published setting differs from ours (different split, different metric), the README says so in one line.
13. Our number and the published number are comparable at a glance: same metric, same direction, same units. If not comparable, the table says "not comparable" and why.
14. No score appears without its run count. No claim of "state of the art" or "better" without the matching row next to it.

## Data and pictures
15. The data section lists each dataset once: name, what it contains (pages or staves, years, notation type), size as a count with unit, license or access status, and where it is on disk or on a hub.
16. Each dataset has one small example picture (cropped, under about 300 px high, with alt text) and, under it, the expected text output for that picture or a line of it. Images load on GitHub.

## Questions I must answer after one read (answers must be in the README itself, no click needed)
17. Q1: What is the task, and what exactly does the model read and write?
18. Q2: What is the team trying to achieve in these 2 days or this project, and what is the current best number versus the target?
19. Q3: Which datasets exist, how big is each, and can I use them (access, license)?
20. Q4: What is the model architecture, and what is its size?
21. Q5: For each dataset, what is the best published result (metric, number, runs, holder) that we must beat?
22. Q6: What can I run or do first, and where do I start (one command or one link, plus the open problem I could take)?

## What makes it feel like AI filler (any hit counts against it)
23. Stock phrases: "state-of-the-art", "comprehensive", "robust", "leverage", "seamless", "cutting-edge", "it's worth noting", "this project aims to", "dive in".
24. Vague claims with no number ("significantly improves", "strong results") or numbers with no unit, test set or run count.
25. Triads and parallel lists of three abstract nouns; "not X but Y" turns; aphorism endings; bold used as decoration; emoji headers; a badge wall.
26. Sections that restate the heading ("Overview: this section gives an overview"), a table of contents longer than the content, or a roadmap of future work with no owner or date.
27. Text that describes the repo layout file by file instead of telling me what to do or know. Claims I cannot trace to a linked file.
28. Hedging everywhere or confidence everywhere. A good README states one open problem and one known weakness plainly.

Scoring: items 1-16 are pass/fail (16 points); items 17-22 are 1 point each only if I can answer from the README alone (6 points); items 23-28 subtract 1 point each when present. Under 18 of 22 means the README does not yet work for a hackathon newcomer.
