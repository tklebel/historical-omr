"""LMX-multi: LMX-plus (train/lmxplus_target.py) extended to one system of P parts, with sung text. Feasibility study, 2026-11-30 (docs/reviews/multipart_feasibility_1130.md).

Tokens added to LMX-plus (nothing is renamed; a one-part system without lyrics is byte-identical to LMX-plus):
  part            first token of every part when the system has 2+ parts (no token for a one-part system, so every piano line is unchanged).
                  The part is the MusicXML <part>: one voice, one piano (2 staves), one organ (3 staves). Staff tokens stay staff:1..3 INSIDE the part.
                  A part is written whole (all its measures), then the next part: part m1 m2 m3 part m1 m2 m3.
  lyric:<syl>     one token right after the note it belongs to, syl = single begin middle end (the <syllabic> of the lyric). One token per verse,
                  verse order = order of the tokens after the note. The text of the syllable is NOT in the token stream: it goes to a separate list
                  (one string per lyric token, in token order), written into the <lyric><text> on the way back.
Not carried: <extend/> (melisma line), lyric number/name, <elision> kept as the undertie character inside the text, instrument names, part groups and brackets.

Needs the lmx venv (data/tools/lmxenv, env LMX_PYTHON); called by subprocess from the training venvs, as lmxplus_target.

  python train/lmxmulti_target.py roundtrip MANIFEST.jsonl OUT_DIR [N] [--no-lyrics] [--first-part-only] [--generic-names]
        true MusicXML (manifest "gt") -> LMX-multi -> MusicXML into OUT_DIR/<page_id>.musicxml; then
        .venv/bin/python ops/score_manifest.py MANIFEST.jsonl OUT_DIR
"""
import collections
import io
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LMX_PYTHON = os.environ.get("LMX_PYTHON", str(ROOT / "data/tools/lmxenv/bin/python"))
LYRIC_TOKENS = [f"lyric:{s}" for s in ("single", "begin", "middle", "end")]
LYRIC_SET = set(LYRIC_TOKENS)
EXTRA_TOKENS = ["part"] + LYRIC_TOKENS
ELISION = "‿"
WORKERS = 8


