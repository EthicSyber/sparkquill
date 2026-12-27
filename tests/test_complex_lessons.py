"""The lessons about complex numbers are right: every formula and every answer is worked out again.

Letters in a rule, such as ``(a + bi)(a - bi) = a^2 + b^2``, are replaced by numbers. Equations are checked by putting the
solutions in. An answer in words that no program can check is in :data:`BY_HAND`.
"""
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import check_answer, run

from .test_math_lessons import ANSWERS, COMPLEX, INLINE, ITEM, is_same, rows
from .test_math_lessons import typed as plain

#: Numbers to stand for the letters of a rule.
VALUES = {"a": "(5)", "b": "(3)", "c": "(2)", "d": "(7)", "h": "(4)", "k": "(6)", "r": "(1+2i)", "s": "(4-3i)", "z": "(3+4i)", "w": "(1-2i)"}
#: What is only assumed for a moment, or true for some numbers and not for others.
SAID_ONLY = {r"a + bi = c + di", r"a - c = (d - b)i", "a = c", "b = d", "z^2 + bz + c = 0", r"\overline{z}^2 + b\overline{z} + c = 0", "|z| = 3", "3 + 2i = 5"}
#: Practice answers that were checked by a person: the number of the lesson, and of the problem.
BY_HAND = {"18.9", "18.10", "19.1", "19.2", "19.9", "19.10", "20.3", "20.5", "20.8", "20.9", "20.10", "21.1", "21.10"}


def typed(tex: str) -> str:
    """LaTeX as somebody would type it, with ``conj( )`` for a bar."""
    tex = tex.replace(r"\,", " ").replace(r"\dfrac", r"\frac")
    while r"\overline{" in tex:
        start = tex.index(r"\overline{")
        end, depth = start + 10, 1
        while depth:
            depth += {"{": 1, "}": -1}.get(tex[end], 0)
            end += 1
        tex = f"{tex[:start]}conj({tex[start + 10:end - 1]}){tex[end:]}"
    return plain(tex)


def signs(tex: str) -> list[str]:
    """Both ways to read a formula with a plus or minus sign."""
    return [tex.replace(r"\pm", "+"), tex.replace(r"\pm", "-")] if r"\pm" in tex else [tex]


def with_numbers(math: str) -> str:
    math = re.sub(r"conj|sqrt", lambda m: m[0].upper(), math)
    return re.sub(r"[abcdhkrszw]", lambda m: VALUES[m[0]], math).replace("CONJ", "conj").replace("SQRT", "sqrt")


def same(a: str, b: str) -> bool:
    return run(f"simplify(expand(({a}) - ({b})))").text == "0" or is_same(a, b)


def solves(x: str, equation: str) -> bool:
    left, right = equation.split("=")
    return same(re.sub("x", f"({x})", left), re.sub("x", f"({x})", right))


def check_chain(tex: str, where: str) -> bool:
    """``a = b = c``: neighbors are equal. False for an equation with x, or something that isn't one."""
    if tex in SAID_ONLY or re.match("[zw] = ", tex) or r"\text" in tex or r"\ldots" in tex:
        return False
    for one in signs(tex):
        math = typed(one)
        sides = [s.strip() for s in math.split("=")]
        if len(sides) < 2 or re.search("[<>≈]", math):
            return False
        if sides[0] == "x":
            sides = sides[1:]
        elif re.search("[xy]", math) and not all(re.search("x", s) for s in sides):
            return False
        for a, b in zip(sides, sides[1:]):
            assert same(with_numbers(a), with_numbers(b)), f"{where}: {tex}"
    return True


@pytest.mark.parametrize("path", COMPLEX, ids=lambda p: p.stem)
def test_what_a_lesson_says_about_complex_numbers_is_true(path):
    _, text = parse_front_matter(path.read_text(encoding="utf-8"))
    text = re.sub(r"^```graph\n.*?\n```$", "", text.split("## Practice")[0], flags=re.S | re.M)
    seen = 0
    for m in re.finditer(r"^```math\n(.*?)\n```$|\$`(.+?)`\$", text, re.S | re.M):
        lines = rows(m[1]) if m[1] and "aligned" in m[1] else [m[1] or m[2]]
        if len(lines) > 1 and "x" in lines[-1]:  # an equation, solved row by row
            found = [typed(s).split("=")[1] for s in signs(lines[-1])]
            for line in lines[:-1]:
                assert {solves(x, typed(s)) for x, s in zip(found, signs(line) * 2)} == {True}, f"{path.name}: {line}"
            seen += 1
        else:
            seen += sum(check_chain(line.replace("&", ""), path.name) for line in lines)
    assert seen > 3, path.name


