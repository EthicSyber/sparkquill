"""The math in the Mathematics school is right: SparkQuill's own solver works out every line again.

* the lines of a ``math`` block that starts from an equation all have the same solutions
* a chain of equals signs has the same value all along, for any value of its letters
* an answer in a list of answers solves the problem with the same number
* the lines of an inequality have the same solutions too, and a number line shows what its title says
* a formula with numbers only is true, unless the lesson says that it isn't
* the size an angle has in a drawing is the size it's drawn with, and marks for equal and parallel sides are right
"""

import json
import re
from fractions import Fraction
from math import atan2, hypot, pi
from pathlib import Path

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.errors import MathError
from sparkquill.mathkit import check_answer, run
from sparkquill.mathkit.expr import evalf, num, subs
from sparkquill.mathkit.graph import parse_graph

ROOT = Path(__file__).resolve().parent.parent
TRACKS = [p.parent for p in sorted((ROOT / "academy" / "tracks").glob("*/_track.md")) if parse_front_matter(p.read_text(encoding="utf-8"))[0]["school"] == "Mathematics"]
LESSONS = [page for track in TRACKS for page in sorted(track.glob("[0-9]*.md"))]
#: The lessons about functions have checks of their own in test_function_lessons.py.
FUNCTIONS = [p for p in LESSONS if p.parent.name == "algebra-2" and int(p.name[:2]) <= 12]
#: So have the ones about complex numbers, in test_complex_lessons.py.
COMPLEX = [p for p in LESSONS if p.parent.name == "algebra-2" and 13 <= int(p.name[:2]) <= 21]
RATIONAL = [p for p in LESSONS if p.parent.name == "algebra-2" and 22 <= int(p.name[:2]) <= 36]
#: And the ones about exponentials and logarithms, in test_exponential_lessons.py.
EXPONENTIAL = [p for p in LESSONS if p.parent.name == "algebra-2" and 37 <= int(p.name[:2]) <= 48]
SEQUENCES = [p for p in LESSONS if p.parent.name == "algebra-2" and 49 <= int(p.name[:2])]
#: And everything in trigonometry, in test_trigonometry_lessons.py.
TRIGONOMETRY = [p for p in LESSONS if p.parent.name == "trigonometry"]
#: And precalculus: conic sections in test_conic_lessons.py.
PRECALCULUS = [p for p in LESSONS if p.parent.name == "precalculus"]
#: And calculus: derivatives in test_derivative_lessons.py.
CALCULUS = [p for p in LESSONS if p.parent.name == "calculus"]
#: And statistics and probability: data in test_data_lessons.py.
STATISTICS = [p for p in LESSONS if p.parent.name == "statistics"]
#: And linear algebra: vectors and their combinations in test_span_lessons.py.
LINEAR_ALGEBRA = [p for p in LESSONS if p.parent.name == "linear-algebra"]
DISCRETE_MATH = [p for p in LESSONS if p.parent.name == "discrete-math"]
ARITHMETIC = [p for p in LESSONS if p.parent.name == "arithmetic"]
MULTIVARIABLE = [p for p in LESSONS if p.parent.name == "multivariable-calculus"]
#: And the ones about numerical methods, from test_rounding_lessons.py on.
NUMERICAL = [p for p in LESSONS if p.parent.name == "numerical-methods"]
#: And abstract algebra, from test_symmetry_lessons.py on.
ABSTRACT = [p for p in LESSONS if p.parent.name == "abstract-algebra"]
#: And real analysis, from test_nearness_lessons.py on.
REAL = [p for p in LESSONS if p.parent.name == "real-analysis"]
SOLVED = [p for p in LESSONS if p not in FUNCTIONS + COMPLEX + RATIONAL + EXPONENTIAL + SEQUENCES + TRIGONOMETRY + PRECALCULUS + CALCULUS + STATISTICS + LINEAR_ALGEBRA + DISCRETE_MATH + ARITHMETIC + MULTIVARIABLE + NUMERICAL + ABSTRACT + REAL]
#: What a lesson calls false.
FALSE = {"3 = 5", "6 = 5", "7 > 7", "10 < 10", "6 < 1", "1 \\ge 9", "1 < -4", "0 > 3", "3 > 4", "1 > 3 - 2"}

#: Formulas about the names of angles and segments: the text around them is the proof.
NAMED = re.compile(r"\\angle|[A-Z]{2}|\\(sin|cos|tan)(\^|\(| [A-Z])")
INLINE = re.compile(r"\$`(.+?)`\$")
BLOCK = re.compile(r"^```math\n(.*?)\n```$", re.S | re.M)
ANSWERS = re.compile(r"^## Practice\n(.*?)^:::solution Answers\n(.*?)^:::$", re.S | re.M)
ITEM = re.compile(r"^(\d+)\. (.*)$", re.M)


