# Lab Notebook — The Audit

Format: `hypothesis -> experiment -> result -> revision`.

---

## 2026-12-15 — Phase 0: Environment Inspection & Workspace Scaffolding

- **Hypothesis:** Before running any benchmark or audit script, we need to verify what Python version and NLP/tokenizer packages are already present, and scaffold `partA/`, `partB/`, `partC/`, and `results/` without touching `starter_kit/`.
- **Experiment:**
  - Inspected environment with `python --version; python -m pip list` and `where.exe python`.
  - Created directories `partA/`, `partB/`, `partC/`, and `results/`.
  - Copied `starter_kit/fertility.py` -> `partA/fertility.py`, `starter_kit/corpus_sample/` -> `partA/corpus_sample/`, and `starter_kit/bench/{bench_log.csv,model_spec.md}` -> `partB/`.
  - Created `requirements.txt`, `AI_USAGE.md`, and `README.md`.
- **Result:**
  - Python version: `Python 3.13.14` (`<USER_HOME>\AppData\Local\Programs\Python\Python313\python.exe`).
  - Installed packages observed via `pip list`:
    `flatbuffers==25.12.19`, `lxml==6.1.1`, `networkx==3.7`, `numpy==2.5.5`, `onnxruntime==1.32.0`, `packaging==26.4`, `pillow==13.0.0`, `pip==26.1.2`, `protobuf==7.36.2`, `psutil==7.2.2`, `pycryptodome==3.24.0`, `pymupdf==2.2`, `pymupdf_layout==2.2`, `pymupdf4llm==2.2`, `python-docx==1.2.0`, `python-pptx==1.0.2`, `PyYAML==6.0.4`, `tabulate==0.10.0`, `typing_extensions==4.16.0`, `xlsxwriter==3.3.5`.
  - Tokenizer/corpus libraries (`tiktoken`, `transformers`, `datasets`, `regex`) are **not** currently installed.
- **Revision / Next Hypotheses to Test in Phase 1:**
  - To run `partA/fertility.py` and build the A1 corpus, we will need `tiktoken`, `transformers`, and grapheme/corpus tools installed (and pinned in `requirements.txt`).
  - **Open Hypotheses for A2 (untested until Phase 1 experiments run):**
    1. *Non-parallel sample corpus:* `eng_sample.txt` and `hin_sample.txt` may not be line-by-line parallel translations, which could distort cross-language comparisons.
    2. *Whitespace splitting bug:* `line.split(" ")` in `fertility.py` may create empty tokens on double spaces (observed in `eng_sample.txt` line 7 and `hin_sample.txt` line 10), distorting word counts and fertility.
    3. *Ratio aggregation:* averaging per-line `len(tokens)/len(words)` (macro-average) may diverge from corpus-level `sum(tokens)/sum(words)` (micro-average).
    4. *Lowercasing asymmetry:* `line.lower()` may affect English `gpt2` BPE tokenization while leaving Devanagari unchanged.
    5. *Conceptual / denominator flaw:* `len(line)` counts Unicode code points rather than grapheme clusters or UTF-8 bytes, and neither `tok/word` nor `tok/char` holds semantic content constant across languages—meaning `REPORT_v0.md`'s cost/script claims may be wrong.
    6. *Harmless-looking patterns:* `unicodedata.normalize("NFC", line)` and `random.seed(1337)` may look suspicious without actually distorting the numbers (to be tested empirically before classifying).

---

## 2026-12-15 — A1: Multilingual Parallel Eval Corpus (FLORES-200 `devtest`)

- **Hypothesis:** Meta's direct public FLORES-200 tarball (`https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz`) provides un-gated, line-aligned `devtest` files for English, Hindi, Kannada, Tamil, and Telugu without needing Hugging Face authentication or gated dataset approval.
- **Dead Ends / Blocked Paths:**
  - *Hugging Face (`facebook/flores`, `openlanguagedata/flores_plus`):* Web search confirmed both repositories are gated / require accepting terms and authenticating with a Hugging Face token (plus `facebook/flores` historically uses a remote dataset script). Skipped without downloading per the no-gated-datasets rule.
  - *Sandboxed network attempt:* First execution of `python partA/build_corpus.py` inside the standard network-isolated sandbox failed with `urllib.error.URLError: <urlopen error [Errno 11001] getaddrinfo failed>`.
- **Experiment:**
  - Re-ran `python partA/build_corpus.py` with network access (`seed=1337`), saving full stdout to `results/a1_corpus_build.txt`.
  - Extracted only `eng_Latn.devtest`, `hin_Deva.devtest`, `kan_Knda.devtest`, `tam_Taml.devtest`, and `tel_Telu.devtest` into `partA/corpus/` with zero text preprocessing (verified raw lines stripping only trailing `\n`).
- **Result:**
  - Download succeeded cleanly (no HTTP 503 observed).
  - Archive URL: `https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz`
  - Archive size: `25585843` bytes (`24.40 MiB`)
  - Archive SHA-256: `b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6`
  - Verification (`results/a1_corpus_build.txt`):
    - `eng_Latn.devtest`: `1012` lines, `0` empty, `0` non-NFC, `131966` chars (`130.40` avg chars/line, `21.64` avg words/line)
    - `hin_Deva.devtest`: `1012` lines, `0` empty, `93` non-NFC, `131079` chars (`129.52` avg chars/line, `25.34` avg words/line)
    - `kan_Knda.devtest`: `1012` lines, `0` empty, `7` non-NFC, `138140` chars (`136.50` avg chars/line, `15.91` avg words/line)
    - `tam_Taml.devtest`: `1012` lines, `0` empty, `2` non-NFC, `154133` chars (`152.31` avg chars/line, `16.58` avg words/line)
    - `tel_Telu.devtest`: `1012` lines, `0` empty, `1` non-NFC, `132505` chars (`130.93` avg chars/line, `16.74` avg words/line)
  - Equal line counts across all 5 files: `True`; 3 aligned triples verified at 0-based indices `[546, 632, 947]`.
