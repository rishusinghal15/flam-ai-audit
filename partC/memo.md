# Part C: Casual Replies in Six Indian Languages

**Recommendation:** start with (c) prompt engineering. Fall back to (a) SFT only if the
decision rule below says so. Do not build (b).

## Assumptions (all assumed, to be calibrated on day 1)
- A1. One pairwise judgement (including the same-meaning mark) takes the reviewer about
  1.5 min (40/hour). Of 30 h in 3 weeks, about 25 h are usable before launch review.
- A2. "Casual" = blind pairwise preference, casual reply vs current reply, same prompts.
  The reviewer also marks each pair "same meaning/facts: yes/no".
- A3. No external API, so synthetic data comes from our own model; its quality limits (a).
- A4. Only Hindi and Kannada can be human-reviewed. Bengali and Marathi were not in
  Part A, so their token cost is unmeasured.
- A5. SFT pair about 600 tokens (300 output; up to 5x for Indic); LoRA about 3,000 tok/s;
  generation about 1,000 tok/s.
- A6. 100 real prompts per language (Hindi, Kannada) can be sampled from existing logs.
  If not, sourcing them is the first blocker.

## Arithmetic
- Reviewer: 25 h x 40 = 1,000 judgements usable.
- Day-1 pilot: 30 pairs x 2 languages = 60 judgements = 1.5 h.
- Decision round: up to 2 prompt variants x 100 pairs x 2 languages = 400, plus 10
  repeated pairs per language per variant (40 extra) = 440 judgements = 11 h. With the
  pilot, 12.5 h, leaving 12.5 h (500 judgements) for iteration or fallback.
- Precision: n=100 at 65% gives +/-9.35 points (1.96 x sqrt(0.65 x 0.35 / 100)),
  lower bound 55.65%. n=30 at 60% gives +/-17.5, so the pilot only checks the setup.
- (c) cost: 3 few-shot examples add about 1,000 tokens per request (assumed), about
  115 MB of KV cache per sequence at Part B's 114,688 B/token, so keep the prompt short
  or use prefix caching.
- (a) cost: generating 10,000 pairs (about 3M output tokens) is about 50 min; training
  10,000 x 600 x 3 epochs = 18M tokens is about 1.7 h (8.3 h at 5x). GPU is not the
  bottleneck; review is: 500 spare judgements cover 5% of 10,000 pairs, none for four
  languages. Data would be the best prompt's outputs plus reviewer-written Hindi/Kannada
  seeds. If (c) fails badly, (a) will be weak too: it is a hedge, not a guarantee.
- (b): needs the same data as (a), plus a second generation pass on every reply.

## Success metric (Hindi and Kannada)
Best variant at 65% or higher casual preference per language on 100 blind pairs (lower
95% bound above 50%) AND at least 95% of its replies marked "same meaning". (An accuracy
rule of "within 2 points" cannot be measured here: about +/-6 points at n=200.)
Other four languages: no tone claim. Launch behind a flag with automatic checks (script
purity, language ID, length ratio vs current reply); turn the flag off for a language if
more than 5% of 200 sampled outputs fail. These checks catch breakage, not tone.

## Decision rule and kill criterion (end of day 5)
- 65% or higher in both languages and meaning kept: ship (c).
- 55-64% in either: one more variant round (days 6-7, at most 5.5 h); if still below
  65%, start (a).
- Below 55% in either, or meaning kept below 95%: kill (c), start (a) on day 6.
Idle GPU on days 2-5 is used to pre-generate candidate pairs with the best prompt so far.
Picking the best of 2 variants on the same 100 pairs makes the winner's score slightly
optimistic; accepted for this timeline.

## Day-1 experiment
Collect 100 real prompts each in Hindi and Kannada. Generate replies with the current
prompt and one casual prompt (short instruction + 3 few-shot examples). Blind and shuffle;
the reviewer judges 30 pairs per language (60 total, 1.5 h). Read it as a setup check:
can the reviewer see a difference, are replies sensible, how consistent is the reviewer.