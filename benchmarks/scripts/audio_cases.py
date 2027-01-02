"""Build blinded listening controls locally from audio_humans.py output.

Pitch edits are acoustic probes, not examples of acting or naturalness. The
octave shift simulates an overshoot and does not establish that anyone screamed.
"""

import json
import struct
import subprocess
import wave
from pathlib import Path

RATE = 16000
EMOTIONS = ("anger", "disgust", "fear", "happy", "neutral", "sad")


def _take(path: Path, factor: float = 1, peak: int = 12000) -> bytes:
    # Keep the original cadence while shifting pitch. Use float samples until
    # the final gain adjustment so that resampling cannot clip loud peaks.
    filters = f"asetrate={round(RATE * factor)},aresample={RATE},atempo={1 / factor}"
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-ac",
            "1",
            "-af",
            filters if factor != 1 else "anull",
            "-ar",
            str(RATE),
            "-f",
            "f32le",
            "pipe:1",
        ],
        check=True,
        stdout=subprocess.PIPE,
    ).stdout
    samples = [x for (x,) in struct.iter_unpack("<f", raw)]
    scale = peak / max(map(abs, samples))
    return struct.pack(f"<{len(samples)}h", *(round(x * scale) for x in samples))


def cases(root: Path) -> list[dict]:
    rows = json.loads((root / "manifest.json").read_text())
    by_emotion = {row["emotion"]: row for row in rows}
    if len(rows) != 6 or set(by_emotion) != set(EMOTIONS):
        raise ValueError("Expected one recording per emotion from audio_humans.py")
    if {r["text"] for r in rows} != {"It's eleven o'clock."}:
        raise ValueError("Expected the eleven o'clock line")
    if len({r["clip"].split("_")[0] for r in rows}) != 6:
        raise ValueError("Expected six different actors")

    results = [
        dict(
            id=f"voice-{i}",
            axis="emotion",
            files=[root / row["file"]],
            brief="Identify the speaker's emotion. Choose one of " + ", ".join(EMOTIONS) + ".",
            expected=row["emotion"],
        )
        for i, row in enumerate(rows)
    ]
    output = root / "controls"
    output.mkdir(exist_ok=True)
    sizes = {}

    def save(number: int, pcm: bytes) -> Path:
        path = output / f"{number}.wav"
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            wav.writeframes(pcm)
        sizes[path] = len(pcm)
        return path

    source = root / by_emotion["neutral"]["file"]
    first = _take(source)
    second = _take(root / by_emotion["happy"]["file"])
    ref = save(0, first)
    higher = save(1, _take(source, 2 ** (2 / 12)))
    extreme = save(2, _take(source, 2))
    louder = save(3, _take(source, peak=24000))
    other = save(4, second)
    scene = save(5, first + bytes(2 * RATE // 10) + second)
    delayed = save(6, first + bytes(2 * RATE * 7 // 10) + second)

    def pair(axis: str, a: Path, b: Path, request: str, expected: str) -> None:
        if sizes[a] + sizes[b] > 12 * RATE * 2:
            raise ValueError("Recording pair exceeds 12 seconds")
        brief = (
            "First recording is the reference. Second is the candidate. "
            f"{request} Answer accept if it meets this request or reject otherwise."
        )
        results.append(
            dict(
                id=f"pair-{len(results) - 6}",
                axis=axis,
                files=[a, b],
                brief=brief,
                expected=expected,
            )
        )

    pitch = "Raise the pitch slightly, about two semitones. Judge pitch only."
    actor = "Keep the same actor. Judge speaker identity only."
    pause = "Lengthen the pause between the two speakers by about half a second."
    pair("pitch", ref, higher, pitch, "accept")
    pair("pitch", ref, extreme, pitch, "reject")
    pair("pitch", ref, louder, pitch, "reject")
    pair("gain", ref, louder, "Make the same take noticeably louder.", "accept")
    pair("identity", ref, other, actor, "reject")
    pair("identity", ref, ref, actor, "accept")
    pair(
        "dialogue", ref, other, """Say exactly "It's eleven o'clock." Judge words only.""", "accept"
    )
    pair(
        "dialogue", ref, other, """Say exactly "It's seven o'clock." Judge words only.""", "reject"
    )
    pair("pause", scene, scene, pause, "reject")
    pair("pause", scene, delayed, pause, "accept")
    return results