- **Revision / Surprise:**
  - *Surprise:* Even canonical FLORES-200 `devtest` files are not 100% NFC (`hin_Deva.devtest` has `93` non-NFC lines, `kan_Knda` `7`, `tam_Taml` `2`, `tel_Telu` `1`). This makes the A2 hypothesis around `unicodedata.normalize("NFC", line)` directly testable on real corpus data as well as `corpus_sample/`.
  - Left `partA/corpus/*.devtest` completely unmodified on disk; will report the non-NFC counts to the user and keep preprocessing out of the stored files unless explicitly approved.

---

## 2026-12-15 — A1 Revision: Cross-Script Typo Dead End & Automated Corpus Verification

- **Hypothesis:** Hand-typing or manually copying sampled parallel sentences into `partA/CORPUS.md` risks silent cross-script corruption; additionally, we should verify Unicode script purity and digit-sequence alignment programmatically across all `1012` lines of all 5 languages.
- **Dead End / Error Caught:**
  - In the previous `partA/CORPUS.md`, the Kannada sentence for Line 633 (`Vatican City...`) had been hand-transcribed with two Devanagari characters (`ವ್ಯಾಟिकನ್` instead of `ವ್ಯಾಟಿಕನ್`).
- **Experiment:**
  - Updated `partA/build_corpus.py` to:
    1. Audit every sentence of every file for Unicode scripts (`results/a1_sentence_scripts.tsv`), flagging any script other than the file's own script (ignoring digits, punctuation, symbols, format chars, and `LATIN` names/acronyms).
    2. Check normalized digit-sequence alignment (`\d+` via `unicodedata.digit`) across all 5 languages per line.
    3. Generate `partA/CORPUS.md` directly from the verified files and metrics (zero hand-typed text or numbers), stating exact `Domain` wording and `len(line.split())` for `Avg Words/Line`.
  - Ran `python partA/build_corpus.py` (`results/a1_corpus_build.txt`).
- **Result:**
  - `partA/CORPUS.md` regenerated programmatically with clean Kannada `ವ್ಯಾಟಿಕನ್ ನಗರ ತನ್ನ ಶಾಸನ ಮತ್ತು ಅಧಿಕೃತ ಸಂವಹನಗಳಲ್ಲಿ ಇಟಾಲಿಯನ್ ಅನ್ನು ಬಳಸುತ್ತದೆ.`.
  - Per-sentence script audit (`5060` sentences total): `Total flagged sentences across all 5 files: 0` (`eng_Latn`: `LATIN` 1012; `hin_Deva`: `DEVANAGARI` 967, `DEVANAGARI,LATIN` 45; `kan_Knda`: `KANNADA` 936, `KANNADA,LATIN` 76; `tam_Taml`: `TAMIL` 935, `LATIN,TAMIL` 77; `tel_Telu`: `TELUGU` 851, `LATIN,TELUGU` 161).
  - Digit-sequence alignment across all 5 languages: `886/1012` (`0.8755`) across all lines, and `152/278` (`0.5468`) on lines containing >=1 digit (sample mismatches like Line 44 `['802', '11', '600']` vs `['600', '802', '11']` or Line 47 `['2020', '2005']` vs `['2005', '2020']` reflect natural SOV vs SVO word-order differences and spelled-out numbers like `"three"` vs `'3'`).
- **Revision:** Never manually transcribe corpus text or metrics into markdown; always emit verified markdown programmatically from scripts reading the source files.

---

## 2026-12-15 — A2 Part 1: Isolated Code-Level Audit of `fertility_v0.py`

- **Hypothesis:** `partA/fertility_v0.py` (exact copy of `starter_kit/fertility.py`) and `starter_kit/corpus_sample/` contain multiple code/data flaws (H1, H2, H3, H5, H8) as well as harmless-looking patterns (H6, H7). Each must be isolated in a single-variable script under `partA/audit/` and measured on both `corpus_sample/` and FLORES-200 `devtest` (`eng`, `hin`, `kan`, `tam`, `tel`) with `gpt2`.
- **Dead End / Environment Note:**
  - First run of `partA/fertility_v0.py` inside the sandbox failed when `tiktoken` attempted to download `gpt2` BPE files (`openaipublic.blob.core.windows.net` DNS blocked in sandbox). Installed `tiktoken==0.14.0` and `regex==2026.12.10` (pinned in `requirements.txt`), cached `gpt2` once with network access, and then ran all FLORES baseline + H1–H8 scripts cleanly inside the sandbox.
