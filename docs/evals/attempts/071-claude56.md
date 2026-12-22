# Attempt 071 — Claude 5.6

2026-12-22 UTC · Scout135 · Story 236 v4 and spec 2.5/8 · codex/claude56, base
a11022d54866c64dcdb8092e7061faf863c3ba02. [Ledger and provenance](../evidence/scout135/manifest.json).

**Keep Luna and Sol 6.1 for ordered-frame research and Gemini 3.5 Flash-Lite for ingest.**
No shipping analyzer or C2/C3/C5 advancement. One authored case per task. No production change.

| Case and subject | Structure | Blind Opus 4.6 | Combined | Seconds | USD |
|---|---:|---:|---:|---:|---:|
| vfp_active_001 Opus 5.6 medium 16384 | .6231 | .62 | .62155 | 4.236 | .028324 |
| Same Sonnet 5.6 medium 16384 | .6802 | .72 | .70010 | 6.535 | .017852 |
| Same Sol 6.1 low | .6182 | .78 | .69910 | 7.452 | .0099935 |
| Same Luna low | .7500 | .72 | .73500 | 3.790 | .000573175 |
| Open Frequency diagnostic Opus low 8192 | .6999 | .93 | .81495 | 22.015 | .06834 |
| Same diagnostic Sonnet low 8192 | .6999 | .92 | .80995 | 18.041 | .03353 |

All four fresh frame subjects passed terminal, identity, exact schema and Promptfoo
call_api replay using the same five JPEGs. All saw enlargement. The fixed background and
rectangle do not establish camera motion. Opus tagged a slow push-in (unsupported,
model-wrong) and exceeded $.02. Sonnet correctly avoided that claim but missed teal,
as did Sol and Luna. All called the tone detached. Intimacy and isolation are ambiguous,
so do not rank models on small gaps with a same-provider judge. None reached .80
rubric and combined. No low calibration trigger, other clips or independent packet.
Frame misses block expansion only. Thinking tokens reported for Opus/Sonnet 0/383.

Native ScriptBible schema rejected on both, first for unclosed objects then after
strict object normalization for integer minimum (HTTP 400). Transport failures only.
The maintained Anthropic schema transformation and full host validation yielded two
complete diagnostic answers. Promptfoo provider replay verified runtime prompt and
typed answer by substituting the evaluation adapter at call_llm. No native numeric
enforcement or production parity claim. Both preserve heading partition, Comet and
the final sign. Theme evidence caps raw .9456/.9495 despite strong source support
(e.g. lines 19, 41, 44 and 79). The judge's suggestion that wind at the catwalk
was invented is golden-wrong given lines 34–36. Treat theme deductions as ambiguous.
Even uncapped both exceed $.01. Script thinking 0/204. No fresh Flash-Lite trigger,
no second script or consumer proof. No effort sweep. Reopen on viable schema and
pricing for ingest or better source fidelity on the growth case for frames.

[Opus](https://platform.claude.com/docs/en/models/opus-5-6/overview) and
[Sonnet](https://platform.claude.com/docs/en/models/sonnet-5-6/overview) direct
Messages, standard global, exact IDs claude-opus-5-6 and claude-sonnet-5-6,
$4/20 and $2/10 per million including thinking. Authenticated discovery listed both.
Owner wrapper only. Possible 30-day retention, ZDR unverified. Serial, uncached,
no tools or fallback. Small sample precludes broader reliability conclusions.
Six valid subjects $0.158612675 plus six blind reviews $0.129295, four no-generation
400s rated zero. Total $0.287907675 of $13 with zero outstanding. Wallet closed.

Historical commands on the frozen checkout, new spend requires authorization.
Manifest records ignored authored packets, receipts, per-call reservations and source
snapshots before formatting. The closed-object branch was added after initial 400s.
The earlier frame portion used unchanged code before script dispatch was appended.

~~~bash
P="$HOME/Documents/Projects/cine-forge/.venv/bin/python"
export PYTHONPATH="$PWD/src:$PWD/benchmarks/scorers:$PWD/benchmarks/scripts"
function cineowner { "$P" scripts/with_cine_forge_provider_env.py "$P" "$@"; }
cineowner scripts/discover-models.py --check-new
S=benchmarks/scripts/scout135.py
cineowner "$S" check
for arm in op56 sn56 sol luna; do cineowner "$S" frame "$arm"; done
for mode in '' closed diag; do
  for arm in op56 sn56; do cineowner "$S" script "$arm" $mode; done
done
~~~

Offline checks passed for nine Anthropic provider tests, Ruff, receipt accounting,
methodology generation and git diff whitespace. Existing architecture and UI warnings remain.
