#!/usr/bin/env bash
# Downloads the raw sources for "The Compute Mountain" into a scratch folder (never committed).
# Usage: bash fetch.sh /path/to/raw/compute
set -euo pipefail
RAW="${1:?give a folder for the raw downloads}"
mkdir -p "$RAW/bench" "$RAW/owid"
cd "$RAW"
# Epoch AI, Data on AI models (CC BY 4.0) and Machine Learning Hardware (CC BY 4.0)
for f in all_ai_models notable_ai_models large_scale_ai_models frontier_ai_models ml_hardware; do
  curl -sSf -o "$f.csv" "https://epoch.ai/data/$f.csv"
done
# Epoch AI Benchmarking Hub (CC BY 4.0 for Epoch's own runs; *_external.csv files are NOT used)
curl -sSf -o bench/benchmark_data.zip "https://epoch.ai/data/benchmark_data.zip"
# Ember yearly electricity data via Our World in Data (CC BY 4.0)
for g in electricity-demand per-capita-electricity-demand carbon-intensity-electricity; do
  curl -sSfL -o "owid/$g.zip" "https://ourworldindata.org/grapher/$g.zip"
done
echo "done: $RAW"
