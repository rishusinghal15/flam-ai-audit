#!/usr/bin/env python3
"""
corrected_analysis.py -- Task A3 cross-language tokenizer comparison (tables & charts only).

Corpus: FLORES-200 devtest (eng, hin, kan, tam, tel; 1012 parallel sentences).
Preprocessing: NFC normalization, original casing (no lowercasing), add_special_tokens=False.
Tokenizers: gpt2 (tiktoken), FacebookAI/xlm-roberta-base, google/muril-base-cased.
Denominators (micro-averaged): per_sentence, per_utf8_byte, per_grapheme, per_word.
Bootstrap CI: 95% paired bootstrap over sentences (seed=1337, 1000 resamples) for per_sentence ratio.
"""

import argparse
import csv
import os
import random
import subprocess
import sys
import unicodedata

import numpy as np
import regex

SEED = 1337
N_BOOT = 1000

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LANGS = [
    ("eng", os.path.join(ROOT, "partA", "corpus", "eng_Latn.devtest")),
    ("hin", os.path.join(ROOT, "partA", "corpus", "hin_Deva.devtest")),
    ("kan", os.path.join(ROOT, "partA", "corpus", "kan_Knda.devtest")),
    ("tam", os.path.join(ROOT, "partA", "corpus", "tam_Taml.devtest")),
    ("tel", os.path.join(ROOT, "partA", "corpus", "tel_Telu.devtest")),
]

DENOMS = [
    ("per_sentence", "Tokens / parallel sentence", "a3_chart_per_sentence.png"),
    ("per_utf8_byte", "Tokens / UTF-8 byte", "a3_chart_per_utf8_byte.png"),
    ("per_grapheme", "Tokens / grapheme cluster (\\X)", "a3_chart_per_grapheme.png"),
    ("per_word", "Tokens / whitespace word (split())", "a3_chart_per_word.png"),
]


def load_nfc_lines(path: str) -> list[str]:
    """Read lines, strip trailing newline/whitespace, and apply NFC normalization."""
    lines = []
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            lines.append(unicodedata.normalize("NFC", line))
    return lines


def load_tokenizers():
    """Load the 4 cached tokenizers (no model weights)."""
    import tiktoken
    from transformers import AutoTokenizer

    gpt2 = tiktoken.get_encoding("gpt2")
    xlmr = AutoTokenizer.from_pretrained("FacebookAI/xlm-roberta-base", local_files_only=True)
    muril = AutoTokenizer.from_pretrained("google/muril-base-cased", local_files_only=True)
    qwen = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-0.5B", local_files_only=True)

    return [
        ("gpt2", gpt2.n_vocab, lambda s: gpt2.encode(s)),
        ("xlm-roberta-base", len(xlmr), lambda s: xlmr.encode(s, add_special_tokens=False)),
        ("google/muril-base-cased", len(muril), lambda s: muril.encode(s, add_special_tokens=False)),
        ("Qwen/Qwen2.5-0.5B", len(qwen), lambda s: qwen.encode(s, add_special_tokens=False)),
    ]


