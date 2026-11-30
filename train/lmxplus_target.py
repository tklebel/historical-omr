"""LMX-plus: LMX (linearised MusicXML, Mayer et al. ICDAR 2024) plus the <direction> marks the stock Linearizer drops on purpose
(IGNORED_MEASURE_ELEMENTS): dynamics (p, f, mf, sfz ...), hairpins (<wedge> crescendo / diminuendo / stop) and pedal (start / stop / change).
Free text (<words>) stays out: the scorer charges one edit per character of it.

Tokens added (every LMX token keeps its meaning; a string without the new tokens delinearizes exactly as LMX):
  dynamics:<mark>   mark = p pp ppp pppp ppppp pppppp f ff fff ffff fffff ffffff mp mf sf sfp sfpp fp rf rfz sfz sffz fz n pf sfzp
  wedge:<type>      type = crescendo diminuendo stop continue
  pedal:<type>      type = start stop change continue discontinue resume sostenuto
Each direction token sits where the <direction> sits in the measure (between notes, after a backup when the source has it there) and is
followed by its staff token (staff:1 / staff:2) whenever the direction carries a <staff> and the part has 2+ staves. The staff token is
written every time (not only on change as for notes), so the direction never touches the staff state of the notes around it.
Back to MusicXML: the direction becomes <direction><direction-type>...</direction-type><staff>N</staff></direction> placed before the
next note / backup / forward in token order (the MusicXML position it came from). Everything else is the stock Delinearizer.

The `lmx` package lives in its own venv (data/tools/lmxenv, override with env LMX_PYTHON) and is called by subprocess, as train/lmx_target.py.

  python train/lmxplus_target.py build        data/datasets/olimpic-synthetic-lmxplus/train.jsonl (+ field "lmxplus") and train/vocab_lmxplus.json
  python train/lmxplus_target.py floor [N]    1,396 tuning lines of data/eval/olimpic-scanned: true MusicXML -> lmx / lmxplus -> MusicXML into
                                              data/reports/lmxplus_floor/{lmx,lmxplus}/<page_id>.musicxml; then score each folder with
                                              .venv/bin/python ops/score_manifest.py data/eval/olimpic-scanned/manifest.jsonl <folder>
  python train/lmxplus_target.py same50       proof on 50 lines: lmx text through DelinearizerPlus == through the stock Delinearizer (byte-equal)
"""
import collections
import io
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/datasets/olimpic-synthetic/raw/olimpic-1.0-synthetic"
LMX_ROWS = ROOT / "data/datasets/olimpic-synthetic-lmx/train.jsonl"
OUT_DIR = ROOT / "data/datasets/olimpic-synthetic-lmxplus"
VOCAB = ROOT / "train/vocab_lmxplus.json"
VOCAB_LMX = ROOT / "train/vocab_lmx.json"
MANIFEST = ROOT / "data/eval/olimpic-scanned/manifest.jsonl"
FLOOR_DIR = ROOT / "data/reports/lmxplus_floor"
MAX_LEN = 1512  # train_smt.MAX_LEN
LMXPLUS_STRICT = False  # same rule as train/lmx_target.LMX_STRICT: lenient, unknown or misplaced tokens are skipped
LMX_PYTHON = os.environ.get("LMX_PYTHON", str(ROOT / "data/tools/lmxenv/bin/python"))
WORKERS = 8

DYNAMICS = ["p", "pp", "ppp", "pppp", "ppppp", "pppppp", "f", "ff", "fff", "ffff", "fffff", "ffffff",
            "mp", "mf", "sf", "sfp", "sfpp", "fp", "rf", "rfz", "sfz", "sffz", "fz", "n", "pf", "sfzp"]
WEDGE_TYPES = ["crescendo", "diminuendo", "stop", "continue"]
PEDAL_TYPES = ["start", "stop", "change", "continue", "discontinue", "resume", "sostenuto"]
DIRECTION_TOKENS = [f"dynamics:{d}" for d in DYNAMICS] + [f"wedge:{t}" for t in WEDGE_TYPES] + [f"pedal:{t}" for t in PEDAL_TYPES]
DIRECTION_SET = set(DIRECTION_TOKENS)
STAFF_SET = {"staff:1", "staff:2", "staff:3"}


