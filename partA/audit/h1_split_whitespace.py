#!/usr/bin/env python3
"""
H1: line.split(" ") vs line.split() in fertility_v0.py.

Changes ONLY word splitting (split(" ") -> split()) while keeping NFC,
lowercasing, macro-averaging, and gpt2 tokenization identical to fertility_v0.py.
"""

import os
import random
import sys

random.seed(1337)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "partA"))
import fertility_v0 as v0  # noqa: E402

CORPORA = {
    "sample": [
        ("eng", os.path.join(ROOT, "starter_kit", "corpus_sample", "eng_sample.txt")),
        ("hin", os.path.join(ROOT, "starter_kit", "corpus_sample", "hin_sample.txt")),
    ],
    "flores": [
        ("eng", os.path.join(ROOT, "partA", "corpus", "eng_Latn.devtest")),
        ("hin", os.path.join(ROOT, "partA", "corpus", "hin_Deva.devtest")),
        ("kan", os.path.join(ROOT, "partA", "corpus", "kan_Knda.devtest")),
        ("tam", os.path.join(ROOT, "partA", "corpus", "tam_Taml.devtest")),
        ("tel", os.path.join(ROOT, "partA", "corpus", "tel_Telu.devtest")),
    ],
}


def analyze_split_whitespace(lines, encode):
    """Exact copy of v0.analyze, changing ONLY line.split(' ') -> line.split()."""
    per_line_fert = []
    for line in lines:
        line = line.lower()
        tokens = encode(line)
        words = line.split()
        per_line_fert.append(len(tokens) / len(words))
    return sum(per_line_fert) / len(per_line_fert)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    encode = v0.load_tokenizer("gpt2")

    out_lines = []
    header = (
        f"{'corpus':<8} {'lang':<5} {'dbl_sp_lines':>12} {'diff_wc_lines':>13} "
        f"{'before(split\" \")':>16} {'after(split())':>15} {'delta':>9} {'pct_chg':>9} {'dir'}"
    )
    out_lines.append("H1: line.split(' ') vs line.split() [tokenizer=gpt2]")
    out_lines.append(header)
    out_lines.append("-" * len(header))

    for cname, langs in CORPORA.items():
        for lang, path in langs:
            lines = v0.read_lines(path)
            dbl_sp = sum(1 for ln in lines if "  " in ln)
            diff_wc = sum(1 for ln in lines if len(ln.split(" ")) != len(ln.split()))
            before_fert, _ = v0.analyze(lines, encode)
            after_fert = analyze_split_whitespace(lines, encode)
            delta = after_fert - before_fert
            pct = (delta / before_fert) * 100.0
            direction = "higher" if delta > 0 else ("lower" if delta < 0 else "unchanged")
            out_lines.append(
                f"{cname:<8} {lang:<5} {dbl_sp:>12d} {diff_wc:>13d} "
                f"{before_fert:>16.4f} {after_fert:>15.4f} {delta:>+9.4f} {pct:>+8.2f}% {direction}"
            )

    kan_path = os.path.join(ROOT, "partA", "corpus", "kan_Knda.devtest")
    kan_lines = v0.read_lines(kan_path)
    kan_dbl = [(i + 1, ln) for i, ln in enumerate(kan_lines) if "  " in ln]
    out_lines.append("\nFirst 3 FLORES Kannada lines with double spaces (repr + space code points):")
    for line_num, ln in kan_dbl[:3]:
        idx = ln.index("  ")
        pair = ln[idx : idx + 2]
        codes = [f"U+{ord(c):04X}" for c in pair]
        out_lines.append(f"  Line {line_num} slice_codes={codes}: {repr(ln)}")

    report = "\n".join(out_lines)
    print(report)
    out_path = os.path.join(ROOT, "results", "a2_h1_split_whitespace.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
