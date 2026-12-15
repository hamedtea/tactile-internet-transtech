"""Figures (PNG and PDF) with large, readable labels."""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402

INK, MUTED, GRID = "#14232B", "#5E6E77", "#E3E6E8"
ACCENT, NEUTRAL = "#2A78D6", "#C2C2B6"
GROUP_COLOURS = ["#2A78D6", "#EB6834", "#6250D6", "#D39A00", "#1BAF7A",
                 "#008300", "#E87BA4", "#E34948"]
OTHER = "#9AA1AB"
POSITION_COLOURS = {"benefit": "#1BAF7A", "mixed": "#EBA000", "risk": "#E34948"}
CATEGORY_COLOURS = {"Technical": "#2A78D6", "Economic": "#EBA000",
                    "Human and trust": "#6250D6", "Societal and governance": "#E34948"}

plt.rcParams.update({
    "font.family": ["Inter", "DejaVu Sans"], "font.size": 14,
    "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED,
    "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "savefig.dpi": 200, "savefig.bbox": "tight", "savefig.facecolor": "white",
})


def _save(fig, out: Path, name: str):
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(out / f"{name}.{ext}")
    plt.close(fig)


def _adjust(texts, ax):
    try:
        from adjustText import adjust_text
        adjust_text(texts, ax=ax, expand=(1.1, 1.3),
                    arrowprops=dict(arrowstyle="-", color="#7A8A93", lw=0.6))
    except ImportError:
        pass


def hbar(items, out, name, xlabel, highlight=None, colours=None, fmt="{:.0f}",
         legend=None):
    """Horizontal bars, largest on top. items: list of (label, value)."""
    labels = [a for a, _ in items][::-1]
    values = [b for _, b in items][::-1]
    if colours is None:
        colours = [ACCENT if (highlight and lab in highlight) else NEUTRAL for lab in labels]
    else:
        colours = colours[::-1]
    fig, ax = plt.subplots(figsize=(10, 0.48 * len(items) + 1.2))
    ax.barh(labels, values, color=colours, height=0.68)
    vmax = max(values) if values else 1
    for i, v in enumerate(values):
        ax.text(v + vmax * 0.01, i, fmt.format(v) if v else "0 records", va="center",
                fontsize=13, color=INK)
    ax.set_xlabel(xlabel, fontsize=13)
    ax.set_xlim(0, vmax * 1.12)
    ax.spines["left"].set_color(GRID)
    ax.tick_params(axis="y", length=0, labelsize=14)
    ax.tick_params(axis="x", labelsize=12)
    if legend:
        ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, label=l) for l, c in legend],
                  frameon=False, fontsize=12, loc="lower right")
    _save(fig, out, name)


def per_year(counts, out, name, subset_counts=None, years=None, note=None):
    years = years or sorted(counts)
    fig, ax = plt.subplots(figsize=(11, 5))
    total = [counts.get(y, 0) for y in years]
    ax.bar(years, total, color=NEUTRAL, width=0.72, label="All records")
    if subset_counts is not None:
        sub = [subset_counts.get(y, 0) for y in years]
        ax.bar(years, sub, color=ACCENT, width=0.72, label="Industry or teleoperation")
        for y, t, s in zip(years, total, sub):
            if t:
                ax.text(y, t + max(total) * 0.015, f"{100 * s / t:.0f}%", ha="center",
                        fontsize=11, color=MUTED)
        ax.legend(frameon=False, fontsize=12, loc="upper left")
    else:
        for y, t in zip(years, total):
            ax.text(y, t + max(total) * 0.015, str(t), ha="center", fontsize=11, color=MUTED)
    ax.set_xticks(years)
    ax.set_xticklabels([str(y) for y in years], rotation=0, fontsize=12)
    ax.set_ylabel("Records", fontsize=13)
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    if note:
        ax.set_title(note, fontsize=12, color=MUTED, loc="left")
    _save(fig, out, name)


def _layout(g: nx.Graph, seed: int = 3):
    h = g.copy()
    for _, _, d in h.edges(data=True):
        d["dist"] = 1.0 / math.sqrt(d["weight"] / max(x["weight"] for *_, x in g.edges(data=True)))
    pos = nx.kamada_kawai_layout(h, weight="dist")
    return nx.spring_layout(h, pos=pos, weight="weight", iterations=40, seed=seed, k=0.09)


