"""Two-pass emotional range audition, with a private assignment and immutable ratings."""

import argparse
import json
import os
import random
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Literal

from audition_session import Strict
from iteration_room import ROOT, digest
from pydantic import Field, ValidationError
from room080 import Decision, audio

HOME = ROOT / "output/evals/director-audition081"
REPORT = ROOT / "benchmarks/results/emotion081.json"
ASSETS = ROOT / "benchmarks/room081"
GROUPS = ("broad", "nuanced")
AXES = ("tone", "acting", "voice", "direction")


class Impression(Strict):
    tone: str | None = None
    acting: Decision | None = None
    note: str = Field(default="", max_length=3000)

    def valid_labels(self, labels):
        return self.tone is None or self.tone in labels


class Guided(Strict):
    voice: Decision | None = None
    direction: Decision | None = None
    action: Literal["keep", "try", "reject"] | None = None
    note: str = Field(default="", max_length=3000)


class Session(Strict):
    panel: str
    revision: int = Field(ge=0)
    current: str
    phase: Literal["blind", "guided", "revealed"]
    ratings: dict[str, Impression]
    guided: dict[str, Guided]


def assign(ids, rng):
    def order():
        return {str(i): k for i, k in enumerate(rng.sample(ids, len(ids)), 1)}

    first = order()
    # A different anonymous number for the same sample on each pass.
    second = order()
    while len(ids) > 1 and any(second[i] == v for i, v in first.items()):
        second = order()
    return dict(blind=first, guided=second)


def clip(row, field, sha):
    path = (ROOT / row[field]).resolve()
    if not path.is_relative_to(ROOT.resolve()) or path.suffix != ".wav":
        raise ValueError("Unexpected audio path")
    data = path.read_bytes()
    if digest(data) != row[sha]:
        raise ValueError("Changed audio")
    return audio(data)


def detail(row, blind_id, labels):
    judges = []
    for r in row["reviews"]:
        votes = dict(tone=r["tone"], acting=r["acting"], direction=r["met"], voice=r["voice"])
        Impression(tone=votes["tone"], acting=votes["acting"])
        Guided(voice=votes["voice"], direction=votes["direction"])
        if not all(votes.values()) or votes["tone"] not in labels:
            raise ValueError("Missing listener vote")
        judges.append(
            dict(model=r["model"], evidence=f"{r['blind_evidence']} {r['evidence']}", **votes)
        )
    if len(judges) != 2 or judges[0]["model"] == judges[1]["model"]:
        raise ValueError("Two independent listeners required")
    if row["tone"] not in labels or row["group"] not in GROUPS:
        raise ValueError("Invalid target")
    extra = {}
    if "arm" in row:
        original = row["baseline_reviews"]
        if row["arm"] not in ("short", "rich") or [r["model"] for r in original] != [
            r["model"] for r in judges
        ]:
            raise ValueError("Mismatched prompt comparison")
        extra["arm"] = row["arm"]
        for judge, baseline in zip(judges, original, strict=True):
            judge.update(original_direction=baseline["met"], original_evidence=baseline["evidence"])
    return dict(
        **extra,
        blind_id=blind_id,
        reviews=judges,
        **{k: row[k] for k in ("model", "voice", "tone", "direction", "context", "group")},
    )


def materialize(home, report=REPORT, describe=detail):
    raw = report.read_bytes()
    payload = json.loads(raw)
    labels = payload["labels"]
    cases = payload["cases"]
    rows = {r["id"]: r for r in cases}
    if not rows or len(rows) != len(cases) or not {"flat", "other", "unclear"} <= labels.keys():
        raise ValueError("Missing or duplicate cases or labels")
    path = home / "key.json"
    old = json.loads(path.read_text()) if path.exists() else None
    order = old["order"] if old else assign(list(rows), random.SystemRandom())
    for phase in ("blind", "guided"):
        if (
            list(order[phase]) != [str(i + 1) for i in range(len(rows))]
            or set(order[phase].values()) != rows.keys()
        ):
            raise ValueError("Invalid assignment")
    key = dict(
        panel=digest(json.dumps([digest(raw), order], sort_keys=True).encode()),
        order=order,
        tones=labels,
    )
    if old is not None and key != old:
        raise ValueError("Listening panel drift")
    clips = {k: clip(r, "file", "sha256") for k, r in rows.items()}
    blind_ids = {k: i for i, k in order["blind"].items()}
    pages = dict(blind=[], guided=[])
    details = {}
    for i, k in order["blind"].items():
        pages["blind"].append(dict(id=i, line=rows[k]["line"], clip=clips[k]))
    for i, k in order["guided"].items():
        r = rows[k]
        pages["guided"].append(
            dict(
                id=i,
                line=r["line"],
                clip=clips[k],
                direction=r["direction"],
                context=r["context"],
                baseline=clip(r, "reference", "reference_sha256"),
            )
        )
        details[i] = describe(r, blind_ids[k], labels)
    if len({frozenset(r["model"] for r in d["reviews"]) for d in details.values()}) != 1:
        raise ValueError("Changing judge identities")
    return key, details, pages


