# medina-ollama-bench: local LLM inference benchmark

A tiny, stdlib-only Python script that benchmarks local models served by
[Ollama](https://ollama.com). For each model it runs a short and a long prompt
three times each and reports:

| Metric          | Meaning                                                                                                                                       |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `ttft_any_s`    | Time to first streamed content of **any** kind (thinking or answer).                                                                          |
| `ttft_answer_s` | Time to first visible answer token. Empty if the model never emitted a `response` chunk (e.g. reasoning consumed the whole `num_predict`).    |
| `decode_tps`    | Ollama's `eval_count / eval_duration`. **Mixed** for reasoning models — counts thinking tokens too.                                           |
| `answer_tps`    | Client-side chunk-rate over the answer-streaming window. Approximates answer tokens/sec (Ollama emits ~1 token per chunk). Empty if <2 chunks.|
| `wall_tps`      | Ollama's `eval_count / wall_clock` — also mixed for reasoning models.                                                                         |

At the end you get a per-model summary and a ranked comparison table (per-metric
`#N` ranks), plus a `results.csv` with raw rows and a rendered `results.md` with
the same tables. Rows that could not be measured — e.g. reasoning-only runs
that never produced an answer — are written as **empty cells, not substituted
numbers**. Models that produced no answer at all are **excluded** from the
ranking with an explicit reason.

---

## Requirements

- macOS, Linux, or Windows
- Python 3.8+ (stdlib only — no `pip install`)
- ~10 GB of free disk for the four models below
- ~8 GB of free RAM while a model is loaded (more for larger tags)

---

## 1. Install Ollama

**macOS (recommended, via Homebrew):**

```bash
brew install --cask ollama
```

**macOS / Windows (installer):** download from <https://ollama.com/download>.

**Linux:**

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Verify:

```bash
ollama --version
```

---

## 2. Start the Ollama server

The benchmark talks to Ollama's HTTP API at `http://localhost:11434`.

**macOS:** launch the Ollama menu-bar app (it starts the server), **or** run:

```bash
ollama serve
```

**Linux (systemd):**

```bash
systemctl --user start ollama
```

Confirm it's up:

```bash
curl -s http://localhost:11434/api/tags | head
```

---

## 3. Pull the four models

The benchmark expects these tags (configured in `bench.py`, in the `MODELS`
list — edit that list if you want a different lineup):

```bash
ollama pull llama3.2:3b
ollama pull phi4-mini:3.8b
ollama pull gpt-oss:20b
ollama pull qwen3.5:9b
```

Notes:
- Size-tagged pulls (`:3.8b`, `:20b`, `:9b`) are pinned. Floating tags like
  `gpt-oss` or `gpt-oss:latest` will drift as new versions ship.
- Pulls are cached in `~/.ollama/models`. Re-running is a no-op.
- If a tag doesn't exist for you, the script logs `SKIP` for that model and
  moves on — the rest still run.
- To list what you already have: `ollama list`. Verify the manifest IDs
  against the [Methodology](#methodology) section.

---

## 4. Run the benchmark

From the repo root:

```bash
python3 bench.py
```

That's it. No virtualenv, no dependencies. A full run of the four models
above takes ~1–3 minutes on an M-series Mac.

You'll see per-model output like:

```
──────────────
  llama3.2:3b
──────────────
  warmup       loaded in 0.171s
  short  run 1/3   ttft_ans= 0.210s   ans=112.46 tok/s   wall=100.53 tok/s
  short  run 2/3   ttft_ans= 0.154s   ans=113.89 tok/s   wall=104.63 tok/s
  short  median    ttft_ans= 0.156s   ans=113.89 tok/s   wall=104.63 tok/s
  OVERALL          ttft_ans= 0.155s   ans=115.30 tok/s   wall=105.62 tok/s   [6/6 runs produced answers]
```

Reasoning-model runs (qwen3.5, gpt-oss) are flagged inline as `[mixed: N think / M answer chunks]`
or `[thinking-only, no answer]`, and thinking-only runs show `n/a` in their
`ttft_ans` and `ans` columns rather than a substituted number.

The final comparison table ranks each metric independently (`#1 / #2 / #3`)
among models that produced at least one visible answer. Models that produced
no answer at all are listed under **Excluded from ranking** with the reason.
There is no single "fastest overall" claim — different models optimize for
different things, and reasoning latency isn't comparable to non-reasoning
latency.

---

## 5. Output files

Both are gitignored — they're artifacts, not source.

- **`results.csv`** — one row per (model, prompt, run). Load in
  pandas/DuckDB/Excel for further analysis.
- **`results.md`** — the same data as two rendered Markdown tables: a
  ranked comparison (medians per model, with 🏆) and a full run-by-run
  breakdown. Preview it in any Markdown viewer, or on GitHub if you push
  it.

Want to see what a real run looks like without setting up Ollama? See
[`sample_data.md`](./sample_data.md) and [`sample_data.csv`](./sample_data.csv)
— committed output from one full run on an M-series Mac.

---

## Configuration

All knobs live at the top of `bench.py`:

| Constant          | Default              | What it does                          |
| ----------------- | -------------------- | ------------------------------------- |
| `HOST`            | `http://localhost:11434` | Ollama endpoint                   |
| `MODELS`          | 4 pinned tags        | Which models to benchmark             |
| `PROMPTS`         | short + long         | The prompts each model is asked       |
| `RUNS_PER_COMBO`  | `3`                  | Repetitions per (model, prompt) pair  |
| `NUM_PREDICT`     | `200`                | Max output tokens (keeps runs fair)   |

---

## Methodology

The committed `sample_data.csv` / `sample_data.md` were produced under the
conditions below. Rerun on different hardware and numbers will change.

**Hardware**
- Apple M3 Max (14-core CPU, integrated GPU)
- 48 GB unified memory
- macOS (Darwin 25.5)

**Software**
- `ollama --version` → **0.32.6**
- Python 3 (stdlib only, no `pip install`)

**Models** — pinned tags, with the manifest ID and quantization each resolved
to at bench time. Verify against your local `ollama list` before re-running:

| Tag (pinned)      | Manifest ID    | Params | Quant  | Size   | Reasoning? |
| ----------------- | -------------- | -----: | ------ | -----: | ---------- |
| `llama3.2:3b`     | `a80c4f17acd5` | 3.2B   | Q4_K_M | 2.0 GB | no         |
| `phi4-mini:3.8b`  | `78fad5d182a7` | 3.8B   | Q4_K_M | 2.5 GB | no         |
| `gpt-oss:20b`     | `17052f91a42e` | 20.9B  | MXFP4  | 13 GB  | **yes**    |
| `qwen3.5:9b`      | `6488c96fa5fa` | 9.7B   | Q4_K_M | 6.6 GB | **yes**    |

**Request shape**
- `POST /api/generate` with `stream: true`
- `options.num_predict = 200`, `options.temperature = 0`
- No `think:false` flag: qwen3.5 honors it but gpt-oss ignores it in 0.32.6,
  so the benchmark measures reasoning behavior as it ships out-of-the-box.

**Timings**
- `ttft_any_s` and `ttft_answer_s` come from `time.perf_counter()` deltas
  bracketing the HTTP stream (client-side).
- `answer_tps` is client-side: `(answer_chunks − 1) / (t_last_answer − t_first_answer)`.
  Chunks are used as a token proxy because Ollama does not expose a per-stream
  split of `eval_count` into thinking vs answer tokens.
- `decode_tps` and `wall_tps` come from Ollama's own `eval_count` /
  `eval_duration`. For reasoning models these are **mixed** with thinking tokens.
- A warmup request per model absorbs cold-load cost so run 1 isn't skewed.

**What this does NOT control for**
- Thermal state of the machine. A cold Mac and a hot Mac will read differently.
- Background load. Browsers, IDE indexers, Docker, another loaded model in
  Ollama — all shift numbers by 5–20%.
- GPU vs CPU scheduling — Ollama picks per model based on quant and free VRAM.
- Prompt tokenization overhead — folded into `wall_tps` but not into `answer_tps`.
- Model-to-model output quality. This benchmark measures speed, not answer
  correctness or usefulness. A model that emits garbage fast will "win"
  `answer_tps`.
- Ollama version drift. `0.32.6` may schedule differently from later releases.
- The `answer_tps` proxy: Ollama chunks ≈ tokens but not exactly, so treat
  it as ±few % of true answer tokens/sec.

---

## Troubleshooting

**`No results. Is ollama serve running?`**
The server isn't reachable. Start it (`ollama serve` or the menu-bar app)
and re-run.

**`SKIP (HTTP Error 404: model 'foo' not found)`**
That model tag isn't pulled or doesn't exist. Run `ollama pull <tag>`, or
remove it from `MODELS` in `bench.py`.

**First run of a model looks slow.**
Expected — the warmup request pays the load cost so the timed runs don't.
If the warmup itself is slow, that's just cold model load from disk.

**Numbers look noisy.**
Close other GPU/CPU-heavy apps (browsers, IDEs indexing, other LLM
runtimes). Increase `RUNS_PER_COMBO` for tighter medians.
