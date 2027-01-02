"""Local two-pass listening room for the permanent acceptability evaluation."""

import argparse
import json
import os
from functools import partial
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from pydantic import ValidationError
from solo_eval import HOME, ROOT, Session, complete, materialize, score


def build(home):
    home.mkdir(exist_ok=True, parents=True)
    key, _, _ = materialize(home)
    if not (home / "key.json").exists():
        with (home / "key.json").open("x") as f:
            json.dump(key, f)
    return key["panel"]


def html():
    root = ROOT / "benchmarks"
    assets = root / "solo"
    css = "\n".join((root / d / "style.css").read_text() for d in ("audition", "iteration", "solo"))
    return (
        (assets / "index.html")
        .read_text()
        .replace("/*STYLE*/", css)
        .replace("/*SCRIPT*/", (assets / "app.js").read_text())
        .encode()
    )


def current(home, key):
    files = sorted(home.glob("rating-????????.json"))
    if not files:
        return Session(
            panel=key["panel"], revision=0, phase="solo", current="1", ratings={}, choices={}
        )
    session = Session.model_validate_json(files[-1].read_bytes())
    if session.panel != key["panel"]:
        raise ValueError("Wrong listening session")
    return session


def save(home, key, draft, advance=False):
    old = current(home, key)
    phase = old.phase
    view = "solo" if phase == "solo" else "compare"
    if (
        draft.revision != old.revision
        or draft.phase != phase
        or draft.panel != old.panel
        or draft.current not in key["order"][view]
        or not old.ratings.keys() <= draft.ratings.keys() <= key["order"]["solo"].keys()
        or not old.choices.keys() <= draft.choices.keys() <= key["order"]["compare"].keys()
        or (phase == "solo" and draft.choices)
        or (phase == "compare" and draft.ratings != old.ratings)
    ):
        raise ValueError("Unexpected phase or stale answer")
    if phase == "revealed" and (
        advance or not all(complete(draft, key, p) for p in ("solo", "compare"))
    ):
        raise ValueError("Incomplete correction")
    new = draft.model_copy(update=dict(revision=old.revision + 1))
    if advance:
        if not complete(draft, key, phase):
            raise ValueError("Rate every item before advancing")
        new.phase = "compare" if phase == "solo" else "revealed"
        new.current = "1"
    tmp = home / f".pending-{os.getpid()}"
    tmp.write_text(new.model_dump_json(indent=2))
    try:
        os.link(tmp, home / f"rating-{new.revision:08}.json")
    finally:
        tmp.unlink(missing_ok=True)
    return new


def scored(session, key, rows):
    result = score(session, key, rows)
    if all("baseline" in row for row in rows.values()):
        control = {k: dict(row, reviews=row["baseline"]) for k, row in rows.items()}
        result["baseline_recognition"] = score(session, key, control)["recognition"]
    return result


def summary(home, key, rows, session):
    if session.phase != "revealed":
        return None
    for file in sorted(home.glob("rating-????????.json")):
        first = Session.model_validate_json(file.read_bytes())
        if first.phase == "revealed":
            return dict(blind=scored(first, key, rows), latest=scored(session, key, rows))
    raise ValueError("Missing original answers")


def serve(home, port, panel="077"):
    if not (home / "key.json").is_file():
        raise ValueError("Build the panel first")
    key, rows, pages = materialize(home)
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
                    "Content-Disposition", f'attachment; filename="cineforge-audition{panel}.json"'
                )
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def ratings(self, session, items=False, download=False):
            body = dict(session=session.model_dump(), results=summary(home, key, rows, session))
            if items:
                body["items"] = pages["solo" if session.phase == "solo" else "compare"]
            if download:
                body["lines"] = {
                    phase: [dict(id=r["id"], line=r["line"], brief=r["brief"]) for r in group]
                    for phase, group in pages.items()
                    if phase == "solo" or session.phase != "solo"
                }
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
            if self.path == "/solo" and session.phase == "revealed":
                return self.reply(200, dict(items=pages["solo"]))
            self.reply(404, {})

        def do_POST(self):
            if (
                self.headers.get("Host") != origin[7:]
                or self.headers.get("Origin") != origin
                or self.headers.get_content_type() != "application/json"
                or self.path not in ("/ratings", "/advance")
            ):
                return self.reply(403, {})
            advance = self.path == "/advance"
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
            self.ratings(updated, items=advance)

    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print(origin, flush=True)
        server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "serve", "score", "check"))
    parser.add_argument("--panel", choices=("077", "078"), default="077")
    parser.add_argument("--home", type=Path)
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    if args.panel == "078":
        materialize = partial(
            materialize,
            manifest=ROOT / "benchmarks/fixtures/solo078.json",
            report=ROOT / "benchmarks/results/iteration078.json",
            media=ROOT / "benchmarks/fixtures/iteration078",
        )
    args.home = args.home or HOME.with_name("director-audition" + args.panel)
    args.port = args.port or (8805 if args.panel == "078" else 8804)
    if args.action == "build":
        print(build(args.home))
    elif args.action == "serve":
        serve(args.home, args.port, args.panel)
    else:
        key, rows, pages = materialize(args.home)
        if args.action == "check":
            print(len(pages["solo"]), "single readings,", len(pages["compare"]), "comparisons")
        else:
            result = summary(args.home, key, rows, current(args.home, key))
            print(
                json.dumps(result or {"status": "Awaiting blind comparison and reveal"}, indent=2)
            )
