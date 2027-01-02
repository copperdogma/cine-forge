"""Fresh synthetic dialogue for 075. One shared serial budget with both listeners."""

import base64
import fcntl
import json
from pathlib import Path
from unittest.mock import patch

import audio_listener as api
import voice_trial as trial

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/evals/audio075"
CACHE = Path("/tmp/cf075")
PANEL = ROOT / "benchmarks/fixtures/listening075.json"
RESULT = ROOT / "benchmarks/results/listening075.json"
NEUTRAL = "Neutral, casual conversation, ordinary pace and volume."
LINES = [
    ("I thought you said the door was locked.", "fear", "gemini-3.8-flash-tts"),
    ("You remembered my birthday after all.", "delight", "gpt-audio-1.5"),
    ("I can take the late shift again.", "resentment", "gpt-audio-1.5"),
    ("They found your bag at the station.", "relief", "gemini-3.8-flash-tts"),
]


def directions(feeling):
    return [
        NEUTRAL,
        f"Stay conversational. Let just a trace of {feeling} slip through, then cover it.",
        f"Let the {feeling} come through unmistakably. Strongly emphasize it, without shouting.",
    ]


def verify_generated(record, wav):
    raw, body = record["raw"], record["request"]
    line, direction = record["line"], record["direction"]
    if (
        raw["model"] != record["model"]
        or body["model"] != record["model"]
        or body["store"] is not False
        or record["status"] != 200
    ):
        raise ValueError("Unverified speech request")
    if record["model"].startswith("gemini"):
        part = body["input"][0]["content"][0]
        if (
            part["text"] != line
            or part["annotations"][0]["style"] != direction
            or body["generation_config"]["speech_config"] != [{"voice": "Kore"}]
        ):
            raise ValueError("Wrong speech direction")
        decoded = trial.speech._decode(json.dumps(raw).encode(), line)
        data, cost = decoded.audio, decoded.cost_usd
    else:
        message = (
            f"Speak exactly the line below and nothing else. Direction: {direction}\nLine: {line}"
        )
        if (
            body["messages"] != [{"role": "user", "content": message}]
            or body["audio"]["voice"] != "alloy"
        ):
            raise ValueError("Wrong speech direction")
        (choice,) = raw["choices"]
        if not raw["id"] or choice["finish_reason"] != "stop":
            raise ValueError("Incomplete audio")
        data = trial.fixed_length(
            base64.b64decode(choice["message"]["audio"]["data"], validate=True)
        )
        u = raw["usage"]
        tokens = trial.validate_standard_token_usage(
            prompt_tokens=u["prompt_tokens"],
            completion_tokens=u["completion_tokens"],
            total_tokens=u["total_tokens"],
        )
        count = u["completion_tokens_details"]["audio_tokens"]
        cost = (tokens.prompt * 2.5 + count * 64 + (tokens.billed_completion - count) * 10) / 1e6
    if data != wav.read_bytes() or cost != record["exposure"] or not 0 < cost <= record["reserved"]:
        raise ValueError("Invalid audio or billing")


def take(i, j, live=False):
    line, feeling, model = LINES[i]
    folder = OUT / str(i)
    folder.mkdir(exist_ok=True)
    stem = f"trial-{model}-{j}"
    path = OUT / (stem + f"-line{i}.json")
    wav = folder / (stem + ".wav")
    if live and not path.exists():
        if PANEL.exists():
            raise ValueError("Frozen attempt. Do not regenerate.")
        # Generation reserves in the common directory. Move only the completed audio.
        temp = OUT / (stem + ".json")
        if temp.exists() or wav.exists() or (OUT / wav.name).exists():
            raise ValueError("Unfinished reservation")
        with patch.multiple(trial, OUT=OUT, LINE=line, DIRECTIONS=directions(feeling)):
            trial.generate(model, j)
        (OUT / wav.name).rename(wav)
        temp.rename(path)
    record = json.loads(path.read_text())
    if (
        record["model"] != model
        or record["line"] != line
        or record["direction"] != directions(feeling)[j]
        or record["sha256"] != api.digest(wav.read_bytes())
    ):
        raise ValueError("Unverified take")
    verify_generated(record, wav)
    return wav


if __name__ == "__main__":
    import sys

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "lock").open("w") as lock, patch.object(api, "OUT", OUT):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for i in range(len(LINES)):
            for j in range(3):
                print(take(i, j, sys.argv[1:] == ["--live"]), flush=True)
