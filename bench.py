#!/usr/bin/env python3
"""
Minimal local inference benchmark against Ollama.

Measures, per (model, prompt, run):
  ttft_any_s     time to first streamed content of ANY kind (thinking or answer)
  ttft_answer_s  time to first visible answer token; None if the model never
                 emitted a `response` chunk (e.g. reasoning ran out num_predict)
  decode_tps     Ollama's eval_count / eval_duration. For reasoning models this
                 is a MIXED thinking+answer rate — see answer_tps for a clean
                 answer-only estimate.
  answer_tps     client-side chunk-rate across the answer-streaming window.
                 Approximates answer tokens/sec (Ollama usually emits ~1 token
                 per chunk). None if 0 or 1 answer chunks arrived.
  wall_tps       Ollama's eval_count / wall_clock — also mixed for reasoning.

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

# Pinned to size-specific tags so `:latest` drift doesn't quietly change what
# is being measured. Verify against `ollama list` when re-running — the
# manifest ID (see README > Methodology) is the ground-truth pin.
MODELS = [
    "llama3.2:3b",
    "phi4-mini:3.8b",
    "gpt-oss:20b",
    "qwen3.5:9b",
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
    """Single streaming request. Returns a dict of measurements.

    Ollama chunks carry two independent content fields: `response` (visible
    answer tokens) and `thinking` (reasoning tokens, for models like qwen3.5
    and gpt-oss). We track both. If `response` is never non-empty for a run
    — e.g. reasoning consumed the entire num_predict budget — we record
    ttft_answer_s = None and answer_tps = None rather than silently
    substituting another value.
    """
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
    t_first_any = None      # absolute perf_counter time of first non-empty chunk
    t_first_answer = None   # absolute perf_counter time of first `response` chunk
    t_last_answer = None    # absolute perf_counter time of most recent `response` chunk
    answer_chunks = 0
    thinking_chunks = 0
    final = None

    with urllib.request.urlopen(req) as resp:
        for raw in resp:
            if not raw.strip():
                continue
            chunk = json.loads(raw)
            now = time.perf_counter()
            has_response = bool(chunk.get("response"))
            has_thinking = bool(chunk.get("thinking"))
            if (has_response or has_thinking) and t_first_any is None:
                t_first_any = now
            if has_response:
                if t_first_answer is None:
                    t_first_answer = now
                t_last_answer = now
                answer_chunks += 1
            if has_thinking:
                thinking_chunks += 1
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
    done_reason = final.get("done_reason", "")

    decode_tps = eval_count / (eval_ns / 1e9) if eval_ns else 0.0
    wall_tps = eval_count / wall if wall else 0.0

    ttft_any_s = t_first_any - t0 if t_first_any is not None else None
    ttft_answer_s = t_first_answer - t0 if t_first_answer is not None else None

    # answer_tps: inter-chunk rate over the answer-streaming window.
    # Needs >=2 answer chunks to have a nonzero window. Approximates
    # tokens/sec because Ollama typically streams ~1 token per chunk.
    if (answer_chunks >= 2
            and t_last_answer is not None
            and t_first_answer is not None
            and t_last_answer > t_first_answer):
        answer_tps = (answer_chunks - 1) / (t_last_answer - t_first_answer)
    else:
        answer_tps = None

    return {
        "ttft_any_s": round(ttft_any_s, 4) if ttft_any_s is not None else None,
        "ttft_answer_s": round(ttft_answer_s, 4) if ttft_answer_s is not None else None,
        "decode_tps": round(decode_tps, 2),
        "answer_tps": round(answer_tps, 2) if answer_tps is not None else None,
        "wall_tps": round(wall_tps, 2),
        "output_tokens": eval_count,
        "answer_chunks": answer_chunks,
        "thinking_chunks": thinking_chunks,
        "prompt_tokens": prompt_tokens,
        "load_s": round(load_ns / 1e9, 4),
        "wall_s": round(wall, 4),
        "done_reason": done_reason,
    }


def rank(values, higher_is_better):
    """1-based ranks parallel to values. None values get rank None (excluded)."""
    idxs = [i for i, v in enumerate(values) if v is not None]
    order = sorted(idxs, key=lambda i: -values[i] if higher_is_better else values[i])
    ranks = [None] * len(values)
    for pos, i in enumerate(order):
        ranks[i] = pos + 1
    return ranks


def rank_tag(r):
    """Small text badge for a rank. No leaderboard crown."""
    return "  --" if r is None else f"  #{r}"


def fmt_num(v, spec, unit=""):
    """Format v+unit with spec, or a same-width 'n/a' placeholder.

    unit is only appended when the value is real, so columns still align but
    empty cells don't read as 'n/as' or 'n/a tok/s'.
    """
    if v is None:
        width = int(spec.split(".")[0]) if "." in spec and spec.split(".")[0].isdigit() else 6
        return f"{'n/a':>{width + len(unit)}}"
    return format(v, spec) + unit


def median_or_none(values):
    """Median over values, skipping None. Returns None if all are None."""
    filtered = [v for v in values if v is not None]
    return statistics.median(filtered) if filtered else None


def summarize_model(model_rows):
    """Aggregate one model's runs into a summary dict."""
    successful_runs = sum(1 for r in model_rows if r["answer_chunks"] > 0)
    total_runs = len(model_rows)
    total_answer_chunks = sum(r["answer_chunks"] for r in model_rows)
    total_thinking_chunks = sum(r["thinking_chunks"] for r in model_rows)
    return {
        "ttft_any_s": median_or_none([r["ttft_any_s"] for r in model_rows]),
        "ttft_answer_s": median_or_none([r["ttft_answer_s"] for r in model_rows]),
        "answer_tps": median_or_none([r["answer_tps"] for r in model_rows]),
        "decode_tps": median_or_none([r["decode_tps"] for r in model_rows]),
        "wall_tps": median_or_none([r["wall_tps"] for r in model_rows]),
        "successful_runs": successful_runs,
        "total_runs": total_runs,
        "total_answer_chunks": total_answer_chunks,
        "total_thinking_chunks": total_thinking_chunks,
        # A model is "reasoning-heavy" if thinking dominates its output.
        # Used only to annotate rows, never to auto-exclude.
        "is_reasoning": total_thinking_chunks > total_answer_chunks,
    }


