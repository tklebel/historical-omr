"""Probe step 3b/4: planted eval lines. 50 OLiMPiC-scanned eval pages (tuning and confirm; one system per page) chosen by md5(f"0{page_id}") order, among pages
whose ekern has >= 29 notes in every variant. Each page becomes one line per group, all through the builder's own label_system (MusicXML -> ekern):
  ident   the eval answer as it is (control: the chain must exclude it)
  p2      transposed up 2 semitones (music21 Score.transpose on the MusicXML, key signature follows)
  p7      transposed up 7 semitones (the same melody in another key)
  top     first part only (a re-arrangement: the accompaniment removed)
  half    rhythm halved: every duration token of the ekern n -> 2n (8th becomes 16th), time signature and bars untouched
  dbl     rhythm doubled: n -> n/2 where n is even (lines with an odd n are skipped for this group)
Output rows (ids "planted/<group>/<page>") appended to data/datasets/arrangement-leak-probe/planted_lines.jsonl and planted_report.json."""
import json, os, re, sys, tempfile, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT / "train"))
import render_lines as RL
SET = ROOT / "data/datasets/arrangement-leak-probe"
N = 50


def md5int(s): return int(hashlib.md5(s.encode()).hexdigest(), 16)


STEPS = "CDEFGAB"
NAT = [0, 2, 4, 5, 7, 9, 11]


def transpose_xml(xml: bytes, semis: int, dsteps: int) -> bytes:
    """Exact transposition of a MusicXML score: every <pitch> moves dsteps letter names and semis semitones (respelled), every <fifths> moves by 7*semis mod 12."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml)
    for p in root.iter("pitch"):
        step, octv = p.find("step").text, int(p.find("octave").text)
        alt = p.find("alter")
        midi = 12 * (octv + 1) + NAT[STEPS.index(step)] + (int(float(alt.text)) if alt is not None else 0) + semis
        i = STEPS.index(step) + dsteps
        ns, no = STEPS[i % 7], octv + i // 7
        a = midi - (12 * (no + 1) + NAT[i % 7])
        p.find("step").text, p.find("octave").text = ns, str(no)
        if a:
            if alt is None:
                alt = ET.SubElement(p, "alter"); p.remove(alt); p.insert(1, alt)
            alt.text = str(a)
        elif alt is not None:
            p.remove(alt)
    for f in root.iter("fifths"):
        k = int(f.text) + (7 * semis) % 12
        f.text = str(k - 12 if k > 6 else k)
    return ET.tostring(root, xml_declaration=True, encoding="utf-8")


def first_part_only(xml: bytes) -> bytes:
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml)
    parts = root.findall("part")
    keep = parts[0].get("id")
    for p in parts[1:]:
        root.remove(p)
    pl = root.find("part-list")
    for sp in pl.findall("score-part"):
        if sp.get("id") != keep:
            pl.remove(sp)
    return ET.tostring(root, xml_declaration=True, encoding="utf-8")


def rhythm(ekern: str, mode: str):
    out = []
    for line in ekern.split("\n"):
        if not line or line[0] in "*=!":
            out.append(line); continue
        fields = []
        for f in line.split("\t"):
            subs = []
            for s in f.split(" "):
                m = re.match(r"(\d+)(\.*)(.*)", s)
                if m:
                    n = int(m.group(1))
                    if mode == "half": n *= 2
                    elif n % 2 == 0: n //= 2
                    else: return None
                    s = f"{n}{m.group(2)}{m.group(3)}"
                subs.append(s)
            fields.append(" ".join(subs))
        out.append("\t".join(fields))
    return "\n".join(out)


def main():
    pages = []
    for l in open(ROOT / "data/eval/olimpic-scanned/manifest.jsonl"):
        r = json.loads(l); pages.append((md5int("0" + r["page_id"]), r))
    pages.sort(key=lambda x: x[0])
    rows, tried, rejected = [], 0, {}
    work = Path(tempfile.mkdtemp(prefix="plant-", dir=str(OUT)))
    for _, r in pages:
        if len({x["page"] for x in rows}) >= N: break
        tried += 1
        xml = Path(r["gt"]).read_bytes()
        variants = {"ident": xml, "p2": transpose_xml(xml, 2, 1), "p7": transpose_xml(xml, 7, 4)}
        if xml.count(b"<score-part ") > 1:
            variants["top"] = first_part_only(xml)
        eks = {}
        for g, xb in variants.items():
            ek, _, why = RL.label_system(xb, False, work)
            eks[g] = ek
        if eks["ident"] is None or RL.note_count(eks["ident"]) < 29:
            rejected["ident missing or < 29 notes"] = rejected.get("ident missing or < 29 notes", 0) + 1; continue
        eks["half"] = rhythm(eks["ident"], "half"); eks["dbl"] = rhythm(eks["ident"], "dbl")
        for g, ek in eks.items():
            if ek is None or (g == "top" and RL.note_count(ek) < 29): continue
            rows.append({"id": f"planted/{g}/{r['page_id']}", "page": r["page_id"], "group": g, "score": r["page_id"], "ekern": ek})
    SET.mkdir(exist_ok=True)
    with open(SET / "planted_lines.jsonl", "w") as f:
        for x in rows: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    rep = {"pages_tried": tried, "pages_used": len({x["page"] for x in rows}), "rows_by_group": {g: sum(x["group"] == g for x in rows) for g in ("ident", "p2", "p7", "top", "half", "dbl")}, "rejected": rejected}
    (SET / "planted_report.json").write_text(json.dumps(rep, indent=1)); print(json.dumps(rep))
    # one worked example for the report
    ex = [x for x in rows if x["page"] == rows[0]["page"]]
    (OUT / "planted_example.txt").write_text("\n\n".join(f"== {x['id']}\n{x['ekern']}" for x in ex if x["group"] in ("ident", "p2", "half")))
main()
