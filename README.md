# first-steps: local LLM inference benchmark

A tiny, stdlib-only Python script that benchmarks local models served by
[Ollama](https://ollama.com). For each model it runs a short and a long prompt
three times each and reports:

| Metric       | Meaning                                                            |
| ------------ | ------------------------------------------------------------------ |
| `ttft_s`     | Time to first token, measured client-side from the HTTP stream     |
| `decode_tps` | Output tokens/sec during generation (from Ollama's own counters)   |
| `wall_tps`   | Output tokens/sec across the whole request (includes load, prompt) |

At the end you get a per-model summary, a ranked comparison table in the
terminal (🏆 for the winner of each metric, `#2 / #3 / #4` for the rest), a
`results.csv` with raw rows, and a rendered `results.md` with the same tables.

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
ollama pull phi4-mini
ollama pull gpt-oss
ollama pull qwen3.5
```

Notes:
- Pulls are cached in `~/.ollama/models`. Re-running is a no-op.
- If a tag doesn't exist for you, the script logs `SKIP` for that model and
  moves on — the rest still run.
- To list what you already have: `ollama list`.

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
  short  run 1/3   ttft= 0.210s   decode=112.46 tok/s   wall=100.53 tok/s
  short  run 2/3   ttft= 0.154s   decode=113.89 tok/s   wall=104.63 tok/s
  ...
  short  median    ttft= 0.156s   decode=113.89 tok/s   wall=104.63 tok/s
  ...
  OVERALL          ttft= 0.155s   decode=115.30 tok/s   wall=105.62 tok/s
```

...followed by a comparison table across all models with 🏆 marking the
winner of each metric, and a `Fastest overall` line based on decode
throughput.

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
| `MODELS`          | 4 tags               | Which models to benchmark             |
| `PROMPTS`         | short + long         | The prompts each model is asked       |
| `RUNS_PER_COMBO`  | `3`                  | Repetitions per (model, prompt) pair  |
| `NUM_PREDICT`     | `200`                | Max output tokens (keeps runs fair)   |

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
