#!/usr/bin/env python3
"""
Download tokenizer files ONLY (no weights) for Qwen/Qwen2.5-0.5B.
Records repo ID, downloaded file sizes, config.vocab_size, tok.vocab_size, and len(tok).
"""

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    from huggingface_hub import snapshot_download
    from transformers import AutoConfig, AutoTokenizer

    repo_id = "Qwen/Qwen2.5-0.5B"
    cfg = AutoConfig.from_pretrained(repo_id)
    tok = AutoTokenizer.from_pretrained(repo_id)
    snap_dir = snapshot_download(repo_id, local_files_only=True)

    files = []
    for fn in sorted(os.listdir(snap_dir)):
        fp = os.path.join(snap_dir, fn)
        if os.path.isfile(fp):
            files.append((fn, os.path.getsize(fp)))
    total_bytes = sum(sz for _, sz in files)

    lines = [
        "=== Qwen2.5-0.5B Tokenizer-Only Download Verification ===",
        f"repo_id: {repo_id}",
        f"un_gated_confirmed_by_download: True",
        f"tokenizer_class: {type(tok).__name__}",
        f"config.vocab_size: {cfg.vocab_size}",
        f"tok.vocab_size: {tok.vocab_size}",
        f"len(tokenizer): {len(tok)}",
        f"snapshot_dir: {snap_dir}",
        f"downloaded_files ({len(files)}, total={total_bytes} bytes / {total_bytes / (1024 * 1024):.2f} MiB):",
    ]
    for fn, sz in files:
        lines.append(f"  - {fn}: {sz} bytes ({sz / 1024:.2f} KiB)")

    report = "\n".join(lines)
    print(report)
    out_path = os.path.join(ROOT, "results", "a3_qwen_tokenizer_info.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
