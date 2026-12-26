"""The lessons about functions are right: SparkQuill's math core works out what f(3), a domain, a range or an inverse is.

A lesson defines its functions in formulas such as ``f(x) = 2x + 1``. From there on, every formula with f, g or h in it is
checked against the last definition. Every answer in the practice list is worked out again, too. An answer in words that no
program can check is in :data:`BY_HAND`, so a new one can't slip through.
"""
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import check_answer, expr, run
from sparkquill.mathkit.expr import compile_real
from sparkquill.errors import MathError

from .test_math_lessons import ANSWERS, BLOCK, FUNCTIONS, INLINE, ITEM, check_worked, is_same, letters, pair, rows, typed

DEFINITION = re.compile(r"^([fgh])\(([a-z])\) *= *(.+)$", re.S)
CALL = re.compile(r"(?<![A-Za-z])[fgh](?:\^\(?-1\)?)?\(")
#: Practice answers that were checked by a person: the number of the lesson, and of the problem.
BY_HAND = {"0.10", "1.4", "1.5", "1.6", "1.7", "1.8", "2.10", "4.5", "4.7", "4.8", "4.9", "4.10", "5.7", "6.9", "10.9", "10.10", "11.5", "11.10",
           "12.1", "12.2", "12.3", "12.4", "12.5", "12.6", "12.7", "12.8", "12.9", "12.10", "8.7"}


#: What the lessons say about every function of a kind, and not about the last f.
ABOUT_ALL = {"f(0) = -f(0)"}


class Known:
    """The functions a lesson has defined so far."""

    def __init__(self, start: "Known | None" = None) -> None:
        self.rules: dict[str, tuple[str, list[tuple[str, str]]]] = dict(start.rules) if start else {}   # name: letter, (rule, for which numbers)

    def learn(self, tex: str) -> bool:
        """Take in a definition. False when the formula isn't one."""
        cases = re.match(r"(?:([fgh])\(x\)) = \\begin\{cases\}(.*)\\end\{cases\}", tex.strip(), re.S)
        if cases:
            pieces = [re.split(r"& *\\text\{for \}", row) for row in cases[2].split(r"\\") if row.strip()]
            self.rules[cases[1]] = ("x", [(typed(rule), typed(where)) for rule, where in pieces])
            return True
        m = DEFINITION.match(typed(tex)) if re.match(r"[fgh]\(", tex) and r"\text" not in tex and r"\begin" not in tex else None
        if not m or not letters(m[3]) or CALL.search(m[3]) or "=" in m[3]:
            return False
        self.rules[m[1]] = (m[2], [(m[3], "")])
        return True

    def has(self, math: str) -> bool:
        return set(re.findall(r"(?<![A-Za-z])([fgh])(?:\^\(?-1\)?)?\(", math)) <= set(self.rules)

    def at(self, name: str, value: str) -> str:
        """What a function with several rules gives for a number."""
        x, pieces = self.rules[name]
        fit = [rule for rule, where in pieces if run(f"subs(1, {x} = 1)" if not where else re.sub(rf"\b{x}\b", f"({value})", where)).text in ("1", "true")]
        assert len(fit) == 1, f"{name}({value}) has {len(fit)} rules"
        return run(f"subs({fit[0]}, {x} = {value})").text

    def work(self, math: str) -> str:
        for name, (_, pieces) in self.rules.items():
            if len(pieces) > 1:
                math = re.sub(rf"(?<![A-Za-z]){name}\(([-\d./]+)\)", lambda m, n=name: f"({self.at(n, m[1])})", math)
        plain = [f"{name}({x}) = {pieces[0][0]}" for name, (x, pieces) in self.rules.items() if len(pieces) == 1]
        return run(", ".join([*plain, math])).text

    def same(self, a: str, b: str) -> bool:
        return check_answer(self.work(f"simplify({a})"), self.work(f"simplify({b})"), "any") == "right"


def claims(known: Known, tex: str, where: str) -> bool:
    """Check ``f(3) = 7`` and longer chains. False when it's an equation, or can't be worked out here."""
    if r"\text" in tex or tex in ABOUT_ALL:
        return False
    math = typed(tex)
    sides = math.split("=")
    if not CALL.search(math) or len(sides) < 2 or re.search("[<>≈]", math) or not known.has(math):
        return False
    if re.fullmatch(r" *[fgh]\([a-z]\) *", sides[0]) and not letters(sides[-1]) or re.fullmatch(" *[a-z] *", sides[0]):
        return False  # f(x) = 5, a question, or y = f(x), a name
    if re.fullmatch(r" *[fgh]\^\(?-1\)?\([a-z]\) *", sides[0]):  # put into f, the inverse gives x again
        if re.search("sqrt|root|rt\\(", known.rules[sides[0].strip()[0]][1][0][0]):
            return False  # sqrt(x^2) is x only from 0 on, so check_practice puts numbers in
        sides = [f"{sides[0].strip()[0]}({sides[-1]})", sides[0].strip()[-2]]
    for a, b in zip(sides, sides[1:]):
        assert known.same(a, b), f"{where}: {tex}"
    return True


