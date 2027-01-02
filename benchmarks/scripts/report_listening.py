"""Reconcile native receipts with the frozen recordings. Never calls a provider."""

import json
from pathlib import Path
from statistics import mean

from audio_benchmark import KEY, score, verified
from audio_listener import OUT, RATES, digest, parse

REPORT = KEY.parents[1] / "results/audio-understanding-20270101.json"


def report(model, rows):
    answers = {}
    receipts = []
    for case in ["native", "parity", *(row["id"] for row in rows)]:
        path = OUT / f"{model}-{case}.json"
        if not path.exists():
            raise ValueError(f"Missing attempt {path}")
        data = json.loads(path.read_text())
        raw = data["raw"]
        if case in {"native", "parity"}:
            inputs = [digest((OUT / "probe.wav").read_bytes())]
        else:
            row = next(r for r in rows if r["id"] == case)
            if row["brief"] != data["brief"]:
                raise ValueError("Brief mismatch")
            inputs = [digest(p.read_bytes()) for p in row["files"]]
        if data["inputs"] != inputs or model != data["model"] or data["status"] != 200:
            raise ValueError("Attempt mismatch")
        entry = dict(
            case=case,
            request=data["request_hash"],
            receipt=digest(path.read_bytes()),
            seconds=data["seconds"],
            response_id=raw.get("responseId", raw.get("id")),
            model=raw.get("modelVersion", raw.get("model")),
            usage=raw.get("usageMetadata", raw.get("usage")),
        )
        receipts.append(entry)
        if "verdict" not in data:
            if model != "gpt-audio-1.5" or entry["model"] != model or case != "native":
                raise ValueError("Unexpected incomplete arm")
            entry["contract_error"] = raw["choices"][0]["message"]["content"]
            usage = entry["usage"]
            details = usage["prompt_tokens_details"]
            entry["cost"] = (
                details["audio_tokens"] * 32
                + details["text_tokens"] * 2.5
                + usage["completion_tokens"] * 10
            ) / 1e6
            break
        verdict, cost = parse(model, raw)
        if verdict.model_dump() != data["verdict"] or cost != data["exposure"]:
            raise ValueError("Stored answer or usage mismatch")
        entry.update(cost=cost, **verdict.model_dump())
        if case not in {"native", "parity"}:
            answers[case] = verdict.decision
    if len(set(r["response_id"] for r in receipts)) != len(receipts):
        raise ValueError("Duplicate provider receipt")
    return dict(
        metrics=score(rows, answers) if answers else None,
        mean_seconds=mean(r["seconds"] for r in (receipts[2:] or receipts)),
        cost=sum(r["cost"] for r in receipts),
        receipts=receipts,
    )


if __name__ == "__main__":
    rows = verified(Path("/tmp/cfhumans"))
    result = {model: report(model, rows) for model in RATES}
    data = dict(
        base="d015c1854dae780578e8abe4d947969bc97702fb",
        freeze=json.loads((OUT / "pilot.freeze").read_text()),
        models=result,
    )
    REPORT.write_text(json.dumps(data, indent=2) + "\n")
    for model, entry in result.items():
        print(model, entry["metrics"], entry["cost"], entry["mean_seconds"])