def _multi_classes():
    """Built in a function: runs inside the lmx venv only (python 3.13, package lmx)."""
    import xml.etree.ElementTree as ET
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from lmxplus_target import _plus_classes, DIRECTION_SET
    from lmx.symbolic.part_to_score import part_to_score  # noqa: F401  (import check)
    from lmx.linearization.vocabulary import NOTE_ROOT_TOKENS
    LinearizerPlus, DelinearizerPlus = _plus_classes()
    note_roots = set(NOTE_ROOT_TOKENS)

    class LinearizerMulti(LinearizerPlus):
        def __init__(self, *a, with_lyrics=True, **k):
            super().__init__(*a, **k)
            self.lyrics = []
            self.part_names = []  # side field, NOT in the token stream: the name is on the page only for the first system
            self.with_lyrics = with_lyrics

        def process_note(self, note, measure):
            super().process_note(note, measure)
            if not self.with_lyrics:
                return
            for lyric in note.findall("lyric"):
                texts = [t.text or "" for t in lyric.findall("text")]
                if not any(texts):
                    continue  # extend-only or empty lyric
                syl = lyric.findtext("syllabic") or "single"
                self.output_tokens.append(f"lyric:{syl}")
                self.lyrics.append(ELISION.join(texts))

        def process_score(self, root, first_part_only=False):
            names = {sp.get("id"): sp.findtext("part-name") or "" for sp in root.iter("score-part")}
            parts = root.findall("part")
            self.part_names = [names.get(p.get("id"), "") for p in parts]
            if first_part_only:
                parts = parts[:1]
            for part in parts:
                if len(parts) > 1:
                    self.output_tokens.append("part")
                self.process_part(part)

    class DelinearizerMulti:
        """Splits at 'part', pulls the lyric tokens out, runs DelinearizerPlus per part, puts the lyrics back on the notes."""

        def __init__(self, errout=None):
            self.errout = errout or io.StringIO()
            self.score_root = None


        @staticmethod
        def _time_tokens(plain):
            for k, t in enumerate(plain):
                if t == "time" and k + 2 < len(plain):
                    return plain[k:k + 3]
            return None

        @staticmethod
        def _first_measure_quarters(part):
            m = part.find("measure")
            div = int(m.findtext("attributes/divisions") or part.findtext("measure/attributes/divisions") or 1)
            per_voice = collections.Counter()
            for n in m.findall("note"):
                if n.find("chord") is None and n.find("grace") is None:
                    per_voice[(n.findtext("voice"), n.findtext("staff"))] += int(n.findtext("duration") or 0)
            q = max(per_voice.values(), default=0) / div
            return int(q) if q == int(q) and q > 0 else None

        def process(self, text, lyrics=(), part_names=()):
            terminals = text.split()
            segments, cur = [], []
            for t in terminals:
                if t == "part":
                    if cur:
                        segments.append(cur)
                    cur = []
                else:
                    cur.append(t)
            segments.append(cur)
            lyrics, prepared = list(lyrics), []
            for seg in segments:
                plain, targets, n_notes, fb = [], [], 0, False
                for t in seg:
                    if t in LYRIC_SET:
                        targets.append((n_notes - 1, t.split(":")[1], lyrics.pop(0) if lyrics else ""))
                        continue
                    plain.append(t)
                    if t in ("forward", "backup"):
                        fb = True
                    elif t in note_roots:
                        n_notes += 0 if fb else 1
                        fb = False
                prepared.append((plain, targets))

            def build(plain, targets):
                d = DelinearizerPlus(errout=self.errout)
                try:
                    d.process_text(" ".join(plain))
                except IndexError:
                    return None  # no duration to scale: a part of whole-measure rests whose time signature is not in the system
                notes = list(d.part_element.iter("note"))
                last, verse = None, 0
                for ordinal, syl, text_i in targets:
                    if not 0 <= ordinal < len(notes):
                        continue
                    verse = verse + 1 if ordinal == last else 1
                    last = ordinal
                    ly = ET.SubElement(notes[ordinal], "lyric", number=str(verse))
                    ET.SubElement(ly, "syllabic").text = syl
                    for k, piece in enumerate(text_i.split(ELISION)):
                        if k:
                            ET.SubElement(ly, "elision").text = " "
                        ET.SubElement(ly, "text").text = piece
                return d.part_element

            parts = [build(*pt) for pt in prepared]
            for i, part in enumerate(parts):
                if part is not None:
                    continue
                # rest-only part: take the time signature of a part that has one, else the length in quarters of its first measure
                time_tokens = next((tok for tok in (self._time_tokens(pt[0]) for pt in prepared) if tok), None)
                if time_tokens is None:
                    q = next((self._first_measure_quarters(p) for p in parts if p is not None), None)
                    time_tokens = ["time", f"beats:{q}", "beat-type:4"] if q else None
                plain = prepared[i][0]
                parts[i] = build(plain[:1] + time_tokens + plain[1:], []) if time_tokens else None
                if parts[i] is None:
                    raise ValueError(f"part {i + 1} has no duration and none could be derived")

            root = ET.Element("score-partwise", version="3.1")
            plist = ET.SubElement(root, "part-list")
            for i, p in enumerate(parts, 1):
                sp = ET.SubElement(plist, "score-part", id=f"P{i}")
                ET.SubElement(sp, "part-name").text = part_names[i - 1] if i <= len(part_names) else f"Part {i}"
                p.attrib["id"] = f"P{i}"
            for p in parts:
                root.append(p)
            self.score_root = root
            return ET.ElementTree(root)

    return LinearizerMulti, DelinearizerMulti


def _linearize(path, with_lyrics=True, first_part_only=False):
    import xml.etree.ElementTree as ET
    LinearizerMulti, _ = _multi_classes()
    errs = io.StringIO()
    lin = LinearizerMulti(errout=errs, with_lyrics=with_lyrics)
    lin.process_score(ET.parse(path).getroot(), first_part_only)
    return lin, errs


