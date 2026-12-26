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
ANSWERS = re.compile(r"((?:^\d+\. .*\n)+)\n:::solution Answers\n((?:^\d+\. .*\n)+):::", re.M)


def typed(tex: str) -> str:
    """LaTeX as somebody would type it into the math tools."""
    tex = re.sub(r"\\text\{[^{}]*\}", "", tex)
    while (new := re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", tex)) != tex:
        tex = new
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


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_line_of_a_worked_example_follows(path):
    text = path.read_text(encoding="utf-8")
    for match in BLOCK.finditer(text):
        found = rows(match.group(1))
        if len(found) == 1 or found[1].startswith("&="):  # a chain: a = b = c
            parts = [typed(p) for p in " ".join(found).split("=")]
            if len(found) == 1 and len(parts) == 2 and letters(typed(found[0])) and not is_same(*parts):
                continue  # an equation to solve, or a formula, shown on its own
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
        problems, answers = problems.splitlines(), answers.splitlines()
        assert len(problems) == len(answers) >= 7
        for problem, answer in zip(problems, answers):
            where = f"{path.name} {problem}"
            asked, said = [typed(f) for f in INLINE.findall(problem)], [typed(f) for f in INLINE.findall(answer)]
            if "For which" in problem:  # the answer is a value of another letter
                name, value = said[0].split("=")
                assert solutions(asked[1].replace(name.strip(), f"({value})"), "x") == "no solution", where
                continue
            if "every number" in answer.lower() or "no solution" in answer.lower():
                want = "no solution" if "no solution" in answer.lower() else "all real numbers"
                assert solutions(asked[0], next(iter(letters(asked[0])))) == want, where
                continue
            equations = [f for f in [*asked[:1], *said] if f.count("=") == 1 and letters(f)]
            if "Solve " in problem or (asked and "=" in asked[0] and "solution of" not in problem):
                assert said and "=" in said[0], where
            if len(equations) > 1:
                final = next(f for f in equations if re.fullmatch(r"[A-Za-z] *=.*", f) and f != equations[0])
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
    with pytest.raises(MathError):
        solutions("2x + = 3", "x")
