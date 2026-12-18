#!/usr/bin/env python3
"""
H3: len(line) code points vs grapheme clusters (regex \\X) vs UTF-8 bytes.

Changes ONLY the character denominator in v0.analyze while keeping NFC,
lowercasing, macro-averaging, and gpt2 tokenization identical to fertility_v0.py.
"""

import os
import random
import sys
import regex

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


def analyze_denominators(lines, encode):
    """Compute macro-averaged tokens per code point, grapheme cluster, and UTF-8 byte."""
    cp_ratios = []
    gr_ratios = []
    byte_ratios = []
    cp_counts = []
    gr_counts = []
    byte_counts = []
    for line in lines:
        line = line.lower()
        tokens = encode(line)
        n_cp = len(line)
        n_gr = len(regex.findall(r"\X", line))
        n_bytes = len(line.encode("utf-8"))
        cp_ratios.append(len(tokens) / n_cp)
        gr_ratios.append(len(tokens) / n_gr)
        byte_ratios.append(len(tokens) / n_bytes)
        cp_counts.append(n_cp)
        gr_counts.append(n_gr)
        byte_counts.append(n_bytes)
    n = len(lines)
    return {
        "avg_cp": sum(cp_counts) / n,
        "avg_gr": sum(gr_counts) / n,
        "avg_bytes": sum(byte_counts) / n,
        "tok_per_cp": sum(cp_ratios) / n,
        "tok_per_gr": sum(gr_ratios) / n,
        "tok_per_byte": sum(byte_ratios) / n,
    }


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    encode = v0.load_tokenizer("gpt2")

    out_lines = ["H3: len(line) code points vs grapheme clusters (\\X) vs UTF-8 bytes [tokenizer=gpt2]"]
    header = (
        f"{'corpus':<7} {'lang':<4} {'avg_cp':>7} {'avg_gr':>7} {'avg_B':>7} "
        f"{'tok/cp':>8} {'tok/gr':>8} {'tok/B':>8} "
        f"{'vs_eng(cp)':>10} {'vs_eng(gr)':>10} {'vs_eng(B)':>10}"
    )
    out_lines.append(header)
    out_lines.append("-" * len(header))

    for cname, langs in CORPORA.items():
        stats_by_lang = {}
        for lang, path in langs:
            lines = v0.read_lines(path)
            stats_by_lang[lang] = analyze_denominators(lines, encode)
        eng = stats_by_lang["eng"]
        for lang, _ in langs:
            s = stats_by_lang[lang]
            out_lines.append(
                f"{cname:<7} {lang:<4} {s['avg_cp']:>7.2f} {s['avg_gr']:>7.2f} {s['avg_bytes']:>7.2f} "
                f"{s['tok_per_cp']:>8.4f} {s['tok_per_gr']:>8.4f} {s['tok_per_byte']:>8.4f} "
                f"{s['tok_per_cp'] / eng['tok_per_cp']:>9.2f}x "
                f"{s['tok_per_gr'] / eng['tok_per_gr']:>9.2f}x "
                f"{s['tok_per_byte'] / eng['tok_per_byte']:>9.2f}x"
            )

    report = "\n".join(out_lines)
    print(report)
    out_path = os.path.join(ROOT, "results", "a2_h3_char_grapheme_bytes.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