def print_model_header(model):
    bar = "─" * (len(model) + 4)
    print(f"\n{bar}\n  {model}\n{bar}")


def partition_for_ranking(per_model):
    """Split models into ranked (any successful run) and excluded (zero).

    Returns (ranked_models, excluded_reasons) where excluded_reasons maps
    model -> human-readable reason string.
    """
    ranked, excluded = [], {}
    for m, s in per_model.items():
        if s["successful_runs"] == 0:
            excluded[m] = (
                f"produced no visible answer in any of {s['total_runs']} runs "
                f"(reasoning consumed the num_predict={NUM_PREDICT} budget)"
            )
        else:
            ranked.append(m)
    return ranked, excluded


def print_summary_table(per_model):
    """Terminal comparison table with per-metric ranks and stated conditions."""
    ranked, excluded = partition_for_ranking(per_model)

    all_models = list(per_model.keys())
    name_w = max(len("Model"), max(len(m) for m in all_models))
    header = (f"  {'Model':<{name_w}}   "
              f"{'TTFT answer (s)':>18}   "
              f"{'Answer tok/s':>16}   "
              f"{'Wall tok/s':>14}   "
              f"{'Runs OK':>8}")
    bar_w = len(header)
    print("\n" + "=" * bar_w)
    print("  MEDIAN METRICS (lower TTFT better, higher tok/s better)")
    print("  Ranked among models that produced ≥1 visible answer.")
    print("  TTFT answer = time until first `response` token, NOT first thinking token.")
    print("  Answer tok/s = client-side chunk-rate over the answer window (approx).")
    print("=" * bar_w)
    print(header)
    print("  " + "-" * (bar_w - 2))

    # Compute ranks over the included set only.
    ttfts = [per_model[m]["ttft_answer_s"] if m in ranked else None for m in all_models]
    ans_tps = [per_model[m]["answer_tps"] if m in ranked else None for m in all_models]
    walls = [per_model[m]["wall_tps"] if m in ranked else None for m in all_models]
    ttft_r = rank(ttfts, higher_is_better=False)
    ans_r = rank(ans_tps, higher_is_better=True)
    wall_r = rank(walls, higher_is_better=True)

    for i, m in enumerate(all_models):
        s = per_model[m]
        runs = f"{s['successful_runs']}/{s['total_runs']}"
        print(f"  {m:<{name_w}}   "
              f"{fmt_num(ttfts[i], '12.3f')}{rank_tag(ttft_r[i]):>4}   "
              f"{fmt_num(ans_tps[i], '10.2f')}{rank_tag(ans_r[i]):>4}   "
              f"{fmt_num(walls[i], '8.2f')}{rank_tag(wall_r[i]):>4}   "
              f"{runs:>8}")
    print("=" * bar_w)

    if excluded:
        print("\n  Excluded from ranking:")
        for m, reason in excluded.items():
            print(f"    - {m}: {reason}")

    # Flag reasoning-heavy included models (their answer_tps is trustworthy,
    # but decode_tps/wall_tps are mixed with thinking tokens).
    heavy = [m for m in ranked if per_model[m]["is_reasoning"]]
    if heavy:
        print("\n  Note: mixed-token rows (thinking > answer tokens):")
        for m in heavy:
            s = per_model[m]
            print(f"    - {m}: {s['total_thinking_chunks']} thinking vs "
                  f"{s['total_answer_chunks']} answer chunks. "
                  f"`decode_tps` includes reasoning; prefer `answer_tps`.")
    print()


