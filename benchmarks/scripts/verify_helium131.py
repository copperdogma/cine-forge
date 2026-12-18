"""Recheck saved receipts without inference."""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal as D
from pathlib import Path

assert __debug__
root = Path(__file__).resolve().parents[2]
f, s = [root / f"output/evals/helium-{x}-20261218" for x in ("frames", "script")]


def read(p):
    return json.loads(p.read_text())


def producing_sources():
    patch = "".join(
        read(root / "docs/evals/evidence/scout-131-helium/restore-producing-source.json")
    )
    with tempfile.TemporaryDirectory() as directory:
        files = {}
        for line in patch.splitlines():
            if line.startswith("--- a/"):
                relative = Path(line[6:])
                assert relative.parts[:2] in (
                    ("benchmarks", "providers"),
                    ("benchmarks", "scripts"),
                )
                assert ".." not in relative.parts
                target = Path(directory) / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(root / relative, target)
                files[root / relative] = target
        subprocess.run(["git", "apply", "-"], input=patch.encode(), cwd=directory, check=True)
        return {key: path.read_bytes() for key, path in files.items()}


originals = producing_sources()


def record(p):
    data = originals[p] if p in originals else p.read_bytes()
    return dict(
        path=str(p.relative_to(root)),
        bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
    )


for item in read(f / "preflight.json")["files"] + read(s / "matrix.json")["files"]:
    assert item == record(root / item["path"])
frames = {}
for a in ["helium", "sol", "luna"]:
    key = "vfp_active_001-" + a
    row = read(f / (key + "-subject.json"))
    review = read(f / (key + "-opus.json"))
    frames[a] = dict(
        structure=row["structural"],
        review=review,
        combined=(row["structural"]["score"] + review["score"]) / 2,
        answer=json.loads(row["response"]["output"]),
    )
script = read(s / "script-first-case.json")
assert len(read(f / "ledger.json")) == 6
assert all(x["state"] == "settled" for x in read(f / "ledger.json"))
assert script["combined"] == 0.80995 and frames["helium"]["combined"] == 0.59005
for raw in [read(f / "vfp_active_001-helium-raw.json"), read(s / "answer.json")]:
    assert raw["modelVersion"] == "gemini-helium" and raw["candidates"][0]["finishReason"] == "STOP"
    u = raw["usageMetadata"]
    assert u["totalTokenCount"] == u["promptTokenCount"] + u["candidatesTokenCount"] + u.get(
        "thoughtsTokenCount", 0
    )
ledger = read(f / "ledger.json")
for a, row in [
    ("helium", read(s / "script-ledger.json")),
    ("opus", read(s / "script-review-ledger.json")["script-helium-opus"]),
]:
    assert D(row["unknown_usd"]) == 0
    ledger.append(dict(arm=a, name="script-" + a, usd=row["settled_usd"]))
subjects = sum(D(x["usd"]) for x in ledger if x["arm"] != "opus")
review = sum(D(x["usd"]) for x in ledger if x["arm"] == "opus")
assert subjects + review < 11
print(subjects, review, subjects + review)
files = [p for d in [f, s] for p in d.rglob("*.json")] + list(
    root.glob("benchmarks/scripts/helium_*.py")
)
result = dict(frames=frames, script=script, ledger=ledger, files=[record(p) for p in sorted(files)])
dest = root / "docs/evals/evidence/scout-131-helium/manifest.json"
if sys.argv[1:] == ["freeze"] and not dest.exists():
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
assert read(dest) == result
