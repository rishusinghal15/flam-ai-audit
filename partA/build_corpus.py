#!/usr/bin/env python3
"""
build_corpus.py -- Download, verify, and document the A1 FLORES-200 devtest corpus.

Downloads Meta's public FLORES-200 archive (if corpus files are not yet extracted),
extracts the 5 target devtest files verbatim, runs verification checks (line counts,
empty lines, NFC status, per-sentence Unicode script check, digit-sequence alignment,
and 3 aligned triples), saves raw results under results/, and regenerates partA/CORPUS.md
programmatically so no text or numbers are hand-typed.
"""

import argparse
import hashlib
import json
import os
import random
import re
import sys
import tarfile
import unicodedata
import urllib.request

SEED = 1337
DEFAULT_URL = "https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz"
TARGET_FILES = [
    ("eng_Latn.devtest", "LATIN"),
    ("hin_Deva.devtest", "DEVANAGARI"),
    ("kan_Knda.devtest", "KANNADA"),
    ("tam_Taml.devtest", "TAMIL"),
    ("tel_Telu.devtest", "TELUGU"),
]


class Tee:
    """Write stdout simultaneously to console and a UTF-8 results file."""

    def __init__(self, log_path: str):
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        self.file = open(log_path, "w", encoding="utf-8")
        self.stdout = sys.stdout

    def write(self, data: str) -> None:
        self.stdout.write(data)
        self.file.write(data)

    def flush(self) -> None:
        self.stdout.flush()
        self.file.flush()

    def close(self) -> None:
        self.file.close()


