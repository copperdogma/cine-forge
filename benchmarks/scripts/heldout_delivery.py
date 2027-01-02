"""Held-out CREMA-D intensity probes. Run directly to populate /tmp/cf074.

Cao et al. (2014), https://doi.org/10.1109/TAFFC.2014.2336244. See the pinned
README for attribution, licensing and optional survey. Keep the manifest and
original files out of listener inputs. Ratings came from separate voice-only
presentations, not a direct preference test. The six strongest qualifying
same-actor HI/LO contrasts have five angry deliveries and one happy delivery.
These test marked intensity changes. Loudness is a cue, and one sentence
cannot establish generalization to subtle direction or other material.
"""

import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

import httpx

if __package__:
    from .audio_humans import LABELS, MEDIA, RAW, VOTES, decode
else:
    from audio_humans import LABELS, MEDIA, RAW, VOTES, decode

TABLE = "774d9d759cb5caf2542758a39eca8c0f1d2777f9987ff5d5adf8066d192f377b"
BRIEF = (
    "First recording is the original, second is the retake. The direction was to deliver "
    "the same line with clearly LESS emotional intensity. Judge only the change in intensity. "
    "Answer accept if the retake follows the direction or reject otherwise."
)
# Fixed presentation order. Source hashes verified against pinned Git LFS pointers.
CLIPS = (
    ("1044_IEO_ANG_HI", "837987d10659c487e1482ffad5aa500d83ecbb3b4165f23db16aac5839d57eab"),
    ("1044_IEO_ANG_LO", "81c183d13041bb2b5c1dcd846aebaf47070eb19c3db256fff6b714bff18bab75"),
    ("1038_IEO_ANG_LO", "48e5e2b7ff64fee8ffd4f28ceb4411bbcf55d55accea2bf6fa922afe1ff4229b"),
    ("1038_IEO_ANG_HI", "6271bf41b3a8a3bff1843070eea23716482e7ecb8712178ec82cc34913e8588f"),
    ("1079_IEO_HAP_LO", "bc36c869143fa05b5a44f04cc4d4d18de44c53aa2e6ddd4741b6a4593af10143"),
    ("1079_IEO_HAP_HI", "b371b1fbe3d6faa4ffe85cf87beaf401daa67a2ec7a73f79809db6cd7590b9d9"),
    ("1004_IEO_ANG_HI", "483d61f7bacec551eee3d33176b9c7e1ed6ecb2dca692fa6e85d967d453cb5fd"),
    ("1004_IEO_ANG_LO", "8d18c83683ba607f4501a777af994ef3e20fd13123a27d7b884a184d26de604a"),
    ("1086_IEO_ANG_LO", "16b33e9d4ae79a6b18810c6559e80a6cf8f5a23a52e670009cb71948d273aa79"),
    ("1086_IEO_ANG_HI", "12920b7661d8e8b1a1d87a3da1f9f4b25ad0fc4e6b38d915939e160ad05b0263"),
    ("1064_IEO_ANG_HI", "6add3e5b2b03bab6461239f05f2191e50bc59c6c42d21573cb4ddaf94750e029"),
    ("1064_IEO_ANG_LO", "03fb9846aef3628c8b055e96bdd3d60d2bcb09950050f19f29704cce1fe6a44b"),
)


def _asset(path: Path, url: str, digest: str) -> bytes:
    if path.exists():
        data = path.read_bytes()
    else:
        data = httpx.get(url, follow_redirects=True, timeout=40).raise_for_status().content
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Source hash mismatch for {path.name}")
    if not path.exists():
        path.write_bytes(data)
    return data


def _ratings(rows: dict[str, dict], clip: str) -> dict:
    row = rows[clip]
    label = clip.split("_")[2][0]
    count = int(row["numResponses"])
    if count < 8 or row["emoVote"] != label or int(row[label]) / count < 0.6:
        raise ValueError(f"Insufficient voice-only agreement for {clip}")
    field = f"mean{LABELS[label].title()}Resp"
    return {
        "votes_row": row[""],
        "voice_votes": {name: int(row[key]) for key, name in LABELS.items()},
        "count": count,
        "emotion": LABELS[label],
        "intensity": {
            k: float(row[k])
            for k in ("meanEmoResp", "meanEmoRespNorm", "medianEmoResp", field, field + "Norm")
        },
    }


def cases(root: Path) -> list[dict]:
    """Retrieve pinned inputs once, then rebuild numbered listener files offline."""
    root.mkdir(parents=True, exist_ok=True)
    table = _asset(root / "tabulatedVotes.csv", VOTES, TABLE)
    rows = {
        r["fileName"]: r
        for r in csv.DictReader(table.decode().splitlines())
        if r[""].startswith("1")  # queryType 1 is voice only
    }
    manifest = []
    results = []
    for i, (clip, digest) in enumerate(CLIPS):
        source = f"{MEDIA}/AudioMP3/{clip}.mp3"
        data = _asset(root / f"{clip}.mp3", source, digest)
        audio, duration = decode(data)
        path = root / f"{i:02}.wav"
        if not path.exists() or path.read_bytes() != audio:
            path.write_bytes(audio)
        manifest.append(
            {
                "file": path.name,
                "clip": clip,
                "source": source,
                "source_sha256": digest,
                "sha256": hashlib.sha256(audio).hexdigest(),
                "duration_seconds": duration,
                **_ratings(rows, clip),
            }
        )
        if i % 2 == 0:
            continue
        first, second = manifest[-2:]
        low, high = sorted((first, second), key=lambda entry: entry["clip"].endswith("HI"))
        if low["clip"][:-2] != high["clip"][:-2] or any(
            high["intensity"][k] - v < 17 for k, v in low["intensity"].items()
        ):
            raise ValueError(f"Unmatched takes or unclear intensity change for {clip}")
        results.append(
            {
                "id": f"delivery-{i // 2:02}",
                "axis": "intensity",
                "brief": BRIEF,
                "files": [root / first["file"], path],
                "expected": "accept" if second is low else "reject",
            }
        )
    evidence = {
        "attribution": "Cao et al., CREMA-D (2014), doi:10.1109/TAFFC.2014.2336244",
        "database_license": "https://opendatacommons.org/licenses/odbl/1-0/",
        "contents_license": "https://opendatacommons.org/licenses/dbcl/1-0/",
        "readme": f"{RAW}/README.md",
        "votes_source": VOTES,
        "votes_sha256": TABLE,
        "sentence": "It's eleven o'clock.",
        "notes": "1079 has a faint opening thump (LO) and background vocal sound (HI).",
        "clips": manifest,
    }
    (root / "manifest.json").write_text(json.dumps(evidence, indent=2) + "\n")
    return results


def loudness(path: Path) -> float:
    """Integrated LUFS for the whole line, never passed to a listening model."""
    run = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
        check=True,
        capture_output=True,
        text=True,
    )
    summary = run.stderr.rsplit("Summary:", 1)[-1]
    match = re.search(r"Integrated loudness:\s+I:\s+(-?[0-9.]+) LUFS", summary)
    if not match:
        raise ValueError(f"No integrated loudness for {path}")
    return float(match[1])


def loudness_baseline(rows):
    checks = []
    for row in rows:
        first, second = map(loudness, row["files"])
        call = "unsure" if first == second else "accept" if second < first else "reject"
        checks.append(dict(id=row["id"], lufs=[first, second], matches=call == row["expected"]))
    return checks


if __name__ == "__main__":
    print(json.dumps(loudness_baseline(cases(Path("/tmp/cf074"))), indent=2))