def print_run_line(label, i, r):
    """One-line per-run summary. Flags mixed and thinking-only rows."""
    flag = ""
    if r["answer_chunks"] == 0 and r["thinking_chunks"] > 0:
        flag = "  [thinking-only, no answer]"
    elif r["thinking_chunks"] > 0:
        flag = f"  [mixed: {r['thinking_chunks']} think / {r['answer_chunks']} answer chunks]"
    print(f"  {label:<6} run {i+1}/{RUNS_PER_COMBO}   "
          f"ttft_ans={fmt_num(r['ttft_answer_s'], '6.3f', 's')}   "
          f"ans={fmt_num(r['answer_tps'], '6.2f', ' tok/s')}   "
          f"wall={fmt_num(r['wall_tps'], '6.2f', ' tok/s')}{flag}")


def main():
    rows = []
    per_model = {}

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
                print_run_line(label, i, r)

            med_ttft = median_or_none([s["ttft_answer_s"] for s in samples])
            med_ans = median_or_none([s["answer_tps"] for s in samples])
            med_wall = median_or_none([s["wall_tps"] for s in samples])
            print(f"  {label:<6} median     "
                  f"ttft_ans={fmt_num(med_ttft, '6.3f', 's')}   "
                  f"ans={fmt_num(med_ans, '6.2f', ' tok/s')}   "
                  f"wall={fmt_num(med_wall, '6.2f', ' tok/s')}")

        per_model[model] = summarize_model(model_rows)
        s = per_model[model]
        print(f"  {'OVERALL':<6}            "
              f"ttft_ans={fmt_num(s['ttft_answer_s'], '6.3f', 's')}   "
              f"ans={fmt_num(s['answer_tps'], '6.2f', ' tok/s')}   "
              f"wall={fmt_num(s['wall_tps'], '6.2f', ' tok/s')}   "
              f"[{s['successful_runs']}/{s['total_runs']} runs produced answers]")

    if not rows:
        print("\nNo results. Is `ollama serve` running?")
        return

    fields = ["model", "prompt", "run",
              "ttft_any_s", "ttft_answer_s",
              "decode_tps", "answer_tps", "wall_tps",
              "output_tokens", "answer_chunks", "thinking_chunks",
              "prompt_tokens", "load_s", "wall_s", "done_reason"]
    with open("results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        # csv.DictWriter writes None as empty string by default — exactly
        # what we want for failed measurements.
        writer.writerows({k: r.get(k) for k in fields} for r in rows)

    write_markdown(rows, per_model, "results.md")

    if len(per_model) >= 2:
        print_summary_table(per_model)

    print(f"  Wrote {len(rows)} rows to results.csv and results.md")


def _md_num(v, spec):
    """Format v for Markdown table cells. '—' for None."""
    return "—" if v is None else format(v, spec)


def write_markdown(rows, per_model, path):
    """Emit a Markdown report with a comparison table and per-run detail."""
    all_models = list(per_model.keys())
    ranked, excluded = partition_for_ranking(per_model)

    ttfts = [per_model[m]["ttft_answer_s"] if m in ranked else None for m in all_models]
    ans_tps = [per_model[m]["answer_tps"] if m in ranked else None for m in all_models]
    walls = [per_model[m]["wall_tps"] if m in ranked else None for m in all_models]
    ttft_r = rank(ttfts, higher_is_better=False)
    ans_r = rank(ans_tps, higher_is_better=True)
    wall_r = rank(walls, higher_is_better=True)

    def _rank_md(r):
        return "" if r is None else f" (#{r})"

    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "# Benchmark Results",
        "",
        f"_Generated: {ts}_",
        "",
        "## Comparison (median across all prompts and runs)",
        "",
        "Metrics use **answer-only** timings so reasoning models are comparable "
        "to non-reasoning ones on the same axis. `decode_tps` (Ollama's "
        "eval_count/eval_duration) is included per-run in the full table below "
        "but is not ranked here because it mixes thinking and answer tokens "
        "for reasoning models.",
        "",
        "Per-metric ranks (`#N`) are computed only among models that produced "
        "at least one visible answer. Ties are broken by input order.",
        "",
        "| Model | TTFT answer (s) | Answer tok/s | Wall tok/s | Runs with answer |",
        "|---|---:|---:|---:|---:|",
    ]
    for i, m in enumerate(all_models):
        s = per_model[m]
        lines.append(
            f"| `{m}` "
            f"| {_md_num(ttfts[i], '.3f')}{_rank_md(ttft_r[i])} "
            f"| {_md_num(ans_tps[i], '.2f')}{_rank_md(ans_r[i])} "
            f"| {_md_num(walls[i], '.2f')}{_rank_md(wall_r[i])} "
            f"| {s['successful_runs']}/{s['total_runs']} |"
        )

    if excluded:
        lines += ["", "### Excluded from ranking", ""]
        for m, reason in excluded.items():
            lines.append(f"- `{m}` — {reason}")

    heavy = [m for m in ranked if per_model[m]["is_reasoning"]]
    if heavy:
        lines += ["", "### Mixed-token models (included, but caveat)", ""]
        for m in heavy:
            s = per_model[m]
            lines.append(
                f"- `{m}`: {s['total_thinking_chunks']} thinking vs "
                f"{s['total_answer_chunks']} answer chunks across all runs. "
                f"`decode_tps` and `wall_tps` count thinking tokens too. "
                f"Prefer `answer_tps` for a comparable answer-throughput number."
            )

    lines += [
        "",
        "## All runs",
        "",
        "Empty cells mean the value could not be measured (no fallback substituted).",
        "",
        "| Model | Prompt | Run | TTFT any (s) | TTFT answer (s) "
        "| Decode tok/s (mixed) | Answer tok/s | Wall tok/s "
        "| Output tokens | Answer chunks | Thinking chunks "
        "| Prompt tokens | Load (s) | Wall (s) | done_reason |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['model']}` | {r['prompt']} | {r['run']} "
            f"| {_md_num(r['ttft_any_s'], '.3f')} "
            f"| {_md_num(r['ttft_answer_s'], '.3f')} "
            f"| {_md_num(r['decode_tps'], '.2f')} "
            f"| {_md_num(r['answer_tps'], '.2f')} "
            f"| {_md_num(r['wall_tps'], '.2f')} "
            f"| {r['output_tokens']} "
            f"| {r['answer_chunks']} | {r['thinking_chunks']} "
            f"| {r['prompt_tokens']} "
            f"| {_md_num(r['load_s'], '.3f')} "
            f"| {_md_num(r['wall_s'], '.3f')} "
            f"| {r.get('done_reason', '')} |"
        )

    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
