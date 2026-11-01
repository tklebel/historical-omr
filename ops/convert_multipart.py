"""Multi-part conversion: kern with any number of spines and LMX for scores without a piano part. Definition and limits: docs/MULTIPART.md.

usage: .venv/bin/python ops/convert_multipart.py <source id> [--workers 2] [--retry-failed]     (same as: convert_sources.py <id> --multipart)
Reads data/converted/<id>/xml/*.musicxml (made by convert_sources.py, never modified) and writes ONLY new files under data/converted/<id>/:
  kern_mp/<name>.ekern, lmx_mp/<name>.lmx, results_mp.jsonl (one row per input), summary_mp.json.  kern/, lmx/, results.jsonl are not touched.
  kern_mp  musicxml2hum (60 s limit, crash shim ops/crash_exit.c) for EVERY file, after <voice>1</voice> is added to voiceless notes (it segfaults without); all **kern spines it gives are kept (1, 2, 3 ...), non-kern spines dropped.
           A .krn source goes through humdrum_to_ekern_any directly, as in convert_sources. No file is skipped before musicxml2hum runs.
  lmx_mp   the piano part if lmx identifies one (as in convert_sources); otherwise the single part, or all parts in file order
           (concatenated, no separator: the lmx vocabulary has no part marker). Per-part token counts are kept in the row.
           <key> elements without <fifths> are repaired first (see fix_keys).
Every row also counts tokens outside train/vocab_bekern.json / train/vocab_lmx.json. The vocabularies are not changed.
Row status: ok (both), kern_only, lmx_only, failed, unreadable."""
import argparse
import json
import os
import re
import select
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ops"))
LMX_PYTHON = os.environ.get("LMX_PYTHON", str(ROOT / "data/tools/lmxenv/bin/python"))
VOCAB_LMX = ROOT / "train/vocab_lmx.json"
VOCAB_KERN = ROOT / "train/vocab_bekern.json"
KERN_TIMEOUT, LMX_TIMEOUT = 60, 120
SHARPS, FLATS = "FCGDAEB", "BEADGCF"


def reason_of(e):
    return f"{type(e).__name__}: {str(e)[:80]}".replace("\n", " ")


def top_oov(tokens, vocab, n=20):
    c = Counter(t for t in tokens if t not in vocab)
    return sum(c.values()), dict(c.most_common(n))


# ---- LMX: key repair, shared by the worker and the tests ----
def fix_keys(root):
    """<key> without <fifths> (SymbTr writes key-step/key-alter pairs) made lmx crash on key.find("fifths").text. A standard signature
    (steps F C G D A E B all +1, or B E A D G C F all -1, from the start of the order) becomes <fifths>n</fifths>; anything else
    (microtonal or non-standard alterations, empty key) cannot be written as fifths, so that <key> is removed (no key token).
    -> (repaired, removed)."""
    repaired = removed = 0
    for attrs in root.iter("attributes"):
        for key in attrs.findall("key"):
            if key.find("fifths") is not None:
                continue
            pairs = [(s.text.strip(), float(a.text)) for s, a in zip(key.findall("key-step"), key.findall("key-alter"))]
            n = len(pairs)
            fifths = None
            if n and len(key.findall("key-step")) == n == len(key.findall("key-alter")):
                if all(a == 1 for _, a in pairs) and {s for s, _ in pairs} == set(SHARPS[:n]):
                    fifths = n
                elif all(a == -1 for _, a in pairs) and {s for s, _ in pairs} == set(FLATS[:n]):
                    fifths = -n
            if fifths is None:
                attrs.remove(key)
                removed += 1
                continue
            for child in key.findall("key-step") + key.findall("key-alter") + key.findall("key-accidental"):
                key.remove(child)
            f = ET.Element("fifths")
            f.text = str(fifths)
            key.insert(0, f)
            repaired += 1
    return repaired, removed


