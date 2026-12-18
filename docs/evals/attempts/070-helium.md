# Attempt 070 — Gemini Helium

2026-12-18 · Story 236 v4 frames and spec 2.5/8 ScriptBible · codex/helium-20261218
on d81c50a67146bfab08ae74cd3778af62a506a6dc. [Manifest](../evidence/scout-131-helium/manifest.json).

**Retain Sol 6.1 and Luna as frame references and Gemini 3.5 Flash-Lite for script ingest.**
Neither Helium opening merits expansion. No deployed video analyzer or C2/C3/C5 promotion.

| One authored case per task | Structure | Blind Opus 4.6 | Combined | Seconds | USD |
|---|---:|---:|---:|---:|---:|
| vfp_active_001 Helium MEDIUM 16384 | .5601 | .62 | .59005 | 12.790 | .0247755 |
| same Sol 6.1 low | .7733 | .72 | .74665 | 7.401 | .0099135 |
| same Luna low | .6957 | .50 | .59785 | 2.931 | .000530175 |
| Open Frequency Helium MINIMAL 8192 | .6999 | .92 | .80995 | 4.325 | .0124335 |

Five original JPEGs, frozen v4 scorer. Both figures enlarge while the floor line and
pale rectangle stay fixed. Helium sees the growth but adds an unsupported push-in,
tags stillness and omits teal. Mood is ambiguous. Luna misreads vertical motion.
Sol leads on this case. No model reaches .80 combined. Helium exceeds $.02 and
fails quality, so the conditional LOW effort arm and five remaining cases did not trigger.

The ScriptBible has the correct three-act partition and carries through Comet's
return. Raw structure .9233 was capped for theme grounding. The text shows the
pair freezing but never establishes relief or that the unknown voice originates
at the shelter. The dying sign alone cannot diagnose transmitter failure. The
rubric's favorable verdict has limits. Retain frozen scores. Even lifting the cap
would leave the $.01 limit breached. No fresh incumbent call, independent
screenplay or ingest qualification triggered. No within-task effort comparison.

[Google guide](https://docs.cloud.google.com/gemini/platform/models/guides/gemini-helium)
and [pricing](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/).
Paid native Developer API GenerateContent, authored material only, possible logging.
Owner wrapper only, no injected key. Catalog and exact gemini-helium STOP confirmed
twice. Frames used responseSchema with exact 13 keys. Script used the actual
Pydantic responseJsonSchema including bounds in an evaluation adapter because
the default OpenAPI converter drops numeric limits. Valid outputs and replay
establish these cases only. No adversarial proof of enforcement. Both adapters
replayed original requests and receipts through Promptfoo call_api. Script replay
reuses its original receipt timing from the ledger. Serialized, uncached subjects.
A count-only HTTP 400 was fixed by setting JSON Content-Type before script dispatch.
Frame/script counts 6728/1409 vs billed inputs 7537/2409. Cause unproven.
Reservations covered both. Thoughts 1435/none reported, visible 361/1176.
Effort requested, no independent attestation. No paid retries. Eight successful
calls are too few for broader reliability conclusions. Usage-rated subjects
$0.047652675 and reviews $0.083080 total $0.130732675 of $11. Nothing outstanding.

Run commands in order at the frozen source. Paid wallet closed. Only last line for verification.

~~~bash
P="$HOME/Documents/Projects/cine-forge/.venv/bin/python"
export PYTHONPATH="$PWD/src:$PWD/benchmarks/scorers:$PWD/benchmarks/scripts"
function cineowner { "$P" scripts/with_cine_forge_provider_env.py "$P" "$@"; }
cineowner scripts/discover-models.py --check-new
cineowner benchmarks/scripts/helium_frames.py offline
cineowner benchmarks/scripts/helium_frames.py preflight
cineowner benchmarks/scripts/helium_frames.py first
cineowner benchmarks/scripts/helium_script.py check
cineowner benchmarks/scripts/helium_script.py GO
cineowner benchmarks/scripts/helium_script.py GO # saved receipt parity
"$P" benchmarks/scripts/verify_helium131.py freeze
"$P" benchmarks/scripts/verify_helium131.py
~~~

### Offline verification after landing

Restore the archived owner-only directories `output/evals/helium-frames-20261218`
and `output/evals/helium-script-20261218` at their original relative paths.
The final verifier restores the producing code in a temporary directory using
[the reverse diff](../evidence/scout-131-helium/restore-producing-source.json)
before checking the original hashes. Closeout formatting, the corrected scout
label and safer diagnostic logging postdate inference. The frozen results
and costs remain unchanged.
