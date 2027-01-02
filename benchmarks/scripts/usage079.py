"""Collect read-only OpenRouter billing records independently of generator responses."""

import json

import httpx
from routes079 import BASE, SLUGS, cast

from cine_forge.env import require_env


def collect():
    folder = cast.OUT / "billing"
    folder.mkdir(exist_ok=True)
    with httpx.Client(
        headers={"Authorization": "Bearer " + require_env("OPENROUTER_API_KEY")}, timeout=20
    ) as client:
        for model in SLUGS:
            for role in range(2):
                for j in range(4):
                    name = cast.name(model, role, j) + ".json"
                    p = cast.OUT / name
                    dest = folder / name
                    if not p.exists() or dest.exists():
                        continue
                    key = json.loads(p.read_text()).get("meta", {}).get("response_id")
                    if not key:
                        continue
                    r = client.get(BASE + "generation", params={"id": key})
                    if r.status_code == 404:
                        print("Billing record pending", name)
                        continue
                    r.raise_for_status()
                    d = r.json()["data"]
                    if d["id"] != key or not 0 <= d["total_cost"] <= 0.04:
                        raise ValueError("Billing verification")
                    fields = [
                        "id",
                        "model",
                        "provider_name",
                        "total_cost",
                        "usage",
                        "native_tokens_prompt",
                        "tokens_prompt",
                        "tokens_completion",
                        "native_tokens_completion",
                        "generation_time",
                        "latency",
                    ]
                    with dest.open("x") as f:
                        json.dump({k: d.get(k) for k in fields}, f)
            print(model, flush=True)


if __name__ == "__main__":
    collect()
