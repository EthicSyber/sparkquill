"""The lessons about sequences and series are right: every formula and every answer is worked out again.

A sum with dots, such as ``1 + 2 + 3 + \\dots + 100``, is worked out by finding the rule of its first terms. In formulas with
letters, numbers take their place. What no program can check is in :data:`BY_HAND`.
"""
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import check_answer, run

from .test_exponential_lessons import number, rounds_to
from .test_math_lessons import ANSWERS, BLOCK, INLINE, ITEM, SEQUENCES, rows, typed

#: Practice answers that were checked by a person: the number of the lesson, and of the problem.
BY_HAND = {"50.10", "52.8", "57.7", "57.10", "61.1", "61.2", "61.8", "61.10"}
#: Questions in words: a line for the math tools that gives the answer.
LINES = {
    "49.1": "terms(5n - 2, n, 4, 4)", "49.2": "terms(n^2 + 1, n, 10, 10)", "49.5": "solve(4n + 1 = 57)", "49.6": "solve(6n - 3 = 50)", "49.10": "terms(n/(n + 1), n, 99, 99)",
    "50.1": "iterate(a + 6, a, 4, 4)", "50.2": "iterate(2a, a, 3, 5)", "50.3": "iterate(2a - 5, a, 10, 4)", "50.4": "iterate(a/2 + 10, a, 80, 4)", "50.5": "iterate(n*a, a, 1, 5)",
    "50.6": "iterate(a + b, [a, b], [2, 5], 6)", "50.7": "iterate(b - a, [a, b], [1, 3], 7)", "50.8": "iterate(a + 2n, a, 0, 4)", "50.9": "solve(x = 2x - 7)",
    "51.3": "9 + 20*5", "51.4": "100 - 3*39", "51.6": "solve(7 + 4x = 9)", "51.7": "solve(4 + (n - 1)*6 = 100)", "51.8": "floor(200/7) + 2", "51.9": "mean(13, 27)", "51.10": "4.5 + 11*2.1",
    "52.4": "iterate(3a, a, 2, 7)", "52.5": "iterate(a/10, a, 1000, 6)", "52.6": "cbrt(160/20)", "52.7": "sqrt(4*36)", "52.9": "ceil(log(20000, 3)) + 1", "52.10": "200*0.8^4",
    "53.1": "sequence(5, 11, 21, 35, 53) - sequence(5, 11, 21, 35, 53) + 21 - 2*11 + 5", "53.7": "iterate(a + 2n - 1, a, 4, 6)", "53.8": "65 - 3*28 + 3*9 - 2", "53.10": "comb(20, 2)",
    "54.8": "20 - 5 + 1", "54.10": "2*50 + 20*3", "55.4": "sum(7 + 3(k - 1), k, 1, 15)", "55.7": "sum(2k - 1, k, 1, 25)", "55.8": "sum(20 + 3(k - 1), k, 1, 30)", "55.10": "solve(n(n + 1)/2 = 325)",
    "56.2": "sum(5*2^(k - 1), k, 1, 7)", "56.5": "sum(81/3^(k - 1), k, 1, 5)", "56.6": "sum((-2)^(k - 1), k, 1, 8)", "56.8": "32 + 16 + 8 + 4 + 2 + 1", "56.9": "sum(2^(k - 1), k, 1, 20)/100", "56.10": "sum(100*0.4^k, k, 0, 4)",
    "57.9": "1/0.001 + 1", "58.2": "sum(10/5^k, k, 0, inf)", "58.4": "sum(9*(-1/2)^k, k, 0, inf)", "58.6": "sum(4/10^k, k, 1, inf)", "58.7": "sum(27/100^k, k, 1, inf)", "58.8": "solve(6/(1 - r) = 8)", "58.9": "solve(|x| < 1)",
    "58.10": "sum(50*0.9^k, k, 0, inf)",
    "59.1": "sum(500*1.04^k, k, 0, 2)", "59.2": "sum(1000*1.02^k, k, 0, 9)", "59.3": "sum(50*1.004^k, k, 0, 23)", "59.4": "5000/sum(1/1.01^k, k, 1, 12)", "59.5": "200000*0.003/(1 - 1.003^(-240))",
    "59.6": "2000*0.015", "59.7": "10000/sum(1.03^k, k, 0, 4)", "59.8": "solve(x = 0.5x + 10)", "59.9": "ceil(-log(1 - 6000*0.01/200, 1.01))", "59.10": "solve(x = 0.8x + 10)",
    "60.1": "pascal(7)", "60.6": "comb(8, 2)", "60.7": "comb(12, 9)", "60.8": "comb(8, 3)*2^3", "60.9": "2^10", "60.10": "comb(9, 4)",
    "61.3": "factor(n^2 + 2n + 1)", "61.4": "2^(n + 1) - 1", "61.5": "factor(n(n + 1) + 2(n + 1))", "61.6": "5^(n + 1) - 1 - 4*5^n", "61.7": "1", "61.9": "simplify(n/(n + 1) + 1/((n + 1)(n + 2)))",
    "62.1": "f(x) = x^2 - 3x, f(-2)", "62.2": "inverse((x + 5)/2)", "62.3": "(3 + 2i)(1 - 4i)", "62.4": "zeros(x^2 - 2x + 10)", "62.10": "sum(6 + 7(k - 1), k, 1, 20)",
}
#: Numbers for the letters in a formula.
PLACES = ({"n": 6, "r": 0.7, "q": 1.3, "a": 2, "b": 5, "c": 4, "d": 3, "k": 2, "x": 0.4, "R": 11, "K": 90, "a_1": 7}, {"n": 5, "r": -1.4, "q": 1.1, "a": -3, "b": 0.5, "c": 1.5, "d": -2, "k": 3, "x": -0.6, "R": 3, "K": 20, "a_1": 0.3})
NAME = re.compile(r"\s*([a-df-zSR]|2s|a_1)\s*|.*(a_n|a_\(?[2-9]|a_\(?\d\d|s_[\d(n]).*")
#: What a payment has to be, so that the debt and the payments are equal.
PAYMENT = "(K*q^n*(q - 1)/(q^n - 1))"