def build(home, report=REPORT, describe=detail):
    home.mkdir(exist_ok=True, parents=True)
    key, _, _ = materialize(home, report, describe)
    if not (home / "key.json").exists():
        with (home / "key.json").open("x") as f:
            json.dump(key, f)
    return key["panel"]


def current(home, key, schema=Session):
    files = sorted(home.glob("rating-????????.json"))
    if not files:
        return schema(
            panel=key["panel"], revision=0, current="1", phase="blind", ratings={}, guided={}
        )
    s = schema.model_validate_json(files[-1].read_bytes())
    if s.panel != key["panel"]:
        raise ValueError("Wrong listening session")
    return s


def complete(s, key, phase="guided"):
    first = s.ratings.keys() == key["order"]["blind"].keys() and all(
        t.tone in key["tones"] and t.acting for t in s.ratings.values()
    )
    if phase == "blind":
        return first
    return (
        first
        and s.guided.keys() == key["order"]["guided"].keys()
        and all(t.voice and t.direction and t.action for t in s.guided.values())
    )


def save(home, key, draft, advance=False, ready=complete):
    old = current(home, key, type(draft))
    order = key["order"]
    if (
        draft.panel != old.panel
        or draft.revision != old.revision
        or draft.phase != old.phase
        or draft.current not in order["blind"]
        or not old.ratings.keys() <= draft.ratings.keys() <= order["blind"].keys()
        or not old.guided.keys() <= draft.guided.keys() <= order["guided"].keys()
        or any(not t.valid_labels(key["tones"]) for t in draft.ratings.values())
        or (old.phase == "blind" and draft.guided)
        or (old.phase == "guided" and old.ratings != draft.ratings)
        or (old.phase == "revealed" and (advance or not ready(draft, key)))
        or (advance and not ready(draft, key, old.phase))
    ):
        raise ValueError("Stale or incomplete ratings")
    new = draft.model_copy(update=dict(revision=old.revision + 1))
    if advance:
        new.phase = "guided" if old.phase == "blind" and not key.get("single") else "revealed"
        new.current = "1"
    tmp = home / f".pending-{os.getpid()}"
    tmp.write_text(new.model_dump_json(indent=2))
    try:
        os.link(tmp, home / f"rating-{new.revision:08}.json")
    finally:
        tmp.unlink(missing_ok=True)
    return new


def tally(axes, axis, human, prediction):
    n = axes.setdefault(
        axis,
        dict(
            total=0,
            matches=0,
            human_unsure=0,
            model_unsure=0,
            false_accepts=0,
            false_rejects=0,
            wrong_tone=0,
        ),
    )
    if human in ("unclear", "unsure"):
        n["human_unsure"] += 1
        return
    n["total"] += 1
    if prediction in ("unclear", "unsure"):
        n["model_unsure"] += 1
    elif prediction == human:
        n["matches"] += 1
    elif axis == "tone":
        n["wrong_tone"] += 1
    elif prediction == "accept":
        n["false_accepts"] += 1
    else:
        n["false_rejects"] += 1


