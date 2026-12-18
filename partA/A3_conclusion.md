# A3 Conclusion

**The number that should drive routing and cost is tokens per parallel sentence.**

**Why:** Cost and GPU memory grow with the number of tokens in a request. A parallel
sentence means the same meaning in every language, so counting tokens per sentence
compares like with like. Words are not equal units across languages (FLORES averages
21.64 English words per sentence but 15.91 Kannada words for the same meaning,
partA/CORPUS.md), UTF-8 bytes depend on how a script is encoded (3 bytes per Indic-script letter (code point); spaces and punctuation take 1 byte), and graphemes count written symbols. None of them holds the meaning
constant; a parallel sentence does. For example, under gpt2 Hindi is 2.90x English per
byte, 7.42x per sentence and 11.39x per grapheme (results/a3_table.csv), so the answer
depends on which denominator is used.

**Main numbers (tokens per sentence, ratio to English):**

- gpt2: hin 7.42x, kan 13.58x, tam 15.54x, tel 12.97x
- Qwen/Qwen2.5-0.5B: hin 4.42x, kan 6.92x, tam 6.11x, tel 6.99x
- xlm-roberta-base: 1.25x to 1.35x
- google/muril-base-cased: 1.06x to 1.20x

So the penalty depends strongly on the tokenizer, and it is not a fixed number like the
v0 report's "~6x for Hindi" (under gpt2 the per-sentence figure is 7.42x, and under the
other tokenizers it is 1.16x to 4.42x).

Only gpt2 and Qwen2.5-0.5B are decoder-style tokenizers like the ones used to serve
generation, and they still show a 4x to 16x penalty on Hindi, Kannada, Tamil and
Telugu. The near-1x results for xlm-roberta-base and muril-base-cased come from encoder
tokenizers that cannot be used for generation, so they show what a good Indic
vocabulary can achieve, not what we can serve today.

**Caveats:**
(1) FLORES is formal translated text, not real chat traffic.
(2) The English baseline changes with the tokenizer, so for cost use absolute tokens
per sentence from the tokenizer of the model we serve.
(3) The bootstrap intervals only cover sentence-sampling noise (about ±1-2% on the
ratios, e.g. gpt2 Hindi 7.33 to 7.51).
(4) xlm-roberta and muril are encoder tokenizers and cannot be used for generation.
(5) We have not measured FLM-4B's own tokenizer.
(6) "Per parallel sentence" assumes the translations carry equal information, but
FLORES is translated from English, so this is only approximately true.