def _roundtrip_worker(out_dir, with_lyrics, first_part_only, use_names):
    """stdin: 'gt_path<TAB>name' lines. Writes out_dir/name.musicxml. stdout: one JSON per line."""
    _, DelinearizerMulti = _multi_classes()
    for line in sys.stdin:
        gt, name = line.rstrip("\n").split("\t")
        rec = {"name": name, "ok": False}
        try:
            lin, lerr = _linearize(gt, with_lyrics, first_part_only)
            derr = io.StringIO()
            tree = DelinearizerMulti(errout=derr).process(" ".join(lin.output_tokens), lin.lyrics, lin.part_names if use_names else ())
            out = Path(out_dir) / f"{name}.musicxml"
            tree.write(str(out) + ".tmp", encoding="utf-8", xml_declaration=True)
            os.replace(str(out) + ".tmp", out)
            toks = lin.output_tokens
            rec.update(ok=True, tokens=len(toks), parts=toks.count("part") or 1, lyric_tokens=sum(t in LYRIC_SET for t in toks),
                       lyric_chars=sum(len(s) for s in lin.lyrics), lin_errors=len(lerr.getvalue().splitlines()),
                       delin_errors=len(derr.getvalue().splitlines()), first_error=(derr.getvalue().splitlines() or lerr.getvalue().splitlines() or [""])[0][:120])
        except Exception as e:  # a page the converter crashes on is a counted failure, reported with its reason
            rec["reason"] = f"{type(e).__name__}: {str(e)[:100]}"
        print(json.dumps(rec), flush=True)


def _linearize_worker():
    """stdin: one MusicXML path per line. stdout: one JSON per line {tokens, lyrics, parts, lin_errors}."""
    for line in sys.stdin:
        try:
            lin, errs = _linearize(line.strip())
            print(json.dumps({"tokens": " ".join(lin.output_tokens), "lyrics": lin.lyrics, "lin_errors": len(errs.getvalue().splitlines())}, ensure_ascii=False), flush=True)
        except Exception as e:
            print(json.dumps({"error": f"{type(e).__name__}: {str(e)[:100]}"}), flush=True)


def run_workers(args, lines, n=WORKERS):
    import concurrent.futures
    chunks = [lines[i::n] for i in range(n)]

    def one(c):
        if not c:
            return []
        p = subprocess.run([LMX_PYTHON, str(Path(__file__).resolve()), *args], input="".join(l + "\n" for l in c), capture_output=True, text=True)
        assert p.returncode == 0, p.stderr[-2000:]
        return [json.loads(l) for l in p.stdout.splitlines()]
    with concurrent.futures.ThreadPoolExecutor(n) as ex:
        results = list(ex.map(one, chunks))
    out = [None] * len(lines)
    for i, res in enumerate(results):
        for j, r in enumerate(res):
            out[i + j * n] = r
    return out


def roundtrip(manifest, out_dir, n=0, with_lyrics=True, first_part_only=False, use_names=True):
    rows = [r for r in map(json.loads, Path(manifest).read_text().splitlines()) if r["tier"] == "tuning"]
    rows = rows[:n] if n else rows
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    res = run_workers(["--roundtrip", str(out_dir), "1" if with_lyrics else "0", "1" if first_part_only else "0", "1" if use_names else "0"], [f"{r['gt']}\t{r['page_id']}" for r in rows])
    ok = [x for x in res if x["ok"]]
    stats = {"lines": len(rows), "converted": len(ok), "failed": [(x["name"], x.get("reason")) for x in res if not x["ok"]], "tokens": sum(x["tokens"] for x in ok),
             "lyric_tokens": sum(x["lyric_tokens"] for x in ok), "lyric_chars": sum(x["lyric_chars"] for x in ok), "parts_max": max((x["parts"] for x in ok), default=0),
             "lines_without_delinearizer_error": sum(x["delin_errors"] == 0 for x in ok),
             "first_errors": collections.Counter(x["first_error"] for x in ok if x["delin_errors"]).most_common(6)}
    print(json.dumps(stats, indent=1))
    (Path(out_dir) / "stats.json").write_text(json.dumps(stats, indent=1))
    return stats


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "--roundtrip":
        _roundtrip_worker(sys.argv[2], sys.argv[3] == "1", sys.argv[4] == "1", sys.argv[5] == "1")
    elif cmd == "--linearize":
        _linearize_worker()
    elif cmd == "roundtrip":
        flags = [a for a in sys.argv[2:] if a.startswith("--")]
        pos = [a for a in sys.argv[2:] if not a.startswith("--")]
        roundtrip(pos[0], pos[1], int(pos[2]) if len(pos) > 2 else 0, "--no-lyrics" not in flags, "--first-part-only" in flags, "--generic-names" not in flags)
