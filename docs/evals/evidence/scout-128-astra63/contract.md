# Scout 128 CineForge ordered-frame screening contract

Frozen December 11, 2026 before the first inference. Owner Story 236 and registry
task `video-understanding`. CineForge origin/main base
`85dc873c53c0bc247d46ad00b47cfb85eaf1ca4b`, branch
`codex/gpt63-astra-20261211`, isolated worktree
`/Users/cam/.codex/worktrees/gpt63-astra-20261211/cine-forge`.

Test whether GPT-6.3 Astra high improves visible frame-to-frame change detection
without overreading stillness, and whether medium preserves that quality and
reduces cost or latency. The comparison can change the headless research
reference. Shipped analysis, autonomous QA, native audio/video and independent
promotion cases are outside this screen.

## Inputs and schedule

Send the maintained frame packet prompt, neutral timing, opaque case ID and
five unmodified ordered 640×360 original JPEGs. The six cases are locally
generated, project-owned synthetic sources. Subjects receive no semantic title,
target, transcript, audio or MP4. The frozen v4 targets and original pixels are
the only review sources.

1. Start Astra high on the growth case `vfp_active_001`, then medium on that
   same case. Obtain fresh matched Sol 6.1 and Luna controls. Review each
   complete answer against all five original frames and fixed rubric.
2. Continue informative arms on `vfp_active_003`, where five byte-identical
   JPEGs establish stillness. Use fresh matched controls. Stop a candidate arm
   for any definite material unsupported source claim, a resolved hard
   contract miss, or a decisive score miss (structure below .65 or either
   rubric or combined below .70). Keep the independent arm and useful matched
   controls in play. A missing answer caused by a provider/transport failure
   is an operational result.
3. One xhigh call on growth only if high has valid evidence and lacks a
   specific, source-corroborated motion detail with no material unsupported
   source claim. The near-pass floor is structure .65, rubric .75 and
   combined .75. Require at least 20% high-arm headroom against both operating
   targets and reserve the xhigh send and blind review. xhigh has no expansion
   case or paid repeat.
4. Freeze at most one of high or medium before opening cases 002, 004, 005 and
   006. Both anchors must pass the quality floors with grounded interpretation.
   Require a meaningful source-based advantage over the matched controls,
   with at least one combined advantage of .03 or more over Sol, and preserve
   negative-control accuracy. If both settings qualify, prefer medium if
   neither anchor loses a material source observation and its total paired
   observed cost or latency improves at least 20% without worsening the other
   by more than 10%; otherwise prefer the better source-grounded paired
   quality, then higher combined mean. Fresh Sol and Luna sample all cases the
   survivor attempts. The four reserve cases were excluded from setting
   selection in this run and remain previously exposed historical fixtures.
   Stop that arm for a definitive material source error or decisive gate miss.

Quality requires exact strict 13-key shape and passing structural hard
constraints, structure at least .70, blind rubric at least .80, combined
arithmetic mean at least .80, and no material unsupported source claim. Report
15 seconds and US$0.02 as independent per-subject operational targets. A scored
advantage and an economics miss can coexist. Independent source review resolves
concrete disagreement against original JPEGs. Preserve ambiguous mood, palette
and permissible object/camera wording and any documented judge defects.

## Routes, cost and custody

Use native OpenAI foreground Standard Responses with `store:false`, no tools,
strict JSON schema and explicitly requested high, medium or conditional xhigh
for exact `gpt-6.3-astra` at 16,384 total output tokens including reasoning.
Fresh direct Standard exact `gpt-6.1-sol` uses low/4,096 and exact
`gpt-6-luna` uses low/1,400. The first native call per arm is also its scored
contract probe on completion; replay its saved complete envelope through the
maintained adapter for byte-equivalent wire and parser checks without duplicate
inference.

The maintained native `claude-opus-4-6` judge uses the existing fixed,
anonymous full-source rubric, strict review schema, global default and
8,192 output limit. It receives only the five original JPEGs, frozen source
rubric and one answer without subject configuration metadata. One lock covers
each run. Every inference is a new standalone request at concurrency one.
The owner wrapper supplies existing credentials. Raw synthetic receipts are
stored under the worktree's ignored permission-restricted output directory.
Neither provider's default API retention is treated as zero.

US$16 inclusive cap. Reserve for at most nine Astra subjects (four anchor
cells, four expansion cells and one conditional xhigh) plus one operational
recovery, twelve controls plus one recovery and 21 blind reviews plus one
recovery. Count complete input, include 128 tokens of headroom, and enforce
20,000 input and model-specific total output limits. Reserve cache writes at
their worst known rate (per million Astra 10/40, Sol 2.50/10, Luna .125/.50,
and Opus 5/25 input/output with no cache directives). Worst reservations
US$8.55360 candidate, US$0.65592 controls and US$6.70560 reviews, totaling
US$15.91512. Persist atomic ledger before dispatch for each physical call;
unknown charges retain their full reservation. Settle against validated native
usage, explicitly labeling token-rated charges as estimates. Permit at most
one evidence-driven operational recovery per pool within these limits. A valid
quality miss triggers no repeat. Preserve complete envelopes before parsing.

Official documentation checked December 11, 2026.
[GPT-6.3 Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra),
[GPT-6.1 Sol](https://developers.openai.com/api/docs/models/gpt-6.1-sol),
[GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna),
[OpenAI token counting](https://developers.openai.com/api/docs/guides/token-counting),
[OpenAI API data controls](https://developers.openai.com/api/docs/guides/your-data),
[Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing),
[Anthropic token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting),
[Anthropic API retention](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data),
and [Anthropic commercial training policy](https://privacy.claude.com/en/articles/7996885-is-my-data-used-for-model-training).
