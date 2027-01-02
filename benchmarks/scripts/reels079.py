"""Join the four verified WAVs for quick role playback, with 600 ms between calls."""

import argparse
import json
import wave

import cast079 as cast
import report079 as report


def montage(paths, dest):
    chunks = []
    for path in paths:
        with wave.open(str(path)) as w:
            if w.getparams()[:3] != (1, 2, 24000):
                raise ValueError("WAV format drift")
            chunks.append(w.readframes(w.getnframes()))
    samples = (bytes(28800)).join(chunks)
    with wave.open(str(dest), "wb") as w:
        w.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        w.writeframes(samples)
    with wave.open(str(dest)) as w:
        if w.readframes(w.getnframes()) != samples:
            raise ValueError("Playback verification failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=cast.Path, default=cast.OUT / "reels")
    args = parser.parse_args()
    args.dest.mkdir(parents=True, exist_ok=True)
    for model, row in json.loads(report.RESULT.read_text())["scores"].items():
        for role, record in enumerate(row["roles"]):
            files = []
            for call in record["calls"]:
                path = cast.MEDIA / call["file"]
                if cast.api.digest(path.read_bytes()) != call["sha256"]:
                    raise ValueError("Hash drift")
                files.append(path)
            montage(files, args.dest / (cast.name(model, role, "reel") + ".wav"))
