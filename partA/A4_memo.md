# A4 Recommendation Memo

## Corrected headline numbers
Tokens per parallel sentence on FLORES-200 devtest (1012 sentences), NFC, no lowercasing:

| Tokenizer | eng | hin | kan | tam | tel |
|---|---|---|---|---|---|
| gpt2 | 26.72 | 198.31 (7.42x) | 363.01 (13.58x) | 415.19 (15.54x) | 346.59 (12.97x) |
| Qwen2.5-0.5B | 27.29 | 120.51 (4.42x) | 188.86 (6.92x) | 166.83 (6.11x) | 190.88 (6.99x) |
| xlm-roberta-base | 30.30 | 37.77 (1.25x) | 40.97 (1.35x) | 40.86 (1.35x) | 39.89 (1.32x) |
| muril-base-cased | 27.25 | 31.55 (1.16x) | 29.03 (1.07x) | 28.86 (1.06x) | 32.80 (1.20x) |

The v0 report said "Hindi costs ~6x". Under gpt2 the real figure is 7.42x, and it is
not general: it drops sharply with other tokenizers.

## Routing recommendation
Do not budget a fixed "6x for Indic". Budget per language, using tokens per sentence from the tokenizer of the model we actually serve. FLM-4B's tokenizer was not measured, so the first step is to add FLM-4B's tokenizer to partA/corrected_analysis.py (the tokenizer list is hardcoded) and rerun it. A tokenizer cannot be routed separately from its model, so send Indic traffic to a
different model only if that model's tokenizer measurably reduces tokens per sentence.
Kannada, Tamil and Telugu are worse than Hindi under gpt2 and Qwen, so budget them separately.

## Biggest caveat
FLORES is formal, edited, translated text. Real assistant traffic (casual, typo-filled,
code-mixed) may tokenize worse, so these ratios may understate real costs.

## Metric to monitor in production
Mean (and p95) tokens per request by language, compared with the FLORES prediction for the same tokenizer. If the real ratio to English differs from the predicted ratio by more than 25% (an operational alert threshold, chosen because the 95% bootstrap intervals on our ratios are only about ±1-2% — for example gpt2 Hindi 7.33 to 7.51, results/a3_table.csv — not a number from the CSV), treat this analysis as wrong for real traffic.