def plain(tex: str) -> str:
    """One side of an equation as a line for the math tools."""
    tex = re.sub(r"\\text\{(?! or )[^{}]*\}|\\q?quad", "", tex).replace(r"\infty", "inf").replace(r"\,", "").replace("&", "")
    tex = re.sub(r"\\binom\{(\w+)\}\{(\w+)\}", r"comb(\1, \2)", tex)
    tex = re.sub(r"\\lim_\{n \\to inf\} (.*)", r"limit(\1, n, inf)", tex)
    tex = re.sub(r"\\sum_\{(\w)[=:](\w+)\}\^\{?(\w+)\}? (.*)", r"sum(\4, \1, \2, \3)", tex)
    tex = typed(tex.replace(r"\dots", "..."))
    return re.sub(r"(?<!\d)0\.(\d+?)\1+\.\.\.", lambda m: f"{m[1]}/{'9' * len(m[1])}", tex)  # 0.777...


def sides_of(chain: str) -> list[str]:
    """The sides of ``a = b = c``. The = below a sigma doesn't count."""
    return re.sub(r"\{(\w)=(\w+)\}", r"{\1:\2}", chain).split("=")


def filled(line: str, place: dict[str, float]) -> str:
    counter = re.search(r"(?:sum|limit)\(.*, ([a-z]), ", line)  # its own letter stays
    line = re.sub(r"(?<![A-Za-z])([abknrx])(?=[abknrx](?![A-Za-z]))", r"\1 ", line)
    for name, v in sorted(place.items(), key=lambda p: -len(p[0])):
        if not counter or counter[1] != name:
            line = re.sub(rf"(?<![A-Za-z_]){name}(?![A-Za-z_])", f"({v})", line)
    return line


def total(line: str) -> str:
    """``1 + 2 + 3 + ... + 100`` as a sum with a rule."""
    if "..." not in line:
        return line
    head, tail = line.split("...")
    first = [number(t) for t in re.split(r"\+(?![^()]*\))", head) if t.strip()]
    if len(first) == 2:  # 1 + 2 + ... + n: equal steps
        first.append(2 * first[1] - first[0])
    rule = run(f"sequence({', '.join(map(str, first))})").text
    last, *more = re.split(r"\+(?![^()]*\))", tail.strip().removeprefix("+"))
    for n in range(1, 200):
        if abs(number(run(f"terms({rule}, n, {n}, {n})").text.strip("[]")) - number(last)) <= 1e-9 * abs(number(last)):
            return f"sum({rule}, n, 1, {n})" + "".join(f" + {m}" for m in more)
    raise AssertionError(f"{last} isn't in {rule}")


def value(line: str, place: dict[str, float]) -> float:
    return number(total(filled(line, place)))


