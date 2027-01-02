"""Single-pass blind character listening. Local snapshots preserve the first full reveal."""

import argparse
import base64
import io
import json
import os
import random
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Literal

from audition_session import Strict
from iteration_room import ROOT, digest
from pydantic import Field, ValidationError

HOME = ROOT / "output/evals/director-audition080"
REPORT = ROOT / "benchmarks/results/continuity080.json"
ASSETS = ROOT / "benchmarks/room080"
AXES = ("voice", "personality", "profile", "acting", "integrity")
GROUPS = ("fresh", "calibration")
Decision = Literal["accept", "reject", "unsure"]


class Rating(Strict):
    voice: Decision | None = None
    personality: Decision | None = None
    profile: Literal["reserved", "open", "unclear"] | None = None
    acting: Decision | None = None
    integrity: Decision | None = None
    action: Literal["keep", "try", "reject"] | None = None
    note: str = Field(default="", max_length=3000)


class Session(Strict):
    panel: str
    revision: int = Field(ge=0)
    current: str
    revealed: bool
    ratings: dict[str, Rating]


def audio(data):
    """Copy only mono PCM, stripping all provider-specific RIFF chunks."""
    buffer = io.BytesIO()
    with wave.open(io.BytesIO(data)) as wav, wave.open(buffer, "wb") as cleaned:
        frames = wav.getnframes()
        if (
            wav.getnchannels() != 1
            or wav.getsampwidth() != 2
            or not 0 < frames <= wav.getframerate() * 30
        ):
            raise ValueError("Unsupported WAV")
        pcm = wav.readframes(frames)
        if len(pcm) != 2 * frames:
            raise ValueError("Incomplete WAV")
        cleaned.setparams((1, 2, wav.getframerate(), 0, "NONE", "not compressed"))
        cleaned.writeframes(pcm)
    return "data:audio/wav;base64," + base64.b64encode(buffer.getvalue()).decode()


def assign(rows, rng):
    # Maximize separation between identical stock voices, then limit adjacent model repeats.
    def separation(order):
        last = {}
        distances = []
        same = 0
        prev = None
        for i, key in enumerate(order):
            r = rows[key]
            if r["voice"] in last:
                distances.append(i - last[r["voice"]])
            last[r["voice"]] = i
            same += prev == r["model"]
            prev = r["model"]
        return min(distances, default=len(order)), -same, sum(min(d, 6) for d in distances)

    order = rng.sample(list(rows), len(rows))
    best = separation(order)
    for _ in range(1000 if len(order) > 1 else 0):
        i, j = rng.sample(range(len(order)), 2)
        order[i], order[j] = order[j], order[i]
        score = separation(order)
        if score < best:
            order[i], order[j] = order[j], order[i]
        else:
            best = score
    return {str(i): k for i, k in enumerate(order, 1)}


def detail(row):
    judges = []
    for review in row["reviews"]:
        values = {axis: review[axis] for axis in AXES}
        if not all(values.values()):
            raise ValueError("Missing judge decision")
        Rating(**values)
        judges.append(dict(model=review["model"], evidence=review["evidence"], **values))
    if len(judges) != 2 or judges[0]["model"] == judges[1]["model"]:
        raise ValueError("Two independent listeners required")
    if type(row["role"]) is not int or row["role"] not in (0, 1) or row["group"] not in GROUPS:
        raise ValueError("Invalid role or study group")
    return dict(
        model=row["model"],
        voice=row["voice"],
        role=("reserved", "open")[row["role"]],
        group=row["group"],
        reviews=judges,
    )


def materialize(home, report=REPORT):
    raw = report.read_bytes()
    cases = json.loads(raw)["cases"]
    rows = {r["id"]: r for r in cases}
    if not rows or len(rows) != len(cases):
        raise ValueError("Missing or duplicate case")
    key_file = home / "key.json"
    old = json.loads(key_file.read_text()) if key_file.exists() else None
    order = old["order"] if old else assign(rows, random.SystemRandom())
    key = dict(order=order, panel=digest(json.dumps([digest(raw), order], sort_keys=True).encode()))
    if list(order) != [str(i + 1) for i in range(len(rows))] or set(order.values()) != rows.keys():
        raise ValueError("Invalid listening order")
    if old is not None and old != key:
        raise ValueError("Listening panel drift")
    items = []
    details = {}
    for i, k in order.items():
        r = rows[k]
        if not len(r["beats"]) == len(r["lines"]) == len(r["hashes"]) == len(r["files"]) == 4:
            raise ValueError("Need four lines and recordings")
        clips = []
        for file, expected in zip(r["files"], r["hashes"], strict=True):
            path = (ROOT / file).resolve()
            if not path.is_relative_to(ROOT.resolve()) or path.suffix != ".wav":
                raise ValueError("Unexpected audio path")
            data = path.read_bytes()
            if digest(data) != expected:
                raise ValueError("Changed audio")
            clips.append(audio(data))
        items.append(dict(id=i, lines=r["lines"], beats=r["beats"], clips=clips))
        details[i] = detail(r)
    if len({frozenset(r["model"] for r in d["reviews"]) for d in details.values()}) != 1:
        raise ValueError("Changing judge identities")
    return key, details, items


def build(home, report=REPORT):
    home.mkdir(exist_ok=True, parents=True)
    key, _, _ = materialize(home, report)
    if not (home / "key.json").exists():
        with (home / "key.json").open("x") as f:
            json.dump(key, f)
    return key["panel"]


def current(home, key):
    files = sorted(home.glob("rating-????????.json"))
    if not files:
        return Session(panel=key["panel"], revision=0, current="1", revealed=False, ratings={})
    s = Session.model_validate_json(files[-1].read_bytes())
    if s.panel != key["panel"]:
        raise ValueError("Wrong listening session")
    return s


