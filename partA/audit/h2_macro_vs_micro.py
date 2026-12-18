#!/usr/bin/env python3
"""
H2: Macro-average of per-line ratios vs micro-average (total tokens / total words).

Changes ONLY ratio aggregation while keeping NFC, lowercasing, split(" "),
and gpt2 tokenization identical to fertility_v0.py.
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


def analyze_micro(lines, encode):
    """Micro-average: total tokens / total words, total tokens / total chars."""
    total_tok = 0
    total_words = 0
    total_chars = 0
    for line in lines:
        line = line.lower()
        tokens = encode(line)
        words = line.split(" ")
        total_tok += len(tokens)
        total_words += len(words)
        total_chars += len(line)
    return total_tok / total_words, total_tok / total_chars


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    encode = v0.load_tokenizer("gpt2")

    out_lines = ["H2: Macro-average (v0) vs Micro-average (total/total) [tokenizer=gpt2]"]
    header = (
        f"{'corpus':<8} {'lang':<5} {'macro_fert':>11} {'micro_fert':>11} {'fert_d':>9} {'fert_pct':>9} "
        f"{'macro_tpc':>10} {'micro_tpc':>10} {'tpc_d':>9} {'tpc_pct':>9}"
    )
    out_lines.append(header)
    out_lines.append("-" * len(header))

    for cname, langs in CORPORA.items():
        for lang, path in langs:
            lines = v0.read_lines(path)
            macro_fert, macro_tpc = v0.analyze(lines, encode)
            micro_fert, micro_tpc = analyze_micro(lines, encode)
            fd = micro_fert - macro_fert
            fpct = (fd / macro_fert) * 100.0
            td = micro_tpc - macro_tpc
            tpct = (td / macro_tpc) * 100.0
            out_lines.append(
                f"{cname:<8} {lang:<5} {macro_fert:>11.4f} {micro_fert:>11.4f} {fd:>+9.4f} {fpct:>+8.2f}% "
                f"{macro_tpc:>10.4f} {micro_tpc:>10.4f} {td:>+9.4f} {tpct:>+8.2f}%"
            )

    report = "\n".join(out_lines)
    print(report)
    out_path = os.path.join(ROOT, "results", "a2_h2_macro_vs_micro.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
