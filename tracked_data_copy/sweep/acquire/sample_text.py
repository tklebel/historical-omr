"""Print an acquire sample as plain text, one blank-line block per score item, for the round-2 reader to quote from.
Each block: file name, format, title and composer lines as the encoding states them, then the first lines of the
encoding itself (kern, MEI, MusicXML, ABC, GABC, LilyPond, MuseScore) or, for PDFs and images, what the file says
about itself. A zip/tar sample gives one block per member (at most 60). With --counts it prints one JSON object of
counts instead (the advisory sample_check_cmd).

usage: python data/sweep/acquire/sample_text.py [--counts] SAMPLE
"""
import io
import json
import re
import sys
import tarfile
import zipfile
from pathlib import Path

MAX_MEMBERS = 60
BODY_LINES = 14
XML_TAGS = {"title": [r"<work-title>(.*?)</work-title>", r"<movement-title>(.*?)</movement-title>", r"<title[^>]*>(.*?)</title>"],
            "composer": [r'<creator type="composer">(.*?)</creator>', r'<persName[^>]*role="composer"[^>]*>(.*?)</persName>',
                         r"<composer[^>]*>(.*?)</composer>"]}


def fmt(name: str, data: bytes) -> str:
    head = data[:4000].decode("utf-8", "replace")
    if data[:4] == b"%PDF":
        return "pdf"
    if data[:4] == b"MThd":
        return "midi"
    if data[:8] == b"\x89PNG\r\n\x1a\n" or data[:3] == b"\xff\xd8\xff" or data[:4] in (b"II*\x00", b"MM\x00*"):
        return "image"
    if "**kern" in head or "**mens" in head or "**ekern" in head:
        return "kern"
    if "<mei" in head:
        return "mei"
    if "<score-partwise" in head or "<score-timewise" in head:
        return "musicxml"
    if "<museScore" in head:
        return "musescore"
    if re.search(r"^X:\s*\d+", head, re.M):
        return "abc"
    if re.search(r"^name:", head, re.M) and "%%" in head:
        return "gabc"
    if "\\version" in head or "\\score" in head or "\\relative" in head:
        return "lilypond"
    if "<html" in head.lower():
        return "html"
    return "other"


def tags(f: str, text: str) -> list[str]:
    out = []
    if f == "kern":
        out += [l for l in text.splitlines() if re.match(r"!!!(OTL|OTP|COM|CDT|SCT|PDT|ODT)", l)][:6]
    elif f in ("mei", "musicxml", "musescore", "html"):
        for k, pats in XML_TAGS.items():
            for p in pats:
                if m := re.search(p, text, re.S | re.I):
                    out.append(f"{k}: {re.sub(r'<[^>]+>|\s+', ' ', m.group(1)).strip()}")
                    break
        if f == "musescore":
            out += [f"{m.group(1)}: {m.group(2)}" for m in re.finditer(r'<metaTag name="(workTitle|composer)">(.*?)</metaTag>', text)]
    elif f == "abc":
        out += [l for l in text.splitlines() if re.match(r"[TCOAZ]:", l)][:6]
    elif f == "gabc":
        out += [l for l in text.splitlines() if re.match(r"(name|office-part|mode|book|transcriber):", l)][:6]
    elif f == "lilypond":
        out += [m.group(0) for m in re.finditer(r'(title|composer|opus)\s*=\s*"[^"]*"', text)][:6]
    return out


def pdf_info(data: bytes) -> list[str]:
    out = [f"{k}: {m.group(1).decode('latin-1')}" for k in ("Title", "Author", "Subject", "Creator")
           if (m := re.search(rb"/" + k.encode() + rb"\s*\(([^)]{1,200})\)", data))]
    out.append(f"pages: {len(re.findall(rb'/Type\s*/Page[^s]', data))}")
    return out


def blocks_of_text(name: str, f: str, text: str) -> list[str]:
    if f == "abc":   # one block per tune
        tunes = [t for t in re.split(r"\n(?=X:\s*\d+)", text) if t.strip().startswith("X:")]
        return [f"file: {name}\nformat: abc\n" + "\n".join(t.strip().splitlines()[:BODY_LINES]) for t in tunes]
    if f == "kern":   # several pieces in one file: a piece ends at its spine terminators (*- on every spine)
        pieces, cur = [], []
        for l in text.splitlines():
            cur.append(l)
            if l.strip() and all(t == "*-" for t in l.split("\t")):
                pieces.append("\n".join(cur))
                cur = []
        if len(pieces) > 1:
            return [b for p in pieces + ["\n".join(cur)] if "**" in p for b in blocks_of_text(name, f, p)]
    if f == "html":
        body = re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", text, flags=re.S | re.I)).strip()
        return [f"file: {name}\nformat: html\n" + "\n".join(tags(f, text)) + "\n" + body[i:i + 600]
                for i in range(0, min(len(body), 6000), 600)]
    lines = [l for l in text.splitlines() if l.strip() and not (f == "kern" and l.startswith("!"))]   # kern: the music, after the tags
    return [f"file: {name}\nformat: {f}\n" + "\n".join(tags(f, text)) + "\n" + "\n".join(lines[:BODY_LINES])]


def items(name: str, data: bytes):
    """(format, block) per score item in one file or archive."""
    if data[:2] == b"PK" and not name.endswith(".mxl"):
        z = zipfile.ZipFile(io.BytesIO(data))
        for m in [m for m in z.namelist() if not m.endswith("/")][:MAX_MEMBERS]:
            yield from items(m, z.read(m))
        return
    if data[:2] == b"PK":   # compressed MusicXML (.mxl): the score is the non-META-INF xml member
        z = zipfile.ZipFile(io.BytesIO(data))
        for m in [m for m in z.namelist() if m.endswith((".xml", ".musicxml")) and not m.startswith("META-INF")][:1]:
            yield from items(f"{name}:{m}", z.read(m))
        return
    try:
        t = tarfile.open(fileobj=io.BytesIO(data))
    except tarfile.TarError:
        t = None
    if t:
        for m in [m for m in t.getmembers() if m.isfile()][:MAX_MEMBERS]:
            yield from items(m.name, t.extractfile(m).read())
        return
    f = fmt(name, data)
    if f == "pdf":
        yield f, f"file: {name}\nformat: pdf\n" + "\n".join(pdf_info(data))
    elif f in ("midi", "image"):
        yield f, f"file: {name}\nformat: {f}\nbytes: {len(data)}"
    else:
        for b in blocks_of_text(name, f, data.decode("utf-8", "replace")):
            yield f, b


def main(argv):
    counts = argv[0] == "--counts"
    path = Path(argv[-1])
    got = list(items(path.name, path.read_bytes()))
    if counts:
        c = {"items": len(got)}
        for f, b in got:
            c[f] = c.get(f, 0) + 1
        c["with_title"] = sum(bool(re.search(r"^(title|!!!OTL|T:|name:|Title)", b, re.M | re.I)) for _, b in got)
        c["with_composer"] = sum(bool(re.search(r"^(composer|!!!COM|C:|Author)", b, re.M | re.I)) for _, b in got)
        print(json.dumps(c))
    else:
        print("\n\n".join(re.sub(r"\n\s*\n", "\n", b).strip() for _, b in got))


if __name__ == "__main__":
    main(sys.argv[1:])