def lmx_worker_main():
    """Long-lived worker inside the lmx venv (python lmx is not installed in .venv). stdlib + lmx only."""
    import io
    from lmx.linearization.Linearizer import Linearizer
    from lmx.symbolic.MxlFile import MxlFile
    vocab = set(json.load(open(VOCAB_LMX))["w2i"])
    reply, sys.stdout = sys.stdout, sys.stderr  # the lmx package may print; replies go on the real stdout only
    for line in sys.stdin:
        job = json.loads(line)
        try:
            tree = ET.parse(job["src"])
            repaired, removed = fix_keys(tree.getroot())
            mxl = MxlFile(tree)
            parts = tree.getroot().findall("part")
            try:
                chosen, mode = [mxl.get_piano_part()], "piano"
            except Exception:  # no instrument-name, or no part named piano: all parts in file order
                chosen, mode = parts, "single" if len(parts) == 1 else "all_parts"
            if not chosen:
                raise Exception("no <part> element")
            lin = Linearizer(errout=io.StringIO())
            per_part = []
            for p in chosen:
                before = len(lin.output_tokens)
                lin.process_part(p)
                per_part.append(len(lin.output_tokens) - before)
            tmp = job["dst"] + ".tmp"
            Path(tmp).parent.mkdir(parents=True, exist_ok=True)
            Path(tmp).write_text(" ".join(lin.output_tokens) + "\n")
            os.replace(tmp, job["dst"])
            n_oov, oov = top_oov(lin.output_tokens, vocab)
            out = {"ok": True, "n_tokens": len(lin.output_tokens), "mode": mode, "part_tokens": per_part,
                   "n_oov": n_oov, "oov": oov, "keys_repaired": repaired, "keys_removed": removed}
        except Exception as e:
            out = {"ok": False, "reason": "lmx: " + reason_of(e)}
        reply.write(json.dumps(out) + "\n")
        reply.flush()


