"""Run the whole analysis: tables, figures and a summary."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from . import descriptive as D
from . import figures as F
from . import networks as N
from . import references, topics, wos


def _write_csv(path: Path, rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _counter_rows(counter, key, value="records", n=None):
    return [{key: k, value: v} for k, v in counter.most_common(n)]


def run(inputs, out="results", config="config/topics.yaml", cocitation_resolution=0.8,
        coupling_resolution=0.6, coupling_seed=46, figures=True):
    out = Path(out)
    tab, fig = out / "tables", out / "figures"
    cfg = topics.load_config(config)

    records = wos.load_records(inputs)
    index = references.ReferenceIndex(records)
    summary = {"sample": D.summary(records, index)}

    # Descriptive tables
    years = D.per_year(records)
    _write_csv(tab / "records_per_year.csv",
               [{"year": y, "records": years[y]} for y in sorted(years)])
    for name, counter, key in [("countries", D.countries(records), "country"),
                               ("authors", D.authors(records), "author"),
                               ("journals", D.journals(records), "journal"),
                               ("keywords", D.keywords(records), "keyword")]:
        _write_csv(tab / f"{name}.csv", _counter_rows(counter, key))
    cited = D.most_cited(index, 50)
    _write_csv(tab / "most_cited_works.csv", cited)

    # Networks
    cg, cgroups = N.cocitation(index, resolution=cocitation_resolution)
    _write_csv(tab / "cocitation_nodes.csv", [
        {"work": cg.nodes[k]["label"], "key": k, "cited_by": cg.nodes[k]["citations"],
         "in_sample": cg.nodes[k]["sample"],
         "group": next(i for i, c in enumerate(cgroups, 1) if k in c)} for k in cg])
    _write_csv(tab / "cocitation_groups.csv", N.describe_groups(records, cgroups))
    tl = N.timeline(index, cg.nodes)
    bg, bgroups = N.coupling(records, resolution=coupling_resolution, seed=coupling_seed)
    _write_csv(tab / "coupling_nodes.csv", [
        {"paper": bg.nodes[u]["label"], "ut": u, "title": records[u].get("TI", ""),
         "year": bg.nodes[u]["year"], "front": next(i for i, c in enumerate(bgroups, 1) if u in c)}
        for u in bg])
    _write_csv(tab / "coupling_fronts.csv", N.describe_groups(records, bgroups))
    summary["cocitation"] = {"works": cg.number_of_nodes(), "links": cg.number_of_edges(),
                             "sample_papers": sum(cg.nodes[k]["sample"] for k in cg),
                             "group_sizes": [len(c) for c in cgroups]}
    summary["timeline"] = {"papers": tl.number_of_nodes(), "citations": tl.number_of_edges()}
    summary["coupling"] = {"papers": bg.number_of_nodes(), "links": bg.number_of_edges(),
                           "front_sizes": [len(c) for c in bgroups]}

    # Industry / teleoperation subset and keyword counts
    sub = topics.subset(records, cfg)
    sel = sub["selected"]
    summary["subset"] = {k: len(v) for k, v in sub.items()}
    _write_csv(tab / "subset_records.csv", [
        {"ut": u, "year": wos.year(records[u]), "industry": u in sub["industry"],
         "teleoperation": u in sub["teleoperation"], "title": records[u].get("TI", "")}
        for u in sorted(sel)])
    topic_counts = topics.count_terms(records, sel, cfg["topics"], cfg["fields"])
    group_counts = topics.count_terms(records, sel, cfg["groups"], cfg["fields"])
    research = topics.count_terms(records, sel, cfg["research_topics"], cfg["fields"])
    _write_csv(tab / "subset_topics.csv", [{"topic": k, "records": v} for k, v in topic_counts.items()])
    _write_csv(tab / "affected_groups.csv", [
        {"group": k, "records": v, "share": round(v / len(sel), 4),
         "position": cfg["groups"][k]["position"]} for k, v in group_counts.items()])
    rt = [{"topic": k, "count": v, "share": round(v / len(sel), 4),
           "category": cfg["research_topics"][k]["category"],
           "importance": cfg["research_topics"][k]["importance"]} for k, v in research.items()]
    _write_csv(tab / "research_attention.csv", rt)

    (out).mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=2))

    if figures:
        y0, y1 = 2014, max(y for y in years if y <= 2026)
        F.per_year({y: years[y] for y in years if y0 <= y <= y1}, fig, "records_per_year")
        F.hbar(D.countries(records).most_common(12), fig, "countries", "Sample papers")
        F.hbar(D.authors(records).most_common(10), fig, "authors", "Sample papers")
        F.hbar(D.journals(records).most_common(10), fig, "journals", "Sample papers")
        F.hbar(D.keywords(records).most_common(15), fig, "keywords", "Records using the keyword")
        F.hbar([(r["work"], r["cited_by_sample_papers"]) for r in cited[:12]], fig,
               "most_cited_works", "Cited by sample papers",
               colours=[F.ACCENT if r["in_sample"] else F.NEUTRAL for r in cited[:12]],
               legend=[("Sample paper", F.ACCENT), ("Outside reference", F.NEUTRAL)])
        F.network(cg, cgroups, fig, "cocitation_network",
                  size_attr=lambda n: cg.nodes[n]["citations"],
                  shapes=lambda n: "o" if cg.nodes[n]["sample"] else "D",
                  group_names=[f"Group {i}" for i in range(1, 9)])
        F.timeline(tl, fig, "citation_timeline")
        strength = {u: sum(d["count"] for *_, d in bg.edges(u, data=True)) for u in bg}
        names = cfg.get("group_names", {}).get("coupling") or [f"Front {i}" for i in range(1, 9)]
        F.network(bg, bgroups, fig, "bibliographic_coupling", size_attr=strength.get,
                  group_names=names)
        F.per_year(D.per_year(records, sub["period"]), fig, "industrial_per_year",
                   subset_counts=D.per_year(records, sel))
        F.hbar(sorted(topic_counts.items(), key=lambda t: -t[1]), fig, "subset_topics",
               f"Records among the {len(sel)} on industry or teleoperation",
               highlight={max(topic_counts, key=topic_counts.get)})
        items = sorted(group_counts.items(), key=lambda t: -t[1])
        F.hbar([(k, 100 * v / len(sel)) for k, v in items], fig, "affected_groups",
               f"Share of the {len(sel)} records that mention the group (%)",
               colours=[F.POSITION_COLOURS[cfg["groups"][k]["position"]] for k, _ in items],
               fmt="{:.1f}%",
               legend=[("Mainly benefit", F.POSITION_COLOURS["benefit"]),
                       ("Mixed", F.POSITION_COLOURS["mixed"]),
                       ("Mainly at risk", F.POSITION_COLOURS["risk"])])
        F.attention_vs_importance(rt, len(sel), fig, "research_attention")
    return summary


def main(argv=None):
    p = argparse.ArgumentParser(description="Citation analysis of Web of Science exports.")
    p.add_argument("inputs", nargs="+", help="WoS tab-delimited export files")
    p.add_argument("--out", default="results")
    p.add_argument("--config", default="config/topics.yaml")
    p.add_argument("--cocitation-resolution", type=float, default=0.8)
    p.add_argument("--coupling-resolution", type=float, default=0.6)
    p.add_argument("--coupling-seed", type=int, default=46)
    p.add_argument("--no-figures", action="store_true")
    a = p.parse_args(argv)
    s = run(a.inputs, a.out, a.config, a.cocitation_resolution, a.coupling_resolution,
            a.coupling_seed, not a.no_figures)
    print(json.dumps(s, indent=2))


if __name__ == "__main__":
    main()