def compute_rows(seed: int, n_boot: int) -> list[dict]:
    """Compute micro-averaged metrics, ratios to English, and paired bootstrap CIs."""
    random.seed(seed)
    np.random.seed(seed)

    corpus = {}
    line_denoms = {}
    for lang, path in LANGS:
        lines = load_nfc_lines(path)
        corpus[lang] = lines
        line_denoms[lang] = {
            "per_sentence": np.ones(len(lines), dtype=np.int64),
            "per_utf8_byte": np.array([len(ln.encode("utf-8")) for ln in lines], dtype=np.int64),
            "per_grapheme": np.array([len(regex.findall(r"\X", ln)) for ln in lines], dtype=np.int64),
            "per_word": np.array([len(ln.split()) for ln in lines], dtype=np.int64),
        }

    n_sent = len(corpus["eng"])
    rng = np.random.default_rng(seed)
    boot_idx = rng.integers(0, n_sent, size=(n_boot, n_sent))

    rows = []
    for tok_name, vocab_size, encode in load_tokenizers():
        tok_arrays = {}
        for lang, _ in LANGS:
            tok_arrays[lang] = np.array([len(encode(ln)) for ln in corpus[lang]], dtype=np.int64)

        eng_tok = tok_arrays["eng"]
        eng_tok_per_sent = float(eng_tok.sum()) / n_sent
        eng_boot_sums = eng_tok[boot_idx].sum(axis=1).astype(np.float64)

        # Precompute English micro-averaged value per denominator for this tokenizer
        eng_values = {
            dname: float(eng_tok.sum()) / float(line_denoms["eng"][dname].sum())
            for dname, _, _ in DENOMS
        }

        for dname, _, _ in DENOMS:
            for lang, _ in LANGS:
                t_arr = tok_arrays[lang]
                d_arr = line_denoms[lang][dname]
                tot_t = int(t_arr.sum())
                tot_d = int(d_arr.sum())
                val = tot_t / tot_d
                ratio = val / eng_values[dname]

                if dname == "per_sentence":
                    if lang == "eng":
                        ci_low, ci_high = 1.0, 1.0
                    else:
                        lang_boot_sums = t_arr[boot_idx].sum(axis=1).astype(np.float64)
                        boot_ratios = lang_boot_sums / eng_boot_sums
                        ci_low, ci_high = [float(x) for x in np.percentile(boot_ratios, [2.5, 97.5])]
                    ci_low_str = f"{ci_low:.4f}"
                    ci_high_str = f"{ci_high:.4f}"
                else:
                    ci_low_str = ""
                    ci_high_str = ""

                rows.append({
                    "tokenizer": tok_name,
                    "vocab_size": vocab_size,
                    "language": lang,
                    "denominator": dname,
                    "n_sentences": n_sent,
                    "total_tokens": tot_t,
                    "total_denom": tot_d,
                    "value": f"{val:.6f}",
                    "eng_value": f"{eng_values[dname]:.6f}",
                    "ratio_to_eng": f"{ratio:.6f}",
                    "eng_tok_per_sent": f"{eng_tok_per_sent:.6f}",
                    "ci95_low": ci_low_str,
                    "ci95_high": ci_high_str,
                })
    return rows


def write_csv(rows: list[dict], csv_path: str) -> None:
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    fieldnames = list(rows[0].keys())
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def make_charts(rows: list[dict], out_dir: str) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    lang_order = [lang for lang, _ in LANGS]
    tok_order = ["gpt2", "xlm-roberta-base", "google/muril-base-cased", "Qwen/Qwen2.5-0.5B"]
    colors = ["#4C78A8", "#F58518", "#54A24B", "#E45756"]
    saved = []

    for dname, ylabel, fname in DENOMS:
        subset = [r for r in rows if r["denominator"] == dname]
        lookup = {(r["tokenizer"], r["language"]): float(r["value"]) for r in subset}
        vmap = {r["tokenizer"]: r["vocab_size"] for r in subset}

        x = np.arange(len(lang_order))
        width = 0.20
        fig, ax = plt.subplots(figsize=(10, 5.0), dpi=150)

        for idx, tname in enumerate(tok_order):
            vals = [lookup[(tname, lang)] for lang in lang_order]
            offset = (idx - 1.5) * width
            bars = ax.bar(x + offset, vals, width, label=f"{tname} (V={vmap[tname]})", color=colors[idx])
            for bar, val in zip(bars, vals):
                fmt = f"{val:.1f}" if dname == "per_sentence" else f"{val:.2f}"
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    bar.get_height(),
                    fmt,
                    ha="center",
                    va="bottom",
                    fontsize=6.5,
                )

        ax.set_xticks(x)
        ax.set_xticklabels(lang_order)
        ax.set_ylabel(ylabel)
        ax.set_title(f"FLORES-200 devtest (n=1012, NFC, raw case): {ylabel}")
        ax.legend(frameon=True, fontsize=8)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        fig.tight_layout()

        out_path = os.path.join(out_dir, fname)
        fig.savefig(out_path)
        plt.close(fig)
        saved.append(out_path)
    return saved


