"""Statements that are true or false: truth tables, equivalent statements, what follows from what, and proofs by induction.

Mirrors ``web/assets/js/core/math/logic.js``. A statement is a tree whose letters are true or false. Every function that a tool uses gives back
a value, steps, a note and a table.
"""
from __future__ import annotations

import itertools
from typing import Callable

from ..errors import MathLimitError, MathSyntaxError, MathUnsolvedError
from .algebra import simplify
from .expr import ONE, Expr, add, fn, letters, mul, num, same_value, subs, sym, tree_of
from .syntax import to_text

LOGIC = ("and", "or", "not", "imp", "iff")
MAX_LETTERS = 6
MAX_SHORT = 4       # letters in a statement that is made as short as possible
MAX_PARTS = 6       # columns of a truth table for the parts of a statement
MAX_TRIES = 5000
TRUE, FALSE = ("word", "true"), ("word", "false")
_NOT_LOGIC = "Logic uses letters with and, or, not, -> and <->."
_OPPOSITE = {"=": "!=", "!=": "=", "<": ">=", ">=": "<", ">": "<=", "<=": ">"}


# --- reading a statement ------------------------------------------------------

def names_in(t) -> set[str]:
    if t[0] == "sym":
        return {t[1]}
    if t in (TRUE, FALSE):
        return set()
    if t[0] not in LOGIC:
        raise MathSyntaxError(_NOT_LOGIC, hint="The letters e and i are numbers in math, so take other ones." if t[0] == "const" else None)
    return set().union(*(names_in(x) for x in t[1:]))


def is_logic(t) -> bool:
    """Whether a tree can be read as a statement with letters."""
    return t[0] == "sym" or t in (TRUE, FALSE) or t[0] in LOGIC and all(is_logic(x) for x in t[1:])


def truth(t, env: dict[str, bool]) -> bool:
    kind = t[0]
    if kind == "sym":
        return env[t[1]]
    if kind == "word":
        return t[1] == "true"
    vs = [truth(x, env) for x in t[1:]]
    return {"and": all(vs), "or": any(vs), "not": not vs[0], "imp": not vs[0] or vs[-1], "iff": vs[0] == vs[-1]}[kind]


def cases(*ts, most: int = MAX_LETTERS) -> tuple[list[str], list[dict[str, bool]]]:
    """The letters, and every way to make them true or false."""
    names = sorted(set().union(*(names_in(t) for t in ts)))
    if len(names) > most:
        raise MathLimitError(f"{'A truth table' if most == MAX_LETTERS else 'This'} can have at most {most} letters.")
    return names, [{n: not (k >> (len(names) - 1 - i)) & 1 for i, n in enumerate(names)} for k in range(2 ** len(names))]


def same_statement(a, b) -> bool:
    _, rows = cases(a, b)
    return all(truth(a, env) == truth(b, env) for env in rows)


def is_inside(t) -> bool:
    """Whether there are no arrows, and ``not`` only stands right in front of a letter."""
    if t[0] == "not":
        return t[1][0] == "sym"
    return t[0] not in ("imp", "iff") and all(is_inside(x) for x in t[1:] if isinstance(x, tuple))


def _mark(v: bool) -> str:
    return "T" if v else "F"


def _table(names: list[str], rows: list[dict], *ts) -> dict:
    return {"head": [*names, *(to_text(t) for t in ts)], "rows": [[*(_mark(env[n]) for n in names), *(_mark(truth(t, env)) for t in ts)] for env in rows]}


def _in_words(env: dict[str, bool]) -> str:
    words = [f"{n} is {'true' if v else 'false'}" for n, v in env.items()]
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} and {words[-1]}"


def _joined(kind: str, parts: list):
    return parts[0] if len(parts) == 1 else (kind, *parts)


# --- truth tables ---------------------------------------------------------------