def without(text: str) -> str:
    """The prose: no graphs, no practice, and no boxed rules, which are about every function."""
    text = text.split("## Practice")[0]
    text = re.sub(r"^```graph\n.*?\n```$", "", text, flags=re.S | re.M)
    return re.sub(r"^> \*\*.*(?:\n>.*)*$|^> \$`\\d.*$|^\| .*$", "", text, flags=re.M)


@pytest.mark.parametrize("path", FUNCTIONS, ids=lambda p: p.stem)
def test_what_a_lesson_says_about_its_functions_is_true(path):
    _, text = parse_front_matter(path.read_text(encoding="utf-8"))
    known, seen = Known(), 0
    prose = without(text)
    for m in re.finditer(r"^```math\n(.*?)\n```$|\$`(.+?)`\$", prose, re.S | re.M):
        tex = m[1] or m[2]
        if known.learn(tex) or not (m[1] or CALL.search(tex)):
            continue
        if m[1] and not CALL.search(tex.replace(r"\left", "")):
            branch = re.search(r"for \$`x \\ge -?\d+`\$\.\*\s*$", prose[: m.start()])
            if branch:  # with half of the numbers left out, one of two solutions stays
                first, last = typed(rows(tex)[0]), typed(rows(tex)[-1])
                assert is_same("y", run(f"subs({first.split('=')[1]}, x = {last.split('=')[1]})").text), f"{path.name}: {tex}"
            else:
                check_worked(tex, prose[: m.start()], path.name)
        else:
            seen += claims(known, tex, path.name)
    assert seen or int(path.name[:2]) in (1, 2, 3, 5, 6, 11, 12), path.name


def heights(rule: str, domain: str = "") -> list[float]:
    f = compile_real(expr(rule))
    out = []
    for k in range(-4000, 4001):
        x = k / 40
        if domain and run_inside(domain, x):
            continue
        try:
            y = f({"x": x})
        except MathError:
            continue
        if y == y:
            out.append(y)
    return out


def run_inside(domain: str, x: float) -> bool:
    """Whether x is left out by a domain such as -1 <= x <= 4."""
    low, high = re.fullmatch(r"(-?\d+) <= x <= (-?\d+)", domain).groups()
    return not float(low) <= x <= float(high)


def check_range(rule: str, domain: str, answer: str, where: str) -> None:
    found = heights(rule, domain)
    low, high = min(found), max(found)
    if answer.startswith("All real numbers"):
        assert low < -100 and high > 100, where
        return
    claim = typed(INLINE.findall(answer)[0])
    if m := re.fullmatch(r"y (<=|>=) (-?\d+)", claim):
        end, other = (low, high) if m[1] == ">=" else (-high, -low)
        assert abs(end - (1 if m[1] == ">=" else -1) * float(m[2])) < 1e-6 and other - end > 7, f"{where}: from {low} to {high}"
    else:
        a, b = re.fullmatch(r"(-?\d+) <= y <= (-?\d+)", claim).groups()
        assert (low, high) == (float(a), float(b)), f"{where}: from {low} to {high}"


def moved_rule(problem: str, rule: str) -> str:
    """The rule of a graph after the moves in the words of the question, one after the other."""
    def put(e: str, x: str) -> str:
        return run(f"subs({e}, x = {x})").text
    for step in re.split(r"\band then\b", problem):
        times = re.search(r"heights .*multiplied by (\d+)", step)
        rule = f"({times[1]}) * ({rule})" if times else rule
        rule = f"-({rule})" if "over the x-axis" in step else put(rule, "-x") if "over the y-axis" in step else rule
        for size, way in re.findall(r"(\d+) (?:to the )?(right|left|up|down)", step):
            rule = put(rule, f"x {'-' if way == 'right' else '+'} {size}") if way in ("right", "left") else f"({rule}) {'+' if way == 'up' else '-'} {size}"
    return rule


