"""Co-citation network, citation timeline and bibliographic coupling."""
from __future__ import annotations

import itertools
from collections import Counter, defaultdict

import networkx as nx

from . import references, wos


def _top_k_graph(candidates: dict[str, list[tuple]], k: int) -> nx.Graph:
    """Keep each node's k strongest links (a link survives if either end keeps it)."""
    g = nx.Graph()
    for a in sorted(candidates):
        links = candidates[a]
        for w, b, n in sorted(links, key=lambda t: (-t[0], t[1]))[:k]:
            g.add_edge(a, b, weight=w, count=n)
    return g


def communities(g: nx.Graph, resolution: float = 1.0, seed: int = 0) -> list[set]:
    comms = nx.algorithms.community.louvain_communities(
        g, weight="weight", resolution=resolution, seed=seed)
    return sorted(comms, key=lambda c: (-len(c), min(c)))


def cocitation(index: references.ReferenceIndex, min_citations: int = 6,
               top_k: int = 4, min_cocitations: int = 2,
               resolution: float = 0.6, seed: int = 0):
    """Works cited together by sample papers.

    Nodes: works cited by at least `min_citations` sample papers.
    Links: each work keeps the `top_k` works it is most often co-cited with
    (at least `min_cocitations` times). Links are weighted by association
    strength, co-citations / (c_i * c_j), which the Louvain grouping uses.
    """
    cites = index.citation_counts()
    core = {k for k, n in cites.items() if n >= min_citations and not index.is_anonymous(k)}
    cooc: Counter = Counter()
    for keys in index.refs_of.values():
        cooc.update(itertools.combinations(sorted(keys & core), 2))
    cand: dict[str, list] = defaultdict(list)
    for (a, b), n in cooc.items():
        if n >= min_cocitations:
            cand[a].append((n, b, n))
            cand[b].append((n, a, n))
    g = _top_k_graph(cand, top_k)
    for a, b, d in g.edges(data=True):
        d["weight"] = d["count"] / (cites[a] * cites[b])
    for k in g.nodes:
        g.nodes[k].update(citations=cites[k], label=index.label_of(k),
                          sample=index.is_sample(k))
    return g, communities(g, resolution, seed)


def timeline(index: references.ReferenceIndex, core_nodes) -> nx.DiGraph:
    """Sample papers in the co-citation core, with citations between them."""
    uts = {k[3:] for k in core_nodes if index.is_sample(k)}
    d = nx.DiGraph()
    for ut in uts:
        rec = index.records[ut]
        d.add_node(ut, year=wos.year(rec), label=wos.first_author_label(rec),
                   citations=index.citation_counts()["ut:" + ut])
    for a, b in index.internal_citations():
        if a in uts and b in uts:
            d.add_edge(a, b)
    return d


def coupling(records: dict[str, dict], from_year: int = 2022, min_shared: int = 3,
             top_k: int = 3, resolution: float = 0.6, seed: int = 46):
    """Papers linked by shared references (largest connected component).

    Strength is shared / sqrt(len(refs_a) * len(refs_b)); each paper keeps its
    `top_k` strongest partners with at least `min_shared` shared references.
    """
    refs = {}
    for ut, rec in records.items():
        y = wos.year(rec)
        if y is None or y < from_year:
            continue
        keys = {references.coupling_key(c) for c in wos.cited_references(rec)}
        if keys:
            refs[ut] = keys
    cand: dict[str, list] = defaultdict(list)
    for a, b in itertools.combinations(sorted(refs), 2):
        n = len(refs[a] & refs[b])
        if n >= min_shared:
            w = n / (len(refs[a]) * len(refs[b])) ** 0.5
            cand[a].append((w, b, n))
            cand[b].append((w, a, n))
    g = _top_k_graph(cand, top_k)
    g = g.subgraph(max(nx.connected_components(g), key=len)).copy()
    for ut in g:
        g.nodes[ut].update(label=wos.first_author_label(records[ut]), year=wos.year(records[ut]))
    return g, communities(g, resolution, seed)


def describe_groups(records: dict[str, dict], groups: list[set], n_keywords: int = 6,
                    exclude=("tactile internet", "tactile internet (ti)")) -> list[dict]:
    """Most frequent author keywords per group, to help name the groups."""
    out = []
    for i, g in enumerate(groups, 1):
        kw: Counter = Counter()
        for ut in g:
            ut = ut[3:] if ut.startswith("ut:") else ut
            if ut in records:
                kw.update(k for k in wos.author_keywords(records[ut]) if k not in exclude)
        out.append({"group": i, "size": len(g),
                    "top_keywords": "; ".join(k for k, _ in kw.most_common(n_keywords))})
    return out