def typed(tex: str) -> str:
    """LaTeX as somebody would type it into the math tools."""
    tex = re.sub(r"\\(sin|cos|tan) ([\d.]+)\^\\circ", r"\1(\2°)", tex)
    tex = re.sub(r"\^(\\circ|\{\\circ\})", "", tex)
    tex = re.sub(r"\\text\{( and | or )\}", r"\1", tex)
    tex = re.sub(r"\\text\{[^{}]*\}", "", tex)
    tex = re.sub(r"\\log_\{(\w+)\}", r"\\log_\1", tex)
    tex = re.sub(r"\\(log(?:_\w+)?|ln)(?![a-z])", r" \1 ", tex)
    steps = [(r"\^\{([^{}]*)\}", r"^(\1)"), (r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))"), (r"\\sqrt\{([^{}]*)\}", r"sqrt(\1)"),
             (r"\\sqrt\[(\w)\]\{([^{}]*)\}", r"((\2)^(1/\1))")]
    before = None
    while tex != before:
        before = tex
        for pattern, plain in steps:
            tex = re.sub(pattern, plain, tex)
    tex = re.sub(r"\\(left|right)", "", tex).replace(r"\le", "<=").replace(r"\ge", ">=").replace(r"\vert", "|").replace(r"\ne", "!=").replace(r"\approx", "≈").replace(r"\pi", " pi ")
    tex = tex.replace(r"\cdot", "*").replace(r"\div", "/").replace("{", "(").replace("}", ")").replace("&", "").strip()
    if "\\pm" in tex and tex != "\\pm":  # both signs, written out
        tex = f"{tex.replace(chr(92) + 'pm', '+')} or {tex.replace(chr(92) + 'pm', '-')}" if "=" in tex else tex.replace("\\pm", "±")
    assert "\\" not in tex, f"no way to check {tex}"
    return tex


def letters(math: str) -> set[str]:
    return set(re.findall(r"[A-Za-z]", re.sub(r" (and|or|pi) |sqrt|sin|cos|tan|ln|log(_\w+)?|(?<![A-Za-z])e(?![A-Za-z])", " ", math)))


def value(math: str) -> float:
    return float(run(f"decimal({math})").text)


def assert_close(tex: str, where: str) -> None:
    """Both sides of an approximately equals sign differ by less than a hundredth of their size."""
    for a, b in re.findall(r"([^=]+)\\approx([^=]+)", tex):
        a, b = typed(a), typed(b)
        if rounded := re.fullmatch(r"\d+(?:\.(\d+))?", b.strip()):
            assert abs(value(a) - float(b)) <= 0.5001 * 10 ** -len(rounded[1] or ""), f"{where}: {tex} isn't rounded right"
        assert run(f"decimal(abs(({a}) - ({b}))) < decimal(abs({a}))/100").text == "true", f"{where}: {tex}"


def is_inequality(math: str) -> bool:
    """An inequality, or anything else that ``run`` solves in one go: several parts, or an absolute value."""
    return bool(re.search(r"[<>|]| or ", math))


def assert_same_inequalities(lines: list[str], where: str) -> None:
    """Every line is true for the same numbers, or the same points, as the last one."""
    want = run(lines[-1]).text
    want = {"true": "all real numbers", "false": "no solution"}.get(want, want)
    for line in lines[:-1]:
        found = run(line).text
        parts = [[side.split("=")[-1] for side in text.split(" or ")] for text in (found, want)]  # (1 + sqrt(5))/2 is 1/2 + sqrt(5)/2
        same = "=" in found and not re.search("[<>]", found + want) and len(parts[0]) == len(parts[1]) and all(map(is_same, *parts))
        assert found == want or same, f"{where}: {line} gives {found}, and {lines[-1]} gives {want}"


def check_geometry(problem: str, answer: str, asked: list[str], said: list[str], where: str) -> bool:
    """An answer about lengths and angles starts with its size, and shows where it comes from: a calculation, an equation or a rule in words."""
    if "geometry" not in where:
        return False
    size = re.match(r"(?:\$`x = )?(\d+(?:\.\d+)?)(?:`\$)?(?:°| |,|\.|:)", answer)
    sums = [f for f in said if f.count("=") == 1 and not letters(f)]
    equations = [f for f in said if f.count("=") == 1 and letters(f) == {"x"}]
    if len(equations) > 1:
        solved = [f for f in equations if re.fullmatch(r"x = [\d.]+", f)]
        assert len(solved) == 1, where
        assert_same_solutions([*(f for f in equations if f not in solved), *solved], where)
        sizes = [run(f"subs({f}, {solved[0]})").text for f in asked if "=" not in f and "x" in f and re.search(r"\d", f)]
        assert not sums or not sizes or {f.split("=")[1].strip() for f in sums} & set(sizes), f"{where}: x isn't put into any size of the question"
    if len(equations) == 1 and not sums and size:
        assert size[1] in re.findall(r"[\d.]+", run(f"solve({equations[0]})").text), f"{where}: {size[1]} doesn't solve it"
        return True
    about = [f for f in said if "≈" in f]
    for f in about if size else []:
        if ratio := re.fullmatch(rf"(sin|cos|tan)\({re.escape(size[1])}°\) ≈ (.+)", f):  # an angle: the ratio leads back to it
            found = value(f"degrees(a{ratio[1]}({ratio[2]}))")
            assert round(found, len(size[1].partition(".")[2])) == float(size[1]), f"{where}: it's {found}"
            return True
    if size and (sums or equations or about):
        results = [re.split("[=≈]", f)[1].strip() for f in [*sums, *equations, *about]]
        assert size[1] in results, f"{where}: {size[1]} is not the result of any step"
    return True