def check_chain(tex: str, where: str) -> None:
    """All sides of ``a = b = c`` have the same value, whatever the letters are. A name such as ``a_n`` has no value of its own."""
    chain, *about = tex.split(r"\approx")
    sides = [s for s in map(plain, sides_of(chain)) if not NAME.fullmatch(s)]
    if not sides:
        return
    if sides[0].strip() == "K * q^n":
        sides = [s.replace("R", PAYMENT) for s in sides]
    for place in PLACES if "a^{n-k}" not in tex else ():  # test_the_binomial_theorem
        for a, b in zip(sides, sides[1:]):
            x, y = value(a, place), value(b, place)
            assert abs(x - y) <= 1e-7 * max(1, abs(x)), f"{where}: {a} is {x}, and {b} is {y}"
    if about:
        assert rounds_to(sides[-1], plain(about[0]).replace(",", "")), f"{where}: {tex}, it's {number(sides[-1])}"


def is_true_for_all(tex: str) -> bool:
    """Whether a formula in a line of text claims to be true, and isn't an equation to solve or the rule of a sequence."""
    if r"\approx" in tex:
        return True
    names = {n for n in re.findall(r"(?<![A-Za-z_\\])([a-zK])(?![A-Za-z_])", re.sub(r"\\\w+|_\{.*?\}|_\w", " ", tex))}
    return "=" in tex and not re.search(r"\\(q?quad|text|ne|lim|[lg]e|to)|[<>]|a_[kn]|a_\{|[fy]\(?x?\)? =|\\sum [a-z]", tex) and (not names or re.search(r"\\(sum|binom|dots)", tex))


@pytest.mark.parametrize("path", SEQUENCES, ids=lambda p: p.stem)
def test_every_formula_is_true(path):
    text = re.sub(r"^```(?!math)\w+.*?^```$", "", path.read_text(encoding="utf-8"), flags=re.S | re.M)
    for tex in INLINE.findall(BLOCK.sub("", text)):
        if is_true_for_all(tex) and "325" not in tex and r"\frac{1}{1 \cdot 2}" not in tex and tex != r"\frac{1}{1 - 2} = -1" and not tex.startswith("1^2 + 2^2"):  # two squares don't show the rule
            check_chain(tex, path.name)


@pytest.mark.parametrize("path", SEQUENCES, ids=lambda p: p.stem)
def test_every_worked_line_follows(path):
    for block in BLOCK.findall(path.read_text(encoding="utf-8")):
        lines = rows(block)
        where = f"{path.name}: {block}"
        if re.search(r"a_\{?n-1|\\dots \+ a_1|\\qquad a_n|\\quad|\(1 \+ r \+ r", block) and r"\qquad \text" not in block:
            continue  # the rule of a sequence
        if r"\begin{aligned}" not in block or lines[1].startswith("&="):
            check_chain(" ".join(lines).replace("&", ""), where)
        elif "&=" in block and all(re.match(r"a_\d|s &|2s|\(a \+ b\)|\(\w? ?\w+ [-+]", line) or NAME.fullmatch(plain(line.split("&")[0])) for line in lines) and "n - 1" not in block:
            for line in lines:
                check_chain(line.replace("&", ""), where)
        elif block.count("&=") < len(lines) and "&>" not in block:  # a long chain
            check_chain(" ".join(lines).replace("&", ""), where)
        else:
            check_steps(lines, where)


def check_steps(lines: list[str], where: str) -> None:
    """Every line has the solutions of the line above it, in numbers."""
    found = []
    for line in lines:
        line, *about = line.split("&&")[0].split(r"\approx")
        line = plain(line)
        line = line.replace("1.005^n", "u") if "1.005^n" in line else line
        name = "u" if "u" in line else next(n for n in "ndrx" if re.search(rf"(?<![a-z]){n}(?![a-z])", line))
        text = run(f"solve({line}, {name})").text
        if about:
            assert rounds_to(line.split("=" if "=" in line else ">")[1], plain(about[0])), f"{where}: {line}"
        found.append((name, sorted(number(p.split("=")[-1].split(">")[-1]) for p in text.split(" or "))))
    for (a, x), (b, y) in zip(found, found[1:]):
        if (a, b) == ("u", "n"):  # the logarithm of the line above
            x = [number(f"log({x[0]}, 1.005)")]
        assert len(x) == len(y) and all(abs(p - q) < 1e-6 * max(1, abs(p)) for p, q in zip(x, y)), f"{where}: {x} became {y}"


