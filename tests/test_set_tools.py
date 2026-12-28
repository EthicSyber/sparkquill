"""The math tools for sets and relations against Python's own sets, with random ones from a fixed seed."""
import itertools
import random

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError, SparkQuillError
from sparkquill.mathkit import check_answer, run

from .test_set_lessons import after, antisymmetric, every_step, kind, reflexive, symmetric, transitive, without_shortcuts
from .texsets import typed

SEEDS = range(60)
KINDS = {"both": "bijective", "injective": "injective", "surjective": "surjective", "neither": "neither injective nor surjective"}


def write(x) -> str:
    """A set, a pair or a number the way that people type it, in any order."""
    if isinstance(x, (set, frozenset)):
        return "{" + ", ".join(map(write, x)) + "}"
    return "(" + ", ".join(map(write, x)) + ")" if isinstance(x, tuple) else str(x)


def found(tool: str, *values):
    return typed(run(f"{tool}({', '.join(map(write, values))})").text)


def some(rng, items, most=6) -> set:
    items = [*items]
    return set(rng.sample(items, rng.randint(0, min(most, len(items)))))


@pytest.mark.parametrize("seed", SEEDS)
def test_two_sets(seed):
    rng = random.Random(seed)
    a, b = (some(rng, [*range(-3, 6), "p", "q", (1, 2)]) for _ in "ab")
    assert found("union", a, b) == a | b and found("intersect", a, b) == a & b
    assert found("difference", a, b) == a - b and found("symdiff", a, b) == a ^ b and found("complement", a, a | b) == b - a
    assert run(f"size({write(a)})").text == str(len(a))
    assert run(f"subset({write(a)}, {write(b)})").text == str(a <= b).lower() and run(f"sameset({write(a)}, {write(b)})").text == str(a == b).lower()
    assert found("pairs", a, b) == set(itertools.product(a, b))
    assert found("powerset", a) == {frozenset(c) for n in range(len(a) + 1) for c in itertools.combinations(a, n)}


@pytest.mark.parametrize("seed", SEEDS)
def test_a_relation(seed):
    rng = random.Random(seed)
    on = range(1, 5)
    r, s = (some(rng, itertools.product(on, repeat=2), 7) for _ in "rs")
    has = {name for name, test in (("reflexive", reflexive), ("symmetric", symmetric), ("antisymmetric", antisymmetric), ("transitive", transitive)) if test(r, on)}
    assert set(run(f"properties({write(r)}, {write({*on})})").text.split(", ")) == (has or {"none of them"})
    assert found("inverse", r) == {(b, a) for a, b in r} and found("compose", s, r) == after(s, r) and found("closure", r) == every_step(r)


@pytest.mark.parametrize("seed", SEEDS)
def test_classes_and_orders(seed):
    rng = random.Random(seed)
    drawer = {k: rng.randint(1, 3) for k in range(1, 7)}
    same = {(a, b) for a in drawer for b in drawer if drawer[a] == drawer[b]}
    assert found("classes", same) == {frozenset(b for b in drawer if drawer[b] == drawer[a]) for a in drawer}
    line = rng.sample("abcdf", 5)
    before = {(a, b) for a, b in itertools.combinations(line, 2) if rng.random() < 0.4} | {(line[0], line[4])}
    order = run(f"toposort({write(before)})").text.strip("[]").split(", ")
    assert set(order) == set(itertools.chain(*before)) and all(order.index(a) < order.index(b) for a, b in before)
    whole = every_step(before)
    assert found("hasse", whole | {(a, a) for a in line}) == without_shortcuts(whole)


@pytest.mark.parametrize("seed", SEEDS)
def test_a_function(seed):
    rng = random.Random(seed)
    on, goals = range(1, rng.randint(2, 5)), "abc"[:rng.randint(1, 3)]
    f = {(a, rng.choice(goals)) for a in on}
    assert run(f"mapping({write(f)}, {write({*on})}, {write({*goals})})").text == KINDS[kind(f, on, goals)]


@pytest.mark.parametrize("line, error, said", [
    ("union({1}, 2)", MathSyntaxError, "needs a set"), ("size(3)", MathSyntaxError, "needs a set"), ("closure({1, 2})", MathSyntaxError, "needs a set of pairs"),
    ("compose({(1, 2)}, {3})", MathSyntaxError, "needs a set of pairs"), ("relate(x + 1, x, y, {1})", MathSyntaxError, "true or false"),
    ("powerset({1, 2, 3, 4, 5, 6, 7, 8, 9})", MathLimitError, "at most 8"), ("complement({1, 9}, {1, 2})", MathDomainError, "9 is in the first set"),
    ("mapping({(1, a), (5, b)}, {1, 2}, {a, b})", MathDomainError, "5 is in the pair (5, b)"), ("toposort({(a, b), (b, a)})", MathDomainError, "in a circle: a, b, a"),
    ("classes({(1, 2)})", MathDomainError, "isn't reflexive"),
])
def test_what_does_not_work_is_explained(line, error, said):
    with pytest.raises(error, match=said.replace("(", r"\(").replace(")", r"\)")) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError)


@pytest.mark.parametrize("answer, accepted, verdict", [
    ("{(2, b), (1, a)}", "{(1, a), (2, b)}", "right"), ("{(a, 1), (b, 2)}", "{(1, a), (2, b)}", "wrong"), ("{{2, 1}, {3}}", "{{1, 2}, {3}}", "right"),
    ("{{1}, {2, 3}}", "{{1, 2}, {3}}", "wrong"), ("{ }", "{}", "right"), ("{{}}", "{}", "wrong"), ("{3, 1, 1}", "{1, 3}", "right"),
])
def test_typed_sets_are_compared_by_their_members(answer, accepted, verdict):
    assert check_answer(answer, accepted) == verdict
