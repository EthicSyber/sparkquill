r"""The lessons about series are right: every formula, table and answer is worked out again.

A sum without an end is added up with plain numbers, and what's still missing is worked out from how the sums settle. For a series that ends
in dots, what's left has to be as small as the next term. Whether a series converges is compared with ``converges``, and the reasons are
measured far out.
"""
import itertools
import math
import re

import pytest

from sparkquill.mathkit import run
from sparkquill.mathkit.expr import evalf, expr, letters as names_in

from .test_curve_lessons import rounded, table_of
from .test_derivative_lessons import number_of, practice, text_of
from .test_integral_lessons import INTEGRAL, equations
from .test_integration_lessons import add_up, end
from .test_math_lessons import CALCULUS, INLINE
from .texmath import is_near, value

UNIT = range(60, 76)
LESSONS = [p for p in CALCULUS if number_of(p) in UNIT]
SUM = re.compile(r"\\sum_\{([a-z])[=@](\d+)\}\^\{(\\infty|\w+)\}")
DOTS = re.compile(r"[+-] \\dots")
#: Definitions, rules for any function, and what a lesson puts in.
SAYS = {
    60: {r"s_n = \left(1 - \frac{1}{2}\right) + \left(\frac{1}{2} - \frac{1}{3}\right) + \left(\frac{1}{3} - \frac{1}{4}\right) + \dots + \left(\frac{1}{n} - \frac{1}{n + 1}\right) = 1 - \frac{1}{n + 1}"},
    61: {"a_n = s_n - s_{n-1}"},
    62: {r"1 + \frac{1}{2} + \dots + \frac{1}{n} > \int_1^{n + 1} \frac{1}{x} \, dx = \ln(n + 1)", r"f(x) = \sin^2(\pi x)"},
    69: {"p(x) = c_0 + c_1 x + c_2 x^2 + c_3 x^3", r"p(x) = 1 + x + \frac{x^2}{2} + \frac{x^3}{6}", "p(0) = c_0 = 1", "p'(0) = c_1 = 1", "p''(0) = 2 c_2 = 1", "p'''(0) = 6 c_3 = 1", r"T_n(x) = \sum_{k=0}^{n} \frac{f^{(k)}(a)}{k!} (x - a)^k",
         "f(4) = 2", r"f'(4) = \frac{1}{4}", r"f''(4) = -\frac{1}{32}", "x - 4 = 0.2"},
    71: {r"x \le \sqrt[3]{0.006} \approx 0.18"},
    73: {r"\binom{n}{k} = \frac{n (n - 1) (n - 2) \cdots (n - k + 1)}{k!}"},
}
NAMES = re.compile(r"(?:[a-zLM]|f\(\w\))\s*=\s*[^=]*$")  # "x = 1" and "p = \frac{1}{2}" only name something
#: The center of a series that isn't 0.
CENTERS = {r"\sqrt{x} \approx": 4, r"\frac{e}{k!}": 1}
#: How each practice problem is solved. "sum" adds up what's in the problem, and "series" compares a function with the series in the answer.
LINES = {
    "60.1": "sum", "60.2": "sum", "60.3": "sum", "60.4": "sum", "60.5": "sum", "60.6": "sum", "60.7": "sum", "60.8": "limit(3n/(n + 2), n, inf)", "60.9": "2 + 2*sum(2*(3/4)^k, k, 1, inf)",
    "61.1": "k/(2k + 1)", "61.2": "1/sqrt(k)", "61.3": "(-1)^k", "61.4": "cos(1/k)", "61.5": "k^2/2^k", "61.6": "(1 + 1/k)^k", "61.7": "1/k^2", "61.8": "sum", "61.9": "sum(1/k, k, 1, 6)/2",
    "62.1": "1/k^3", "62.2": "1/cbrt(k)", "62.3": "1/(k*sqrt(k))", "62.4": "1/(k^2 + 1)", "62.5": "1/(k*ln(k)^2)", "62.6": "k*e^(-k^2)", "62.7": "ln(k)/k", "62.8": "integrate(1/x^3, 10, inf)", "62.9": "1/0.001",
    "63.1": "1/(k^2 + 3)", "63.2": "1/(2sqrt(k) - 1)", "63.3": "(k + 2)/(k^3 + 1)", "63.4": "k^2/(k^3 + 5)", "63.5": "1/(3^k + k)", "63.6": "sin(1/k^2)", "63.7": "1/ln(k)", "63.8": "ln(k)/k^3", "63.9": "(2^k + 1)/(3^k + 1)",
    "64.1": "(-1)^k/sqrt(k)", "64.2": "(-1)^k/k^3", "64.3": "(-1)^k*k/(2k + 1)", "64.4": "cos(k)/k^2", "64.5": "(-1)^k/ln(k)", "64.6": "(-2/3)^k", "64.7": "(-1)^k*k/(k^2 + 1)", "64.8": "1/(2*50 + 1)", "64.9": "sqrt(1/0.01) - 1",
    "65.1": "3^k/k!", "65.2": "k^5/4^k", "65.3": "k!/10^k", "65.4": "(k!)^2/(2k)!", "65.5": "2^k/k^2", "65.6": "((2k + 1)/(3k))^k", "65.7": "k^k/k!", "65.8": "(1 - 1/k)^(k^2)", "65.9": "word: converges(1/k^5) -> converges -> Nothing",
    "66.1": "k/(3k - 1)", "66.2": "5/4^k", "66.3": "1/k^0.9", "66.4": "(-1)^k/(2k + 1)", "66.5": "k^2/(k^4 + 1)", "66.6": "10^k/k!", "66.7": "1/(k + sqrt(k))", "66.8": "k*e^(-k)", "66.9": "ln(k)/sqrt(k)", "66.10": "1 - cos(1/k)",
    "67.1": "x^k/2^k", "67.2": "x^k/k^2", "67.3": "k*x^k", "67.4": "(x - 3)^k/k", "67.5": "(-1)^k*x^(2k)/(2k)!", "67.6": "(2x)^k/k", "67.7": "(-1)^k*x^(2k + 1)/(2k + 1)", "67.8": "k!*(x - 1)^k", "67.9": "(x + 2)^k/(k^2*3^k)",
    "68.1": "series", "68.2": "series", "68.3": "series", "68.4": "series", "68.5": "series", "68.6": "series", "68.7": "sum", "68.8": "sum", "68.9": "sum",
    "69.1": "taylor(e^x, 0, 4)", "69.2": "taylor(sin(x), 0, 5)", "69.3": "taylor(cos(2x), 0, 4)", "69.4": "taylor(ln(1 + x), 0, 3)", "69.5": "taylor(sqrt(x), 1, 2)", "69.6": "taylor(ln(x), 1, 3)", "69.7": "taylor(tan(x), 0, 3)",
    "69.8": "taylor(1/x, 2, 2)", "69.9": "2 + 3x + 8x^2/2!",
    "70.1": "series", "70.2": "series", "70.3": "series", "70.4": "series", "70.5": "sum", "70.6": "sum", "70.7": "sum", "70.8": "3*2!", "70.9": "-cos(0)",
    "71.1": "0.1^3/3!", "71.2": "0.2^4/4!", "71.3": "3*1^4/4!", "71.4": "0.1^3/3", "71.5": "1/4*0.1^2/2!", "71.6": "0.5^3/3!", "71.7": "5", "71.8": "6",
    "72.1": "taylor(e^(x^2), 0, 4)", "72.2": "taylor(x*sin(x), 0, 6)", "72.3": "taylor(cos(x^2), 0, 8)", "72.4": "taylor(e^x*cos(x), 0, 3)", "72.5": "taylor(e^x/(1 - x), 0, 2)", "72.6": "limit((e^x - 1 - x)/x^2, x, 0)",
    "72.7": "limit((cos(x) - 1 + x^2/2)/x^4, x, 0)", "72.8": "limit((x - atan(x))/x^3, x, 0)", "72.9": "integrate(taylor(sin(x^2), 0, 6), 0, 1)", "72.10": "8!/4!",
    "73.1": "taylor(1/sqrt(1 + x), 0, 2)", "73.2": "taylor((1 + x)^(1/3), 0, 2)", "73.3": "taylor(1/(1 + x)^2, 0, 3)", "73.4": "taylor(sqrt(1 - x^2), 0, 4)", "73.5": "taylor(sqrt(9 + x), 0, 2)", "73.6": "taylor(1/sqrt(1 - x^2), 0, 4)",
    "73.7": "1/2*(-1/2)*(-3/2)/3!", "73.8": "1 + 0.02/2 - 0.02^2/8", "73.9": "2^k*x^k*0.5^(k*0)",
    "74.1": "e^(i*pi/2)", "74.2": "e^(2pi*i)", "74.3": "e^(i*pi/3)", "74.4": "2e^(-i*pi/2)", "74.5": "e^(i*pi/4)*e^(3i*pi/4)", "74.6": "sqrt(2)*e^(i*pi/4)", "74.7": "-3", "74.8": "1 + i*sqrt(3)", "74.9": "1",
    "75.1": "sum", "75.2": "k/(k^2 + 1)", "75.3": "(-1)^k/cbrt(k)", "75.4": "k*2^k/3^k", "75.5": "(x + 1)^k/(k*2^k)", "75.6": "taylor(sin(2x), 0, 3)", "75.7": "sum", "75.8": "limit((ln(1 + x) - x)/x^2, x, 0)",
    "75.9": "integrate(taylor(cos(x^2), 0, 4), 0, 1)", "75.10": "0.1^4/4!", "75.11": "e^(3i*pi/2)",
}