- **Experiments & Results:**
  - **Baseline (`partA/fertility_v0.py`):**
    - `corpus_sample` (`results/a2_v0_sample.txt`): `eng=1.27` (`0.226` tok/char), `hin=7.45` (`1.579` tok/char), `hin/eng=5.89x` (reproduces `REPORT_v0.md`).
    - `FLORES` (`results/a2_v0_flores.txt`): `eng=1.29` (`0.214`), `hin=7.87` (`1.529`, `6.11x`), `kan=22.57` (`2.660`, `17.53x`), `tam=25.13` (`2.724`, `19.52x`), `tel=20.57` (`2.645`, `15.97x`).
  - **H1 (`h1_split_whitespace.py` -> `results/a2_h1_split_whitespace.txt`):** **bug**. `split(" ")` vs `split()` hits `1` line each in sample `eng`/`hin` and `0` (`eng`), `6` (`hin`), `208` (`kan`), `75` (`tam`), `136` (`tel`) lines in FLORES. Switching to `split()` raises fertility by `+1.41%` (sample `eng`), `+2.01%` (sample `hin`), and `+1.99%` (`+0.4495` tok/word in FLORES `kan`).
  - **H2 (`h2_macro_vs_micro.py` -> `results/a2_h2_macro_vs_micro.txt`):** **bug**. Switching from macro-average of per-line ratios to micro-average (`sum(tok)/sum(words)`) lowers fertility across every corpus/language (`-0.95%` sample `eng`, `-0.61%` sample `hin`; `-0.51%` to `-1.21%` on FLORES).
  - **H3 (`h3_char_vs_grapheme_bytes.py` -> `results/a2_h3_char_grapheme_bytes.txt`):** **bug**. `len(line)` (code points) reports `hin` as `7.00x` (`sample`) / `7.14x` (`FLORES`) and `tel` as `12.36x` vs `eng`, whereas per grapheme cluster (`\X`) it is `10.86x` (`sample hin`), `10.93x` (`FLORES hin`), and `21.51x` (`FLORES tel`), and per UTF-8 byte it is `2.65x` (`sample hin`), `2.78x` (`FLORES hin`), and `4.58x–4.66x` (Dravidian).
  - **H5 (`h5_lowercasing.py` -> `results/a2_h5_lowercasing.txt`):** **bug**. Removing `line.lower()` lowers `eng` fertility by `-2.84%` (`sample`) and `-3.34%` (`FLORES`, `1012/1012` lines changed), while changing Indic FLORES by `<= 0.03%` (only on lines with Latin names/acronyms), raising `lang/eng` ratios by `+0.1718x` (`sample`) and `+0.2105x` to `+0.6723x` (`FLORES`).
  - **H6 (`h6_nfc_normalization.py` -> `results/a2_h6_nfc.txt`):** **harmless** (surprise mechanism!). Zero difference on `corpus_sample` (`0` non-NFC lines). On FLORES, `93` non-NFC `hin` lines actually have *more* `gpt2` tokens after NFC (`200696` vs `200475`, `+221` tokens = `+0.11%`, `+0.0087` fertility) while `kan`/`tam`/`tel` drop slightly (`-39`/`-6`/`-15` tokens, `<= 0.01%`). Because max magnitude is `0.11%`, NFC is harmless to cross-language conclusions (likely Unicode Composition Exclusion decomposing precomposed nukta chars in Hindi vs composing vowel signs in Dravidian).
  - **H7 (`h7_random_seed.py` -> `results/a2_h7_random_seed.txt`):** **harmless**. AST shows `random` only on line 25 (`random.seed(1337)`); `seed=1337` vs `seed=9999` produces bitwise-identical outputs across all 7 `(corpus, lang)` pairs.
  - **H8 (`h8_sample_alignment.py` -> `results/a2_h8_sample_alignment.txt`):** **bug**. Side-by-side dump of all 10 sample pairs shows `0/10` exact line-by-line translations (`4` scrambled cross-line pairs `[4->7, 5->6, 7->10, 8->4]`, `1` truncated partial match `[line 3]`, `5` unrelated sentences).
- **Revision:** Confirmed 5 code/data bugs (`H1`, `H2`, `H3`, `H5`, `H8`) and 2 harmless elements (`H6`, `H7`). Ready for A2 Part 2 (conceptual flaws & `REPORT_v0.md` claims).

---

## 2026-12-15 — Cleanup Before A2 Part 2: Verdicts, Proofs, Negative Control & CORPUS.md Hygiene

- **Hypothesis:** Several A1/A2 Part 1 writeups needed sharper causal evidence and stricter verdict labels (separating code bugs, methodological weaknesses, conceptual flaws, measured distortions, negligible effects, harmless lines, and data problems), plus a negative control proving the A1 Unicode script audit catches cross-script contamination.
- **Experiments:**
  1. **A1 negative control (`python partA/audit/a1_script_negative_control.py` -> `results/a1_script_negative_control.txt`):** Ran `sentence_scripts()` on the previously broken Kannada string `"ವ್ಯಾಟिकನ್ ನಗರ ತನ್ನ ಶಾಸನ ಮತ್ತು ಅಧಿಕೃತ ಸಂವಹನಗಳಲ್ಲಿ ಇಟಾಲಿಯನ್ ಅನ್ನು ಬಳಸುತ್ತದೆ."` (`expected=KANNADA`).
  2. **A1 digit alignment cleanup (`python partA/build_corpus.py` -> `results/a1_corpus_build.txt`, `partA/CORPUS.md`):** Restricted digit-sequence reporting strictly to lines containing >=1 digit (`152/278`, `0.5468`), removing the all-lines fraction (`886/1012`) and unverified mismatch explanations.
  3. **H1 double-space inspection (`python partA/audit/h1_split_whitespace.py` -> `results/a2_h1_split_whitespace.txt`):** Printed `repr()` and code points for the first 3 FLORES Kannada lines with double spaces (Lines `1`, `6`, `12`).
  4. **H5 Hindi case-change inspection (`python partA/audit/h5_lowercasing.py` -> `results/a2_h5_lowercasing.txt`):** Added `pct_vs_orig` (`(before - after) / after * 100`) and printed the first 3 changed FLORES Hindi lines with exact differing characters.
  5. **H6 NFC code-point inspection (`python partA/audit/h6_nfc_normalization.py` -> `results/a2_h6_nfc.txt`):** Printed `U+` code points before/after NFC for the first 3 changed FLORES Hindi lines (`Lines 6, 25, 45`).
