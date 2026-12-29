"""The tools for infinite sums against long sums, tables and searches."""
import itertools
import math
import random
import re
from fractions import Fraction as Q

import pytest

from sparkquill.errors import MathDomainError, MathError, MathLimitError, MathSyntaxError, SparkQuillError
from sparkquill.mathkit import run

from .test_total_lessons import greedy, pieces, product, shuffled


@pytest.mark.parametrize(("line", "rule", "start"), [
    ("1/(n(n + 1))", lambda n: 1 / (n * (n + 1)), 1), ("1/(n(n + 5))", lambda n: 1 / (n * (n + 5)), 3), ("2/(n(n + 1)(n + 2))", lambda n: 2 / (n * (n + 1) * (n + 2)), 1),
    ("(2n + 1)/(n^2*(n + 1)^2)", lambda n: (2 * n + 1) / (n * (n + 1)) ** 2, 1), ("1/(4n^2 - 1)", lambda n: 1 / (4 * n * n - 1), 1), ("1/(n^2 - 1)", lambda n: 1 / (n * n - 1), 2),
    ("1/(n + 1)^2 - 1/(n + 3)^2", lambda n: 1 / (n + 1) ** 2 - 1 / (n + 3) ** 2, 1),
])
def test_telescopes(line, rule, start):
    r = run(f"telescope({line}, {start})")
    # Twice the long sum minus the short one takes away the error that shrinks like 1/N.
    short, long = (math.fsum(rule(n) for n in range(start, start + size)) for size in (20000, 40000))
    assert float(Q(r.text)) == pytest.approx(2 * long - short, abs=1e-7)


def test_condensing_keeps_the_answer():
    for line, new, word in (("1/n^2", lambda k: 2 ** -k, "converges"), ("1/sqrt(n)", lambda k: 2 ** (k / 2), "diverges"), ("1/(n*ln(n))", lambda k: 1 / (k * math.log(2)), "diverges"),
                            ("1/(n*ln(n)^2)", lambda k: 1 / (k * math.log(2)) ** 2, "converges"), ("3/n^(3/2)", lambda k: 3 * 2 ** (-k / 2), "converges")):
        r = run(f"condense({line})")
        text = r.text.replace("^", "**").replace("ln", "math.log").replace("sqrt", "math.sqrt")
        text = re.sub(r"(\d)k", r"\1*k", text)
        for k in (1, 2, 5, 9):
            assert eval(text, {"math": math, "k": k}) == pytest.approx(new(k)), (line, r.text)
        assert word in r.note


#: Series with a rule. The rest is worked out from very many terms.
RESTS = [("1/n^2", lambda n: 1 / n ** 2), ("5/(n + 2)^3", lambda n: 5 / (n + 2) ** 3), ("-1/n^4", lambda n: -1 / n ** 4), ("(-1)^n/n", lambda n: (-1) ** n / n), ("(-1)^(n + 1)*n/(n^2 + 9)", lambda n: (-1) ** (n + 1) * n / (n * n + 9)),
         ("3/4^n", lambda n: 3 * 0.25 ** n), ("(-2/3)^n", lambda n: (-2 / 3) ** n)]