# --- sums without an end --------------------------------------------------------

def settle(sums: list[float]) -> float:
    """The limit of sums that were taken after 2, 4, 8 and more terms (the epsilon algorithm)."""
    rows, best = [[0.0] * (len(sums) + 1), sums], sums[-1]
    while len(rows[-1]) > 1:
        older, row = rows[-2:]
        gaps = [b - a for a, b in itertools.pairwise(row)]
        if any(abs(g) < 1e-13 * max(1, abs(sums[-1])) for g in gaps):
            return row[-1] if len(rows) % 2 == 0 else best
        rows.append([older[i + 1] + 1 / g for i, g in enumerate(gaps)])
        best = rows[-1][-1] if len(rows) % 2 == 0 else best
    return best


def sum_up(term, start: int, stop: float = math.inf) -> float:
    if stop != math.inf:
        return sum(term(k) for k in range(start, round(stop) + 1))
    total, sums, last = 0.0, [], 1.0
    for n in range(4096):
        try:
            last = term(start + n)
        except OverflowError:  # a factorial is too large for a computer
            assert abs(last) < 1e-12
            break
        total += last
        if n + 1 >= 8 and (n + 1).bit_count() == 1:
            sums.append(total)
    return settle(sums) if abs(last) > 1e-14 else total


def plain(tex: str) -> str:
    tex = tex.replace(r"\infty", "10^{400}").replace(r"\left\vert", "|").replace(r"\right\vert", "|").replace(r"\varphi", " f ")
    return re.sub(r"^>\s*|\s*>$", "", tex.strip()).strip()