def moved(problem: str) -> tuple[str, str] | None:
    """Where the words of a question about moves take its point: every slide, reflection, turn and scaling, one after the other."""
    places = [p for f in INLINE.findall(problem) if (p := pair(typed(f)))]
    if not places or not re.search("Where does it land|What's the midpoint", problem):
        return None
    if "midpoint" in problem:
        return tuple(f"(({a}) + ({b}))/2" for a, b in zip(*places[:2]))
    x, y = places[0]
    for step in re.split(r"\band then\b", problem.split("Where does")[0]):
        cx, cy = places[1] if len(places) > 1 else ("0", "0")
        mirror = re.search(r"over the line \$`([xy]) = (.+?)`\$", step)
        factor = re.search(r"factor (?:\$`(.+?)`\$|(\d+(?:\.\d+)?))", step)
        if "over the x-axis" in step:
            y = f"-({y})"
        elif "over the y-axis" in step:
            x = f"-({x})"
        elif mirror and mirror[2] == "x":
            x, y = y, x
        elif mirror and mirror[1] == "x":
            x = f"2 * ({mirror[2]}) - ({x})"
        elif mirror:
            y = f"2 * ({mirror[2]}) - ({y})"
        elif factor:
            k = typed(factor[1] or factor[2])
            x, y = f"({cx}) + ({k}) * (({x}) - ({cx}))", f"({cy}) + ({k}) * (({y}) - ({cy}))"
        elif turn := re.search(r"turned by (\d+)°( clockwise)?", step):
            for _ in range((-1 if turn[2] else 1) * int(turn[1]) // 90 % 4):
                x, y = f"({cx}) - (({y}) - ({cy}))", f"({cy}) + (({x}) - ({cx}))"
        else:
            across, up = re.search(r"moved (\d+) to the (?:right|left)", step), re.search(r"and (\d+) (?:up|down)", step)
            x = f"({x}) {'+' if 'right' in step else '-'} {across[1]}"
            y = f"({y}) {'+' if ' up' in step else '-'} {up[1]}"
    return x, y


def check_moves(problem: str, answer: str, asked: list[str], said: list[str], where: str) -> bool:
    """Check an answer about a point that moves, a midpoint, a slope or a line. False when it's about something else."""
    if "geometry 6" not in where and "geometry 7" not in where or not any(pair(f) or letters(f) == {"x", "y"} for f in asked):
        return False
    if want := moved(problem):
        found = pair(said[0])
        assert found and all(map(is_same, want, found)), f"{where}: it lands on {[run(w).text for w in want]}"
        return True
    return "^2" not in "".join(asked) and bool(re.search("Which line goes|What's the slope of the line through|cross\\?|on the line", problem)) and check_points_and_lines(problem, answer, asked, said, where)


def check_inequalities(problem: str, answer: str, asked: list[str], said: list[str], where: str) -> bool:
    """Check an answer about inequalities. False when it's about something else."""
    if not any(is_inequality(f) for f in [*asked, *said]):
        return False
    words = answer.lower()
    rules = [f for f in asked if is_inequality(f)]
    if "Write " in problem and "on the left" not in problem:  # words into signs: only that it can be read, and a plan that fits
        assert all(run(f).text for f in said if is_inequality(f)), where
        for point in (p for f in said if (p := pair(f))):
            assert all(holds(f, point) for f in said if is_inequality(f)), where
        if "|" in said[0]:
            assert_same_inequalities(said[:2], where)
    elif "corner" in problem:
        corner = pair(said[0])
        assert corner and all(fits(re.sub("[<>]=?", "=", f), corner, ("x", "y")) for f in rules), where
        assert all(holds(f, corner) for f in rules) == (" Yes" in answer), where
    elif "common solution" in problem:
        ends = [run(f).text.split() for f in rules]  # y > 2x + 5 and y < 2x + 1: parallel, so the heights at 0 decide
        low, high = (next(run(f"subs({' '.join(e[2:])}, x = 0)").text for e in ends if e[1][0] == sign) for sign in "><")
        assert (run(f"{low} < {high}").text == "true") == answer.startswith("Yes"), where
        assert all(holds(f, p) for f in rules for g in said if (p := pair(g))), where
    elif problem.split(". ", 1)[1].startswith("Is "):
        point = pair(asked[0])
        true = all(holds(f, point or (asked[0], "0")) for f in rules)
        assert true == answer.startswith("Yes"), where
    elif problem.split(". ", 1)[1].startswith("Dashed"):
        _, op, _ = run(rules[0]).text.split(" ", 2)
        assert words.startswith(f"{'solid' if '=' in op else 'dashed'}, {'above' if '>' in op else 'below'}"), where
    elif problem.split(". ", 1)[1].startswith("Draw"):
        op, end = re.fullmatch(r"x (<=|>=|<|>) (.+)", rules[0]).groups()
        assert words.startswith("a filled" if "=" in op else "a hollow") and ("right" if op[0] == ">" else "left") in words and end in typed(answer.replace("$`", "").replace("`$", "")), where
    elif "every number" in words or "no solution" in words:
        assert run(asked[0]).text == ("no solution" if "no solution" in words else "all real numbers"), where
    else:
        assert_same_inequalities([(rules or asked)[0], said[0]], where)
    return True


def check_polynomials(problem: str, answer: str, asked: list[str], said: list[str], where: str) -> bool:
    """Check an answer about degrees, zeros and divisions. False when it's about something else."""
    question = problem.split(". ", 1)[1]
    if question.startswith("Which number completes"):
        assert run(f"discriminant({asked[0]} + {said[0]})").text == "0", where
    elif question.startswith("What is the discriminant"):
        assert_same_value(f"discriminant({asked[0]})", said[0], where)
    elif question.startswith("How many solutions"):
        left, right = asked[0].split("=")
        found = run(f"discriminant({left} - ({right}))").text
        assert found == said[-1] and answer.startswith("Two" if int(found) > 0 else "One" if found == "0" else "None"), where
    elif question.endswith("be factored with whole numbers?"):
        found = run(f"sqrt(discriminant({asked[0]}))").text
        assert found.isdigit() == answer.startswith("Yes"), where
        if found.isdigit():
            assert is_same(said[-1], asked[0]) and check_answer(said[-1], said[-1], "factored") == "right", where
    elif "have exactly one solution" in question:  # the answer is a value of another letter
        left, _ = asked[1].split("=")
        assert run(f"solve(discriminant({left}, x) = 0, {asked[0]})").text == run(said[0]).text, where
    elif question.startswith("What is the vertex of"):
        assert run(f"vertex({asked[0].split('=')[1]})").text.strip("[]").split(", ") == [run(n).text for n in pair(said[0])], where
    elif question.startswith("What is the vertex form"):
        assert_same_value(asked[0], said[0], where)
        assert run(f"square({asked[0]})").text == run(said[0]).text, where
    elif re.search(r"(smallest|largest) (value|product|area|height)", question):
        expression = next(f for f in [*asked, *said] if letters(f) and f not in letters(f))
        assert run(f"vertex({expression})").text.strip("[]").split(", ")[1] in [run(f).text for f in said if not letters(f)], where
        assert ("lowest" in run(f"vertex({expression})").note) == ("smallest" in question), where
    elif question.startswith("Which way does"):
        assert ("lowest" in run(f"vertex({asked[0].split('=')[1]})").note) == answer.startswith("Up"), where
    elif "is narrower" in question:
        sizes = [run(f"abs(({f.split('=')[1]}) / x^2)").text for f in asked]
        assert run(f"{sizes[0]} > {sizes[1]}").text == str(said[0] == asked[0]).lower(), where
    elif "axis of symmetry" in question:
        a, b = re.findall(r"-?\d+", question)
        assert is_same(said[0].split("=")[1], f"(({a}) + ({b}))/2"), where
    elif "is moved" in question:
        right, down = re.findall(r"\d+", question.split("is moved")[1])
        assert_same_value(said[0].split("=")[1], f"subs({asked[0].split('=')[1]}, x = x - {right}) - {down}", where)
    elif "degree of" in problem:
        assert_same_value(f"degree({asked[0]})", said[0], where)
    elif "the zeros of" in problem:
        assert run(f"{asked[0]} = 0").text == run(said[0]).text, where
    elif "has the zeros" in problem:
        zeros = {run(n).text for n in re.findall(r"-?\d+", problem.split("has the zeros")[1])}
        assert set(run(f"{said[0]} = 0").text.replace("x = ", "").split(" or ")) == zeros, where
        assert run(f"coefficients({said[0]})").text.startswith("[1,") and is_same(f"degree({said[0]})", f"degree({asked[0]})"), where
    elif "At which height does the graph" in question:
        assert_same_value(run(f"subs({asked[0]}, x = 0)").text, said[0], where)
    elif "when you put in 10" in question:
        assert run(f"subs({said[0]}, x = 10)").text == re.search(r"[\d,]*\d", question)[0].replace(",", ""), where
    elif question.endswith("a polynomial?"):
        try:
            run(f"degree({asked[0]})")
            assert answer.startswith("Yes"), where
        except MathError:
            assert answer.startswith("No"), where
    elif question.endswith(" right?") and len(asked) == 1 and asked[0].count("=") == 1:
        assert is_same(*asked[0].split("=")) == answer.startswith("Yes"), where
    elif not asked and len(said) > 1 and " or " in said[1]:  # a question in words: an equation, then its solutions
        assert_same_inequalities(said[:2], where)
    elif question.startswith("Which values can't"):  # exactly these numbers leave the fraction without a value
        named = {int(n) for n in re.findall(r"-?\d+", answer.split(". ")[0])}
        for n in range(-9, 10):
            try:
                run(f"subs({asked[-1]}, {asked[0]}={n})")
                assert n not in named, where
            except MathError:
                assert n in named, where
    elif said and "!=" in said[-1]:  # a fraction made shorter, and the value that has to stay forbidden
        assert_same_value(asked[0], said[0], where)
        assert check_answer(said[0], said[0], "simplest") == "right", where
        value = said[-1].split("!=")[1]
        assert f"can't be {run(value).text}." in run(asked[0]).note, where
    elif asked and re.fullmatch(r"\([^/]+\) / \([^/]+\)", asked[0]):  # a division, perhaps with a remainder
        whole, rest = run(f"polydiv({asked[0].replace(' / ', ', ')})").text[1:-1].split(", ")
        if "Without dividing" in question:
            assert said[0] == rest, where
        else:
            assert_same_value(whole, said[0], where)
            assert rest == (said[1] if "remainder" in answer else "0"), where
    else:
        return False
    return True


def holds(rule: str, point: tuple[str, str]) -> bool:
    """Whether an inequality is true for x and y."""
    return run(put_in(rule, point, ("x", "y"))).text == "true"


def put_in(math: str, point: tuple[str, str], names: tuple[str, str]) -> str:
    for name, value in zip(names, point):
        math = re.sub(rf"(?<=[0-9A-Za-z)]){name}", f"*({value})", math).replace(name, f"({value})")
    return math


def solutions(equation: str, letter: str) -> str:
    return run(f"solve({equation}, {letter})").text


def is_same(a: str, b: str) -> bool:
    return run(f"({a}) - ({b})").text == "0"


def assert_same_value(a: str, b: str, where: str) -> None:
    assert is_same(a, b), f"{where}: {a} is not {b}"


def assert_same_solutions(equations: list[str], where: str) -> None:
    """Every equation says the same about the letter that stands alone in the last one."""
    sides = [side.strip() for side in equations[-1].split("=")]
    alone = [side for side in sides if len(side) == 1 and side.isalpha()]
    unknown = alone[0] if alone else next(iter(letters(equations[0])))
    want = solutions(equations[-1], unknown) if letters(equations[-1]) else None
    for equation in equations[:-1]:
        found = solutions(equation, unknown)
        if want is None:
            truth = is_same(*sides)
            assert (found == "all real numbers") if truth else (found == "no solution"), f"{where}: {equation}"
        else:
            same = found == want or (found.count("=") == want.count("=") == 1 and is_same(found.split("=")[1], want.split("=")[1]))
            assert same, f"{where}: {equation} gives {found}, and {equations[-1]} gives {want}"


def rows(block: str) -> list[str]:
    inner = re.sub(r"\\(begin|end)\{aligned\}", "", block)
    return [row.split("&&")[0].strip() for row in inner.split(r"\\") if row.strip()]


def pair(text: str) -> tuple[str, str] | None:
    """Both numbers of a point such as (3, -1/2)."""
    m = re.fullmatch(r"\(([^,=]+),([^,=]+)\)", text.strip())
    return (m.group(1).strip(), m.group(2).strip()) if m else None


def fits(equation: str, point: tuple[str, str], names: tuple[str, str]) -> bool:
    """Whether the point makes the equation true."""
    return is_same(*put_in(equation, point, names).split("="))


def system_names(equations: list[str]) -> tuple[str, str]:
    """The two letters in the order of a pair: x and y, or as they turn up."""
    names = list(dict.fromkeys(re.findall(r"[a-z]", " ".join(equations))))
    assert len(names) == 2, equations
    return ("x", "y") if set(names) == {"x", "y"} else (names[0], names[1])


def slope(a: tuple[str, str], b: tuple[str, str]) -> str:
    return run(f"(({b[1]}) - ({a[1]})) / (({b[0]}) - ({a[0]}))").text


def check_points_and_lines(problem: str, answer: str, asked: list[str], said: list[str], where: str) -> bool:
    """Check an answer about points, lines or a system. False when it's about something else."""
    points = [p for f in asked if (p := pair(f))]
    equations = [f for f in asked if f.count("=") == 1 and letters(f) == {"x", "y"}]
    result = pair(said[0]) if said else None
    if len(equations) == 2 and not points:  # a system, or two lines to compare
        names = system_names(equations)
        found = run(f"solve({', '.join(equations)})").text
        if result:
            assert all(fits(e, result, names) for e in equations), where
            return True
        words = answer.lower()
        if words.startswith(("no solution", "none.", "parallel")):
            assert found == "no solution", where
        elif words.startswith(("every point", "endlessly", "the same")):
            assert found != "no solution" and letters(found.split("=")[-1]), where
        elif words.startswith(("perpendicular", "none of these")):
            ms = [run(f"diff({solutions(e, 'y').split('=')[1]}, x)").text for e in equations]
            assert is_same(f"({ms[0]}) * ({ms[1]})", "-1") == words.startswith("perp"), where
        else:
            assert words.startswith("one"), where
            assert found.count("=") == 2, where
        return True
    if len(equations) == 1 and "solutions of" in problem:
        found = [p for f in said if (p := pair(f))]
        assert len(found) == 2 and all(fits(equations[0], p, ("x", "y")) for p in found), where
        return True
    if points and answer.startswith(("Yes", "No")):
        assert all(fits(e, points[0], ("x", "y")) for e in equations) == answer.startswith("Yes"), where
        return True
    if len(points) == 2 and said and "=" not in said[0]:
        assert_same_value(slope(*points), said[0], where)
        return True
    if len(points) == 2 and answer.startswith("Undefined"):
        assert is_same(points[0][0], points[1][0]), where
        return True
    if len(points) == 2 and "What is" in problem:  # a coordinate is missing, and the slope is known
        name, value = said[0].split("=")
        filled = [(a.replace(name.strip(), value), b.replace(name.strip(), value)) for a, b in points]
        assert_same_value(slope(*filled), next(f for f in asked if not pair(f)), where)
        return True
    if points and said and "=" in said[0] and "through" in problem.lower():
        assert all(fits(said[0], p, ("x", "y")) for p in points), where
        if "=" in said[0] and said[0].startswith("y"):
            m = run(f"diff({said[0].split('=')[1]}, x)").text
            given = [f for f in asked if not letters(f) and not pair(f)]
            if given:
                assert_same_value(m, given[0], where)
            for e in equations:
                other = run(f"diff({solutions(e, 'y').split('=')[1]}, x)").text
                assert is_same(m, other) if "parallel" in problem else is_same(f"({m}) * ({other})", "-1"), where
        return True
    if "y-intercept" in "".join(said) or result and len(equations) == 1:
        for place in [p for f in said if (p := pair(f))]:
            assert fits(equations[0], place, ("x", "y")) and "0" in place, where
        return True
    if len(equations) == 1 and " when " in problem:
        assert fits(equations[0], (asked[-1].split("=")[1], said[0].split("=")[1]), ("x", "y")), where
        return True
    if len(equations) == 1 and "standard form" in problem:
        assert_same_solutions([f for f in said if "=" in f] + [solutions(equations[0], "y")], where)
        return True
    if len(equations) == 1 and answer.startswith("The slope is"):
        assert_same_value(run(f"diff({solutions(equations[0], 'y').split('=')[1]}, x)").text, said[0], where)
        return True
    if not equations and sum(f.count("=") == 1 for f in said[:2]) == 2 and len(letters(said[0] + said[1])) == 2 and letters(said[0]) | letters(said[1]) == letters(said[0] + said[1]):
        names = system_names(said[:2])  # a question in words: two equations, then the pair, or both numbers
        found = next((p for f in said[2:] if (p := pair(f))), None) or tuple(f.split("=")[1] for name in names for f in said[2:] if f.startswith(name) and "=" in f)[:2]
        if len(found) == 2:
            assert all(fits(e, found, names) for e in said[:2]), where
            return True
    return False


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_a_system_is_solved_by_the_pair_after_it(path):
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"```math\n\\begin\{cases\}(.*?)\\end\{cases\}\n```", text)
    for system, after in zip(parts[1::2], parts[2::2]):
        equations = [typed(e) for e in system.split(r"\\")]
        if is_inequality(equations[0]):  # a point inside comes first, and a point outside after it
            inside, outside = [p for f in INLINE.findall(after) if r"\text" not in f and (p := pair(typed(f)))][:2]
            assert all(holds(e, inside) for e in equations) and not all(holds(e, outside) for e in equations), f"{path.name}: {system}"
            continue
        found = run(f"solve({', '.join(equations)})").text
        if found.count("=") == 1 or found == "no solution":
            assert re.search(r"no solution" if found == "no solution" else r"every point", after), f"{path.name}: {system}"
            continue
        names = system_names(equations)
        pairs = [p for f in INLINE.findall(after) if r"\text" not in f and (p := pair(typed(f)))]
        in_words = [f.split("=")[1].strip() for name in names for f in map(typed, (f for f in INLINE.findall(after) if "text" not in f)) if re.fullmatch(rf"{name} = [-0-9./]+", f)]
        assert any(all(fits(e, p, names) for e in equations) for p in [*pairs, tuple(in_words[:2])] if len(p) == 2), f"{path.name}: {system}"


