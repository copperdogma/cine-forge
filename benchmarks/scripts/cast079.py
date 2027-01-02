"""Serial character auditions. A receipt reservation precedes each provider call."""

import argparse
import base64
import fcntl
import json
import time
from pathlib import Path
from unittest.mock import patch

import audio_listener as api
import httpx
import voice_trial as trial
from direction_panel import audio, scale

from cine_forge.ai import speech
from cine_forge.env import require_env

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/evals/audio079"
FIX = ROOT / "benchmarks/fixtures"
MEDIA = FIX / "cast079"
RULES = FIX / "cast079.json"
ROLES = [
    "A reserved, dry-witted night watch officer. Clipped and composed. Hide strong feelings.",
    "A warm, playful night watch officer. Easy conversational rhythm. Let feelings show.",
]
BEATS = [
    ("I left the light on.", "An everyday matter-of-fact observation."),
    ("Wait. The floor is moving.", "Quiet urgency. Warn your partner without shouting."),
    ("You came back for me.", "Reunited after danger. Let relief come through."),
]
BEATS.append(BEATS[0])
GOOGLE = "gemini-3.8-flash-tts"
GPT = "gpt-audio-1.5"
LITE = "gemini-3.8-flash-lite-tts"
DIRECT = {GOOGLE: ["Kore", "Puck"], GPT: ["alloy", "echo"], LITE: ["Kore", "Puck"]}
OR = {
    "inworld/inworld-tts-2": ["Ashley", "Blake"],
    "bytedance-seed/seed-tts-3-0": [
        "multi_female_audiobookkaren_v3_uranus_bigtts",
        "multi_male_glen_v3_uranus_bigtts",
    ],
    "qwen/qwen-audio-3.1-tts-plus": ["longanlingxin_v3.1", "xunanchuan_v3.1"],
    "elevenlabs/eleven-v4": ["sarah", "george"],
    "elevenlabs/eleven-v4-turbo": ["sarah", "george"],
    "minimax/speech-2.8-hd": ["English_CalmWoman", "English_Trustworth_Man"],
    "microsoft/mai-voice-2.1": ["en-US-Harper:MAI-Voice-2.1", "en-US-Ethan:MAI-Voice-2.1"],
    "stepfun/stepaudio-3-tts": ["elegantgentle-female", "soft-spoken-gentleman"],
}
TAGS = [
    ["dry", "quietly, urgently", "relieved, understated", "dry"],
    ["warmly", "concerned, quietly", "relieved, smiling", "warmly"],
]


def direct(model, voice, line, direction):
    if model in (GOOGLE, LITE):
        record = {}

        def post(payload):
            r = httpx.post(
                "https://generativelanguage.googleapis.com/v1beta/interactions",
                headers={
                    "x-goog-api-key": require_env("GEMINI_API_KEY"),
                    "Content-Type": "application/json",
                },
                content=payload,
                timeout=90,
            )
            r.raise_for_status()
            raw = r.json()
            record.update(
                request=json.loads(payload),
                response_id=raw.get("id") or r.headers.get("x-request-id"),
                model=raw["model"],
                usage=raw["usage"],
                raw=raw,
            )
            return r.content

        with patch.multiple(speech, MODEL=model, _post=post):
            result = speech.synthesize(line, voice, direction)
        rate = 12 if model == LITE else 18
        u = result.usage
        record["cost_usd"] = (u["total_input_tokens"] + rate * u["total_output_tokens"]) / 1e6
        return result.audio, record
    body = dict(
        model=model,
        store=False,
        modalities=["text", "audio"],
        max_completion_tokens=1024,
        audio=dict(voice=voice, format="wav"),
        messages=[
            dict(
                role="user",
                content="Speak exactly the line below and nothing else. "
                f"Direction: {direction}\nLine: {line}",
            )
        ],
    )
    r = httpx.post(
        "https://api.openai.com/v1/chat/completions",
        json=body,
        headers={"Authorization": "Bearer " + require_env("OPENAI_API_KEY")},
        timeout=90,
    )
    r.raise_for_status()
    raw = r.json()
    (choice,) = raw["choices"]
    u = raw["usage"]
    a = u["completion_tokens_details"]["audio_tokens"]
    if (
        raw["model"] != model
        or not raw["id"]
        or choice["finish_reason"] != "stop"
        or not 0 < a <= u["completion_tokens"]
        or u["total_tokens"] != u["prompt_tokens"] + u["completion_tokens"]
    ):
        raise ValueError("Unverified delivery")
    cost = (u["prompt_tokens"] * 2.5 + a * 64 + (u["completion_tokens"] - a) * 10) / 1e6
    return trial.fixed_length(
        base64.b64decode(choice["message"]["audio"]["data"], validate=True)
    ), dict(request=body, model=model, response_id=raw["id"], usage=u, cost_usd=cost, raw=raw)


def name(model, role, j):
    return f"{model.replace('/', '_')}-{role}-{j}"


def run(model, voices, maximum, fn, live):
    for j, (line, beat) in enumerate(BEATS):
        for role, voice in enumerate(voices):
            direction = f"{ROLES[role]} {beat}"
            key = name(model, role, j)
            p = OUT / (key + ".json")
            wav = OUT / (key + ".wav")
            dest = MEDIA / wav.name
            config = dict(arm=model, voice=voice, line=line, direction=direction)
            if not p.exists() and live:
                api.reserve(key, maximum, config)
                d = json.loads(p.read_text())
                start = time.monotonic()
                try:
                    data, meta = fn(model, voice, line, direction)
                    cost = meta["cost_usd"]
                    if not 0 < cost <= maximum:
                        raise ValueError("Cost out of bounds")
                    with wav.open("xb") as f:
                        f.write(data)
                    d.update(
                        seconds=time.monotonic() - start,
                        meta=meta,
                        exposure=cost,
                        sha=api.digest(data),
                    )
                except Exception as e:
                    d.update(
                        error=type(e).__name__,
                        status=getattr(getattr(e, "response", None), "status_code", None),
                    )
                    p.write_text(json.dumps(d))
                    raise
                p.write_text(json.dumps(d))
            d = json.loads(p.read_text())
            if any(d[k] != v for k, v in config.items()) or d["sha"] != api.digest(
                wav.read_bytes()
            ):
                raise ValueError("Input or audio drift")
            rendered = OUT / ("normalized-" + wav.name)
            scale(audio(wav.read_bytes()), rendered, -26)
            if not dest.exists():
                dest.write_bytes(rendered.read_bytes())
            if dest.read_bytes() != rendered.read_bytes():
                raise ValueError("Normalization drift")
            print(model, role, j, "verified", flush=True)


def batch(arms, live):
    OUT.mkdir(exist_ok=True, parents=True)
    MEDIA.mkdir(exist_ok=True)
    with (OUT / "lock").open("w") as lock, patch.object(api, "OUT", OUT):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for model, (voices, maximum, fn) in arms.items():
            try:
                run(model, voices, maximum, fn, live)
            except Exception as e:
                print(model, type(e).__name__, str(e)[:110], flush=True)
                if not live or isinstance(e, RuntimeError):
                    raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    contract = (
        json.dumps(dict(roles=ROLES, beats=BEATS, direct=DIRECT, router=OR, tags=TAGS), indent=2)
        + "\n"
    )
    if not RULES.exists() and args.live:
        RULES.write_text(contract)
    if RULES.read_text() != contract:
        raise ValueError("Fixture drift")
    batch({m: (v, 0.31 if m != GPT else 0.07, direct) for m, v in DIRECT.items()}, args.live)
