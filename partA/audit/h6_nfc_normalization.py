#!/usr/bin/env python3
"""
H6: Effect of unicodedata.normalize("NFC", line) in fertility_v0.py.

Compares v0 (with NFC) against raw lines (no NFC) while keeping lowercasing,
split(" "), macro-averaging, and gpt2 tokenization identical to fertility_v0.py.
"""

import difflib
import os
import random
import sys
import unicodedata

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


def read_lines_no_nfc(path: str):
    """Exact copy of v0.read_lines, omitting unicodedata.normalize('NFC', line)."""
    lines = []
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            lines.append(line)
    return lines


def total_tokens(lines, encode):
    return sum(len(encode(ln.lower())) for ln in lines)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    encode = v0.load_tokenizer("gpt2")

    out_lines = ["H6: NFC normalization (v0 before) vs no NFC (after) [tokenizer=gpt2]"]
    header = (
        f"{'corpus':<7} {'lang':<4} {'non_nfc':>7} {'tok_nfc':>8} {'tok_raw':>8} "
        f"{'fert_nfc':>9} {'fert_raw':>9} {'fert_d':>9} {'tpc_nfc':>8} {'tpc_raw':>8}"
    )
    out_lines.append(header)
    out_lines.append("-" * len(header))

    for cname, langs in CORPORA.items():
        for lang, path in langs:
            lines_nfc = v0.read_lines(path)
            lines_raw = read_lines_no_nfc(path)
            non_nfc = sum(1 for a, b in zip(lines_nfc, lines_raw) if a != b)
            tok_nfc = total_tokens(lines_nfc, encode)
            tok_raw = total_tokens(lines_raw, encode)
            fn, tn = v0.analyze(lines_nfc, encode)
            fr, tr = v0.analyze(lines_raw, encode)
            out_lines.append(
                f"{cname:<7} {lang:<4} {non_nfc:>7d} {tok_nfc:>8d} {tok_raw:>8d} "
                f"{fn:>9.4f} {fr:>9.4f} {fr - fn:>+9.4f} {tn:>8.4f} {tr:>8.4f}"
            )

    # Inspect 3 FLORES Hindi lines that change under NFC (exact U+ code points)
    hin_path = os.path.join(ROOT, "partA", "corpus", "hin_Deva.devtest")
    hin_nfc = v0.read_lines(hin_path)
    hin_raw = read_lines_no_nfc(hin_path)
    diffs = [(i + 1, raw, nfc) for i, (nfc, raw) in enumerate(zip(hin_nfc, hin_raw)) if nfc != raw]
    out_lines.append("\nFirst 3 FLORES Hindi lines changed by NFC (code points before/raw vs after/NFC):")
    for line_num, raw, nfc in diffs[:3]:
        sm = difflib.SequenceMatcher(None, raw, nfc)
        spans = []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal":
                raw_sub = raw[i1:i2]
                nfc_sub = nfc[j1:j2]
                raw_codes = [f"U+{ord(c):04X}({unicodedata.name(c, '?')})" for c in raw_sub]
                nfc_codes = [f"U+{ord(c):04X}({unicodedata.name(c, '?')})" for c in nfc_sub]
                spans.append(f"raw={raw_codes} -> nfc={nfc_codes}")
        out_lines.append(
            f"  Line {line_num} (tok_raw={len(encode(raw.lower()))}, tok_nfc={len(encode(nfc.lower()))}):"
        )
        out_lines.append(f"    raw_cp_all: {[f'U+{ord(c):04X}' for c in raw[:25]]}...")
        out_lines.append(f"    nfc_cp_all: {[f'U+{ord(c):04X}' for c in nfc[:25]]}...")
        for sp in spans:
            out_lines.append(f"    changed_span: {sp}")

    report = "\n".join(out_lines)
    print(report)
    out_path = os.path.join(ROOT, "results", "a2_h6_nfc.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
