"""Additional configured speech services. Only stock-role audition material."""

import argparse
import json

import cast079 as cast
import extra079
import httpx
import realtime079

from cine_forge.env import require_env

FISH = ["b347db033a6549378b48d00acb0d06cd", "bf322df2096a46f18c579d0baa36f41d"]
VOX = "mistralai/voxtral-mini-tts-3-1"
SLUGS = {
    VOX: extra079.ARMS["voxtral"],
    "fish-audio/drama-3": FISH,
    "fish-audio/s3-pro": FISH,
    **cast.OR,
}
CONTRACT = cast.FIX / "routes079.json"
BASE = "https://openrouter.ai/api/v1/"


def load_contract():
    return {
        **json.loads(CONTRACT.read_text()),
        VOX: dict(voices=SLUGS[VOX], control="tags", per_byte=0.000013),
    }


def router(model, voice, line, direction):
    c = load_contract()[model]
    if voice not in c["voices"]:
        raise ValueError("Unapproved voice")
    body = dict(
        model=model,
        voice=voice,
        input=line,
        response_format="mp3",
        provider={"allow_fallbacks": False, "require_parameters": True},
    )
    if model == VOX:
        body["input"] = extra079.prepare("voxtral", voice, line)[0]["input"]
    elif c["control"] == "instructions":
        body["instructions"] = direction
    elif c["control"] == "tags":
        i = next(i for i, (text, _) in enumerate(cast.BEATS) if line == text)
        body["input"] = "[" + cast.TAGS[c["voices"].index(voice)][i] + "] " + line
    n = len(body["input"].encode()) + len(body.get("instructions", "").encode()) + 3
    price = n * c["per_byte"]
    if not 0 < price <= 0.03:
        raise ValueError("Rate limit")
    r = httpx.post(
        BASE + "audio/speech",
        json=body,
        timeout=90,
        headers={"Authorization": "Bearer " + require_env("OPENROUTER_API_KEY")},
    )
    r.raise_for_status()
    if not r.headers.get("content-type", "").startswith(("audio/", "application/octet-stream")):
        raise ValueError("Invalid audio")
    return r.content, dict(
        request=body,
        model=model,
        usage=None,
        cost_usd=price,
        cost_estimated=True,
        response_id=r.headers.get("x-generation-id"),
        returned_model=r.headers.get("x-model"),
        content_type=r.headers["content-type"],
    )


def routes():
    config = load_contract()
    if set(config) != set(SLUGS):
        raise ValueError("Route drift")
    return {
        **{k: (v, 0.04, router) for k, v in SLUGS.items()},
        **{k: (v, 0.04, extra079.generate) for k, v in extra079.ARMS.items()},
        **{k: (v, 0.15, realtime079.generate) for k, v in realtime079.ARMS.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--model", choices=list(routes()))
    args = parser.parse_args()
    cast.batch({args.model: routes()[args.model]} if args.model else routes(), args.live)
