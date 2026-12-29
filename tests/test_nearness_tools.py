"""The tools for edges and limits of sequences against a search through many terms."""
import math
import random
import re
from fractions import Fraction as Q

import pytest

from sparkquill.errors import MathDomainError, MathError, MathLimitError, MathSyntaxError, SparkQuillError
from sparkquill.mathkit import run

from .test_nearness_lessons import between, place

#: Sequences as they're typed, with their rule and their limit. None of them does anything new after 3000 terms.
SEQUENCES = [
    ("(2n + 1)/(n + 3)", lambda n: Q(2 * n + 1, n + 3), 2), ("1/n", lambda n: Q(1, n), 0), ("(-1)^n/n", lambda n: Q((-1) ** n, n), 0), ("n/2^n", lambda n: Q(n, 2 ** n), 0),
    ("(n^2 + 1)/(2n^2 - n)", lambda n: Q(n * n + 1, 2 * n * n - n), Q(1, 2)), ("(1 + 2*(-1)^n)/n", lambda n: Q(1 + 2 * (-1) ** n, n), 0), ("3 - 5/(n + 2)", lambda n: 3 - Q(5, n + 2), 3),
    ("(-1/2)^n", lambda n: Q(-1, 2) ** n, 0), ("10n/(n^2 + 40)", lambda n: Q(10 * n, n * n + 40), 0), ("n^2/3^n - 1", lambda n: Q(n * n, 3 ** n) - 1, -1), ("7", lambda n: Q(7), 7),
    ("4/(2n - 7)", lambda n: Q(4, 2 * n - 7), 0),
]
#: And some without a limit.
OTHERS = [
    ("n^2", lambda n: Q(n * n)), ("-n", lambda n: Q(-n)), ("n^2 - 7n", lambda n: Q(n * n - 7 * n)), ("(-1)^n", lambda n: Q((-1) ** n)), ("(-1)^n*(1 + 1/n)", lambda n: (-1) ** n * (1 + Q(1, n))),
    ("3n + (-1)^n", lambda n: Q(3 * n + (-1) ** n)), ("(-1)^n*n/(n + 1)", lambda n: (-1) ** n * Q(n, n + 1)), ("(-1)^n*n", lambda n: Q((-1) ** n * n)),
]
number = lambda text: Q(text) if re.fullmatch(r"-?\d+(/\d+)?", text) else text  # noqa: E731


@pytest.mark.parametrize(("line", "seq", "end"), [*SEQUENCES, *((*s, None) for s in OTHERS)], ids=lambda s: s if isinstance(s, str) else "")
def test_edges_of_a_sequence(line, seq, end):
    terms = [seq(n) for n in range(1, 3000)]
    for tool, side in (("supremum", max), ("infimum", min)):
        found = number(run(f"{tool}({line})").text)
        best = side(terms)
        if isinstance(found, str):
            # No bound: the terms get as large as you like.
            assert abs(best) >= 2990 and re.search("no|inf", found), (tool, found)
        else:
            assert side(best, found) == found and abs(best - found) < Q(1, 250), (tool, found)
            note = run(f"{tool}({line})").note
            assert (found in terms) == ("belongs" in note or "It's a member" in note or "maximum" in note and "no maximum" not in note or "minimum" in note and "no minimum" not in note), note


@pytest.mark.parametrize(("line", "seq", "end"), SEQUENCES, ids=lambda s: s if isinstance(s, str) else "")
def test_the_place_for_epsilon(line, seq, end):
    for near in (Q(1, 2), Q(1, 7), Q(1, 40), Q(3, 200)):
        assert int(run(f"fromwhere({line}, {near})").text) == place(seq, end, near), near
        # Two terms from there on are never that far apart, and one place earlier, some of them are.
        n = int(run(f"cauchyfrom({line}, {near})").text)
        tails = [[seq(k) for k in range(m, 3000)] + [Q(end)] for m in (n, n - 1) if m]
        wide = [max(t) - min(t) for t in tails]
        assert wide[0] <= near and (len(wide) == 1 or wide[1] >= near), (near, n)


