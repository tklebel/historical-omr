"""Which libraries, in which country, hold DIGITISED music of which kind - from RISM's open monthly export.

For every RISM source record with an 856 link marked "Digitized" (or any 856 to a non-catalogue host), take the
holding library from 852 (siglum, whose prefix is the country, and name), the kind of source from 593 (print /
manuscript / libretto), the genre from 650 and 240, the date from 260 and the extent from 300 ("score: 12f.",
"64 p."). Group by library. This is the evidence the coverage grid is filled from, cell by cell, without asking a
language model to remember libraries.

usage: python registry/rism_holders.py data/raw/rism/source-2026-10-01.xml.gz
       -> registry/sweep/rism_holders.jsonl (one line per holding library) + summary line
"""
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree.ElementTree import iterparse

ROOT = Path(__file__).resolve().parent.parent
M = "{http://www.loc.gov/MARC21/slim}"
# RISM sigla use vehicle-registration style prefixes; ISO 3166 alpha-2 where they differ
SIGLUM_COUNTRY = {"D": "DE", "A": "AT", "I": "IT", "F": "FR", "E": "ES", "P": "PT", "S": "SE", "N": "NO", "DK": "DK",
                  "NL": "NL", "B": "BE", "H": "HU", "PL": "PL", "CZ": "CZ", "SK": "SK", "SI": "SI", "HR": "HR",
                  "RUS": "RU", "LT": "LT", "LV": "LV", "EV": "EE", "EST": "EE", "SF": "FI", "FIN": "FI", "IRL": "IE",
                  "GB": "GB", "L": "LU", "M": "MT", "MC": "MC", "J": "JP", "AUS": "AU", "NZ": "NZ", "CDN": "CA",
                  "MEX": "MX", "BR": "BR", "RA": "AR", "RCH": "CL", "CO": "CO", "PE": "PE", "C": "CU", "YV": "VE",
                  "GCA": "GT", "US": "US", "USA": "US", "ZA": "ZA", "IL": "IL", "TR": "TR", "GR": "GR", "RO": "RO",
                  "BG": "BG", "SRB": "RS", "YU": "RS", "BIH": "BA", "MK": "MK", "AL": "AL", "UA": "UA", "BY": "BY",
                  "V": "VA", "FL": "LI", "AND": "AD", "RSM": "SM", "CH": "CH", "ROK": "KR", "ROC": "TW", "CN": "CN",
                  "IND": "IN", "ET": "EG", "ROU": "UY", "BOL": "BO", "EC": "EC", "PY": "PY", "CR": "CR", "PA": "PA",
                  "DOM": "DO", "PR": "PR", "MA": "MA", "IS": "IS", "UZ": "UZ", "GE": "GE", "AM": "AM", "AZ": "AZ",
                  "KZ": "KZ", "MD": "MD", "CY": "CY", "PH": "PH", "RI": "ID", "SGP": "SG", "T": "TH", "VN": "VN"}
CHANT = re.compile(r"antiphon|gradual|hymn|chant|office|psalm|responsor|sequence|introit|missal|breviar|kyriale|lamentation", re.I)
TABLATURE = re.compile(r"tablature|tabulatur|intavolatura", re.I)
FOLK = re.compile(r"folk|volkslied|traditional", re.I)
BAND = re.compile(r"march|militär|military|harmoniemusik|band", re.I)
CATALOGUE_HOSTS = ("wasserzeichen", "opac.", "catalog", "katalog", "kalliope")


def sub(df, code):
    return [sf.text or "" for sf in df.iter(M + "subfield") if sf.get("code") == code]


def pages(extent: str) -> int | None:
    """'score: 12f.' -> 24, '64 p.' -> 64, '2 parts' -> None (unknown pages)."""
    n = 0
    for num, unit in re.findall(r"(\d+)\s*(f|p|ff|S|Bl)\b\.?", extent):
        n += int(num) * (2 if unit in ("f", "ff", "Bl") else 1)
    return n or None


