# Per-class musicdiff symbol counts for one MusicXML file, same AnnScore and DetailLevel.Default the scorer uses.
# Splits AnnNote.notation_size() into its components (formula copied from musicdiff/annotation.py), AnnExtra by .kind, rest by type;
# asserts the parts add up to AnnScore.notation_size() for every file.
import sys, json, collections
from pathlib import Path
import music21 as m21
from musicdiff import DetailLevel, M21Utils
from musicdiff.annotation import AnnScore

def note_parts(n):
    c = collections.Counter()
    rest = n.pitches == [] or getattr(n, "is_rest", False)
    c["note: pitches (+accidental)"] += sum(M21Utils.pitch_size(p) for p in n.pitches)
    c["note: notehead/duration"] += 1
    c["note: dots"] += n.dots * len(n.pitches)
    c["note: beams/flags"] += len(n.beamings)
    c["note: tuplets"] += len(n.tuplets) + len(n.tuplet_info)
    c["note: articulations"] += len(n.articulations)
    c["note: expressions"] += len(n.expressions)
    if n.graceType: c["note: grace"] += 1 + (n.graceSlash is True)
    c["note: stem/shape/fill/paren/gap/style"] += (n.noteshape != "normal") + (n.noteheadFill is not None) + bool(n.noteheadParenthesis) \
        + (n.stemDirection != "unspecified") + (n.gap_dur != 0) + bool(n.styledict)
    return c

def count(path):
    return count_ann(AnnScore(m21.converter.parse(path, forceSource=True, acceptSyntaxErrors=True), DetailLevel.Default), path)

def count_ann(sc, path=""):
    c = collections.Counter()
    for p in sc.part_list:
        for m in p.bar_list:
            notes = [an for v in m.voices_list for an in v.annot_notes] if m.includes_voicing else m.annot_notes
            for n in notes:
                c.update(note_parts(n))
            for e in m.extras_list:
                c["extra: " + e.kind] += e.notation_size()
            for l in m.lyrics_list:
                c["lyric"] += l.notation_size()
    c["staff groups"] += sum(sg.notation_size() for sg in sc.staff_group_list)
    c["metadata"] += sum(md.notation_size() for md in sc.metadata_items_list)
    assert sum(c.values()) == sc.notation_size(), (path, sum(c.values()), sc.notation_size())
    return c

if __name__ == "__main__":
    print(json.dumps(count(sys.argv[1])))
