"""Local, counterbalanced A/B iteration trial. Keep the answer key on loopback."""

import argparse
import base64
import io
import json
import os
import random
import wave
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Literal

from audio_listener import digest
from audition_session import Strict
from pydantic import Field, ValidationError

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / "output/evals/director-audition076"
ASSETS = ROOT / "benchmarks/iteration"
FIX = ROOT / "benchmarks/fixtures/iteration076"
REPORT = ROOT / "benchmarks/results/iteration076.json"
AXES = ("direction", "acting", "overall")
Choice = Literal["A", "B", "tie"]


class Rating(Strict):
    direction: Choice | None = None
    acting: Choice | None = None
    overall: Choice | Literal["neither"] | None = None
    note: str = Field(default="", max_length=3000)


class ThreeRating(Strict):
    overall: Literal["A", "B", "C", "none"] | None = None
    note: str = Field(default="", max_length=3000)


class Session(Strict):
    panel: str
    revision: int = Field(ge=0)
    current: str
    revealed_at: int | None = Field(default=None, gt=0)
    ratings: dict[str, Rating]


class ThreeSession(Session):
    ratings: dict[str, ThreeRating]


def model(key):
    return ThreeSession if key.get("three") else Session


def audio(data):
    """Copy only mono PCM, stripping all provider-specific RIFF chunks."""
    buffer = io.BytesIO()
    with wave.open(io.BytesIO(data)) as wav, wave.open(buffer, "wb") as cleaned:
        frames = wav.getnframes()
        if (
            wav.getnchannels() != 1
            or wav.getsampwidth() != 2
            or not 0 < frames <= wav.getframerate() * 16
        ):
            raise ValueError("Unsupported WAV")
        pcm = wav.readframes(frames)
        if len(pcm) != 2 * frames:
            raise ValueError("Incomplete WAV")
        cleaned.setparams((1, 2, wav.getframerate(), 0, "NONE", "not compressed"))
        cleaned.writeframes(pcm)
    return "data:audio/wav;base64," + base64.b64encode(buffer.getvalue()).decode()


def assign(rows):
    if len(rows) != 8 or len({r["id"] for r in rows}) != 8:
        raise ValueError("Expected eight unique pairs")
    rng = random.SystemRandom()
    ordered = list(rows)
    rng.shuffle(ordered)
    arms = {}
    start = rng.randrange(2)
    # Balance both the changed subset and the entire presentation.
    for change in [True, False]:
        for r in rng.sample(ordered, len(ordered)):
            if bool(r["selected"]) == change:
                arms[r["id"]] = "AB"[(start + len(arms)) % 2]
    return {
        str(i): dict(id=r["id"], pick=arms[r["id"]], selected=r["selected"])
        for i, r in enumerate(ordered, 1)
    }


def build(home, report=REPORT, fixtures=FIX):
    rows = json.loads(report.read_text())["cases"]
    by_id = {r["id"]: r for r in rows}
    key_file = home / "key.json"
    order = json.loads(key_file.read_text())["cases"] if key_file.exists() else assign(rows)
    items = []
    for name, arm in order.items():
        r = by_id[arm["id"]]
        if (
            Path(r["id"]).name != r["id"]
            or type(r["selected"]) is not int
            or r["selected"] not in range(3)
            or r["selected"] != arm["selected"]
        ):
            raise ValueError("Invalid selection")
        files = [(fixtures / f"{r['id']}-{i}.wav").read_bytes() for i in range(3)]
        if [digest(b) for b in files] != r["hashes"]:
            raise ValueError("Changed audio")
        clips = {k: audio(files[r["selected"] if arm["pick"] == k else 0]) for k in "AB"}
        items.append(dict(id=name, line=r["line"], brief=r["brief"], clips=clips))
    return publish(home, report, order, items)


def publish(home, report, order, items, three=False):
    key_file = home / "key.json"
    panel = digest(json.dumps([digest(report.read_bytes()), order, items], sort_keys=True).encode())
    key = dict(panel=panel, cases=order)
    if three:
        key["three"] = True
    home.mkdir(parents=True, exist_ok=True)
    if not key_file.exists():
        with key_file.open("x") as out:
            json.dump(key, out)
    if key != json.loads(key_file.read_text()):
        raise ValueError("Different panel. Use a fresh home.")
    html = (ASSETS / "index.html").read_text()
    css = (ROOT / "benchmarks/audition/style.css").read_text() + (ASSETS / "style.css").read_text()
    html = html.replace("/*STYLE*/", css).replace("/*SCRIPT*/", (ASSETS / "app.js").read_text())
    public = json.dumps(dict(panel=panel, items=items, three=three)).replace("<", "\\u003c")
    (home / "index.html").write_text(html.replace("/*DATA*/", public))
    return key


def current(home, key):
    files = sorted(home.glob("rating-????????.json"))
    if not files:
        return model(key)(
            panel=key["panel"], revision=0, current=next(iter(key["cases"])), ratings={}
        )
    data = model(key).model_validate_json(files[-1].read_bytes())
    if data.panel != key["panel"]:
        raise ValueError("Wrong panel")
    return data