- **Results:**
  - **Negative control:** Detected scripts `['DEVANAGARI', 'KANNADA']`, flagged foreign scripts `['DEVANAGARI']`, `Flagged: True`.
  - **H1:** All 3 inspected FLORES Kannada lines (`1`, `6`, `12`) contain two ASCII spaces `['U+0020', 'U+0020']`.
  - **H5:** Relative to original case, `line.lower()` raises English fertility by `+3.45%` on FLORES (`+2.92%` on sample). The first 3 changed FLORES Hindi lines (`Lines 9, 10, 12`) differ exclusively in embedded uppercase Latin acronyms (`QVC->qvc`, `ADT->adt`, `ZMapp->zmapp`).
  - **H6:** The first 3 changed FLORES Hindi lines show exact Unicode decomposition of precomposed nukta letters under NFC: `U+095B (DEVANAGARI LETTER ZA) -> U+091C (JA) + U+093C (NUKTA)` and `U+095C (DEVANAGARI LETTER DDDHA) -> U+0921 (DDA) + U+093C (NUKTA)`, raising `gpt2` tokens (`219->221`, `230->233`, `160->162`).
  - **Findings & verdicts updated in `partA/audit/A2_part1_findings.md`:** H1=`code bug`; H2=`methodological weakness`; H3=`conceptual` (corrected one-sentence proof comparing `7.14x` vs `10.93x`); H5=`measured distortion`; H6=`negligible on FLORES (<=0.11%), zero on sample`; H7=`harmless`; H8=`data problem` (added all 10 manual pair judgments and noted misalignment only affects per-sentence cross-language comparisons, not standalone single-language fertility).
- **Revision:** All claims in `partA/CORPUS.md` and `partA/audit/A2_part1_findings.md` are now strictly backed by saved script outputs (or explicitly marked manual for H8 judgments). Ready for A2 Part 2.

---

## 2026-12-15 — A2 Part 2: Conceptual Issues, `REPORT_v0.md` Claims, and `fertility_v1.py`

- **Hypothesis:**
  - H4: Whitespace words do not hold semantic content constant across English, Hindi, and Dravidian languages, causing cross-language ratios to swing sharply with the choice of denominator.
  - H9: `gpt2` on Devanagari falls back to partial-byte tokens that are mostly invalid UTF-8 on their own.
  - H10 & `REPORT_v0` claims: The Indic token inflation is caused by `gpt2`'s English-centric vocabulary (not the script), `tok/char` agreement with `tok/word` within `gpt2` is circular, and `gpt2`'s per-request (`tok/sent`) cost ratio on FLORES differs from `~6x`.
- **Setup, Downloads & Dead Ends:**
  - Installed `transformers==5.27.1` and `sentencepiece==0.2.3` (plus HF runtime dependencies, no `torch`), pinned in `requirements.txt` (first `pip install` inside sandbox failed on `pypi.org` DNS; succeeded outside sandbox).
  - First run of `python partA/audit/fetch_hf_tokenizers.py` inside sandbox failed on `huggingface.co` DNS; succeeded outside sandbox (`results/a2_tokenizer_info.txt`), downloading tokenizer files only (no model weights, un-gated):
    - `gpt2` (`tiktoken`): `n_vocab = 50257`
    - `FacebookAI/xlm-roberta-base`: `vocab_size = 250002`, `4` files totaling `14166409` bytes (`13.51 MiB`): `config.json` (`615` B), `sentencepiece.bpe.model` (`5069051` B), `tokenizer.json` (`9096718` B), `tokenizer_config.json` (`25` B). *(Surprise vs prior web search: `FacebookAI/xlm-roberta-base` DOES ship `tokenizer.json` of `9.1 MB`, not absent / not `17.1 MB`.)*
    - `google/muril-base-cased`: `vocab_size = 197258` *(actual vs `197285` from search)*, `4` files totaling `3163729` bytes (`3.02 MiB`): `config.json` (`411` B), `special_tokens_map.json` (`113` B), `tokenizer_config.json` (`206` B), `vocab.txt` (`3162999` B).
