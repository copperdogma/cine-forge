"""Stock Grok and Voxtral voices for 079. Caller owns the serial spend ledger.

2027-01-01 catalog and tariff checks:
https://docs.grok.com/developers/model-capabilities/audio/text-to-speech
https://docs.grok.com/developers/pricing
https://docs.mistral.ai/studio/audio/text-to-speech/emotion-tags
https://docs.mistral.ai/resources/release-notes/2026-12-21-voxtral-3-1-audio-family/

Each provider has inline performance tags. Neither route accepts a free-form role
brief. Freeze a manual translation for each character and beat, including repeats.
"""

import base64
import hashlib

import httpx

from cine_forge.env import require_env

ARMS = {"grok": ["eve", "rex"], "voxtral": ["voice_478", "voice_3150"]}
VOXTRAL = "voxtral-mini-tts-3-1"
URLS = {
    "grok": "https://api.x.ai/v1/tts",
    "voxtral": "https://api.mistral.ai/v1/audio/speech",
}
RATES = {"grok": 15, "voxtral": 13}  # USD per million characters, including tags.
# Each pair gives the reserved then open character's delivery.
TAKES = {
    "I left the light on.": {
        "grok": ("I left the light on.", "I left the <emphasis>light</emphasis> on."),
        "voxtral": ("calm", "confident"),
    },
    "Wait. The floor is moving.": {
        "grok": (
            "<soft>Wait. The floor is moving.</soft>",
            "<soft>Wait.</soft> The floor is <emphasis>moving.</emphasis>",
        ),
        "voxtral": ("tense", "urgent"),
    },
    "You came back for me.": {
        "grok": (
            "<soft>You came back for me.</soft>",
            "You came <emphasis>back</emphasis> for <soft>me.</soft>",
        ),
        "voxtral": ("reflective", "happy"),
    },
}


def prepare(slug, voice, line):
    index = ARMS[slug].index(voice)
    cue = TAKES[line][slug][index]
    if slug == "grok":
        text = cue
        body = dict(
            text=text,
            voice_id=voice,
            language="en",
            output_format={"codec": "wav", "sample_rate": 24000},
        )
    else:
        text = f"[emotion={cue}]{line}"
        body = dict(model=VOXTRAL, input=text, voice_id=voice, response_format="wav")
    if not 0 < len(text.encode()) * RATES[slug] <= 40000:
        raise ValueError("Outside the $0.04 per-call reservation")
    return body, len(text)


def generate(slug, voice, line, direction):
    body, chars = prepare(slug, voice, line)
    grok = slug == "grok"
    key = require_env("XAI_API_KEY" if grok else "MISTRAL_API_KEY")
    response = httpx.post(
        URLS[slug],
        json=body,
        headers={"Authorization": f"Bearer {key}"},
        timeout=120,
        follow_redirects=False,
    )
    response.raise_for_status()
    result = {} if grok else response.json()
    audio = response.content if grok else base64.b64decode(result["audio_data"], validate=True)
    if audio[:4] != b"RIFF" or audio[8:12] != b"WAVE" or len(audio) <= 44:
        raise ValueError("Expected WAV speech")
    request_id = response.headers.get("x-request-id") or response.headers.get("x-correlation-id")
    returned = result.get("model") or response.headers.get("x-model")
    if not grok and returned and returned != VOXTRAL:
        raise ValueError("Voxtral response identity changed")
    return audio, dict(
        model="grok-tts" if grok else VOXTRAL,
        returned_model=returned,
        endpoint=URLS[slug],
        request=body,
        status=response.status_code,
        direction=direction,
        response_id=result.get("id") or request_id,
        response_sha256=hashlib.sha256(response.content).hexdigest(),
        usage=result.get("usage"),
        input_characters=chars,
        cost_usd=chars * RATES[slug] / 1e6,
        cost_estimated=True,
        limitations=[
            "Inline cues only. Character direction approximated by fixed stock voice and tags.",
            "Character billing estimated from submitted text. Unverified revision if not returned.",
        ],
    )
