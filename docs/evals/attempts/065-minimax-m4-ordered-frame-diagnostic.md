# Attempt 065 — MiniMax M4 ordered-frame diagnostic

December 4, 2026. Conductor Scout 125 item 2, covered by Story 236. **Keep
GPT-6.1 Sol as the quality reference and GPT-6 Luna as the economical
reference.** MiniMax M4 high correctly observed both figures getting larger,
but missed teal, inferred an unsupported slow push-in and drift, and took
27.655 seconds against the 15-second gate. This run supplies no reason to
prioritize strict-route qualification for the tested task and effort.

## Scope and result

One fresh paired `vfp_active_001` case, with the maintained five ordered
authored JPEGs, neutral timing, opaque identifier, version 4 scorer and
truth, fresh processed responses, and blind Claude Opus 4.6 independent
review with the full original frames. Source review was required alongside
structure ≥.70, rubric and combined ≥.80, zero invented events, ≤15 seconds
and ≤US$0.02 subject cost.

| Arm | Structure | Opus rubric | Combined | Wall seconds | Subject US$ |
|---|---:|---:|---:|---:|---:|
| M4 high/8192, JSON-object diagnostic | .4554 | .62 | .53770 | 27.655 | .0087571 |
| GPT-6.1 Sol low/4096, strict Responses | .7143 | .75 | .73215 | 7.829 | .0099335 |
| GPT-6 Luna low/1400, strict Responses | .6585 | .62 | .63925 | 4.120 | .000561175 |

None cleared the absolute quality floor. M4's full-span enlargement and its
identification of the pale rectangle were accurate. Both figures get wider
and taller at nearly fixed horizontal centers while the pale rectangle's
bounds and background remain stable. That evidence supports apparent size
change and intact continuity. It leaves camera mechanics and drift open.
Sol explicitly described the size changes and navy-to-teal grade. Luna
described upward growth while holding positions and missed the teal grade.
Mood labels are interpretive. The size, color, mechanism and timing findings
support the stop independently of the mood labels and the judge's treatment
of camera tags. [Results](../evidence/scout-125-minimax-m4/first-case.json),
[direct source review](../evidence/scout-125-minimax-m4/source-review.json).

## Access, transport and cost

Access was confirmed for the owner with one complete billable inference.
The dated request `minimax/minimax-m4-20261203` used OpenRouter Chat
Completions pinned to Minimax, priced at US$0.80 input and US$3.10 output
per million tokens, with no fallback. OpenRouter reports the alias in the
chat envelope. Same-request authenticated generation metadata attests the
exact dated provider checkpoint, five image inputs, zero audio and a
terminal stop. Full raw receipt custody preceded parsing. The diagnostic
used JSON-object mode plus the entire 13-field schema in rendered
instructions and passed owner local validation. Provider-enforced strict
schema transport remains unavailable on the selected route. Authored
synthetic media was eligible under the approved ordinary retention policy.
[Route listing](https://openrouter.ai/minimax/minimax-m4) ·
[MiniMax API privacy policy](https://platform.minimax.io/protocol/privacy-policy).

High was requested. Returned usage includes 1,784 reasoning tokens of
2,025 billed completion tokens and 3,272 input tokens (184 cached input).
The route did not independently acknowledge the applied level. Generation
metadata reported no response-cache source. This single valid answer
supplies first-case reliability only. Lower and higher M4 settings, native
video and audio, the other five exposed cases, and independent held-out
cases are unmeasured. No second candidate arm or recovery was needed.

Six paid calls settled. Exact M4 provider charge $0.0087571. Subject cost
including fresh controls was $0.019251775. The three blind Opus reviews
added $0.060255, yielding $0.079506775 metered or usage-estimated. Adding
the conservative router credit-fee allowance of $0.000700568 accounts for
**$0.080207343 of $3.50**, with $0 unresolved. Displayed aggregates round to the nearest nano-dollar. Allowance and rated
charges are separate from any actual credit purchase or invoice. No central key
was injected or copied. Native credentials were available through the
owner wrapper. [Ledger](../evidence/scout-125-minimax-m4/ledger.json).

## Reproduction and disposition

Isolated worktree `/Users/cam/.codex/worktrees/minimax-m4-20261204/cine-forge`,
branch `codex/minimax-m4-20261204-cine-forge`, exact origin/main base
`56b4fcb9c0cb3ca80f8b07712eeff86f87ab275c`. Keep the worktree with its
uncommitted records and ignored synthetic receipts. Commands below use the
owner's Python environment and normal wrapper. The paid entrypoint is
subject to the existing attempt ledger and requires separate run authority
for a new attempt. Frozen data and all receipts can be checked offline
against the manifest.

```sh
python scripts/with_cine_forge_provider_env.py python benchmarks/scripts/run_minimax_m4_video_diagnostic.py preflight
python scripts/with_cine_forge_provider_env.py python benchmarks/scripts/run_minimax_m4_video_diagnostic.py run
python -m pytest -q tests/unit/test_video_understanding_benchmark.py tests/unit/test_video_understanding_scorer_adversarial.py tests/unit/test_llm_model_identity.py
```

All 65 focused checks passed. [Preflight and input hashes](../evidence/scout-125-minimax-m4/preflight.json),
[artifact manifest](../evidence/scout-125-minimax-m4/manifest.json).

A reachable schema-enforcing route alone would still leave the measured
quality and latency misses. Reopen only if new decision-bearing evidence
shows better source-mechanism grounding and plausible ≤15-second performance
on the full packet, with an eligible schema-enforcing route for production
parity. The incumbent research references remain the preferred choices.

Publication validation reproduced the frozen request wires and all three
structural and aggregate scores offline, verified the reservation guard,
and passed the focused Ruff and registry checks. The publication runner was
formatted and rejects Python's optimized mode so the reservation assertions
stay active. The manifest separately identifies the exact
[call-time runner](../evidence/scout-125-minimax-m4/frames-calltime-runner.py.txt).
