"""Measure retained synthetic takes offline and verify listener receipts."""

import json
import math
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from audio_listener import verify_receipt
from voice_trial import MODELS, OUT, digest

from cine_forge.ai.speech_quality import validate_generated_wav
from cine_forge.ai.voice_pitch import pitch
from cine_forge.services.casting import normalize_audio


def main():
    cost = 0
    details = []
    with TemporaryDirectory() as temp:
        for m in MODELS:
            for i in range(3):
                base = f"trial-{m}-{i}"
                f = OUT / (base + ".wav")
                p = OUT / (base + ".json")
                if not p.exists():
                    raise ValueError("Missing generator receipt")
                d = json.loads(p.read_text())
                if not f.exists():
                    raise ValueError("Missing recording")
                raw = d["raw"]
                if raw["model"] != m or d["sha256"] != digest(f.read_bytes()):
                    raise ValueError("Changed take")
                cost += d["exposure"]
                w = Path(temp) / f.name
                t = normalize_audio(f.read_bytes(), w)
                validate_generated_wav(w)
                a = subprocess.run(
                    ["ffmpeg", "-i", str(w), "-af", "ebur128", "-f", "null", "-"],
                    capture_output=True,
                    text=True,
                )
                loudness = float(re.findall(r"I:\s+([-0-9.]+) LUFS", a.stderr)[-1])
                hz = round(pitch(w), 2)
                if i == 0:
                    ref = hz
                delta = round(12 * math.log2(hz / ref), 2)
                print(base, round(t, 2), hz, delta, loudness)
                details.append(
                    dict(
                        name=base,
                        request=d["request"],
                        model=m,
                        id=raw.get("id") or d.get("header_id"),
                        usage=raw["usage"],
                        cost=d["exposure"],
                        sha256=d["sha256"],
                        seconds=d["seconds"],
                        duration=t,
                        Hz=hz,
                        semitones=delta,
                        LUFS=loudness,
                    )
                )
        for p in sorted(OUT.glob("*-diagnostic*.json")):
            d = json.loads(p.read_text())
            if "verdict" not in d:
                continue
            raw = d["raw"]
            model, index = p.stem.split("-diagnostic-")[1].rsplit("-", 1)
            files = [OUT / f"trial-{model}-{i}.wav" for i in ("0", index)]
            verify_receipt(d, d["model"], files, d["brief"])
            c = d["exposure"]
            details.append(
                dict(
                    name=p.stem,
                    model=d["model"],
                    id=raw.get("id", raw.get("responseId")),
                    usage=raw.get("usage", raw.get("usageMetadata")),
                    seconds=d["seconds"],
                    inputs=d["inputs"],
                    request_hash=d["request_hash"],
                    brief=d["brief"],
                    verdict=d["verdict"],
                    cost=c,
                )
            )
            cost += c
    print("generated and judged USD", cost)
    Path("benchmarks/results/voice-trial-20270101.json").write_text(
        json.dumps(details, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
