# Benchmark Results (sample)

> **Sample output**, committed so you can see what a real run looks like
> without having to install Ollama first. Numbers below are from an
> M-series Mac on 2026-08-08 and will not match your hardware.
>
> Run `python3 bench.py` to generate your own `results.md` / `results.csv`
> (both are gitignored).

_Generated: 2026-08-08 19:58:44_

## Comparison (median across all prompts and runs)

Lower TTFT is better. Higher tok/s is better.

| Model | TTFT (s) | Decode (tok/s) | Wall (tok/s) |
|---|---:|---:|---:|
| llama3.2:3b | 🏆 0.154 | 🏆 115.70 | 🏆 106.15 |
| phi4-mini | #2 0.166 | #2 91.16 | #2 84.62 |
| gpt-oss | #3 2.802 | #3 71.28 | #3 64.56 |
| qwen3.5 | #4 4.206 | #4 51.40 | #4 47.55 |

**🏆 Fastest overall:** `llama3.2:3b` — 115.70 tok/s decode, 0.154 s TTFT.

## All runs

| Model | Prompt | Run | TTFT (s) | Decode (tok/s) | Wall (tok/s) | Output tokens | Prompt tokens | Load (s) | Wall (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| llama3.2:3b | short | 1 | 0.184 | 115.79 | 104.59 | 200 | 37 | 0.145 | 1.912 |
| llama3.2:3b | short | 2 | 0.154 | 115.58 | 106.06 | 200 | 37 | 0.140 | 1.886 |
| llama3.2:3b | short | 3 | 0.151 | 115.67 | 106.36 | 200 | 37 | 0.139 | 1.880 |
| llama3.2:3b | long | 1 | 0.179 | 115.48 | 104.61 | 200 | 51 | 0.141 | 1.912 |
| llama3.2:3b | long | 2 | 0.154 | 115.73 | 106.24 | 200 | 51 | 0.141 | 1.883 |
| llama3.2:3b | long | 3 | 0.154 | 117.26 | 107.50 | 200 | 51 | 0.141 | 1.860 |
| phi4-mini | short | 1 | 0.198 | 91.55 | 83.87 | 200 | 15 | 0.154 | 2.385 |
| phi4-mini | short | 2 | 0.164 | 91.00 | 84.62 | 200 | 15 | 0.146 | 2.363 |
| phi4-mini | short | 3 | 0.163 | 91.51 | 85.12 | 200 | 15 | 0.148 | 2.350 |
| phi4-mini | long | 1 | 0.199 | 91.22 | 83.60 | 200 | 28 | 0.154 | 2.393 |
| phi4-mini | long | 2 | 0.166 | 91.09 | 84.61 | 200 | 28 | 0.148 | 2.364 |
| phi4-mini | long | 3 | 0.165 | 91.04 | 84.64 | 200 | 28 | 0.150 | 2.363 |
| gpt-oss | short | 1 | 2.446 | 71.36 | 63.65 | 200 | 79 | 0.244 | 3.142 |
| gpt-oss | short | 2 | 2.512 | 71.14 | 64.59 | 200 | 79 | 0.238 | 3.096 |
| gpt-oss | short | 3 | 2.510 | 71.29 | 64.64 | 200 | 79 | 0.241 | 3.094 |
| gpt-oss | long | 1 | 3.191 | 71.16 | 62.67 | 200 | 92 | 0.240 | 3.191 |
| gpt-oss | long | 2 | 3.099 | 71.26 | 64.54 | 200 | 92 | 0.248 | 3.099 |
| gpt-oss | long | 3 | 3.091 | 71.36 | 64.70 | 200 | 92 | 0.244 | 3.091 |
| qwen3.5 | short | 1 | 4.235 | 51.47 | 47.22 | 200 | 22 | 0.216 | 4.235 |
| qwen3.5 | short | 2 | 4.157 | 51.58 | 48.11 | 200 | 22 | 0.211 | 4.157 |
| qwen3.5 | short | 3 | 4.164 | 51.56 | 48.03 | 200 | 22 | 0.223 | 4.164 |
| qwen3.5 | long | 1 | 4.279 | 50.96 | 46.74 | 200 | 36 | 0.220 | 4.279 |
| qwen3.5 | long | 2 | 4.197 | 51.33 | 47.66 | 200 | 36 | 0.236 | 4.197 |
| qwen3.5 | long | 3 | 4.216 | 51.11 | 47.44 | 200 | 36 | 0.244 | 4.216 |
