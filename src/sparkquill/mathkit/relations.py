"""Relations and functions between finite sets, as sets of pairs: what they are like, their classes, orders and shortcuts.

Everything here works with names, so a member of a set is the text that stands for it. A function gives back its value, the steps in words,
and a note. Mirrored in web/assets/js/core/math/relations.js.
"""
from __future__ import annotations

from ..errors import MathDomainError, MathLimitError

MAX_MEMBERS = 40

Pair = tuple[str, str]


def _shown(p: Pair) -> str:
    return f"({p[0]}, {p[1]})"


def _listed(words) -> str:
    words = list(words)
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} and {words[-1]}"


def _few(words) -> str:
    words = list(words)
    return _listed(words) if len(words) <= 4 else f"{', '.join(words[:3])} and {len(words) - 3} more"


def _in_order(pairs, members: list[str]) -> list[Pair]:
    place = {m: i for i, m in enumerate(members)}
    return sorted(set(pairs), key=lambda p: (place[p[0]], place[p[1]]))


def _check(pairs: list[Pair], members: list[str]) -> None:
    if len(members) > MAX_MEMBERS:
        raise MathLimitError(f"A relation can have at most {MAX_MEMBERS} members here.")
    for p in pairs:
        for x in p:
            if x not in members:
                raise MathDomainError(f"{x} is in the pair {_shown(p)}, but not in the set.")


# --- what a relation is like --------------------------------------------------

def _faults(pairs: list[Pair], members: list[str]) -> dict[str, str]:
    """For each property: what breaks it, or nothing."""
    has = set(pairs)
    out = {"reflexive": "", "symmetric": "", "antisymmetric": "", "transitive": ""}
    alone = [(m, m) for m in members if (m, m) not in has]
    if alone:
        out["reflexive"] = f"{_shown(alone[0])} is missing."
    one_way = [p for p in pairs if (p[1], p[0]) not in has]
    if one_way:
        out["symmetric"] = f"{_shown(one_way[0])} is there, but {_shown(one_way[0][::-1])} isn't."
    both = [p for p in pairs if p[0] != p[1] and (p[1], p[0]) in has]
    if both:
        out["antisymmetric"] = f"{_shown(both[0])} and {_shown(both[0][::-1])} are both there."
    gap = next(((p, q) for p in pairs for q in pairs if p[1] == q[0] and (p[0], q[1]) not in has), None)
    if gap:
        out["transitive"] = f"{_shown(gap[0])} and {_shown(gap[1])} are there, but {_shown((gap[0][0], gap[1][1]))} isn't."
    return out


_MEANS = {
    "reflexive": "everything is linked to itself.",
    "symmetric": "each link goes both ways.",
    "antisymmetric": "no link between two different members goes both ways.",
    "transitive": "two links in a row always have a shortcut.",
}


def properties(pairs: list[Pair], members: list[str]) -> tuple:
    _check(pairs, members)
    pairs = _in_order(pairs, members)
    faults = _faults(pairs, members)
    steps = [(f"Not {name}: {why}" if why else f"{name.capitalize()}: {_MEANS[name]}", None) for name, why in faults.items()]
    good = [name for name, why in faults.items() if not why]
    note = ""
    if {"reflexive", "symmetric", "transitive"} <= set(good):
        note = "So it's an equivalence relation. It puts the members into classes."
    elif {"reflexive", "antisymmetric", "transitive"} <= set(good):
        note = "So it's a partial order."
    return ("word", ", ".join(good) or "none of them"), steps, note


def classes(pairs: list[Pair], members: list[str]) -> tuple[list[list[str]], list, str]:
    _check(pairs, members)
    pairs = _in_order(pairs, members)
    faults = _faults(pairs, members)
    for name in ("reflexive", "symmetric", "transitive"):
        if faults[name]:
            raise MathDomainError(f"That isn't an equivalence relation, because it isn't {name}. {faults[name]}")
    out: list[list[str]] = []
    steps = []
    for m in members:
        if not any(m in c for c in out):
            out.append([b for a, b in pairs if a == m])
            steps.append((f"Take {m} and everything that's linked to it: {_listed(out[-1])}.", None))
    return out, steps, f"{len(out)} class{'' if len(out) == 1 else 'es'}. Every member is in exactly one of them."


