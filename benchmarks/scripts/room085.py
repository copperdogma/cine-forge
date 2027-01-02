"""One-pass review of nine unique prompts. Assignment stays private until reveal."""

from itertools import combinations, product

import room084 as room
from listen085 import cohort, e
from score085 import verify

HOME = e.cast.ROOT / "output/evals/director-audition085"


def approved(r):
    return all(v["decision"] == v["integrity"] == "accept" for v in r["reviews"])


def presets(rows):
    return {r["i"] for r in rows}


def choose_direction(rows):
    probes = [r for r in rows if e.alternative(r["i"], r["key"])]
    clean = [r for r in rows if not e.alternative(r["i"], r["key"]) and approved(r)]

    def rank(pair):
        challenges, normal = pair
        group = challenges + normal
        return (
            any(all(v["decision"] == "reject" for v in r["reviews"]) for r in challenges),
            any(approved(r) for r in challenges),
            max(map(room.gap, challenges)),
            len({r["i"] // 2 for r in group}),
            len(presets(group)),
            len({r["i"] % 2 for r in group}),
        )

    choices = [
        (a, b)
        for a, b in product(combinations(probes, 2), combinations(clean, 2))
        if len({r["key"] for r in a + b}) == 4
    ]
    if not choices:
        raise ValueError("Insufficient independently approved scenes")
    a, b = max(choices, key=rank)
    return list(a + b)


def choose_range(rows, selected):
    options = [[r for r in rows if r["i"] % 3 == j] for j in range(3)]

    def rank(group):
        return (
            max(map(room.gap, group)),
            any(all("strong" in v["tones"].values() for v in r["reviews"]) for r in group),
            len({r["i"] // 2 for r in group}),
            len(presets(group) | presets(selected)),
            sum(map(room.gap, group)),
        )

    return list(
        max(
            (
                g
                for g in product(*options)
                if len({r["key"] for r in g}) == 3
                and "delighted" in {r["key"] for r in g}
                and any(e.base.RANGE[r["key"]][0] != "strong" for r in g)
            ),
            key=rank,
        )
    )


def select(cases):
    sets = {kind: [r for r in cases if r["kind"] == kind] for kind in room.KINDS}
    selected = choose_direction(sets["direction"])
    selected += choose_range(sets["range"], selected)

    def rank(pair):
        return (
            max(map(room.gap, pair)),
            sum(
                v["decision"] != ("accept" if r["key"] == "same" else "reject")
                for r in pair
                for v in r["reviews"]
            ),
            len(presets(selected) | presets(pair)),
            any(r["i"] == 0 for r in pair),
        )

    pairs = [
        pair
        for pair in combinations(sets["continuity"], 2)
        if pair[0]["i"] // 2 != pair[1]["i"] // 2 and pair[0]["key"] != pair[1]["key"]
    ]
    selected += list(max(pairs, key=rank))
    if len({c for r in selected for c in r["clips"]}) != 11:
        raise ValueError("Repeated recording")
    return selected


def details(r):
    info = room.details(r)
    if r["kind"] == "direction":
        i, k = r["i"], r["key"]
        alternate = e.alternative(i, k)
        first, last, brief = e.script(i, k)[1]
        cue = brief if e.ROSTER[i][0] == e.cast.GOOGLE else " / ".join(filter(None, [first, last]))
        info["target"] = (
            ("Alternate acting instructions" if alternate else "Intended reading") + " · " + cue
        )
    return info


if __name__ == "__main__":
    with cohort():
        verify(e.panel.read(e.REPORT))
        room.main(HOME, 8811, "cineforge-audition085.json", select, details)
