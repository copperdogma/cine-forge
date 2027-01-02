"""Local director ratings. A revision is a complete snapshot, never a gold label."""

import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

HOME = Path(__file__).resolve().parents[2] / "output/evals/director-audition"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Critique(Strict):
    verdict: Literal["agree", "partly", "disagree", "unsure"] | None = None
    evidence: Literal["grounded", "mixed", "invented", "unsure"] | None = None
    note: str = Field(default="", max_length=3000)


class FirstImpression(Strict):
    blind_call: Literal["keep", "reject"] | None = None
    decision: Literal["usable", "unsure", "fault"] | None = None
    preference: int | None = Field(default=None, ge=1, le=5)
    note: str = Field(default="", max_length=3000)
    emotion: Literal["happy", "sad", "fear", "anger", "neutral", "disgust", "unsure"] | None = None


class Correction(FirstImpression):
    decision: Literal["usable", "unsure", "fault"]


class Rating(FirstImpression):
    correction: Correction | None = None
    revealed: bool = False
    reviews: dict[str, Critique] = Field(default_factory=dict)
    followup: str = Field(default="", max_length=3000)
    outcome: Literal["keep", "review", "retake", "reject"] | None = None


class Session(Strict):
    panel: str
    revision: int = Field(ge=0)
    current: str
    ratings: dict[str, Rating]


def current(home: Path, key: dict) -> Session:
    files = sorted(home.glob("rating-????????.json"))
    if files:
        latest = Session.model_validate_json(files[-1].read_bytes())
        if latest.panel != key["panel"]:
            raise ValueError("Different panel")
        return latest
    return Session(panel=key["panel"], revision=0, current=next(iter(key["cases"])), ratings={})


def save(home: Path, key: dict, new: Session) -> Session:
    old = current(home, key)
    if old.revision != new.revision or new.panel != old.panel:
        raise ValueError("Session changed. Export this copy before reloading.")
    if new.current not in key["cases"] or not old.ratings.keys() <= new.ratings.keys():
        raise ValueError("Missing ratings or invalid selection")
    for case, rating in new.ratings.items():
        if case not in key["cases"] or not rating.reviews.keys() <= set(key["cases"][case]):
            raise ValueError("Unrecognized clip or listener")
        if rating.revealed and not rating.decision:
            raise ValueError("A blind decision is required")
        if (rating.reviews or rating.outcome or rating.correction) and not rating.revealed:
            raise ValueError("Reviews require reveal")
        if key.get("blindFirst") and rating.revealed:
            if not rating.blind_call or (rating.correction and not rating.correction.blind_call):
                raise ValueError("Choose Keep or Reject before reveal")
            if rating.outcome:
                raise ValueError("Use the blind call for this panel")
        prior = old.ratings.get(case)
        if (
            prior
            and prior.revealed
            and (
                not rating.revealed
                or any(
                    getattr(prior, k) != getattr(rating, k)
                    for k in ("decision", "preference", "note", "emotion", "blind_call")
                )
            )
        ):
            raise ValueError("Blind answers are immutable after reveal")
    result = new.model_copy(update={"revision": new.revision + 1})
    temp = home / f".pending-{os.getpid()}"
    temp.write_text(result.model_dump_json(indent=2))
    try:
        os.link(temp, home / f"rating-{result.revision:08}.json")
    finally:
        temp.unlink(missing_ok=True)
    return result


def serve(home: Path, port: int):
    key = json.loads((home / "key.json").read_text())
    origin = f"http://127.0.0.1:{port}"

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, data, mime="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def allowed(self):
            return self.headers.get("Host") == origin[7:]

        def do_GET(self):
            if not self.allowed():
                return self.reply(403, b"{}")
            if self.path in {"/", "/index.html"}:
                return self.reply(
                    200, (home / "index.html").read_bytes(), "text/html; charset=utf-8"
                )
            if self.path == "/ratings":
                return self.reply(200, current(home, key).model_dump_json().encode())
            if self.path == "/favicon.ico":
                return self.reply(204, b"")
            return self.reply(404, b"{}")

        def do_POST(self):
            if (
                not self.allowed()
                or self.path != "/ratings"
                or self.headers.get("Origin") != origin
                or self.headers.get_content_type() != "application/json"
            ):
                return self.reply(403, b"{}")
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size < 2_000_000:
                    return self.reply(413, b"{}")
                data = Session.model_validate_json(self.rfile.read(size))
                saved = save(home, key, data)
            except ValidationError:
                return self.reply(422, b"{}")
            except (ValueError, FileExistsError):
                return self.reply(409, b"{}")
            return self.reply(200, saved.model_dump_json().encode())

    print(origin, flush=True)
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=HOME)
    parser.add_argument("--port", type=int, default=8799)
    args = parser.parse_args()
    serve(args.home, args.port)
