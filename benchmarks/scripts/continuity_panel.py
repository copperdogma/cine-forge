"""Apply the 079 screen to eight independently generated stock readings in a new directory."""

import argparse
import fcntl
import json
from pathlib import Path
from unittest.mock import patch

import cast079 as cast
import listen079 as listen
from pydantic import BaseModel, ConfigDict, Field


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    model: str = Field(min_length=1)
    voices: list[str] = Field(min_length=2, max_length=2)
    request_ids: list[str] = Field(min_length=8, max_length=8)
    generation_cost_usd: float = Field(ge=0, lt=5)
    generation_config: str = Field(min_length=1)


def freeze(path, data):
    content = json.dumps(data, indent=2, sort_keys=True) + "\n"
    if not path.exists():
        with path.open("x") as f:
            f.write(content)
    if path.read_text() != content:
        raise ValueError("Panel changed. Use a fresh directory for new material.")


def prepare(folder):
    meta = Source.model_validate_json((folder / "source.json").read_bytes())
    if (
        len(set(meta.voices)) != 2
        or len(set(meta.request_ids)) != 8
        or not all(s.strip() for s in meta.voices + meta.request_ids)
    ):
        raise ValueError("Provide distinct voices and request IDs")
    contract = json.loads((cast.FIX / "listen079.json").read_text())
    if (
        contract["judges"] != list(listen.JUDGES)
        or contract["prompt"] != listen.RULE
        or contract["brief"] != listen.BRIEF
        or contract["schema"] != listen.Review.model_json_schema()
    ):
        raise ValueError("Listening contract drift")
    files = [[folder / f"{role}-{j}.wav" for j in range(4)] for role in range(2)]
    hashes = {p.name: cast.api.digest(p.read_bytes()) for group in files for p in group}
    freeze(folder / "frozen.json", dict(source=meta.model_dump(), hashes=hashes, contract=contract))
    normalized = []
    for group in files:
        paths = []
        for p in group:
            dest = folder / ("matched-" + p.name)
            cast.scale(cast.audio(p.read_bytes()), dest, -26)
            listen.validate_generated_wav(dest)
            paths.append(dest)
        normalized.append(paths)
    return meta, normalized


def run(folder, live):
    meta, files = prepare(folder)
    ledger = folder / "receipts"
    ledger.mkdir(exist_ok=True)
    with (
        (ledger / "lock").open("w") as lock,
        patch.object(cast.api, "OUT", ledger),
        patch.object(listen.it, "OUT", ledger),
    ):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        freeze(ledger / "generation.json", dict(exposure=meta.generation_cost_usd))
        outcomes = []
        for role, group in enumerate(files):
            reviews = listen.review(f"candidate-{role}", group, live)
            outcomes.append(
                dict(
                    decision=listen.decision(reviews, role),
                    reviews=reviews,
                    exact_repeat=group[0].read_bytes() == group[-1].read_bytes(),
                )
            )
        result = dict(
            model=meta.model,
            roles=outcomes,
            continuity=all(r["decision"]["continuity"] for r in outcomes),
            ready=all(r["decision"]["ready"] for r in outcomes),
        )
        freeze(folder / "score.json", result)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--live", action="store_true", help="Send the eight stock clips to both listeners."
    )
    parser.add_argument("--check", action="store_true", help="Only bind and normalize local audio.")
    args = parser.parse_args()
    if args.check:
        print(prepare(args.folder)[0].model)
    else:
        print(json.dumps(run(args.folder, args.live), indent=2))