def check_practice(number: str, problem: str, answer: str, known: Known, where: str) -> bool:
    """Work out the answer to one problem. False when nothing here can."""
    asked, said = (INLINE.findall(t) for t in (problem, answer))
    first = typed(said[0]) if said and r"\begin" not in said[0] else ""
    names = [f for f in asked if known.learn(f)]
    rules = [typed(f).split("=", 1)[1] for f in names if "cases" not in f]
    checked = [claims(known, f, where) for f in said]
    left = [typed(f) for f in asked if f not in names]
    if "the domain of" in problem and "(g(x))" not in problem:
        want = run(f"domain({left[0]})").text
        assert (answer.startswith("All real numbers") if want == "all real numbers" else check_answer(first, want) == "right"), f"{where}: {want}"
    elif "the domain of" in problem:
        want = run(", ".join(typed(f) for f in names) + f", domain({left[0]})").text
        assert check_answer(first, want) == "right", f"{where}: {want}"
    elif "What's the range of" in problem:
        check_range(rules[0], left[0] if left else "", answer, where)
    elif "in the range of" in problem:
        found = run(f"{rules[0]} = {re.search(r'Is (-?[0-9]+) in', problem)[1]}").text
        assert found == ("no solution" if answer.startswith("No") else first), f"{where}: {found}"
    elif "even, odd or neither" in problem:
        assert run(f"parity({rules[0]})").text == re.match(r"\w+", answer)[0].lower(), where
    elif re.search(r"is (even|odd), and", problem):
        sign = "" if "is even" in problem else "-"
        if known_value := re.fullmatch(r"f\((-?\d+)\) = (-?\d+)", left[1]):
            assert left[2] == f"f({-int(known_value[1])})" and is_same(first, f"{sign}({known_value[2]})"), where
        else:
            (a, b), (c, d) = pair(left[1]), pair(first)
            assert is_same(c, f"-({a})") and is_same(d, f"{sign}({b})"), where
    elif "average rate of change" in problem:
        a, b = re.search(r"from (-?\d+) to (-?\d+)", problem).groups()
        assert is_same(run(f"rate({rules[0]}, {a}, {b})").text, first), where
    elif "difference quotient" in problem:
        assert is_same(run(f"rate({rules[0]}, x, x + h)").text, first), where
    elif "the inverse of" in problem:
        back = first.split("=")[1]
        half = re.search(r"for \$`x (\\[gl]e) (-?\d+)`\$", problem)
        places = [4, 7, 11] if not half else [int(half[2]) + (d if half[1] == r"\ge" else -d) for d in (0, 1, 3)]
        places = [9, 14] if "sqrt" in rules[0] else places
        for x in places:
            there = run(f"subs({rules[0]}, x = {x})").text
            assert is_same(run(f"subs({back}, x = {there})").text, str(x)), f"{where}: {x}"
    elif "new equation" in problem:
        want = moved_rule(problem, typed(asked[0]).split("=")[1])
        assert is_same(first.split("=")[1], want), f"{where}: {want}"
        assert "multiplied out" not in problem or check_answer(first, first, "expanded") == "right", where
    elif "Which point lies on the graph of" in problem:
        (a, b), (c, d) = pair(typed(asked[0])), pair(first)
        inside, outside = re.fullmatch(r"(.*)f\((.*?)\)(?:.*)", left[-1])[2], re.sub(r"f\(.*?\)", f"({b})", left[-1])
        assert is_same(run(f"subs({inside}, x = {c})").text, a) and is_same(run(outside).text, d), where
    elif "is $`f(g(x))`$ with" in problem:
        want = left[0].split("=")[1] if left[0].startswith("h") else rules[0]
        f, g = known.rules["f"][1][0][0] if "What is $`g(x)`$" in problem else first, known.rules["g"][1][0][0] if "What is $`f(x)`$" in problem else first
        assert run(f"f(x) = {f}, g(x) = {g}, simplify(f(g(x)) - ({want}))").text == "0", where
    elif "one-to-one?" in problem:
        places = [run(f"{rules[0]} = subs({rules[0]}, x = {x})").text.count("=") for x in (1, 2, 3)]
        assert (max(places) == 1) == answer.startswith("Yes"), where
    elif "What are its zeros" in problem:
        assert run(f"{rules[0]} = 0").text == run(first).text, where
    elif "Where is its minimum" in problem:
        assert run(f"vertex({rules[0]})").text.strip("[]").split(", ")[0] == first.split("=")[1].strip(), where
    elif re.search(r"(?:For which \$`x`\$|At which places) is [^?]*=", problem):
        left_side, value = left[-1].split("=")
        name = left_side.strip()[0]
        if len(known.rules[name][1]) > 1:
            found = [str(x) for x in range(-30, 31) if known.at(name, str(x)) == value.strip()]
        else:
            found = re.findall(r"= (-?\d+)", known.work(left[-1]))
        assert sorted(found) == sorted(re.findall(r"= (-?\d+)", first) or map(typed, said)), f"{where}: {found}"
    elif re.search(r"What is (.*)\?|What is (.*), multiplied out\?", problem) and left and CALL.search(left[-1]) and known.has(left[-1]):
        assert known.same(first, left[-1]) if "^" in left[-1] or not re.search(r"\([-\d]+\)", left[-1]) else is_same(known.work(left[-1]), first), where
        assert "multiplied out" not in problem or check_answer(first, first, "expanded") == "right", where
    else:
        assert number in BY_HAND, f"{where}: nothing checks this answer"
        return any(checked)
    assert number not in BY_HAND, f"{where}: this one is checked, so take it off the list"
    return True