class LmxClient:
    def __init__(self):
        self.p = None

    def run(self, src, dst):
        if self.p is None or self.p.poll() is not None:
            self.p = subprocess.Popen([LMX_PYTHON, str(Path(__file__).resolve()), "--lmx-worker"],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        try:
            self.p.stdin.write(json.dumps({"src": str(src), "dst": str(dst)}) + "\n")
            self.p.stdin.flush()
            if not select.select([self.p.stdout], [], [], LMX_TIMEOUT)[0]:
                raise TimeoutError
            line = self.p.stdout.readline()
            if not line:
                raise EOFError
            return json.loads(line)
        except (TimeoutError, EOFError, BrokenPipeError) as e:
            self.p.kill()
            self.p.wait()
            self.p = None
            return {"ok": False, "reason": "lmx: timeout" if isinstance(e, TimeoutError) else "lmx: worker died"}


# ---- kern with any number of spines ----
def cell_to_ekern_any(cell):
    """kt.cell_to_ekern, but a rational duration a%b (humdrum: reciprocal a/b, so b/a wholes) is not cut down to its first digits.
    musicxml2hum writes a longa as 1%4, a dotted longa as 1%6, a whole-note triplet as 3%2. kt.note_to_ekern read only the first digits,
    so 1%4 became a WHOLE note and a 6/1 measure came out 1.5 wholes long (found on github.com-6c86fc50, 2026-11-01). Here a duration of
    2, 4 or 8 wholes with 0-3 dots is written 0, 00, 000 plus dots (breve, longa, maxima); any other a%b is kept as written in the duration
    position (a token outside train/vocab_bekern.json, counted in kern_oov like the others), so the duration is never wrong."""
    from fractions import Fraction
    from train import kern_target as kt
    if cell == ".":
        return cell
    out = []
    for note in cell.split(" "):
        m = re.search(r"(\d+)%(\d+)", note)
        if not m:
            out.append(kt.note_to_ekern(note))
            continue
        parts = kt.note_to_ekern(note.replace(m.group(0), "1", 1)).split("·")
        if parts[0] != "1":
            raise kt.Unconvertible(f"rational duration {m.group(0)} on a note without duration")
        spelled = {Fraction(2 ** k) * (2 - Fraction(1, 2 ** d)): ("0" * k, d) for k in (1, 2, 3) for d in range(4)}.get(Fraction(int(m.group(2)), int(m.group(1))))
        if spelled:
            parts[0] = spelled[0]
            if spelled[1]:
                if len(parts) > 1 and parts[1].startswith("."):
                    parts[1] += "." * spelled[1]
                else:
                    parts.insert(1, "." * spelled[1])
        else:
            parts[0] = m.group(0)
        out.append("·".join(parts))
    return " ".join(out)


def merge_lines(toks, kroots):
    """Interpretation tokens of the kept columns -> list of lines. Humdrum merges ALL adjacent *v columns into one spine. musicxml2hum keeps the
    merges of different staves apart by putting other spines (**dynam, **text) between them; once those are dropped, two merges can touch
    (4 consecutive *v = 1 spine instead of 2), the spine count of the ekern goes wrong and hum2xml refuses it ("spine count does not match
    18 vs 19": pepi-frommelt 1114 and 1124, 2026-11-01). Merges that would touch are written on separate lines, left to right."""
    runs, j = [], 0  # runs of consecutive *v: list of groups, a group = consecutive columns of one root
    while j < len(toks):
        if toks[j] != "*v":
            j += 1
            continue
        groups, start = [], j
        while j < len(toks) and toks[j] == "*v":
            if j > start and kroots[j] != kroots[j - 1]:
                groups.append((start, j))
                start = j
            j += 1
        groups.append((start, j))
        runs.append(groups)
    n_lines = max([len(g) for g in runs] + [1])
    group_of = {c: (gi, c == a) for g in runs for gi, (a, b) in enumerate(g) for c in range(a, b)}  # column -> (group number, first column of its group)
    lines = []
    for k in range(n_lines):
        line = []
        for c, t in enumerate(toks):
            if t == "*v":
                gi, first = group_of[c]
                if gi == k:
                    line.append("*v")
                elif gi > k:
                    line.append("*")
                elif first:
                    line.append("*")  # merged on an earlier line: one column left
            elif t == "*^" and k > 0:
                line += ["*", "*"]
            else:
                line.append(t if k == 0 else "*")
        lines.append(line)
    return lines


def humdrum_to_ekern_any(hum):
    """musicxml2hum output -> ekern of ALL **kern spines (any number >= 1, left to right as written). Same record rules as
    train/kern_target.humdrum_to_ekern, which keeps exactly two spines and refuses a treble spine left of a bass spine (not applied here:
    with 1 or 3+ spines there is no bass/treble pair). Raises kern_target.Unconvertible."""
    from train import kern_target as kt
    lines = [l for l in hum.split("\n") if l and not l.startswith("!")]
    if not lines:
        raise kt.Unconvertible("no humdrum lines")
    roots = list(range(len(lines[0].split("\t"))))
    kinds = lines[0].split("\t")
    kern = [r for r in roots if kinds[r] == "**kern"]
    if not kern:
        raise kt.Unconvertible("0 kern spines")
    out, seen_data = ["\t".join(["**ekern_1.0"] * len(kern))], False
    for line in lines[1:]:
        cells = line.split("\t")
        if len(cells) != len(roots):
            raise kt.Unconvertible("spine count mismatch")
        keep = [i for i, r in enumerate(roots) if r in kern]
        if line.startswith("*"):
            new_roots, i = [], 0
            while i < len(roots):
                if cells[i] == "*^":
                    new_roots += [roots[i]] * 2
                elif cells[i] == "*v":
                    new_roots.append(roots[i])
                    while i + 1 < len(roots) and cells[i + 1] == "*v" and roots[i + 1] == roots[i]:
                        i += 1
                else:
                    new_roots.append(roots[i])
                i += 1
            toks = [c if kt.INTERPRETATION.match(c) else "*" for c in (cells[i] for i in keep)]
            kroots = [roots[i] for i in keep]
            roots = new_roots
            for t in merge_lines(toks, kroots):
                if any(x != "*" for x in t):
                    out.append("\t".join(t))
        elif line.startswith("="):
            toks = [re.sub(r"\d+", "", cells[i]) or "=" for i in keep]
            toks = ["=-" if not seen_data and t == "=" else t for t in toks]
            out.append("\t".join(toks))
        else:
            toks = [cell_to_ekern_any(cells[i]) for i in keep]
            if any(t != "." for t in toks):
                seen_data = True
                out.append("\t".join(toks))
    if not seen_data:
        raise kt.Unconvertible("no note data")
    return "\n".join(out) + "\n"


SHIM_SRC, SHIM_SO = ROOT / "ops/crash_exit.c", ROOT / "data/tools/crash_exit.so"


def ensure_shim():
    """musicxml2hum crashes on many files and the host's apport takes ~4 s (and serialises) per crash even with core limit 0.
    ops/crash_exit.c is preloaded into musicxml2hum only: a crash signal becomes a plain exit with status 128+signal in 4 ms."""
    if not SHIM_SO.exists():
        tmp = SHIM_SO.with_name(f"crash_exit.{os.getpid()}.so")
        subprocess.run(["gcc", "-shared", "-fPIC", "-O2", "-o", str(tmp), str(SHIM_SRC)], check=True)
        tmp.replace(SHIM_SO)
    return str(SHIM_SO)


def add_default_voice(xml_path, dst):
    """musicxml2hum segfaults on any <note> without <voice> (found by bisection, 2026-11-01: music21 and ABC/GABC/MIDI conversions
    leave it out). MusicXML voices default to one voice per staff, so <voice>1</voice> on voiceless notes changes no musical content.
    Second repair: <transpose> elements are removed. musicxml2hum applies them and writes concert (sounding) pitch with an *ITr line, which
    the ekern drops, while the page shows the written pitch that <pitch> holds (Clarinet in B: written B4 came out as a4; found on
    pepi-frommelt 2026-11-01, 88 of 170 files). Without <transpose> the kern keeps the written pitch.
    Third repair: <tremolo> elements are removed. musicxml2hum writes a single-note tremolo as 32 tied 32nd notes in place of the one written
    note (pepi-frommelt 1139: a half note became 32 tied notes, 13 of 170 files have tremolos); the ekern has no tremolo token, and the
    page shows one note with slashes.
    Writes the repaired copy to dst. -> (notes given a voice, <transpose> removed, <tremolo> removed)."""
    tree = ET.parse(xml_path)
    n = 0
    t = 0
    tremolos = 0
    for ornaments in tree.getroot().iter("ornaments"):
        for tr in ornaments.findall("tremolo"):
            ornaments.remove(tr)
            tremolos += 1
    for attrs in tree.getroot().iter("attributes"):
        for tr in attrs.findall("transpose"):
            attrs.remove(tr)
            t += 1
    for note in tree.getroot().iter("note"):
        if note.find("voice") is None:
            v = ET.Element("voice")
            v.text = "1"
            after = [i for i, c in enumerate(note) if c.tag in ("duration", "tie", "instrument", "footnote", "level")]
            note.insert(after[-1] + 1 if after else len(note), v)  # schema order: ... duration, tie, instrument, footnote, level, voice, type
            n += 1
    tree.write(dst, encoding="utf-8", xml_declaration=True)
    return n, t, tremolos


def run_musicxml2hum(xml_path):
    from train import kern_target as kt
    return subprocess.run([str(kt.MUSICXML2HUM), str(xml_path)], capture_output=True, text=True, timeout=KERN_TIMEOUT,
                          env={**os.environ, "LD_PRELOAD": ensure_shim()})


def to_kern_mp(xml_path, krn_path):
    """-> (ok, ekern text or reason, notes that got a default voice, <transpose> removed, <tremolo> removed). musicxml2hum runs for every file; its crash or timeout is the reason."""
    import tempfile
    from train import kern_target as kt
    voices = transposes = tremolos = 0
    try:
        if krn_path:
            return True, humdrum_to_ekern_any(Path(krn_path).read_text(errors="replace")), 0, 0, 0
        with tempfile.TemporaryDirectory() as tmp:
            src = xml_path
            if b"<note" in Path(xml_path).read_bytes():
                voices, transposes, tremolos = add_default_voice(xml_path, Path(tmp) / "in.musicxml")
                src = Path(tmp) / "in.musicxml" if voices or transposes or tremolos else xml_path
            r = run_musicxml2hum(src)
        if r.returncode != 0:
            sig = r.returncode - 128 if r.returncode > 128 else -r.returncode if r.returncode < 0 else 0
            what = re.search(r"what\(\):\s*(.*)", r.stderr)
            why = f": {what.group(1)[:50]}" if what else ""
            return False, (f"kern: musicxml2hum crashed (signal {sig}){why}" if sig else f"kern: musicxml2hum failed (exit {r.returncode})"), voices, transposes, tremolos
        if not r.stdout.strip():
            return False, "kern: musicxml2hum gave no output", voices, transposes, tremolos
        return True, humdrum_to_ekern_any(r.stdout), voices, transposes, tremolos
    except subprocess.TimeoutExpired:
        return False, f"kern: timeout {KERN_TIMEOUT} s", voices, transposes, tremolos
    except kt.Unconvertible as e:
        return False, "kern: " + str(e), voices, transposes, tremolos
    except Exception as e:
        return False, "kern: crash " + reason_of(e), voices, transposes, tremolos


_client = None
_kern_vocab = None


def convert_one_mp(job):
    """job as made by convert_sources.list_jobs. Never raises: any failure is the row."""
    import hashlib
    import convert_sources as cs
    global _client, _kern_vocab
    _client = _client or LmxClient()
    _kern_vocab = _kern_vocab or set(json.load(open(VOCAB_KERN))["w2i"])
    xml = Path(job["xml"])
    row = {"input": job["name"], "route": job["route"]}
    try:
        data = xml.read_bytes()
    except Exception as e:
        return {**row, "status": "unreadable", "reason": reason_of(e)}
    row["sha256"] = hashlib.sha256(data).hexdigest()
    row["n_measures"] = len(cs.MEASURE.findall(data))
    row["n_parts"] = len(re.findall(rb"<score-part[ >]", data))
    out = Path(job["out"])
    krn = job["krn"] if job["krn"] and Path(job["krn"]).exists() else None
    kern_ok, kern, voices, transposes, tremolos = to_kern_mp(xml, krn)
    row.update(kern_voices_added=voices, kern_transposes_removed=transposes, kern_tremolos_removed=tremolos, kern_ok=kern_ok, kern_reason=None if kern_ok else kern, kern_spines=None, kern_tokens=None, kern_oov=None, kern_oov_top=None)
    if kern_ok:
        toks = cs.bekern_tokens(kern)
        row.update(kern_spines=kern.split("\n", 1)[0].count("\t") + 1, kern_tokens=len(toks))
        row["kern_oov"], row["kern_oov_top"] = top_oov(toks, _kern_vocab)
        cs.write_atomic(out / "kern_mp" / (job["key"] + ".ekern"), kern)
    lmx = _client.run(xml, out / "lmx_mp" / (job["key"] + ".lmx"))
    row.update(lmx_ok=lmx["ok"], lmx_reason=lmx.get("reason"), lmx_tokens=lmx.get("n_tokens"), lmx_mode=lmx.get("mode"),
               lmx_part_tokens=lmx.get("part_tokens"), lmx_oov=lmx.get("n_oov"), lmx_oov_top=lmx.get("oov"),
               keys_repaired=lmx.get("keys_repaired"), keys_removed=lmx.get("keys_removed"))
    row["status"] = {(True, True): "ok", (True, False): "kern_only", (False, True): "lmx_only", (False, False): "failed"}[(kern_ok, lmx["ok"])]
    row["reason"] = "; ".join(r for r in (row["kern_reason"], row["lmx_reason"]) if r) or None
    return row


def summarise_mp(sid, rows, files_in):
    import convert_sources as cs
    st = Counter(r["status"] for r in rows)
    reasons, oov_k, oov_l, modes = Counter(), Counter(), Counter(), Counter(r.get("lmx_mode") for r in rows if r.get("lmx_ok"))
    for r in rows:
        for k in ("kern_reason", "lmx_reason"):
            if r.get(k):
                reasons[re.sub(r"\d+", "N", cs.group(r[k]))] += 1
        if r["status"] == "unreadable":
            reasons[cs.group(r["reason"])] += 1
        oov_k.update(r.get("kern_oov_top") or {})
        oov_l.update(r.get("lmx_oov_top") or {})
    ok = lambda key: [r for r in rows if r.get(key)]
    return {"id": sid, "files_in": files_in, "rows": len(rows), "status": dict(st),
            "kern_mp_ok": len(ok("kern_ok")), "lmx_mp_ok": len(ok("lmx_ok")),
            "kern_spines": dict(Counter(r["kern_spines"] for r in ok("kern_ok"))), "lmx_modes": dict(modes),
            "kern_tokens": sum(r["kern_tokens"] for r in ok("kern_ok")), "lmx_tokens": sum(r["lmx_tokens"] for r in ok("lmx_ok")),
            "kern_oov": sum(r["kern_oov"] for r in ok("kern_ok")), "lmx_oov": sum(r["lmx_oov"] for r in ok("lmx_ok")),
            "kern_oov_top": dict(oov_k.most_common(10)), "lmx_oov_top": dict(oov_l.most_common(10)),
            "keys_repaired": sum(r.get("keys_repaired") or 0 for r in rows), "keys_removed": sum(r.get("keys_removed") or 0 for r in rows),
            "reasons": dict(reasons.most_common(15))}


def run_source_mp(sid, raw_dir, out, workers=2, retry_failed=False, redo=False):
    import convert_sources as cs
    raw_dir, out = Path(raw_dir), Path(out)
    xmls = sorted((out / "xml").glob("*.musicxml")) if (out / "xml").is_dir() else []
    if not xmls:  # nothing to read; this path never makes xml/ (that is convert_sources.py)
        summary = {"id": sid, "status": "unsupported", "files_in": 0, "reason": "no xml/*.musicxml: run convert_sources.py first"}
        cs.write_atomic(out / "summary_mp.json", json.dumps(summary, indent=1))
        return summary
    ensure_shim()
    jobs = cs.list_jobs(raw_dir, out)
    results = out / "results_mp.jsonl"
    if redo and results.exists():  # converter changed: every input is converted again; the old rows stay as results_mp.before_redo.jsonl, outputs are overwritten
        keep = results.with_name("results_mp.before_redo.jsonl")
        if not keep.exists():
            cs.write_atomic(keep, results.read_text())
        cs.write_atomic(results, "")
    done = cs.load_rows(results)
    if results.exists() and len(results.read_text().splitlines()) != len(done):  # torn or duplicate lines: keep valid rows only
        cs.write_atomic(results, "".join(json.dumps(r) + "\n" for r in done.values()))
    todo = [j for j in jobs if j["name"] not in done or (retry_failed and done[j["name"]]["status"] in ("failed", "unreadable"))]
    if retry_failed:
        redo = {j["name"] for j in todo}
        cs.write_atomic(results, "".join(json.dumps(r) + "\n" for n, r in done.items() if n not in redo))
        done = {n: r for n, r in done.items() if n not in redo}
    with open(results, "a") as f, Pool(workers) as pool:
        for i, row in enumerate(pool.imap_unordered(convert_one_mp, todo, chunksize=1), 1):
            f.write(json.dumps(row) + "\n")
            f.flush()
            done[row["input"]] = row
            if i % 500 == 0:
                print(f"{sid}: {i}/{len(todo)}", flush=True)
    summary = {**summarise_mp(sid, [done[j["name"]] for j in jobs], len(jobs)), "status_run": "done", "new_this_run": len(todo)}
    cs.write_atomic(out / "summary_mp.json", json.dumps(summary, indent=1))
    return summary


def main():
    if "--lmx-worker" in sys.argv:
        return lmx_worker_main()
    import convert_sources as cs
    ap = argparse.ArgumentParser()
    ap.add_argument("sid")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--retry-failed", action="store_true")
    ap.add_argument("--redo", action="store_true", help="convert every input again (after a converter fix); old rows kept as results_mp.before_redo.jsonl")
    a = ap.parse_args()
    print(json.dumps(run_source_mp(a.sid, cs.raw_dir_of(a.sid), ROOT / "data/converted" / a.sid, a.workers, a.retry_failed, a.redo), indent=1))


if __name__ == "__main__":
    main()
