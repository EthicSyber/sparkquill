"""The lessons about exponentials and logarithms are right: every formula and every answer is worked out again.

Logarithms only have a value for some numbers, so the rules are tested with positive numbers in place of the letters. An
answer such as "3.322, because ..." has to be the rounded value of the formula behind it. What no program can check is
in :data:`BY_HAND`.
"""
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import check_answer, run

from .test_math_lessons import ANSWERS, BLOCK, EXPONENTIAL, INLINE, ITEM, is_same, letters, rows, typed

#: Practice answers that were checked by a person: the number of the lesson, and of the problem.
BY_HAND = {"37.3", "37.5", "39.10", "40.8", "40.10", "41.9", "44.10"}
#: Questions in words: a line for the math tools that gives the answer.
LINES = {
    "37.10": "solve(2^x - 8 = 0)", "38.1": "100*2^(15/3)", "38.2": "200*0.5^(24/8)", "38.4": "50*2^(120/20)",
    "38.5": "3^(1/10)", "38.6": "100*(1 - sqrt(0.81))", "38.7": "120*0.5^(8/5)", "38.8": "ceil(log(0.01, 0.5))", "38.9": "2^(12/4)", "38.10": "100*(1.1^2 - 1)",
    "39.1": "1000*1.06^3", "39.2": "8/4", "39.3": "5*12", "39.4": "1000*1.01^12", "39.5": "1000*e^(0.05*2)", "39.6": "100*(1.02^12 - 1)", "39.7": "(1 + 1/1000)^1000",
    "40.11": "floor(log(50, 3))", "41.2": "asymptotes(ln(x + 2))", "41.3": "solve(log(x, 2) = 0)", "41.8": "solve(log(x) = 4)",
    "42.9": "0.301 + 0.477", "42.10": "1 - 0.301", "43.10": "floor(100*log(3)) + 1",
    "47.1": "-log(0.01)", "47.2": "10^(-5)", "47.3": "10^(7 - 4)", "47.4": "10*log(1000000)", "47.5": "10*log(5)", "47.6": "10^((70 - 50)/10)", "47.7": "4 + log(1000)",
    "47.8": "ceil(log(1000, 2))", "47.9": "10*log(26, 2)", "47.10": "-log(0.0002)",
    "48.1": "ln(2)/ln(1.07)", "48.4": "5730*log(0.25, 0.5)", "48.5": "5730*log(0.8, 0.5)", "48.6": "ln(1.2)", "48.7": "solve(20 + 70*e^(-0.1x) = 40)", "48.8": "solve(200*1.08^x = 1000)",
    "48.9": "log(0.5, 0.88)", "48.10": "solve(1000*5^(x/6) = 20000)",
}
#: A curve is asked for: the points it goes through.
CURVES = {"37.6", "37.7", "48.2", "48.3"}
#: Numbers for the letters. Only positive ones, so every logarithm has a value.
PLACES = [dict(zip("abKNPTcdhknrtuvxyz", start)) for start in (
    (3, 2, 5, 7, 11, 1.3, 2.2, 3.1, 0.6, 0.4, 3, 0.2, 6, 1.7, 2.9, 1.9, 4.3, 2.6), (1.5, 3, 2, 4, 6, 2.1, 0.7, 1.1, 1.2, 0.9, 5, 0.1, 2, 3.4, 0.8, 0.7, 2.2, 5.1))]


def number(line: str) -> float:
    """The value of a line, or the number behind ``x =``."""
    text = run(line).text.split("=")[-1].strip() if line.startswith("solve") else line
    return float(run(f"decimal({text})").text)


def value_at(math: str, place: dict[str, float]) -> float:
    names = {n for n in letters(math) if n in place}
    put = ", ".join(f"{n} = {place[n]}" for n in sorted(names))
    return float(run(f"decimal(subs({math}, {put}))" if put else f"decimal({math})").text)


def always_same(a: str, b: str) -> bool:
    return all(abs(value_at(a, p) - value_at(b, p)) < 1e-6 * max(1, abs(value_at(a, p))) for p in PLACES)


def rounds_to(line: str, said: str) -> bool:
    return abs(number(line) - float(said)) <= 0.5001 * 10 ** -len(said.partition(".")[2])


def solutions(equation: str, name: str) -> set[str]:
    return set(run(f"solve({equation}, {name})").text.replace(f"{name} = ", "").split(" or "))


