"""Split the 469 pianoform pages of PRAIG/SMB by WORK GROUP into a real-scan fine-tune set (ft) and dev2 (evaluation), written BEFORE any training (Manager 2026-11-24, D-2026-11-24-ak).
Work group = original_score with the movement suffix removed (beethoven/sonata11_3 and sonata11_1 are one group; Mozart/Scarlatti/Joplin names are checked in the printout), so no sibling
movement of a work crosses the split. Groups are shuffled with Random(11) and go to ft until ft has about half of the pianoform pages; the rest is dev2.
Output data/firewall/smb_split_1124.json: {seed, rule, ft_groups, dev2_groups, ft_works, dev2_works, ft_pages, dev2_pages (file_name lists), counts, sha256 of the lists}.
usage: python ops/smb_split.py   (read-only on the data; writes only the json; refuses to overwrite an existing split)"""
import collections, glob, hashlib, json, random, re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
OUT = R / "data/firewall/smb_split_1124.json"
if OUT.exists():
    sys.exit(f"{OUT} exists: the split is written once, before training; not overwritten")
meta = Path(glob.glob(str(R / "data/raw/hf/PRAIG__SMB@*/metadata.jsonl"))[0])
rows = [json.loads(l) for l in meta.read_text().splitlines()]
piano = [r for r in rows if r["page_texture"] == "Pianoform"]   # the page type field of the SMB metadata (README: Pianoform 469, Monophonic 115, Quartet 79, PianoAndVoice 12, Other 10)
print("pianoform pages", len(piano), "of", len(rows)); assert len(piano) == 469, len(piano)
group = lambda w: re.sub(r"_\d+$", "", w)
by = collections.defaultdict(list)
for r in piano:
    by[group(r["original_score"])].append(r)
groups = sorted(by)
random.Random(11).shuffle(groups)
ft, dev, nft = [], [], 0
for g in groups:
    if nft < len(piano) / 2:
        ft.append(g); nft += len(by[g])
    else:
        dev.append(g)
works = lambda gs: sorted({r["original_score"] for g in gs for r in by[g]})
pages = lambda gs: sorted(r["file_name"] for g in gs for r in by[g])
out = {"seed": 11, "rule": "group = original_score minus trailing _<movement>; groups shuffled Random(11); ft gets groups until about half of the pianoform pages", "source": str(meta.relative_to(R)),
       "ft_groups": sorted(ft), "dev2_groups": sorted(dev), "ft_works": works(ft), "dev2_works": works(dev), "ft_pages": pages(ft), "dev2_pages": pages(dev)}
out["counts"] = {k: len(out[k]) for k in ("ft_groups", "dev2_groups", "ft_works", "dev2_works", "ft_pages", "dev2_pages")}
out["sha256"] = hashlib.sha256(json.dumps([out["ft_pages"], out["dev2_pages"]]).encode()).hexdigest()
assert not set(out["ft_groups"]) & set(out["dev2_groups"]) and not set(out["ft_pages"]) & set(out["dev2_pages"])
assert not {group(w) for w in out["ft_works"]} & {group(w) for w in out["dev2_works"]}
OUT.write_text(json.dumps(out, indent=1) + "\n")
print(out["counts"], out["sha256"][:12])
print("composers ft", collections.Counter(w.split("/")[0] for w in out["ft_works"]).most_common(6), "| dev2", collections.Counter(w.split("/")[0] for w in out["dev2_works"]).most_common(6))
print("groups with several works:", sum(1 for g in groups if len({r["original_score"] for r in by[g]}) > 1))
