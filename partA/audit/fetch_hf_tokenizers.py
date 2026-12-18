#!/usr/bin/env python3
"""
Download tokenizer files ONLY (no model weights) for FacebookAI/xlm-roberta-base
and google/muril-base-cased, verify gpt2, and record exact downloaded file sizes
and vocabulary sizes to results/a2_tokenizer_info.txt.
"""

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    import tiktoken
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    out_lines = ["=== Tokenizer Metadata & Downloaded Files (Tokenizer-Only) ==="]

    # 1. gpt2 (tiktoken)
    enc = tiktoken.get_encoding("gpt2")
    out_lines.append(f"\n[tiktoken] gpt2")
    out_lines.append(f"  vocab_size (n_vocab): {enc.n_vocab}")

    # 2. Hugging Face tokenizers (tokenizer files only via AutoTokenizer)
    hf_repos = [
        "FacebookAI/xlm-roberta-base",
        "google/muril-base-cased",
    ]
    for repo_id in hf_repos:
        out_lines.append(f"\n[huggingface] {repo_id}")
        tok = AutoTokenizer.from_pretrained(repo_id)
        # Inspect local HF cache snapshot for this repo to list exact downloaded files & sizes
        snap_dir = snapshot_download(repo_id, local_files_only=True)
        files = []
        for fn in sorted(os.listdir(snap_dir)):
            fp = os.path.join(snap_dir, fn)
            if os.path.isfile(fp):
                sz = os.path.getsize(fp)
                files.append((fn, sz))
        total_bytes = sum(sz for _, sz in files)
        out_lines.append(f"  tokenizer_class: {type(tok).__name__}")
        out_lines.append(f"  vocab_size (tok.vocab_size): {tok.vocab_size}")
        out_lines.append(f"  len(tok) (with added tokens): {len(tok)}")
        out_lines.append(f"  snapshot_dir: {snap_dir}")
        out_lines.append(f"  downloaded_files ({len(files)}, total={total_bytes} bytes / {total_bytes / (1024*1024):.2f} MiB):")
        for fn, sz in files:
            out_lines.append(f"    - {fn}: {sz} bytes ({sz / 1024:.2f} KiB)")

    report = "\n".join(out_lines)
    print(report)
    out_path = os.path.join(ROOT, "results", "a2_tokenizer_info.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