def _parts(t) -> list:
    """The parts of a statement that aren't single letters, the innermost first."""
    if t[0] not in LOGIC:
        return []
    out: list = []
    for x in t[1:]:
        out += [p for p in _parts(x) if p not in out]
    return out if t in out else [*out, t]


def table_of(t) -> tuple:
    names, rows = cases(t)
    ends = [truth(t, env) for env in rows]
    parts = _parts(t)
    note = f"It is true in {sum(ends)} of {len(ends)} rows."
    if len(set(ends)) == 1:
        note = "It is always true (a tautology)." if ends[0] else "It is never true (a contradiction)."
    return t, [], note, _table(names, rows, *(parts if 1 < len(parts) <= MAX_PARTS else [t]))


def equiv(a, b) -> tuple:
    names, rows = cases(a, b)
    apart = [env for env in rows if truth(a, env) != truth(b, env)]
    note = f"They differ if {_in_words(apart[0])}." if apart else "They agree in every row."
    return not apart, [], note, _table(names, rows, a, b)


def satisfy(*ts) -> tuple:
    """Every way to make all the statements true."""
    names, rows = cases(*ts)
    good = [env for env in rows if all(truth(t, env) for t in ts)]
    each = "it" if len(ts) == 1 else "all of them"
    if not names or len(good) == len(rows):
        return bool(good), [], f"Every row makes {each} true." if good else f"Nothing makes {each} true.", None
    if not good:
        return ("word", "no solution"), [], f"No row makes {each} true.", None
    note = f"Only one row makes {each} true." if len(good) == 1 else f"{len(good)} of {len(rows)} rows make {each} true."
    return _rows(good), [], note, _table(names, good, *ts)


def _rows(envs: list[dict]):
    return _joined("or", [_joined("and", [("sym", n) if v else ("not", ("sym", n)) for n, v in env.items()]) for env in envs])


def dnf(t) -> tuple:
    names, rows = cases(t)
    good = [env for env in rows if truth(t, env)]
    if not good or not names:
        return bool(good), [], "It is never true." if not good else "It is always true.", None
    steps = [(f"It's true in {'one row' if len(good) == 1 else f'{len(good)} rows'} of its truth table.", None), ("Describe each of these rows with and, and join them with or.", _rows(good))]
    return _rows(good), steps, "This is the disjunctive normal form.", _table(names, rows, t)


def cnf(t) -> tuple:
    names, rows = cases(t)
    bad = [env for env in rows if not truth(t, env)]
    if not bad or not names:
        return not bad, [], "It is always true." if not bad else "It is never true.", None
    out = _joined("and", [_joined("or", [("not", ("sym", n)) if v else ("sym", n) for n, v in env.items()]) for env in bad])
    steps = [(f"It's false in {'one row' if len(bad) == 1 else f'{len(bad)} rows'} of its truth table.", None), ("Rule out each of these rows: at least one letter has to be different. Join them with and.", out)]
    return out, steps, "This is the conjunctive normal form.", _table(names, rows, t)


def _covers(p: tuple, k: tuple) -> bool:
    return all(a is None or a == b for a, b in zip(p, k))


def _merged(rows: list[tuple]) -> list[tuple]:
    """Every group of rows that can be described with as few letters as possible. None stands for a letter that doesn't matter."""
    now, out = list(rows), []
    while now:
        used, after = set(), []
        for a, b in itertools.combinations(now, 2):
            apart = [i for i in range(len(a)) if a[i] != b[i]]
            if len(apart) == 1 and a[apart[0]] is not None and b[apart[0]] is not None:
                used |= {a, b}
                both = (*a[:apart[0]], None, *a[apart[0] + 1:])
                if both not in after:
                    after.append(both)
        out += [r for r in now if r not in used]
        now = after
    return out


