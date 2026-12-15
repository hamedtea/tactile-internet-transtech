# Validation against the published reports

The original analysis scripts were rewritten as this package. The table compares what
the package produces from `data/raw` (see `results/summary.json`) with the numbers in
the reports. The tests in `tests/` check the rows marked ✓.

| Quantity | Reports | This package | |
|---|---|---|---|
| Records | 500 | 500 | ✓ |
| Times cited in WoS | 14,737 | 14,737 | ✓ |
| Top countries | China 86, Germany 82, USA 70, Canada 59 | China 86, Germany 82, USA 70, Canada 60 | ✓ (top 3) |
| Authors | 1,425 | 1,426 (distinct full names) | ≈ |
| Countries | 64 | 63 | ≈ |
| Journals | 112 | 112 | ✓ |
| Most-cited works | Fettweis 2014 (178), Simsek 2016 (136), … | same ranking and counts | ✓ |
| Records 2014–2026 | 488 | 488 | ✓ |
| Industry / teleoperation / both / either | 112 / 80 / 20 / 172 | 112 / 80 / 20 / 172 | ✓ |
| Bibliographic coupling: papers 2022+ | 124 | 124 | ✓ |
| Coupling fronts (slides) | 47, 19, 17, 11, 9, 6, 5, 4 | 47, 19, 17, 11, 9, 6, 5, 4 | ✓ |
| Coupling fronts (citation report table) | 44, 19, 15, 10, 9, 6, 5, 4 | see row above | differs |
| Co-citation network | 196 works, 717 links, 6 groups | 194 works, 712 links, more, smaller groups | differs |
| Citations inside the sample | 1,623 | 1,546 | differs |
| Distinct outside works | 14,593 | 14,195 | differs |

## Why some numbers differ

* **Reference matching.** Variants of one cited work are merged here through their DOI.
  The original script did less merging, so it counted more distinct works and more
  links. That also changes which works pass the six-citation threshold of the
  co-citation map.
* **Community detection.** Louvain groups depend on the random seed and resolution.
  Group *sizes* in the co-citation map cannot be reproduced exactly; the main groups
  (founding concept and haptic communication; vision and standards; 6G visions; URLLC
  radio foundations; security for remote surgery) are present. Use
  `--cocitation-resolution` to make the grouping coarser or finer.
* **Keyword topics.** The word lists for topics, affected groups and research
  attention are in `config/topics.yaml`. The subset (172 records) and the topic
  counts in *Beyond Science Fiction* are reproduced closely (for example security 38,
  network slicing 34, URLLC 32, digital twins 4). Counts for some research-attention
  topics differ from the published figure, because they depend on the exact word lists.
  Importance values in that figure are the author's assessment, not data.
* **Subset word list.** "master–slave" is matched only with an en dash, as in the
  published analysis. If a plain hyphen is also accepted, two more records qualify
  (174 instead of 172).

## Figures not produced by the code

The conceptual figures in the reports (scenario matrix, futures cone, pathways,
consequences, pathway levels, the 10× figure, industrial architecture) are
assessments and drawings, not data analyses. They are kept as files in
`reports/*/figures/`.
