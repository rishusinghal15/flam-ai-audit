#!/usr/bin/env python3
"""
H4: Words are not a content-invariant denominator.

Uses ONLY FLORES-200 devtest (eng, hin, kan, tam, tel) and prints:
1. Average whitespace words per sentence (line.split()) on the same 1012 parallel sentences.
2. For gpt2, FacebookAI/xlm-roberta-base, and google/muril-base-cased:
   - vocab_size
   - micro-averaged tokens per denominator and lang/eng ratio under 5 denominators:
     word (split()), code point, grapheme cluster (regex \\X), UTF-8 byte, parallel sentence.
   - min-to-max spread of the lang/eng ratio across denominators.
"""

import os
import random
import sys
import regex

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


def load_all_tokenizers():
    import tiktoken
    from transformers import AutoTokenizer

    gpt2 = tiktoken.get_encoding("gpt2")
    xlmr = AutoTokenizer.from_pretrained("FacebookAI/xlm-roberta-base", local_files_only=True)
    muril = AutoTokenizer.from_pretrained("google/muril-base-cased", local_files_only=True)
    return [
        ("gpt2", gpt2.n_vocab, gpt2.encode),
        ("xlm-roberta-base", len(xlmr), lambda s: xlmr.encode(s, add_special_tokens=False)),
        ("muril-base-cased", len(muril), lambda s: muril.encode(s, add_special_tokens=False)),
    ]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    corpus = {}
    denom_totals = {}
    for lang, path in LANGS:
        lines = load_raw_lines(path)
        corpus[lang] = lines
        denom_totals[lang] = {
            "sent": len(lines),
            "word": sum(len(ln.split()) for ln in lines),
            "cp": sum(len(ln) for ln in lines),
            "gr": sum(len(regex.findall(r"\X", ln)) for ln in lines),
            "byte": sum(len(ln.encode("utf-8")) for ln in lines),
        }

    out = ["H4: Denominator comparison on FLORES-200 devtest (1012 parallel sentences, raw text, micro-averaged)"]
    out.append("\n=== 1. Average whitespace words per parallel sentence (line.split()) ===")
    out.append(f"{'lang':<6} {'total_words':>12} {'avg_words/sent':>15} {'vs_eng':>9}")
    out.append("-" * 46)
    eng_w = denom_totals["eng"]["word"] / denom_totals["eng"]["sent"]
    for lang, _ in LANGS:
        d = denom_totals[lang]
        avg_w = d["word"] / d["sent"]
        out.append(f"{lang:<6} {d['word']:>12d} {avg_w:>15.2f} {avg_w / eng_w:>8.3f}x")

    tokenizers = load_all_tokenizers()
    denom_keys = [("word", "tok/word"), ("cp", "tok/cp"), ("gr", "tok/gr"), ("byte", "tok/B"), ("sent", "tok/sent")]

    for tok_name, vocab_sz, encode in tokenizers:
        out.append(f"\n=== 2. Tokenizer: {tok_name} (vocab_size={vocab_sz}) ===")
        tok_totals = {lang: sum(len(encode(ln)) for ln in corpus[lang]) for lang, _ in LANGS}

        # Raw rates
        rate_hdr = f"{'lang':<6} {'total_tok':>10} " + " ".join(f"{lbl:>10}" for _, lbl in denom_keys)
        out.append(rate_hdr)
        out.append("-" * len(rate_hdr))
        rates = {}
        for lang, _ in LANGS:
            t = tok_totals[lang]
            rates[lang] = {dk: t / denom_totals[lang][dk] for dk, _ in denom_keys}
            vals = " ".join(f"{rates[lang][dk]:>10.4f}" if dk != "sent" else f"{rates[lang][dk]:>10.2f}" for dk, _ in denom_keys)
            out.append(f"{lang:<6} {t:>10d} {vals}")

        # lang / eng ratios across denominators
        out.append(f"\n  [{tok_name}] lang / eng ratio by denominator:")
        ratio_hdr = f"  {'lang':<5} " + " ".join(f"{dk:>9}" for dk, _ in denom_keys) + f" {'min..max_span':>16}"
        out.append(ratio_hdr)
        out.append("  " + "-" * (len(ratio_hdr) - 2))
        for lang, _ in LANGS:
            r_map = {dk: rates[lang][dk] / rates["eng"][dk] for dk, _ in denom_keys}
            r_vals = list(r_map.values())
            span = max(r_vals) / min(r_vals)
            cols = " ".join(f"{r_map[dk]:>8.2f}x" for dk, _ in denom_keys)
            out.append(f"  {lang:<5} {cols} {min(r_vals):>6.2f}..{max(r_vals):.2f}x ({span:.2f}x)")

    report = "\n".join(out)
    print(report)
    out_path = os.path.join(ROOT, "results", "a2_h4_denominators.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
