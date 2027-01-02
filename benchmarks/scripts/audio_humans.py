"""Fetch six public CREMA-D voice-only controls into /tmp/cfhumans (requires ffmpeg).

Cao et al. (2014), https://doi.org/10.1109/TAFFC.2014.2336244.
See the pinned README for licensing, the optional usage survey and IEO sentence.
Use numbered WAVs only as model inputs. The manifest contains the answer key.
Unanimous acted examples from different speakers are easy controls, not a
representative measure of generalization to subtle performances.
"""

import argparse
import csv
import hashlib
import io
import json
import subprocess
import wave
from pathlib import Path
from struct import iter_unpack

import httpx

ROOT = "CheyneyComputerScience/CREMA-D/1658cd342dff90010aa843eaeebd53610a08b1dc"
RAW = f"https://raw.githubusercontent.com/{ROOT}"
MEDIA = f"https://media.githubusercontent.com/media/{ROOT}"
VOTES = f"{RAW}/processedResults/tabulatedVotes.csv"
LABELS = dict(A="anger", D="disgust", F="fear", H="happy", N="neutral", S="sad")
CLIPS = (
    "1052_IEO_FEA_HI",
    "1015_IEO_NEU_XX",
    "1082_IEO_SAD_MD",
    "1048_IEO_ANG_HI",
    "1023_IEO_HAP_HI",
    "1061_IEO_DIS_HI",
)


def voice_votes(client: httpx.Client) -> dict[str, dict[str, str]]:
    # The first digit indexes presentation type. Cross-check against the
    # explicitly named VoiceVote column in the authors' separate summary.
    summary = client.get(f"{RAW}/processedResults/summaryTable.csv").raise_for_status()
    voice = {r["FileName"]: r["VoiceVote"] for r in csv.DictReader(io.StringIO(summary.text))}
    table = client.get(VOTES).raise_for_status().content
    if hashlib.sha256(table).hexdigest() != (
        "774d9d759cb5caf2542758a39eca8c0f1d2777f9987ff5d5adf8066d192f377b"
    ):
        raise ValueError("Unexpected CREMA-D vote table")
    votes = {}
    for row in csv.DictReader(io.StringIO(table.decode())):
        clip = row["fileName"]
        if clip not in CLIPS or not row[""].startswith("1"):
            continue
        label = voice[clip]
        count = int(row["numResponses"])
        if clip in votes or label != row["emoVote"] or count < 8 or int(row[label]) != count:
            raise ValueError(f"Inconsistent or non-unanimous voice votes for {clip}")
        votes[clip] = row
    if set(votes) != set(CLIPS) or {r["emoVote"] for r in votes.values()} != set(LABELS):
        raise ValueError("Expected one voice-only clip per emotion")
    return votes


def decode(mp3: bytes) -> tuple[bytes, float]:
    pcm = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-f",
            "mp3",
            "-i",
            "pipe:0",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "s16le",
            "pipe:1",
        ],
        input=mp3,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    duration = len(pcm) / 32000
    if not 0.5 < duration < 6 or max(abs(x) for (x,) in iter_unpack("<h", pcm)) < 256:
        raise ValueError("Unexpected duration or near-silent CREMA-D audio")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)
    return buf.getvalue(), duration


def build(output: Path) -> None:
    manifest = []
    outputs = {}
    with httpx.Client(follow_redirects=True, timeout=30) as client:
        votes = voice_votes(client)
        for index, clip in enumerate(CLIPS):
            # AudioMP3 was presented to listeners. AudioWAV is a separate export.
            path = f"AudioMP3/{clip}.mp3"
            pointer = client.get(f"{RAW}/{path}").raise_for_status().text.splitlines()
            source = f"{MEDIA}/{path}"
            data = client.get(source).raise_for_status().content
            digest = hashlib.sha256(data).hexdigest()
            if pointer[1:] != [f"oid sha256:{digest}", f"size {len(data)}"]:
                raise ValueError(f"Git LFS mismatch for {clip}")
            name = f"{index}.wav"
            outputs[name], seconds = decode(data)
            row = votes[clip]
            manifest.append(
                {
                    "file": name,
                    "text": "It's eleven o'clock.",
                    "emotion": LABELS[row["emoVote"]],
                    "source": source,
                    "clip": clip,
                    "source_sha256": digest,
                    "sha256": hashlib.sha256(outputs[name]).hexdigest(),
                    "duration_seconds": seconds,
                    "voice_votes": {value: int(row[key]) for key, value in LABELS.items()},
                    "votes_source": VOTES,
                    "votes_row": row[""],
                    "attribution": "Cao et al., CREMA-D (2014), doi:10.1109/TAFFC.2014.2336244",
                    "database_license": "https://opendatacommons.org/licenses/odbl/1-0/",
                    "contents_license": "https://opendatacommons.org/licenses/dbcl/1-0/",
                    "readme": f"{RAW}/README.md",
                }
            )
    output.mkdir(parents=True, exist_ok=True)
    for name, data in outputs.items():
        (output / name).write_bytes(data)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("/tmp/cfhumans"))
    build(parser.parse_args().output)
