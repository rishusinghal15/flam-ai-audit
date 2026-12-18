# A2 Part 1 — Code-Level Audit Findings (`fertility_v0.py`)

All numbers below come directly from isolated single-variable experiments saved under [results/](../../results/) using [partA/fertility_v0.py](../fertility_v0.py) (`gpt2` tokenizer) on both `starter_kit/corpus_sample` and our FLORES-200 `devtest` corpus (`partA/corpus`).

| Hypothesis | Exact Command & Result File | Before (`v0`) | After (Isolated Change) | One-Sentence Proof (Delta & Direction) | Verdict |
|---|---|---|---|---|---|
| **H1**: `line.split(" ")` vs `line.split()` | `python partA/audit/h1_split_whitespace.py` ([a2_h1_split_whitespace.txt](../../results/a2_h1_split_whitespace.txt)) | sample: `eng=1.2652`, `hin=7.4485`; FLORES: `eng=1.2874`, `hin=7.8651`, `kan=22.5698`, `tam=25.1270`, `tel=20.5656` | sample: `eng=1.2831` (`+1.41%`), `hin=7.5985` (`+2.01%`); FLORES: `eng=1.2874` (`0.00%`), `hin=7.8669` (`+0.02%`), `kan=23.0193` (`+1.99%`), `tam=25.2523` (`+0.50%`), `tel=20.8298` (`+1.28%`) | Double ASCII spaces (`['U+0020', 'U+0020']`, verified in `208/1012` FLORES `kan` lines, `136` `tel`, `75` `tam`, `6` `hin`, and `1` each in `sample`) cause `split(" ")` to insert empty `""` word elements, inflating word counts and understating fertility by up to `0.4495` tok/word (`1.99%` in `kan`). | **code bug** |
| **H2**: Macro-average of per-line ratios vs micro-average (`total_tok / total_words`) | `python partA/audit/h2_macro_vs_micro.py` ([a2_h2_macro_vs_micro.txt](../../results/a2_h2_macro_vs_micro.txt)) | macro fert — sample: `eng=1.2652`, `hin=7.4485`; FLORES: `eng=1.2874`, `hin=7.8651`, `kan=22.5698`, `tam=25.1270`, `tel=20.5656` | micro fert — sample: `eng=1.2532` (`-0.95%`), `hin=7.4032` (`-0.61%`); FLORES: `eng=1.2782` (`-0.71%`), `hin=7.8247` (`-0.51%`), `kan=22.2970` (`-1.21%`), `tam=24.9004` (`-0.90%`), `tel=20.4255` (`-0.68%`) | In this corpus micro-averaging lowers fertility by `0.5%–1.2%` (`-0.51%` to `-1.21%` on FLORES; `-0.95%` / `-0.61%` on sample) because macro-averaging gives every sentence equal weight rather than weighting by corpus word count (`sum(tokens)/sum(words)`). | **methodological weakness** |
| **H3**: `len(line)` code points vs grapheme clusters (`\X`) and UTF-8 bytes | `python partA/audit/h3_char_vs_grapheme_bytes.py` ([a2_h3_char_grapheme_bytes.txt](../../results/a2_h3_char_grapheme_bytes.txt)) | `tok/cp` — sample: `eng=0.2256`, `hin=1.5791` (`7.00x`); FLORES: `eng=0.2141`, `hin=1.5293` (`7.14x`), `kan=2.6599` (`12.43x`), `tam=2.7239` (`12.73x`), `tel=2.6452` (`12.36x`) | `tok/gr` / `tok/B` — sample `hin`: `2.4497` (`10.86x`) / `0.5990` (`2.65x`); FLORES `hin`: `2.3406` (`10.93x`) / `0.5948` (`2.78x`); `kan`: `4.0656` (`18.99x`) / `0.9786` (`4.58x`); `tam`: `4.2148` (`19.69x`) / `0.9962` (`4.66x`); `tel`: `4.6052` (`21.51x`) / `0.9910` (`4.63x`) | On FLORES, the Hindi/English ratio is `7.14x` per code point vs `10.93x` per grapheme cluster (and `12.36x` vs `21.51x` for Telugu), showing that using code points understates the cross-language ratio per visual character while `tok/UTF-8 byte` sits at `2.78x`–`4.66x`. | **conceptual** (code computes code points as written) |
| **H5**: `line.lower()` vs original case | `python partA/audit/h5_lowercasing.py` ([a2_h5_lowercasing.txt](../../results/a2_h5_lowercasing.txt)) | `line.lower()` — sample: `eng=1.2652`, `hin=7.4485` (`5.8871x`); FLORES: `eng=1.2874`, `hin=7.8651` (`6.1095x`), `kan=22.5698` (`17.5318x`), `tam=25.1270` (`19.5182x`), `tel=20.5656` (`15.9750x`) | original case — sample: `eng=1.2293` (`+2.92%` raised by `lower()`), `hin=7.4485` (`0.00%`), `hin/eng=6.0590x`; FLORES: `eng=1.2444` (`+3.45%` raised by `lower()`), `hin=7.8647` (`6.3200x`), `kan=22.5686` (`18.1357x`), `tam=25.1256` (`20.1904x`), `tel=20.5598` (`16.5215x`) | Relative to original case, `line.lower()` raises English fertility by `+3.45%` on FLORES (`+2.92%` on sample, `1012/1012` FLORES `eng` lines altered) while shifting Indic fertility by `<=0.03%` (observed on embedded Latin acronyms like `QVC`, `ADT`, `ZMapp`), understating Indic/English ratios by `0.21x–0.67x`. | **measured distortion** |
| **H6**: `unicodedata.normalize("NFC", line)` vs raw unnormalized text | `python partA/audit/h6_nfc_normalization.py` ([a2_h6_nfc.txt](../../results/a2_h6_nfc.txt)) | sample (`NFC`): `eng=1.2652` (`99` tok), `hin=7.4485` (`459` tok); FLORES: `eng=1.2874` (`27994`), `hin=7.8651` (`200696`), `kan=22.5698` (`367388`), `tam=25.1270` (`420194`), `tel=20.5656` (`350848`) | sample (`raw`): identical (`0` non-NFC); FLORES `eng`: identical; `hin=7.8564` (`200475` tok, `-0.0087` / `-0.11%`); `kan=22.5723` (`367427`, `+0.0025`); `tam=25.1273` (`420200`, `+0.0003`); `tel=20.5662` (`350863`, `+0.0006`) | NFC has zero effect on `corpus_sample` and shifts FLORES fertility by `<=0.11%` (`+221` tokens in `hin` where `U+095B` -> `U+091C + U+093C` and `U+095C` -> `U+0921 + U+093C`; `<=0.01%` in Dravidian). | **negligible on FLORES (<=0.11%), zero on sample** |
| **H7**: `random.seed(1337)` unused | `python partA/audit/h7_random_seed.py` ([a2_h7_random_seed.txt](../../results/a2_h7_random_seed.txt)) | `seed=1337`: sample `eng=1.265205627705628`, `hin=7.448452380952380`; FLORES `eng=1.287365086178338`, `hin=7.865102262246349`, etc. | `seed=9999`: exact match (`exact_eq = True` to 15 decimals across all 7 `(corpus, lang)` pairs); AST shows `random` only on line 25 | Varying the RNG seed produces bitwise-identical outputs across every corpus and language because `random` is never called after line 25. | **harmless** |
| **H8**: `corpus_sample` line-by-line parallel alignment | `python partA/audit/h8_sample_alignment.py` ([a2_h8_sample_alignment.txt](../../results/a2_h8_sample_alignment.txt)) | Assumed `10/10` parallel line-by-line (`eng_sample.txt` vs `hin_sample.txt`) | `0/10` exact translations (manual counts: `0` exact, `1` partial, `4` matched to a different line, `5` unrelated) | Printing all 10 pairs shows `0/10` exact line-by-line translations; misalignment does not change any single language's standalone fertility, only per-sentence cross-language comparisons. | **data problem** |