def size(tex: str, world: dict):
    """The value of one side. Sums and integrals are worked out first, and dots are left out."""
    tex = DOTS.sub("", plain(tex))
    if m := INTEGRAL.search(tex):
        low, high = (end(a or b, world) for a, b in ((m[1], m[2]), (m[3], m[4])))
        there = add_up(lambda v: size(m[5].strip() or "1", {**world, m[6]: v}), low, high)
        return size(f"{tex[:m.start()]} ({there:.13f}) {tex[m.end():]}", world)
    if m := SUM.search(tex.replace("10^{400}", r"\infty")):
        tex = tex.replace("10^{400}", r"\infty")
        depth, stop = 0, len(tex)
        for i in range(m.end(), len(tex)):  # the term ends at the next + or - outside of brackets
            depth += (tex[i] in "({") - (tex[i] in ")}")
            if depth < 0 or depth == 0 and tex[i] in "+-" and tex[m.end():i].strip():
                stop = i
                break
        last = math.inf if m[3] == r"\infty" else world[m[3]] if m[3].isalpha() else int(m[3])
        there = sum_up(lambda k: value(tex[m.end():stop], {**world, m[1]: k}), int(m[2]), last)
        return size(f"{tex[:m.start()]} ({there:.15f}) {tex[stop:]}", world)
    return value(tex, world)


