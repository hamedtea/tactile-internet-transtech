"""Keyword matching: the industry/teleoperation subset, topics and groups."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from . import wos


def load_config(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def compile_terms(terms: list[str]) -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(terms) + r")\b", re.I)


def subset(records: dict[str, dict], cfg: dict) -> dict:
    """Split records in the period into industry, teleoperation and both."""
    y0, y1 = cfg["years"]
    ind = compile_terms(cfg["subset"]["industry"])
    tel = compile_terms(cfg["subset"]["teleoperation"])
    period, flags = [], {}
    for ut, rec in records.items():
        y = wos.year(rec)
        if y is None or not (y0 <= y <= y1):
            continue
        period.append(ut)
        text = wos.text_for_matching(rec, cfg["fields"])
        flags[ut] = (bool(ind.search(text)), bool(tel.search(text)))
    sel = [u for u in period if any(flags[u])]
    return {
        "period": period,
        "industry": [u for u in period if flags[u][0]],
        "teleoperation": [u for u in period if flags[u][1]],
        "both": [u for u in period if all(flags[u])],
        "selected": sel,
    }


def count_terms(records: dict[str, dict], uts: list[str], spec: dict, fields) -> dict[str, int]:
    """Number of records whose text matches each entry of `spec`.

    `spec` maps a name to a list of terms, or to a dict with a `terms` list.
    """
    out = {}
    for name, entry in spec.items():
        terms = entry["terms"] if isinstance(entry, dict) else entry
        pat = compile_terms(terms)
        out[name] = sum(1 for u in uts if pat.search(wos.text_for_matching(records[u], fields)))
    return out
