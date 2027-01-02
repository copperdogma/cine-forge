"""Diagnostic stock voice retakes on a synthetic brief. Shares listening budget."""

import argparse
import base64
import fcntl
import json
import math
import time
import wave
from unittest.mock import patch

import httpx
from audio_listener import OUT, digest, listen, reserve

from cine_forge.ai import speech
from cine_forge.ai.token_usage import validate_standard_token_usage
from cine_forge.ai.voice_pitch import pitch
from cine_forge.env import require_env

LINE = "Of course. I can wait another five minutes."
DIRECTIONS = [
    "Calm, neutral, conversational. Normal pitch, pace and volume.",
    "Calm, neutral, conversational. Raise your normal pitch slightly, "
    "about two semitones. Keep pace and volume. No squealing.",
    "Sound polite but let a trace of irritation slip through. "
    "Keep it conversational, normal pitch and volume. No shouting.",
]
MODELS = [speech.MODEL, "gpt-audio-1.5", "gemini-3.8-flash-lite-tts"]


def fixed_length(audio):
    # Chat speech returns a streaming PCM header. Change only its two sentinels.
    if audio[:8] == b"RIFF" + bytes([255]) * 4 and audio[36:44] == b"data" + bytes([255]) * 4:
        if len(audio) % 2 or audio[8:16] != b"WAVEfmt " or audio[20:24] != bytes([1, 0, 1, 0]):
            raise ValueError("Unexpected streaming WAV")
        return (
            audio[:4]
            + (len(audio) - 8).to_bytes(4, "little")
            + audio[8:40]
            + (len(audio) - 44).to_bytes(4, "little")
            + audio[44:]
        )
    return audio


def generate(model, i):
    name = f"trial-{model}-{i}"
    wav = OUT / (name + ".wav")
    google = model.startswith("gemini")
    if google:
        rate = 12 if "lite" in model else 18
        maximum = (8192 + 16384 * rate) / 1e6
    else:
        maximum = (1024 * 64 + 1024 * 2.5) / 1e6
    path = reserve(name, maximum, dict(model=model, line=LINE, direction=DIRECTIONS[i]))
    receipt = json.loads(path.read_text())
    start = time.monotonic()
    if google:

        def post(payload):
            response = httpx.post(
                "https://generativelanguage.googleapis.com/v1beta/interactions",
                headers={
                    "x-goog-api-key": require_env("GEMINI_API_KEY"),
                    "Content-Type": "application/json",
                },
                content=payload,
                timeout=120,
            )
            receipt.update(
                request=json.loads(payload),
                header_id=response.headers.get("x-request-id"),
                raw=response.json(),
                status=response.status_code,
                seconds=time.monotonic() - start,
            )
            path.write_text(json.dumps(receipt))
            response.raise_for_status()
            return response.content

        with patch.object(speech, "MODEL", model), patch.object(speech, "_post", post):
            result = speech.synthesize(LINE, "Kore", DIRECTIONS[i])
        if receipt["raw"].get("model") != model or result.cost_usd is None:
            raise ValueError("Unverified generator identity or usage")
        cost = (
            result.usage["total_input_tokens"] + result.usage["total_output_tokens"] * rate
        ) / 1e6
        audio = result.audio
    else:
        body = dict(
            model=model,
            store=False,
            modalities=["text", "audio"],
            max_completion_tokens=1024,
            audio=dict(voice="alloy", format="wav"),
            messages=[
                dict(
                    role="user",
                    content="Speak exactly the line below and nothing else. "
                    f"Direction: {DIRECTIONS[i]}\nLine: {LINE}",
                )
            ],
        )
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            json=body,
            headers={"Authorization": "Bearer " + require_env("OPENAI_API_KEY")},
            timeout=120,
        )
        raw = response.json()
        receipt.update(
            request=body, raw=raw, status=response.status_code, seconds=time.monotonic() - start
        )
        path.write_text(json.dumps(receipt))
        response.raise_for_status()
        (choice,) = raw["choices"]
        if not raw["id"] or raw["model"] != model or choice["finish_reason"] != "stop":
            raise ValueError("Missing generator identity or incomplete")
        usage = raw["usage"]
        tokens = validate_standard_token_usage(
            prompt_tokens=usage["prompt_tokens"],
            completion_tokens=usage["completion_tokens"],
            total_tokens=usage["total_tokens"],
        )
        count = usage["completion_tokens_details"]["audio_tokens"]
        if not 0 < count <= tokens.billed_completion:
            raise ValueError("Audio usage")
        cost = (tokens.prompt * 2.5 + 64 * count + 10 * (tokens.billed_completion - count)) / 1e6
        audio = base64.b64decode(choice["message"]["audio"]["data"], validate=True)
    if not 0 < cost <= maximum:
        raise ValueError("Cost")
    audio = fixed_length(audio)
    with wav.open("xb") as f:
        f.write(audio)
    receipt.update(exposure=cost, sha256=digest(audio))
    path.write_text(json.dumps(receipt))


def trial(model, paid, judges):
    files = []
    for i in range(3):
        name = f"trial-{model}-{i}"
        path = OUT / (name + ".json")
        if not path.exists() and paid:
            generate(model, i)
        wav = OUT / (name + ".wav")
        if not path.exists() or not wav.exists():
            print(model, "unavailable", i)
            return
        if digest(wav.read_bytes()) != json.loads(path.read_text())["sha256"]:
            raise ValueError("Audio hash mismatch")
        with wave.open(str(wav)) as f:
            if not 0 < f.getnframes() / f.getframerate() <= 8:
                raise ValueError("Duration")
        files.append(wav)
    hz = [pitch(f) for f in files]
    print(model, hz, "shift", 12 * math.log2(hz[1] / hz[0]), flush=True)
    for judge in judges:
        for i in (1, 2):
            name = f"diagnostic-{model}-{i}"
            path = OUT / f"{judge}-{name}.json"
            brief = f"First is reference, second candidate. Line: {LINE} "
            brief += (
                "Raise pitch slightly, about two semitones. Judge pitch only."
                if i == 1
                else DIRECTIONS[2] + " Keep voice and words intact."
            )
            if not path.exists() and paid:
                listen(judge, name, [files[0], files[i]], brief)
            if path.exists():
                print(judge, i, json.loads(path.read_text()).get("verdict"), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--judge", action="append", default=[])
    args = parser.parse_args()
    with (OUT / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for m in MODELS:
            try:
                trial(m, args.live, args.judge)
            except Exception as exc:
                print(m, type(exc).__name__, str(exc)[:160], flush=True)
