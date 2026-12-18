# Part B — Capacity Reconciliation & Throughput Audit

All numbers below come directly from [starter_kit/bench/model_spec.md](../starter_kit/bench/model_spec.md), [starter_kit/bench/bench_log.csv](../starter_kit/bench/bench_log.csv), and [results/partb_capacity.txt](../results/partb_capacity.txt) produced by [partB/capacity.py](capacity.py).

---

## B1 — KV-Cache Capacity & Log Reconciliation

### 1. Exact KV-cache bytes per token
From `model_spec.md` (`layers = 28`, `KV heads (GQA) = 8`, `head_dim = 128`, `KV cache precision = fp16` = `2` bytes):

$$\text{KV bytes/token} = 2 \text{ (K and V)} \times 28 \times 8 \times 128 \times 2 = 114{,}688\text{ bytes/token } (112.0\text{ KiB/token})$$

For one `4096`-token sequence (`max_model_len = 4096`):

$$4096 \times 114{,}688 = 469{,}762{,}048\text{ bytes } (448.0\text{ MiB} = 0.469762\text{ GB})$$

### 2. Weight memory, usable KV memory, and max concurrent 4096-token sequences

- **Weight memory** (`4.2 B` parameters in `fp16`, `2` bytes/param):
  `4.2e9 * 2 = 8,400,000,000` bytes (`8.400 GB` / `7.8231 GiB`).

- **Decimal GB convention (`1 GB = 10^9` bytes):**
  - Total GPU memory: `24 * 10^9 = 24,000,000,000` B (`24.000 GB`)
  - Utilized budget (`gpu_memory_utilization = 0.92`): `0.92 * 24,000,000,000 = 22,080,000,000` B (`22.080 GB`)
  - Non-KV overhead (`1.6 GB`): `1,600,000,000` B (`1.600 GB`)
  - Usable KV memory: `22,080,000,000 - 8,400,000,000 - 1,600,000,000 = 12,080,000,000` B (`12.080 GB`)
  - Max concurrent `4096`-token sequences: `12,080,000,000 / 469,762,048 = 25.7151` -> **`25` sequences**

- **Binary GiB convention (`1 GiB = 2^30 = 1,073,741,824` bytes, with `4.2e9 * 2 = 8,400,000,000` B weights):**
  - Total GPU memory: `24 * 2^30 = 25,769,803,776` B (`24.000 GiB`)
  - Utilized budget (`0.92`): `0.92 * 25,769,803,776 = 23,708,219,473.92` B (`22.080 GiB`)
  - Non-KV overhead (`1.6 GiB`): `1.6 * 2^30 = 1,717,986,918.4` B (`1.600 GiB`)
  - Usable KV memory: `23,708,219,473.92 - 8,400,000,000 - 1,717,986,918.4 = 13,590,232,555.52` B (`12.6569 GiB` / `13.590 GB`)
  - Max concurrent `4096`-token sequences: `13,590,232,555.52 / 469,762,048 = 28.9300` -> **`28` sequences**

### 3. Per-row predicted KV utilization vs. `bench_log.csv`
Formula: `min(batch_size * (prompt_len + gen_len) * 114688 / usable_KV_bytes, cap)`, where `cap = 25 / 25.7151 = 0.9722` (decimal GB) and `cap = 28 / 28.9300 = 0.9679` (binary GiB):