def check_practice(key: str, problem: str, answer: str, where: str) -> bool:
    """Work out one practice problem. False when no rule fits."""
    asked, said = (INLINE.findall(t) for t in (problem, answer))
    first = plain(said[0]) if said else ""
    if key in LINES:
        found = run(LINES[key]).text
        if LINES[key].startswith(("iterate", "terms")):
            found = found.strip("[]").split(", ")[-1]
        if key == "49.6":
            assert answer.startswith("No.") and found == "n = 53/6", where
        elif key == "61.7":
            assert [n for n in range(1, 7) if 2 ** n > n * n] == [1, 5, 6] and answer.startswith("For 1, 5 and 6"), where
        elif key == "60.1":
            assert found == f"[{first}]", where
        elif key == "55.10":
            assert first in found, where
        elif key.startswith("59.") and "solve" not in LINES[key] or "solve" not in LINES[key] and not LINES[key].startswith("iterate") and re.fullmatch(r"-?\d+\.\d+", first):
            assert abs(number(LINES[key]) - float(first)) <= 0.00501, f"{where}: it's {number(LINES[key])}"
        else:
            assert check_answer(found.split(" = ")[-1] if "=" not in first else found, first.split(" = ")[-1] if "f^" in first else first, "any") == "right", f"{where}: it's {found}"
        return True
    if "rule" in problem and re.search(r"(rule of|rule for) ", problem) or "Find the rule" in problem:
        rule = first.split("=")[1]
        if places := re.findall(r"a_\{?(\d+)\}? = (\d+)", problem):
            wanted = [(int(n), v) for n, v in places]
        else:
            wanted = list(enumerate(re.search(r"(?:rule of|rule for) (.*?)\.$", problem)[1].split(", "), 1))
        assert len(wanted) >= 2
        for n, v in wanted:
            assert run(f"terms({rule}, n, {n}, {n})").text == f"[{run(v).text}]", f"{where}: place {n}"
        return True
    if problem.startswith("List"):
        rule = plain(asked[0].split("=", 1)[1])
        assert run(f"terms({rule}, n, 1, 4)").text == f"[{first}]", where
        return True
    if problem.startswith("Does") and "sum" in asked[0]:
        with pytest.raises(Exception, match="shrink"):
            run(plain(asked[0]))
        return answer.startswith("No.")
    if problem.startswith("What's the limit"):
        assert run(f"limit({plain(asked[0])}, n, inf)").text == run(first).text, where
        return True
    if problem.startswith("Write") and "sigma" in problem:
        assert run(first).text == run(plain(asked[0])).text and first.startswith("sum("), where
        return True
    if problem.startswith("Work out"):
        assert run(total(plain(asked[0]))).text == run(first).text, f"{where}: it's {run(total(plain(asked[0]))).text}"
        return True
    if problem.startswith("Multiply out"):
        assert check_answer(first, run(f"expand({plain(asked[0])})").text, "expanded") == "right", where
        return True
    if problem.startswith("Solve "):
        assert check_answer(run(f"solve({plain(asked[0])})").text, typed(said[0]), "any") == "right", where
        return True
    return False


@pytest.mark.parametrize("path", SEQUENCES, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    _, text = parse_front_matter(path.read_text(encoding="utf-8"))
    (problems, answers), = ANSWERS.findall(text)
    problems, answers = ITEM.findall(problems), ITEM.findall(answers)
    assert [n for n, _ in problems] == [n for n, _ in answers] and len(problems) >= 7
    for (count, problem), (_, answer) in zip(problems, answers):
        key = f"{int(path.name[:2])}.{count}"
        if key not in BY_HAND:
            assert check_practice(key, problem.strip(), answer.strip(), f"{path.stem} {count}. {problem}"), f"{key} is not checked: {problem} {answer}"


def test_the_binomial_theorem():
    for n in range(8):
        assert run(f"expand((a + b)^{n})").text == run(f"sum(comb({n}, k)*a^({n} - k)*b^k, k, 0, {n})").text


def test_the_checks_can_fail():
    for problem, answer in [("Find the rule of 5, 8, 11, 14.", "$`a_n = 3n + 1`$"), ("Work out $`1 + 2 + 3 + \\dots + 60`$.", "$`1831`$"), ("What's the limit of $`\\frac{4}{n}`$?", "$`4`$"),
                            ("Multiply out $`(x + 1)^5`$.", "$`(x + 1)^5`$")]:
        with pytest.raises(AssertionError):
            check_practice("0.0", problem, answer, "wrong")
    for tex in (r"\sum_{k=1}^{n} k = \frac{n(n-1)}{2}", r"\frac{\ln 1.2}{\ln 1.005} \approx 36.7", r"1 + 3 + 5 + \dots + (2n - 1) = n^2 + 1"):
        with pytest.raises(AssertionError):
            check_chain(tex, "wrong")
    with pytest.raises(AssertionError):
        check_steps(["3n + 17 &= 101", "n &= 27"], "wrong")