def check_practice(number: str, problem: str, answer: str, where: str) -> None:
    """Work out the answer to one problem, or find it in the list of those a person has checked."""
    asked, said = ([typed(f) for f in INLINE.findall(t) if r"\pm" not in f and r"\ldots" not in f] for t in (problem, answer))
    first = said[0] if said else ""
    if re.match(r"(Simplify|Calculate) ", problem):
        assert same(asked[0], first), f"{where}: {run(asked[0]).text}"
    elif problem.startswith("Solve ") and "i" in asked[0]:  # one x, with a complex number in front
        assert solves(first.split("=")[1], asked[0]), where
    elif problem.startswith("Solve ") or "all four solutions" in problem:
        want = run(f"zeros({asked[0]})").text
        found = ", ".join(said[:4]) if "all four" in problem else first
        assert check_answer(found, want.replace("x = ", "").replace(" or ", ", "), "any") == "right", f"{where}: {want}"
    elif "the conjugate of" in problem or "its conjugate" in problem:
        z = asked[0]
        assert same(first, {"sum": f"({z}) + conj({z})", "product": f"({z}) * conj({z})"}.get(next(iter(re.findall("sum|product", problem)), ""), f"conj({z})")), where
    elif " part of " in problem:
        assert same(first, f"{'im' if 'imaginary' in problem else 're'}({asked[0]})"), where
    elif "For which real" in problem:
        name, value = first.split("=")
        assert same(*(side.replace(name.strip(), f"({value})") for side in asked[1].split("="))), where
    elif "a solution of" in problem:
        assert answer.startswith("Yes") == solves(asked[0], asked[1]), where
    elif "How far is it" in problem:
        assert same(first, f"abs(({asked[0]}) - ({asked[1]}))"), where
    elif "is turned by" in problem:
        by = {"180°": "-1", "90° clockwise": "-i", "90° counterclockwise": "i"}[re.search(r"180°|90° \w+", problem)[0]]
        assert same(first, f"({asked[0]}) * ({by})"), where
    elif "Which equation" in problem:
        z = asked[-1]
        assert solves(z, first) and same(first.split("=")[0], f"x^2 - (({z}) + conj({z}))x + ({z}) * conj({z})"), where
    elif problem.startswith("Factor"):
        assert same(first, asked[0]) and first.count("x") == 2 and first.count("(") == 2, where
    else:
        assert number in BY_HAND, f"{where}: nothing checks this answer"
        return
    assert number not in BY_HAND, f"{where}: this one is checked, so take it off the list"
    for f in said[1:]:
        if "=" in f and "x" not in f:
            sides = f.split("=")
            assert all(same(a, b) for a, b in zip(sides, sides[1:])), f"{where}: {f}"


@pytest.mark.parametrize("path", COMPLEX, ids=lambda p: p.stem)
def test_every_answer_about_a_complex_number_is_right(path):
    _, text = parse_front_matter(path.read_text(encoding="utf-8"))
    [(problems, answers)] = ANSWERS.findall(text)
    problems, answers = ITEM.findall(problems), ITEM.findall(answers)
    assert [k for k, _ in problems] == [k for k, _ in answers] == [str(k + 1) for k in range(len(problems))] and len(problems) >= 7
    for (k, problem), (_, answer) in zip(problems, answers):
        check_practice(f"{int(path.name[:2])}.{k}", problem, answer, f"{path.name} {k}. {problem}")


@pytest.mark.parametrize("problem, answer", [
    (r"Simplify $`\sqrt{-20}`$.", r"$`2\sqrt{5}`$"), ("Calculate $`(2 + i)(3 + 4i)`$.", "$`6 + 11i`$"), ("Solve $`x^2 = -64`$.", "$`x = 8i`$"),
    ("Solve $`x^2 - 2x + 5 = 0`$.", r"$`x = 1 + 4i \text{ or } x = 1 - 4i`$"), ("What's the conjugate of $`6 - 5i`$?", "$`-6 + 5i`$"),
    ("What's the imaginary part of $`8 - 9i`$?", "$`9`$"), ("Is $`2 - i`$ a solution of $`x^2 - 4x + 3 = 0`$?", "Yes."),
    ("How far is it from $`2 + 3i`$ to $`5 + 7i`$?", "$`7`$"), ("The point $`5 + 2i`$ is turned by 90° counterclockwise around 0. Where does it land?", "$`2 - 5i`$"),
    ("Factor $`x^2 + 49`$ with complex numbers.", "$`(x - 7)(x + 7)`$"), ("Which equation $`x^2 + bx + c = 0`$ with real coefficients has the solution $`2 + i`$?", "$`x^2 + 4x + 5 = 0`$"),
])
def test_a_wrong_answer_is_found(problem, answer):
    with pytest.raises(AssertionError):
        check_practice("0.0", problem, answer, "wrong")


def test_a_wrong_formula_is_found():
    for tex in (r"(3 + 2i)(1 - 4i) = 3 - 10i - 8 = -5 - 10i", r"(a + bi)(a - bi) = a^2 - b^2", r"x = \frac{4 \pm 6i}{2} = 2 \pm 6i"):
        with pytest.raises(AssertionError):
            check_chain(tex, "wrong")
