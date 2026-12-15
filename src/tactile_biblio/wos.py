"""Read Web of Science tab-delimited exports ("Full Record and Cited References").

Each record is kept as a plain dict keyed by the two-letter WoS field tags
(TI title, AU authors, PY year, CR cited references, C1 addresses, ...).
"""
from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Iterable

csv.field_size_limit(10**9)

# WoS writes many US addresses as "City, ST 12345 USA" and UK nations separately.
_COUNTRY_FIXES = {
    "peoples r china": "China",
    "usa": "USA",
    "u arab emirates": "United Arab Emirates",
    "south korea": "South Korea",
    "rep of korea": "South Korea",
    "turkiye": "Turkey",
}


def load_records(paths: Iterable[str | Path]) -> dict[str, dict]:
    """Load one or more exports and de-duplicate by accession number (UT)."""
    records: dict[str, dict] = {}
    for path in paths:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)
            for row in reader:
                ut = (row.get("UT") or "").strip()
                if ut:
                    records.setdefault(ut, {k: (v or "").strip() for k, v in row.items() if k})
    return records


def year(rec: dict) -> int | None:
    """Publication year; early-access records without PY fall back to EA."""
    for field in ("PY", "EA"):
        m = re.search(r"(19|20)\d{2}", rec.get(field, ""))
        if m:
            return int(m.group(0))
    return None


def split_list(value: str) -> list[str]:
    return [p.strip() for p in value.split(";") if p.strip()]


def authors(rec: dict) -> list[str]:
    return split_list(rec.get("AU", ""))


def first_author_label(rec: dict) -> str:
    au = authors(rec)
    surname = au[0].split(",")[0].strip().title() if au else "Anon"
    return f"{surname} {rec.get('PY', '')}".strip()


def doi(rec: dict) -> str:
    return rec.get("DI", "").lower().strip()


def author_keywords(rec: dict) -> list[str]:
    return [k.lower() for k in split_list(rec.get("DE", ""))]


def cited_references(rec: dict) -> list[str]:
    return split_list(rec.get("CR", ""))


def countries(rec: dict) -> set[str]:
    """Countries of all author addresses in C1 (one count per paper)."""
    out: set[str] = set()
    c1 = rec.get("C1", "")
    # Addresses are separated by "; " and may start with "[Author; Author] ".
    c1 = re.sub(r"\[[^\]]*\]", "", c1)
    for addr in c1.split(";"):
        addr = addr.strip().rstrip(".")
        if not addr:
            continue
        last = addr.split(",")[-1].strip()
        key = last.lower()
        if key.endswith(" usa") or key == "usa":
            out.add("USA")
        else:
            out.add(_COUNTRY_FIXES.get(key, last.title()))
    return out


def text_for_matching(rec: dict, fields=("TI", "DE", "ID", "AB")) -> str:
    return " ".join(rec.get(f, "") for f in fields)
