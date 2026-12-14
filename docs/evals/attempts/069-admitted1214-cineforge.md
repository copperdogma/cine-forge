# Attempt 069 — DeepSeek V4.1 Flash 1214 with DeepSeek upstream

December 14, 2026. [Story 236](../../stories/story-236-fable52-ordered-frame-evaluation.md)
and spec 2.5/8 ScriptBible. Base f1a5b5a1752d85ce216221be1d75253876017c41,
codex/deepseek1214. This new authorized $10 wallet follows the distinct
[Cloudflare capacity](067-deepseek1214-cineforge.md) and
[account policy](068-upstream1214-cineforge.md) stops.

**Retain Sol for quality and Luna for economical ordered frames. Retain Gemini
3.5 Flash-Lite for ScriptBible.** The script evaluation shows a source-quality
lead worth investigating if scene partition errors are costly. No production
switch, expanded dataset, C2/C3/C5 promotion or other runtime work.

| Frozen opening task | Subject | Structure | Blind Opus 4.6 | Combined | Seconds | USD |
|---|---|---:|---:|---:|---:|---:|
| vfp_active_001 | DeepSeek high | .4903 | .62 | .55515 | 5.956 | .0011484 |
| same | Sol 6.1 low | .7422 | .78 | .76110 | 8.563 | .0099635 |
| same | Luna low | .6725 | .62 | .64625 | 3.323 | .000559175 |
| Open Frequency | DeepSeek low | .6999 | .92 | .80995 | 19.031 | .0029544 |
| same | Gemini 3.5 Flash-Lite minimal | .6999 | .82 | .75995 | 4.032 | .0028401 |

## Owner adjudication

[Frames](../evidence/scout-129-admitted1214/opening/frames-first-case.json)
were the five original JPEGs. Both figures grow taller and wider while
the floor line and pale rectangle stay fixed. DeepSeek notes enlargement
yet tags stillness and a slow camera push that the source cannot establish.
It misses teal. Luna also misses teal. Sol captures growth, prop and teal.
Mood is ambiguous. All three miss the .80 combined gate. DeepSeek high meets
15 seconds and $.02 but fails on quality, so low for slow successes and
the remaining frame panel did not trigger. Headless visual research only.

[DeepSeek script](../evidence/scout-129-admitted1214/opening/script-first-case.json)
has raw .9002 before hard gates. The frozen scorer flags two false positives.
The screenplay says static resolves into a voice, then labels the unknown
radio speaker. The paraphrased theme citation captures this. A figurative
“flood of practical needs” describes workload, not a new disaster. The
script's three acts partition the four headings correctly. Caveats include
calling a cassette cue a record, implying a hand-built antenna and referring
to maps where Aria pins one. These details temper the judge's favorable view.
There is no verified structural defect warranting a high arm.

[Gemini](../evidence/scout-129-admitted1214/opening/script-gemini-case.json)
has raw .8017. Acts two and three both include the only morning scene.
That hard partition failure holds after reviewing lexical misses. Overnight
work and Maya's arrival with Comet are supported. Broadcasting flyers is
ambiguous. The crew agrees to announce his name. The tower distress call
does not carry the specific plea in the scored narrative. Gemini's claims
of permanence go beyond the morning return to work.

[Separate source adjudication](../evidence/scout-129-admitted1214/opening/source-review.json)
records both frozen outcomes. Correcting only DeepSeek's two false lexical
flags would add about .0531 to its raw structure (.05 for the exclusion
plus .05/16 for the citation), giving approximately .9533 and .93665 combined.
This is a sensitivity estimate, never substituted for canonical evidence.
No general paraphrase or metaphor rule was established by these examples.
Changing the scorer to admit these strings could hide true invention.
No prompts, goldens, scoring functions or reviewer configurations changed.
The source-supported opening triggered a fresh Gemini control. The candidate
costs 4% more and takes 4.72 times as long. Investigate a source-reviewed
grounding rubric on independent cases before any renewed qualification.
An independent eligible screenplay and real ingest parity remain necessary.

## Transport and accounting

Both routed generations returned terminal stop, native strict schema acceptance,
valid local outputs, one DeepSeek response each, canonical
`deepseek/deepseek-v4.1-flash-20261214` and exact short dated requested ID.
Authenticated generation data confirms five frame inputs and no answer replay.
Frames initially lacked a generation GET record. A later metadata fetch
reconciled the original answer without another inference. Frame usage was
2872 input, 1196 output including 806 reasoning. Script usage was 2268,
4357 and 1990. Levels were requested, not independently attested. No
within-task level comparison. Full production schema acceptance does not
prove adversarial enforcement of every numeric bound. One valid response
per arm supports only bounded reliability claims.

Use [endpoint metadata](https://openrouter.ai/api/v1/models/deepseek/deepseek-v4.1-flash-1214/endpoints)
with only DeepSeek, no fallback and strict parameters. $0.30/$1.20 peak per
million plus overhead reserved. Actual $0.15/$0.60. Authored synthetic data
only, possible retention and training approved during the coordinator's
temporary window. Preflight before that window still shows the account
restriction. Provider receipts establish the subsequent successful route.
Existing owner credentials via wrapper. No owner worker account changes.

All five subjects cost $0.017465575. Five fixed blind Opus reviews cost
$0.116425. Total $0.133890575 of $10, $0 outstanding. Native controls and
judges are usage-rated estimates. No subject retries. The inherited
`script-glm-opus` filename and wallet label are from Attempt 064. The
offline verifier binds its original anonymous output to the exact 9,642
characters from DeepSeek and the separate 3,925-character Gemini answer
to its own request. The Gemini first-case record inherits an adapter replay
flag from that helper. Gemini ran live through the production adapter,
with its returned output verified offline. No GLM call was made.

## Reproduction

[Manifest](../evidence/scout-129-admitted1214/manifest.json) includes scripts,
protected owner-only raw receipts and source hashes. The commands below
record a closed serial run. Do not reopen its wallet. Only the final command
is needed for offline verification. Generation metadata was retrieved by
authenticated GET /api/v1/generation using each original response ID and
saved under the ignored output as frames-late-get.json and script-late-get.json.

```bash
P="$HOME/Documents/Projects/cine-forge/.venv/bin/python"
export PYTHONPATH="$PWD/src:$PWD/benchmarks/scorers"
function cineowner { "$P" scripts/with_cine_forge_provider_env.py "$P" "$@"; }
cineowner benchmarks/scripts/admitted1214.py preflight
cineowner benchmarks/scripts/admitted1214.py frames opening GO
cineowner benchmarks/scripts/admitted1214.py script opening GO
cineowner benchmarks/scripts/reconcile_admitted1214.py frames
cineowner benchmarks/scripts/reconcile_admitted1214.py script
cineowner benchmarks/scripts/review_admitted1214.py script
cineowner benchmarks/scripts/review_admitted1214.py frames
cineowner benchmarks/scripts/control_admitted1214.py
"$P" benchmarks/scripts/verify_admitted1214.py
```
