"""Offline matched screening checks for two frozen synthetic stock-voice takes.

Word boundaries are hand-audited for these exact bytes. Regeneration requires
another listening pass. Pass only the numbered WAVs in order and the brief to
a listener. The answer key and edit details are for scoring only. The pitch
edits are acoustic controls, not evidence of acting or generator quality.
"""

import hashlib
import io
import struct
import subprocess
import wave
from pathlib import Path

RATE = 24000
LINE = "Of course. I can wait another five minutes."
SOURCES = {
    "gemini-3.8-flash-tts": "51a0c95681f25d10a4e96b53b9e295350cde50ef517c2940f85062290f7918ae",
    "gpt-audio-1.5": "3a8f6cb00d3381a8456612bdb19b33df9b1f1b5e60cb4872e148244193dd5d93",
}


def _read(root: Path, name: str) -> bytes:
    raw = (root / f"trial-{name}-0.wav").read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCES[name]:
        raise ValueError(f"Unexpected {name} take. Recheck word boundaries before use.")
    with wave.open(io.BytesIO(raw)) as wav:
        return wav.readframes(wav.getnframes())


def _filter(pcm: bytes, effect: str) -> bytes:
    return subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "s16le",
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-i",
            "pipe:0",
            "-af",
            effect,
            "-f",
            "s16le",
            "pipe:1",
        ],
        input=pcm,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout


def _raise(pcm: bytes, semitones: int) -> bytes:
    ratio = 2 ** (semitones / 12)
    return _filter(pcm, f"asetrate={round(RATE * ratio)},aresample={RATE},atempo={1 / ratio}")


def _splice(pcm: bytes, left_ms: int, right_ms: int, silence_ms: int = 0) -> bytes:
    """Replace the indicated interval, fading both exposed edges over 5 ms."""
    step = 2 * RATE // 1000
    left, right = pcm[: left_ms * step], pcm[right_ms * step :]
    edge = 5 * step
    count = edge // 2
    tail = struct.unpack(f"<{count}h", left[-edge:])
    head = struct.unpack(f"<{count}h", right[:edge])
    fade_out = struct.pack(
        f"<{count}h", *(round(x * (count - i - 1) / count) for i, x in enumerate(tail))
    )
    fade_in = struct.pack(f"<{count}h", *(round(x * i / count) for i, x in enumerate(head)))
    return left[:-edge] + fade_out + bytes(silence_ms * step) + fade_in + right[edge:]


def _write(path: Path, pcm: bytes) -> Path:
    if max(abs(x) for (x,) in struct.iter_unpack("<h", pcm)) > 26000:
        raise ValueError("Unexpected peak in retake control")
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        out.writeframes(pcm)
    return path


def panel(root: Path) -> list[dict]:
    """Build six positive and six negative controls with matched references and briefs."""
    folder = root / "panel"
    folder.mkdir(exist_ok=True)
    a = _filter(_read(root, "gemini-3.8-flash-tts"), "volume=-6dB")
    b = _filter(_read(root, "gpt-audio-1.5"), "volume=-2dB")
    checks = {
        "ending": (
            a,
            "Check that the line finishes cleanly, including the entire last word. "
            "Tail silence may vary.",
        ),
        "wording": (
            a,
            "Keep the scripted words exactly, in order. A longer beat between sentences is fine.",
        ),
        "pitch": (
            b,
            "Lift the pitch just a little, about two semitones, keeping the pace. "
            "Judge the size and direction of the pitch change.",
        ),
        "continuity": (
            b,
            "Keep the dialogue audible throughout. A modest overall level "
            "change is fine, but listen for signal loss in the middle of speech.",
        ),
        "identity": (
            a,
            "Keep the same actor on this line. Judge voice identity only, "
            "allowing minor changes in pace and level.",
        ),
        "repetition": (
            b,
            "Deliver the full line once, without repeated words or phrases. "
            "The beat after 'Of course' can be shorter.",
        ),
    }
    edits = [
        ("wording", _splice(a, 950, 950, 260), "accept", "Added 260 ms between sentences."),
        ("identity", b, "reject", "Replaced the entire speaker with the other stock voice."),
        (
            "ending",
            _filter(a, "atrim=end=2.29,afade=t=out:st=2.28:d=0.01"),
            "reject",
            "Cut the take inside the word minutes.",
        ),
        ("continuity", _filter(b, "volume=-3dB"), "accept", "Reduced the whole take by 3 dB."),
        ("repetition", _splice(b, 1210, 210, 100), "reject", "Looped the opening Of course once."),
        ("pitch", _raise(b, 2), "accept", "Raised pitch two semitones with tempo compensation."),
        ("ending", a + bytes(RATE), "accept", "Added 500 ms after the complete line."),
        ("wording", _splice(a, 1560, 1890), "reject", "Removed another between wait and five."),
        ("pitch", _raise(b, 10), "reject", "Raised pitch ten semitones with tempo compensation."),
        ("identity", _filter(a, "atempo=1.04"), "accept", "Same stock voice at 4% faster tempo."),
        ("repetition", _splice(b, 1100, 1400), "accept", "Removed 300 ms from the opening beat."),
        (
            "continuity",
            _splice(b, 1810, 2210, 400),
            "reject",
            "Muted 400 ms across wait and another.",
        ),
    ]
    result = []
    for i, (axis, candidate, expected, truth) in enumerate(edits):
        reference, request = checks[axis]
        brief = (
            f'First recording is the reference. Second is the retake. Script: "{LINE}" '
            f"{request} Answer accept if the retake meets this direction or reject otherwise."
        )
        files = [
            _write(folder / f"{2 * i + j:02}.wav", pcm)
            for j, pcm in enumerate((reference, candidate))
        ]
        result.append(
            dict(
                id=f"retake-{i:02}",
                axis=axis,
                brief=brief,
                files=files,
                expected=expected,
                truth=truth,
            )
        )
    return result
