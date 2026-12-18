# AI Usage

Tools used: (1) the Antigravity IDE agent, which wrote and ran the scripts in this repo;
(2) Claude in chat, which I used to understand the assignment, plan the work, write the
prompts I gave Antigravity, review Antigravity's outputs, and draft some of the written
memos (listed below).

## Where AI helped

- **Planning and setup:** Claude explained the assignment and grading rules and gave me a
  prompt sequence and time plan. Antigravity read the PDF and starter kit, scaffolded
  `partA/`, `partB/`, `partC/`, `results/`, and logged to `NOTEBOOK.md`.
- **Hypotheses and prompts:** the A2 hypotheses and the prompts I gave Antigravity were
  drafted by Claude from my uploaded files; I ran and checked them step by step.
- **A1 (corpus):** Antigravity wrote `partA/build_corpus.py`, which downloads FLORES-200
  devtest from the Meta archive (hash recorded), checks alignment, NFC status and scripts.
- **A2 (audit):** Antigravity wrote one isolated script per hypothesis (H1-H10) in
  `partA/audit/` and `partA/fertility_v1.py` (fixes behind flags). Claude helped me choose
  the hypotheses from reading `fertility.py` and the report, and reviewed each findings
  table against the printed numbers.
- **A3 (analysis):** Antigravity wrote `partA/corrected_analysis.py` (4 tokenizers,
  4 denominators, bootstrap CIs, reproducibility check). Claude suggested adding Qwen2.5 as
  a decoder tokenizer.
- **Part B:** Claude gave me the KV-cache arithmetic worked out step by step. Antigravity
  wrote `partB/capacity.py` and `answers.md` and checked it against the log.
- **Written memos:** Claude drafted `partA/A3_conclusion.md`, `partA/A4_memo.md` and
  `partC/memo.md`, and drafted the text of this file. I applied the A4 edits myself in the
  editor (replaced the threshold placeholder with an alert threshold and its reason,
  changed median to mean/p95, reworded the FLM-4B step) and pasted in the A3 and Part C
  text. Antigravity reviewed the Part C memo and found gaps, which Claude then fixed. I did
  not write the Part C memo from scratch.
- **NOTEBOOK.md:** the entries were written by Antigravity after each task I directed. The
  dead ends in it (Hugging Face gating, the sandbox network block, the Kannada typo, the
  NFC surprise, the goodput disagreement) really happened during this work. I did not write
  the entries myself.

## Where AI misled me or made mistakes

- **Typo in A1:** Antigravity hand-typed the Kannada example for line 633 in `CORPUS.md`
  and put Devanagari characters inside a Kannada word. Fixed by generating `CORPUS.md` from
  the corpus files, adding a per-sentence Unicode-script check, and a negative control that
  confirms the check flags the old broken string.
- **Unverified explanations (removed):** Antigravity explained digit-sequence mismatches as
  "word-order differences and spelled-out numbers" without testing it, and gave a mechanism
  for the lowercasing effect on Hindi that it had not shown. I asked for evidence; the digit
  explanation was removed, and the Hindi effect is now backed by printed example lines.
- **Overclaiming in the A2 tables:** H2 (macro vs micro averaging) was first called a "bug"
  that "systematically" inflates fertility; it is a small methodological weakness (about
  0.5-1.2% in this corpus). The H3 proof sentence said gpt2 tokens per grapheme were
  understated, when the actual finding is that the cross-language ratio is understated
  (7.14x per code point vs 10.93x per grapheme for Hindi). The report's "Hindi costs ~6x"
  claim was first labelled "Refuted"; the correct reading is that the number is wrong for
  gpt2 (7.42x per sentence) and is not general (1.16x-4.42x for the other tokenizers). All
  three were corrected.
- **Part B:** the two goodput derivations for the batch-24 long-prompt row first disagreed
  (200.92 vs 247.78 tok/s) with no explanation; the difference is median vs slowest-request
  timing, now documented. A serving metric named in B4 ("recomputed prefill tokens") could
  not be verified, so B4 now uses the vLLM preemption counter conditionally and says the
  exact names are unverified. The log also has an inconsistency (`e2e_ms_p95` above
  `wall_clock_s` in 12 rows) that I could not explain and list as such.
- **Part C draft:** the first draft had no rule for results between 55% and 64%, did not
  budget the repeated reliability pairs, used an accuracy threshold (2 points) that cannot
  be measured at the sample sizes available, and left out the synthetic-data generation
  cost. These came out of the review and were fixed.
- **Search-based claims:** Antigravity's claims from web search (for example that some
  tokenizers were un-gated, and their file sizes) were not used until confirmed by an actual
  download.

## What I verified myself

- Ran `h1_split_whitespace.py`, `fertility_v1.py` (default and with all four flags) and
  `partB/capacity.py` in my own terminal. Claude and the final audit compared the output
  with `results/` (the audit byte for byte).
- Saw in my own run that `fertility_v1.py` with no flags gives 6.11x for Hindi (v0
  behaviour) and with all four flags gives 7.42x per sentence, which matches the A3 table.
- Ran the read-only final repo audit, had the path, notebook and README issues fixed, and
  confirmed afterwards that the scripts still matched `results/`.

## Parts I can defend and parts I am less sure about

- **Can defend:** why tokens per parallel sentence is the right denominator for cost (the
  same Hindi data gives 2.90x per byte, 7.42x per sentence and 11.39x per grapheme under
  gpt2); the double-space bug in `split(" ")` (H1); why the sample corpora are not parallel
  (H8); why `random.seed` is harmless (H7); the report's "~6x for Hindi" and why it is not
  general (it depends on the tokenizer).
- **Less sure:** the Part B arithmetic and the preemption mechanism (I am still working
  through the KV-cache calculation); the Part C numbers (3,000 tok/s, 1.5 min per judgement
  and 25 usable reviewer hours are assumptions, and I did not write the memo myself); the
  bootstrap confidence-interval details; why the `e2e_ms_p95` column exceeds `wall_clock_s`
  in 12 rows of the log (unexplained).