def left_out(tex: str, x: float) -> float:
    """How large the part behind the dots can be."""
    degrees = [int(d or 1) for d in re.findall(r"x(?:\^(\d))?", tex)]
    if degrees:
        return 8 * x ** (max(degrees) + 1)
    return abs(value(re.split(r" [+-] ", DOTS.sub("", tex).strip())[-1], {}))


def check_equation(tex: str, lesson: int) -> bool:
    """Checks one equation, and says whether there was something to check."""
    tex = re.sub(r"\\begin\{aligned\}|\\end\{aligned\}|&(?!\w)", "", plain(tex)).strip()
    if tex in SAYS.get(lesson, ()) or NAMES.match(tex) and tex[0] not in "e":
        return False
    tex = re.sub(r"_\{([a-z])=", r"_{\1@", tex)  # this sign isn't one between two sides
    before, _, goes = tex.partition(r"\to")
    signs = re.findall(r"=|\\approx|\\le(?!f)", before)
    parts = [p.strip() for p in re.split(r"=|\\approx|\\le(?!f)", before)]
    if len(parts) == 1 and not goes:
        return False
    x = next((c for mark, c in CENTERS.items() if mark in tex), 0) + 0.03
    world = {"x": x, "k": 5, "n": 4, "p": 1.7, "a": 0.6, "b": 2.9, "r": 0.4, "f": 0.8, "c": 1.0, "m": 2.0, "v": 0.01, "i": 1j}
    if lesson != 72:
        parts = [re.sub(r"\\lim_\{k 10?.*?\}", "", p) for p in parts]
    stay = [i for i, p in enumerate(parts) if r"\text{" not in p and p not in ("s_n", "s_1", "s_2", "s_3", "s_4", "z", "E", r"\sqrt[k]{a_k}")]
    if re.match(r"s_(\w)", parts[0]):
        world["n"] = int(parts[0][-1]) if parts[0][-1].isdigit() else 4
        parts, signs, stay = [r"\sum_{k=1}^{n} \frac{1}{k(k + 1)}", *parts[1:]], signs, list(range(len(parts)))
    sizes = {i: size(parts[i], world) for i in stay}
    for i, j in itertools.pairwise(stay):
        room = 2e-6 * max(1, abs(sizes[j]))
        if any(DOTS.search(parts[n]) for n in (i, j)):
            room += max(left_out(parts[n], x) for n in (i, j) if DOTS.search(parts[n]))
        elif r"\approx" in signs[i:j]:  # a polynomial that is close by, or a rounded number
            room = 1e-3 if re.search("[xp]", tex) else 5e-3 if "E" in tex else rounded(parts[j])
        assert abs(sizes[i] - sizes[j]) <= room, f"CA{lesson}: {tex} {sizes}"
    if goes:
        far = size(parts[-1], {**world, "k": 1e6, "x": x})
        assert abs(far - size(goes, world)) < (1e-3 if lesson == 72 else 1e-4), f"CA{lesson}: {tex} is {far} far out"
    return len(stay) > 1 or bool(goes)


@pytest.mark.parametrize("lesson", UNIT)
def test_every_equation_is_true(lesson):
    todo = [t for t in equations(lesson) if r"\lim" not in t]
    assert sum(check_equation(t, lesson) for t in todo) >= 1


# --- tables and text ------------------------------------------------------------