def check_about(tex: str, where: str) -> None:
    """``a = b \\approx 1.234``: the exact sides are equal, and the number is rounded right."""
    *exact, about = re.split(r"=|\\approx", tex.split("&&")[0].replace("&", ""))
    exact = [typed(e) for e in exact if not re.fullmatch(r"\s*[a-zA-Z]\s*", e) or e.strip() == "e"]
    said = typed(about).replace(",", "").strip()
    assert exact and re.fullmatch(r"-?\d+(\.\d+)?", said), f"{where}: {tex}"
    for e in exact:
        assert rounds_to(e, said), f"{where}: {e} is {number(e)}, not {said}"


def check_practice(key: str, problem: str, answer: str, where: str) -> bool:
    """Work out one practice problem. False when no rule fits."""
    asked, said = ([typed(f) for f in INLINE.findall(t)] for t in (problem, answer))
    plain = re.match(r"-?\d+(?:\.\d+)?", answer)
    first = plain[0] if plain else said[0] if said else ""
    if key in CURVES:
        rule = first.split("=")[1]
        for f in asked:
            if point := re.fullmatch(r"\((\d+), (\d+)\)", f):
                assert run(f"subs({rule}, x = {point[1]})").text == point[2], f"{where}: {f}"
        assert len(re.findall(r"\(\d+, \d+\)", problem)) == 2, where
        return True
    if key in LINES:
        if plain:
            assert rounds_to(LINES[key], first), f"{where}: it's {number(LINES[key])}"
        else:
            assert run(LINES[key]).text == first, f"{where}: it's {run(LINES[key]).text}"
        return True
    if problem.startswith("Solve "):
        found = run(f"solve({asked[0]})").text
        if answer.startswith("No solution"):
            assert found == "no solution", where
        elif "≈" in first or "decimals" in problem:
            assert rounds_to(re.split("[=<>]", found)[1], re.split("[=<>≈]", first)[1].strip()) and ("<" in found) == ("<" in first) and (">" in found) == (">" in first), f"{where}: {found}"
        else:
            assert check_answer(found, first, "any") == "right", f"{where}: {found}"
        return True
    if "asymptote" in problem:
        assert run(f"asymptotes({asked[0].split('=')[1]})").text == first, where
        return True
    if "domain" in problem:
        assert run(f"domain({asked[0]})").text == re.sub(" +", " ", first), where
        return True
    if "inverse" in problem:
        assert is_same(run(f"inverse({asked[0].split('=')[1]})").text, first), where
        return True
    if "Let " in problem:
        inside = re.search(r"\((.*)\)", asked[1])[1]
        assert is_same(run(f"subs({asked[0].split('=')[1]}, x = {inside})").text, first), where
        return True
    if key == "38.3":
        return always_same(first, "50*2^(t/20)")
    if re.match(r"What is|Write|Take", problem):
        if "decimals" in problem:
            assert rounds_to(asked[0], first), f"{where}: it's {number(asked[0])}"
        else:
            assert always_same(asked[0], first), f"{where}: {asked[0]} isn't {first}"
        for words, form in (("one logarithm", "joined"), ("apart", "split")):
            assert words not in problem or check_answer(first, first, form) == "right", f"{where}: {first} isn't finished"
        return True
    return False


