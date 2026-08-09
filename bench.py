#!/usr/bin/env python3
"""
Minimal local inference benchmark against Ollama.

Measures, per model:
  ttft_s      time to first token, measured client-side from the stream
  decode_tps  output tokens/sec during generation, from Ollama's own counters
  wall_tps    output tokens/sec across the whole request, including load + prompt

Stdlib only. No pip install.

Usage:
  ollama serve            # in one terminal (or the menubar app)
  python3 bench.py        # in another
"""

import csv
import datetime
import json
import statistics
import time
import urllib.request

HOST = "http://localhost:11434"

# Start with two. Add more once it works.
MODELS = [
    "llama3.2:3b",
    "phi4-mini",
    "gpt-oss",
    "qwen3.5",
]

PROMPTS = [
    ("short", "Name three causes of high tail latency in a web service."),
    ("long", "Explain the difference between throughput and goodput in a "
             "distributed system, and describe a case where optimizing one "
             "degrades the other."),
]

RUNS_PER_COMBO = 3
NUM_PREDICT = 200  # cap output length so runs are comparable


def one_run(model, prompt):
    """Single streaming request. Returns a dict of measurements."""
    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": True,
        "options": {"num_predict": NUM_PREDICT, "temperature": 0},
    }).encode()

    req = urllib.request.Request(
        f"{HOST}/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
    )

    t0 = time.perf_counter()
    ttft = None
    final = None

    with urllib.request.urlopen(req) as resp:
        for raw in resp:
            if not raw.strip():
                continue
            chunk = json.loads(raw)
            # First chunk carrying actual text is our TTFT.
            if ttft is None and chunk.get("response"):
                ttft = time.perf_counter() - t0
            if chunk.get("done"):
                final = chunk

    wall = time.perf_counter() - t0

    if final is None:
        raise RuntimeError("stream ended without a done chunk")

    # Ollama reports durations in nanoseconds.
    eval_count = final.get("eval_count", 0)
    eval_ns = final.get("eval_duration", 0)
    prompt_tokens = final.get("prompt_eval_count", 0)
    load_ns = final.get("load_duration", 0)

    decode_tps = eval_count / (eval_ns / 1e9) if eval_ns else 0.0
    wall_tps = eval_count / wall if wall else 0.0

    return {
        "ttft_s": round(ttft if ttft is not None else wall, 4),
        "decode_tps": round(decode_tps, 2),
        "wall_tps": round(wall_tps, 2),
        "output_tokens": eval_count,
        "prompt_tokens": prompt_tokens,
        "load_s": round(load_ns / 1e9, 4),
        "wall_s": round(wall, 4),
    }


def rank(values, higher_is_better):
    """Return a list of 1-based ranks parallel to values. 1 = best."""
    order = sorted(range(len(values)),
                   key=lambda i: -values[i] if higher_is_better else values[i])
    ranks = [0] * len(values)
    for pos, i in enumerate(order):
        ranks[i] = pos + 1
    return ranks


def badge(r):
    return " 🏆" if r == 1 else f" #{r}"


def print_model_header(model):
    bar = "─" * (len(model) + 4)
    print(f"\n{bar}\n  {model}\n{bar}")


def print_summary_table(per_model):
    """per_model: dict of model -> {"ttft_s", "decode_tps", "wall_tps"}."""
    models = list(per_model.keys())
    ttfts = [per_model[m]["ttft_s"] for m in models]
    decodes = [per_model[m]["decode_tps"] for m in models]
    walls = [per_model[m]["wall_tps"] for m in models]

    ttft_rank = rank(ttfts, higher_is_better=False)
    decode_rank = rank(decodes, higher_is_better=True)
    wall_rank = rank(walls, higher_is_better=True)

    name_w = max(len("Model"), max(len(m) for m in models))
    header = (f"  {'Model':<{name_w}}   "
              f"{'TTFT (s)':>14}   "
              f"{'Decode (tok/s)':>18}   "
              f"{'Wall (tok/s)':>16}")
    print("\n" + "=" * len(header))
    print("  BENCHMARK COMPARISON  (lower TTFT / higher tok/s is better)")
    print("=" * len(header))
    print(header)
    print("  " + "-" * (len(header) - 2))
    for i, m in enumerate(models):
        print(f"  {m:<{name_w}}   "
              f"{ttfts[i]:>10.4f}{badge(ttft_rank[i]):>4}   "
              f"{decodes[i]:>14.2f}{badge(decode_rank[i]):>4}   "
              f"{walls[i]:>12.2f}{badge(wall_rank[i]):>4}")
    print("=" * len(header))

    # Overall "fastest" = highest decode throughput.
    winner_i = decode_rank.index(1)
    print(f"\n  🏆 Fastest overall: {models[winner_i]}  "
          f"({decodes[winner_i]:.2f} tok/s decode, "
          f"{ttfts[winner_i]:.3f}s TTFT)\n")


