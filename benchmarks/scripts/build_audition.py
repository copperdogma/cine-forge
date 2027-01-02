"""Build a self-contained listening room from verified receipts, with no live requests."""

import argparse
import base64
import json
import random
import struct
import tempfile
import wave
from pathlib import Path

from audio_benchmark import verified
from audio_listener import digest
from audition_session import HOME
from outlier_eval import FIX, PROMPTS, ROOT, fixtures, freeze
from voice_trial import DIRECTIONS, LINE, MODELS

from cine_forge.ai.retake_quality import assess
from cine_forge.schemas.retake_quality import ListeningOpinion
from cine_forge.services.casting import normalize_audio

RESULTS = ROOT / "benchmarks/results"
ASSETS = ROOT / "benchmarks/audition"


def read(path):
    return json.loads(path.read_text())


def media(path):
    with wave.open(str(path)) as w:
        size = w.getnframes()
        duration = size / w.getframerate()
        samples = struct.unpack(f"<{size}h", w.readframes(size))
    step = max(1, size // 110)
    peaks = [max(map(abs, samples[i : i + step])) for i in range(0, size, step)]
    return dict(
        duration=duration,
        peaks=peaks,
        src="data:audio/wav;base64," + base64.b64encode(path.read_bytes()).decode(),
    )


def opinion(model, entry, arm="pilot"):
    return dict(model=model, arm=arm, decision=entry["decision"], evidence=entry["evidence"])


def generated():
    data = read(RESULTS / "voice-trial-20270101.json")
    for model in MODELS:
        for i in (1, 2):
            files = [FIX / f"trial-{model}-{n}.wav" for n in (0, i)]
            rows = [r for r in data if r["name"].endswith(f"-diagnostic-{model}-{i}")]
            if len(rows) != 2 or any(
                r["inputs"] != [digest(f.read_bytes()) for f in files] for r in rows
            ):
                raise ValueError("Changed synthetic pair")
            reviews = [opinion(r["model"], r["verdict"]) for r in rows]
            yield dict(
                id=f"trial-{model}-{i}",
                group="Performances",
                files=files,
                line=LINE,
                brief=DIRECTIONS[i],
                axis="pitch" if i == 1 else "acting",
                truth="Independent generations with the same stock voice. No human consensus.",
                source=model,
                expected=None,
                reviews=reviews,
                judgeBrief=rows[0]["brief"],
            )


def controlled(preview):
    rows = fixtures()
    key = FIX / "panel.json"
    if freeze(rows) != read(key):
        raise ValueError("Changed controls")
    result = RESULTS / "audio-outliers-20270101.json"
    data = [] if preview else read(result)["results"]
    if not preview and read(result)["panel"] != digest(key.read_bytes()):
        raise ValueError("Changed panel")
    for row in rows:
        reviews = [opinion(r["model"], r, r["arm"]) for r in data if r["id"] == row["id"]]
        if not preview and len(reviews) != 2:
            raise ValueError("Incomplete comparison")
        brief = row["brief"].split(f'"{LINE}" ')[1].split(" Answer accept")[0]
        yield dict(
            **{**row, "brief": brief},
            line=LINE,
            group="Fault checks",
            reviews=reviews,
            source="Controlled edit of synthetic speech",
            judgeBrief=row["brief"],
        )


def archive(root):
    models = read(RESULTS / "audio-understanding-20270101.json")["models"]
    for row in verified(root):
        reviews = []
        for model, data in models.items():
            for r in data["receipts"]:
                if r["case"] == row["id"]:
                    reviews.append(opinion(model, r))
        single = row["axis"] == "emotion"
        brief = row["brief"].split("Second is the candidate. ")[-1].split(" Answer accept")[0]
        yield dict(
            **{**row, "brief": brief},
            line="It's eleven o'clock." if row["axis"] != "dialogue" else "Check the spoken words",
            group="Emotion" if single else "Listening controls",
            source="Cao et al. · CREMA-D (2014)",
            reviews=reviews,
            judgeBrief=row["brief"],
            truth="Unanimous voice-only vote."
            if single
            else "Reference answer for the specified edit.",
        )


def build(home, humans, preview=False):
    batches = (list(generated()), list(controlled(preview)), list(archive(humans)))
    render_room(home, batches, {**PROMPTS, "pilot": PROMPTS["original"]})


def render_room(home, batches, prompts, *, blind_first=False):
    rng = random.Random(75091 if blind_first else 73091)
    clips = {}
    items = []
    with tempfile.TemporaryDirectory() as tmp:
        for batch in batches:
            rng.shuffle(batch)
            batch.sort(key=lambda r: r["axis"] == "emotion")
            for row in batch:
                files = row.pop("files")
                paths = []
                row["audio"] = []
                for f in files:
                    sha = digest(f.read_bytes())
                    normalized = Path(tmp) / (sha + ".wav")
                    if sha not in clips:
                        clips[sha] = media(f)
                        normalize_audio(f.read_bytes(), normalized)
                    paths.append(normalized)
                    row["audio"].append(sha)
                rng.shuffle(row["reviews"])
                for r in row["reviews"]:
                    r["id"] = digest(json.dumps(r, sort_keys=True).encode())[:16]
                if len(paths) == 2:
                    opinions = [
                        ListeningOpinion(**{k: r[k] for k in ("model", "decision", "evidence")})
                        for r in row["reviews"]
                    ]
                    row["qc"] = assess(
                        *paths, pitch_step=2 if row["axis"] == "pitch" else None, judgments=opinions
                    ).model_dump(mode="json", exclude={"judgments"})
                items.append(row)
    panel = digest(json.dumps(items, sort_keys=True).encode())
    key = dict(panel=panel, cases={r["id"]: [v["id"] for v in r["reviews"]] for r in items})
    if blind_first:
        key["blindFirst"] = True
    home.mkdir(exist_ok=True, parents=True)
    if (home / "key.json").exists() and read(home / "key.json") != key:
        raise ValueError("Use a separate directory for changed material")
    payload = dict(panel=panel, items=items, clips=clips, prompts=prompts, blindFirst=blind_first)
    html = (
        (ASSETS / "index.html").read_text().replace("/*STYLE*/", (ASSETS / "style.css").read_text())
    )
    html = html.replace("/*SCRIPT*/", (ASSETS / "app.js").read_text())
    (home / "index.html").write_text(
        html.replace("/*DATA*/", json.dumps(payload).replace("<", "\\u003c"))
    )
    (home / "key.json").write_text(json.dumps(key))
    (home / "cases.json").write_text(json.dumps(items, indent=2))
    print(len(items), len(clips), panel)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", default=HOME, type=Path)
    parser.add_argument("--humans", default=Path("/tmp/cfhumans"), type=Path)
    parser.add_argument("--preview", action="store_true")
    a = parser.parse_args()
    build(a.home, a.humans, a.preview)
