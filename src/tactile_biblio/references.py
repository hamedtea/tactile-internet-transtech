"""Cited-reference parsing, keys and matching to sample papers.

A WoS cited reference looks like
    Fettweis GP, 2014, IEEE VEH TECHNOL MAG, V9, P64, DOI 10.1109/MVT.2013.2295069
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from . import wos

_DOI = re.compile(r"DOI\s+\[?\s*(10\.[^\s,\]]+)", re.I)


def parse(cr: str) -> dict:
    parts = [p.strip() for p in cr.split(",")]
    m = _DOI.search(cr)
    get = lambda i: parts[i] if len(parts) > i else ""
    return {
        "author": get(0),
        "year": get(1) if re.fullmatch(r"\d{4}", get(1)) else "",
        "source": get(2),
        "volume": get(3) if get(3).upper().startswith("V") else "",
        "page": next((p for p in parts[3:6] if p.upper().startswith("P")), ""),
        "doi": m.group(1).lower().rstrip(".") if m else "",
    }


def short_key(cr: str) -> str:
    """Author, year, source, volume and page, lower-cased."""
    p = parse(cr)
    return "|".join(p[k].lower() for k in ("author", "year", "source", "volume", "page"))


def coupling_key(cr: str) -> str:
    """Key used for bibliographic coupling: the first four comma fields."""
    return "|".join(x.strip().lower() for x in cr.split(",")[:4])


def label(cr: str) -> str:
    p = parse(cr)
    surname = re.split(r"[\s,]", p["author"].strip())[0].title() if p["author"] else "Anon"
    return f"{surname} {p['year']}".strip()


class ReferenceIndex:
    """Unifies variants of the same cited work and links them to sample papers.

    A cited work is identified by its DOI when one is given. References without
    a DOI are merged into a DOI when the same short key appears elsewhere with
    that DOI; otherwise the short key identifies the work.
    """

    def __init__(self, records: dict[str, dict]):
        self.records = records
        short_to_doi: dict[str, Counter] = defaultdict(Counter)
        for rec in records.values():
            for cr in wos.cited_references(rec):
                p = parse(cr)
                if p["doi"]:
                    short_to_doi[short_key(cr)][p["doi"]] += 1
        self._short_to_doi = {k: c.most_common(1)[0][0] for k, c in short_to_doi.items()}
        self.doi_to_ut = {wos.doi(r): ut for ut, r in records.items() if wos.doi(r)}

        self.labels: dict[str, Counter] = defaultdict(Counter)
        self.refs_of: dict[str, set[str]] = {}
        for ut, rec in records.items():
            keys = set()
            for cr in wos.cited_references(rec):
                k = self.key(cr)
                keys.add(k)
                self.labels[k][label(cr)] += 1
            self.refs_of[ut] = keys

    def key(self, cr: str) -> str:
        p = parse(cr)
        doi = p["doi"] or self._short_to_doi.get(short_key(cr), "")
        if doi:
            return "ut:" + self.doi_to_ut[doi] if doi in self.doi_to_ut else "doi:" + doi
        return "ref:" + short_key(cr)

    @staticmethod
    def is_anonymous(key: str) -> bool:
        return key.startswith("ref:[anonymous]") or key.startswith("ref:anonymous")

    def is_sample(self, key: str) -> bool:
        return key.startswith("ut:")

    def label_of(self, key: str) -> str:
        if self.is_sample(key):
            return wos.first_author_label(self.records[key[3:]])
        return self.labels[key].most_common(1)[0][0] if self.labels[key] else key

    def citation_counts(self) -> Counter:
        """How many sample papers cite each work (within-sample citations)."""
        c: Counter = Counter()
        for keys in self.refs_of.values():
            c.update(keys)
        return c

    def internal_citations(self) -> list[tuple[str, str]]:
        """(citing UT, cited UT) pairs between sample papers."""
        return [(ut, k[3:]) for ut, keys in self.refs_of.items() for k in keys
                if self.is_sample(k) and k[3:] != ut]