@pytest.mark.parametrize("path", EXPONENTIAL, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    _, text = parse_front_matter(path.read_text(encoding="utf-8"))
    (problems, answers), = ANSWERS.findall(text)
    problems, answers = ITEM.findall(problems), ITEM.findall(answers)
    assert [n for n, _ in problems] == [n for n, _ in answers] and len(problems) >= 7
    for (number_, problem), (_, answer) in zip(problems, answers):
        key = f"{int(path.name[:2])}.{number_}"
        if key not in BY_HAND:
            assert check_practice(key, problem.strip(), answer.strip(), f"{path.stem} {number_}. {problem}"), f"{key} is not checked: {problem} {answer}"


@pytest.mark.parametrize("path", EXPONENTIAL, ids=lambda p: p.stem)
def test_every_formula_is_true(path):
    text = re.sub(r"^```(?!math)\w+.*?^```$", "", path.read_text(encoding="utf-8"), flags=re.S | re.M)
    text = re.sub(r"^## Practice$.*?^:::solution", "", text, flags=re.S | re.M)
    for tex in INLINE.findall(BLOCK.sub("", text)):
        if tex.startswith(r"x \approx") or tex == "b^t = 2":
            continue  # an answer to "Solve", which is worked out above
        if r"\approx" in tex:
            check_about(tex, path.name)
        elif "=" in tex and re.search(r"\d", tex) and not re.search(r"\\(text|ne|dots|[lg]e)|[<>(]x\)|[fNLTuy] =", tex) and "'" not in tex:
            sides = [typed(s) for s in tex.split("=")]
            if len({n for s in sides for n in letters(s)}) == 1 and not all(letters(s) for s in sides) and "log" not in tex:
                continue  # an equation, or a value for a letter
            for a, b in zip(sides, sides[1:]):
                assert always_same(a, b), f"{path.name}: {tex}"


@pytest.mark.parametrize("path", EXPONENTIAL, ids=lambda p: p.stem)
def test_every_worked_line_follows(path):
    for block in BLOCK.findall(path.read_text(encoding="utf-8")):
        lines = rows(block)
        if r"\text{pH}" in block or r"\dots" in block or re.match(r"(f\(x\)|[NLT]) =", block):
            continue  # a definition
        if len(lines) == 1 or lines[1].startswith("&=") or not letters(typed(" ".join(lines).replace(r"\approx", "="))) or r"\log_2 2^x" in block:
            for chain in [" ".join(lines)] if len(lines) == 1 or lines[1].startswith("&=") else lines:
                if r"\approx" in chain:
                    check_about(chain.replace("&", ""), path.name)
                    chain = chain.split(r"\approx")[0]
                sides = [typed(s) for s in chain.split("=")]
                if re.fullmatch(r"\w", sides[0].strip()):
                    del sides[0]
                for a, b in zip(sides, sides[1:]):
                    assert always_same(a, b), f"{path.name}: {chain}"
            continue
        for line in lines:
            if r"\approx" in line:
                check_about(re.split(r"[<>=]", line, maxsplit=1)[1], path.name)
        plain = [typed(line.split(r"\approx")[0]) for line in lines]
        check_steps(plain, f"{path.name}: {block}")


def check_steps(lines: list[str], where: str) -> None:
    """Every line has the solutions of the line above it. A line without logarithms may let in false ones."""
    if any(re.search("[<>]", line) for line in lines):
        assert len({run(f"solve({line})").text for line in lines}) == 1, where
        return
    name = next((n for n in "xtub" if any(n in letters(line) for line in lines)), "x")
    before = None
    for line in lines:
        if name not in letters(line):  # u for e^x
            name = next(n for n in "xtub" if n in letters(line))
            before = None
        if letters(line) - {name}:
            for place in PLACES:
                line = re.sub(rf"(?<![a-z])[{''.join(letters(line) - {name})}](?![a-z])", lambda m: f"({place[m[0]]})", line)
                break
        found = solutions(line, name)
        if before is not None and found != before:
            exact = [sorted(number(v) for v in s) for s in (found, before)]
            false = [v for v in exact[0] if not any(abs(v - w) < 1e-9 for w in exact[1])]
            assert len(exact[0]) - len(false) == len(exact[1]), f"{where}: {before} became {found} in {line}"
            assert not false or all(v < 0 for v in false) and "log" in where or "ln" in where, f"{where}: {false}"
        before = before or found


def test_the_checks_can_fail():
    for problem, answer in [("What is $`\\log_2 64`$?", "$`5`$"), ("Solve $`2^x = 10`$, with three decimals.", "$`x \\approx 3.321`$"),
                            ("Take $`\\ln (x/y)`$ apart, as far as you can.", "$`\\ln x + \\ln y`$"), ("What's the domain of $`\\log (x - 4)`$?", "$`x \\ge 4`$"),
                            ("Solve $`\\log x + \\log (x + 3) = 1`$.", "$`x = 2 \\text{ or } x = -5`$")]:
        with pytest.raises(AssertionError):
            check_practice("0.0", problem, answer, "wrong")
    with pytest.raises(AssertionError):
        check_about(r"\frac{\ln 10}{\ln 2} \approx 3.321", "wrong")
    with pytest.raises(AssertionError):
        check_steps(["2^x = 8", "x = 4"], "wrong")
