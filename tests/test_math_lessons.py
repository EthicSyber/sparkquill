"""The math in the Mathematics school is right: SparkQuill's own solver works out every line again.

* the lines of a ``math`` block that starts from an equation all have the same solutions
* a chain of equals signs has the same value all along, for any value of its letters
* an answer in a list of answers solves the problem with the same number
* a formula with numbers only is true, unless the lesson says that it isn't
"""

import re
from pathlib import Path

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.errors import MathError
from sparkquill.mathkit import run

ROOT = Path(__file__).resolve().parent.parent
TRACKS = [p.parent for p in sorted((ROOT / "academy" / "tracks").glob("*/_track.md")) if parse_front_matter(p.read_text(encoding="utf-8"))[0]["school"] == "Mathematics"]
LESSONS = [page for track in TRACKS for page in sorted(track.glob("[0-9]*.md"))]
#: What a lesson calls false.
FALSE = {"3 = 5", "6 = 5"}

INLINE = re.compile(r"\$`(.+?)`\$")
BLOCK = re.compile(r"^```math\n(.*?)\n```$", re.S | re.M)
ANSWERS = re.compile(r"^## Practice\n(.*?)^:::solution Answers\n(.*?)^:::$", re.S | re.M)
ITEM = re.compile(r"^(\d+)\. (.*)$", re.M)


def typed(tex: str) -> str:
    """LaTeX as somebody would type it into the math tools."""
    tex = re.sub(r"\\text\{[^{}]*\}", "", tex)
    while (new := re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", tex)) != tex:
        tex = new
    tex = re.sub(r"\\(left|right)", "", tex)
    tex = tex.replace(r"\cdot", "*").replace(r"\div", "/").replace("{", "(").replace("}", ")").replace("&", "").strip()
    assert "\\" not in tex, f"no way to check {tex}"
    return tex


def letters(math: str) -> set[str]:
    return set(re.findall(r"[A-Za-z]", math))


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
    for name, value in zip(names, point):
        equation = re.sub(rf"(?<=[0-9A-Za-z)]){name}", f"*({value})", equation)
        equation = equation.replace(name, f"({value})")
    return is_same(*equation.split("="))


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
        found = run(f"solve({', '.join(equations)})").text
        if found.count("=") == 1 or found == "no solution":
            assert re.search(r"no solution" if found == "no solution" else r"every point", after), f"{path.name}: {system}"
            continue
        names = system_names(equations)
        pairs = [p for f in INLINE.findall(after) if r"\text" not in f and (p := pair(typed(f)))]
        in_words = [f.split("=")[1].strip() for name in names for f in map(typed, (f for f in INLINE.findall(after) if "text" not in f)) if re.fullmatch(rf"{name} = [-0-9./]+", f)]
        assert any(all(fits(e, p, names) for e in equations) for p in [*pairs, tuple(in_words[:2])] if len(p) == 2), f"{path.name}: {system}"


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_line_of_a_worked_example_follows(path):
    text = path.read_text(encoding="utf-8")
    for match in BLOCK.finditer(text):
        if r"\text" in match.group(1).split("&&")[0] or r"\begin{cases}" in match.group(1):
            continue  # words, or a system: see below
        found = rows(match.group(1))
        if len(found) == 1 or found[1].startswith("&="):  # a chain: a = b = c
            parts = [typed(p) for p in " ".join(found).split("=")]
            if len(found) == 1 and len(parts) == 2 and letters(typed(found[0])) and not is_same(*parts):
                continue  # an equation to solve, or a formula, shown on its own
            if len(parts) > 2 and re.fullmatch("[a-z]", parts[0].strip()):  # m = ..., the name of a value
                del parts[0]
            if len(parts) > 1 and letters(parts[0]) and not letters(parts[1]):  # "For x = -2:", and then the number is put in
                name, value = typed(INLINE.findall(text[: match.start()])[-1]).split("=")
                parts[0] = run(f"subs({parts[0]}, {name} = {value})").text
            for a, b in zip(parts, parts[1:]):
                assert_same_value(a, b, path.name)
        elif not letters(typed(" ".join(found))):  # a list of facts
            for row in found:
                assert_same_value(*typed(row).split("="), path.name)
        else:
            assert_same_solutions([typed(row) for row in found], path.name)


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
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
            asked, said = [typed(f) for f in INLINE.findall(problem)], [typed(f) for f in INLINE.findall(answer)]
            if check_points_and_lines(problem, answer, asked, said, where):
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


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_formulas_with_numbers_are_true(path):
    text = BLOCK.sub("", path.read_text(encoding="utf-8"))
    for tex in INLINE.findall(text):
        if "=" not in tex or tex in FALSE or re.search(r"\\(ne|text|circ)", tex):
            continue
        sides = typed(tex).split("=")
        if not letters(typed(tex)):
            for a, b in zip(sides, sides[1:]):
                assert_same_value(a, b, path.name)


def test_the_checks_can_fail():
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
    with pytest.raises(MathError):
        solutions("2x + = 3", "x")
