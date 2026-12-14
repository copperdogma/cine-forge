# Attempt 068 — DeepSeek upstream via OpenRouter

2026-12-14. [Story 236 plan](../../stories/story-236-fable52-ordered-frame-evaluation.md#scout-129-follow-through--attempt-068--deepseek-upstream).
Retain Sol 6.1 and Luna as headless ordered-frame references (spec 7/8/9) and
Gemini 3.5 Flash-Lite as ScriptBible default (spec 2.5/8). The owner account
blocks this upstream provider. No semantic decision, replacement or C2/C3/C5
promotion. [Attempt 067](067-deepseek1214-cineforge.md) separately records
the Cloudflare capacity stop. Neither attempt produced a candidate answer.

Cam authorized a fresh $10 ceiling covering both strict requests, comparisons,
reviews, recovery and any triggered calibration. Controls and qualification
follow 067's frozen quality and cost gates. Use the same synthetic fixtures and
task contracts. The only authorized change is the provider route. Per-request
collection allowed possible retention or training. ZDR was false, fallback
disabled, parameters required, only DeepSeek eligible. Public [endpoint
metadata](https://openrouter.ai/api/v1/models/deepseek/deepseek-v4.1-flash-1214/endpoints)
lists the exact DeepSeek endpoint and peak $0.30/$1.20 per million. The owner
[authenticated listing](../evidence/scout-129-upstream1214/opening/route.json)
included only Cloudflare. The command's inherited preflight stdout labels the
prior provider. The final [matrix](../evidence/scout-129-upstream1214/opening/matrix.json)
and verified request bytes each pin DeepSeek. The existing CineForge wrapper
resolved the owner key. No account change, credential copy or alternate key.

| Frozen opening | Requested effort | HTTP outcome | Reserved then released |
|---|---|---|---:|
| [vfp_active_001](../evidence/scout-129-upstream1214/opening/frames-transport.json) | high/16384 | 404 in 0.156 s | $0.36765696 |
| [Open Frequency](../evidence/scout-129-upstream1214/opening/script-transport.json) | low/16384 | 404 in 0.285 s | $0.36765696 |

Both authoritative error receipts say one of one endpoints was removed during
`Filter by Guardrails` for `paid-model-training-violation-by-account`.
[OpenRouter provider routing](https://openrouter.ai/docs/guides/routing/provider-selection)
documents account-level restrictions. The next action requires actual owner
route eligibility. Neither waiting nor relaxing the schema addresses the
failure, so no operational retry, schema diagnostic or thinking comparison ran.
No generation, ID, usage, control, judge, ancillary tool or unresolved charge.
Settled US$0. Neither network rejection time is an inference latency. Reliability
was 0/1 delivered per surface. Model reliability, effort honored, strict
schema handling, capability, inference costs and downstream parity remain
unmeasured. Reopen only with an eligible authorized owner route and fresh
bounded permission. Keep account policy intact.

[Manifest](../evidence/scout-129-upstream1214/manifest.json) preserves code,
request and response hashes and protected paths under the retained owner
worktree, branch codex/deepseek1214 at f1a5b5a1752d85ce216221be1d75253876017c41.
Run the final verifier offline. Prior paid commands below are historical only.

```bash
P="$HOME/Documents/Projects/cine-forge/.venv/bin/python"
export PYTHONPATH="$PWD/src:$PWD/benchmarks/scorers"
function upstream { "$P" scripts/with_cine_forge_provider_env.py "$P" benchmarks/scripts/upstream1214.py "$@"; }
upstream preflight
upstream frames
upstream script
"$P" benchmarks/scripts/verify_upstream1214.py
```