@pytest.mark.parametrize(("line", "seq"), [s[:2] for s in SEQUENCES + OTHERS], ids=lambda s: s if isinstance(s, str) else "")
def test_which_way_it_goes(line, seq):
    said = run(f"rising({line})").text
    steps = [seq(n + 1) - seq(n) for n in range(1, 400)]
    start = int(re.search(r"n = (\d+)", said)[1]) if "from" in said else 1
    late = steps[start - 1:]
    if said.startswith("rising"):
        assert all(s > 0 for s in late) and (start == 1 or steps[start - 2] <= 0)
    elif said.startswith("falling"):
        assert all(s < 0 for s in late) and (start == 1 or steps[start - 2] >= 0)
    else:
        assert not all(s > 0 for s in steps[300:]) and not all(s < 0 for s in steps[300:])


def test_cluster_points():
    for line, rule in (("(-1)^n*n/(n + 1)", lambda n: (-1) ** n * n / (n + 1)), ("cos(n*pi/3)", lambda n: math.cos(n % 6 * math.pi / 3)), ("(-1/2)^n", lambda n: (-0.5) ** min(n, 900))):
        far = 24 * 10 ** 7
        want = sorted({round(rule(far + k), 5) + 0.0 for k in range(24)})
        text = run(f"clusters({line})").text
        found = sorted(_size(part) for part in text.strip("{}").split(", "))
        assert [round(f, 5) + 0.0 for f in found] == want, line


def _size(text: str) -> float:
    return eval(text.replace("sqrt", "math.sqrt").replace("^", "**"), {"math": math})


def test_fractions_in_gaps():
    rng = random.Random(3)
    for _ in range(60):
        a = Q(rng.randint(-300, 300), rng.randint(1, 60))
        b = a + Q(1, rng.randint(2, 90))
        r = run(f"fractionin({a}, {b})")
        best = Q(r.text)
        # The simplest one: no fraction in the gap has a smaller number below the line.
        assert a < best < b and all(math.ceil(b * k) - math.floor(a * k) <= 1 for k in range(1, best.denominator)), (a, b)
        n = int(re.search(r"1/(\d+)", r.steps[1][0])[1])
        assert Q(1, n) < b - a and a < between(a, b) < b


def test_roots_and_e():
    for a, x in ((2, 1), (10, 3), (7, 2), (9, 3)):
        rows = run(f"babylon({a}, {x}, 4)").table["rows"]
        v = Q(x)
        for row in rows:
            assert row[1] == "a long fraction" or Q(row[1]) == v
            v = (v + a / v) / 2
    for n in (1, 2, 10, 100, 1000):
        low, high = (Q(t) for t in re.fullmatch(r"([\d.]+) < e < ([\d.]+)", run(f"ebounds({n})").text).groups())
        true = (1 + Q(1, n)) ** n, (1 + Q(1, n)) ** (n + 1)
        assert low <= true[0] < low + Q(1, 10 ** 7) and high - Q(1, 10 ** 7) < true[1] <= high


@pytest.mark.parametrize(("line", "error"), [
    ("supremum({})", MathDomainError), ("supremum(1/(n - 3))", MathError), ("supremum(n*x)", MathError), ("fromwhere(1/n, 0)", MathDomainError), ("fromwhere(n, 1/2)", MathDomainError),
    ("fromwhere((-1)^n, 1/2)", MathDomainError), ("cauchyfrom((-1)^n, 1/10)", MathDomainError), ("clusters(cos(n))", MathError), ("fractionin(1/2, 1/2)", MathDomainError), ("babylon(-2, 1, 3)", MathDomainError),
    ("babylon(2, 1, 50)", MathLimitError), ("ebounds(5000)", MathLimitError), ("rising(n, 2)", MathSyntaxError),
])
def test_what_cant_be_done_is_an_error_of_its_own(line, error):
    with pytest.raises(error) as e:
        run(line)
    assert isinstance(e.value, SparkQuillError) and str(e.value)
