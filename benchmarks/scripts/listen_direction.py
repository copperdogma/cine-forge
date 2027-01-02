"""Serial attempt 075 with offline replay. No director judgments in inference."""

import argparse
import fcntl
import json
from unittest.mock import patch

import audio_listener as api
from direction_takes import CACHE, OUT, PANEL, RESULT, take
from director_listening import MODELS, PROMPTS


def inputs():
    panel = json.loads(PANEL.read_text())
    if tuple(panel["models"]) != MODELS or panel["prompt"] != PROMPTS["revised"]:
        raise ValueError("Changed prompt or models")
    rows = panel["cases"]
    if len(rows) != 24 or {r["id"] for r in rows} != {f"take-{i + 1:02}" for i in range(24)}:
        raise ValueError("Panel coverage")
    for i, r in enumerate(rows):
        files = [CACHE / f"{r['id']}-{j}.wav" for j in (0, 1)]
        if [api.digest(f.read_bytes()) for f in files] != r["hashes"]:
            raise ValueError("Changed recording")
        brief = f"First is the reference. Second is the retake. Line: {r['line']} {r['brief']}"
        for model in MODELS[:: (-1 if i % 2 else 1)]:
            api.prepare(model, files, brief)
            yield r, model, files, brief


def listen(r, model, files, brief, live):
    name = r["id"]
    path = OUT / f"{model}-{name}.json"
    if live and not path.exists():
        api.listen(model, name, files, brief)
    data = json.loads(path.read_text())
    v = api.verify_receipt(data, model, files, brief)
    if v.decision not in ("accept", "reject", "unsure"):
        raise ValueError("Out of scope verdict")
    raw = data["raw"]
    return dict(
        id=name,
        axis=r["axis"],
        model=model,
        request_hash=data["request_hash"],
        receipt=api.digest(path.read_bytes()),
        response_id=raw.get("responseId", raw.get("id")),
        cost=data["exposure"],
        seconds=data["seconds"],
        usage=raw.get("usage", raw.get("usageMetadata")),
        **v.model_dump(),
    )


def generation(i, j):
    wav = take(i, j)
    path = OUT / f"{wav.stem}-line{i}.json"
    d = json.loads(path.read_text())
    raw = d["raw"]
    return dict(
        line=i,
        take=j,
        model=d["model"],
        seconds=d["seconds"],
        cost=d["exposure"],
        sha256=d["sha256"],
        receipt=api.digest(path.read_bytes()),
        response_id=raw.get("id"),
        usage=raw["usage"],
    )


def run(live):
    takes = [generation(i, j) for i in range(4) for j in range(3)]
    jobs = list(inputs())
    results = []
    for job in jobs:
        entry = listen(*job, live)
        results.append(entry)
        print(entry["id"], entry["model"], "verified", flush=True)
    ids = {d["response_id"] for d in results}
    if len(ids) != 48 or not all(ids) or sum(d["cost"] for d in takes + results) > 5:
        raise ValueError("Identity or cost failure")
    data = (
        json.dumps(
            dict(panel=api.digest(PANEL.read_bytes()), generations=takes, results=results), indent=2
        )
        + "\n"
    )
    if not RESULT.exists():
        RESULT.write_text(data)
    if RESULT.read_text() != data:
        raise ValueError("Report drift")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    with (OUT / "lock").open("w") as lock, patch.multiple(api, OUT=OUT, RULE=PROMPTS["revised"]):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args.live)