@pytest.mark.parametrize("path", SOLVED, ids=lambda p: p.stem)
def test_every_line_of_a_worked_example_follows(path):
    text = path.read_text(encoding="utf-8")
    for match in BLOCK.finditer(text):
        check_worked(match.group(1), text[: match.start()], path.name)


def check_worked(block: str, before: str, where: str) -> None:
    """The rows of a ``math`` block follow from each other. ``before`` is the text above it."""
    if r"\approx" in block:
        assert_close(block, where)
        return
    if r"\text" in block.split("&&")[0] or r"\begin{cases}" in block or NAMED.search(block):
        return  # words, a system (see below), or the names of angles
    found = rows(block)
    if len(found) == 1 or found[1].startswith("&="):  # a chain: a = b = c
        parts = [typed(p) for p in " ".join(found).split("=")]
        if len(found) == 1 and len(parts) <= 2 and letters(typed(found[0])) and ("±" in parts[-1] or len(parts) == 2 and not is_same(*parts)):
            return  # an equation to solve, or a formula, shown on its own
        if len(parts) > 2 and re.fullmatch("[a-z]", parts[0].strip()):  # m = ..., the name of a value
            del parts[0]
        if len(parts) > 1 and letters(parts[0]) and not letters(parts[1]):  # "For x = -2:", and then the number is put in
            name, value = typed(INLINE.findall(before)[-1]).split("=")
            parts[0] = run(f"subs({parts[0]}, {name} = {value})").text
        for a, b in zip(parts, parts[1:]):
            assert_same_value(a, b, where)
    elif not letters(typed(" ".join(found))):  # a list of facts
        for row in found:
            assert run(typed(row)).text == "true", f"{where}: {row}"
    elif is_inequality(typed(" ".join(found))):
        assert_same_inequalities([typed(row) for row in found], where)
    else:
        assert_same_solutions([typed(row) for row in found], where)