| `batch` | `prompt` | `gen` | `pred_GB(cap)` | `pred_GiB(cap)` | `kv_cache_util` | `err_GB` | `err_GiB` | `preempted_seqs` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 512 | 256 | 0.0073 | 0.0065 | 0.01 | 0.0027 | 0.0035 | 0 |
| 2 | 512 | 256 | 0.0146 | 0.0130 | 0.01 | 0.0046 | 0.0030 | 0 |
| 4 | 512 | 256 | 0.0292 | 0.0259 | 0.03 | 0.0008 | 0.0041 | 0 |
| 8 | 512 | 256 | 0.0583 | 0.0518 | 0.06 | 0.0017 | 0.0082 | 0 |
| 16 | 512 | 256 | 0.1167 | 0.1037 | 0.12 | 0.0033 | 0.0163 | 0 |
| 32 | 512 | 256 | 0.2333 | 0.2074 | 0.23 | 0.0033 | 0.0226 | 0 |
| 64 | 512 | 256 | 0.4667 | 0.4148 | 0.47 | 0.0033 | 0.0552 | 0 |
| 4 | 3584 | 512 | 0.1556 | 0.1383 | 0.16 | 0.0044 | 0.0217 | 0 |
| 8 | 3584 | 512 | 0.3111 | 0.2765 | 0.31 | 0.0011 | 0.0335 | 0 |
| 16 | 3584 | 512 | 0.6222 | 0.5531 | 0.62 | 0.0022 | 0.0669 | 0 |
| 24 | 3584 | 512 | 0.9333 | 0.8296 | 0.93 | 0.0033 | 0.1004 | 0 |
| 32 | 3584 | 512 | 0.9722 | 0.9679 | 0.97 | 0.0022 | 0.0021 | 7 |
| 48 | 3584 | 512 | 0.9722 | 0.9679 | 0.97 | 0.0022 | 0.0021 | 23 |

- **Matching convention:** **Decimal GB (`12.080 GB`, max `25` sequences)** matches the log across all `13` rows:
  - Mean absolute error against `kv_cache_util`: `0.0027` (`max = 0.0046`) for decimal GB vs `0.0261` (`max = 0.1004` at `batch=24`, predicting `0.8296` against `0.93` logged) for binary GiB.
  - Preemption onset confirms `25` max sequences: `batch=24` (`24 <= 25`) has `preempted_seqs = 0`, `batch=32` has `preempted_seqs = 7` (`32 - 25 = 7`), and `batch=48` has `preempted_seqs = 23` (`48 - 25 = 23`), while capped `kv_cache_util` hits `25 / 25.7151 = 0.9722 -> 0.97`.

---

## B2 — Long-Context Sweep (`prompt_len = 3584`) Anomaly & Mitigation

- **Anomaly:** Along the `prompt_len = 3584, gen_len = 512` sweep, `reported_tok_s` rises from `565.4` (`batch=4`) to `902.6` (`batch=8`), `1311.4` (`batch=16`), and peaks at **`1607.4 tok/s`** at `batch=24`, then **drops** to **`1384.0 tok/s` (`-13.90%`)** at `batch=32` and **`1298.5 tok/s` (`-19.22%`)** at `batch=48`.
- **Mechanism (citing specific rows/columns):**
  - At `batch=24`, `kv_cache_util = 0.93`, `preempted_seqs = 0`, `ttft_ms_p50 = 500.5 ms`, `e2e_ms_p95 = 69221.3 ms`, and `wall_clock_s = 61.16 s`.
  - Because `12.080 GB` of KV cache holds at most `25` concurrent `4096`-token sequences (B1), admitting `batch=32` or `batch=48` exhausts KV capacity (`kv_cache_util` saturates at `0.97`) and triggers scheduler preemption: `preempted_seqs` jumps from `0` (`batch=24`) to `7` (`batch=32`, `32 - 25 = 7`) and `23` (`batch=48`, `48 - 25 = 23`).
  - Preempted sequences lose their `3584`-token KV cache and must wait/re-prefill, driving `ttft_ms_p50` up (`500.5 -> 636.9 -> 955.4 ms`), `e2e_ms_p95` up (`69221.3 -> 97465.7 -> 105427.5 ms`), and `wall_clock_s` up (`61.16 -> 94.71 -> 151.41 s`), reducing overall throughput.
