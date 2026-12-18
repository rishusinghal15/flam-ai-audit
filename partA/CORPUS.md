# A1 Evaluation Corpus (`partA/corpus/`)

Generated programmatically by [build_corpus.py](build_corpus.py) from verified outputs in [results/a1_corpus_build.txt](../results/a1_corpus_build.txt) and [results/a1_sentence_scripts.tsv](../results/a1_sentence_scripts.tsv).

## Source & Provenance

- **Dataset:** FLORES-200 (`devtest` split), 5-way parallel corpus for `eng_Latn`, `hin_Deva`, `kan_Knda`, `tam_Taml`, and `tel_Telu`.
- **Download URL:** `https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz`
- **Archive size:** `25585843` bytes (24.40 MiB)
- **Archive SHA-256:** `b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6`
- **Extracted files (original filenames preserved):**
  - `partA/corpus/eng_Latn.devtest`
  - `partA/corpus/hin_Deva.devtest`
  - `partA/corpus/kan_Knda.devtest`
  - `partA/corpus/tam_Taml.devtest`
  - `partA/corpus/tel_Telu.devtest`

## Domain & Corpus Size

- **Domain:** Wikimedia sources (Wikinews, Wikijunior, Wikivoyage) as described by the FLORES authors; not verified by us.
- **Equal line counts across all 5 files:** `True` (`1012` lines per file, `0` empty lines).
- **Avg Words/Line definition:** computed with Python default whitespace splitting `len(line.split())` (not `line.split(" ")`), averaged over the `1012` lines.

| File | Lines | Empty Lines | Non-NFC Lines | Total Chars (code points) | Avg Chars/Line | Avg Words/Line (`split()`) |
|---|---:|---:|---:|---:|---:|---:|
| `eng_Latn.devtest` | 1012 | 0 | 0 | 131966 | 130.40 | 21.64 |
| `hin_Deva.devtest` | 1012 | 0 | 93 | 131079 | 129.52 | 25.34 |
| `kan_Knda.devtest` | 1012 | 0 | 7 | 138140 | 136.50 | 15.91 |
| `tam_Taml.devtest` | 1012 | 0 | 2 | 154133 | 152.31 | 16.58 |
| `tel_Telu.devtest` | 1012 | 0 | 1 | 132505 | 130.93 | 16.74 |

## Preprocessing

- **None applied on disk:** The 5 `.devtest` files were extracted verbatim from the archive. No lowercasing, punctuation stripping, whitespace normalization, or Unicode normalization was applied (verification stripped only the trailing `\n` per line).
- **Observed non-NFC lines:** `hin_Deva.devtest` has `93` non-NFC lines, `kan_Knda.devtest` has `7`, `tam_Taml.devtest` has `2`, `tel_Telu.devtest` has `1`, and `eng_Latn.devtest` has `0`. Files remain unmodified on disk; any effect of NFC normalization will be isolated in A2.

## Integrity Checks (Scripts & Digit Alignment)

- **Per-sentence Unicode script check** (ignoring digits, punctuation, symbols, format chars, and Latin names/acronyms; full per-sentence table in [results/a1_sentence_scripts.tsv](../results/a1_sentence_scripts.tsv)):
  - `eng_Latn.devtest` (expected `LATIN`): `LATIN`: 1012; flagged sentences = `0`
  - `hin_Deva.devtest` (expected `DEVANAGARI`): `DEVANAGARI`: 967, `DEVANAGARI,LATIN`: 45; flagged sentences = `0`
  - `kan_Knda.devtest` (expected `KANNADA`): `KANNADA`: 936, `KANNADA,LATIN`: 76; flagged sentences = `0`
  - `tam_Taml.devtest` (expected `TAMIL`): `TAMIL`: 935, `LATIN,TAMIL`: 77; flagged sentences = `0`
  - `tel_Telu.devtest` (expected `TELUGU`): `TELUGU`: 851, `LATIN,TELUGU`: 161; flagged sentences = `0`
- **Total flagged cross-script sentences:** `0`
- **Digit-sequence alignment check** (comparing normalized `\d+` sequences per line across all 5 files, on lines containing >=1 digit):
  - Lines with at least one digit matching: `152/278` (`0.5468`)

## Verified Parallel Alignment (3 Sampled Triples, `seed=1337`)

- **Line 547 (index 546):**
  - `eng`: It was to last for the next 40 years and would be fought for real, by proxy armies, on battlefields from Africa to Asia, in Afghanistan, Cuba and many other places.
  - `hin`: इसे अगले 40 सालों तक चलना था और यह असली में, छद्म सेनाओं द्वारा, अफ़्रीका से लेकर एशिया तक की युद्धभूमियों पर, अफ़गानिस्तान, क्यूबा और दूसरी कई जगहों पर होना था.
  - `kan`: ಇದು ಮುಂದಿನ 40 ವರ್ಷಗಳ ಕಾಲ ನಡೆಯಬೇಕಾಗಿತ್ತು ಮತ್ತು ಆಫ್ರಿಕಾದಿಂದ ಏಷ್ಯಾದ ಯುದ್ಧಭೂಮಿಯಲ್ಲಿ, ಅಫ್ಘಾನಿಸ್ತಾನ, ಕ್ಯೂಬಾ ಮತ್ತು ಇತರ ಅನೇಕ ಸ್ಥಳಗಳಲ್ಲಿ ಅಸ್ತಿತ್ವಕ್ಕಾಗಿ ಉಗ್ರವಾಗಿ ಕಾಳಗ ಮಾಡಬೇಕಾಗಿತ್ತು.
- **Line 633 (index 632):**
  - `eng`: Vatican City uses Italian in its legislation and official communications.
  - `hin`: वैटिकन सिटी अपने कानूनी और आधिकारिक संचार में इतालवी का उपयोग करता है।
  - `kan`: ವ್ಯಾಟಿಕನ್ ನಗರ ತನ್ನ ಶಾಸನ ಮತ್ತು ಅಧಿಕೃತ ಸಂವಹನಗಳಲ್ಲಿ ಇಟಾಲಿಯನ್ ಅನ್ನು ಬಳಸುತ್ತದೆ.
- **Line 948 (index 947):**
  - `eng`: It's worth half an hour to stroll about the intriguing village.
  - `hin`: कुतूहल गाँव में आधे घंटे टहलना समय की हानि नहीं है।
  - `kan`: ಈ ಆಕರ್ಷಕ ಹಳ್ಳಿಯಲ್ಲಿ ಅಡ್ಡಾಡಲು ಅರ್ಧ ಗಂಟೆ ಸಮಯ ತೆಗೆದುಕೊಳ್ಳುತ್ತದೆ.

## What This Corpus Cannot Tell Us

This corpus (`1012` parallel sentences, averaging `129.52`–`152.31` characters per line) cannot measure tokenizer behavior on real production chat traffic, casual/conversational assistant replies, code-mixed text (e.g., Hinglish or Romanized Dravidian languages), typos, source code, Markdown/JSON formatting, or multi-turn long-context prompts. Because the target sentences are translations from English Wikimedia prose, phrasing and named entities may also reflect translationese rather than native user queries, and token counts alone cannot tell us anything about downstream model accuracy or generation quality.
