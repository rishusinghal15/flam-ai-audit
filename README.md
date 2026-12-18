# The Audit — Submission

**Note:** Flam's starter kit is confidential and is not included in this repo. To
reproduce, unzip it as `starter_kit/` in the repo root, copy `starter_kit/fertility.py`
to `partA/fertility_v0.py`, and copy the files in `starter_kit/bench/` into `partB/`.

Repository structure:
- `starter_kit/` — original assignment files (unmodified)
- `partA/` — tokenizer audit, corpus preparation scripts, corrected analysis, and `partA/A4_memo.md`
- `partB/` — capacity reconciliation scripts and written answers
- `partC/memo.md` — decision memo
- `results/` — raw script outputs backing every number cited in markdown reports
- `NOTEBOOK.md` — chronological lab notebook (`hypothesis -> experiment -> result -> revision`)
- `AI_USAGE.md` — summary of where AI helped and where it misled
- `requirements.txt` — pinned Python dependencies

## How to reproduce

1. Install pinned dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
2. **A1 — Build & verify the 5-language FLORES-200 `devtest` corpus** (downloads `flores200_dataset.tar.gz`, extracts `eng_Latn`, `hin_Deva`, `kan_Knda`, `tam_Taml`, `tel_Telu` into `partA/corpus/`, verifies line counts, emptiness, NFC status, script audit, digit alignment, and writes `partA/CORPUS.md` + `results/a1_corpus_build.txt`):
   ```powershell
   python partA/build_corpus.py
   python partA/audit/a1_script_negative_control.py
   ```
3. **A2 Part 1 — Run `fertility_v0.py` baseline and H1–H8 isolated audit scripts** (outputs saved under `results/`):
   ```powershell
   python partA/fertility_v0.py --corpus eng=starter_kit/corpus_sample/eng_sample.txt --corpus hin=starter_kit/corpus_sample/hin_sample.txt --tokenizer gpt2
   python partA/audit/h1_split_whitespace.py
   python partA/audit/h2_macro_vs_micro.py
   python partA/audit/h3_char_vs_grapheme_bytes.py
   python partA/audit/h5_lowercasing.py
   python partA/audit/h6_nfc_normalization.py
   python partA/audit/h7_random_seed.py
   python partA/audit/h8_sample_alignment.py
   ```
4. **A2 Part 2 — Conceptual & `REPORT_v0.md` claim audits + `fertility_v1.py` (`v0` vs all flags on FLORES)**:
   ```powershell
   python partA/audit/fetch_hf_tokenizers.py
   python partA/audit/h4_denominators.py
   python partA/audit/h9_gpt2_invalid_utf8.py
   python partA/audit/h10_report_claims.py
   python partA/fertility_v1.py --corpus eng=partA/corpus/eng_Latn.devtest --corpus hin=partA/corpus/hin_Deva.devtest --corpus kan=partA/corpus/kan_Knda.devtest --corpus tam=partA/corpus/tam_Taml.devtest --corpus tel=partA/corpus/tel_Telu.devtest --tokenizer gpt2 --split-whitespace --micro --no-lower --per-sentence
   ```
5. **A3 — Corrected cross-tokenizer analysis, CSV, grouped bar charts, and from-scratch reproducibility check**:
   ```powershell
   python partA/audit/fetch_qwen_tokenizer.py
   python partA/corrected_analysis.py --verify
   ```
6. **Part B — Capacity reconciliation & throughput audit** (outputs saved to `results/partb_capacity.txt`):
   ```powershell
   python partB/capacity.py
   ```