---

## Supporting Evidence Details

### H1 — 3 FLORES Kannada Double-Space Lines (`repr()`)
From [results/a2_h1_split_whitespace.txt](../../results/a2_h1_split_whitespace.txt), all 3 sampled double-space spans are two ASCII spaces (`['U+0020', 'U+0020']`):
- **Line 1:** `'" ಈ ಮೊದಲು ಡಯಾಬೆಟಿಕ್ ಆಗಿದ್ದ ಆದರೆ ಈಗ  ಡಯಾಬೆಟಿಕ್ ಅಲ್ಲದ 4 ತಿಂಗಳ ಇಲಿಗಳು ನಮ್ಮ  ಬಳಿ ಇವೆ," ಎಂದು ಅವನು ಹೇಳಿದ.'`
- **Line 6:** `'ಈ ಮುಂಚೆ, ಜೇಮೀ ಸಿಮಿನಾಫ್,  ರಿಂಗ್ ಕಂಪನಿಯ CEO, ಅವನ ಮನೆಯ ಡೋರ್\u200cಬೆಲ್ ಅವನ ಗ್ಯಾರೇಜಿನಲ್ಲಿ ಇದ್ದ ಅಂಗಡಿಯ ತನಕ ಕೇಳದೇ  ಹೋದಾಗ ಅವನು ಈ  ಕಂಪನಿ ಶುರು ಮಾಡಿದ ಎಂದು ವಿವರಿಸಿದ್ದ.'`
- **Line 12:** `'Zmapp ಎಂಬ ಒಂದು ಆಂಟಿಬಾಡಿ ಕಾಕ್ ಟೇಲ್, ಮೊದಲು ಉತ್ತೇಜಕ ಫಲಿತಾಂಶ ತೋರಿದರೂ, ನಂತರದ ಅಧ್ಯಯನಗಳು ಅದು ಸಾವನ್ನು ತಡೆಗಟ್ಟುವಲ್ಲಿ  ಅಂದುಕೊಂಡದ್ದಕ್ಕಿಂತ ಕಡಿಮೆ ಪ್ರಯೋಜನಕಾರಿ ಎಂದು ತಿಳಿದು ಬಂತು.'`