def main():
    rows = []
    per_model = {}  # model -> median metrics across all its runs

    for model in MODELS:
        print_model_header(model)

        # Warmup. The first request pays model load cost and would skew run 1.
        print(f"  {'warmup':<12}", end=" ", flush=True)
        try:
            w = one_run(model, "hi")
            print(f"loaded in {w['load_s']:.3f}s")
        except Exception as e:
            print(f"SKIP ({e})")
            continue

        model_rows = []
        for label, prompt in PROMPTS:
            samples = []
            for i in range(RUNS_PER_COMBO):
                r = one_run(model, prompt)
                r["model"] = model
                r["prompt"] = label
                r["run"] = i + 1
                rows.append(r)
                model_rows.append(r)
                samples.append(r)
                print(f"  {label:<6} run {i+1}/{RUNS_PER_COMBO}   "
                      f"ttft={r['ttft_s']:6.3f}s   "
                      f"decode={r['decode_tps']:6.2f} tok/s   "
                      f"wall={r['wall_tps']:6.2f} tok/s")

            med_ttft = statistics.median(s["ttft_s"] for s in samples)
            med_dec = statistics.median(s["decode_tps"] for s in samples)
            med_wall = statistics.median(s["wall_tps"] for s in samples)
            print(f"  {label:<6} median     "
                  f"ttft={med_ttft:6.3f}s   "
                  f"decode={med_dec:6.2f} tok/s   "
                  f"wall={med_wall:6.2f} tok/s")

        per_model[model] = {
            "ttft_s": statistics.median(r["ttft_s"] for r in model_rows),
            "decode_tps": statistics.median(r["decode_tps"] for r in model_rows),
            "wall_tps": statistics.median(r["wall_tps"] for r in model_rows),
        }
        m = per_model[model]
        print(f"  {'OVERALL':<6}            "
              f"ttft={m['ttft_s']:6.3f}s   "
              f"decode={m['decode_tps']:6.2f} tok/s   "
              f"wall={m['wall_tps']:6.2f} tok/s")

    if not rows:
        print("\nNo results. Is `ollama serve` running?")
        return

    fields = ["model", "prompt", "run", "ttft_s", "decode_tps", "wall_tps",
              "output_tokens", "prompt_tokens", "load_s", "wall_s"]
    with open("results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    write_markdown(rows, per_model, "results.md")

    if len(per_model) >= 2:
        print_summary_table(per_model)

    print(f"  Wrote {len(rows)} rows to results.csv and results.md")


def write_markdown(rows, per_model, path):
    """Emit a Markdown report with a comparison table and per-run detail."""
    models = list(per_model.keys())
    ttfts = [per_model[m]["ttft_s"] for m in models]
    decodes = [per_model[m]["decode_tps"] for m in models]
    walls = [per_model[m]["wall_tps"] for m in models]

    ttft_rank = rank(ttfts, higher_is_better=False)
    decode_rank = rank(decodes, higher_is_better=True)
    wall_rank = rank(walls, higher_is_better=True)

    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "# Benchmark Results",
        "",
        f"_Generated: {ts}_",
        "",
        "## Comparison (median across all prompts and runs)",
        "",
        "Lower TTFT is better. Higher tok/s is better.",
        "",
        "| Model | TTFT (s) | Decode (tok/s) | Wall (tok/s) |",
        "|---|---:|---:|---:|",
    ]
    for i, m in enumerate(models):
        lines.append(
            f"| {m} "
            f"| {badge(ttft_rank[i]).strip()} {ttfts[i]:.3f} "
            f"| {badge(decode_rank[i]).strip()} {decodes[i]:.2f} "
            f"| {badge(wall_rank[i]).strip()} {walls[i]:.2f} |"
        )

    if models:
        winner_i = decode_rank.index(1)
        lines += [
            "",
            f"**🏆 Fastest overall:** `{models[winner_i]}` — "
            f"{decodes[winner_i]:.2f} tok/s decode, "
            f"{ttfts[winner_i]:.3f} s TTFT.",
        ]

    lines += [
        "",
        "## All runs",
        "",
        "| Model | Prompt | Run | TTFT (s) | Decode (tok/s) | Wall (tok/s) "
        "| Output tokens | Prompt tokens | Load (s) | Wall (s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['model']} | {r['prompt']} | {r['run']} "
            f"| {r['ttft_s']:.3f} | {r['decode_tps']:.2f} | {r['wall_tps']:.2f} "
            f"| {r['output_tokens']} | {r['prompt_tokens']} "
            f"| {r['load_s']:.3f} | {r['wall_s']:.3f} |"
        )

    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
