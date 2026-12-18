#!/usr/bin/env python3
"""
fertility_v1.py -- audited tokenizer fertility benchmark (v1)

Derived from starter_kit/fertility.py (fertility_v0.py) with each fix placed
behind an opt-in CLI flag (all default OFF so default behavior reproduces v0):
  --split-whitespace : use line.split() instead of line.split(" ")
  --micro            : compute corpus-level sum(tokens)/sum(denom) instead of macro-average
  --no-lower         : preserve original case (omit line.lower())
  --per-sentence     : compute tokens per parallel sentence and use it for lang/base ratios
"""

import argparse
import random
import sys
import unicodedata

random.seed(1337)  # kept for v0 parity


def load_tokenizer(spec: str):
    if spec.startswith("hf:"):
        from transformers import AutoTokenizer

        tok = AutoTokenizer.from_pretrained(spec[3:])
        return lambda s: tok.encode(s, add_special_tokens=False)
    else:
        import tiktoken

        enc = tiktoken.get_encoding(spec)
        return enc.encode


def read_lines(path: str):
    lines = []
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            # normalize just in case -- some corpora are messy
            line = unicodedata.normalize("NFC", line)
            lines.append(line)
    return lines


def analyze(lines, encode, split_whitespace=False, micro=False, no_lower=False):
    """Return (fertility, tokens_per_char, tokens_per_sentence)."""
    per_line_fertility = []
    per_line_tpc = []
    total_tokens = 0
    total_words = 0
    total_chars = 0

    for line in lines:
        if not no_lower:
            line = line.lower()
        tokens = encode(line)
        words = line.split() if split_whitespace else line.split(" ")
        chars = len(line)

        n_tok = len(tokens)
        n_words = len(words)
        total_tokens += n_tok
        total_words += n_words
        total_chars += chars

        per_line_fertility.append(n_tok / n_words)
        per_line_tpc.append(n_tok / chars)

    n = len(lines)
    tok_per_sent = total_tokens / n
    if micro:
        return total_tokens / total_words, total_tokens / total_chars, tok_per_sent
    return sum(per_line_fertility) / n, sum(per_line_tpc) / n, tok_per_sent


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--corpus",
        action="append",
        required=True,
        metavar="LANG=PATH",
        help="language code and path, e.g. eng=data/eng.txt (repeatable)",
    )
    ap.add_argument("--tokenizer", default="gpt2")
    ap.add_argument("--split-whitespace", action="store_true", help="Use line.split() instead of line.split(' ')")
    ap.add_argument("--micro", action="store_true", help="Use corpus-level micro-average instead of line macro-average")
    ap.add_argument("--no-lower", action="store_true", help="Preserve original casing (do not lowercase)")
    ap.add_argument("--per-sentence", action="store_true", help="Report tokens/sentence and base ratios on it")
    args = ap.parse_args()

    encode = load_tokenizer(args.tokenizer)

    print(f"tokenizer: {args.tokenizer}")
    if args.per_sentence:
        print(f"{'lang':<8}{'fertility (tok/word)':>22}{'tok/char':>12}{'tok/sent':>12}")
        print("-" * 54)
    else:
        print(f"{'lang':<8}{'fertility (tok/word)':>22}{'tok/char':>12}")
        print("-" * 42)

    results = {}
    for spec in args.corpus:
        lang, path = spec.split("=", 1)
        lines = read_lines(path)
        fert, tpc, tps = analyze(
            lines,
            encode,
            split_whitespace=args.split_whitespace,
            micro=args.micro,
            no_lower=args.no_lower,
        )
        results[lang] = (fert, tpc, tps)
        if args.per_sentence:
            print(f"{lang:<8}{fert:>22.2f}{tpc:>12.3f}{tps:>12.2f}")
        else:
            print(f"{lang:<8}{fert:>22.2f}{tpc:>12.3f}")

    if len(results) >= 2:
        langs = list(results)
        base = langs[0]
        print()
        if args.per_sentence:
            for lang in langs[1:]:
                ratio = results[lang][2] / results[base][2]
                print(
                    f"{lang} is {ratio:.2f}x the tok/sent of {base} "
                    f"({'worse' if ratio > 1 else 'better'} tokenization)"
                )
        else:
            for lang in langs[1:]:
                ratio = results[lang][0] / results[base][0]
                print(
                    f"{lang} is {ratio:.2f}x the fertility of {base} "
                    f"({'worse' if ratio > 1 else 'better'} tokenization)"
                )


if __name__ == "__main__":
    main()
