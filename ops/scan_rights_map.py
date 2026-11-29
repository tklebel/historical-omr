"""Map every row of data/scans/imslp-library/manifest.jsonl to ONE exact rights statement (D-2026-11-29-d) and say if the file may enter a released set.
Adds three fields to each row: rights_class, rights_uri (the host's own URI where it gives one, else null), release ('yes', 'yes-imslp-claim', 'attribution', 'no', 'unclear').
Rule, per the host's own wording in `rights`:
  - an explicit CC Public Domain Mark URL (BSB, Karlsruhe, archive.org licenseurl)            -> PDM-1.0, release yes
  - an explicit CC0 URL (archive.org licenseurl)                                               -> CC0-1.0, release yes
  - 'Public Domain per IMSLP page' (the host gave no statement; the IMSLP page says Public Domain) -> IMSLP-page-PD-claim, release yes-imslp-claim (Manager D-2026-11-28-w)
  - CC BY 4.0                                                                                 -> CC-BY-4.0, release attribution (keep attribution; the manifest keeps the host's whole rights text)
  - CC BY-SA 4.0                                                                               -> CC-BY-SA-4.0, release no (share-alike, needs a legal look)
  - archive.org 'possible-copyright-status=NOT_IN_COPYRIGHT' (no jurisdiction given)           -> IA-NOT_IN_COPYRIGHT, unclear
  - archive.org 'possible-copyright-status=Public domain. The Library / BHL considers ...'    -> host-wording-PD-<library|BHL>, unclear (jurisdiction not stated)
  - Ball State 'No Copyright - United States'                                                 -> NoC-US-1.0, release no (US only, not worldwide public domain)
  - nc rows (non-commercial licences, kept in data/scans/imslp-library-nc/)                    -> their own class, release no
  - anything else                                                                              -> unclear
Writes the manifest atomically and prints counts per class. usage: python ops/scan_rights_map.py"""
import collections
import json
import os
import re
from pathlib import Path

M = Path(__file__).resolve().parent.parent / "data/scans/imslp-library/manifest.jsonl"


def classify(r):
    t = r.get("rights", "")
    if r.get("nc"):
        for key, cls in [("by-nc-sa/4.0", "CC-BY-NC-SA-4.0"), ("NoC-NC", "NoC-NC-1.0"), ("by-nc-nd/3.0", "CC-BY-NC-ND-3.0"), ("by-nc/4.0", "CC-BY-NC-4.0")]:
            if key in t:
                return cls, re.search(r"https?://\S+?(?=\s|\||$)", t).group(0) if "http" in t else None, "no"
        return "NC-other", None, "no"
    if "publicdomain/mark/1.0" in t:
        return "PDM-1.0", "https://creativecommons.org/publicdomain/mark/1.0/", "yes"
    if "publicdomain/zero/1.0" in t:
        return "CC0-1.0", "https://creativecommons.org/publicdomain/zero/1.0/", "yes"
    if t.startswith("Public Domain per IMSLP page"):
        return "IMSLP-page-PD-claim", None, "yes-imslp-claim"
    if "licenses/by/4.0" in t:
        return "CC-BY-4.0", "https://creativecommons.org/licenses/by/4.0/", "attribution"
    if "licenses/by-sa/4.0" in t:
        return "CC-BY-SA-4.0", "https://creativecommons.org/licenses/by-sa/4.0/", "no"
    if "possible-copyright-status=NOT_IN_COPYRIGHT" in t:
        return "IA-NOT_IN_COPYRIGHT", None, "unclear"
    if "possible-copyright-status=Public domain. The BHL" in t:
        return "host-wording-PD-BHL", None, "unclear"
    if "possible-copyright-status=Public domain. The Library" in t:
        return "host-wording-PD-library", None, "unclear"
    if "No Copyright – United States" in t:
        return "NoC-US-1.0", "http://rightsstatements.org/vocab/NoC-US/1.0/", "no"
    return "unclear-other", None, "unclear"


rows = [json.loads(line) for line in open(M)]
for r in rows:
    r["rights_class"], r["rights_uri"], r["release"] = classify(r)
tmp = M.with_suffix(".jsonl.new")
tmp.write_text("".join(json.dumps(r) + "\n" for r in rows))
os.replace(tmp, M)
by = collections.Counter((r["rights_class"], r["release"]) for r in rows)
for (c, rel), n in sorted(by.items(), key=lambda kv: -kv[1]):
    print(f"{n:6d}  {c:28s} release={rel}")
print(f"{len(rows)} rows; release yes/yes-imslp-claim/attribution: {sum(r['release'] in ('yes','yes-imslp-claim','attribution') for r in rows)}; unclear: {sum(r['release']=='unclear' for r in rows)}; no: {sum(r['release']=='no' for r in rows)}")
