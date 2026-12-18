#!/usr/bin/env python3
"""
H8: Check whether starter_kit/corpus_sample files are parallel line-by-line.

Prints all 10 (eng, hin) line pairs side-by-side with token/word/char counts,
plus per-line hin/eng token ratio dispersion compared against FLORES-200 devtest.
"""

import os
import random
import statistics
import sys

random.seed(1337)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "partA"))
import fertility_v0 as v0  # noqa: E402


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    encode = v0.load_tokenizer("gpt2")

    eng_sample = v0.read_lines(os.path.join(ROOT, "starter_kit", "corpus_sample", "eng_sample.txt"))
    hin_sample = v0.read_lines(os.path.join(ROOT, "starter_kit", "corpus_sample", "hin_sample.txt"))

    eng_flores = v0.read_lines(os.path.join(ROOT, "partA", "corpus", "eng_Latn.devtest"))
    hin_flores = v0.read_lines(os.path.join(ROOT, "partA", "corpus", "hin_Deva.devtest"))

    out_lines = ["H8: Line-by-line alignment inspection of starter_kit/corpus_sample vs FLORES-200"]
    out_lines.append(f"Sample lines: eng={len(eng_sample)}, hin={len(hin_sample)}\n")

    sample_tok_ratios = []
    for i, (e, h) in enumerate(zip(eng_sample, hin_sample), start=1):
        et = len(encode(e.lower()))
        ht = len(encode(h.lower()))
        ratio = ht / et
        sample_tok_ratios.append(ratio)
        out_lines.append(
            f"[Line {i}] eng_tok={et} eng_w={len(e.split())} | hin_tok={ht} hin_w={len(h.split())} | hin/eng_tok={ratio:.2f}x"
        )
        out_lines.append(f"  ENG: {e}")
        out_lines.append(f"  HIN: {h}")

    flores_tok_ratios = [
        len(encode(h.lower())) / len(encode(e.lower()))
        for e, h in zip(eng_flores, hin_flores)
    ]

    out_lines.append("\n=== Per-line hin_tok / eng_tok ratio dispersion ===")
    out_lines.append(
        f"sample (n={len(sample_tok_ratios)}): mean={statistics.mean(sample_tok_ratios):.3f}, "
        f"stdev={statistics.stdev(sample_tok_ratios):.3f}, "
        f"min={min(sample_tok_ratios):.3f}, max={max(sample_tok_ratios):.3f}"
    )
    out_lines.append(
        f"flores (n={len(flores_tok_ratios)}): mean={statistics.mean(flores_tok_ratios):.3f}, "
        f"stdev={statistics.stdev(flores_tok_ratios):.3f}, "
        f"min={min(flores_tok_ratios):.3f}, max={max(flores_tok_ratios):.3f}"
    )

    report = "\n".join(out_lines)
    print(report)
    out_path = os.path.join(ROOT, "results", "a2_h8_sample_alignment.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
