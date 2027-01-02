"""One isolated Realtime response per stock-voice read using project Node 24.

Protocol https://developers.openai.com/api/docs/guides/text-to-speech
Rates https://developers.openai.com/api/docs/models/gpt-realtime-2.1 and -mini
"""

import base64
import io
import json
import re
import subprocess
import wave
from uuid import uuid4

import audio_listener as api

from cine_forge.env import require_env

MODELS = {"rt21": "gpt-realtime-2.1", "rt21mini": "gpt-realtime-2.1-mini"}
ARMS = {slug: ["marin", "cedar"] for slug in MODELS}
RATES = {"rt21": (4, 0.4, 24, 64), "rt21mini": (0.6, 0.06, 2.4, 20)}
MAX_OUTPUT = 1024

# The Node builtin accepts WebSocketInit.headers. Keep the credential off argv.
_SOCKET = r"""
const {key, model, event} = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
const ws = new WebSocket("wss://api.openai.com/v1/realtime?model="+encodeURIComponent(model),
                          {headers:{Authorization:"Bearer "+key}});
const chunks=[];
let session, responseID, finished=false;
function finish(value) {
  if (finished) return;
  finished=true;
  process.stdout.write(JSON.stringify(value), () => process.exit(0));
}
ws.onerror = () => finish({error:"WebSocket error"});
ws.onclose = e => finish({error:"Unexpected close "+e.code});
ws.onmessage = ({data}) => {
  const msg=JSON.parse(data);
  if(msg.type==="error") return finish({error:msg.error.code||msg.error.type});
  if(msg.type==="session.created" && !session) {
    session={model:msg.session.model, id:msg.session.id};
    if(!session.id || !(session.model===model ||
        (session.model.startsWith(model+"-") &&
         /^\d{4}-\d{2}-\d{2}$/.test(session.model.slice(model.length+1))))) {
      return finish({error:"Unexpected session model"});
    }
    ws.send(JSON.stringify(event));
  }
  if(msg.type==="response.created") responseID=msg.response.id;
  if(msg.type==="response.output_audio.delta") {
    if(!responseID || msg.response_id!==responseID) return finish({error:"Audio identity"});
    chunks.push(msg.delta);
  }
  if(msg.type==="response.done") {
    finish({session,responseID,chunks,response:msg.response});
    ws.close();
  }
};
"""


def cost(slug, usage):
    inp, out = usage["input_tokens"], usage["output_tokens"]
    cached = usage["input_token_details"].get("cached_tokens", 0)
    audio = usage["output_token_details"]["audio_tokens"]
    if (
        not all(type(n) is int for n in (inp, out, cached, audio, usage["total_tokens"]))
        or not 0 <= cached <= inp <= 8192
        or not 0 < audio <= out <= MAX_OUTPUT
        or usage["total_tokens"] != inp + out
        or usage["input_token_details"]["text_tokens"] != inp
    ):
        raise ValueError("Realtime usage mismatch")
    uncached_rate, cached_rate, text_rate, audio_rate = RATES[slug]
    return (
        (inp - cached) * uncached_rate
        + cached * cached_rate
        + (out - audio) * text_rate
        + audio * audio_rate
    ) / 1e6


def _usage_snapshot(usage):
    """Limit malformed receipts to numeric token counts and safe type markers."""
    if not isinstance(usage, dict):
        return type(usage).__name__
    snapshot = {}
    for key, value in usage.items():
        if key in {"input_token_details", "output_token_details", "cached_tokens_details"}:
            snapshot[key] = _usage_snapshot(value)
        elif key in {
            "input_tokens",
            "output_tokens",
            "total_tokens",
            "text_tokens",
            "audio_tokens",
            "image_tokens",
            "cached_tokens",
            "reasoning_tokens",
        }:
            snapshot[key] = value if type(value) is int else type(value).__name__
    return snapshot


def _verified_cost(slug, voice, request, session, response):
    try:
        return cost(slug, response["usage"])
    except (ValueError, KeyError, TypeError) as exc:
        # Keep failures out of the top-level *.json spend ledger. Its original
        # reservation remains outstanding. Never retain user text or audio here.
        directory = api.OUT / "realtime-usage-errors"
        directory.mkdir(exist_ok=True, parents=True)
        path = directory / f"{slug}-{voice}-{uuid4().hex}.json"
        snapshot = dict(
            requested_model=MODELS[slug],
            model=session["model"],
            voice=voice,
            request_hash=api.digest(json.dumps(request, sort_keys=True).encode()),
            response_id=response["id"],
            session_id=session["id"],
            usage=_usage_snapshot(response.get("usage")),
            error=type(exc).__name__,
        )
        with path.open("x") as f:
            json.dump(snapshot, f)
        raise ValueError(f"Realtime usage mismatch, see {path.name}") from exc


def generate(slug, voice, line, direction):
    model = MODELS[slug]
    if voice not in ARMS[slug] or not line.strip():
        raise ValueError("Invalid Realtime voice or script")
    request = {
        "type": "response.create",
        "response": {
            "instructions": "Read only the supplied line verbatim. No commentary. "
            + "Acting direction: "
            + direction,
            "input": [
                {
                    "type": "message",
                    "role": "user",
                    "content": [{"type": "input_text", "text": line}],
                }
            ],
            "output_modalities": ["audio"],
            "max_output_tokens": MAX_OUTPUT,
            "audio": {"output": {"voice": voice, "format": {"type": "audio/pcm", "rate": 24000}}},
        },
    }
    # Allow 8192 text input tokens including framing. At the higher rate the bound
    # is USD 0.098304 even if every generated token is audio.
    if len(json.dumps(request).encode()) > 3000:
        raise ValueError("Oversized Realtime request")
    proc = subprocess.run(
        ["node", "-e", _SOCKET],
        input=json.dumps(dict(model=model, event=request, key=require_env("OPENAI_API_KEY"))),
        capture_output=True,
        text=True,
        timeout=90,
        check=True,
    )
    result = json.loads(proc.stdout)
    if "error" in result:
        raise ValueError(f"Realtime error: {result['error']}")
    session, response = result["session"], result["response"]
    if (
        not re.fullmatch(re.escape(model) + r"(?:-\d{4}-\d{2}-\d{2})?", session["model"])
        or not session["id"]
        or response["status"] != "completed"
        or not response["id"]
        or response["id"] != result["responseID"]
        or response.get("audio", {}).get("output", {}).get("voice", voice) != voice
    ):
        raise ValueError("Unexpected Realtime response")
    amount = _verified_cost(slug, voice, request, session, response)
    pcm = b"".join(base64.b64decode(chunk, validate=True) for chunk in result["chunks"])
    if not pcm or len(pcm) % 2:
        raise ValueError("Incomplete PCM")
    data = io.BytesIO()
    with wave.open(data, "wb") as wav:
        wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)
    return data.getvalue(), dict(
        requested_model=model,
        model=session["model"],
        session_id=session["id"],
        response_id=response["id"],
        request=request,
        usage=response["usage"],
        cost_usd=amount,
        raw=response,
    )