def minimize(t) -> tuple:
    """The shortest statement with only and, or and not that joins groups of rows with or."""
    names, rows = cases(t, most=MAX_SHORT)
    good = [tuple(env.values()) for env in rows if truth(t, env)]
    if not good or len(good) == len(rows):
        return bool(good), [], "It is always true." if good else "It is never true.", None
    groups = _merged(good)
    size = lambda chosen: sum(v is not None for g in chosen for v in g)  # noqa: E731
    best: tuple = ()
    for count in range(1, len(groups) + 1):
        fits = [c for c in itertools.combinations(groups, count) if all(any(_covers(g, k) for g in c) for k in good)]
        if fits:
            best = min(fits, key=size)
            break
    out = _joined("or", [_rows([{n: v for n, v in zip(names, g) if v is not None}]) for g in best])
    steps = [("Describe each row where it's true.", _rows([dict(zip(names, k)) for k in good])),
             ("If two groups differ in one letter only, this letter doesn't matter there. Keep as few groups as you need for all the rows.", out)]
    return out, steps, "", _table(names, rows, t, out)


# --- moving a not inside --------------------------------------------------------

def _push(t):
    """The first ``not`` from outside that can move further in: the new tree and what was done."""
    if t[0] == "not":
        x = t[1]
        kind = x[0]
        if kind == "not":
            return x[1], "Two nots cancel each other."
        if kind == "and":
            return ("or", *(("not", p) for p in x[1:])), "Not all of them: at least one is false. So and becomes or."
        if kind == "or":
            return ("and", *(("not", p) for p in x[1:])), "Not even one of them: all are false. So or becomes and."
        if kind == "imp":
            return ("and", x[1], ("not", x[2])), "An arrow is false in one case only: the first part is true, and the second one isn't."
        if kind == "iff":
            return ("iff", x[1], ("not", x[2])), "They don't agree, so one agrees with the opposite of the other."
        if kind == "word":
            return (FALSE if x == TRUE else TRUE), "The opposite of true is false."
        if kind == "rel" and " " not in x[1]:
            return ("rel", _OPPOSITE[x[1]], *x[2:]), "Turn the sign around. An equals sign changes sides, too."
        return None
    if t[0] not in LOGIC:
        return None
    for k in range(1, len(t)):
        if found := _push(t[k]):
            return (*t[:k], found[0], *t[k + 1:]), found[1]
    return None


def _flat(t):
    """Without brackets that aren't needed, as in ``(p or q) or r``."""
    if t[0] not in LOGIC:
        return t
    kids = [_flat(x) for x in t[1:]]
    if t[0] in ("and", "or"):
        kids = [y for x in kids for y in (x[1:] if x[0] == t[0] else (x,))]
    return (t[0], *kids)


def negate(t) -> tuple:
    if t[0] not in LOGIC and t[0] not in ("rel", "sym", "word"):
        raise MathSyntaxError("This needs a statement, such as p -> q or x > 3.")
    now, steps = ("not", t), []
    while found := _push(now):
        now = _flat(found[0])
        steps.append((found[1], now))
        if len(steps) > 40:
            raise MathLimitError("That statement has too many parts.")
    return now, steps, "", None


# --- what follows ----------------------------------------------------------------

def follows(premises: list, end) -> tuple:
    names, rows = cases(*premises, end)
    left = [env for env in rows if all(truth(p, env) for p in premises)]
    wrong = [env for env in left if not truth(end, env)]
    count = f"{'All the premises are' if len(premises) > 1 else 'The premise is'} true in {'one row' if len(left) == 1 else f'{len(left)} rows'}."
    if not left:
        return True, [], "The premises are never true together, so anything follows from them.", _table(names, rows, *premises, end)
    if wrong:
        steps = [(count, None), (f"In one of them, the conclusion is false: {_in_words(wrong[0])}.", None)]
        return False, steps, "So it doesn't follow. This row is a counterexample.", _table(names, rows, *premises, end)
    return True, [(count, None), ("The conclusion is true there, too.", None)], "So it always follows, whatever the letters mean.", _table(names, rows, *premises, end)


# --- for all, there is -------------------------------------------------------------

def _listed(ks: list[str]) -> str:
    return ks[0] if len(ks) == 1 else f"{', '.join(ks[:-1])} and {ks[-1]}"