def complete(session, key):
    axes = ("overall",) if key.get("three") else AXES
    return session.ratings.keys() == key["cases"].keys() and all(
        getattr(r, k) for r in session.ratings.values() for k in axes
    )


def save(home, key, draft, reveal=False):
    old = current(home, key)
    if (
        draft.revision != old.revision
        or draft.panel != old.panel
        or draft.revealed_at != old.revealed_at
        or draft.current not in key["cases"]
        or not old.ratings.keys() <= draft.ratings.keys() <= key["cases"].keys()
    ):
        raise ValueError("Stale or invalid session")
    if (reveal or old.revealed_at) and not complete(draft, key):
        raise ValueError("Rate every comparison first")
    rev = old.revision + 1
    new = draft.model_copy(
        update=dict(revision=rev, revealed_at=old.revealed_at or (rev if reveal else None))
    )
    tmp = home / f".pending-{os.getpid()}"
    tmp.write_text(new.model_dump_json(indent=2))
    try:
        os.link(tmp, home / f"rating-{rev:08}.json")
    finally:
        tmp.unlink(missing_ok=True)
    return new


def score(session, key):
    if session.panel != key["panel"] or not complete(session, key):
        raise ValueError("Incomplete or invalid ratings")
    if key.get("three"):
        return score_three(session, key)
    counts = {axis: Counter(wins=0, losses=0, ties=0, neither=0, unchanged=0) for axis in AXES}
    pairs = {}
    for k, arm in key["cases"].items():
        outcomes = {}
        for axis in AXES:
            call = getattr(session.ratings[k], axis)
            if arm["selected"] == 0:
                outcome = "unchanged"
            elif call in ("tie", "neither"):
                outcome = "ties" if call == "tie" else "neither"
            else:
                outcome = "wins" if call == arm["pick"] else "losses"
            counts[axis][outcome] += 1
            outcomes[axis] = outcome
        pairs[k] = dict(**arm, outcomes=outcomes)
    return dict(revision=session.revision, counts=counts, pairs=pairs)


def score_three(session, key):
    counts = Counter(rejected=0, matched=0, alternate=0)
    pairs = {}
    for k, arm in key["cases"].items():
        chosen = session.ratings[k].overall
        pick = arm["order"].index(arm["selected"])
        system = "ABC"[pick]
        outcome = "rejected" if chosen == "none" else "matched" if chosen == system else "alternate"
        counts[outcome] += 1
        pairs[k] = dict(**arm, pick=system, choice=chosen, outcome=outcome)
    return dict(revision=session.revision, counts=counts, pairs=pairs)


def summary(home, key, session):
    latest = score(session, key)
    if not session.revealed_at:
        return dict(blind=latest, latest=latest)
    blind = model(key).model_validate_json(
        (home / f"rating-{session.revealed_at:08}.json").read_bytes()
    )
    return dict(blind=score(blind, key), latest=latest)


def serve(home, port):
    key = json.loads((home / "key.json").read_text())
    origin = f"http://127.0.0.1:{port}"

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, data, mime="application/json"):
            raw = data if isinstance(data, bytes) else json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def ratings(self, session):
            result = summary(home, key, session) if session.revealed_at else None
            return self.reply(200, dict(session=session.model_dump(), result=result))

        def do_GET(self):
            if self.headers.get("Host") != origin[7:]:
                return self.reply(403, {})
            if self.path == "/":
                return self.reply(
                    200, (home / "index.html").read_bytes(), "text/html; charset=utf-8"
                )
            if self.path == "/ratings":
                return self.ratings(current(home, key))
            if self.path == "/favicon.ico":
                return self.reply(204, b"")
            self.reply(404, {})

        def do_POST(self):
            if (
                self.headers.get("Host") != origin[7:]
                or self.headers.get("Origin") != origin
                or self.headers.get_content_type() != "application/json"
                or self.path not in ("/ratings", "/reveal")
            ):
                return self.reply(403, {})
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size < 200000:
                    return self.reply(413, {})
                draft = model(key).model_validate_json(self.rfile.read(size))
                updated = save(home, key, draft, self.path == "/reveal")
            except ValidationError:
                return self.reply(422, {})
            except (ValueError, FileExistsError):
                return self.reply(409, {})
            self.ratings(updated)

    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print(origin, flush=True)
        server.serve_forever()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("build", "serve", "score"))
    cli.add_argument("--home", type=Path, default=HOME)
    cli.add_argument("--port", type=int, default=8802)
    args = cli.parse_args()
    if args.action == "build":
        print(build(args.home)["panel"])
    elif args.action == "serve":
        serve(args.home, args.port)
    else:
        key = json.loads((args.home / "key.json").read_text())
        print(json.dumps(summary(args.home, key, current(args.home, key)), indent=2))
