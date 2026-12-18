#!/usr/bin/env python3
"""
H7: Prove whether random.seed(1337) in fertility_v0.py affects any output.

Checks AST/references to `random` in fertility_v0.py and runs v0.analyze
across both corpora with two different random seeds (1337 vs 9999).
"""

import ast
import os
import random
import sys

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


def run_with_seed(seed_val: int, encode):
    random.seed(seed_val)
    v0.random.seed(seed_val)
    out = {}
    for cname, langs in CORPORA.items():
        for lang, path in langs:
            lines = v0.read_lines(path)
            out[(cname, lang)] = v0.analyze(lines, encode)
    return out


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # Inspect AST of fertility_v0.py for uses of `random`
    v0_path = os.path.join(ROOT, "partA", "fertility_v0.py")
    with open(v0_path, "r", encoding="utf-8") as f:
        src = f.read()
    tree = ast.parse(src)
    random_lines = sorted({
        node.lineno for node in ast.walk(tree)
        if isinstance(node, ast.Name) and node.id == "random"
    })

    encode = v0.load_tokenizer("gpt2")
    res_1337 = run_with_seed(1337, encode)
    res_9999 = run_with_seed(9999, encode)

    out_lines = [
        "H7: random.seed(1337) usage & sensitivity check [tokenizer=gpt2]",
        f"AST lines referencing `random` in fertility_v0.py: {random_lines}",
        "",
        f"{'corpus':<7} {'lang':<4} {'fert(1337)':>18} {'fert(9999)':>18} {'tpc(1337)':>18} {'tpc(9999)':>18} {'exact_eq'}",
        "-" * 98,
    ]
    all_equal = True
    for key in sorted(res_1337):
        cname, lang = key
        f1, t1 = res_1337[key]
        f2, t2 = res_9999[key]
        eq = (f1 == f2) and (t1 == t2)
        if not eq:
            all_equal = False
        out_lines.append(
            f"{cname:<7} {lang:<4} {f1:>18.15f} {f2:>18.15f} {t1:>18.15f} {t2:>18.15f} {eq}"
        )
    out_lines.append(f"\nAll outputs identical between seed=1337 and seed=9999: {all_equal}")

    report = "\n".join(out_lines)
    print(report)
    out_path = os.path.join(ROOT, "results", "a2_h7_random_seed.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
