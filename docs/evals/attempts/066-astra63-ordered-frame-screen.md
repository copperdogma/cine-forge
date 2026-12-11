# Attempt 066 — GPT-6.3 Astra ordered-frame screen

December 11, 2026. Scout 128 item 5, [Story 236](../../stories/story-236-fable52-ordered-frame-evaluation.md).
**Retain GPT-6.1 Sol as CineForge's headless ordered-frame quality reference
and GPT-6 Luna as the economical reference.** Medium improved Astra's
growth answer and took less time than high. Both Astra settings scored below
both fresh controls and exceeded the subject cost target.

| Subject on the same authored growth case | Structure | Blind rubric | Combined | Wall seconds | Subject US$ | Reasoning tokens |
|---|---:|---:|---:|---:|---:|---:|
| Astra 6.3 high / 16,384 | .5190 | .62 | .56950 | 7.326 | .042914 | 35 |
| Astra 6.3 medium / 16,384 | .6213 | .72 | .67065 | 5.088 | .040274 | 0 |
| Sol 6.1 low / 4,096 | .6957 | .78 | .73785 | 7.134 | .0099185 | 0 |
| Luna 6 low / 1,400 | .7500 | .72 | .73500 | 4.265 | .000535425 | 141 |

One fresh answer per arm. All four observed both figures enlarging in fixed
left-right positions. High added a slow push-in and drift, which the fixed
background and rectangle leave unsupported. Medium reported the increasing
height and width, fixed prop and background, and was the only answer to tag
teal. Sol captures the persistent prop and growth while omitting teal. Luna
describes growth and omits the prop. The blind judge's Luna rationale
incorrectly credits prop recognition and applies fixed-framing tags
asymmetrically across arms. The original scores are preserved. Mood and
warm-foreground language are interpretive. These limits temper fine ranking.
The original pixels independently corroborate the growth and camera findings.
[Source review](../evidence/scout-128-astra63/source-review.json) ·
[Answers and scores](../evidence/scout-128-astra63/growth-results.json).

Both Astra outputs pass exact shape and structural hard constraints, but miss
the .70 structure and .80 rubric/combined thresholds decisively on the first
case. Each meets 15 seconds and exceeds US$0.02. Medium costs 4.06× Sol and
75.22× Luna on this sample. All Astra input came through ordinary input and
30-minute cache writes, with zero cache reads. Uncached standard input alone
would cost about US$0.0232 for the 2,900 actual input tokens. The one approved
xhigh slot required a quality near-pass, specific motion omission and economic
headroom from high. High saw the central motion and failed that trigger.
The byte-identical stillness control and the four expansion cases were frozen
and unmeasured after both Astra arms stopped. Low, xhigh, max, persistent,
native audio/video, independent promotion cases and product integration were
unmeasured. Zero reported medium reasoning tokens coexists with its echoed
medium setting.

## Transport, custody and spend

Authenticated model entries and one complete valid response per arm confirm
exact access and initial reliability. All four native OpenAI requests used
foreground Standard Responses, `store:false`, exact served model and effort,
strict 13-key schema with five original high-detail ordered JPEGs, independent
turns and no answer cache. The saved terminal envelopes replayed through
the maintained adapter against the exact dispatched request. Direct fixed
Claude Opus 4.6 reviewed each complete answer blind to arm with all five
original JPEGs and the same rubric. Raw receipts were captured before validation.
Only owner-authored synthetic media was submitted. Existing owner credentials
resolved through the wrapper with no injection. Standard API retention may apply.

Eight inferences settled at usage-estimated **US$0.170726925 of US$16**.
Astra US$0.083188, controls US$0.010453925 and blind grading US$0.077085,
with zero retries or unresolved exposure. Reserved worst-case preflight
US$15.91512. [Contract](../evidence/scout-128-astra63/contract.md) ·
[Preflight](../evidence/scout-128-astra63/preflight.json) ·
[Ledger](../evidence/scout-128-astra63/ledger.json) ·
[Provenance and protected receipt manifest](../evidence/scout-128-astra63/manifest.json).

## Reproduction and disposition

Retain the isolated uncommitted worktree
`/Users/cam/.codex/worktrees/gpt63-astra-20261211/cine-forge`, branch
`codex/gpt63-astra-20261211`, exact remote main base
`85dc873c53c0bc247d46ad00b47cfb85eaf1ca4b`. The producing adapter and
runner changes are evaluation-only. The protected, ignored owner
output directory retains full native envelopes, including opaque provider
contents. The tracked manifest records byte counts and SHA-256s.

In the retained owner worktree, use the CineForge Python environment with
`benchmarks/scripts/run_astra63_video_comparison.py verify` to verify all frozen
files and rendered requests offline. A clean checkout can verify the tracked
producing inputs and published evidence using their relative paths, sizes and
hashes in the manifest. The protected entries resolve under `output/evals/`
in the retained worktree.

The producing run used the CineForge provider wrapper to run `preflight`,
which rendered and counted packets before inference, then `subject` and `judge`,
`--case vfp_active_001`, and `--arm high`, `medium`, `sol`, `luna`
serially, with the Scout 128 paid gate released by the coordinator.
The ledger blocks paid duplicates. Offline replay reproduced all four
subject outputs, structural scores, request bodies, blind reviews and eight
ledger settlements. The v4 source overlay matched 13 expected files, 74 focused
tests passed, and 146 manifest rows verified. Closure added 26 tests for
other ordered-frame transports and the shared final-render benchmark adapter.
The registry, truth-audit, and generated methodology checks passed. The screen
did not deploy anything or activate a runtime default.
