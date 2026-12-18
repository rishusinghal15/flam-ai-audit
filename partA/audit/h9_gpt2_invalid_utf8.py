#!/usr/bin/env python3
"""
H9: gpt2 on Devanagari (and English) — count the fraction of tokens that are
not valid UTF-8 on their own using enc.decode_single_token_bytes(), and report
tokens per UTF-8 byte on FLORES-200 devtest.
"""

import os
import random
import sys

random.seed(1337)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LANGS = [
    ("eng", os.path.join(ROOT, "partA", "corpus", "eng_Latn.devtest")),
    ("hin", os.path.join(ROOT, "partA", "corpus", "hin_Deva.devtest")),
    ("kan", os.path.join(ROOT, "partA", "corpus", "kan_Knda.devtest")),
    ("tam", os.path.join(ROOT, "partA", "corpus", "tam_Taml.devtest")),
    ("tel", os.path.join(ROOT, "partA", "corpus", "tel_Telu.devtest")),
]


def load_raw_lines(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8", newline="\n") as f:
        return [ln[:-1] if ln.endswith("\n") else ln for ln in f]


def is_valid_utf8_token(enc, tok_id: int) -> bool:
    raw_bytes = enc.decode_single_token_bytes(tok_id)
    try:
        raw_bytes.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    import tiktoken

    enc = tiktoken.get_encoding("gpt2")
    validity_cache = {}

    out = [f"H9: gpt2 single-token UTF-8 validity & tokens/byte on FLORES-200 devtest (n_vocab={enc.n_vocab})"]
    header = f"{'lang':<5} {'total_tok':>10} {'invalid_utf8_tok':>17} {'invalid_frac':>13} {'total_bytes':>12} {'tok/byte':>10}"
    out.append(header)
    out.append("-" * len(header))

    for lang, path in LANGS:
        lines = load_raw_lines(path)
        total_tok = 0
        invalid_tok = 0
        total_bytes = 0
        for ln in lines:
            total_bytes += len(ln.encode("utf-8"))
            for tid in enc.encode(ln):
                total_tok += 1
                if tid not in validity_cache:
                    validity_cache[tid] = is_valid_utf8_token(enc, tid)
                if not validity_cache[tid]:
                    invalid_tok += 1
        frac = invalid_tok / total_tok
        tpb = total_tok / total_bytes
        out.append(f"{lang:<5} {total_tok:>10d} {invalid_tok:>17d} {frac:>12.4f} {total_bytes:>12d} {tpb:>10.4f}")

    report = "\n".join(out)
    print(report)
    out_path = os.path.join(ROOT, "results", "a2_h9_gpt2_utf8.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