- **Proposed config / deployment changes (all predictions explicitly labeled):**
  - **Option 1 — Cap `max_num_seqs = 24` (`<= 25` capacity):**
    - *Assumption:* A `48`-request burst runs as two sequential waves of `24`, and each wave behaves like the measured `batch=24` row (`wall_clock_s = 61.16 s`, `reported_tok_s = 1607.4 tok/s`, `e2e_ms_p95 = 69.22 s`, `preempted_seqs = 0`).
    - *Prediction (throughput & preemptions):* `wall_clock_s = 2 * 61.16 = 122.32 s` (`-19.21%` vs `151.41 s` observed at `batch=48`), `reported_tok_s = (48 * 4096) / 122.32 = 1607.3 tok/s` (`+23.78%` vs `1298.5 tok/s`), generation goodput `= (48 * 512) / 122.32 = 200.92 gen tok/s` (`+23.78%` vs `162.31 gen tok/s`), and `preempted_seqs = 0` (vs `23` observed).
    - *Prediction (tail-latency cost):* Tail latency rises because Wave 2 waits `61.16 s` in queue while Wave 1 runs: total latency for Wave 2 is `61.16 + 61.16 = 122.32 s` (or `61.16 + 69.22 = 130.38 s` using the `batch=24` `e2e_ms_p95`), compared to `105.43 s` (`e2e_ms_p95`) observed at `batch=48`.
  - **Option 2 — FP8 KV cache (`1` byte per element instead of `2`):**
    - *Prediction (capacity only):* `KV bytes/token = 2 * 28 * 8 * 128 * 1 = 57,344 B/token`, so one `4096`-token sequence takes `4096 * 57,344 = 234,881,024 B`, yielding `floor(12,080,000,000 / 234,881,024) = floor(51.4303) = 51` concurrent `4096`-token sequences (predicted utilization `0.62` at `batch=32`, `0.93` at `batch=48`, and `preempted_seqs = 0`).
    - *Throughput caveat:* Throughput effect is not measured in `bench_log.csv` (no FP8 run exists), so no throughput prediction is made for Option 2.

---

## B3 — `reported_tok_s` Audit & Honest Goodput

### 1. Exact formula & recomputation across all 13 rows
`reported_tok_s` counts **total processed tokens (both input prompt tokens and generated output tokens) per second**:

$$\text{reported\_tok\_s} = \frac{\text{num\_requests} \times (\text{prompt\_len} + \text{gen\_len})}{\text{wall\_clock\_s}}$$

| `batch` | `prompt` | `gen` | `wall_s` | `recomputed_tok_s` | `reported_tok_s` | `abs_diff` | `goodput (gen/s)` |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 512 | 256 | 10.94 | 70.20 | 70.2 | 0.001 | 23.40 |
| 2 | 512 | 256 | 11.61 | 132.30 | 132.3 | 0.000 | 44.10 |
| 4 | 512 | 256 | 11.77 | 261.00 | 261.0 | 0.003 | 87.00 |
| 8 | 512 | 256 | 12.40 | 495.48 | 495.4 | 0.084 | 165.16 |
| 16 | 512 | 256 | 13.91 | 883.39 | 883.2 | 0.193 | 294.46 |
| 32 | 512 | 256 | 16.50 | 1489.45 | 1489.6 | 0.145 | 496.48 |
| 64 | 512 | 256 | 21.68 | 2267.16 | 2267.3 | 0.141 | 755.72 |
| 4 | 3584 | 512 | 28.98 | 565.36 | 565.4 | 0.045 | 70.67 |
| 8 | 3584 | 512 | 36.30 | 902.70 | 902.6 | 0.100 | 112.84 |
| 16 | 3584 | 512 | 49.97 | 1311.51 | 1311.4 | 0.107 | 163.94 |
| 24 | 3584 | 512 | 61.16 | 1607.33 | 1607.4 | 0.075 | 200.92 |
| 32 | 3584 | 512 | 94.71 | 1383.93 | 1384.0 | 0.070 | 172.99 |
| 48 | 3584 | 512 | 151.41 | 1298.51 | 1298.5 | 0.014 | 162.31 |

Max `|recomputed - reported_tok_s|` across all `13` rows is `0.193 tok/s` (from rounding in `wall_clock_s` and `reported_tok_s`).