def network(g: nx.Graph, groups, out, name, size_attr, n_labels=14, shapes=None,
            group_names=None):
    """Draw a grouped network; the eight largest groups get colours."""
    grp = {}
    for i, c in enumerate(groups):
        for n in c:
            grp[n] = i if i < len(GROUP_COLOURS) else None
    pos = _layout(g)
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.axis("off")
    for a, b in g.edges():
        ax.plot(*zip(pos[a], pos[b]), color="#C9CCD1", lw=0.6, zorder=1)
    size = {n: size_attr(n) for n in g}
    mx = max(size.values())
    for marker in ("o", "D"):
        nodes = [n for n in g if (shapes(n) if shapes else "o") == marker]
        if not nodes:
            continue
        ax.scatter([pos[n][0] for n in nodes], [pos[n][1] for n in nodes],
                   s=[25 + 330 * size[n] / mx for n in nodes], marker=marker,
                   c=[GROUP_COLOURS[grp[n]] if grp.get(n) is not None else OTHER for n in nodes],
                   edgecolors="white", linewidths=0.8, zorder=3)
    seen, top = set(), []
    for n in sorted(g, key=lambda n: -size[n]):
        lab = g.nodes[n].get("label", str(n))
        if lab not in seen:
            seen.add(lab)
            top.append(n)
        if len(top) == n_labels:
            break
    texts = [ax.text(pos[n][0], pos[n][1], g.nodes[n].get("label", str(n)), fontsize=14,
                     color=INK, ha="center", va="bottom", zorder=5,
                     path_effects=[pe.withStroke(linewidth=4, foreground="white")]) for n in top]
    _adjust(texts, ax)
    if group_names:
        handles = [plt.Line2D([], [], marker="o", ls="", color=GROUP_COLOURS[i], markersize=10,
                              label=f"{nm} ({len(groups[i])})")
                   for i, nm in enumerate(group_names[:len(GROUP_COLOURS)]) if i < len(groups)]
        ax.legend(handles=handles, frameon=False, fontsize=12, loc="upper left",
                  bbox_to_anchor=(1.0, 1.0))
    _save(fig, out, name)


def timeline(d: nx.DiGraph, out, name, n_labels=12):
    import random
    rnd = random.Random(1)
    pos = {}
    for n, a in d.nodes(data=True):
        pos[n] = (a["year"] + rnd.uniform(-0.3, 0.3), math.log10(a["citations"] + 1))
    fig, ax = plt.subplots(figsize=(12, 6.5))
    for a, b in d.edges():
        ax.annotate("", xy=pos[b], xytext=pos[a],
                    arrowprops=dict(arrowstyle="-", color="#C9CCD1", lw=0.5, alpha=0.7))
    mx = max(a["citations"] for _, a in d.nodes(data=True))
    ax.scatter([p[0] for p in pos.values()], [p[1] for p in pos.values()],
               s=[30 + 300 * d.nodes[n]["citations"] / mx for n in pos], c=ACCENT,
               edgecolors="white", zorder=3)
    texts = [ax.text(pos[n][0], pos[n][1] + 0.04, d.nodes[n]["label"], fontsize=13,
                     ha="center", color=INK,
                     path_effects=[pe.withStroke(linewidth=3, foreground="white")])
             for n in sorted(d, key=lambda n: -d.nodes[n]["citations"])[:n_labels]]
    _adjust(texts, ax)
    ticks = [5, 10, 20, 50, 100, 200]
    ax.set_yticks([math.log10(t + 1) for t in ticks])
    ax.set_yticklabels(ticks)
    ax.set_ylabel("Cited by sample papers (log scale)", fontsize=13)
    ax.set_xlabel("Publication year", fontsize=13)
    _save(fig, out, name)


def attention_vs_importance(rows, total, out, name):
    """rows: list of dict(topic, count, category, importance)."""
    fig, ax = plt.subplots(figsize=(12, 8.5))
    xs = [max(r["count"], 0.5) / total * 100 for r in rows]
    texts = []
    for r, x in zip(rows, xs):
        ax.scatter(x, r["importance"], s=110, color=CATEGORY_COLOURS[r["category"]],
                   edgecolors="white", zorder=3)
        texts.append(ax.text(x * 1.08, r["importance"], r["topic"], va="center",
                             fontsize=13, color=INK))
    ax.set_xscale("log")
    ax.set_xlim(0.2, 150)
    ax.axvline(5, color=GRID)
    ax.axhline(5, color=GRID)
    ticks = [0.5, 1, 2, 5, 10, 20, 40, 70]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{t:g}%" for t in ticks])
    ax.set_xlabel(f"Share of the {total} records addressing the topic (log scale)", fontsize=13)
    ax.set_ylabel("Importance for the preferable future (assessment)", fontsize=13)
    ax.text(0.22, 9.7, "Neglected priorities", color="#C0392B", fontsize=15, weight="bold")
    handles = [plt.Line2D([], [], marker="o", ls="", color=c, markersize=10, label=k)
               for k, c in CATEGORY_COLOURS.items()]
    ax.legend(handles=handles, frameon=False, fontsize=12, ncol=2, loc="lower left")
    ax.set_ylim(0, 10)
    _adjust(texts, ax)
    _save(fig, out, name)