def test_the_tables_are_right():
    for term, like, word in table_of(text_of(63), "| Term | Behaves like | So it |"):
        quotient = [value(term, {"k": k}) / value(like, {"k": k}) for k in (20, 30)] if "3^k" in term else [value(term, {"k": 1e6}) / value(like, {"k": 1e6})]
        assert abs(quotient[-1] - 1) < 1e-4, term
        assert run(f"converges({to_line(term)}, k)").text + "" == word, term
    for k, derivative, at, divided in table_of(text_of(69), "| k | Derivative | At 0 | Divided by k! |"):
        real = [math.cos, lambda v: -math.sin(v), lambda v: -math.cos(v), math.sin][int(k) % 4]
        assert is_near(value(derivative, {"x": 0.4}), real(0.4)) and is_near(value(at), real(0)) and is_near(value(divided), real(0) / math.factorial(int(k)))
    for n, most in table_of(text_of(71), "| n | At most |"):
        assert abs(3 / math.factorial(int(n) + 1) - float(most)) <= rounded(most)
    for function, series, _ in table_of(text_of(75), "| Function | Series | For |"):
        assert abs(value(function, {"x": 0.03, "p": 1.7}) - size(series, {"x": 0.03, "p": 1.7})) <= left_out(series, 0.03), function


def test_what_the_text_says_in_words():
    for line, said in [("sum(1/(k*(k + 2)), k, 1, inf)", "3/4"), ("sum(1/3^k, k, 2, inf)", "1/6"), ("sum(1/k, k, 1, 4)/2", "25/24"), ("sum(3/2^k + 1/3^k, k, 1, inf)", "7/2"), ("converges(1/(k*ln(k)), k, 2)", "diverges"), ("converges(1/k^1.001)", "converges"),
                       ("converges(1/(2^k + 1))", "converges"), ("converges(1/(sqrt(k) - 0.5))", "diverges"), ("converges(ln(k)/k^2)", "converges"), ("converges(1/(k^2 - 5))", "converges"), ("converges((-1)^k*k/(k + 1))", "diverges"),
                       ("converges(sin(k)/k^2)", "converges"), ("converges(k^2/2^k)", "converges"), ("converges(100^k/k!)", "converges"), ("converges(k!/k^k)", "converges"), ("converges((k/(2k + 1))^k)", "converges"), ("converges((k + 1)/sqrt(k^5 + 2))", "converges"),
                       ("converges((-1)^k*3^k/(k^2*2^k))", "diverges"), ("sum(1/((k + 1)*(k + 2)), k, 1, inf)", "1/2"), ("interval((x - 2)^k/(k*3^k), k, x)", "-1 <= x < 5"), ("interval(x^k/k!, k, x)", "all real numbers"), ("interval(k!*x^k, k, x)", "x = 0"),
                       ("interval(x^k, k, x)", "-1 < x < 1"), ("interval(x^k/k, k, x)", "-1 <= x < 1"), ("interval(x^k/k^2, k, x)", "-1 <= x <= 1"), ("sum(k/2^k, k, 1, inf)", "2"), ("sum((-1)^(k + 1)/k, k, 1, inf)", "ln(2)"),
                       ("taylor(e^x*sin(x), 0, 3)", "x^3/3 + x^2 + x"), ("limit((x - sin(x))/x^3, x, 0)", "1/6"), ("0.5^5/5!", "1/3840"), ("taylor(sqrt(4 + x), 0, 2)", "-x^2/64 + x/4 + 2"), ("diff(cos(x), x, 10) - cos(x)*0", "-cos(x)"), ("e^(i*pi) + 1", "0")]:
        assert run(line).text == said, f"{line}: {run(line).text}"
    harmonic = list(itertools.accumulate(1 / k for k in range(1, 12368)))
    assert harmonic[9] < 3 < harmonic[10] and harmonic[12365] < 10 < harmonic[12366]
    assert abs(math.log(272_400_600) + 0.5772156649 - 20) < 1e-7
    basel = sum(1 / k ** 2 for k in range(1, 11))
    assert [round(v, 4) for v in (basel, basel + 1 / 11, basel + 1 / 10)] == [1.5498, 1.6407, 1.6498]
    four = 1 - 1 / 4 + 1 / 9 - 1 / 16
    assert (round(four, 4), round(four + 1 / 25, 4)) == (0.7986, 0.8386)
    assert abs(4 * sum((-1) ** k / (2 * k + 1) for k in range(1000)) - 3.14059) < 1e-5
    assert [round(v, 6) for v in (1 - 0.125 + 0.5 ** 4 / 24, math.cos(0.5), math.sqrt(4.2), math.sin(1), math.e)] == [0.877604, 0.877583, 2.049390, 0.841471, 2.718282]
    assert abs(math.sin(1) - (1 - 1 / 6 + 1 / 120 - 1 / 5040)) < 3e-6
    bell = sum((-1) ** k / (math.factorial(k) * (2 * k + 1)) for k in range(5))
    assert (round(bell, 4), round(add_up(lambda v: math.exp(-v * v), 0, 1), 4)) == (0.7475, 0.7468)
    assert round(math.sqrt(1.1), 7) == 1.0488088 and round(math.degrees(0.006 ** (1 / 3))) == 10
    assert (round(1 / 2 - 1 / 144, 5), round(1 / 2 - 1 / 144 + 1 / 19200, 5)) == (0.49306, 0.49311)
    assert math.factorial(10) > 3e6 and 1 / math.factorial(11) < 1e-6 < 1 / math.factorial(9) and 3 / math.factorial(7) < 0.001 < 3 / math.factorial(6)


