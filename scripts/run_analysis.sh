#!/usr/bin/env bash
# Run the full analysis on the WoS export(s) in data/raw and write results/.
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHONPATH=src python -m tactile_biblio data/raw/*.txt --out results --config config/topics.yaml "$@"
