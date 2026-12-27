"""The lessons about zeros, fractions with letters and roots are right: every formula and every answer is worked out again.

What a problem asks for decides which tool works it out: ``Divide ... by ...`` goes to polydiv, ``Find every zero of ...``
to zeros. An answer in words that no program can check is in :data:`BY_HAND`.
"""
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import check_answer, run

from .test_math_lessons import ANSWERS, BLOCK, INLINE, ITEM, RATIONAL, is_same, letters, typed

#: Practice answers that were checked by a person: the number of the lesson, and of the problem.
BY_HAND = {"22.1", "22.3", "22.5", "22.6", "22.7", "22.8", "22.9", "22.10", "23.1", "23.2", "23.3", "23.5", "23.6", "23.8", "23.9", "23.10",
           "26.10", "32.8", "32.9", "33.9"}
#: Questions in words, or with a twist: a line for the math tools that gives the answer.
LINES = {
    "22.2": "degree((x - 4)^3 (x + 1))", "22.4": None, "23.4": "subs((x + 1)^2 (x - 3), x = 0)", "23.7": "(x + 2)^2 (x - 3)", "24.8": "subs(x^3 + 27, x = -3)",
    "24.9": "solve(subs(x^3 - 3x^2 + k*x - 4, x = 2) = 0)", "24.10": "subs(x^100 - 1, x = -1)", "29.10": "1/(1/20 + 1/30)",
    "31.1": "1/(1/10 + 1/15)", "31.2": "1/(1/4 - 1/12)", "31.3": "1/(1/12 - 1/20)", "31.6": "120/(60/30 + 60/60)",
    "32.10": "solve(subs(x^2 - k, x = 3) = 0)", "33.10": "solve((x - 4)/(x^2 + 1) = 0)",
    "34.1": "solve((x + 6)/(x - 1) = 0)", "34.3": "solve((x^2 - 4)/(x + 2) = 0)",
}
#: Lesson 26 asks for a polynomial: its zeros, the leading coefficient or a value, and whether it's multiplied out.
WANTED = {
    1: ("x = -1 or x = 1 or x = 4", 3, "leading", 1), 2: ("x = 0 or x = 5", 3, "leading", 1), 3: ("x = -3 or x = 2", 2, 0, 12), 4: ("x = 1", 2, 3, 12),
    5: ("x = -2 or x = 0 or x = 2", 3, 1, -6), 6: ("x = 2 or x = -i or x = i", 3, "leading", 1), 7: ("x = 1 - 3i or x = 1 + 3i", 2, "leading", 1),
    8: ("x = 3 or x = -2i or x = 2i", 3, 1, 20),
}


def solutions(line: str) -> str:
    return run(line).text


def agree(found: str, said: str, where: str) -> None:
    """The same solutions, in any order."""
    assert check_answer(found, said, "any") == "right" or found.replace(" ", "") == said.replace(" ", ""), f"{where}: found {found}, and the lesson says {said}"


def in_order(items: list[str]) -> str:
    return " or ".join(f"x = {i}" for i in items)