def format_main_table(rows: list[dict]) -> str:
    out = [
        "=== A3 Corrected Analysis (FLORES-200 devtest, n=1012, NFC, no lowercasing, micro-averaged) ===",
        "\n--- English baseline tokens / sentence by tokenizer ---",
    ]
    seen_toks = []
    for r in rows:
        if r["tokenizer"] not in seen_toks:
            seen_toks.append(r["tokenizer"])
            out.append(f"  {r['tokenizer']:<24} (vocab={r['vocab_size']}): eng = {float(r['eng_tok_per_sent']):.2f} tok/sent")

    for dname, ylabel, _ in DENOMS:
        out.append(f"\n--- Denominator: {dname} ({ylabel}) ---")
        if dname == "per_sentence":
            hdr = f"{'tokenizer':<24} {'lang':<5} {'total_tok':>10} {'value':>9} {'ratio/eng':>10} {'95% CI (ratio)':>20}"
        else:
            hdr = f"{'tokenizer':<24} {'lang':<5} {'total_tok':>10} {'total_denom':>12} {'value':>9} {'ratio/eng':>10}"
        out.append(hdr)
        out.append("-" * len(hdr))
        for r in rows:
            if r["denominator"] != dname:
                continue
            val = float(r["value"])
            rat = float(r["ratio_to_eng"])
            if dname == "per_sentence":
                ci = f"[{r['ci95_low']}, {r['ci95_high']}]"
                out.append(
                    f"{r['tokenizer']:<24} {r['language']:<5} {r['total_tokens']:>10d} "
                    f"{val:>9.2f} {rat:>9.2f}x {ci:>20}"
                )
            else:
                out.append(
                    f"{r['tokenizer']:<24} {r['language']:<5} {r['total_tokens']:>10d} "
                    f"{r['total_denom']:>12d} {val:>9.4f} {rat:>9.2f}x"
                )
    return "\n".join(out)


def verify_reproducibility(csv_path: str) -> None:
    """Re-run script from scratch in a fresh Python process and verify byte-exact CSV match."""
    tmp_csv = csv_path + ".repro_check.tmp"
    cmd = [sys.executable, os.path.abspath(__file__), "--csv", tmp_csv, "--no-charts", "--no-print"]
    subprocess.run(cmd, check=True)
    with open(csv_path, "rb") as f1, open(tmp_csv, "rb") as f2:
        b1 = f1.read()
        b2 = f2.read()
    os.remove(tmp_csv)
    if b1 != b2:
        raise AssertionError("Reproducibility check FAILED: fresh CSV run differs from saved CSV!")
    print(f"\nReproducibility check PASSED: fresh run matches {csv_path} byte-for-byte ({len(b1)} bytes).")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description="A3 corrected cross-language tokenizer analysis.")
    ap.add_argument("--csv", default=os.path.join(ROOT, "results", "a3_table.csv"))
    ap.add_argument("--summary", default=os.path.join(ROOT, "results", "a3_summary.txt"))
    ap.add_argument("--charts-dir", default=os.path.join(ROOT, "results"))
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--n-boot", type=int, default=N_BOOT)
    ap.add_argument("--no-charts", action="store_true")
    ap.add_argument("--no-print", action="store_true")
    ap.add_argument("--verify", action="store_true", help="Re-run from scratch and verify exact CSV match.")
    args = ap.parse_args()

    rows = compute_rows(args.seed, args.n_boot)
    write_csv(rows, args.csv)

    table_str = format_main_table(rows)
    if not args.no_print:
        print(table_str)
        os.makedirs(os.path.dirname(args.summary), exist_ok=True)
        with open(args.summary, "w", encoding="utf-8") as f:
            f.write(table_str + "\n")

    if not args.no_charts:
        charts = make_charts(rows, args.charts_dir)
        print("\nSaved charts:")
        for c in charts:
            print(f"  - {c}")

    if args.verify:
        verify_reproducibility(args.csv)


if __name__ == "__main__":
    main()
