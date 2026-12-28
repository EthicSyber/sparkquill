"""The math tools for counting against plain counting, one case after the other, with random questions from a fixed seed."""
import itertools
import math
import random
from fractions import Fraction

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathShapeError, MathUnsolvedError, SparkQuillError
from sparkquill.mathkit import check_answer, run

from .test_counting_lessons import groups, matched, onto, ordered, pay, sums, wrong_hats
from .test_set_tools import found


def text(line: str) -> str:
    return run(line).text


def write(values) -> str:
    return f"[{', '.join(map(str, values))}]"


@pytest.mark.parametrize("n", range(7))
def test_every_small_number(n):
    assert text(f"derange({n})") == str(wrong_hats(n)) and text(f"catalan({n})") == str(len(matched(n)))
    assert text(f"partitions({n})") == str(len(sums(n))) and text(f"bell({n})") == str(sum(groups(n, k) for k in range(n + 1)))
    for k in range(6):
        assert text(f"stirling({n}, {k})") == str(groups(n, k)) and text(f"surjections({n}, {k})") == str(onto(n, k))
        assert text(f"partitions({n}, {k})") == str(sum(len(s) == k for s in sums(n)))
        assert text(f"multichoose({n}, {k})") == str(sum(1 for _ in itertools.combinations_with_replacement(range(n), k)))
        assert text(f"pigeonhole({n}, {k + 1})") == str(math.ceil(n / (k + 1)))


def test_choices_and_orders_are_listed():
    for k in range(5):
        assert found("choices", {1, 2, 3, "a"}, k) == {frozenset(c) for c in itertools.combinations((1, 2, 3, "a"), k)}
        if k > 1:
            assert found("orders", {1, 2, 3, "a"}, k) == {* itertools.permutations((1, 2, 3, "a"), k)}


@pytest.mark.parametrize("seed", range(40))
def test_coins(seed):
    rng = random.Random(seed)
    coins, amount = rng.sample(range(1, 9), rng.randint(1, 3)), rng.randint(0, 20)
    assert text(f"change({amount}, {{{', '.join(map(str, coins))}}})") == str(pay(amount, coins))


@pytest.mark.parametrize("seed", range(60))
def test_a_formula_gives_the_same_numbers_as_the_rule(seed):
    rng = random.Random(seed)
    roots = [rng.choice([-3, -2, -1, 1, 2, 3, 4, Fraction(1, 2)]) for _ in range(rng.randint(1, 3))]
    left = [Fraction(1)]
    for r in roots:  # multiply out the brackets (x - r)
        left = [(left[i] if i < len(left) else 0) - r * (left[i - 1] if i else 0) for i in range(len(left) + 1)]
    rule, start, extra = [-v for v in left[1:]], [Fraction(rng.randint(-5, 6)) for _ in roots], rng.choice([0, 0, 1, -4])
    row = [*start]
    while len(row) < 9:
        row.append(sum(a * b for a, b in zip(rule, reversed(row))) + extra)
    more = f", {extra}" if extra else ""
    assert text(f"unroll({write(rule)}, {write(start)}, 8{more})") == write(row)
    formula = text(f"recur({write(rule)}, {write(start)}{more})")
    for n, right in enumerate(row):
        assert check_answer(str(right), run(formula.replace("n", f"({n})")).text) == "right", (rule, start, formula, n)


def test_the_golden_ratio_gives_whole_numbers():
    formula = text("recur([1, 1], [0, 1])")
    env = {"sqrt": math.sqrt}
    values = [eval(formula.replace("^", "**").replace(")(", ")*("), env, {"n": n}) for n in range(12)]
    assert [round(v, 6) for v in values] == [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89]


def test_every_tool_explains_itself():
    for line in ("multichoose(4, 6)", "pigeonhole(30, 7)", "derange(5)", "stirling(5, 3)", "bell(4)", "surjections(5, 3)", "catalan(4)",
                 "change(10, {1, 2, 5})", "unroll([1, 1], [0, 1], 9)", "recur([5, -6], [2, 5])"):
        assert run(line).to_dict()["steps"], line
    assert all(run(line).note for line in ("choices({a, b, c}, 2)", "orders({a, b, c})", "partitions(5)", "partitions(7, 3)"))
    assert sum(len(ordered(n)) for n in range(1, 6)) == 31


@pytest.mark.parametrize("line,error", [
    ("derange(-1)", MathDomainError), ("bell(1/2)", MathDomainError), ("pigeonhole(5, 0)", MathDomainError), ("catalan(3000)", MathLimitError),
    ("change(5, {0, 1})", MathDomainError), ("recur([1, 2], [1])", MathShapeError), ("recur([1, 0], [1, 1])", MathDomainError), ("recur([0, -1], [1, 1])", MathUnsolvedError),
    ("unroll([1], [1], -1)", MathDomainError), ("choices({1, 2, 3}, -1)", MathDomainError),
])
def test_errors_say_what_is_wrong(line, error):
    with pytest.raises(error) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and str(caught.value).strip()
