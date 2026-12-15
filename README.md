# Tactile Internet bibliometrics

Reference-graph analysis of Web of Science records on the Tactile Internet, together with
the data and the four reports built on it.

The package `tactile_biblio` reads Web of Science tab-delimited exports and produces:

* **Descriptive statistics**: records per year, countries, authors, journals and keywords.
* **Most-cited works**: counted within the sample.
* **Co-citation network**: works cited together, grouped into knowledge bases (Louvain).
* **Citation timeline**: core sample papers by year, with the citations between them.
* **Bibliographic coupling**: recent papers that share references, grouped into research fronts.
* **Keyword matching**: the industry/teleoperation subset, its topics, the groups it mentions,
  and research attention against assessed importance.

All results are written as CSV tables, PNG/PDF figures and a `summary.json`.

## Repository layout

```
├── config/topics.yaml          word lists and group names (edit to change the analysis)
├── data/
│   ├── raw/                    Web of Science export (see data/README.md before publishing)
│   └── record_ids.csv          UT, DOI, year, first author and title of the 500 records
├── src/tactile_biblio/
│   ├── wos.py                  load and de-duplicate exports, field helpers
│   ├── references.py           parse cited references, merge variants, match to sample papers
│   ├── descriptive.py          counts and most-cited works
│   ├── networks.py             co-citation, timeline, bibliographic coupling, Louvain groups
│   ├── topics.py               keyword matching
│   ├── figures.py              matplotlib figures with readable labels
│   └── pipeline.py             command-line entry point
├── results/                    output of the last run (tables, figures, summary.json)
├── reports/
│   ├── 01_citation_analysis/          Tactile Internet: A Citation Analysis of Web of Science Records
│   ├── 02_industrial_teleoperation/   Beyond Science Fiction: The Tactile Internet for Industrial Teleoperation
│   ├── 03_societal_consequences/      Touching Society: Societal Consequences and Alternative Futures
│   └── 04_teleoperation_futures/      Futures of Remote Touch: Scenarios for Industrial Teleoperation
├── scripts/run_analysis.sh     run the whole analysis
├── scripts/build_reports.sh    compile the four reports
├── tests/                      regression tests against the published numbers
└── VALIDATION.md               reproduced numbers and known differences
```

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

./scripts/run_analysis.sh          # writes results/ (about 15 seconds)
pytest -q                          # checks the key numbers
```

Or install the package and use the command:

```bash
pip install -e .
tactile-biblio data/raw/*.txt --out results
```

Options:

| Option | Default | Meaning |
|---|---|---|
| `--config` | `config/topics.yaml` | word lists for keyword matching |
| `--cocitation-resolution` | 0.8 | Louvain resolution of the co-citation map (higher means more, smaller groups) |
| `--coupling-resolution` | 0.6 | Louvain resolution of the coupling map |
| `--coupling-seed` | 46 | random seed of the coupling grouping |
| `--no-figures` | | tables and summary only |

## Method

1. **Export.** Web of Science Core Collection, topic "tactile internet", tab-delimited,
   *Full Record and Cited References* (500 records, 13 November 2026).
2. **Cleaning.** Records are de-duplicated by accession number (UT).
3. **Reference matching.** A cited work is identified by its DOI. A reference without a DOI is
   merged with a DOI that appears elsewhere with the same author, year, source, volume and
   page; otherwise those five fields identify it. A cited work is a sample paper when the DOIs
   agree. Anonymous references are dropped.
4. **Counting.** Citation counts are *within-sample*: the number of sample papers citing a work.
5. **Co-citation.** Works cited by at least 6 sample papers. Each keeps the 4 works it is most
   often co-cited with (at least 2 co-citations). Links are weighted by association strength
   (co-citations / product of citation counts), and the Louvain method finds groups.
6. **Timeline.** Sample papers in the co-citation core, placed by year, with the citations between them.
7. **Bibliographic coupling.** Papers from 2022 onwards. Two papers are linked when they share at
   least 3 references (key: first four fields of the reference). Each paper keeps its 3 strongest
   partners, with strength = shared / sqrt(product of reference-list lengths). The map uses the
   largest connected component, and Louvain finds the fronts.
8. **Keyword matching.** Title, author keywords, Keywords Plus and abstract of records from
   2014 to 2026 are searched with the word lists in `config/topics.yaml`.

Networks are drawn with a force-directed layout. Only closeness carries meaning.

## Outputs

`results/tables/`: `records_per_year`, `countries`, `authors`, `journals`, `keywords`,
`most_cited_works`, `cocitation_nodes`, `cocitation_groups`, `coupling_nodes`,
`coupling_fronts`, `subset_records`, `subset_topics`, `affected_groups`,
`research_attention` (all CSV).

`results/figures/`: one PNG and one PDF for each figure.

`*_groups.csv` and `coupling_fronts.csv` list the most frequent author keywords of each
group. Use them to name the groups. The names used in the reports are interpretations
and are stored in `config/topics.yaml`.

## Reports

Each folder in `reports/` contains the LaTeX source, the bibliography, the figures and the
compiled PDF. The reports use `\bibliographystyle{IEEEtran}`. If your TeX installation lacks
`IEEEtran.bst`, change it to `ieeetr`. Overleaf has it.

## Limits

Counts describe the 500-record sample, not all of the 794 records Web of Science holds on
the topic. Keyword matching counts passing mentions and misses other wordings. Group
boundaries depend on thresholds and on the random seed. See `VALIDATION.md`.

## How to cite

If you use this code, data or the reports, please cite:

> Talebian, H. (2026). *Tactile Internet bibliometrics: reference-graph analysis of Web of
> Science records* (Version 1.0.0) [Python code, data and LaTeX reports]. Mid Sweden University.
> https://github.com/hamedtea/tactile-internet-transtech

```bibtex
@software{talebian2026tactile,
  author       = {Talebian, Hamed},
  title        = {Tactile Internet bibliometrics: reference-graph analysis of
                  {Web of Science} records},
  year         = {2026},
  version      = {1.0.0},
  organization = {Mid Sweden University},
  url          = {https://github.com/hamedtea/tactile-internet-transtech},
  note         = {Python analysis code (src/tactile\_biblio) and LaTeX reports (reports/)}
}
```

The repository contains two parts that belong together:

| Part | Folder | Language |
|---|---|---|
| Citation analysis (co-citation, bibliographic coupling, keyword matching, figures) | `src/tactile_biblio/`, `config/`, `tests/` | Python 3.10+ |
| Reports built on the analysis | `reports/01_…` to `reports/04_…` | LaTeX (pdfLaTeX + BibTeX) |

## Use of AI assistance

The Python code, figures and LaTeX drafts were developed with the help of
**Claude (Anthropic)**, an AI assistant, under the direction of the author. Claude wrote and
revised code and text on request. The author defined the research questions, chose the
data and method, checked the results against the Web of Science data, and is responsible
for all content, interpretations and conclusions.

## Licence

Code: MIT (see `LICENSE`). The reports are © Hamed Talebian. The Web of Science data are
subject to Clarivate's terms (see `data/README.md`).
