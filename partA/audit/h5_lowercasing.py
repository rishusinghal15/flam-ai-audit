#!/usr/bin/env python3
"""
H5: Effect of line.lower() in fertility_v0.py.

Changes ONLY line.lower() -> preserve original case while keeping NFC,
split(" "), macro-averaging, and gpt2 tokenization identical to fertility_v0.py.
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


def analyze_no_lower(lines, encode):
    """Exact copy of v0.analyze, omitting line = line.lower()."""
    per_line_fert = []
    per_line_tpc = []
    for line in lines:
        tokens = encode(line)
        words = line.split(" ")
        chars = len(line)
        per_line_fert.append(len(tokens) / len(words))
        per_line_tpc.append(len(tokens) / chars)
    n = len(per_line_fert)
    return sum(per_line_fert) / n, sum(per_line_tpc) / n


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    encode = v0.load_tokenizer("gpt2")

    out_lines = ["H5: line.lower() (v0 before) vs original case (after) [tokenizer=gpt2]"]
    header = (
        f"{'corpus':<7} {'lang':<4} {'chg_lines':>9} "
        f"{'before_fert':>11} {'after_fert':>11} {'fert_d':>9} {'pct_vs_v0':>10} {'pct_vs_orig':>12} "
        f"{'before_tpc':>10} {'after_tpc':>10}"
    )
    out_lines.append(header)
    out_lines.append("-" * len(header))

    for cname, langs in CORPORA.items():
        before_by_lang = {}
        after_by_lang = {}
        for lang, path in langs:
            lines = v0.read_lines(path)
            changed = sum(1 for ln in lines if ln != ln.lower())
            bf, bt = v0.analyze(lines, encode)
            af, at = analyze_no_lower(lines, encode)
            before_by_lang[lang] = bf
            after_by_lang[lang] = af
            fd = af - bf
            pct_vs_v0 = (fd / bf) * 100.0
            pct_vs_orig = ((bf - af) / af) * 100.0
            out_lines.append(
                f"{cname:<7} {lang:<4} {changed:>9d} "
                f"{bf:>11.4f} {af:>11.4f} {fd:>+9.4f} {pct_vs_v0:>+9.2f}% {pct_vs_orig:>+11.2f}% "
                f"{bt:>10.4f} {at:>10.4f}"
            )
        out_lines.append(f"  [{cname}] eng-relative fertility ratios:")
        for lang, _ in langs[1:]:
            r_before = before_by_lang[lang] / before_by_lang["eng"]
            r_after = after_by_lang[lang] / after_by_lang["eng"]
            out_lines.append(
                f"    {lang}/eng: before(lower)={r_before:.4f}x -> after(raw)={r_after:.4f}x "
                f"(delta={r_after - r_before:+.4f}x)"
            )

    hin_path = os.path.join(ROOT, "partA", "corpus", "hin_Deva.devtest")
    hin_lines = v0.read_lines(hin_path)
    changed_hin = [(i + 1, ln, ln.lower()) for i, ln in enumerate(hin_lines) if ln != ln.lower()]
    out_lines.append("\nFirst 3 FLORES Hindi lines changed by line.lower() (exact differing characters):")
    for line_num, orig, low in changed_hin[:3]:
        diff_chars = [f"{a}->{b}" for a, b in zip(orig, low) if a != b]
        out_lines.append(f"  Line {line_num} diffs={diff_chars}")
        out_lines.append(f"    orig : {orig}")
        out_lines.append(f"    lower: {low}")

    report = "\n".join(out_lines)
    print(report)
    out_path = os.path.join(ROOT, "results", "a2_h5_lowercasing.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