def check_practice(key: str, problem: str, answer: str, where: str) -> bool:
    """Work out one practice problem. False when no rule fits."""
    lesson, number = map(int, key.split("."))
    asked, said = ([typed(f) for f in INLINE.findall(t)] for t in (problem, answer))
    plain = re.match(r"-?[\d.]+", answer)
    first = plain[0].rstrip(".") if plain else said[0] if said else ""
    if key == "22.4":
        assert is_same(asked[0], first) and run(f"zeros({asked[0]})").text.count("x =") == 3, where
        return True
    if lesson == 26 and number in WANTED:
        zeros, degree, at, value = WANTED[number]
        agree(run(f"zeros({first})").text, zeros, where)
        assert run(f"degree({first})").text == str(degree), where
        assert (run(f"coefficients({first})").text.strip("[]").split(", ")[0] if at == "leading" else run(f"subs({first}, x = {at})").text) == str(value), where
        assert "Multiply" not in problem or check_answer(first, first, "expanded") == "right", where
        return True
    if key == "26.9":
        rule = first.split("=")[1]
        for f in asked:
            x, y = f.strip("()").split(",")
            assert run(f"subs({rule}, x = {x})").text == y.strip(), where
        return True
    if LINES.get(key):
        found = solutions(LINES[key])
        if "=" in found and "=" not in first:
            found = found.split("=")[1].strip()
        if key == "24.8":
            assert (found == "0") == answer.startswith("Yes"), where
        elif key == "23.7":
            assert is_same(found, first), where
        else:
            agree(found, first, where)
        return True
    if problem.startswith("Divide "):
        whole, rest = run(f"polydiv({asked[0]}, {asked[1]})").text.strip("[]").split(", ")
        assert is_same(whole, first), where
        assert is_same(rest, said[1]) if rest != "0" else "remainder" not in answer, where
        return True
    if problem.startswith("Find every zero of") or "What are the other two" in problem:
        agree(run(f"zeros({asked[0]})").text, in_order(said[: 4 if problem.startswith("Find") else 2] + (asked[1:2] if "other" in problem else [])), where)
        return True
    if problem.startswith("What is ") and len(asked) == 2:
        assert is_same(run(f"subs({asked[0]}, {asked[1]})").text, first), where
        return True
    if problem.startswith("Solve "):
        found = solutions(f"solve({asked[0]})")
        if answer.startswith(("No solution", "Every number")):
            assert found == ("no solution" if answer[0] == "N" else "all real numbers"), f"{where}: {found}"
        else:
            agree(found, first, where)
        return True
    if key == "34.10":
        assert run(f"asymptotes({first.split('=')[1]})").text == ", ".join(asked), where
        return run(f"solve({first.split('=')[1]} = 0)").text == "x = 1"
    if "asymptote" in problem or " a hole" in problem:
        result = run(f"asymptotes({asked[-1].split('=', 1)[1] if lesson != 32 or 'k' not in asked[0] else asked[-1]})")
        lines = result.text.split(", ")
        if "hole" in problem:
            assert first.replace(" ", "") in result.note.replace(" ", "") or first.split(",")[1].strip("() ") and is_same(result.note.split(", ")[1].rstrip(")."), first.split(",")[1][:-1]), f"{where}: {result.note}"
        elif answer.startswith("No."):
            assert not any(line.startswith("x") for line in lines), where
        elif "vertical" in problem:
            assert sorted(line for line in lines if line[0] == "x") == sorted(said[: problem.count("asymptotes") + 1]), f"{where}: {lines}"
        elif "two asymptotes" in problem:
            assert lines == said[:2], where
        else:
            assert is_same(next(line for line in lines if line[0] == "y").split("=")[1], first.split("=")[1]), f"{where}: {lines}"
        return True
    if "cut the y-axis" in problem:
        assert is_same(run(f"subs({asked[0].split('=')[1]}, x = 0)").text, first.split("=")[1]), where
        return True
    if lesson == 31:  # the equation stands behind the answer
        equation = next(f for f in said if "x" in f)
        assert any(is_same(v, first) for v in re.findall(r"x = (-?[\d./]+)", solutions(f"solve({equation})"))), where
        return True
    if lesson in (28, 29) and len(asked) == 1:
        assert is_same(asked[0], first), where
        assert check_answer(first, first, "simplest") == "right", f"{where}: {first} can be shorter"
        return True
    return False