def each(kind: str, letter: str, values: list, put: Callable, check: Callable) -> tuple:
    """Try a statement with every value. ``put`` writes the value into it, and ``check`` says whether it's true then."""
    name = lambda v: f"{letter} = {to_text(tree_of(v))}"  # noqa: E731
    want = kind == "exists"
    hits = []
    for v in values:
        if check(put(v)) == want:
            hits.append(v)
            if len(hits) > 3:
                break
    if not values:
        return kind == "forall", [], "There is nothing to try, so " + ("no number breaks it." if kind == "forall" else "no number makes it true."), None
    if not hits:
        few = f"It's {'true' if kind == 'forall' else 'false'} for {'the only value' if len(values) == 1 else f'all {len(values)} values'}."
        return kind == "forall", [], few if kind == "exists" else few + " To know it for all numbers, you'd need a proof.", None
    shown = _listed([to_text(tree_of(v)) for v in hits[:3]]) if len(hits) <= 3 else ", ".join(to_text(tree_of(v)) for v in hits[:3]) + " and more"
    steps = [(f"Put in {name(hits[0])}.", put(hits[0]))]
    word = "true" if want else "false"
    return want, steps, f"It's {word} for {letter} = {shown}. One {'example' if want else 'counterexample'} is enough.", None


# --- induction -----------------------------------------------------------------------

def induction(term: Expr, k: str, start: int, formula: Expr) -> tuple:
    """Whether a formula for a sum passes both steps of a proof by induction."""
    names = letters(formula)
    if len(names) != 1 or names == [k] or any(x != k for x in letters(term)):
        raise MathSyntaxError("The formula needs one letter for the last number, and the terms another one that counts.", hint="An example: induction(2k - 1, k, 1, n^2).")
    n = names[0]
    after = add(sym(n), ONE)
    first, said = simplify(subs(term, {k: num(start)})), simplify(subs(formula, {n: num(start)}))
    steps: list = [(f"The first step: for {n} = {start}, the formula gives this.", tree_of(said))]
    if not same_value(first, said):
        return False, steps, f"But the sum starts with {to_text(tree_of(first))}, so the formula is wrong from the beginning.", None
    steps.append(("That's the first term, so it's right there. Now suppose that the formula is right for some number, and add the next term.",
                  ("add", tree_of(formula), tree_of(subs(term, {k: after})))))
    left, right = add(formula, subs(term, {k: after})), subs(formula, {n: after})
    if same_value(_one_factorial(left, n), _one_factorial(right, n)):
        steps.append((f"That's exactly what the formula says for {n} + 1.", tree_of(simplify(right))))
        return True, steps, f"Each number passes it on to the next one, so the formula is right for all of them from {start} on.", None
    steps.append((f"But for {n} + 1, the formula says this, and it isn't the same.", tree_of(simplify(right))))
    return False, steps, _first_miss(term, k, start, formula, n), None


def _one_factorial(e: Expr, n: str) -> Expr:
    """``(n + 1)!`` and ``(n + 2)!`` written with ``n!``, so that they can be compared."""
    one, two = add(sym(n), ONE), add(sym(n), num(2))
    small = fn("factorial", sym(n))
    e = subs(e, {fn("factorial", two).key: mul(two, one, small), fn("factorial", one).key: mul(one, small)})
    return subs(e, {small.key: sym("F")})


def _first_miss(term: Expr, k: str, start: int, formula: Expr, n: str) -> str:
    total: Expr = num(0)
    for v in range(start, start + 50):
        total = simplify(add(total, subs(term, {k: num(v)})))
        said = simplify(subs(formula, {n: num(v)}))
        if not same_value(total, said):
            return f"It fails for {n} = {v}: the sum is {to_text(tree_of(total))}, and the formula gives {to_text(tree_of(said))}."
    raise MathUnsolvedError("Whether both sides are the same can't be decided here.")
