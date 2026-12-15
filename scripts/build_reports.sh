#!/usr/bin/env bash
# Compile the four LaTeX reports. Run scripts/run_analysis.sh first if you want
# the citation-analysis report to use freshly generated figures.
set -euo pipefail
cd "$(dirname "$0")/../reports"
for d in 01_citation_analysis 02_industrial_teleoperation 03_societal_consequences 04_teleoperation_futures; do
  (cd "$d"
   tex=$(ls *.tex); base=${tex%.tex}
   pdflatex -interaction=nonstopmode "$tex" >/dev/null
   if ls *.bib >/dev/null 2>&1; then bibtex "$base" >/dev/null; fi
   pdflatex -interaction=nonstopmode "$tex" >/dev/null
   pdflatex -interaction=nonstopmode "$tex" >/dev/null
   echo "built $d/$base.pdf")
done