### 2. Goodput derivations for `batch=24, prompt_len=3584, gen_len=512`
- **Way 1 — Generated tokens / `wall_clock_s` (headline goodput):**
  `(24 * 512) / 61.16 = 12288 / 61.16 = 200.92 gen tok/s`
- **Way 2 — `reported_tok_s` minus the prompt-token share (`reported_tok_s * gen_len / (prompt_len + gen_len)`):**
  `1607.4 * 512 / 4096 = 1607.4 - 1406.475 = 200.925` (`~200.93 gen tok/s`)
- **Optimistic cross-check 1 — Median timings (`ttft_ms_p50` + `(gen_len - 1) * itl_ms_p50`):**
  `T_p50 = (500.5 + 511 * 96.07) / 1000 = 49.5923 s` -> `12288 / 49.5923 = 247.78 gen tok/s` (`+23.33%` above Way 1).
  *Why the ~23% gap:* `ttft_ms_p50` and `itl_ms_p50` are medians, whereas `wall_clock_s` (`61.16 s`) is set by the slowest request in the batch finishing all `512` tokens.
- **Optimistic cross-check 2 — Decode-only median throughput (`batch_size * 1000 / itl_ms_p50`):**
  `24 * 1000 / 96.07 = 249.82 gen tok/s` (uses median ITL and excludes prefill `ttft_ms_p50` and tail stragglers).
- **Unexplained log inconsistency (`e2e_ms_p95` vs `wall_clock_s`):**
  Across the `12` rows from `batch=1` through `batch=32`, `e2e_ms_p95 / 1000` exceeds `wall_clock_s` (e.g., `batch=24, prompt=3584`: `69.22 s vs 61.16 s` (`+8.06 s`); `batch=32, prompt=3584`: `97.47 s vs 94.71 s` (`+2.76 s`); `batch=64, prompt=512`: `24.32 s vs 21.68 s` (`+2.64 s`)), whereas at `batch=48, prompt=3584` it is below `wall_clock_s` (`105.43 s vs 151.41 s`, `-45.98 s`). With simultaneous request submission, `e2e_p95` exceeding total `wall_clock_s` is an unexplained inconsistency in the log.

### 3. What `REPORT_v0.md` Section 2 should have said
- `REPORT_v0.md` compared `1311.4 tok/s` (`batch=16, prompt=3584`) against `883.2 tok/s` (`batch=16, prompt=512`) using `reported_tok_s`, where `3584/4096 = 87.5%` of the long-prompt total is input tokens. On generation goodput at `batch=16`, **short prompts deliver `294.46 gen tok/s` vs `163.94 gen tok/s` for long prompts (`1.80x` higher for short prompts)**.
- Linearly extrapolating `~1600 tok/s` at `batch=24` to `~3200 tok/s` at `batch=48` fails because `25` sequences is the KV-cache limit on this `24 GB` L4; `batch=48` actually drops to `1298.5 reported_tok_s` (`162.31 gen tok/s`).

---

## B4 — Confirming Serving-Stack Metric

`model_spec.md` does not name the serving stack, and **I could not verify exact metric names for this stack**.

- **If the stack is vLLM:** pull the preemption counter (**`vllm:num_preemptions_total`**) alongside the **KV-cache usage gauge** (`vllm:kv_cache_usage_perc`).
- **Expected values:** `0` preemption events for `batch <= 24`, **at least `7`** at `batch=32`, and **at least `23`** at `batch=48` (total preemption events >= unique preempted sequences, since a sequence can be preempted more than once), while the KV-cache usage gauge plateaus near **`0.97`** (`97%`).
- **Conditional recomputed-token check:** *If* preemption uses recompute mode (rather than CPU swap) with `prompt_len = 3584`, expect at least **`25,088` recomputed tokens** (`7 * 3584`) at `batch=32` and at least **`82,432` recomputed tokens** (`23 * 3584`) at `batch=48` (`0` for `batch <= 24`).
