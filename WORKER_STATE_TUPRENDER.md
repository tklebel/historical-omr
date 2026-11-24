# TUPRENDER (T199) worker state
Done: counts (raw 2542/14390, usable 1260/8219, 8000-set 1231, rendered-128k 17077/156290); Verovio hides via MusicXML attrs; MuseScore hides only via .mscx <Tuplet> numberType=2 bracketType=2.
ops/build_tuplet_hidden.py written; 200-line test in data/datasets/olimpic-tuplet-hidden-lmx-test200 (rerun after pageWidth=80 fix for 1-system lines).
Next: view montages tmp/tuprender/mont*.png, leak-check not run unless build is under 1 CPU-hour (measured ~0.75 s CPU/line -> over), write docs/reviews/tuplet_hidden_build_1124.md, SendMessage manager.
