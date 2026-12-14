# Attempt 067 — DeepSeek V4.1 Flash 1214 on CineForge

December 14, 2026. Scout 129, item 5. [Pre-dispatch decision contract](../../stories/story-236-fable52-ordered-frame-evaluation.md#scout-129--2026-12-14--frozen-screening-contract).
Isolated branch `codex/deepseek1214`, base `f1a5b5a1752d85ce216221be1d75253876017c41`.
This screen covers the v4 headless comprehension reference (spec 7/8/9)
and ScriptBible extraction (spec 2.5/8). No C2, C3 or C5 detector decision.

## Route and protocol

The [model catalog](https://openrouter.ai/api/v1/models) lists default high
and none, low, high, max. The [dated endpoint](https://openrouter.ai/api/v1/models/deepseek/deepseek-v4.1-flash-1214/endpoints)
returned Cloudflare serving the 20261214 canonical name with structured output.
The [ZDR catalog](https://openrouter.ai/api/v1/endpoints/zdr) listed the same
endpoint without safety retention. Rechecked before recovery. Pin the short
dated request slug, only Cloudflare, require parameters, no fallback, no
collection, ZDR. The authenticated rates were $0.15 and $0.60 per million.
The $0.18382848 serial reservation covers all 1,048,576 input tokens plus
16,384 generated tokens including reasoning and a 10% allowance. Independent
caps are $8.50 for frames and $1.50 for script. No paid hosted tools.

The owner wrapper hydrated existing credentials. No copies or account changes.
Discovery showed the exact Sol, Luna, Gemini and Opus references. Attempt 064's
request capture generated the exact task and production prompt from the
maintained Python Promptfoo adapters. The restricted transport sends the same
body on each attempt, with the original five JPEGs on the growth case and the
unaltered Open Frequency screenplay on ScriptBible. The first physical call is
the strict native probe for each lane. Sol and Luna control requests are
frozen independently, with fresh controls and blind Opus 4.6 reserved only
after usable candidate transport. No Mariner or private project material.
[Manifest](../evidence/scout-129-deepseek1214/manifest.json) lists SHA-256,
sizes and protected receipt paths. Do not print or publish the raw envelopes.

## Execution record

Run from the isolated owner checkout, with existing owner dependencies.
Paid commands below document the closed run. A new selection and fresh output
identity are required before repeating a capacity stop.

```bash
P="$HOME/Documents/Projects/cine-forge/.venv/bin/python"
export PYTHONPATH="$PWD/src:$PWD/benchmarks/scorers"
function cineowner { "$P" scripts/with_cine_forge_provider_env.py "$P" "$@"; }
cineowner scripts/discover-models.py --check-new
cineowner benchmarks/scripts/scout129.py preflight
cineowner benchmarks/scripts/scout129.py frames
cineowner benchmarks/scripts/scout129.py script
cineowner benchmarks/scripts/scout129.py preflight recovery
cineowner benchmarks/scripts/scout129_recover.py frames recovery
cineowner benchmarks/scripts/scout129_recover.py script recovery
"$P" benchmarks/scripts/verify_scout129.py
```

## Decision and work log

Retain GPT-6.1 Sol and GPT-6 Luna for quality and economical headless
references. Retain Gemini 3.5 Flash-Lite for ScriptBible. No new model winner.

| Task and effort | First HTTP round trip | Recovery HTTP round trip | Inference |
|---|---:|---:|---|
| Growth, high | 429 in 0.459 s | 429 in 1.806 s | None |
| ScriptBible, low | 429 in 0.382 s | 429 in 0.411 s | None |

All four [opening](../evidence/scout-129-deepseek1214/opening/frames-transport.json)
and [recovery](../evidence/scout-129-deepseek1214/recovery/script-transport.json)
responses name Cloudflare and `upstream_provider_shared_pool`. Each has a
provider message instructing a short wait. The opening driver did not retain
HTTP headers. Both recoveries were serialized at least 75 seconds after
the preceding request and returned no Retry-After header. The
[OpenRouter guidance](https://openrouter.ai/docs/api/reference/errors-and-debugging)
supports cooldown for this capacity class. Repeated 429s across both modalities
exhausted this attempt's recovery and did not implicate either schema.
No output, model identity, generation ID, usage or ancillary charges appeared.
The [failed-request tariff](https://openrouter.ai/pricing) and owner Attempt
031 support releasing all four reservations. US$0 subject, review, control,
recovery and unresolved cost. Those HTTP timings measure rejections only.

The account and catalog were accessible. Inference access was capacity-limited,
delivery reliability 0/2 per task in this window. Strict schema enforcement,
adapter response parity, reasoning effort honored, source judgments, semantic
quality, task costs and inference timings remain unmeasured. No scoreable
answer triggered the secondary thinking arms, Gemini comparison, remaining
frame cohort or independent confirmation. No consumer, compromise or default
changed. Reopen only on demonstrated restored availability on this pinned
route for the owner, with a newly authorized strict probe per affected task.
No provider substitution or privacy relaxation.

The two exact call-time producers are archived as `*.py.txt` in the evidence
directory. The working script copies received post-run formatting and import
cleanup. The offline verifier checks the archived bytes, source hashes,
matching request bodies, 429 cause and ledger reconciliation.