def closure(pairs: list[Pair], members: list[str]) -> tuple[list[Pair], list, str]:
    """All shortcuts of two or more links, added until nothing is missing."""
    _check(pairs, members)
    now, steps = set(pairs), []
    while True:
        new = {(a, d) for a, b in now for c, d in now if b == c} - now
        if not new:
            break
        words = "Add a shortcut for every two links in a row" if not steps else "The new links make more shortcuts possible"
        steps.append((f"{words}: {_few(_shown(p) for p in _in_order(new, members))}.", None))
        now |= new
    added = len(now) - len(set(pairs))
    return _in_order(now, members), steps, f"{added} pair{'' if added == 1 else 's'} had to be added." if added else "It's transitive already."


# --- orders -------------------------------------------------------------------

def _circle(pairs: list[Pair], members: list[str]) -> list[str]:
    """Members that lead back to the start, or nothing."""
    after = {m: [b for a, b in pairs if a == m and a != b] for m in members}
    done: set[str] = set()

    def walk(m: str, way: list[str]) -> list[str]:
        if m in way:
            return [*way[way.index(m):], m]
        if m in done:
            return []
        for b in after[m]:
            if found := walk(b, [*way, m]):
                return found
        done.add(m)
        return []
    return next((found for m in members if (found := walk(m, []))), [])


def _no_circle(pairs: list[Pair], members: list[str]) -> None:
    way = _circle(pairs, members)
    if way:
        raise MathDomainError(f"There's no order, because this goes in a circle: {', '.join(way)}.")


def hasse(pairs: list[Pair], members: list[str]) -> tuple[list[Pair], list, str]:
    """Only the links that don't follow from the others."""
    _check(pairs, members)
    _no_circle(pairs, members)
    now = _in_order([p for p in pairs if p[0] != p[1]], members)
    steps = []
    if len(now) < len(set(pairs)):
        steps.append(("Leave out the links from a member to itself.", None))
    full = {p for p in closure(now, members)[0]}
    short = [p for p in now if any((p[0], m) in full and (m, p[1]) in full for m in members)]
    if short:
        steps.append((f"Leave out the shortcuts, because there's a way with more steps: {_few(map(_shown, short))}.", None))
    return [p for p in now if p not in short], steps, "All the other links follow from these."


def toposort(pairs: list[Pair], members: list[str]) -> tuple[list[str], list, str]:
    """An order in which nothing comes before what it needs."""
    _check(pairs, members)
    _no_circle(pairs, members)
    links = {p for p in pairs if p[0] != p[1]}
    out: list[str] = []
    steps = []
    only = True
    while len(out) < len(members):
        free = [m for m in members if m not in out and not any(b == m and a not in out for a, b in links)]
        only = only and len(free) == 1
        steps.append((f"Nothing comes before {free[0]} any more, so it's next." if len(free) == 1 else f"{_listed(free)} are free. Take {free[0]}.", None))
        out.append(free[0])
    return out, steps, "It's the only possible order." if only else "Other orders are possible, too."


# --- functions ----------------------------------------------------------------

def mapping(pairs: list[Pair], start: list[str], goal: list[str]) -> tuple:
    """Whether the pairs are a function from one set to the other, and what kind."""
    for a, b in pairs:
        if a not in start:
            raise MathDomainError(f"{a} is in the pair {_shown((a, b))}, but not in the first set.")
        if b not in goal:
            raise MathDomainError(f"{b} is in the pair {_shown((a, b))}, but not in the second set.")
    ends = {m: [b for a, b in pairs if a == m] for m in start}
    for m, found in ends.items():
        if len(found) != 1:
            why = f"{m} has no partner." if not found else f"{m} has more than one partner: {_listed(found)}."
            return ("word", "not a function"), [(why, None)], ""
    steps = [("Each member of the first set has exactly one partner, so it's a function.", None)]
    hit = {b: [a for a, _ in pairs if ends[a] == [b]] for b in goal}
    twice = next((b for b in goal if len(hit[b]) > 1), None)
    never = [b for b in goal if not hit[b]]
    steps.append((f"Not injective: {_listed(hit[twice])} share the partner {twice}." if twice is not None else "Injective: no two of them share a partner.", None))
    steps.append((f"Not surjective: nothing leads to {_listed(never)}." if never else "Surjective: every member of the second set is reached.", None))
    word = {(True, True): "bijective", (True, False): "injective", (False, True): "surjective", (False, False): "neither injective nor surjective"}[twice is None, not never]
    return ("word", word), steps, "It can be undone." if word == "bijective" else ""