def complete(s, key):
    return s.ratings.keys() == key["order"].keys() and all(
        all(getattr(t, k) for k in (*AXES, "action")) for t in s.ratings.values()
    )


def save(home, key, draft, reveal=False):
    old = current(home, key)
    if (
        draft.panel != old.panel
        or old.revision != draft.revision
        or old.revealed != draft.revealed
        or draft.current not in key["order"]
        or not old.ratings.keys() <= draft.ratings.keys() <= key["order"].keys()
        or (old.revealed and reveal)
        or ((old.revealed or reveal) and not complete(draft, key))
    ):
        raise ValueError("Stale or incomplete ratings")
    new = draft.model_copy(update=dict(revision=old.revision + 1, revealed=old.revealed or reveal))
    tmp = home / f".pending-{os.getpid()}"
    tmp.write_text(new.model_dump_json(indent=2))
    try:
        os.link(tmp, home / f"rating-{new.revision:08}.json")
    finally:
        tmp.unlink(missing_ok=True)
    return new


def score(s, key, details):
    if s.panel != key["panel"] or not complete(s, key) or details.keys() != key["order"].keys():
        raise ValueError("Missing or invalid panel")
    result = {g: {} for g in GROUPS}
    result["actions"] = {g: {"keep": 0, "try": 0, "reject": 0} for g in GROUPS}
    for i, case in details.items():
        t = s.ratings[i]
        group = case["group"]
        result["actions"][group][t.action] += 1
        for judge in case["reviews"]:
            axes = result[group].setdefault(judge["model"], {})
            for axis in AXES:
                n = axes.setdefault(
                    axis,
                    dict(
                        total=0,
                        matches=0,
                        human_unsure=0,
                        model_unsure=0,
                        false_accepts=0,
                        false_rejects=0,
                        wrong_profile=0,
                    ),
                )
                actual = getattr(t, axis)
                pred = judge[axis]
                if actual in ("unsure", "unclear"):
                    n["human_unsure"] += 1
                    continue
                n["total"] += 1
                if pred in ("unsure", "unclear"):
                    n["model_unsure"] += 1
                elif pred == actual:
                    n["matches"] += 1
                elif axis == "profile":
                    n["wrong_profile"] += 1
                elif pred == "accept":
                    n["false_accepts"] += 1
                else:
                    n["false_rejects"] += 1
    return result


def summary(home, key, details, session):
    if not session.revealed:
        return None
    for file in sorted(home.glob("rating-????????.json")):
        original = Session.model_validate_json(file.read_bytes())
        if original.revealed:
            return dict(
                blind=score(original, key, details),
                latest=score(session, key, details),
                details=details,
                blind_revision=original.revision,
            )
    raise ValueError("Missing original reveal")


def html():
    css = "\n".join(
        (ROOT / "benchmarks" / d / "style.css").read_text()
        for d in ("audition", "iteration", "solo", "room080")
    )
    return (
        (ASSETS / "index.html")
        .read_text()
        .replace("/*STYLE*/", css)
        .replace("/*SCRIPT*/", (ASSETS / "app.js").read_text())
        .encode()
    )


def serve(home, port, report=REPORT):
    if not (home / "key.json").is_file():
        raise ValueError("Build the panel first")
    key, rows, pages = materialize(home, report)
    origin = f"http://127.0.0.1:{port}"
    document = html()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, data, download=False):
            raw = data if isinstance(data, bytes) else json.dumps(data).encode()
            self.send_response(status)
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8" if isinstance(data, bytes) else "application/json",
            )
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            if download:
                self.send_header(
                    "Content-Disposition", 'attachment; filename="cineforge-audition080.json"'
                )
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def ratings(self, session, items=False, download=False):
            body = dict(session=session.model_dump(), results=summary(home, key, rows, session))
            if items:
                body["items"] = pages
            if download:
                body["items"] = [
                    dict(id=p["id"], lines=p["lines"], beats=p["beats"]) for p in pages
                ]
            self.reply(200, body, download)

        def do_GET(self):
            if self.headers.get("Host") != origin[7:]:
                return self.reply(403, {})
            if self.path == "/":
                return self.reply(200, document)
            if self.path == "/favicon.ico":
                return self.reply(204, b"")
            session = current(home, key)
            if self.path == "/ratings":
                return self.ratings(session, items=True)
            if self.path == "/export":
                return self.ratings(session, download=True)
            self.reply(404, {})

        def do_POST(self):
            if (
                self.headers.get("Host") != origin[7:]
                or self.headers.get("Origin") != origin
                or self.headers.get_content_type() != "application/json"
                or self.path not in ("/ratings", "/reveal")
            ):
                return self.reply(403, {})
            advance = self.path == "/reveal"
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length < 600000:
                    return self.reply(413, {})
                data = Session.model_validate_json(self.rfile.read(length))
                updated = save(home, key, data, advance)
            except ValidationError:
                return self.reply(422, {})
            except (ValueError, FileExistsError):
                return self.reply(409, {})
            self.ratings(updated)

    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print(origin, flush=True)
        server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "serve", "score", "check"))
    parser.add_argument("--home", type=Path, default=HOME)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--port", type=int, default=8806)
    args = parser.parse_args()
    if args.action == "build":
        print(build(args.home, args.report))
    elif args.action == "serve":
        serve(args.home, args.port, args.report)
    else:
        key, details, items = materialize(args.home, args.report)
        session = current(args.home, key)
        if args.action == "check":
            print(len(items), "performances,", session.revision, "saved revisions")
        else:
            result = summary(args.home, key, details, session)
            if result is None and complete(session, key):
                result = dict(blind=score(session, key, details), blind_revision=session.revision)
            print(json.dumps(result or dict(status="Awaiting ratings"), indent=2))