### H5 — 3 FLORES Hindi Lines Changed by `line.lower()`
From [results/a2_h5_lowercasing.txt](../../results/a2_h5_lowercasing.txt), the changed characters in the first 3 affected Hindi lines are embedded uppercase Latin acronyms/names:
- **Line 9 (`Q->q, V->v, C->c`):** `2017 के अंत में, सिमिनॉफ़ शॉपिंग टेलीविज़न चैनल QVC में दिखाई दिए.` -> `... qvc ...`
- **Line 10 (`A->a, D->d, T->t`):** `रिंग ने अपनी प्रतिस्पर्धी कंपनी ADT कॉर्पोरेशन के साथ एक मुकदमा निपटाया है.` -> `... adt ...`
- **Line 12 (`Z->z, M->m`):** `एक एंटीबॉडी कॉकटेल, ZMapp, ने शुरुआत में इस क्षेत्र में विश्वास दिखाया था...` -> `... zmapp ...`

### H6 — 3 FLORES Hindi Lines Changed by NFC (`U+` Code Points)
From [results/a2_h6_nfc.txt](../../results/a2_h6_nfc.txt), NFC decomposes precomposed Devanagari nukta letters into base consonant + combining nukta (`U+093C`), increasing `gpt2` byte-level tokens:
- **Line 6 (`tok_raw=219`, `tok_nfc=221`):** `raw=['U+095B(DEVANAGARI LETTER ZA)']` -> `nfc=['U+091C(DEVANAGARI LETTER JA)', 'U+093C(DEVANAGARI SIGN NUKTA)']`
- **Line 25 (`tok_raw=230`, `tok_nfc=233`):** `raw=['U+095B(DEVANAGARI LETTER ZA)']` -> `nfc=['U+091C(DEVANAGARI LETTER JA)', 'U+093C(DEVANAGARI SIGN NUKTA)']` and `raw=['U+095C(DEVANAGARI LETTER DDDHA)']` -> `nfc=['U+0921(DEVANAGARI LETTER DDA)', 'U+093C(DEVANAGARI SIGN NUKTA)']`
- **Line 45 (`tok_raw=160`, `tok_nfc=162`):** `raw=['U+095C(DEVANAGARI LETTER DDDHA)']` -> `nfc=['U+0921(DEVANAGARI LETTER DDA)', 'U+093C(DEVANAGARI SIGN NUKTA)']`

### H8 — All 10 Sample Pairs (Manual Alignment Judgments)
Pairs printed verbatim by `python partA/audit/h8_sample_alignment.py` ([a2_h8_sample_alignment.txt](../../results/a2_h8_sample_alignment.txt)); the alignment labels below are **manual**:

| Line | `eng_sample.txt` | `hin_sample.txt` | Manual Judgment |
|---:|---|---|---|
| 1 | Bengaluru International Airport handled record traffic in March. | मुझे सुबह की चाय बहुत पसंद है। | **unrelated** |
| 2 | The Quarterly Review meeting moved to Thursday. | बेंगलुरु में आज हल्की बारिश हो रही है। | **unrelated** |
| 3 | I bought this book yesterday from a small shop near MG Road. | यह किताब मैंने कल ही खरीदी थी। | **partial** (Hindi omits "from a small shop near MG Road") |
| 4 | Children are playing cricket on the ground. | हम अगले हफ़्ते मैसूर जा रहे हैं। | **matched to a different line** (`hin4` = `eng8`) |
| 5 | The train arrived exactly on time. | क्या तुमने खाना खा लिया? | **unrelated** (`hin5` matches no English line; `eng5` matches `hin6`) |
| 6 | NASA and ISRO announced a joint mission update. | ट्रेन ठीक समय पर पहुँची। | **matched to a different line** (`hin6` = `eng5`) |
| 7 | Please keep the books  in the cupboard. | बच्चे मैदान में क्रिकेट खेल रहे हैं। | **matched to a different line** (`hin7` = `eng4`) |
| 8 | We are visiting Mysuru next week. | मुझे थोड़ा पानी चाहिए। | **unrelated** (`hin8` matches no English line; `eng8` matches `hin4`) |
| 9 | Do you want tea or coffee? | आज दफ़्तर में बहुत काम था। | **unrelated** |
| 10 | The GPU cluster ran out of memory during the night job. | किताबें  अलमारी में रखी हैं। | **matched to a different line** (`hin10` corresponds to `eng7`) |

Summary of manual line-by-line counts (`10` pairs): `0` exact, `1` partial, `4` matched to a different line, `5` unrelated.
