"""Attempt 069, only during coordinator-authorized access with new wallets."""

import contextlib
import fcntl
import io
import sys

import upstream1214 as u

s = u.s
o = u.owner
review = u.review
o.base = s.ROOT / "docs/evals/evidence/scout-129-admitted1214"
o.out = s.ROOT / "output/evals/scout-129-admitted1214"
o.out.mkdir(exist_ok=True, parents=True)
lock = (o.out / "dispatch.lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
s.OUT = review.OUT = o.out / o.arm
s.EVIDENCE = review.EVIDENCE = o.base / o.arm
s.FROZEN = {k: (*v, "benchmarks/scripts/admitted1214.py") for k, v in s.FROZEN.items()}


def preflight():
    path = s.EVIDENCE / "matrix.json"
    assert not path.exists()
    with contextlib.redirect_stdout(io.StringIO()):
        o.preflight()
    matrix = o.read(path)
    matrix.update(provider=s.PROVIDER_NAME)
    s.dump(path, matrix)
    print(matrix)
    for lane in s.CAPS:
        request = o.read(s.OUT / f"{lane}-request.json")
        original = o.read(
            s.ROOT / "output/evals/scout-129-upstream1214/opening" / f"{lane}-request.json"
        )
        if o.arm.startswith(lane + "-"):
            original["body"]["reasoning"]["effort"] = o.arm.split("-")[1]
        assert request == original


if __name__ == "__main__":
    assert __debug__
    cmd = sys.argv[1]
    if cmd == "preflight":
        preflight()
    elif cmd in s.CAPS:
        assert sys.argv[3] == "GO"
        assert o.arm in ("opening", "recovery") or o.arm.startswith(cmd + "-")
        assert o.read(s.EVIDENCE / "matrix.json")["provider"] == s.PROVIDER_NAME
        s.run(cmd)
