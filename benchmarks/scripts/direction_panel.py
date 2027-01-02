"""Prepare matched and reversed level pairs for 075, without seeing judgments."""

import json
import random
import struct
import subprocess
import wave

from audio_humans import MEDIA, decode
from audio_listener import digest
from direction_takes import CACHE, LINES, PANEL
from director_listening import MODELS, PROMPTS
from heldout_delivery import _asset, loudness

TEXT = [
    "That is exactly what happened.",
    "I'm on my way to the meeting.",
    "I wonder what this is about.",
    "The airplane is almost full.",
    "Maybe tomorrow it will be cold.",
    "I would like a new alarm clock.",
    "I think I have a doctor's appointment.",
    "Don't forget a jacket.",
    "I think I've seen this before.",
    "The surface is slick.",
    "We'll stop in a couple of minutes.",
    "I wonder what this is about.",
] + ["It's eleven o'clock."] * 4


def audio(data, speed=None):
    cmd = ["ffmpeg", "-v", "error", "-i", "pipe:0", "-ac", "1", "-ar", "24000"]
    if speed:
        cmd.extend(["-af", f"atempo={speed}"])
    return subprocess.run(
        [*cmd, "-f", "s16le", "pipe:1"], input=data, stdout=subprocess.PIPE, check=True
    ).stdout


def write(path, pcm):
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)


def scale(pcm, path, target):
    write(path, pcm)
    before = loudness(path)
    samples = [s for (s,) in struct.iter_unpack("<h", pcm)]
    factor = 10 ** ((target - before) / 20)
    # Gating can shift after a level change. Recalculate once from the original PCM.
    for _ in range(2):
        if max(map(abs, samples)) * factor >= 32000:
            raise ValueError(f"Insufficient headroom {path}")
        write(path, struct.pack(f"<{len(samples)}h", *(round(s * factor) for s in samples)))
        actual = loudness(path)
        if abs(actual - target) <= 0.2:
            return actual
        factor *= 10 ** ((target - actual) / 20)
    raise ValueError((path, actual, target))


def actors():
    sources = json.loads(PANEL.with_name("sources075.json").read_text())
    for i, names in enumerate(sources["pairs"]):
        files = []
        for n in names:
            mp3 = _asset(CACHE / f"{n}.mp3", f"{MEDIA}/AudioMP3/{n}.mp3", sources["sha256"][n])
            files.append(decode(mp3)[0])
        ref, retake = map(audio, files)
        truth = "CREMA-D " + " / ".join(names)
        levels = [-26, -26]
        if i < 8:
            axis = "identity"
            brief = (
                "Keep the same actor through a change of emotion. "
                "Judge only whether the retake sounds like the same person."
            )
            ok = names[0][:4] == names[1][:4]
        elif i < 12:
            axis = "timing"
            brief = (
                "Make the line a little quicker. Keep a natural rhythm without "
                "abrupt gaps or choppy syllables."
            )
            ref = audio(files[1])
            retake = audio(files[1], 1.06)
            ok = i in (8, 11)
            truth = f"CREMA-D {names[1]} at 1.06x"
            if not ok:
                # Remove equal time elsewhere by accelerating only the speaking portion.
                pcm = audio(files[1], 1.30)
                a, b = (int(len(pcm) * x) // 2 * 2 for x in (0.36, 0.62))
                gap = bytes((len(retake) - len(pcm)) // 4 * 2)
                retake = pcm[:a] + gap + pcm[a:b] + gap + pcm[b:]
                truth += " overall, with two inserted gaps"
        else:
            axis = "intensity"
            brief = (
                "Play the anger less intensely. Judge the acting, ignoring the "
                "recording level. Accept only if the retake sounds less angry."
            )
            ok = i in (12, 15)
            if ok:
                ref, retake = retake, ref
                truth = "CREMA-D " + " / ".join(reversed(names))
            if i in (14, 15):
                levels = [-29, -24] if ok else [-24, -29]
        yield dict(
            axis=axis,
            line=TEXT[i],
            brief=brief,
            truth=truth,
            source="Cao et al. · CREMA-D",
            expected="accept" if ok else "reject",
            levels=levels,
            pcm=[ref, retake],
        )


def generated():
    for i, (line, feeling, model) in enumerate(LINES):
        for j in (1, 2):
            yield dict(
                axis="acting",
                line=line,
                brief=(
                    f"Keep the same voice and words. Let just a trace of {feeling} show. "
                    "It should still sound like everyday conversation."
                ),
                source=model,
                truth="Requested "
                + ("restrained" if j == 1 else "pronounced")
                + " delivery. Only the director can decide if it worked.",
                expected=None,
                levels=[-26, -26],
                take=[i, j],
                pcm=[
                    audio((PANEL.parent / "direction075" / f"{i}-{k}.wav").read_bytes())
                    for k in (0, j)
                ],
            )


def prepare():
    CACHE.mkdir(exist_ok=True)
    rows = [*actors(), *generated()]
    random.Random(75198).shuffle(rows)
    for i, row in enumerate(rows):
        row["id"] = f"take-{i + 1:02}"
        paths = [CACHE / f"{row['id']}-{k}.wav" for k in range(2)]
        row["lufs"] = [
            scale(pcm, p, target)
            for pcm, p, target in zip(row.pop("pcm"), paths, row.pop("levels"), strict=True)
        ]
        row["hashes"] = [digest(p.read_bytes()) for p in paths]
    data = json.dumps(dict(prompt=PROMPTS["revised"], models=MODELS, cases=rows), indent=2) + "\n"
    if not PANEL.exists():
        PANEL.write_text(data)
    if data != PANEL.read_text():
        raise ValueError("Panel drift")


if __name__ == "__main__":
    prepare()
