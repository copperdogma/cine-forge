# Story 199 · Local speech tools and prior trials

2027-01-01 · Read-only inventory for casting and the Story 244 radio play

**Recommendation.** Borrow the existing rehearsal workflow. Save independent performances, audition alternatives against an unchanged partner and rebuild the mix from approved takes. Treat local synthesis as an optional future source alongside imported performances. The existing local adapter scripts use project-specific reference voices. An installed model or an accessible recording does not establish permission to use a voice in another production.

## What is installed

The mounted `VoxCPM-local` project contains its own Python environments, model files and TwoSkulls rehearsal tools. The firmware checkout is separate. The following are project-relative evidence pointers, with no audio, speaker names or machine paths included.

- `NOTES.md`, `inference.lock`, `run` and `clone.py` describe offline ARM Python 3.13, voxcpm 2.0.3, PyTorch 2.8.0 and MPS. Installed package metadata matches those package versions. The [VoxCPM2 checkpoint](https://huggingface.co/openbmb/VoxCPM2/tree/7936080b41163874f38610f46f438e2c0757f9fd) is pinned according to the install notes. The installed inference code accepts a reference recording or a prompt recording paired with text. The local wrapper uses the latter. The recorded torch.jit incompatibility makes a blind package upgrade risky.
- `duo/perform.py` loads a shared base, changes the adapter and reference per turn, saves a seeded raw take and derives separate playback audio and timing cues. `duo/README.md` describes comparing three deliveries against a held-out reference. The assembly script is tied to two voices and sequential turns, rounds gaps to 10 ms and cannot overlap speakers. It is not a general speech service.
- `duo/speed/load.py`, `stream.py`, `livebench.py` and `README.md` describe an experimental MLX path. MLX 0.33.0 and MLX Audio 0.6.13 are installed. It merges the existing adapter into the base before quantizing language layers, then decodes small chunks. Boundary artifacts are possible. The local [Pocket TTS](https://github.com/kyutai-labs/pocket-tts) experiment uses a [separate MLX checkpoint](https://huggingface.co/mlx-community/pocket-tts/tree/cbf71d5f6657bbc3f4bc02f85ee408261225bec7) with reference prompts and no VoxCPM adapters. Local checkpoint and tokenizer files are present.

## Timing evidence and limits

I recalculated medians from the archived JSON chunk-arrival traces in `duo/speed/`. For each file, use `arr[0][0]` for first arrival and `arr[-1][0]` for completion, then take the median within each filename group. The quoted sample rates come from the trace `rate` field. These are short, warm turns on one M4 Pro. They exclude model loading, playback, the assistant's response time and any downstream editing. First chunk does not mean audible speech.

| Trace prefix | Warm turns | Rate | Median first chunk | Median completion |
| --- | ---: | ---: | ---: | ---: |
| `live-4_test-` · VoxCPM2, compiled MLX, four steps | 13 | 48 kHz | 0.380 s | 2.684 s |
| `pocket-test-` · reference only | 13 | 24 kHz | 0.233 s | 0.391 s |
| `trim-test-` · leading output silence trimmed | 13 | 24 kHz | 0.154 s | 0.237 s |
| `trim-repeat-` · repeat | 13 | 24 kHz | 0.150 s | 0.239 s |

The earlier offline ten-step adapter run reported a median 30.1 seconds per line including adapter loading. Its notes report all 13 lines transcribed as intended after punctuation and spelling normalization. The speed trial notes flag possible word substitutions at four MLX steps, unrelated speech at two steps and a missed word or phrase on one of 13 trimmed Pocket turns. The trimmed trial changed how emitted audio was collected. Its shorter logged completion does not establish a faster model. These quality checks came from the prior operator's notes. They do not measure subtext, casting quality, reliable pronunciation across a screenplay or speed at equal fidelity. No local model was loaded, no recordings were read or transmitted, no weights were verified and no new speech evaluation was run for this inventory.

## Apply to CineForge

1. Keep role assignment, individual delivery and cue placement independent. Swapping one actor should retain the other actor's exact take. Preserve original audio even when producing a trimmed derivative.
2. Reuse by stable line identity, full spoken text, direction, provider and model revision, voice or authorized reference version, seed where supported, and synthesis settings. The local script's simpler key omits direction and model changes. Keep pauses and relative placement out of the synthesis key so a timing adjustment can reuse the existing audio.
3. Verify visible timing against decoded audio. Use the existing scene timeline and audio track for playback, with independent offsets for overlaps. Support explicit breaths and pauses. Do not automatically trim deliberate quiet delivery.
4. Before enabling a local adapter, run a separately authorized A/B using rights-cleared voices, repeated lines across scenes and a directed retake. Listen blind for exact wording, identity drift, interruptions and restrained emotion. Keep source permissions attached to each take. Do not benchmark by reusing the existing personal reference library.
