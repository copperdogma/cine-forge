"""Character crossover, including a new independent scene a week later."""

import argparse
import fcntl
import json
from unittest.mock import patch

import cast079 as cast
import routes079 as routes

OUT = cast.ROOT / "output/evals/audio080"
MEDIA = cast.FIX / "crossover080"
CONTRACT = cast.FIX / "crossover080.json"
REPORT = cast.ROOT / "benchmarks/results/continuity080.json"
ENGINES = ["elevenlabs/eleven-v4", cast.GOOGLE, "elevenlabs/eleven-v4-turbo", cast.LITE]
VOICES = {m: (cast.DIRECT | cast.OR)[m] for m in ENGINES}
BEATS = [
    (
        "You can leave your coat on the chair. "
        "I'll make some coffee while we wait for the morning shift.",
        "An ordinary start of shift. Welcome a colleague with a casual offer.",
    ),
    (
        "Stop. Don't touch that door. "
        "I can see the handle turning, and there's nobody on the other side.",
        "Real fear breaks through. Warn your partner with urgent intensity but stay quiet.",
    ),
    (
        "I thought I'd lost you in there. Give me a second. I need to see that you're really here.",
        "Your partner has survived. Shock gives way to overwhelming relief. Let your guard down.",
    ),
    (
        "The kettle's on the desk now. I moved it away from the window after the rain got in.",
        "A week later, back to your usual everyday manner at work. No lingering fear.",
    ),
]
TAGS = [
    [
        "dry, matter-of-fact",
        "hushed, frightened, controlled",
        "quiet, shaken with relief",
        "dry, matter-of-fact",
    ],
    [
        "warmly, playful",
        "hushed, frightened, urgent",
        "breathless with relief, smiling",
        "warmly, playful",
    ],
]
PRIOR = [
    ("fish-audio/drama-3", 0),
    ("mistralai/voxtral-mini-tts-3-1", 1),
    ("bytedance-seed/seed-tts-3-0", 1),
    ("qwen/qwen-audio-3.1-tts-plus", 0),
    ("grok", 1),
    (cast.GOOGLE, 0),
    ("elevenlabs/eleven-v4", 0),
    ("microsoft/mai-voice-2.1", 1),
]


def freeze(path, value):
    data = json.dumps(value, indent=2) + "\n"
    if not path.exists():
        with path.open("x") as f:
            f.write(data)
    if path.read_text() != data:
        raise ValueError("Drift in " + path.name)


def roster():
    for idx, model in enumerate(ENGINES):
        for swap in (0, 1):
            yield f"cast{idx}-{swap}", model, VOICES[model][:: 1 - 2 * swap]


def arm(name, model, voices, live):
    def perform(_, voice, line, direction):
        if model in cast.DIRECT:
            return cast.direct(model, voice, line, direction)
        # Tags describe the role, independent of which stock voice is playing it.
        tags = [TAGS[voices.index(v)] for v in VOICES[model]]
        with patch.object(cast, "TAGS", tags):
            return routes.router(model, voice, line, direction)

    cast.run(name, voices, 0.31 if model in cast.DIRECT else 0.04, perform, live)


def generate(live):
    OUT.mkdir(parents=True, exist_ok=True)
    MEDIA.mkdir(exist_ok=True)
    freeze(CONTRACT, dict(roles=cast.ROLES, voices=VOICES, beats=BEATS, tags=TAGS, prior=PRIOR))
    with (
        (OUT / "lock").open("w") as lock,
        patch.multiple(cast, OUT=OUT, MEDIA=MEDIA, BEATS=BEATS),
        patch.object(cast.api, "OUT", OUT),
    ):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for name, model, voices in roster():
            arm(name, model, voices, live)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    generate(p.parse_args().live)
