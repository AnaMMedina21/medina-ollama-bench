# Benchmark Results (sample)

> **Sample output**, committed so the report format is visible without
> installing Ollama first. Numbers are from an Apple M3 Max (48 GB) running
> Ollama 0.32.6 on 2026-08-08 and will not match your hardware. See the
> [Methodology](./README.md#methodology) section of the README for the full
> hardware / software / pinned-model context.
>
> Run `python3 bench.py` to generate your own `results.md` / `results.csv`
> (both gitignored). Empty cells (`—`) are real: they mean the value could
> not be measured — most often because a reasoning model consumed the entire
> `num_predict=200` budget on thinking and never emitted a `response` token.

_Generated: 2026-08-08 20:41:01_

## Comparison (median across all prompts and runs)

Metrics use **answer-only** timings so reasoning models are comparable to non-reasoning ones on the same axis. `decode_tps` (Ollama's eval_count/eval_duration) is included per-run in the full table below but is not ranked here because it mixes thinking and answer tokens for reasoning models.

Per-metric ranks (`#N`) are computed only among models that produced at least one visible answer. Ties are broken by input order.

| Model | TTFT answer (s) | Answer tok/s | Wall tok/s | Runs with answer |
|---|---:|---:|---:|---:|
| `llama3.2:3b` | 0.157 (#1) | 114.04 (#1) | 104.91 (#1) | 6/6 |
| `phi4-mini:3.8b` | 0.168 (#2) | 90.30 (#2) | 83.55 (#2) | 6/6 |
| `gpt-oss:20b` | 2.518 (#3) | 70.64 (#3) | 64.45 (#3) | 3/6 |
| `qwen3.5:9b` | — | — | — | 0/6 |

### Excluded from ranking

- `qwen3.5:9b` — produced no visible answer in any of 6 runs (reasoning consumed the num_predict=200 budget)

### Mixed-token models (included, but caveat)

- `gpt-oss:20b`: 1030 thinking vs 134 answer chunks across all runs. `decode_tps` and `wall_tps` count thinking tokens too. Prefer `answer_tps` for a comparable answer-throughput number.

## All runs

Empty cells mean the value could not be measured (no fallback substituted).

| Model | Prompt | Run | TTFT any (s) | TTFT answer (s) | Decode tok/s (mixed) | Answer tok/s | Wall tok/s | Output tokens | Answer chunks | Thinking chunks | Prompt tokens | Load (s) | Wall (s) | done_reason |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `llama3.2:3b` | short | 1 | 0.180 | 0.180 | 115.76 | 115.20 | 104.79 | 200 | 200 | 0 | 37 | 0.138 | 1.909 | length |
| `llama3.2:3b` | short | 2 | 0.152 | 0.152 | 115.61 | 115.04 | 106.26 | 200 | 200 | 0 | 37 | 0.138 | 1.882 | length |
| `llama3.2:3b` | short | 3 | 0.153 | 0.153 | 114.38 | 113.82 | 105.12 | 200 | 200 | 0 | 37 | 0.140 | 1.903 | length |
| `llama3.2:3b` | long | 1 | 0.177 | 0.177 | 114.73 | 114.17 | 104.11 | 200 | 200 | 0 | 51 | 0.139 | 1.921 | length |
| `llama3.2:3b` | long | 2 | 0.154 | 0.154 | 114.14 | 113.65 | 104.94 | 200 | 200 | 0 | 51 | 0.140 | 1.906 | length |
| `llama3.2:3b` | long | 3 | 0.159 | 0.159 | 114.47 | 113.91 | 104.88 | 200 | 200 | 0 | 51 | 0.147 | 1.907 | length |
| `phi4-mini:3.8b` | short | 1 | 0.300 | 0.300 | 90.82 | 90.37 | 79.85 | 200 | 200 | 0 | 15 | 0.146 | 2.505 | length |
| `phi4-mini:3.8b` | short | 2 | 0.166 | 0.166 | 90.60 | 90.14 | 84.22 | 200 | 200 | 0 | 15 | 0.151 | 2.375 | length |
| `phi4-mini:3.8b` | short | 3 | 0.165 | 0.165 | 89.02 | 88.56 | 82.87 | 200 | 200 | 0 | 15 | 0.149 | 2.413 | length |
| `phi4-mini:3.8b` | long | 1 | 0.268 | 0.268 | 91.41 | 90.95 | 81.37 | 200 | 200 | 0 | 28 | 0.157 | 2.458 | length |
| `phi4-mini:3.8b` | long | 2 | 0.169 | 0.169 | 91.78 | 91.33 | 85.12 | 200 | 200 | 0 | 28 | 0.155 | 2.350 | length |
| `phi4-mini:3.8b` | long | 3 | 0.166 | 0.166 | 90.67 | 90.23 | 84.26 | 200 | 200 | 0 | 28 | 0.148 | 2.374 | length |
| `gpt-oss:20b` | short | 1 | 0.380 | 2.453 | 71.19 | 70.77 | 63.52 | 200 | 50 | 141 | 79 | 0.245 | 3.149 | length |
| `gpt-oss:20b` | short | 2 | 0.328 | 2.518 | 71.06 | 70.64 | 64.51 | 200 | 42 | 149 | 79 | 0.239 | 3.100 | length |
| `gpt-oss:20b` | short | 3 | 0.336 | 2.522 | 71.18 | 70.64 | 64.42 | 200 | 42 | 149 | 79 | 0.248 | 3.104 | length |
| `gpt-oss:20b` | long | 1 | 0.427 | — | 71.13 | — | 62.54 | 200 | 0 | 197 | 92 | 0.249 | 3.198 | length |
| `gpt-oss:20b` | long | 2 | 0.334 | — | 71.22 | — | 64.49 | 200 | 0 | 197 | 92 | 0.249 | 3.101 | length |
| `gpt-oss:20b` | long | 3 | 0.334 | — | 71.26 | — | 64.55 | 200 | 0 | 197 | 92 | 0.248 | 3.098 | length |
| `qwen3.5:9b` | short | 1 | 0.363 | — | 50.26 | — | 46.04 | 200 | 0 | 167 | 22 | 0.225 | 4.344 | length |
| `qwen3.5:9b` | short | 2 | 0.421 | — | 49.13 | — | 44.51 | 200 | 0 | 167 | 22 | 0.232 | 4.493 | length |
| `qwen3.5:9b` | short | 3 | 0.311 | — | 51.51 | — | 47.67 | 200 | 0 | 167 | 22 | 0.254 | 4.195 | length |
| `qwen3.5:9b` | long | 1 | 0.349 | — | 51.52 | — | 47.26 | 200 | 0 | 176 | 36 | 0.229 | 4.232 | length |
| `qwen3.5:9b` | long | 2 | 0.290 | — | 52.00 | — | 48.34 | 200 | 0 | 176 | 36 | 0.224 | 4.137 | length |
| `qwen3.5:9b` | long | 3 | 0.295 | — | 51.23 | — | 47.62 | 200 | 0 | 176 | 36 | 0.234 | 4.200 | length |