@pytest.mark.parametrize(("line", "rule"), RESTS, ids=[r[0] for r in RESTS])
def test_what_is_still_missing(line, rule):
    def rest(n: int) -> float:
        far = 40000 if n < 100 else 200000
        # Half of the first term that's missing makes a sum with changing signs much better.
        return math.fsum(rule(k) for k in range(n + 1, far)) + rule(far) / 2
    for n in (4, 11, 60):
        text = run(f"restafter({line}, {n})").text
        if "rest" in text:
            low, high = (float(Q(t)) for t in text.split(" < rest < "))
            assert low - 3e-5 < rest(n) < high + 3e-5 and (n < 60 or high - low < 0.02), (n, text)
        else:
            assert float(Q(text)) == pytest.approx(rest(n), rel=1e-6)
    for error in (Q(1, 10), Q(1, 300)):
        n = int(run(f"enoughterms({line}, {error})").text)
        assert abs(rest(n)) < error + Q(1, 10 ** 5), (error, n)
        # It isn't generous for nothing: a quarter of the terms wouldn't do.
        if n >= 8:
            assert abs(rest(n // 4)) > error / 2


def test_how_many_terms_exactly():
    for error in (Q(1, 7), Q(1, 100), Q(3, 1000)):
        for line, bound in (("(-1)^n/n", lambda n: Q(1, n + 1)), ("1/n^2", lambda n: Q(1, n)), ("1/2^n", lambda n: Q(1, 2 ** n)), ("(-1)^n/n^2", lambda n: Q(1, (n + 1) ** 2))):
            assert int(run(f"enoughterms({line}, {error})").text) == next(n for n in itertools.count(1) if bound(n) < error), (line, error)


def test_roots_and_ratios():
    for line, log in (("(3 + (-1)^n)/4^n", lambda n: math.log(3 + (-1) ** n) - n * math.log(4)), ("n^5/3^n", lambda n: 5 * math.log(n) - n * math.log(3)), ("1/n^2", lambda n: -2 * math.log(n)),
                      ("(1 + (-1)^n)/2^n + (1 - (-1)^n)*n/3^n", lambda n: math.log(2) - n * math.log(2) if n % 2 == 0 else math.log(2 * n) - n * math.log(3))):
        r = run(f"rootratio({line})")
        far = 10 ** 6
        assert float(Q(r.text)) == pytest.approx(max(math.exp(log(n) / n) for n in (far, far + 1)), abs=1e-3)
        said = re.search(r"a\(n\) (?:goes|comes back) to (.+)\.", r.steps[1][0])[1]
        want = sorted(math.exp(min(log(n + 1) - log(n), 99)) for n in (far, far + 1))
        found = [math.inf if t == "inf" else float(Q(t)) for t in re.split(", | and ", said)]
        assert all(min(abs(w - f) for f in found) < 1e-3 or w > 1e9 and math.inf in found for w in want), (line, said, want)


def test_other_orders_of_the_same_terms():
    for goal in ("2", "0", "-1", "1/3"):
        r, terms = run(f"greedy({goal}, 40)"), greedy(Q(goal), 40)
        assert float(r.text) == pytest.approx(float(sum(terms)), abs=1e-5)
        assert [Q(row[1]) for row in r.table["rows"]] == terms[:15] + terms[-3:]
    for p, q in ((1, 1), (2, 1), (1, 4), (3, 5), (7, 2)):
        text = run(f"reorder({p}, {q})").text.replace("ln", "math.log")
        assert eval(text, {"math": math}) == pytest.approx(shuffled(p, q), abs=1e-5)


def test_products():
    a, b = [Q(1, 2 ** n) for n in range(9)], [Q((-1) ** n, n + 1) for n in range(9)]
    assert [Q(row[3]) for row in run("seriesproduct(1/2^n, (-1)^n/(n + 1), 9)").table["rows"]] == product(a, b)
    signs = [(-1) ** n / (n + 1) ** 0.5 for n in range(8)]
    found = [float(row[3]) for row in run("seriesproduct((-1)^n/sqrt(n + 1), (-1)^n/sqrt(n + 1), 8)").table["rows"]]
    assert found == pytest.approx(product(signs, signs), abs=1e-4)


def test_who_is_in_the_cantor_set():
    ends = pieces(10)
    rng = random.Random(5)
    for q in {Q(rng.randint(0, d), d) for d in range(2, 90)} | {Q(1, 4), Q(1, 13), Q(7, 9), Q(1, 82), Q(1), Q(0)}:
        inside = any(a <= q <= b for a, b in ends)
        assert run(f"cantor({q})").text == ("yes" if inside else "no"), q
    for n in (0, 1, 4, 9):
        assert Q(run(f"dust({n})").text) == sum(b - a for a, b in pieces(n))


def test_lists_and_blankets():
    numbers = ["0.31", "1/3", "0.777", "5/9", "0", "0.12345", "0.99999"]
    new = run(f"offthelist([{', '.join(numbers)}])").text
    assert set(new[2:]) <= {"4", "5"} and len(new) == 2 + len(numbers)
    assert all(int(Q(t) * 10 ** (i + 1)) % 10 != int(new[2 + i]) for i, t in enumerate(numbers))
    r = run("blanket(1/10, 20)")
    seen = [Q(row[1]) for row in r.table["rows"]]
    assert seen == [Q(a, b) for b in range(2, 12) for a in range(1, b) if math.gcd(a, b) == 1][:20]
    assert Q(r.text) == sum(Q(1, 10) / 2 ** k for k in range(1, 21))


@pytest.mark.parametrize(("line", "error"), [
    ("telescope(1/n^2)", MathDomainError), ("telescope(n/(n + 1))", MathDomainError), ("telescope(1/(n(n - 3)))", MathDomainError), ("telescope(1/(n(n + 1000)))", MathLimitError), ("telescope(1/2^n)", MathDomainError),
    ("condense(n)", MathDomainError), ("condense((-1)^n/n)", MathDomainError), ("restafter(1/n, 5)", MathDomainError), ("restafter((-1)^n, 5)", MathDomainError), ("restafter(1/n^2, 0)", MathDomainError),
    ("enoughterms(1/n^2, 0)", MathDomainError), ("rootratio(1/n!)", MathError), ("greedy(9, 10)", MathLimitError), ("greedy(1, 0)", MathLimitError), ("reorder(0, 1)", MathLimitError),
    ("seriesproduct(1/n, 1, 3)", MathError), ("seriesproduct(n, k, 3)", MathDomainError), ("cantor(2)", MathDomainError), ("cantor(sqrt(2)/2)", MathDomainError), ("dust(99)", MathLimitError),
    ("offthelist([])", MathDomainError), ("offthelist([1, 2])", MathDomainError), ("blanket(0, 3)", MathDomainError), ("blanket(1/2, 99)", MathLimitError), ("dust(1, 2)", MathSyntaxError),
])
def test_what_cant_be_done_is_an_error_of_its_own(line, error):
    with pytest.raises(error) as e:
        run(line)
    assert isinstance(e.value, SparkQuillError) and str(e.value)