@pytest.mark.parametrize("path", RATIONAL, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    _, text = parse_front_matter(path.read_text(encoding="utf-8"))
    (problems, answers), = ANSWERS.findall(text)
    problems, answers = ITEM.findall(problems), ITEM.findall(answers)
    assert [n for n, _ in problems] == [n for n, _ in answers] and len(problems) >= 7
    for (number, problem), (_, answer) in zip(problems, answers):
        key = f"{int(path.name[:2])}.{number}"
        if key in BY_HAND:
            continue
        assert check_practice(key, problem.strip(), answer.strip(), f"{path.stem} {number}. {problem}"), f"{key} is not checked: {problem} {answer}"


NUMBERS = {"a": "5", "b": "3", "h": "2/7", "k": "4", "u": "11/3", "f(0)": "0"}


def value_of_side(side: str, x: str) -> str:
    side = re.sub(r"\bab\b", "a*b", side)
    side = re.sub(r"(?<![a-z])[abhu](?![a-z])", lambda m: f"({NUMBERS[m[0]]})", side)
    return run(f"subs({side}, x = {x})").text if "x" in side else run(side).text


def always_equal(parts: list[str]) -> bool:
    """A chain of formulas has the same value everywhere: tried with three numbers."""
    for x in ("13", "22/7", "41"):
        values = [evalf_text(value_of_side(p, x)) for p in parts]
        if any(abs(v - values[0]) > 1e-7 * (1 + abs(values[0])) for v in values):
            return False
    return True


def evalf_text(text: str) -> complex:
    from sparkquill.mathkit import expr
    from sparkquill.mathkit.expr import eval_complex
    return eval_complex(expr(text), {})


def equations_of(block: str) -> list[str]:
    inner = re.sub(r"\\(begin|end)\{aligned\}", "", block)
    rows = []
    for row in inner.split(r"\\"):
        row = row.split("&&")[0].replace("&", "").strip()
        if row:
            rows.append(typed(row))
    return rows


@pytest.mark.parametrize("path", RATIONAL, ids=lambda p: p.stem)
def test_every_worked_example_is_right(path):
    text = path.read_text(encoding="utf-8")
    for match in BLOCK.finditer(text):
        rows = equations_of(match[1])
        where = f"{path.stem}: {match[1]}"
        if rows[0].startswith("f("):
            continue  # the form of a polynomial with a letter in front
        if len(rows) == 1 or rows[1].startswith("="):
            assert always_equal(" ".join(rows).split("=")), where
            continue
        name = sorted(letters(re.sub("sqrt|cbrt|or", "", rows[0])))[0]
        found = [set(re.split(r" or ", solutions(f"{'zeros' if '±' in rows[-1] else 'solve'}({row})" if " or " not in row and not re.fullmatch(rf"{name} = .*±.*", row) else row))) for row in rows]
        last = run(rows[-1]).text if " or " in rows[-1] or "±" in rows[-1] else rows[-1] if re.fullmatch(r"[a-z] = [^a-z]+|[^a-z]+ = [a-z]", rows[-1]) else solutions(f"solve({rows[-1]})")
        want = set(last.replace("- ", "-").split(" or ")) if "±" not in last else None
        for row, got in zip(rows[:-1], found):
            if want is None:
                assert len(got) == 2, f"{where}: {row}"
            elif " or " not in row:
                got = {g.replace("- ", "-") for g in got}
                flipped = {" = ".join(reversed(w.split(" = "))) for w in want}
                assert got in (want, flipped) or got < want and "sqrt" in row, f"{where}: {row} gives {got}, and the last row is {want}"


@pytest.mark.parametrize("path", RATIONAL, ids=lambda p: p.stem)
def test_formulas_in_sentences_are_true(path):
    """``a = b`` without a letter is true, and with x it's an identity, unless it's an equation to solve."""
    text = BLOCK.sub("", path.read_text(encoding="utf-8"))
    for tex in INLINE.findall(text):
        line = typed(tex) if not re.search(r"\\(text|approx|ne)", tex) else ""
        if "=" in line and not re.search("[<>]", line) and not letters(re.sub("sqrt|cbrt", "", line)):
            assert always_equal(line.split("=")), f"{path.stem}: {tex}"


def test_synthetic_divisions_are_right():
    """The bottom row of every little table is the quotient and the remainder."""
    text = next(p for p in RATIONAL if p.name.startswith("24")).read_text(encoding="utf-8") + next(p for p in RATIONAL if p.name.startswith("25")).read_text(encoding="utf-8")
    tables = re.findall(r"```text\n(-?\d+) \|(.*)\n +\|(.*)\n +-+\n(.*)\n```", text)
    assert len(tables) == 4
    for a, *rows in tables:
        above, middle, below = ([int(n) for n in row.split()] for row in rows)
        carry = 0
        for k, c in enumerate(above):
            assert below[k] == c + carry
            carry = below[k] * int(a)
            assert k == len(above) - 1 or middle[k] == carry


def test_the_checks_can_fail():
    wrong = {
        "24.2": ("Divide $`x^2 + 5x + 6`$ by $`x + 2`$.", "$`x + 4`$"), "25.1": ("Find every zero of $`x^2 + 4`$.", "$`2`$ and $`-2`$"),
        "26.4": ("The only zero is 1.", "$`2(x - 1)^2`$"), "27.1": ("Solve $`x^2 < 4`$.", "$`x < 2`$"), "28.1": ("$`\\frac{5}{x} + \\frac{2}{x}`$", "$`\\frac{7}{2x}`$"),
        "28.4": ("$`\\frac{x^2}{x}`$", "$`\\frac{x^2}{x}`$"), "30.5": ("Solve $`\\frac{x}{x - 1} = \\frac{1}{x - 1}`$.", "$`x = 1`$"),
        "31.1": ("One printer takes 10 minutes.", "7"), "32.2": ("Which vertical asymptotes does $`y = \\frac{1}{x^2 - 9}`$ have?", "$`x = 3`$ and $`x = 2`$"),
        "33.2": ("Which horizontal asymptote does $`y = \\frac{4x - 1}{2x + 5}`$ have?", "$`y = 4`$"), "35.4": ("Solve $`\\sqrt{x + 2} = x`$.", "$`x = 2 \\text{ or } x = -1`$"),
    }
    for key, (problem, answer) in wrong.items():
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer, key)


def test_every_worked_block_is_found():
    assert sum(len(BLOCK.findall(p.read_text(encoding="utf-8"))) for p in RATIONAL) >= 30