#: The graph above the practice problems of AT1 as a function with several rules.
ZIGZAG = r"g(x) = \begin{cases} 2x + 6 & \text{for } x \le -1 \\ 2 - 2x & \text{for } -1 < x \le 3 \\ 2x - 10 & \text{for } x > 3 \end{cases}"


@pytest.mark.parametrize("path", FUNCTIONS, ids=lambda p: p.stem)
def test_every_answer_about_a_function_is_right(path):
    _, text = parse_front_matter(path.read_text(encoding="utf-8"))
    [(problems, answers)] = ANSWERS.findall(text)
    intro = problems[: ITEM.search(problems).start()]
    start = Known()
    for m in re.finditer(r"^```math\n(.*?)\n```$|\$`(.+?)`\$", intro, re.S | re.M):
        assert start.learn(m[1] or m[2]), path.name
    n = int(path.name[:2])
    if n == 1:
        for x, y in re.findall(r"^point \((-?\d+), (-?\d+)\)$", intro, re.M):
            zigzag = Known()
            zigzag.learn(ZIGZAG)
            assert zigzag.at("g", x) == y
        start.learn(ZIGZAG)
    problems, answers = ITEM.findall(problems), ITEM.findall(answers)
    assert [k for k, _ in problems] == [k for k, _ in answers] == [str(k + 1) for k in range(len(problems))] and len(problems) >= 7
    for (k, problem), (_, answer) in zip(problems, answers):
        check_practice(f"{n}.{k}", problem, answer, Known(start), f"{path.name} {k}. {problem}")


def test_the_checks_can_fail():
    known = Known()
    known.learn("f(x) = 2x + 1")
    with pytest.raises(AssertionError):
        claims(known, r"f(3) = 2 \cdot 3 + 1 = 8", "wrong")
    for problem, answer in [
        ("Let $`f(x) = 5x - 8`$. What is $`f(4)`$?", "$`13`$"), ("Let $`f(x) = 3x + 2`$. What is $`f(a + 4)`$, multiplied out?", "$`3a + 6`$"),
        ("Let $`f(x) = 4x - 7`$. For which $`x`$ is $`f(x) = 9`$?", "$`x = 5`$"), ("What's the domain of $`\\sqrt{8 - 2x}`$?", "$`x \\ge 4`$"),
        ("What's the domain of $`\\frac{4}{x^2 + 1}`$?", "$`x \\ne 1`$"), ("What's the range of $`f(x) = x^2 + 6`$?", "$`y \\ge 5`$"),
        ("What's the range of $`f(x) = -x^2 + 1`$?", "$`y \\ge 1`$"), ("What's the range of $`f(x) = 8 - 5x`$?", "$`y \\ge 0`$"),
        ("Is 2 in the range of $`f(x) = \\frac{2x + 1}{x}`$?", "Yes, for $`x = 1`$."), ("Is $`f(x) = x^3 + 1`$ even, odd or neither?", "Odd."),
        ("What's the average rate of change of $`f(x) = x^2`$ from 2 to 6?", "$`9`$"), ("What's the difference quotient of $`f(x) = 2x^2`$, simplified?", "$`4x + h`$"),
        ("What's the inverse of $`f(x) = 5x - 2`$?", "$`f^{-1}(x) = \\frac{x}{5} + 2`$"), ("What's the inverse of $`f(x) = x^2`$ for $`x \\le 0`$?", "$`f^{-1}(x) = \\sqrt{x}`$"),
        ("The graph of $`y = |x|`$ is moved 3 to the left and 2 down. What's the new equation?", "$`y = |x - 3| - 2`$"),
        ("The graph of $`y = x^2`$ is moved 3 up, and then its heights are multiplied by 2. What's the new equation?", "$`y = 2x^2 + 3`$"),
        ("The point $`(4, 6)`$ lies on the graph of $`f`$. Which point lies on the graph of $`f(2x)`$?", "$`(8, 6)`$"),
        ("Is $`f(x) = |x| + 2`$ one-to-one?", "Yes."), ("$`f`$ is odd, and $`f(6) = 11`$. What is $`f(-6)`$?", "$`11`$"),
    ]:
        with pytest.raises(AssertionError):
            check_practice("0.0", problem, answer, Known(), "wrong")
    with pytest.raises(AssertionError):
        check_worked("2x + 1 &= 5 \\\\ x &= 3", "", "wrong")


def test_blocks_are_found():
    assert all(BLOCK.search(p.read_text(encoding="utf-8")) or int(p.name[:2]) in (1, 6) for p in FUNCTIONS) and len(FUNCTIONS) == 13