# --- practice -------------------------------------------------------------------

def to_line(tex: str) -> str:
    tex = re.sub(r"\\d?frac\{((?:[^{}]|\{[^{}]*\})*)\}\{((?:[^{}]|\{[^{}]*\})*)\}", r"((\1)/(\2))", tex)
    return re.sub(r"\\sqrt\{([^{}]*)\}", r"sqrt(\1)", tex).replace(r"\sin\left", "sin").replace(r"\right", "").replace("{", "(").replace("}", ")")


def check_reason(key: str, line: str, answer: str) -> None:
    """The numbers in a reason: where something goes, or which series the terms behave like."""
    term = expr(line)

    def at(k: int) -> float:
        return evalf(term, {"k": k})
    if m := re.search(r"terms go to (?:\$`(.*?)`\$|(\d+))", answer):
        assert abs(at(10 ** 6) - value(m[1] or m[2])) < 2e-3, key
    if m := re.search(r"(quotient|root) goes to (?:\$`(.*?)`\$|(\d+))", answer):
        n = 60 if m[1] == "quotient" else 140
        near = [at(k + 1) / at(k) if m[1] == "quotient" else at(k) ** (1 / k) for k in (n // 2, n)]
        assert abs(2 * near[1] - near[0] - value(m[2] or m[3])) < 0.06, (key, near)
    if m := re.search(r", like \$`(.*?)`\$|behaves like \$`(.*?)`\$", answer):
        k = 60 if "^k" in line and "(-1)^k" not in line else 10 ** 5
        assert abs(abs(at(k)) / value(m[1] or m[2], {"k": k}) - 1) < 0.01, key
    if m := re.search(r"terms are (smaller|larger) than \$`(.*?)`\$", answer):
        for k in (3, 10, 25):
            assert (at(k) < value(m[2], {"k": k})) == (m[1] == "smaller"), key


def check_practice(key: str, problem: str, answer: str, line: str) -> None:
    said, asked = INLINE.findall(answer), INLINE.findall(problem)
    if line == "sum":
        assert is_near(value(plain(said[0])), size(asked[0], {}), 1e-6), f"{key}: it's {size(asked[0], {})}"
        return
    if line == "series":
        ours, theirs = (said[0], asked[0]) if r"\sum" in said[0] else (asked[0], said[0])
        center = int(re.search(r"\d+$", re.sub(r"\D+$", "", problem))[0]) if " at " in problem else 0
        assert all(is_near(size(ours, {"x": x}), value(theirs, {"x": x}), 1e-9) for x in (center + 0.07, center - 0.11)), key
        return
    if line.startswith("word: "):
        tool, there, start = line.removeprefix("word: ").split(" -> ")
        assert run(tool).text == there and answer.startswith(start), key
        return
    if "k" in line and (m := SUM.search(problem)):
        series = next(t for t in asked if SUM.match(t))
        term = series[SUM.match(series).end():]
        names = {v for v in names_in(expr(line)) if v != "k"}
        for k in (3, 4, 7):
            assert is_near(value(term.replace(r"\left|", "|"), {"k": k, "x": 0.7}), evalf(expr(line), {"k": k, **({"x": 0.7} if names else {})})), f"{key}: another term"
        if names:
            found = run(f"interval({line}, k, x)").text
            words = {"For every": "all real numbers", "Only for": ""}
            if start := next((w for w in words if answer.startswith(w)), None):
                assert found == (words[start] or run(said[0]).text), (key, found)
                return
            low, high = (value(p) for p in re.split(r"(?:<|\\le(?!f)) x (?:<|\\le(?!f))", said[0]))
            signs = re.findall(r"<|\\le(?!f)", said[0])
            left, one, _, two, right = found.split()
            assert (one, two) == tuple({"<": "<", r"\le": "<="}[s] for s in signs) and is_near(low, evalf(expr(left))) and is_near(high, evalf(expr(right))), (key, found)
            return
        found = run(f"converges({line}, k, {m[2]})")
        if number := key.startswith(("64.", "75.3")):
            kind = "diverges" if found.text == "diverges" else "absolutely" if "absolutely" in found.note else "conditionally"
            assert kind in answer.lower() and answer.lower().startswith((kind, "it " + kind)), key
        elif answer.startswith("Can't tell"):
            assert abs(evalf(expr(line), {"k": 10 ** 5 if "2^k" not in line else 50})) < 0.01, key
        else:
            assert answer.startswith({"converges": "It converges", "diverges": "It diverges"}[found.text]), (key, found.text)
        if not number or "goes" in answer:
            check_reason(key, line, answer)
        return
    ours = said[0].split("=")[0]
    if key == "73.9":
        assert ours.strip() == r"-\dfrac{1}{2} < x < \dfrac{1}{2}" and run("interval((2x)^k, k, x)").text == "-1/2 < x < 1/2"
        return
    result = run(line).tex if line != "6" else "6"
    places = [{"x": x, "i": 1j} for x in (0.4, 1.3)]
    assert all(is_near(value(ours, p), value(result, p)) for p in places), f"{key}: it's {result}"


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    problems, answers = practice(path)
    assert problems.keys() == answers.keys() and len(problems) >= 7
    for number in problems:
        key = f"{number_of(path)}.{number}"
        check_practice(key, problems[number], answers[number], LINES[key])


def test_every_line_is_used():
    assert LINES.keys() == {f"{number_of(p)}.{n}" for p in LESSONS for n in practice(p)[0]}
    for lesson, sayings in SAYS.items():
        there = {plain(t) for t in equations(lesson)}
        assert set(sayings) <= there, (lesson, set(sayings) - there)


def test_the_checks_can_fail():
    for key, problem, answer in [("60.7", r"$`\sum_{k=1}^{\infty} \dfrac{1}{k(k + 3)}`$", r"$`\dfrac{11}{19}`$"), ("65.6", r"$`\sum_{k=1}^{\infty} \left(\dfrac{2k + 1}{3k}\right)^k`$", r"It converges. The root goes to $`\frac{1}{2}`$."),
                                 ("64.1", r"$`\sum_{k=1}^{\infty} \dfrac{(-1)^k}{\sqrt{k}}`$", "Absolutely"), ("67.4", r"$`\sum_{k=1}^{\infty} \dfrac{(x - 3)^k}{k}`$", r"$`2 < x < 4`$"), ("68.4", r"$`\dfrac{1}{4 + x}`$", r"$`\sum_{k=0}^{\infty} \dfrac{(-1)^k x^k}{4^k}`$"),
                                 ("63.4", r"$`\sum_{k=1}^{\infty} \dfrac{k^2}{k^3 + 5}`$", "It converges."), ("74.3", "", r"$`\dfrac{\sqrt{3}}{2} + \dfrac{1}{2} i`$"), ("69.7", "", r"$`x + \dfrac{x^3}{6}`$")]:
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer, LINES[key])
    for tex, lesson in [(r"\sum_{k=1}^{\infty} \frac{1}{k^2} = \frac{\pi^2}{8} \approx 1.2337", 62), (r"\cos x = 1 - \frac{x^2}{3!} + \frac{x^4}{4!} - \dots", 70), (r"\frac{100}{k + 1} \to 1", 65), (r"e^{ix} = \cos x - i \sin x", 74)]:
        with pytest.raises(AssertionError):
            check_equation(tex, lesson)
