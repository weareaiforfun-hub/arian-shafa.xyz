# Data prep: 10 · The Compute Mountain

Builds the data files for `chartsandchapters/compute/` from open sources.
Downloaded and built on **2026-12-09**.

## Rebuild

```bash
# 1. download raw files into a scratch folder (never commit it)
bash fetch.sh /path/to/raw/compute
# 2. build the shipped files
python3 -I build.py /path/to/raw/compute ../../chartsandchapters/compute
```

`build.py` uses only the Python standard library. It writes five files into the story folder:

| File | Rows | Size | What it holds |
|---|---|---|---|
| `models.csv` | 1,430 | 186 KB | Every model in Epoch's "all models" table with a training-compute estimate: name, date, domain, compute, confidence, notable and frontier flags, organisations, country, sector, parameters, dataset size, hardware, chip count, training time, utilisation, cost (2023 USD), power draw, open weights |
| `hw.csv` | 165 | 11 KB | Chips with a release date: maker, type, date, launch price, FP32, FP16, 16-bit tensor and FP8 speeds, TDP |
| `bench.csv` | 658 | 36 KB | Best score per model on five benchmarks, from Epoch's own runs only |
| `elec.csv` | 215 | 7 KB | Latest year per country (and World): electricity demand, demand per person, lifecycle carbon intensity |
| `meta.json` | – | 3 KB | Build date, coverage counts, benchmark metadata, source URLs, and the hand-entered **quoted figures** with their sources |

Total shipped data is about 244 KB.

## Sources

| Source | Exact URL(s) | Licence | Licence verified? |
|---|---|---|---|
| Epoch AI, Data on AI models | https://epoch.ai/data/all_ai_models.csv, `notable_ai_models.csv`, `large_scale_ai_models.csv`, `frontier_ai_models.csv` (same folder). Page: https://epoch.ai/data/ai-models | CC BY 4.0 | Yes: the page says the data is under a "Creative Commons Attribution license" |
| Epoch AI, Machine learning hardware | https://epoch.ai/data/ml_hardware.csv. Page: https://epoch.ai/data/machine-learning-hardware | CC BY 4.0 | Yes: same wording on the page |
| Epoch AI, Benchmarking hub | https://epoch.ai/data/benchmark_data.zip. Page: https://epoch.ai/benchmarks/use-this-data | CC BY 4.0 for Epoch's own runs | Yes: same wording on the page. Only Epoch's internal-run files are used. The `*_external.csv` files (third-party leaderboards) are not used |
| Ember, Yearly Electricity Data (2026), via Our World in Data | https://ourworldindata.org/grapher/electricity-demand.zip, `per-capita-electricity-demand.zip`, `carbon-intensity-electricity.zip` | CC BY 4.0 (Ember). The population series behind per-person demand is CC BY 4.0 | Partly: read from the licence lines in the OWID package `readme.md` ("License: CC BY 4.0 (https://ember-energy.org/creative-commons/)"). Not checked on ember-energy.org itself. `api.ourworldindata.org` was blocked |

The Epoch CSVs were dated "Updated Dec. 8, 2026" (models), "Dec. 2, 2026" (hardware) and "Dec. 9, 2026" (benchmarks).

### What `build.py` does

- **Models.** It keeps rows with a training-compute value. The notable flag comes from joining the notable CSV on model name. The frontier flag is the main table's own "Frontier model" column. It maps domains to four groups (language and multimodal, vision, science, other). It keeps up to three organisations ("+N more"), maps the big labs to org groups, and turns countries into ISO codes. Sector comes from Epoch's organisation categorisation (industry, academia, mixed, other). Numbers are rounded to three significant figures.
- **Hardware.** It keeps chips with a release date. The page takes a chip's peak speed as the largest of its 16-bit tensor, FP16 and FP32 figures. Implied utilisation is compute / (peak × chips × hours × 3600). These chips are named by models but missing from the hardware table, so those models are left out of the chip decomposition: Cerebras CS-2, Huawei Ascend 800T A2, Intel Pentium 4 2.40, NVIDIA A30 PCIe, NVIDIA A800 PCIe, NVIDIA B200 GPUs, GTX 285, GTX 480, RTX 4060 Ti, Quadro GP100, RTX A1000, TITAN RTX, Tesla C2075, Tesla K20m, Tesla K40c.
- **Benchmarks.** It reads GPQA Diamond, MATH Level 5, OTIS Mock AIME 2024–25, SWE-bench Verified and FrontierMath Tiers 1–3 from the zip. It joins model versions to model groups through `model_metadata.csv` and keeps each group's best score with its release date.
- **Electricity.** It takes the latest year per country of total demand (TWh), demand per person (kWh) and carbon intensity (gCO₂e/kWh), plus World (`WLD`).

## Not shipped, and why

- **Epoch's inference-price CSVs** (`llm-inference-price-trends/*.csv`). Epoch says they combine API prices and benchmark scores from Artificial Analysis, whose site terms are non-commercial. Chapter 6 shows only a few quoted figures instead (see below).
- **Third-party benchmark results** (`*_external.csv` in the benchmark zip). These are other leaderboards' numbers, not Epoch's own runs.
- **IEA, *Energy and AI*.** Under the IEA's terms for non-CC material it is quote-only.
- **Stanford HAI, *AI Index 2025*.** It is CC BY-ND 4.0, so it is quote-only.
- `gpu_clusters.csv` was downloaded for exploration only and is not used.

## Quoted figures (hand-entered)

These are stored in `meta.json` → `quoted`, with source, URL and a `verified` flag. The page reads them from there and cites them in the text and the Explain drawer.

| Figure | Source | Checked on the source page? |
|---|---|---|
| Data centres used 415 TWh in 2024 (about 1.5% of world electricity), about 945 TWh by 2030 in the base case, and 700–1,700 TWh by 2035 across scenarios | IEA (2025), *Energy and AI*, https://www.iea.org/reports/energy-and-ai | **No.** iea.org is blocked from the build machine. The figures come from the story blueprint |
| $20 per million tokens (GPT-3.5, Nov 2022) → $0.07 (Gemini 1.5 Flash-8B, Oct 2024), for GPT-3.5-level MMLU (64.8) | Stanford HAI, *AI Index Report 2025*, https://hai.stanford.edu/ai-index/2025-ai-index-report | **No.** hai.stanford.edu is blocked. The $20 and $0.07 endpoints come from the blueprint; the model name and MMLU threshold are from the report as published |
| Price of fixed performance falls 9× to 900× a year; 40× a year for GPT-4 level on PhD-level science | Cottier et al. (2025), Epoch AI, https://epoch.ai/data-insights/llm-inference-price-trends | Yes |
| Frontier training cost grows about 2.4× a year since 2016 (95% CI 2.0–3.1) | Cottier et al. (2024), https://epoch.ai/publications/how-much-does-it-cost-to-train-frontier-ai-models | Yes |
| Compute-optimal training uses about 20 tokens per parameter | Hoffmann et al. (2022), https://arxiv.org/abs/2203.15556 | **No.** arxiv.org is blocked |
| Training compute of frontier models grows 4–5× a year | Epoch AI, https://epoch.ai/publications/training-compute-of-frontier-ai-models-grows-by-4-5x-per-year | Yes |

## The page script

`page.html` is written by hand. During the build it was assembled from parts (CSS, markup and eleven script blocks) by a small concatenation script that is not part of this folder. Edit `page.html` directly.