@pytest.mark.parametrize("path", SOLVED, ids=lambda p: p.stem)
def test_every_answer_solves_its_problem(path):
    _, text = parse_front_matter(path.read_text(encoding="utf-8"))
    lists = ANSWERS.findall(text)
    assert len(lists) == text.count(":::solution Answers") == 1
    for problems, answers in lists:
        problems, answers = ITEM.findall(problems), ITEM.findall(answers)
        assert [n for n, _ in problems] == [n for n, _ in answers] == [str(n + 1) for n in range(len(problems))]
        assert len(problems) >= 7
        for (number, problem), (_, answer) in zip(problems, answers):
            problem = f"{number}. {problem}"
            where = f"{path.name} {problem}"
            asked, said = ([typed(f) for f in INLINE.findall(t) if not NAMED.search(f)] for t in (problem, answer))
            if check_moves(problem, answer, asked, said, f"{path.parent.name} {where}") or check_geometry(problem, answer, asked, said, f"{path.parent.name} {where}") or check_polynomials(problem, answer, asked, said, where) or check_inequalities(problem, answer, asked, said, where) or check_points_and_lines(problem, answer, asked, said, where):
                continue
            if problem.split(". ", 1)[1].startswith("What is ") and len(asked) == 2 and re.match("[a-z] *=", asked[1]):
                assert_same_value(run(f"subs({asked[0]}, {asked[1]})").text, said[0], where)
                continue
            if "Between which" in problem:
                assert run(f"{said[0]} < {asked[0]} < {said[1]}").text == "true" and is_same(f"{said[0]} + 1", said[1]), where
                continue
            if "For which" in problem:  # the answer is a value of another letter
                name, value = said[0].split("=")
                assert solutions(asked[1].replace(name.strip(), f"({value})"), "x") == "no solution", where
                continue
            if "every number" in answer.lower() or "no solution" in answer.lower():
                want = "no solution" if "no solution" in answer.lower() else "all real numbers"
                assert solutions(asked[0], next(iter(letters(asked[0])))) == want, where
                continue
            equations = [f for f in [*asked[:1], *said] if f.count("=") == 1 and letters(f)]
            if "Solve " in problem or (asked and "=" in asked[0] and "solution of" not in problem and "never" not in problem):
                assert said and "=" in said[0], where
            if len(equations) > 1:
                final = next(f for f in [*said, *asked] if re.fullmatch(r"[A-Za-z] *=.*", f))
                assert_same_solutions([*(f for f in equations if f != final), final], where)
            elif asked and said and "=" not in asked[0] and not problem.split(".", 1)[1].strip().startswith(("Work out", "A ")):
                assert_same_value(asked[0], said[0], where)
                if 29 <= int(path.name[:2]) <= 36:  # powers and roots: what's asked for is the form
                    assert check_answer(said[0], said[0], "scientific" if "scientific" in problem else "simplest") == "right", where
                if 38 <= int(path.name[:2]) <= 44:  # polynomials: no parentheses left, and nothing to collect
                    assert check_answer(said[0], said[0], "expanded") == "right", where
                if 49 <= int(path.name[:2]) <= 55:  # factoring: every factor is finished
                    assert check_answer(said[0], said[0], "factored") == "right", where


