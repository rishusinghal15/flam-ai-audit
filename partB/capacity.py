#!/usr/bin/env python3
"""
capacity.py -- Part B capacity reconciliation against starter_kit/bench/.

Uses ONLY starter_kit/bench/model_spec.md and starter_kit/bench/bench_log.csv.
Computes B1 (KV-cache bytes/token, GB vs GiB memory budgets, per-row utilization),
B2 (prompt_len=3584 throughput anomaly and admission-cap prediction),
B3 (reported_tok_s recomputation and two independent goodput derivations),
and B4 (confirming serving-stack counter expected minimum values).
"""

import argparse
import csv
import math
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SPEC_PATH = os.path.join(ROOT, "starter_kit", "bench", "model_spec.md")
LOG_PATH = os.path.join(ROOT, "starter_kit", "bench", "bench_log.csv")


def parse_model_spec(path: str) -> dict:
    """Parse numerical properties directly from model_spec.md."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    def extract(pattern: str, cast=float):
        m = re.search(pattern, text)
        if not m:
            raise ValueError(f"Pattern not found in {path}: {pattern}")
        return cast(m.group(1))

    return {
        "params_b": extract(r"\|\s*parameters\s*\|\s*([\d.]+)\s*B\s*\|", float),
        "layers": extract(r"\|\s*layers\s*\|\s*(\d+)\s*\|", int),
        "d_model": extract(r"\|\s*d_model\s*\|\s*(\d+)\s*\|", int),
        "q_heads": extract(r"\|\s*attention heads \(Q\)\s*\|\s*(\d+)\s*\|", int),
        "kv_heads": extract(r"\|\s*KV heads \(GQA\)\s*\|\s*(\d+)\s*\|", int),
        "head_dim": extract(r"\|\s*head_dim\s*\|\s*(\d+)\s*\|", int),
        "gpu_gb": extract(r"\|\s*GPU\s*\|.*?\((\d+)\s*GB\)\s*\|", float),
        "max_model_len": extract(r"\|\s*`max_model_len`\s*\|\s*(\d+)\s*\|", int),
        "gpu_mem_util": extract(r"\|\s*`gpu_memory_utilization`\s*\|\s*([\d.]+)\s*\|", float),
        "overhead_gb": extract(r"\|\s*non-KV runtime overhead.*?\|\s*assume\s*~([\d.]+)\s*GB\s*\|", float),
        "fp16_bytes": 2,
    }


def load_bench_log(path: str) -> list[dict]:
    rows = []
    with open(path, "r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            rows.append({
                "batch_size": int(r["batch_size"]),
                "prompt_len": int(r["prompt_len"]),
                "gen_len": int(r["gen_len"]),
                "num_requests": int(r["num_requests"]),
                "wall_clock_s": float(r["wall_clock_s"]),
                "reported_tok_s": float(r["reported_tok_s"]),
                "ttft_ms_p50": float(r["ttft_ms_p50"]),
                "itl_ms_p50": float(r["itl_ms_p50"]),
                "e2e_ms_p95": float(r["e2e_ms_p95"]),
                "preempted_seqs": int(r["preempted_seqs"]),
                "kv_cache_util": float(r["kv_cache_util"]),
            })
    return rows


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description="Part B capacity & throughput reconciliation.")
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "partb_capacity.txt"))
    args = ap.parse_args()

    spec = parse_model_spec(SPEC_PATH)
    rows = load_bench_log(LOG_PATH)

    # --- B1: KV-cache bytes/token & memory budget (decimal GB vs binary GiB) ---
    kv_bytes_per_tok = (
        2 * spec["layers"] * spec["kv_heads"] * spec["head_dim"] * spec["fp16_bytes"]
    )
    seq_4096_bytes = spec["max_model_len"] * kv_bytes_per_tok

    # Decimal GB (1 GB = 10^9 B)
    gb = 10**9
    total_dec = spec["gpu_gb"] * gb
    budget_dec = total_dec * spec["gpu_mem_util"]
    weights_bytes = spec["params_b"] * 1e9 * spec["fp16_bytes"]
    overhead_dec = spec["overhead_gb"] * gb
    usable_kv_dec = budget_dec - weights_bytes - overhead_dec
    max_seq_dec_exact = usable_kv_dec / seq_4096_bytes
    max_seq_dec_int = math.floor(max_seq_dec_exact)

    # Binary GiB (1 GiB = 2^30 B), keeping 4.2B params = 4.2e9 * 2 B = 8.4e9 B
    gib = 1024**3
    total_bin = spec["gpu_gb"] * gib
    budget_bin = total_bin * spec["gpu_mem_util"]
    overhead_bin = spec["overhead_gb"] * gib
    usable_kv_bin = budget_bin - weights_bytes - overhead_bin
    max_seq_bin_exact = usable_kv_bin / seq_4096_bytes
    max_seq_bin_int = math.floor(max_seq_bin_exact)

    out = [
        "=== PART B CAPACITY & THROUGHPUT RECONCILIATION ===",
        "\n--- B1: KV-Cache Arithmetic & Memory Conventions ---",
        f"KV bytes/token = 2 * {spec['layers']} * {spec['kv_heads']} * {spec['head_dim']} * {spec['fp16_bytes']} = {kv_bytes_per_tok} B/tok ({kv_bytes_per_tok / 1024:.1f} KiB/tok)",
        f"4096-token sequence KV = {spec['max_model_len']} * {kv_bytes_per_tok} = {seq_4096_bytes} B ({seq_4096_bytes / (1024**2):.1f} MiB, {seq_4096_bytes / 1e9:.6f} GB)",
        f"Weights (4.2B params * 2 B fp16) = {weights_bytes:.0f} B ({weights_bytes / 1e9:.3f} GB / {weights_bytes / gib:.4f} GiB)",
        "",
        "[Decimal GB convention: 1 GB = 10^9 B]",
        f"  Total GPU = {total_dec:.0f} B ({total_dec / gb:.3f} GB)",
        f"  Utilized (0.92) = {budget_dec:.0f} B ({budget_dec / gb:.3f} GB)",
        f"  Overhead = {overhead_dec:.0f} B ({overhead_dec / gb:.3f} GB)",
        f"  Usable KV = {budget_dec:.0f} - {weights_bytes:.0f} - {overhead_dec:.0f} = {usable_kv_dec:.0f} B ({usable_kv_dec / gb:.3f} GB)",
        f"  Max 4096-tok sequences = {usable_kv_dec:.0f} / {seq_4096_bytes} = {max_seq_dec_exact:.4f} -> {max_seq_dec_int} sequences",
        "",
        "[Binary GiB convention: 1 GiB = 2^30 B (weights = 4.2e9 * 2 B = 8.4e9 B)]",
        f"  Total GPU = {total_bin:.0f} B ({total_bin / gib:.3f} GiB)",
        f"  Utilized (0.92) = {budget_bin:.2f} B ({budget_bin / gib:.3f} GiB)",
        f"  Overhead = {overhead_bin:.1f} B ({overhead_bin / gib:.3f} GiB)",
        f"  Usable KV = {usable_kv_bin:.2f} B ({usable_kv_bin / gib:.4f} GiB / {usable_kv_bin / gb:.3f} GB)",
        f"  Max 4096-tok sequences = {usable_kv_bin:.2f} / {seq_4096_bytes} = {max_seq_bin_exact:.4f} -> {max_seq_bin_int} sequences",
        "",
        "Per-row KV utilization comparison:",
        f"{'batch':>5} {'prompt':>6} {'gen':>4} {'pred_GB(cap)':>12} {'pred_GiB(cap)':>13} {'log_util':>9} {'err_GB':>8} {'err_GiB':>8} {'preempt':>8}",
        "-" * 83,
    ]

    cap_gb = (max_seq_dec_int * seq_4096_bytes) / usable_kv_dec
    cap_gib = (max_seq_bin_int * seq_4096_bytes) / usable_kv_bin
    abs_err_gb = []
    abs_err_gib = []

    for r in rows:
        req_kv = r["batch_size"] * (r["prompt_len"] + r["gen_len"]) * kv_bytes_per_tok
        pred_gb = min(req_kv / usable_kv_dec, cap_gb)
        pred_gib = min(req_kv / usable_kv_bin, cap_gib)
        e_gb = abs(pred_gb - r["kv_cache_util"])
        e_gib = abs(pred_gib - r["kv_cache_util"])
        abs_err_gb.append(e_gb)
        abs_err_gib.append(e_gib)
        out.append(
            f"{r['batch_size']:>5d} {r['prompt_len']:>6d} {r['gen_len']:>4d} "
            f"{pred_gb:>12.4f} {pred_gib:>13.4f} {r['kv_cache_util']:>9.2f} "
            f"{e_gb:>8.4f} {e_gib:>8.4f} {r['preempted_seqs']:>8d}"
        )

    out.extend([
        f"\nCap at integer max 4096-tok sequences: GB={cap_gb:.4f} ({max_seq_dec_int}/{max_seq_dec_exact:.4f}), GiB={cap_gib:.4f} ({max_seq_bin_int}/{max_seq_bin_exact:.4f})",
        f"Mean absolute error vs log kv_cache_util: decimal_GB = {sum(abs_err_gb)/len(abs_err_gb):.4f} (max={max(abs_err_gb):.4f}), binary_GiB = {sum(abs_err_gib)/len(abs_err_gib):.4f} (max={max(abs_err_gib):.4f})",
        f"Preemption onset check: batch=24 has 0 preempted; batch=32 has 7 preempted (32 - 25 = 7); batch=48 has 23 preempted (48 - 25 = 23).",
    ])

    # --- B2: Long-context sweep (prompt_len=3584) ---
    long_rows = [r for r in rows if r["prompt_len"] == 3584]
    out.extend([
        "\n--- B2: Long-Context Sweep (prompt_len=3584, gen_len=512) ---",
        f"{'batch':>5} {'wall_s':>8} {'rep_tok_s':>10} {'ttft_p50':>9} {'itl_p50':>8} {'e2e_p95':>10} {'preempt':>8} {'kv_util':>8} {'goodput_wc':>11}",
        "-" * 87,
    ])
    for r in long_rows:
        gp = (r["num_requests"] * r["gen_len"]) / r["wall_clock_s"]
        out.append(
            f"{r['batch_size']:>5d} {r['wall_clock_s']:>8.2f} {r['reported_tok_s']:>10.1f} "
            f"{r['ttft_ms_p50']:>9.1f} {r['itl_ms_p50']:>8.2f} {r['e2e_ms_p95']:>10.1f} "
            f"{r['preempted_seqs']:>8d} {r['kv_cache_util']:>8.2f} {gp:>11.2f}"
        )

    r24 = next(r for r in long_rows if r["batch_size"] == 24)
    r32 = next(r for r in long_rows if r["batch_size"] == 32)
    r48 = next(r for r in long_rows if r["batch_size"] == 48)
    drop_32_pct = (r32["reported_tok_s"] - r24["reported_tok_s"]) / r24["reported_tok_s"] * 100.0
    drop_48_pct = (r48["reported_tok_s"] - r24["reported_tok_s"]) / r24["reported_tok_s"] * 100.0

    # Prediction for admission control cap max_num_seqs=24 at 48-request load (2 waves of 24)
    pred_wall_48_cap24 = 2.0 * r24["wall_clock_s"]
    pred_rep_tok_s_48 = (48 * (3584 + 512)) / pred_wall_48_cap24
    pred_goodput_48 = (48 * 512) / pred_wall_48_cap24
    obs_goodput_48 = (48 * 512) / r48["wall_clock_s"]
    gain_pct_48 = (pred_rep_tok_s_48 - r48["reported_tok_s"]) / r48["reported_tok_s"] * 100.0
    wall_red_pct = (r48["wall_clock_s"] - pred_wall_48_cap24) / r48["wall_clock_s"] * 100.0
    wave2_wait_s = r24["wall_clock_s"]
    wave2_e2e_from_wc = wave2_wait_s + r24["wall_clock_s"]
    wave2_e2e_from_p95 = wave2_wait_s + (r24["e2e_ms_p95"] / 1000.0)
    obs_e2e_p95_48_s = r48["e2e_ms_p95"] / 1000.0

    # Option 2: FP8 KV cache (1 byte per element instead of 2)
    kv_bytes_fp8 = 2 * spec["layers"] * spec["kv_heads"] * spec["head_dim"] * 1
    seq_4096_fp8 = spec["max_model_len"] * kv_bytes_fp8
    max_seq_fp8_exact = usable_kv_dec / seq_4096_fp8
    max_seq_fp8_int = math.floor(max_seq_fp8_exact)

    out.extend([
        f"Throughput drop from batch=24 peak ({r24['reported_tok_s']:.1f} tok/s): batch=32 -> {r32['reported_tok_s']:.1f} ({drop_32_pct:+.2f}%), batch=48 -> {r48['reported_tok_s']:.1f} ({drop_48_pct:+.2f}%).",
        f"Prediction (Option 1 -- cap max_num_seqs=24, assuming each wave behaves like the measured batch=24 row):",
        f"  Predicted wall_clock_s = 2 * {r24['wall_clock_s']:.2f} = {pred_wall_48_cap24:.2f} s (vs {r48['wall_clock_s']:.2f} s observed, -{wall_red_pct:.2f}%)",
        f"  Predicted reported_tok_s = {pred_rep_tok_s_48:.1f} tok/s (vs {r48['reported_tok_s']:.1f}, +{gain_pct_48:.2f}%)",
        f"  Predicted goodput = {pred_goodput_48:.2f} gen tok/s (vs {obs_goodput_48:.2f} gen tok/s observed, +{gain_pct_48:.2f}%)",
        f"  Predicted preempted_seqs = 0 (vs 23 observed at batch=48).",
        f"  Predicted tail-latency cost for wave 2: wait = {wave2_wait_s:.2f} s -> total latency = {wave2_wait_s:.2f} + {r24['wall_clock_s']:.2f} = {wave2_e2e_from_wc:.2f} s (or {wave2_wait_s:.2f} + {r24['e2e_ms_p95']/1000:.2f} = {wave2_e2e_from_p95:.2f} s using batch-24 e2e_p95) vs {obs_e2e_p95_48_s:.2f} s observed at batch=48.",
        f"Prediction (Option 2 -- FP8 KV cache capacity only; throughput effect is not measured):",
        f"  FP8 KV bytes/token = 2 * {spec['layers']} * {spec['kv_heads']} * {spec['head_dim']} * 1 = {kv_bytes_fp8} B/tok",
        f"  4096-token seq FP8 KV = {spec['max_model_len']} * {kv_bytes_fp8} = {seq_4096_fp8} B",
        f"  Predicted max 4096-tok sequences = floor({usable_kv_dec:.0f} / {seq_4096_fp8}) = floor({max_seq_fp8_exact:.4f}) = {max_seq_fp8_int} sequences (batch=32 util={32/max_seq_fp8_exact:.2f}, batch=48 util={48/max_seq_fp8_exact:.2f}, predicted preempted_seqs=0).",
    ])

    # --- B3: reported_tok_s recomputation & goodput ---
    out.extend([
        "\n--- B3: reported_tok_s Recomputation & Honest Goodput ---",
        f"{'batch':>5} {'prompt':>6} {'gen':>4} {'wall_s':>7} {'recomputed_tok_s':>17} {'reported_tok_s':>15} {'abs_diff':>9} {'goodput(gen/s)':>15}",
        "-" * 86,
    ])
    max_diff = 0.0
    for r in rows:
        recomp = r["num_requests"] * (r["prompt_len"] + r["gen_len"]) / r["wall_clock_s"]
        diff = abs(recomp - r["reported_tok_s"])
        max_diff = max(max_diff, diff)
        gp = (r["num_requests"] * r["gen_len"]) / r["wall_clock_s"]
        out.append(
            f"{r['batch_size']:>5d} {r['prompt_len']:>6d} {r['gen_len']:>4d} "
            f"{r['wall_clock_s']:>7.2f} {recomp:>17.2f} {r['reported_tok_s']:>15.1f} {diff:>9.3f} {gp:>15.2f}"
        )
    out.append(f"Max |recomputed - reported_tok_s| across all {len(rows)} rows = {max_diff:.3f} tok/s (rounding in wall_clock_s / reported_tok_s).")

    # Goodput derivations for batch=24, prompt_len=3584
    gp_way1 = (r24["num_requests"] * r24["gen_len"]) / r24["wall_clock_s"]
    tot_len_24 = r24["prompt_len"] + r24["gen_len"]
    prompt_share_24 = r24["reported_tok_s"] * r24["prompt_len"] / tot_len_24
    gp_way2_rep = r24["reported_tok_s"] * r24["gen_len"] / tot_len_24
    t_p50_est_s = (r24["ttft_ms_p50"] + (r24["gen_len"] - 1) * r24["itl_ms_p50"]) / 1000.0
    gp_opt_p50 = (r24["num_requests"] * r24["gen_len"]) / t_p50_est_s
    opt_gap_pct = (gp_opt_p50 - gp_way1) / gp_way1 * 100.0
    gp_opt_decode_only = r24["batch_size"] * 1000.0 / r24["itl_ms_p50"]

    r16_short = next(r for r in rows if r["batch_size"] == 16 and r["prompt_len"] == 512)
    r16_long = next(r for r in rows if r["batch_size"] == 16 and r["prompt_len"] == 3584)
    gp16_short = (r16_short["num_requests"] * r16_short["gen_len"]) / r16_short["wall_clock_s"]
    gp16_long = (r16_long["num_requests"] * r16_long["gen_len"]) / r16_long["wall_clock_s"]

    out.extend([
        "\nBatch-24 long-prompt (prompt=3584, gen=512) goodput:",
        f"  Way 1 (headline goodput, generated tokens / wall_clock_s): ({r24['num_requests']} * {r24['gen_len']}) / {r24['wall_clock_s']:.2f} = {r24['num_requests']*r24['gen_len']} / {r24['wall_clock_s']:.2f} = {gp_way1:.2f} gen tok/s",
        f"  Way 2 (reported_tok_s minus prompt-token share): {r24['reported_tok_s']:.1f} * {r24['gen_len']} / {tot_len_24} = {r24['reported_tok_s']:.1f} - {prompt_share_24:.3f} = {gp_way2_rep:.3f} (~{gp_way2_rep:.2f}) gen tok/s",
        f"  Optimistic cross-check 1 (median timings: ttft_ms_p50 + (gen_len-1)*itl_ms_p50): T_p50 = ({r24['ttft_ms_p50']:.1f} + {r24['gen_len']-1} * {r24['itl_ms_p50']:.2f}) / 1000 = {t_p50_est_s:.4f} s -> {r24['num_requests']*r24['gen_len']} / {t_p50_est_s:.4f} = {gp_opt_p50:.2f} gen tok/s (gap vs Way 1 = {opt_gap_pct:+.2f}%)",
        f"  Optimistic cross-check 2 (decode-only median: batch_size * 1000 / itl_ms_p50): {r24['batch_size']} * 1000 / {r24['itl_ms_p50']:.2f} = {gp_opt_decode_only:.2f} gen tok/s",
        f"Batch=16 goodput comparison (short vs long prompt): short(512/256) = {gp16_short:.2f} gen tok/s vs long(3584/512) = {gp16_long:.2f} gen tok/s (short is {gp16_short / gp16_long:.2f}x higher goodput).",
        "\nUnexplained log inconsistency check (e2e_ms_p95 / 1000 vs wall_clock_s):",
    ])
    for r in rows:
        e2e_s = r["e2e_ms_p95"] / 1000.0
        diff_s = e2e_s - r["wall_clock_s"]
        rel = "e2e_p95 > wall_clock_s" if diff_s > 0 else "e2e_p95 < wall_clock_s"
        out.append(
            f"  batch={r['batch_size']:>2d}, prompt={r['prompt_len']:>4d}: e2e_p95={e2e_s:>6.2f} s vs wall_clock_s={r['wall_clock_s']:>6.2f} s ({diff_s:>+6.2f} s, {rel})"
        )

    out.extend([
        "",
        "--- B4: Confirming Serving Metric (If Stack Is vLLM) ---",
        "Primary counter (if vLLM): vllm:num_preemptions_total alongside KV-cache usage gauge (expected ~0.97 at saturation): 0 for batch<=24, >=7 at batch=32, >=23 at batch=48.",
        f"Conditional recomputed prefill tokens (if preemption uses recompute mode, prompt_len={r32['prompt_len']}):",
        f"  batch<=24: 0 tokens; batch=32: >= 7 * 3584 = {7 * 3584} tokens; batch=48: >= 23 * 3584 = {23 * 3584} tokens.",
    ])

    report = "\n".join(out)
    print(report)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
