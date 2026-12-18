#!/usr/bin/env python3
"""
Negative control for the A1 Unicode script audit.

Runs sentence_scripts() from partA/build_corpus.py on the previously broken
Kannada string containing two Devanagari characters to confirm the check flags it.
"""

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "partA"))
from build_corpus import sentence_scripts  # noqa: E402


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    broken_kan = "ವ್ಯಾಟिकನ್ ನಗರ ತನ್ನ ಶಾಸನ ಮತ್ತು ಅಧಿಕೃತ ಸಂವಹನಗಳಲ್ಲಿ ಇಟಾಲಿಯನ್ ಅನ್ನು ಬಳಸುತ್ತದೆ."
    own_script = "KANNADA"
    scripts = sentence_scripts(broken_kan)
    foreign = sorted(scripts - {own_script, "LATIN"})

    lines = [
        "=== A1 Script Audit Negative Control ===",
        f"Input (expected={own_script}): {broken_kan}",
        f"Detected scripts: {sorted(scripts)}",
        f"Flagged foreign scripts (excluding {own_script}, LATIN): {foreign}",
        f"Flagged: {bool(foreign)}",
    ]
    report = "\n".join(lines)
    print(report)

    out_path = os.path.join(ROOT, "results", "a1_script_negative_control.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
