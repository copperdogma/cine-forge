"""One explicit stock-voice request to Google's Interactions API, never auto-retried."""

import base64
import http.client
import io
import json
import wave

from cine_forge.env import resolve_env
from cine_forge.schemas.casting import Speech

# https://aistudio.google.com/docs/speech-generation (v1beta REST, 2027-01-01)
MODEL = "gemini-3.8-flash-tts"
VOICES = [
    "Zephyr",
    "Puck",
    "Charon",
    "Kore",
    "Fenrir",
    "Leda",
    "Orus",
    "Aoede",
    "Callirrhoe",
    "Autonoe",
    "Enceladus",
    "Iapetus",
    "Umbriel",
    "Algieba",
    "Despina",
    "Erinome",
    "Algenib",
    "Rasalgethi",
    "Laomedeia",
    "Achernar",
    "Alnilam",
    "Schedar",
    "Gacrux",
    "Pulcherrima",
    "Achird",
    "Zubenelgenubi",
    "Vindemiatrix",
    "Sadachbia",
    "Sadaltager",
    "Sulafat",
]
# Standard tier from 2027-01-01, https://aistudio.google.com/docs/pricing
PRICE_PER_MILLION_TEXT = 1.0
PRICE_PER_MILLION_AUDIO = 18.0
PRICE_PER_MINUTE = 25 * 60 * PRICE_PER_MILLION_AUDIO / 1_000_000
_MAX_BYTES = 32 * 1024 * 1024


def configured() -> bool:
    return bool(resolve_env("GEMINI_API_KEY"))


def _post(payload: bytes) -> bytes:
    key = resolve_env("GEMINI_API_KEY")
    if not key:
        raise ValueError("Configure a Gemini API key before generating a voice.")
    connection = http.client.HTTPSConnection("generativelanguage.googleapis.com", timeout=120)
    try:
        connection.request(
            "POST",
            "/v1beta/interactions",
            payload,
            {"Content-Type": "application/json", "x-goog-api-key": key},
        )
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(
                f"Google speech request failed (HTTP {response.status}). "
                "Check access, quota and charges before trying again."
            )
        return response.read(_MAX_BYTES + 1)
    except (OSError, http.client.HTTPException):
        raise ValueError("Speech submission uncertain. Check charges before retrying.") from None
    finally:
        connection.close()


def _cost(usage: dict) -> float | None:
    text = usage.get("total_input_tokens")
    audio = usage.get("total_output_tokens")
    if type(text) is not int or type(audio) is not int or text < 0 or audio <= 0:
        return None
    return (text * PRICE_PER_MILLION_TEXT + audio * PRICE_PER_MILLION_AUDIO) / 1_000_000


def _decode(raw: bytes, prompt: str) -> Speech:
    try:
        if len(raw) > _MAX_BYTES:
            raise ValueError
        result = json.loads(raw)
        if result.get("status") != "completed" or result.get("model") != MODEL:
            raise ValueError
        parts = [
            part
            for step in result["steps"]
            if step["type"] == "model_output"
            for part in step["content"]
            if part["type"] == "audio"
        ]
        (part,) = parts
        data = base64.b64decode(part["data"], validate=True)
        with wave.open(io.BytesIO(data), "rb") as wav:
            length = wav.getnframes()
            if (
                not length
                or wav.getframerate() < 8000
                or wav.getnchannels() != 1
                or wav.getsampwidth() != 2
                or len(wav.readframes(length)) != length * 2
            ):
                raise ValueError
        usage = result.get("usage") or {}
        return Speech(
            audio=data,
            model=result["model"],
            request_id=result.get("id"),
            prompt=prompt,
            usage=usage,
            cost_usd=_cost(usage),
        )
    except (ValueError, KeyError, AttributeError, TypeError, EOFError, wave.Error):
        raise ValueError(
            "Incomplete or unreadable Google speech take. Check charges before retrying."
        ) from None


def _generate(turns: list[tuple[str, str, str]], voices: dict[str, str]) -> Speech:
    if not turns or {name for name, _, _ in turns} != set(voices):
        raise ValueError("Each speaker needs a voice and a line.")
    if any(voice not in VOICES for voice in voices.values()):
        raise ValueError("Select a prebuilt Google voice.")
    if any(not text.strip() or len(style) > 1000 for _, text, style in turns):
        raise ValueError("Supply spoken text and at most 1000 characters of direction per turn.")
    if sum(len(text) + len(style) for _, text, style in turns) > 8000:
        raise ValueError("Shorten the passage before auditioning it.")
    pair = len(voices) == 2
    content = []
    for speaker, text, style in turns:
        annotation = {"type": "speech_metadata"}
        if pair:
            annotation["speaker"] = speaker
        if style.strip():
            annotation["style"] = style
        part = {"type": "text", "text": text}
        if pair or style.strip():
            part["annotations"] = [annotation]
        content.append(part)
    cast = (
        {"speakers": [{"speaker": name, "voice": voice} for name, voice in voices.items()]}
        if pair
        else [{"voice": next(iter(voices.values()))}]
    )
    payload = {
        "model": MODEL,
        "store": False,
        "input": [{"type": "user_input", "content": content}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": cast},
    }
    prompt = json.dumps(payload, ensure_ascii=False)
    return _decode(_post(prompt.encode()), prompt)


def synthesize(text: str, voice: str, direction: str) -> Speech:
    return _generate([("", text, direction)], {"": voice})


def dialogue(turns: list[tuple[str, str, str]], voices: dict[str, str]) -> Speech:
    """Continuous comparison control. Each tuple is (speaker, text, direction)."""
    if len(voices) != 2 or not all(name.strip() for name in voices):
        raise ValueError("A paired audition requires two named speakers.")
    return _generate(turns, voices)
