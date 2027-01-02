# 077 · Would the director use this performance?

Stories 199 and 244 · 2027-01-01 · quality capability · [076 results](076-iteration.md)

## Why this is permanent

Attempt 076 compared an initial performance with a system selection. Three rejected pairs contained identical recordings. When offered all three versions, the director chose a previously rejected performance twice. An A/B winner can still need another take. A request for another take can also mean the current reading is quite good. Model improvement needs a reference for each decision.

Keep the full film as the eventual test. This panel measures individual dialogue performances and scene choices. It reuses all 24 recordings from 076 to connect prior decisions with independent scores. The reviewer has heard some of this material. Blind refers to hidden generation order, system decisions and repeat labels. These ratings are calibration evidence, with no claim of a new independent population. No new provider requests or runtime decisions. No standalone review ADR applies.

## Frozen protocol

1. Play one recording at a time with the line and direction. Rate acting from one to five. Separately choose Keep, Good enough, try for better, or Reject. Keep and Try both count as usable. Retain the desire for another attempt as its own signal. Do not force a numerical rating to imply a decision.
2. Randomize three rounds of the eight lines and insert four spaced repeat presentations of identical files. Do not count repeats as extra examples. Use the first scheduled presentation for the primary results and retain both responses for stability analysis. The room allows revisits, so navigation can affect the actual spacing.
3. Freeze the solo pass when comparisons start. Present each scene's three recordings under freshly shuffled letters without showing its earlier scores. Choose a favourite, Tie, or Reject all three. Do not force the favourite to be one of the previously usable takes. Reveal generation order and system picks only after the completed comparison. Preserve the blind snapshot separately from later edits.
4. Record all dispositions, star distributions and the paired responses. Treat a stable score with a switch between Keep and Try separately from moving across the rejection threshold. A switch alone proves neither mediocrity nor reviewer error. Four repeats are descriptive. Do not discard them, average away disagreement, or silently relabel a prior result.

## Measures

- **Generation** measures the number of scenes with at least one usable take out of eight. Report scenes with no usable take.
- **Recognition** compares Astra's frozen acceptability judgments with the first solo response per distinct recording. Count false accepts, false rejections and abstentions separately. An uncertain model judgment is not a match. Give false accepts priority in safety review.
- **Selection** measures how often the selected take was independently usable, including missed opportunities where another take was usable. Report agreement with the favourite only among decisive comparisons. Report ties, reject-all, previously rejected favourites and rejected sets containing a usable take separately.
- **Stability** tracks score changes, disposition changes, unchanged quality with a different appetite for another attempt, and crossings between usable and rejected. Use the original responses for primary analysis. Report corrections separately.
- **Target** is a usable selection in all eight scenes. This small single-director study cannot authorize automatic rejection or artistic signoff. No scores are recorded until the human review is complete.

## Reproduction

[Panel hashes](../../../benchmarks/fixtures/solo077.json) bind the audio and source decisions to the frozen 076 report. The custom runner verifies every file and keeps the random assignment in a private local key. Rebuilding a room preserves its order. Use a fresh home and a separate attempt for another reviewer or generator. Keep the rating files and key together privately. Exports before reveal deliberately omit the key. Never use mechanical browser responses as evaluated preferences.

```sh
export PYTHONPATH=src
.venv/bin/python benchmarks/scripts/solo_room.py check
.venv/bin/python benchmarks/scripts/solo_room.py build
.venv/bin/python benchmarks/scripts/solo_room.py serve
# After the completed blind comparison and reveal, from another shell
PYTHONPATH=src .venv/bin/python benchmarks/scripts/solo_room.py score
```

## Completed blind review · 2027-01-01

[Aggregate results](../../../benchmarks/results/solo077-blind.json) come from the director's completed comparison at private revision 149, before the room reveal. To reproduce locally, call `score` on the saved `Session` from `rating-00000149.json` with the verified panel key and rows. For each scene, look up the original, system pick and any favourite by their first solo presentation. No new inference or billing.

| Selection | Keep | Good enough, try for better | Reject |
| --- | ---: | ---: | ---: |
| First take | 4 | 1 | 3 |
| System pick | 5 | 0 | 3 |
| Director favourite | 7 | 0 | 0 |

The director rejected all three takes of the whale line. Across 24 distinct recordings there were 14 Keeps, one Try and nine Rejects. The available pool covered seven scenes, up from five with the first take alone. System selection retained five usable scenes out of eight, below the 8/8 target. Every favourite had independently earned Keep. Five of seven favourites came from the second generation, one from the first and one from the third. This small reused panel cannot establish a general generation-order effect.

- **Model-wrong against this director's brief.** Astra agreed on 18/24, accepted five rejected takes (glass 3, window 1 and 2, confidence 1, whale 1), rejected no usable takes and abstained on porch 2, the eventual favourite. Two unwanted spoken comments on the whale line were correctly filtered. All five false accepts concerned acting. Neon chose rejected takes despite eligible Keeps on window and confidence, repeating both misses from the 076 follow-up. The whale set had no usable alternative. These failures block autonomous signoff. Test whether a critic can hear the requested change within a line and flag absent cues before ranking.
- **Ambiguous preference.** Two of seven decisive choices matched the system. On porch, glass and table, the director preferred another reading while keeping the system pick. No ties. On glass and whale the director's choices differed from the restricted follow-up. Preserve each presentation. No evidence of a golden mapping error.
- **Ambiguous threshold.** Three repeat decisions held. The fourth shifted from Try at 3 to Reject at 2. Every score stayed within one point. This change affects neither the number of covered scenes nor the system selection. Preference differences and repeat variation are non-runtime-blocking for assisted audition.
