"""Local transcript cross-check with two pre-existing Whisper models."""

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path


def transcribe(media, models, expected=12):
    from pywhispercpp.model import Model

    paths = sorted(media.glob("*.wav"))
    names = ["ggml-base.en.bin", "ggml-small.en.bin"]
    clips = {hashlib.sha256(w.read_bytes()).hexdigest(): [] for w in paths}
    if len(clips) != expected:
        raise ValueError("Expected distinct recordings for every case")
    for name in names:
        model = Model(str(models / name), n_threads=4, print_progress=False, print_realtime=False)
        with tempfile.TemporaryDirectory() as tmp:
            for key, wav in zip(clips, paths, strict=True):
                audio = Path(tmp) / wav.name
                subprocess.run(
                    [
                        "ffmpeg",
                        "-loglevel",
                        "error",
                        "-i",
                        str(wav),
                        "-ar",
                        "16000",
                        "-ac",
                        "1",
                        str(audio),
                    ],
                    check=True,
                )
                clips[key].append(" ".join(s.text for s in model.transcribe(str(audio))).strip())
    return dict(models=names, clips=clips)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("model_dir", type=Path)
    cli.add_argument("--round", choices=("089", "090"), default="089")
    args = cli.parse_args()
    root = Path(__file__).resolve().parents[1]
    result = transcribe(
        root / f"fixtures/perform{args.round}", args.model_dir, {"089": 12, "090": 27}[args.round]
    )
    with (root / f"results/transcripts{args.round}.json").open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