def kinds(src_type: str, content_type: str, genres: str, year: int | None, extent: str) -> set[str]:
    out = set()
    if "libretto" in content_type.lower() or "libretto" in src_type.lower():
        out.add("opera_libretti_scores")
    if "print" in src_type.lower():
        out.add("printed_scores")
        if year and year < 1650:
            out.add("early_printed_partbooks")
    if "manuscript" in src_type.lower():
        out.add("manuscripts")
    if CHANT.search(genres):
        out.add("chant_liturgical")
    if TABLATURE.search(genres + " " + extent + " " + src_type):
        out.add("tablature")
    if FOLK.search(genres):
        out.add("folk_ethnographic")
    if BAND.search(genres):
        out.add("band_military")
    if re.search(r"opera|singspiel|oper\b", genres, re.I):
        out.add("opera_libretti_scores")
    return out


def main(dump: Path):
    libs: dict[str, dict] = defaultdict(lambda: {"sources": 0, "kinds": Counter(), "hosts": Counter(), "pages": 0,
                                                  "pages_known": 0})
    n_records = n_digitised = 0
    with gzip.open(dump) as f:
        for _, el in iterparse(f):
            if el.tag != M + "record":
                continue
            n_records += 1
            fields = defaultdict(list)
            for df in el.iter(M + "datafield"):
                fields[df.get("tag")].append(df)
            links = [(u.strip(), " ".join(sub(df, "x"))) for df in fields["856"] for u in sub(df, "u")]
            links = [(u, x) for u, x in links if "digitized" in x.lower()
                     or not any(c in urlsplit(u).netloc.lower() for c in CATALOGUE_HOSTS)]
            if not links or not fields["852"]:
                el.clear()
                continue
            n_digitised += 1
            siglum = (sub(fields["852"][0], "a") or [""])[0]
            name = (sub(fields["852"][0], "e") or [""])[0]
            src_type = " ".join(t for df in fields["593"] for t in sub(df, "a"))
            content_type = " ".join(t for df in fields["593"] for t in sub(df, "b"))
            genres = " ".join(t for df in fields["650"] + fields["240"] for t in sub(df, "a"))
            years = [int(y) for df in fields["260"] for t in sub(df, "c") for y in re.findall(r"\b(1[0-9]{3})\b", t)]
            extent = " ".join(t for df in fields["300"] for t in sub(df, "a"))
            lib = libs[siglum]
            lib["name"] = lib.get("name") or name
            lib["sources"] += 1
            lib["kinds"].update(kinds(src_type, content_type, genres, min(years) if years else None, extent))
            lib["hosts"].update({urlsplit(u).netloc.lower().removeprefix("www.") for u, _ in links})
            p = pages(extent)
            if p:
                lib["pages"] += p
                lib["pages_known"] += 1
            el.clear()
    rows = []
    for siglum, lib in sorted(libs.items(), key=lambda kv: -kv[1]["sources"]):
        prefix = siglum.split("-")[0]
        rows.append({"siglum": siglum, "country": SIGLUM_COUNTRY.get(prefix), "name": lib["name"],
                     "digitised_sources": lib["sources"], "kinds": dict(lib["kinds"]), "hosts": dict(lib["hosts"].most_common(5)),
                     "pages_from_extent": lib["pages"], "sources_with_extent": lib["pages_known"],
                     "est_pages": round(lib["pages"] / lib["pages_known"] * lib["sources"]) if lib["pages_known"] else None})
    out = ROOT / "registry" / "sweep" / "rism_holders.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    unmapped = Counter(r["siglum"].split("-")[0] for r in rows if r["country"] is None)
    print(json.dumps({"records": n_records, "digitised_records": n_digitised, "libraries": len(rows),
                      "countries": len({r["country"] for r in rows if r["country"]}),
                      "unmapped_prefixes": dict(unmapped.most_common(15))}))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