def score(s, key, details):
    if (
        s.panel != key["panel"]
        or not complete(s, key)
        or details.keys() != key["order"]["guided"].keys()
    ):
        raise ValueError("Incomplete or invalid panel")
    result = {group: {} for group in GROUPS}
    result["requested"] = {group: {} for group in GROUPS}
    result["actions"] = {group: {"keep": 0, "try": 0, "reject": 0} for group in GROUPS}
    for i, d in details.items():
        group = d["group"]
        first = s.ratings[d["blind_id"]]
        second = s.guided[i]
        values = dict(
            tone=first.tone, acting=first.acting, voice=second.voice, direction=second.direction
        )
        result["actions"][group][second.action] += 1
        # Agreement with the director and recognition of the requested tone are distinct.
        target = result["requested"][group]
        for source, tone in [("director", first.tone)] + [
            (r["model"], r["tone"]) for r in d["reviews"]
        ]:
            counts = target.setdefault(source, dict(total=0, identified=0, unclear=0, other=0))
            counts["total"] += 1
            counts["identified"] += tone == d["tone"]
            counts["unclear"] += tone == "unclear"
            counts["other"] += tone == "other"
        for r in d["reviews"]:
            axes = result[group].setdefault(r["model"], {})
            for axis in AXES:
                tally(axes, axis, values[axis], r[axis])
    return result


def summary(home, key, details, session, evaluate=score):
    if session.phase != "revealed":
        return None
    for file in sorted(home.glob("rating-????????.json")):
        original = type(session).model_validate_json(file.read_bytes())
        if original.phase == "revealed":
            return dict(
                blind=evaluate(original, key, details),
                latest=evaluate(session, key, details),
                details=details,
                blind_revision=original.revision,
            )
    raise ValueError("Missing original reveal")


def html(assets=ASSETS):
    css = "\n".join(
        (ROOT / "benchmarks" / d / "style.css").read_text()
        for d in ("audition", "iteration", "solo", "room080", assets.name)
    )
    return (
        (assets / "index.html")
        .read_text()
        .replace("/*STYLE*/", css)
        .replace("/*SCRIPT*/", (assets / "app.js").read_text())
        .encode()
    )


def serve(home, port, report=REPORT):
    if not (home / "key.json").is_file():
        raise ValueError("Build the panel first")
    key, rows, pages = materialize(home, report)
    document = html()
    filename = (
        "cineforge-audition082.json"
        if "arm" in next(iter(rows.values()))
        else ("cineforge-audition081.json")
    )

    serve_panel(home, port, (key, rows, pages), document, filename, Session, complete, score)


def serve_panel(home, port, panel, document, filename, schema, ready, evaluate):
    key, rows, pages = panel
    origin = f"http://127.0.0.1:{port}"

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
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def ratings(self, session, items=False, download=False):
            body = dict(
                session=session.model_dump(), results=summary(home, key, rows, session, evaluate)
            )
            phase = "blind" if session.phase == "blind" else "guided"
            if items or download:
                body["tones"] = key["tones"]
                body["items"] = pages[phase]
            if download:
                body["items"] = [
                    {k: v for k, v in item.items() if k not in ("clip", "baseline")}
                    for item in pages[phase]
                ]
            self.reply(200, body, download)

        def do_GET(self):
            if self.headers.get("Host") != origin[7:]:
                return self.reply(403, {})
            if self.path == "/":
                return self.reply(200, document)
            if self.path == "/favicon.ico":
                return self.reply(204, b"")
            session = current(home, key, schema)
            if self.path == "/ratings":
                return self.ratings(session, items=True)
            if self.path == "/export":
                return self.ratings(session, download=True)
            if self.path == "/blind" and session.phase == "revealed":
                return self.reply(200, dict(items=pages["blind"]))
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
                data = schema.model_validate_json(self.rfile.read(length))
                updated = save(home, key, data, advance, ready)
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
    parser.add_argument("--home", type=Path, default=HOME)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--port", type=int, default=8807)
    args = parser.parse_args()
    if args.action == "build":
        print(build(args.home, args.report))
    elif args.action == "serve":
        serve(args.home, args.port, args.report)
    else:
        key, details, items = materialize(args.home, args.report)
        session = current(args.home, key)
        if args.action == "check":
            print(
                len(items["blind"]),
                "performances,",
                session.phase,
                session.revision,
                "saved revisions",
            )
        else:
            result = summary(args.home, key, details, session)
            if result is None and complete(session, key):
                result = dict(blind=score(session, key, details), blind_revision=session.revision)
            print(json.dumps(result or dict(status="Awaiting ratings"), indent=2))