- **Experiments & Results (FLORES-200 `devtest`, `1012` parallel sentences):**
  - **H4 (`partA/audit/h4_denominators.py` -> `results/a2_h4_denominators.txt`):**
    - Parallel avg words/sent (`line.split()`): `eng=21.64` (`1.000x`), `hin=25.34` (`1.171x`), `kan=15.91` (`0.735x`), `tam=16.58` (`0.766x`), `tel=16.74` (`0.773x`).
    - `lang/eng` ratio `min..max` span across 5 denominators (`word`, `cp`, `gr`, `byte`, `sent`): `hin` spans `3.92x` (`2.90..11.38x` `gpt2`; `0.49..1.91x` `xlm-r`; `0.45..1.78x` `muril`), `kan` `4.15x`, `tam` `4.22x`, `tel` `4.61x`.
  - **H9 (`partA/audit/h9_gpt2_invalid_utf8.py` -> `results/a2_h9_gpt2_utf8.txt`):**
    - Invalid single-token UTF-8 fraction: `eng = 72/27044 (0.0027)` at `0.2047 tok/byte`; `hin = 189306/200483 (0.9442)` at `0.5947 tok/byte`; `kan = 0.9504` (`0.9788 tok/B`), `tam = 0.9549` (`0.9965 tok/B`), `tel = 0.9450` (`0.9918 tok/B`).
  - **H10 & `REPORT_v0` claims (`partA/audit/h10_report_claims.py` -> `results/a2_h10_report_claims.txt`):**
    - H10 (`tok/sent`): `hin` drops from `198.11` (`gpt2`, `7.41x` `eng=26.72`) to `37.77` (`xlm-roberta-base`, `5.25x` fewer, `1.25x` `eng=30.30`) and `31.60` (`muril-base-cased`, `6.27x` fewer, `1.16x` `eng=27.25`); Dravidian drops from `12.97x–15.54x` (`gpt2`) to `1.32x–1.35x` (`xlm-r`) and `1.06x–1.20x` (`muril`). Refutes *"property of the script, not the tokenizer"*.
    - Claim (a): Within `gpt2`, `Pearson r(tok/word, tok/char) = 0.7803` (`hin`), `0.6654` (`eng`), and `(hin/eng tok/cp)/(hin/eng tok/word) = 7.463 / 6.331 = 1.1788` (fixed by words-per-code-point). Sharing one numerator cannot prove robustness.
    - Claim (b): True FLORES `gpt2` `tok/sent` ratio for `hin/eng` is `7.41x` (`198.11 / 26.72`), not `~6x`, and shrinks to `1.16x–1.25x` with multilingual/Indic-aware tokenizers.
  - **`partA/fertility_v1.py` (`results/a2_v0_vs_v1_flores.txt`):**
    - Default flags reproduce `fertility_v0.py` identically (`Compare-Object` empty).
    - All flags on (`--split-whitespace --micro --no-lower --per-sentence`): `eng=1.23 (26.72 t/s)`, `hin=7.83 (198.31 t/s, 7.42x)`, `kan=22.82 (363.01 t/s, 13.58x)`, `tam=25.05 (415.19 t/s, 15.54x)`, `tel=20.71 (346.59 t/s, 12.97x)`. (Slight `198.31` vs `198.11` difference comes from `fertility_v1.py` keeping `v0`'s NFC normalization in `read_lines`.)
- **Revision:** Conceptual flaws and `REPORT_v0` claims are fully refuted with saved evidence (`partA/audit/A2_part2_findings.md`). Ready for A3.

---

## 2026-12-15 — Part 1 Fixes (`A2_part1_findings.md`, `A2_part2_findings.md`) & Task A3 Tables/Charts

- **Hypothesis:** Standardizing Task A3 (`partA/corrected_analysis.py`) on FLORES-200 `devtest` with uniform preprocessing (NFC, original casing, `add_special_tokens=False`, micro-averaging) and 95% paired sentence bootstrap CIs (`seed=1337`, `1000` resamples) will produce fully reproducible cross-tokenizer tables (`results/a3_table.csv`) and charts across all four denominators.
- **Part 1 Cleanup Applied:**
  - Updated `partA/audit/A2_part1_findings.md` H8 category counts to `0 exact, 1 partial, 4 matched to a different line, 5 unrelated`.
  - Updated `partA/audit/A2_part2_findings.md`: relabeled Claim (a) and Claim (b) verdicts, documented preprocessing across scripts (`H4/H9/H10` raw vs `fertility_v1.py` NFC vs `fertility_v0.py` lowercase+NFC, explaining `198.11` vs `198.31` via the `+221` Hindi token NFC delta), and added the `FLM-4B` `128k` vocab / encoder-vocab-size caveat.
- **Setup & Dead End:**
  - Installed `matplotlib==3.11.2` (+ dependencies, pinned in `requirements.txt`; initial sandboxed `pip install` failed on `pypi.org` DNS, succeeded outside sandbox).
- **Experiment (`python partA/corrected_analysis.py --verify`):**
  - Generated `results/a3_table.csv` (`6112` bytes), `results/a3_summary.txt`, and 4 grouped bar charts (`results/a3_chart_per_sentence.png`, `results/a3_chart_per_utf8_byte.png`, `results/a3_chart_per_grapheme.png`, `results/a3_chart_per_word.png`).
  - Verified from-scratch reproducibility via subprocess re-run (`--verify`): byte-for-byte CSV match (`6112` bytes).
- **Result (per-sentence tokens & 95% paired bootstrap ratio CIs, `results/a3_summary.txt`):**
  - `gpt2` (`vocab=50257`): `eng=26.72`, `hin=198.31` (`7.42x`, `[7.3300, 7.5089]`), `kan=363.01` (`13.58x`, `[13.4248, 13.7417]`), `tam=415.19` (`15.54x`, `[15.3474, 15.7049]`), `tel=346.59` (`12.97x`, `[12.8064, 13.1286]`).
  - `xlm-roberta-base` (`vocab=250002`): `eng=30.30`, `hin=37.77` (`1.25x`, `[1.2352, 1.2569]`), `kan=40.97` (`1.35x`, `[1.3368, 1.3655]`), `tam=40.86` (`1.35x`, `[1.3341, 1.3618]`), `tel=39.89` (`1.32x`, `[1.3022, 1.3315]`).
  - `google/muril-base-cased` (`vocab=197258`): `eng=27.25`, `hin=31.55` (`1.16x`, `[1.1466, 1.1676]`), `kan=29.03` (`1.07x`, `[1.0531, 1.0773]`), `tam=28.86` (`1.06x`, `[1.0469, 1.0704]`), `tel=32.80` (`1.20x`, `[1.1894, 1.2185]`).
- **Revision:** All A3 tables, CIs, and charts for the 3 cached tokenizers are complete and byte-reproducible. Pending user decision on whether to add an un-gated modern decoder tokenizer (e.g., `Qwen/Qwen2.5`) before A3 denominator conclusions and A4 memo.

---

## 2026-12-15 — A3 Extension: `Qwen/Qwen2.5-0.5B` Tokenizer Added (4-Tokenizer Analysis)

- **Hypothesis:** Downloading tokenizer-only files for `Qwen/Qwen2.5-0.5B` (a modern open-access ~152k-vocab decoder tokenizer) and adding it to `partA/corrected_analysis.py` will allow comparing encoder-based multilingual tokenizers against a modern large-vocab decoder tokenizer under identical preprocessing.
- **Backup & Dead End:**
  - Backed up prior 3-tokenizer outputs to `results/a3_table_3tok.csv` and `results/a3_summary_3tok.txt`.
  - First run of `python partA/audit/fetch_qwen_tokenizer.py` inside the sandbox failed on `huggingface.co` DNS (`LocalEntryNotFoundError`); succeeded outside the sandbox.
- **Download Verification (`results/a3_qwen_tokenizer_info.txt`):**
  - `repo_id`: `Qwen/Qwen2.5-0.5B` (confirmed un-gated by successful unauthenticated download, no weights fetched).
  - `config.vocab_size`: `151936`, `tok.vocab_size`: `151643`, `len(tokenizer)`: `151665` (config pads embedding matrix to `151936`, whereas tokenizer has `151643` base BPE tokens + `22` special tokens = `151665`).
  - Downloaded files (`5` files, `11488226` bytes / `10.96 MiB`): `config.json` (`681` B), `merges.txt` (`1671839` B), `tokenizer.json` (`7031645` B), `tokenizer_config.json` (`7228` B), `vocab.json` (`2776833` B).
- **Experiment (`python partA/corrected_analysis.py --verify`):**
  - Re-ran with all 4 tokenizers (`gpt2`, `xlm-roberta-base`, `google/muril-base-cased`, `Qwen/Qwen2.5-0.5B`) on FLORES-200 `devtest` (`NFC`, no lowercasing, `add_special_tokens=False`, micro-averaged, `seed=1337`, `1000` paired bootstrap resamples).
  - Reproducibility check PASSED: fresh subprocess run matched `results/a3_table.csv` byte-for-byte (`8173` bytes).
- **Result (`Qwen/Qwen2.5-0.5B` rows, `results/a3_summary.txt`):**
  - `per_sentence`: `eng=27.29` (`1.00x`), `hin=120.51` (`4.42x`, `[4.3599, 4.4664]`), `kan=188.86` (`6.92x`, `[6.8320, 7.0032]`), `tam=166.83` (`6.11x`, `[6.0373, 6.1842]`), `tel=190.88` (`6.99x`, `[6.9004, 7.0851]`).
  - `per_utf8_byte`: `eng=0.2091` (`1.00x`), `hin=0.3614` (`1.73x`), `kan=0.5092` (`2.44x`), `tam=0.4004` (`1.91x`), `tel=0.5462` (`2.61x`).
  - `per_grapheme`: `eng=0.2093` (`1.00x`), `hin=1.4188` (`6.78x`), `kan=2.1149` (`10.10x`), `tam=1.6930` (`8.09x`), `tel=2.5229` (`12.05x`).
  - `per_word`: `eng=1.2612` (`1.00x`), `hin=4.7560` (`3.77x`), `kan=11.8712` (`9.41x`), `tam=10.0643` (`7.98x`), `tel=11.4045` (`9.04x`).
- **Revision:** 4-tokenizer A3 tables, CIs, and charts are complete and verified. Ready for A3 denominator conclusion and A4 memo.

---

## 2026-12-15 — Audit of `partA/A4_memo.md` and `partA/A3_conclusion.md` Against `results/a3_table.csv`

- **Hypothesis:** All numerical values cited in `partA/A4_memo.md` and `partA/A3_conclusion.md` match `results/a3_table.csv`, while any placeholders, statistical mismatches, or claims outside `results/a3_table.csv` must be flagged explicitly.
- **Experiment:** Checked every number and claim in `partA/A4_memo.md` and `partA/A3_conclusion.md` line-by-line against `results/a3_table.csv` (`81` lines including header).
- **Result:**
  - **Numeric matches:** Every tokenizer/language/ratio value cited in both files (`gpt2`, `Qwen/Qwen2.5-0.5B`, `xlm-roberta-base`, `google/muril-base-cased` across `per_sentence`, plus `gpt2` `hin` `per_utf8_byte=2.90x` and `per_grapheme=11.39x`, and `n_sentences=1012`) matches its corresponding row in `results/a3_table.csv` when rounded to 2 decimal places.
  - **Problems flagged (no edits made to either markdown file):**
    1. `partA/A4_memo.md` line 31 contains an unresolved placeholder `[choose a threshold, e.g. 25%]`, and `25%` is not derived from `results/a3_table.csv`.
    2. `partA/A4_memo.md` line 29 compares **median** tokens per request against FLORES predictions, whereas `results/a3_table.csv` reports **mean** (`total_tokens / 1012`), not median.
    3. Claims not supported by `results/a3_table.csv` alone: `FLM-4B`'s tokenizer (absent from CSV; comes from `bench/model_spec.md`), routing/encoder architecture claims (`cannot be routed separately`, `encoder tokenizers and cannot be used for generation`), GPU memory/cost scaling, FLORES domain/chat-traffic caveats, and `~6x` from `REPORT_v0.md`.
    4. Minor naming omission: `Qwen2.5-0.5B` and `muril-base-cased` omit `Qwen/` and `google/` prefixes present in `results/a3_table.csv`.
    5. `partA/A4_memo.md` line 19 suggests running `partA/corrected_analysis.py` with `FLM-4B`'s tokenizer, though `corrected_analysis.py` currently has no `--tokenizer` CLI argument.
- **Revision:** Listed all matching CSV rows and flagged problems only without rewriting the user's text.

---

## 2026-12-16 — Part B: Capacity Reconciliation & Throughput Audit (`partB/capacity.py`)

- **Hypothesis:** Computing KV-cache capacity from `starter_kit/bench/model_spec.md` (`2 * 28 * 8 * 128 * 2 = 114688` B/tok) will match `kv_cache_util` and `preempted_seqs` in `starter_kit/bench/bench_log.csv` under either decimal GB or binary GiB conventions, explain the `prompt_len=3584` throughput drop past `batch=24`, and show `reported_tok_s` counts `prompt_len + gen_len`.
- **Experiment (`python partB/capacity.py` -> `results/partb_capacity.txt`):**
  - Parsed `model_spec.md` and `bench_log.csv` (`13` rows), evaluated both decimal GB (`1 GB = 10^9` B) and binary GiB (`1 GiB = 2^30` B, keeping `4.2e9 * 2` B weights) against `kv_cache_util`, analyzed `prompt_len=3584`, recomputed `reported_tok_s`, and derived `batch=24` long-prompt goodput two independent ways.
- **Result:**
  - **B1:** `KV bytes/token = 114688 B` (`469762048 B` per `4096`-token seq). Decimal GB gives `12.080 GB` usable KV (`25.7151` -> `25` max seqs, MAE vs `kv_cache_util` = `0.0027`, max error = `0.0046`), vs binary GiB `12.6569 GiB` (`28.9300` -> `28` max seqs, MAE = `0.0261`, max error = `0.1004` at `batch=24`). Decimal GB also matches exact preemption onset (`32 - 25 = 7` and `48 - 25 = 23`).
  - **B2:** On `prompt_len=3584`, `reported_tok_s` peaks at `1607.4` (`batch=24`, `preempted_seqs=0`, `kv_cache_util=0.93`) and drops to `1384.0` (`-13.90%`, `batch=32`, `7` preempted, `kv_cache_util=0.97`) and `1298.5` (`-19.22%`, `batch=48`, `23` preempted). Capping `max_num_seqs=24` predicts `48` requests in two waves (`wall_clock_s = 122.32 s`, `-19.21%`; `reported_tok_s = 1607.3`, `+23.78%`; `goodput = 200.92 gen tok/s`, `preempted_seqs = 0`).
  - **B3:** `num_requests * (prompt_len + gen_len) / wall_clock_s` matches `reported_tok_s` across all `13` rows (`max |diff| = 0.193 tok/s`). Batch-24 long-prompt goodput: Way 1 (`wall_clock_s`) = `200.92 gen tok/s`; Way 2 (`ttft_ms_p50 + (gen_len-1)*itl_ms_p50`) = `247.78 gen tok/s` (`e2e_ms_p95` bound = `177.52 gen tok/s`). At `batch=16`, short prompts deliver `294.46` vs `163.94 gen tok/s` (`1.80x` higher).
  - **B4:** Recomputed prefill tokens counter: expected `0` for `batch<=24`, `>= 25088` (`7 * 3584`) at `batch=32`, and `>= 82432` (`23 * 3584`) at `batch=48`.
- **Revision:** Recorded all B1–B4 arithmetic and answers in `partB/answers.md`, strictly traced to `results/partb_capacity.txt`.

---

## 2026-12-16 — Part B Fixes: Goodput Reconciliation Gap, Log Inconsistency, B2 Options, and B4 Stack Scope

- **Hypothesis:** In B3, Way 2 (`ttft_ms_p50 + (gen_len-1)*itl_ms_p50`) initially disagreed with Way 1 (`wall_clock_s` goodput) (`247.78` vs `200.92 gen tok/s`), and `e2e_ms_p95` vs `wall_clock_s` showed unexpected ordering across rows; additionally, B2 needed explicit wave-2 latency cost and FP8 KV-cache capacity arithmetic, and B4 needed conditional vLLM metric framing.
- **Experiment (`python partB/capacity.py` -> `results/partb_capacity.txt`):**
  - Added percentage gap between Way 2 and Way 1, decode-only `batch_size * 1000 / itl_ms_p50`, per-row `e2e_ms_p95 / 1000` vs `wall_clock_s` check, Wave-2 queueing latency arithmetic, and FP8 KV-cache capacity arithmetic (`1` B/element).
- **Result:**
  - **B3:** Headline goodput (Way 1) = `200.92 gen tok/s`; optimistic cross-check (Way 2) = `247.78 gen tok/s` (`+23.33%` gap because `ttft_ms_p50` and `itl_ms_p50` are medians while `wall_clock_s` is set by the slowest request); third check decode-only = `249.82 gen tok/s`. Unexplained log inconsistency: `e2e_ms_p95 / 1000 > wall_clock_s` on all `12` rows from `batch=1` to `batch=32` (e.g. `batch=24`: `69.22 s vs 61.16 s`, `+8.06 s`), while at `batch=48` `e2e_p95 = 105.43 s < wall_clock_s = 151.41 s` (`-45.98 s`).
  - **B2:** Option 1 (`max_num_seqs=24`) assumes waves behave like the measured `batch=24` row and predicts `1607.3 tok/s` (`+23.78%`), `preempted_seqs=0`, at a predicted Wave-2 tail latency cost of `61.16 + 61.16 = 122.32 s` (or `61.16 + 69.22 = 130.38 s` vs `105.43 s` at `batch=48`). Option 2 (FP8 KV cache): `57,344 B/tok`, `floor(12080000000 / 234881024) = 51` sequences (capacity prediction only; no throughput prediction).
  - **B4:** `model_spec.md` does not name the stack (exact metric names unverified). If vLLM: `vllm:num_preemptions_total` (`0` for `batch<=24`, `>=7` at `32`, `>=23` at `48`) alongside KV-cache usage gauge (`~0.97`); conditional recomputed-token minimums (`25,088` and `82,432`) apply only if recompute mode is used.
- **Revision:** Updated `partB/answers.md` with all predictions labeled explicitly as predictions and every number verified in `results/partb_capacity.txt`.

---

## 2026-12-17 — Part C and Final Audit

- **Hypothesis:** Reviewing `partC/memo.md` and auditing the entire repository against `AI_Intern_Assignment_2026.pdf` will expose any remaining arithmetic, grounding, completeness, or hygiene gaps before submission.
- **Part C Review & Revisions (`partC/memo.md`):**
  - `partC/memo.md` was drafted with Claude's help and reviewed by this agent.
  - *Gaps found in the first draft:* (1) no decision rule for the `55%–64%` band between kill (`<55%`) and success (`>=65%`), (2) `10` repeated reliability pairs not budgeted in reviewer hours, (3) an unmeasurable `"within 2 points"` accuracy threshold (`SE ~ ±6 points` at `n=200`), (4) missing GPU generation time for `10,000` synthetic pairs, plus missing serving KV-cache overhead for few-shot prompts and unreviewed-language launch gate.
  - *Fixes applied in `partC/memo.md`:* added a `days 6–7` (`<= 5.5 h`) variant round for `55%–64%`, budgeted `40` extra repeat pairs (`440` judgements = `11 h`, leaving `12.5 h` / `500` spare judgements out of `25 h` usable before launch review), replaced the 2-point accuracy rule with `>=95%` `"same meaning"`, added `~50 min` generation cost (`3M` output tokens at `1,000 tok/s`) and `~115 MB/seq` KV-cache estimate (`1,000` prompt tokens at `114,688 B/tok`), and added an automatic-check flag gate (`>5%` failure across `200` sampled outputs).
- **Final Audit Cleanup & Missing Notebook Items:**
  - *Previously unnamed `results/` files now recorded:* `results/a1_archive_meta.json` (FLORES archive URL/size/SHA-256 metadata for offline re-verification), `results/a2_v1_default_flores.txt` (raw output of `partA/fertility_v1.py` with default flags on FLORES), and `results/a2_v1_allflags_flores.txt` (raw output of `partA/fertility_v1.py` with `--split-whitespace --micro --no-lower --per-sentence` on FLORES, combined with `a2_v0_flores.txt` in `results/a2_v0_vs_v1_flores.txt`).
  - *Correction to line 73 (kept intact above without deleting history):* the digit-mismatch explanation on line 73 (`"reflect natural SOV vs SVO word-order differences and spelled-out numbers like 'three' vs '3'"`) was **retracted** because it was never verified by printing those mismatched lines.
  - *Manual path redaction (paths only, no numbers changed):* replaced absolute `file`-URI repo links with repo-relative paths in `partA/build_corpus.py`, `partA/CORPUS.md`, `partA/audit/A2_part1_findings.md`, `partA/audit/A2_part2_findings.md`, and `partB/answers.md`; manually redacted local user-home path prefixes to `<HF_CACHE>` in `results/a2_tokenizer_info.txt` and `results/a3_qwen_tokenizer_info.txt`, and `<USER_HOME>\...` in `NOTEBOOK.md` line 16.
  - *Memo & repo hygiene fixes:* clarified `partA/A4_memo.md` (`FLM-4B` requires adding to the hardcoded tokenizer list in `partA/corrected_analysis.py`; `25%` labeled as an operational alert threshold rather than a CSV number), qualified `partA/A3_conclusion.md` (`"3 bytes per Indic-script letter (code point); spaces and punctuation take 1 byte"`), deleted `partA/__pycache__/` and duplicate `partA/fertility.py`, added `.gitignore`, and added `partA/audit/fetch_qwen_tokenizer.py` to `README.md`.
- **Result & Revision:** Re-ran `python -B partA/build_corpus.py` (`partA/CORPUS.md` regenerated with relative links and identical numbers), confirmed zero remaining absolute local path hits, and verified byte-for-byte output match for `partB/capacity.py`, `partA/audit/h1_split_whitespace.py`, and `partA/fertility_v1.py`.

---

## 2026-12-17 — B3 Goodput Fix: Two Ways (`wall_clock_s` and `reported_tok_s` Share) + Median Cross-Checks

- **Hypothesis:** Presenting batch-24 long-prompt goodput directly via (1) `generated tokens / wall_clock_s` and (2) `reported_tok_s` minus its prompt-token share (`reported_tok_s * gen_len / (prompt_len + gen_len)`) reconciles to the same honest goodput (`~200.92–200.93 gen tok/s`), while keeping the median-timing derivations (`247.78`, `249.82`) explicitly labeled as optimistic cross-checks.
- **Experiment (`python -B partB/capacity.py` -> `results/partb_capacity.txt`):**
  - Added Way 2 (`1607.4 * 512 / 4096 = 1607.4 - 1406.475 = 200.925`) alongside Way 1 (`12288 / 61.16 = 200.92`), keeping `247.78` and `249.82` as optimistic cross-checks 1 and 2.
- **Result:**
  - Way 1 (`wall_clock_s`): `200.92 gen tok/s`.
  - Way 2 (`reported_tok_s` minus prompt share): `200.925` (`~200.93 gen tok/s`).
  - Optimistic cross-checks (median timings): `247.78 gen tok/s` (`+23.33%` gap) and `249.82 gen tok/s` (decode-only).
- **Revision:** Updated `partB/answers.md` and `results/partb_capacity.txt` without changing any other numbers.