@pytest.mark.parametrize("path", [p for p in LESSONS if p not in COMPLEX + EXPONENTIAL + SEQUENCES + TRIGONOMETRY + PRECALCULUS + CALCULUS + STATISTICS + LINEAR_ALGEBRA + DISCRETE_MATH + ARITHMETIC + MULTIVARIABLE + NUMERICAL + ABSTRACT + REAL], ids=lambda p: p.stem)
def test_formulas_with_numbers_are_true(path):
    text = BLOCK.sub("", path.read_text(encoding="utf-8"))
    for tex in INLINE.findall(text):
        assert_close(tex, path.name)
        tex = tex.split(r"\approx")[0]
        if not re.search(r"[=<>]|\\[lg]e\b", tex) or tex in FALSE or not re.search(r"\d", tex) or re.search(r"\\(ne|text)", tex) or NAMED.search(tex):
            continue
        sides = typed(tex).split("=")
        if not letters(typed(tex)) and is_inequality(typed(tex)):
            assert run(typed(tex)).text == "true", f"{path.name}: {tex}"
        elif not letters(typed(tex)):
            for a, b in zip(sides, sides[1:]):
                assert_same_value(a, b, path.name)


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_a_graph_shows_what_its_title_says(path):
    for block in re.findall(r"^```graph\n(.*?)\n```$", path.read_text(encoding="utf-8"), re.S | re.M):
        title = re.search(r"^title: (.+)$", block, re.M)
        if title and "\nvenn " not in block and is_inequality(title[1]) and "=" not in re.sub("[<>]=", "", title[1]):
            drawn = re.search(r"^(?:mark )?([-xy0-9].*[<>=].*)$", re.sub(r"^\w[\w ]*:.*$", "", block, flags=re.M), re.M)
            assert_same_inequalities([title[1], drawn[1]], f"{path.name}: {title[1]}")