def tokens(text):
    return text.split()


def strip_plus(text):
    """LMX-plus -> plain LMX: drop every direction token and the staff token that follows it."""
    out, skip_staff = [], False
    for t in tokens(text):
        if t in DIRECTION_SET:
            skip_staff = True
        elif skip_staff and t in STAFF_SET:
            skip_staff = False
        else:
            skip_staff = False
            out.append(t)
    return " ".join(out)


def lmxplus_to_musicxml(text, out_path, strict=None):
    """'ok' (file written) or a short failure reason (no file). Same contract as train/lmx_target.lmx_to_musicxml."""
    strict = LMXPLUS_STRICT if strict is None else strict
    out_path = Path(out_path)
    if out_path.exists():
        out_path.unlink()
    if not tokens(text):
        return "empty"
    if tokens(text)[0] != "measure":
        return "does not start with 'measure'"
    try:
        p = subprocess.run([LMX_PYTHON, str(Path(__file__).resolve()), "--delinearize", str(out_path), "strict" if strict else "lenient"],
                           input=text, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return "timeout"
    if p.returncode != 0 or not out_path.exists():
        lines = (p.stderr.strip().splitlines() or ["no stderr"])
        out_path.unlink(missing_ok=True)
        return f"delinearize failed: {lines[-1][:150]}"
    return "ok"


# ----------------------------------------------------------------------------------------------------------------------------------
# Everything below `_plus_classes` runs inside the lmx venv (python 3.13, package lmx). The classes are built in a function so that
# importing this module from the training venvs (no lmx there) stays possible.

def _plus_classes():
    import xml.etree.ElementTree as ET
    from lmx.linearization import vocabulary as V
    from lmx.linearization.Linearizer import Linearizer, IGNORED_MEASURE_ELEMENTS
    from lmx.linearization.Delinearizer import Delinearizer, Token, MEASURE_ITEM_ROOTS, ATTRIBUTES_ROOTS
    from lmx.linearization.vocabulary import NOTE_ROOT_TOKENS
    from fractions import Fraction
    all_tokens = set(V.ALL_TOKENS)

    class LinearizerPlus(Linearizer):
        """Stock Linearizer; process_measure is the stock body with one extra branch for <direction>."""

        def process_measure(self, measure):
            assert measure.tag == "measure"
            self._stem_orientation = None
            self._staff = None
            self._onset = 0
            self._voice = None
            self._previous_note_duration = None
            self._previous_note_pitch = None
            self._measure_number = measure.attrib.get("number")
            self._emit("measure")
            for element in measure:
                if element.tag == "direction":
                    self.process_direction(element)
                elif element.tag in IGNORED_MEASURE_ELEMENTS:
                    continue
                elif element.tag == "note":
                    self.process_note(element, measure)
                elif element.tag == "attributes":
                    self.process_attributes(element)
                elif element.tag == "backup":
                    self.process_backup(element, measure)
                elif element.tag == "forward":
                    self.process_forward(element)
                else:
                    self._error("Unexpected <measure> element:", element, element.attrib)

        def process_direction(self, direction):
            staff = direction.find("staff")
            staff_token = None
            if staff is not None and staff.text in ("1", "2", "3") and (self._staves or 1) >= 2:
                staff_token = "staff:" + staff.text
            for direction_type in direction.findall("direction-type"):
                for mark in direction_type:
                    if mark.tag == "dynamics":
                        wanted = [f"dynamics:{m.tag}" for m in mark]
                    elif mark.tag == "wedge":
                        wanted = [f"wedge:{mark.attrib.get('type')}"]
                    elif mark.tag == "pedal":
                        wanted = [f"pedal:{mark.attrib.get('type')}"]
                    else:
                        continue  # words, dashes, octave-shift, metronome, brackets ...: not in LMX-plus
                    for t in wanted:
                        if t not in DIRECTION_SET:
                            self._error("Unsupported direction mark:", t)
                            continue
                        self.output_tokens.append(t)
                        if staff_token:
                            self.output_tokens.append(staff_token)

    def direction_element(terminal, staff):
        kind, value = terminal.split(":")
        d = ET.Element("direction")
        dt = ET.SubElement(d, "direction-type")
        if kind == "dynamics":
            ET.SubElement(ET.SubElement(dt, "dynamics"), value)
        elif kind == "wedge":
            ET.SubElement(dt, "wedge", type=value)
        else:
            ET.SubElement(dt, "pedal", type=value, line="yes")
        if staff:
            ET.SubElement(d, "staff").text = staff
        return d

    class DelinearizerPlus(Delinearizer):
        """Stock Delinearizer; lex accepts the direction tokens, process_measure pulls them out (with the staff token after them),
        hands the rest to the stock tree builder and inserts each <direction> before the measure item that followed it."""

        def lex(self, text):
            out = []
            for i, terminal in enumerate(text.split()):
                token = Token(terminal, i + 1)
                if terminal not in all_tokens and terminal not in DIRECTION_SET:
                    self._error(token, "Token not present in the vocabulary.")
                    continue
                out.append(token)
            return out

        def process_measure(self, tokens):
            assert all(token.terminal != "measure" for token in tokens)
            plain, directions, n_roots, i = [], collections.defaultdict(list), 0, 0
            while i < len(tokens):
                t = tokens[i]
                if t.terminal in DIRECTION_SET:
                    staff = None
                    if i + 1 < len(tokens) and tokens[i + 1].terminal in STAFF_SET:
                        staff = tokens[i + 1].terminal.split(":")[1]
                        i += 1
                    directions[n_roots].append((t.terminal, staff))
                else:
                    plain.append(t)
                    n_roots += t.terminal in MEASURE_ITEM_ROOTS
                i += 1
            if not directions:
                return super().process_measure(plain)  # byte-for-byte the stock behaviour
            # stock body (Delinearizer.process_measure) with the directions inserted before item j
            self._stem_orientation = None
            self._staff = None
            self._voice = None
            self._open_beam_count = 0
            self._open_beam_count_grace = 0
            measure_element = ET.Element("measure")
            attributes_element = None
            last_notelike = None
            trees = self.build_trees(plain)
            for j, tree in enumerate(trees + [None]):
                for terminal, staff in directions.get(j, []):
                    measure_element.append(direction_element(terminal, staff))
                    last_notelike = None  # no forward/backup merge across a direction
                if tree is None:
                    break
                if tree.root.terminal in ATTRIBUTES_ROOTS:
                    attributes_element_in = attributes_element
                    attributes_element = self.process_attributes(tree, attributes_element_in)
                    if attributes_element_in is None:
                        measure_element.append(attributes_element)
                else:
                    attributes_element = None
                if tree.root.terminal in NOTE_ROOT_TOKENS:
                    notelike_element = self.process_notelike(tree)
                    if (notelike_element.tag in {"forward", "backup"} and last_notelike is not None
                            and last_notelike.tag == notelike_element.tag):
                        last_duration = last_notelike.find("duration")
                        this_duration = notelike_element.find("duration")
                        last_duration.text = str(Fraction(last_duration.text) + Fraction(this_duration.text))
                    else:
                        measure_element.append(notelike_element)
                        last_notelike = notelike_element
                else:
                    last_notelike = None
            self._pitch_alternator.process_measure(measure_element)
            return measure_element

    return LinearizerPlus, DelinearizerPlus


def _piano_part(src):
    """Same part choice as ops/format_floor.lmx_worker."""
    import xml.etree.ElementTree as ET
    from lmx.symbolic.MxlFile import MxlFile
    mxl = MxlFile(ET.parse(src))
    try:
        return mxl.get_piano_part()
    except AttributeError:
        parts = mxl.tree.findall("part")
        if len(parts) != 1:
            raise Exception(f"{len(parts)} parts, none identified as piano")
        return parts[0]


def _delinearize_worker(out_path, mode):
    from lmx.symbolic.part_to_score import part_to_score
    _, DelinearizerPlus = _plus_classes()
    errs = io.StringIO()
    d = DelinearizerPlus(errout=errs)
    d.process_text(sys.stdin.read())
    if mode == "strict" and errs.getvalue():
        sys.exit("token errors: " + errs.getvalue().splitlines()[0])
    if d.part_element.find(".//note") is None:
        sys.exit("no notes or rests produced: " + (errs.getvalue().splitlines() or ["no token errors"])[0])
    tmp = out_path + ".tmp"
    part_to_score(d.part_element).write(tmp, encoding="utf-8", xml_declaration=True)
    os.replace(tmp, out_path)


def _linearize_worker():
    """stdin: one MusicXML path per line. stdout: one JSON per line {lmxplus, lin_errors}."""
    LinearizerPlus, _ = _plus_classes()
    for line in sys.stdin:
        errs = io.StringIO()
        lin = LinearizerPlus(errout=errs)
        lin.process_part(_piano_part(line.strip()))
        print(json.dumps({"lmxplus": " ".join(lin.output_tokens), "lin_errors": len(errs.getvalue().splitlines())}), flush=True)


def _roundtrip_worker(fmt, out_dir):
    """stdin: lines 'gt_path<TAB>name'. Writes out_dir/name.musicxml via gt -> fmt -> MusicXML. stdout: one JSON per line."""
    from lmx.linearization.Linearizer import Linearizer
    from lmx.linearization.Delinearizer import Delinearizer
    from lmx.symbolic.part_to_score import part_to_score
    LinearizerPlus, DelinearizerPlus = _plus_classes()
    Lin, Delin = (LinearizerPlus, DelinearizerPlus) if fmt == "lmxplus" else (Linearizer, Delinearizer)
    for line in sys.stdin:
        gt, name = line.rstrip("\n").split("\t")
        rec = {"name": name, "ok": False}
        try:
            lerr, derr = io.StringIO(), io.StringIO()
            lin = Lin(errout=lerr)
            lin.process_part(_piano_part(gt))
            text = " ".join(lin.output_tokens)
            d = Delin(errout=derr)
            d.process_text(text)
            out = Path(out_dir) / f"{name}.musicxml"
            part_to_score(d.part_element).write(str(out) + ".tmp", encoding="utf-8", xml_declaration=True)
            os.replace(str(out) + ".tmp", out)
            rec.update(ok=True, tokens=len(lin.output_tokens), direction_tokens=sum(t in DIRECTION_SET for t in lin.output_tokens),
                       lin_errors=len(lerr.getvalue().splitlines()), delin_errors=len(derr.getvalue().splitlines()),
                       first_error=(derr.getvalue().splitlines() or lerr.getvalue().splitlines() or [""])[0][:120])
        except Exception as e:  # a page the converter crashes on is a counted failure, reported with its reason
            rec["reason"] = f"{type(e).__name__}: {str(e)[:100]}"
        print(json.dumps(rec), flush=True)


def _same50_worker():
    """50 LMX strings from stdin (one per line): stock Delinearizer vs DelinearizerPlus, byte-equal MusicXML."""
    import xml.etree.ElementTree as ET
    from lmx.linearization.Delinearizer import Delinearizer
    _, DelinearizerPlus = _plus_classes()
    same = n = 0
    for text in sys.stdin:
        a, b = Delinearizer(errout=io.StringIO()), DelinearizerPlus(errout=io.StringIO())
        a.process_text(text.strip())
        b.process_text(text.strip())
        same += ET.tostring(a.part_element) == ET.tostring(b.part_element)
        n += 1
    print(json.dumps({"lines": n, "byte_equal": same}))


# ----------------------------------------------------------------------------------------------------------------------------------

def write_atomic(path, text):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def run_worker(args, stdin_text):
    p = subprocess.run([LMX_PYTHON, str(Path(__file__).resolve()), *args], input=stdin_text, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-2000:]
    return [json.loads(l) for l in p.stdout.splitlines()]


def run_workers(args, lines, n=WORKERS):
    """Split the stdin lines over n worker processes, keep the input order."""
    import concurrent.futures
    chunks = [lines[i::n] for i in range(n)]
    with concurrent.futures.ThreadPoolExecutor(n) as ex:
        results = list(ex.map(lambda c: run_worker(args, "".join(l + "\n" for l in c)) if c else [], chunks))
    out = [None] * len(lines)
    for i, res in enumerate(results):
        for j, r in enumerate(res):
            out[i + j * n] = r
    return out


def build():
    rows = [json.loads(l) for l in LMX_ROWS.read_text().splitlines()]
    res = run_workers(["--linearize"], [str(RAW / (r["id"] + ".musicxml")) for r in rows])
    counts, same_as_lmx = collections.Counter(), 0
    for r, x in zip(rows, res):
        r["lmxplus"], r["lmxplus_tokens"] = x["lmxplus"], len(tokens(x["lmxplus"]))
        r["n_direction_tokens"] = sum(t in DIRECTION_SET for t in tokens(x["lmxplus"]))
        counts.update(t for t in tokens(x["lmxplus"]) if t in DIRECTION_SET)
        same_as_lmx += strip_plus(r["lmxplus"]) == r["lmx"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_atomic(OUT_DIR / "train.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    lmx_w2i = json.loads(VOCAB_LMX.read_text())["w2i"]
    w2i = {t: lmx_w2i[t] for t in ("<pad>", "<bos>", "<eos>", "<unk>")}
    assert sorted(w2i.values()) == [0, 1, 2, 3], w2i
    for t in [t for t, _ in sorted(lmx_w2i.items(), key=lambda kv: kv[1]) if t not in w2i]:  # LMX tokens keep their vocab_lmx ids
        w2i[t] = len(w2i)
    for t in sorted({t for r in rows for t in tokens(r["lmxplus"])} - set(w2i)):
        w2i[t] = len(w2i)
    write_atomic(VOCAB, json.dumps({"w2i": w2i}, indent=0, ensure_ascii=False))
    lens = sorted((r["lmxplus_tokens"] for r in rows), reverse=True)
    report = {"rows": len(rows), "vocab": len(w2i), "lmx_vocab": len(lmx_w2i), "rows_with_direction": sum(r["n_direction_tokens"] > 0 for r in rows),
              "direction_tokens_total": sum(counts.values()), "direction_token_counts": dict(counts.most_common()),
              "stripped_equals_authors_lmx": same_as_lmx, "longest": lens[:5], "over_max_len": sum(l + 2 > MAX_LEN for l in lens),
              "mean_tokens_lmx": sum(r["lmx_tokens"] for r in rows) / len(rows), "mean_tokens_lmxplus": sum(lens) / len(rows)}
    write_atomic(OUT_DIR / "build_report.json", json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


def floor(n=0):
    rows = [r for r in map(json.loads, MANIFEST.read_text().splitlines()) if r["tier"] == "tuning"]
    rows = rows[:n] if n else rows
    stats = {}
    for fmt in ("lmx", "lmxplus"):
        out = FLOOR_DIR / fmt
        out.mkdir(parents=True, exist_ok=True)
        res = run_workers(["--roundtrip", fmt, str(out)], [f"{r['gt']}\t{r['page_id']}" for r in rows])
        ok = [x for x in res if x["ok"]]
        stats[fmt] = {"lines": len(rows), "converted": len(ok), "failed": [(x["name"], x.get("reason")) for x in res if not x["ok"]],
                      "lines_without_any_delinearizer_error": sum(x["delin_errors"] == 0 for x in ok),
                      "lines_without_any_linearizer_error": sum(x["lin_errors"] == 0 for x in ok),
                      "direction_tokens": sum(x["direction_tokens"] for x in ok), "tokens": sum(x["tokens"] for x in ok),
                      "lines_with_direction_tokens": sum(x["direction_tokens"] > 0 for x in ok),
                      "first_errors": collections.Counter(x["first_error"] for x in ok if x["delin_errors"]).most_common(8)}
        print(fmt, json.dumps(stats[fmt], indent=1), flush=True)
    write_atomic(FLOOR_DIR / "stats.json", json.dumps(stats, indent=1))
    print(f"now score: for f in lmx lmxplus; do .venv/bin/python ops/score_manifest.py {MANIFEST.relative_to(ROOT)} {FLOOR_DIR.relative_to(ROOT)}/$f; done")


def same50():
    rows = [json.loads(l) for l in LMX_ROWS.read_text().splitlines()[:50]]
    print(run_worker(["--same50"], "".join(r["lmx"] + "\n" for r in rows))[0])


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "--delinearize":
        _delinearize_worker(sys.argv[2], sys.argv[3])
    elif cmd == "--linearize":
        _linearize_worker()
    elif cmd == "--roundtrip":
        _roundtrip_worker(sys.argv[2], sys.argv[3])
    elif cmd == "--same50":
        _same50_worker()
    else:
        {"build": build, "floor": lambda: floor(*map(int, sys.argv[2:3])), "same50": same50}[cmd]()
