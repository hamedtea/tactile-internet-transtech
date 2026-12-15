"""Descriptive statistics of a WoS sample."""
from __future__ import annotations

from collections import Counter

from . import references, wos


def doc_type(rec: dict) -> str:
    dt = rec.get("DT", "").lower()
    if "review" in dt:
        return "review"
    if rec.get("PT") == "C" or "proceedings" in dt:
        return "conference paper"
    if dt.startswith("article"):
        return "article"
    return "other"


def summary(records: dict[str, dict], index: references.ReferenceIndex) -> dict:
    years = [y for y in map(wos.year, records.values()) if y]
    all_refs = sum(len(wos.cited_references(r)) for r in records.values())
    distinct_outside = sum(1 for k in index.citation_counts() if not index.is_sample(k))
    return {
        "records": len(records),
        "document_types": dict(Counter(map(doc_type, records.values())).most_common()),
        "first_year": min(years), "last_year": max(years),
        "authors": len({a for r in records.values() for a in wos.split_list(r.get("AF", ""))}),
        "countries": len({c for r in records.values() for c in wos.countries(r)}),
        "times_cited_wos": sum(int(r.get("TC") or 0) for r in records.values()),
        "cited_references": all_refs,
        "distinct_outside_works": distinct_outside,
        "internal_citations": len(index.internal_citations()),
    }


def per_year(records: dict[str, dict], uts=None) -> Counter:
    uts = records.keys() if uts is None else uts
    return Counter(y for y in (wos.year(records[u]) for u in uts) if y)


def countries(records):
    return Counter(c for r in records.values() for c in wos.countries(r))


def authors(records):
    return Counter(a for r in records.values() for a in set(wos.authors(r)))


def journals(records):
    return Counter(r["SO"].title() for r in records.values()
                   if r.get("PT") == "J" and r.get("SO") and doc_type(r) != "conference paper")


def keywords(records, exclude=("tactile internet", "tactile internet (ti)")):
    return Counter(k for r in records.values() for k in set(wos.author_keywords(r)) if k not in exclude)


def most_cited(index: references.ReferenceIndex, n: int = 20) -> list[dict]:
    rows = []
    counts = [(k, c) for k, c in index.citation_counts().most_common(n + 5)
              if not index.is_anonymous(k)][:n]
    for key, c in counts:
        rows.append({"work": index.label_of(key), "key": key, "cited_by_sample_papers": c,
                     "in_sample": index.is_sample(key)})
    return rows
