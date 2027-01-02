"""Audit autonomous choices without disclosing their positions or counting them as wins."""

import json
from statistics import mean

from iteration076 import FIX, MEDIA, NEON, RESULT, api, select


def check(row, brief):
    if any(row[k] != brief[k] for k in ("line", "brief")) or sorted(row["order"]) != [0, 1, 2]:
        raise ValueError("Scene mismatch")
    if any(len(row[k]) != 3 for k in ("voices", "reviews", "hashes")):
        raise ValueError("Incomplete generation")
    if row["pick"]["model"] != NEON or row["pick"]["position"] not in (1, 2, 3):
        raise ValueError("Invalid selector")
    preferred = row["order"][row["pick"]["position"] - 1]
    if select(row["reviews"], preferred) != row["selected"]:
        raise ValueError("Winner drift")
    for j, voice in enumerate(row["voices"]):
        note = "" if j == 0 else " Acting note: " + row["reviews"][j - 1]["instruction"]
        if (
            voice["direction"] != brief["brief"] + note
            or voice["model"] != row["voices"][0]["model"]
        ):
            raise ValueError("Broken revision chain")
        if row["reviews"][j]["model"] != api.ASTRA:
            raise ValueError("Wrong critic")
        if api.digest((MEDIA / f"{row['id']}-{j}.wav").read_bytes()) != row["hashes"][j]:
            raise ValueError("Audio drift")


def audit():
    key = FIX / "iteration076.json"
    data = json.loads(RESULT.read_text())
    if data["panel"] != api.digest(key.read_bytes()):
        raise ValueError("Frozen panel mismatch")
    rows = data["cases"]
    if [r["id"] for r in rows] != [f"scene-{i + 1:02}" for i in range(8)]:
        raise ValueError("Incomplete panel")
    for row, brief in zip(rows, json.loads(key.read_text())["cases"], strict=True):
        check(row, brief)
    calls = [[*r["voices"], *r["reviews"], r["pick"]] for r in rows]
    receipts = [c for group in calls for c in group]
    ids = [c["response_id"] for c in receipts if c["response_id"]]
    if (
        len(set(ids)) != 44
        or len(ids) != 44
        or len({c["receipt"] for c in receipts}) != 56
        or any(not c["usage"] or c["cost"] <= 0 or c["seconds"] <= 0 for c in receipts)
    ):
        raise ValueError("Bad provenance")
    return dict(
        scenes=len(rows),
        requests=len(receipts),
        changed=sum(r["selected"] != 0 for r in rows),
        no_accepted_take=sum(all(x["decision"] != "accept" for x in r["reviews"]) for r in rows),
        cost=sum(c["cost"] for c in receipts),
        seconds=mean(c["seconds"] for c in receipts),
        initial_cost=sum(r["voices"][0]["cost"] for r in rows),
        human_verdict="Use iteration_room.py score after blind listening",
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