def test_the_checks_can_fail():
    with pytest.raises(AssertionError):
        assert_close(r"\sqrt{20} \approx 4.7", "wrong")
    with pytest.raises(AssertionError):
        assert_same_solutions(["2x + 3 = 11", "2x = 14", "x = 7"], "wrong")
    with pytest.raises(AssertionError):
        assert_same_value("2 + 3 * 4", "20", "wrong")
    for problem, answer in [
        ("$`x + y = 5`$ and $`x - y = 1`$", "$`(2, 3)`$"),
        ("$`y = 2x`$ and $`y = 2x + 1`$", "One"),
        ("$`y = 2x`$ and $`y = 3x`$", "No solution."),
        ("$`y = 2x`$ and $`y = -2x`$", "Perpendicular."),
        ("Through $`(1, 2)`$ and $`(3, 4)`$", "$`y = 2x`$"),
        ("Through $`(1, 2)`$, perpendicular to $`y = 2x`$", "$`y = 2x`$"),
        ("$`(1, 2)`$ and $`(3, 4)`$", "$`2`$"),
        ("Is $`(1, 2)`$ a solution of $`y = 3x`$?", "Yes"),
        ("Two numbers", "$`x + y = 4`$ and $`x - y = 2`$, so it's $`(1, 3)`$"),
    ]:
        with pytest.raises(AssertionError):
            check_points_and_lines(problem, answer, *([typed(f) for f in INLINE.findall(t)] for t in (problem, answer)), "wrong")
    for problem, answer in [
        ("The point $`(2, 9)`$ is reflected over the line $`y = x`$. Where does it land?", "$`(-9, 2)`$"),
        ("The point $`(5, 2)`$ is turned by 90° clockwise around the origin. Where does it land?", "$`(-2, 5)`$"),
        ("The point $`(4, 1)`$ is moved 2 to the left and 3 up. Where does it land?", "$`(6, 4)`$"),
        ("What's the midpoint of $`(2, 3)`$ and $`(8, 7)`$?", "$`(5, 4)`$"),
    ]:
        with pytest.raises(AssertionError):
            check_moves(problem, answer, *([typed(f) for f in INLINE.findall(t)] for t in (problem, answer)), "geometry 67")
    for problem, answer in [
        ("$`2x + 1 > 7`$", "$`x < 3`$"), ("$`-x < 4`$", "$`x \\ge -4`$"), ("$`|x| < 5`$", "$`x < 5`$"), ("$`|x| = 7`$", "$`x = 7`$"),
        ("$`x > 1`$", "No solution."), ("Is $`-3`$ a solution of $`x > -5`$?", "No"), ("Is $`(1, 2)`$ a solution of $`y > 2x`$?", "Yes"),
        ("Dashed or solid: $`-y > x`$", "Dashed, above."), ("Draw $`x \\le 1`$", "A hollow end at 1, to the left"),
        ("Where is the corner of $`y < 3x`$ and $`x + y \\ge 8`$?", "$`(2, 6)`$. Yes"),
        ("Do $`y > 2x + 5`$ and $`y < 2x + 1`$ have a common solution?", "Yes"),
    ]:
        with pytest.raises(AssertionError):
            check_inequalities(f"1. {problem}", answer, *([typed(f) for f in INLINE.findall(t)] for t in (problem, answer)), "wrong")
    for problem, answer in [
        ("What is the degree of $`x - x^4`$?", "$`1`$"), ("What are the zeros of $`(x - 2)(x + 3)`$?", "$`x = 2 \\text{ or } x = 3`$"),
        ("Which polynomial starts with $`x^2`$ and has the zeros 2 and 5?", "$`x^2 + 7x + 10`$"), ("Is $`x + 1`$ a polynomial?", "No."),
        ("$`(x^2 + 3x + 5) \\div (x + 1)`$", "$`x + 2`$"), ("$`(x^2 + 3x + 5) \\div (x + 1)`$", "$`x + 2`$, remainder $`4`$"),
        ("Is $`x^2 - 9 = (x - 3)^2`$ right?", "Yes"), ("$`\\frac{x^2 - 9}{x + 3}`$", "$`x - 3`$, for $`x \\ne 3`$."),
        ("Which number completes $`x^2 + 6x`$ to a square?", "$`6`$"), ("How many solutions does $`x^2 + 3x + 1 = 0`$ have?", "None. It's $`5`$."),
        ("Can $`6x^2 + x - 12`$ be factored with whole numbers?", "No."), ("What is the vertex of $`y = (x + 5)^2 - 1`$?", "$`(5, -1)`$"),
        ("For which $`k`$ does $`x^2 + kx + 9 = 0`$ have exactly one solution?", "$`k = 6`$"), ("What is the largest value of $`6x - x^2`$?", "$`3`$"),
        ("What is the vertex form of $`x^2 + 8x + 10`$?", "$`(x + 4)^2 + 6`$"), ("Which way does $`y = -(x + 4)^2 + 1`$ open?", "Upward"),
        ("Two numbers", "$`n(n + 1) = 72`$, so $`n = 8 \\text{ or } n = 9`$."),
    ]:
        with pytest.raises(AssertionError):
            check_polynomials(f"1. {problem}", answer, *([typed(f) for f in INLINE.findall(t)] for t in (problem, answer)), "wrong")
    with pytest.raises(MathError):
        solutions("2x + = 3", "x")


