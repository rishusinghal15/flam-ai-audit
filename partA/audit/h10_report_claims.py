#!/usr/bin/env python3
"""
H10 & REPORT_v0 claims on FLORES-200 devtest:
- H10: "property of the script, not the tokenizer" -> compare tokens/sentence for hin
  (and eng, kan, tam, tel) under gpt2, xlm-roberta-base, and google/muril-base-cased.
- Claim (a): "tok/char agrees so the result is robust" -> measure how tok/word and
  tok/char from the same tokenizer relate algebraically & statistically on FLORES.
- Claim (b): "Hindi costs ~6x more per request" -> compute tokens per parallel sentence
  ratio (hin/eng) on FLORES for gpt2 (and compare with xlm-roberta-base & muril).
"""

import math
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


def pearson_r(xs: list[float], ys: list[float]) -> float:
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    denx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    deny = math.sqrt(sum((y - my) ** 2 for y in ys))
    return num / (denx * deny)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    import tiktoken
    from transformers import AutoTokenizer

    gpt2 = tiktoken.get_encoding("gpt2")
    xlmr = AutoTokenizer.from_pretrained("FacebookAI/xlm-roberta-base", local_files_only=True)
    muril = AutoTokenizer.from_pretrained("google/muril-base-cased", local_files_only=True)

    tokenizers = [
        ("gpt2", gpt2.n_vocab, gpt2.encode),
        ("xlm-roberta-base", len(xlmr), lambda s: xlmr.encode(s, add_special_tokens=False)),
        ("muril-base-cased", len(muril), lambda s: muril.encode(s, add_special_tokens=False)),
    ]

    corpus = {lang: load_raw_lines(path) for lang, path in LANGS}

    out = ["H10 & REPORT_v0 Claims on FLORES-200 devtest (1012 parallel sentences, raw text)"]
    out.append("\n=== H10: Tokens per parallel sentence across tokenizers ===")
    hdr = f"{'tokenizer':<20} {'vocab_sz':>9} " + " ".join(f"{l + '(t/s)':>11}" for l, _ in LANGS) + " | " + " ".join(f"{l + '/eng':>8}" for l, _ in LANGS[1:])
    out.append(hdr)
    out.append("-" * len(hdr))

    tok_per_sent = {}
    for tname, vsz, encode in tokenizers:
        tok_per_sent[tname] = {}
        for lang, _ in LANGS:
            tok_per_sent[tname][lang] = sum(len(encode(ln)) for ln in corpus[lang]) / len(corpus[lang])
        eng_ts = tok_per_sent[tname]["eng"]
        vals = " ".join(f"{tok_per_sent[tname][l]:>11.2f}" for l, _ in LANGS)
        ratios = " ".join(f"{tok_per_sent[tname][l] / eng_ts:>7.2f}x" for l, _ in LANGS[1:])
        out.append(f"{tname:<20} {vsz:>9d} {vals} | {ratios}")

    hin_gpt2 = tok_per_sent["gpt2"]["hin"]
    hin_xlmr = tok_per_sent["xlm-roberta-base"]["hin"]
    hin_muril = tok_per_sent["muril-base-cased"]["hin"]
    out.append(
        f"\nHindi tok/sent reduction: gpt2={hin_gpt2:.2f} -> xlm-roberta-base={hin_xlmr:.2f} "
        f"({hin_gpt2 / hin_xlmr:.2f}x fewer tokens) -> muril-base-cased={hin_muril:.2f} "
        f"({hin_gpt2 / hin_muril:.2f}x fewer tokens)."
    )

    # Claim (a): Why "tok/char agrees so the result is robust" proves nothing
    out.append("\n=== Claim (a): Coupling of tok/word and tok/char within gpt2 ===")
    for lang in ("eng", "hin"):
        lines = corpus[lang]
        tok_counts = [len(gpt2.encode(ln)) for ln in lines]
        word_counts = [len(ln.split()) for ln in lines]
        char_counts = [len(ln) for ln in lines]
        tok_per_w = [t / w for t, w in zip(tok_counts, word_counts)]
        tok_per_c = [t / c for t, c in zip(tok_counts, char_counts)]
        r_wc = pearson_r(tok_per_w, tok_per_c)
        # Also compare correlation of (tok/word) and (tok/char) ratios against cross-tokenizer variation
        out.append(
            f"  {lang} (gpt2, n={len(lines)}): Pearson r(tok/word, tok/char) = {r_wc:.4f}; "
            f"micro tok/word = {sum(tok_counts)/sum(word_counts):.4f}, "
            f"micro tok/char = {sum(tok_counts)/sum(char_counts):.4f}, "
            f"ratio (tok/word)/(tok/char) = avg_char/avg_word = {sum(char_counts)/sum(word_counts):.4f}"
        )

    # Show cross-language ratio on FLORES for both tok/word and tok/char vs cross-tokenizer drop
    eng_tpw = sum(len(gpt2.encode(ln)) for ln in corpus["eng"]) / sum(len(ln.split()) for ln in corpus["eng"])
    hin_tpw = sum(len(gpt2.encode(ln)) for ln in corpus["hin"]) / sum(len(ln.split()) for ln in corpus["hin"])
    eng_tpc = sum(len(gpt2.encode(ln)) for ln in corpus["eng"]) / sum(len(ln) for ln in corpus["eng"])
    hin_tpc = sum(len(gpt2.encode(ln)) for ln in corpus["hin"]) / sum(len(ln) for ln in corpus["hin"])
    out.append(
        f"  Algebraic identity: (hin/eng tok/cp) / (hin/eng tok/word) = (hin_w/hin_cp)/(eng_w/eng_cp) "
        f"= ({hin_tpc/eng_tpc:.3f}x) / ({hin_tpw/eng_tpw:.3f}x) = {(hin_tpc/eng_tpc)/(hin_tpw/eng_tpw):.4f}."
    )

    # Claim (b): "Hindi costs ~6x more per request"
    out.append("\n=== Claim (b): Tokens per parallel sentence ratio (hin/eng) on FLORES ===")
    for tname, _, _ in tokenizers:
        r = tok_per_sent[tname]["hin"] / tok_per_sent[tname]["eng"]
        out.append(
            f"  {tname:<20}: eng={tok_per_sent[tname]['eng']:.2f} tok/sent, "
            f"hin={tok_per_sent[tname]['hin']:.2f} tok/sent -> hin/eng = {r:.2f}x"
        )

    report = "\n".join(out)
    print(report)
    out_path = os.path.join(ROOT, "results", "a2_h10_report_claims.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