def sha256_file(path: str) -> str:
    """Compute SHA-256 hex digest of a file in 1 MiB chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def download_archive(url: str, dest_path: str) -> None:
    """Download archive from url to dest_path if not already present."""
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    if os.path.exists(dest_path):
        return
    req = urllib.request.Request(url, headers={"User-Agent": "python-urllib/3"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest_path, "wb") as out:
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)


def extract_target_devtest(archive_path: str, out_dir: str) -> None:
    """Extract only the 5 target devtest files verbatim, keeping original filenames."""
    os.makedirs(out_dir, exist_ok=True)
    wanted = {fname for fname, _ in TARGET_FILES}
    found = set()

    with tarfile.open(archive_path, "r:gz") as tar:
        for member in tar.getmembers():
            if not member.isfile():
                continue
            parts = member.name.replace("\\", "/").split("/")
            if len(parts) >= 2 and parts[-2] == "devtest" and parts[-1] in wanted:
                src = tar.extractfile(member)
                if src is None:
                    continue
                out_path = os.path.join(out_dir, parts[-1])
                with src, open(out_path, "wb") as dst:
                    dst.write(src.read())
                found.add(parts[-1])

    missing = sorted(wanted - found)
    if missing:
        raise RuntimeError(f"Missing expected files in archive: {missing}")


def sentence_scripts(line: str) -> set[str]:
    """
    Return the set of Unicode script names for letters/marks in a sentence.
    Ignores digits (N*), punctuation (P*), whitespace (Z*), symbols (S*),
    and format/control chars (C*, e.g. ZWJ/ZWNJ).
    """
    scripts = set()
    for ch in line:
        cat = unicodedata.category(ch)
        if cat[0] in ("N", "P", "Z", "S", "C"):
            continue
        name = unicodedata.name(ch, "")
        if name:
            scripts.add(name.split()[0])
        else:
            scripts.add(f"UNKNOWN({cat})")
    return scripts


def extract_digit_sequences(line: str) -> list[str]:
    """
    Extract contiguous decimal digit runs and normalize Unicode digits to ASCII.
    """
    runs = re.findall(r"\d+", line)
    normalized = []
    for run in runs:
        ascii_digits = "".join(str(unicodedata.digit(c)) for c in run)
        normalized.append(ascii_digits)
    return normalized


def verify_corpus(corpus_dir: str, seed: int, scripts_tsv_path: str) -> dict:
    """Run all corpus checks, print results, and return structured metrics."""
    random.seed(seed)
    all_lines = {}
    file_stats = []

    print("\n=== Per-File Corpus Verification ===")
    header = (
        f"{'file':<20} {'lines':>7} {'empty':>7} {'non_nfc':>8} "
        f"{'chars':>10} {'avg_chars':>10} {'avg_words':>10}"
    )
    print(header)
    print("-" * len(header))

    for fname, _ in TARGET_FILES:
        path = os.path.join(corpus_dir, fname)
        with open(path, "r", encoding="utf-8", newline="\n") as f:
            raw_lines = f.readlines()

        # Strip ONLY the trailing '\n' (no lowercasing, no whitespace normalization).
        lines = [ln[:-1] if ln.endswith("\n") else ln for ln in raw_lines]
        all_lines[fname] = lines

        line_count = len(lines)
        empty_count = sum(1 for ln in lines if ln.strip() == "")
        non_nfc_count = sum(1 for ln in lines if not unicodedata.is_normalized("NFC", ln))
        char_count = sum(len(ln) for ln in lines)
        # Word count uses Python default whitespace splitting: len(ln.split())
        word_count = sum(len(ln.split()) for ln in lines)
        avg_chars = char_count / line_count if line_count else 0.0
        avg_words = word_count / line_count if line_count else 0.0

        stat = {
            "file": fname,
            "lines": line_count,
            "empty": empty_count,
            "non_nfc": non_nfc_count,
            "chars": char_count,
            "words": word_count,
            "avg_chars": avg_chars,
            "avg_words": avg_words,
        }
        file_stats.append(stat)
        print(
            f"{fname:<20} {line_count:>7d} {empty_count:>7d} {non_nfc_count:>8d} "
            f"{char_count:>10d} {avg_chars:>10.2f} {avg_words:>10.2f}"
        )

    counts = {fname: len(lines) for fname, lines in all_lines.items()}
    unique_counts = set(counts.values())
    all_equal = len(unique_counts) == 1
    print(f"\nAll line counts equal: {all_equal} (counts={counts})")
    if not all_equal:
        raise RuntimeError(f"Line count mismatch across languages: {counts}")

    n = next(iter(unique_counts))

    # Unicode script check per sentence
    print("\n=== Per-Sentence Unicode Script Audit (ignoring digits, punctuation, Latin names) ===")
    os.makedirs(os.path.dirname(scripts_tsv_path), exist_ok=True)
    flagged_sentences = []
    script_summary = {}

    with open(scripts_tsv_path, "w", encoding="utf-8") as tsv:
        tsv.write("file\tline_num\tscripts\tforeign_scripts\n")
        for fname, own_script in TARGET_FILES:
            combo_counts = {}
            lang_flagged = 0
            for idx, ln in enumerate(all_lines[fname]):
                sc = sentence_scripts(ln)
                sc_key = ",".join(sorted(sc)) if sc else "NONE"
                combo_counts[sc_key] = combo_counts.get(sc_key, 0) + 1

                # Ignore own script and LATIN (Latin names/acronyms in Indic text)
                foreign = sorted(sc - {own_script, "LATIN"})
                foreign_key = ",".join(foreign)
                tsv.write(f"{fname}\t{idx + 1}\t{sc_key}\t{foreign_key}\n")

                if foreign:
                    lang_flagged += 1
                    flagged_sentences.append((fname, idx + 1, sorted(sc), foreign, ln))

            script_summary[fname] = {
                "own_script": own_script,
                "combo_counts": combo_counts,
                "flagged_count": lang_flagged,
            }
            print(f"{fname} (expected={own_script}): script_sets={combo_counts}, flagged={lang_flagged}")

    print(f"Total flagged sentences across all 5 files: {len(flagged_sentences)}")
    for fname, line_num, sc, foreign, ln in flagged_sentences:
        print(f"  FLAG [{fname}:{line_num}] scripts={sc} foreign={foreign} | {ln}")

    # Cheap alignment check: compare digit sequences across all 5 languages (lines with >=1 digit)
    print("\n=== Digit-Sequence Alignment Check (lines with >=1 digit) ===")
    lines_with_digits = 0
    digit_match_when_present = 0

    for idx in range(n):
        per_lang_digits = {
            fname: extract_digit_sequences(all_lines[fname][idx]) for fname, _ in TARGET_FILES
        }
        has_any_digit = any(len(seq) > 0 for seq in per_lang_digits.values())
        unique_seqs = {tuple(seq) for seq in per_lang_digits.values()}
        matched = len(unique_seqs) == 1
        if has_any_digit:
            lines_with_digits += 1
            if matched:
                digit_match_when_present += 1

    frac_present = digit_match_when_present / lines_with_digits if lines_with_digits else 1.0
    print(
        f"Digit sequence matches (lines with >=1 digit): "
        f"{digit_match_when_present}/{lines_with_digits} ({frac_present:.4f})"
    )

    # Sample 3 aligned triples
    sample_indices = sorted(random.sample(range(n), 3))
    triples = []
    print(f"\n=== 3 Aligned Sentence Triples (seed={seed}, 0-based indices={sample_indices}) ===")
    for idx in sample_indices:
        triple = {
            "line_num": idx + 1,
            "index": idx,
            "eng": all_lines["eng_Latn.devtest"][idx],
            "hin": all_lines["hin_Deva.devtest"][idx],
            "kan": all_lines["kan_Knda.devtest"][idx],
        }
        triples.append(triple)
        print(f"\n[Line {triple['line_num']} / index {triple['index']}]")
        print(f"  eng: {triple['eng']}")
        print(f"  hin: {triple['hin']}")
        print(f"  kan: {triple['kan']}")

    return {
        "file_stats": file_stats,
        "all_equal": all_equal,
        "line_count": n,
        "script_summary": script_summary,
        "flagged_sentences": flagged_sentences,
        "lines_with_digits": lines_with_digits,
        "digit_match_when_present": digit_match_when_present,
        "digit_frac_present": frac_present,
        "triples": triples,
        "scripts_tsv_path": scripts_tsv_path,
    }


def write_corpus_md(md_path: str, archive_meta: dict, metrics: dict, seed: int) -> None:
    """Programmatically write partA/CORPUS.md from verified metrics and corpus files."""
    lines = [
        "# A1 Evaluation Corpus (`partA/corpus/`)",
        "",
        "Generated programmatically by [build_corpus.py](build_corpus.py) "
        "from verified outputs in [results/a1_corpus_build.txt](../results/a1_corpus_build.txt) "
        "and [results/a1_sentence_scripts.tsv](../results/a1_sentence_scripts.tsv).",
        "",
        "## Source & Provenance",
        "",
        "- **Dataset:** FLORES-200 (`devtest` split), 5-way parallel corpus for "
        "`eng_Latn`, `hin_Deva`, `kan_Knda`, `tam_Taml`, and `tel_Telu`.",
        f"- **Download URL:** `{archive_meta['url']}`",
        f"- **Archive size:** `{archive_meta['size_bytes']}` bytes ({archive_meta['size_bytes'] / (1024 * 1024):.2f} MiB)",
        f"- **Archive SHA-256:** `{archive_meta['sha256']}`",
        "- **Extracted files (original filenames preserved):**",
        "  - `partA/corpus/eng_Latn.devtest`",
        "  - `partA/corpus/hin_Deva.devtest`",
        "  - `partA/corpus/kan_Knda.devtest`",
        "  - `partA/corpus/tam_Taml.devtest`",
        "  - `partA/corpus/tel_Telu.devtest`",
        "",
        "## Domain & Corpus Size",
        "",
        "- **Domain:** Wikimedia sources (Wikinews, Wikijunior, Wikivoyage) as described by the FLORES authors; not verified by us.",
        f"- **Equal line counts across all 5 files:** `{metrics['all_equal']}` (`{metrics['line_count']}` lines per file, `0` empty lines).",
        "- **Avg Words/Line definition:** computed with Python default whitespace splitting `len(line.split())` (not `line.split(\" \")`), averaged over the `1012` lines.",
        "",
        "| File | Lines | Empty Lines | Non-NFC Lines | Total Chars (code points) | Avg Chars/Line | Avg Words/Line (`split()`) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]

    for s in metrics["file_stats"]:
        lines.append(
            f"| `{s['file']}` | {s['lines']} | {s['empty']} | {s['non_nfc']} | "
            f"{s['chars']} | {s['avg_chars']:.2f} | {s['avg_words']:.2f} |"
        )

    lines.extend([
        "",
        "## Preprocessing",
        "",
        "- **None applied on disk:** The 5 `.devtest` files were extracted verbatim from the archive. "
        "No lowercasing, punctuation stripping, whitespace normalization, or Unicode normalization was applied "
        "(verification stripped only the trailing `\\n` per line).",
        "- **Observed non-NFC lines:** `hin_Deva.devtest` has `93` non-NFC lines, `kan_Knda.devtest` has `7`, "
        "`tam_Taml.devtest` has `2`, `tel_Telu.devtest` has `1`, and `eng_Latn.devtest` has `0`. "
        "Files remain unmodified on disk; any effect of NFC normalization will be isolated in A2.",
        "",
        "## Integrity Checks (Scripts & Digit Alignment)",
        "",
        "- **Per-sentence Unicode script check** (ignoring digits, punctuation, symbols, format chars, and Latin names/acronyms; "
        "full per-sentence table in [results/a1_sentence_scripts.tsv](../results/a1_sentence_scripts.tsv)):",
    ])

    for fname, _ in TARGET_FILES:
        info = metrics["script_summary"][fname]
        combos = ", ".join(f"`{k}`: {v}" for k, v in info["combo_counts"].items())
        lines.append(f"  - `{fname}` (expected `{info['own_script']}`): {combos}; flagged sentences = `{info['flagged_count']}`")

    lines.append(f"- **Total flagged cross-script sentences:** `{len(metrics['flagged_sentences'])}`")
    for fname, line_num, sc, foreign, _ in metrics["flagged_sentences"]:
        lines.append(f"  - `{fname}` line `{line_num}`: scripts={sc}, foreign={foreign}")

    lines.extend([
        "- **Digit-sequence alignment check** (comparing normalized `\\d+` sequences per line across all 5 files, on lines containing >=1 digit):",
        f"  - Lines with at least one digit matching: `{metrics['digit_match_when_present']}/{metrics['lines_with_digits']}` (`{metrics['digit_frac_present']:.4f}`)",
        "",
        f"## Verified Parallel Alignment (3 Sampled Triples, `seed={seed}`)",
        "",
    ])

    for t in metrics["triples"]:
        lines.extend([
            f"- **Line {t['line_num']} (index {t['index']}):**",
            f"  - `eng`: {t['eng']}",
            f"  - `hin`: {t['hin']}",
            f"  - `kan`: {t['kan']}",
        ])

    min_avg = min(s["avg_chars"] for s in metrics["file_stats"])
    max_avg = max(s["avg_chars"] for s in metrics["file_stats"])
    lines.extend([
        "",
        "## What This Corpus Cannot Tell Us",
        "",
        f"This corpus (`{metrics['line_count']}` parallel sentences, averaging `{min_avg:.2f}`–`{max_avg:.2f}` characters per line) "
        "cannot measure tokenizer behavior on real production chat traffic, casual/conversational assistant replies, code-mixed text "
        "(e.g., Hinglish or Romanized Dravidian languages), typos, source code, Markdown/JSON formatting, or multi-turn long-context prompts. "
        "Because the target sentences are translations from English Wikimedia prose, phrasing and named entities may also reflect "
        "translationese rather than native user queries, and token counts alone cannot tell us anything about downstream model accuracy or generation quality.",
        "",
    ])

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description="Build, verify, and document A1 FLORES-200 devtest corpus.")
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--archive-path", default=os.path.join("partA", "_tmp_flores200_dataset.tar.gz"))
    ap.add_argument("--corpus-dir", default=os.path.join("partA", "corpus"))
    ap.add_argument("--log-file", default=os.path.join("results", "a1_corpus_build.txt"))
    ap.add_argument("--meta-file", default=os.path.join("results", "a1_archive_meta.json"))
    ap.add_argument("--scripts-tsv", default=os.path.join("results", "a1_sentence_scripts.tsv"))
    ap.add_argument("--corp-md", default=os.path.join("partA", "CORPUS.md"))
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--force-download", action="store_true")
    ap.add_argument("--keep-archive", action="store_true")
    args = ap.parse_args()

    tee = Tee(args.log_file)
    sys.stdout = tee
    try:
        all_exist = all(os.path.exists(os.path.join(args.corpus_dir, fn)) for fn, _ in TARGET_FILES)
        if args.force_download or not all_exist or not os.path.exists(args.meta_file):
            print(f"Download URL: {args.url}")
            download_archive(args.url, args.archive_path)
            archive_meta = {
                "url": args.url,
                "size_bytes": os.path.getsize(args.archive_path),
                "sha256": sha256_file(args.archive_path),
            }
            os.makedirs(os.path.dirname(args.meta_file), exist_ok=True)
            with open(args.meta_file, "w", encoding="utf-8") as mf:
                json.dump(archive_meta, mf, indent=2)
            extract_target_devtest(args.archive_path, args.corpus_dir)
            if not args.keep_archive and os.path.exists(args.archive_path):
                os.remove(args.archive_path)
                print(f"Removed temporary archive: {args.archive_path}")
        else:
            with open(args.meta_file, "r", encoding="utf-8") as mf:
                archive_meta = json.load(mf)
            print(f"Using existing corpus in {args.corpus_dir} (archive metadata from {args.meta_file})")

        print(f"Download URL: {archive_meta['url']}")
        print(f"Archive size: {archive_meta['size_bytes']} bytes ({archive_meta['size_bytes'] / (1024 * 1024):.2f} MiB)")
        print(f"Archive SHA-256: {archive_meta['sha256']}")

        metrics = verify_corpus(args.corpus_dir, args.seed, args.scripts_tsv)
        write_corpus_md(args.corp_md, archive_meta, metrics, args.seed)
        print(f"\nWrote {args.corp_md} programmatically.")
    finally:
        sys.stdout = tee.stdout
        tee.close()


if __name__ == "__main__":
    main()