def measured(item: dict, places: dict) -> list[list[float]]:
    return [[evalf(subs(c, places)) for c in p] for p in item["points"]]


def degrees(a: list[float], b: list[float], c: list[float]) -> float:
    turn = abs(atan2(a[1] - b[1], a[0] - b[0]) - atan2(c[1] - b[1], c[0] - b[0])) * 180 / pi
    return min(turn, 360 - turn)


def drawings() -> list[tuple[str, str]]:
    """The graphs of the lessons and of the decks that go with them."""
    out = [(path.stem, block) for path in LESSONS for block in re.findall(r"^```graph\n(.*?)\n```$", path.read_text(encoding="utf-8"), re.S | re.M)]
    for deck in (ROOT / "decks").glob("*.json"):
        data = json.loads(deck.read_text(encoding="utf-8"))
        if "geometry" in data["tags"]:
            out += [(q["id"], q["graph"]) for q in data["questions"] if "graph" in q]
    return out


@pytest.mark.parametrize(("name", "text"), drawings(), ids=lambda v: v if "\n" not in v else "")
def test_marks_and_sizes_in_a_drawing_are_right(name, text):
    """An angle is as large as its label says, and sides with the same mark are equal or parallel."""
    graph = parse_graph(text)
    places = {s["name"]: num(Fraction(str(s["value"]))) for s in graph["sliders"]}
    groups: dict[tuple, list] = {}
    for item in graph["items"]:
        if item.get("name") and "at" in item:
            places |= {f"{item['name']}_{axis}": subs(c, places) for axis, c in zip("xy", item["at"])}
        if item["kind"] == "angle" and (size := re.fullmatch(r"([\d.]+)°", item["label"])):
            assert degrees(*measured(item, places)) == pytest.approx(float(size[1]), abs=0.01), f"{name}: {item['label']}"
        if item["kind"] in ("equal", "parallel"):
            (x1, y1), (x2, y2) = measured(item, places)
            groups.setdefault((item["kind"], item["count"]), []).append((x2 - x1, y2 - y1))
    for (kind, _), sides in groups.items():
        assert len(sides) > 1, f"{name}: one mark alone says nothing"
        for (x, y), (u, v) in zip(sides, sides[1:]):
            assert (hypot(x, y) == pytest.approx(hypot(u, v), abs=1e-6)) if kind == "equal" else (x * v == pytest.approx(y * u, abs=1e-6)), f"{name}: {kind}"


def test_links_have_no_brackets_inside():
    """The page shows a link such as [`cross([1, 2])`](...) as plain text, so the words of a link need to be others."""
    for file in sorted((ROOT / "academy" / "tracks").rglob("*.md")):
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            assert not re.search(r"\[`[^`]*\][^`]*`\]\(/", line), f"{file.name}:{number}"
