"""The lessons about logic and proofs are right: every truth table, rule and answer is worked out again.

Statements are read by ``texlogic`` and formulas by ``texmath``. Both do without the math tools of SparkQuill, so a mistake in a tool
can't hide a mistake in a lesson.
"""
import itertools
import math
import re
from urllib.parse import unquote

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run
from sparkquill.mathkit.graph import parse_graph

from .test_math_lessons import ANSWERS, DISCRETE_MATH, INLINE, ITEM
from .test_span_lessons import before_practice, formulas
from .texlogic import column, holds, is_logic, names, rows, same
from .texmath import is_near, value

UNIT = range(16)
LESSONS = {int(p.name[:2]): p for p in DISCRETE_MATH if int(p.name[:2]) in UNIT}


def is_prime(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))


# --- truth tables ---------------------------------------------------------------

def tables(path) -> list[list[list[str]]]:
    found, now = [], []
    for line in [*path.read_text(encoding="utf-8").splitlines(), ""]:
        if line.startswith("|"):
            now.append([c.strip() for c in line.strip("|").split(" | ")] if "---" not in line else [])
        elif now:
            found.append([r for r in now if r])
            now = []
    return found


def truth_tables(path) -> list[tuple[list[str], list[list[str]]]]:
    """The tables with a statement above each column, and T or F below it."""
    out = []
    for head, *body in tables(path):
        above = [INLINE.findall(c) for c in head]
        if all(len(a) == 1 and is_logic(a[0]) for a in above) and body and {c for r in body for c in r} <= {"T", "F"}:
            out.append(([a[0] for a in above], body))
    return out


@pytest.mark.parametrize("lesson,many", {0: 1, 1: 4, 2: 3, 3: 1, 4: 2, 5: 1, 8: 1}.items())
def test_every_truth_table_is_complete_and_right(lesson, many):
    found = truth_tables(LESSONS[lesson])
    assert len(found) == many
    for head, body in found:
        letters = [h for h in head if len(h) == 1]
        assert len(body) == 2 ** len(letters)
        for row, cells in zip(rows(letters), body):
            assert cells == ["T" if holds(h, row) else "F" for h in head], (head, row)


def test_the_table_of_the_half_adder():
    body = next(t for t in tables(LESSONS[5]) if t[0][2:] == ["Sum", "Carry", "Digit"])[1:]
    for a, b, total, carry, digit in body:
        x, y = a == "1", b == "1"
        assert int(total, 2) == x + y == 2 * int(carry) + int(digit)
        assert holds(r"a \land b", {"a": x, "b": y}) == (carry == "1") and holds(r"a \oplus b", {"a": x, "b": y}) == (digit == "1")
    assert len(body) == 4


# --- statements that mean the same ----------------------------------------------

def test_statements_with_the_same_meaning():
    """Every chain with an equivalence sign, apart from the ones with "for all" and "there is", which are checked below."""
    count = 0
    for path in LESSONS.values():
        text = re.sub(r"^```(?!math)\w+.*?^```$", "", path.read_text(encoding="utf-8"), flags=re.S | re.M)
        for tex in formulas(text):
            if r"\equiv" in tex and "forall" not in tex and "exists" not in tex and tex != r"\equiv":
                parts = [t.strip() for t in tex.split(r"\equiv")]
                assert all(same(a, b) for a, b in itertools.pairwise(parts)), tex
                count += 1
    assert count >= 18


def test_the_rules_for_all_and_there_is():
    """On a small world, for every way to choose who has a property."""
    for size in range(1, 4):
        for has in itertools.product((True, False), repeat=size):
            for flies in itertools.product((True, False), repeat=size):
                assert (not all(has)) == any(not p for p in has) and (not any(has)) == all(not p for p in has)
                assert (not all(f or not b for b, f in zip(has, flies))) == any(b and not f for b, f in zip(has, flies))


def test_valid_steps_and_mistakes():
    good, bad = (t[1:] for t in tables(LESSONS[8]) if t[0][0] in ("Name", "Mistake"))

    def works(known: str, end: str) -> bool:
        premises, end = INLINE.findall(known), INLINE.findall(end)[0]
        return all(holds(end, row) for row in rows("pqr") if all(holds(p, row) for p in premises))
    assert len(good) == 4 and all(works(known, end) for _, known, end in good)
    assert len(bad) == 2 and not any(works(known, end) for _, known, end in bad)


# --- the island -----------------------------------------------------------------

def island(*says: str) -> list[dict]:
    """The cases that fit. Each entry is what the first, second … person says."""
    letters = "abcd"[:max(2, len(says))]
    return [row for row in rows(letters) if all(holds(s, row) == row[x] for s, x in zip(says, letters))]


def test_the_puzzles_have_these_answers():
    assert island(r"\neg a \lor \neg b") == [{"a": True, "b": False}]
    assert island(r"\neg b", r"a \leftrightarrow b") == [{"a": True, "b": False}]
    assert len(island("a")) == 4 and island(r"\neg a") == []
    assert island("b", r"\neg a") == []
    assert island(r"\neg a \land \neg b") == [{"a": False, "b": True}]
    assert island(r"\neg a \lor b") == [{"a": True, "b": True}]
    assert {row["b"] for row in island(r"a \oplus b")} == {False}
    assert not any(column(r"p \land (p \to q) \land \neg q")) and sum(column(r"p \leftrightarrow q")) == 2


# --- formulas -------------------------------------------------------------------

#: An equation has to be true for these letters. Where a letter is a counter, any number will do.
WORLDS = {
    9: [{"m": 4, "n": -7, "a": 9, "b": -13}, {"a": 5, "m": 3, "n": 8, "b": 15, "c": 40}, {"a": 2, "b": 8}],
    10: [{"k": 6, "n": 13}, {"k": 5, "n": 10}],
    12: [{"k": 4, "n": 8}, {"k": 4, "n": 9}, {"k": 4, "n": 7}],
    13: [{"n": 9}],
    14: [{"n": 8}, {"n": 15, "a": 3, "b": 5}],
}


def test_every_equation_is_true():
    count = 0
    for lesson, path in LESSONS.items():
        for tex in formulas(before_practice(path).replace("`$ $`=", " =")):  # a long line in two pieces
            if "=" not in tex or re.search(r"\\(text|mathbb|forall|exists|ldots|sqrt|equiv|begin|to|land|ne)(?![a-z])", tex) or "|" in tex or re.fullmatch(r"[a-z](_\d)? = .*|.*[<>].*", tex):
                continue
            sides, worlds = re.split(r"=|&=", tex.replace("&", "")), WORLDS.get(lesson, [])
            if not re.search(r"[a-z]", re.sub(r"\\[a-z]+", "", tex)):
                worlds = [{}]
            if not worlds or tex in OTHERS:
                assert tex in OTHERS, (lesson, tex)
                continue
            found = []
            for world in worlds:
                try:
                    found.append(all(is_near(value(a, world), value(b, world)) for a, b in itertools.pairwise(sides)))
                except KeyError:
                    continue
            assert any(found), (lesson, tex)
            count += 1
    assert count >= 30


#: Equations that a letter has to solve, claims that are false on purpose, and assumptions.
OTHERS = {"x^2 = 2", "n^2 = 2n + 15", "1 = -1", "n^2 = 2k", "2b^2 = a^2", "2b^2 = 4c^2", "b^2 = 2c^2", "a = 2c", "x + y = 10", "xy = 0", "n + 1 = n", "n + 2 = n + 1", "x + y = 0"}


def test_the_numbers_in_the_text():
    values = [n * n + n + 41 for n in range(45)]
    assert all(map(is_prime, values[:40])) and values[40] == 41 ** 2 and values[41] == 41 * 43 and values[44] == 2021 == 43 * 47
    assert all(not a * a == 2 * b * b for b in range(1, 200) for a in range(1, 300))
    for column_of in zip(*next(t for t in tables(LESSONS[11]) if t[0][0] == "Fraction")):
        if m := re.search(r"\\frac\{(\d+)\}\{(\d+)\}", column_of[0]):
            assert int(m[1]) ** 2 - 2 * int(m[2]) ** 2 == int(column_of[1].strip("$`"))
    assert 2 * 3 * 5 * 7 * 11 * 13 + 1 == 59 * 509 and is_prime(59) and is_prime(509)
    for a, square, rest in next(t for t in tables(LESSONS[12]) if t[0][2].startswith("Rest"))[1:]:
        for k in range(9):
            sides = [value(s, {"k": k}) for s in square.strip("$`").split("=")]
            assert value(a.strip("$`"), {"k": k}) ** 2 == sides[0] == sides[1] and sides[0] % 3 == int(rest)
    assert 1_000_001 % 3 == 2 and 100 * 101 // 2 == 5050 and [2 ** n > n * n for n in range(2, 7)] == [False, False, False, True, True]
    assert all((n ** 3 - n) % 3 == 0 for n in range(200)) and all((n + 1) ** 3 - (n + 1) == n ** 3 - n + 3 * (n * n + n) for n in range(50))
    assert all(any((x + y == 11) for x, y in itertools.combinations(chosen, 2)) for chosen in itertools.combinations(range(1, 11), 6))
    assert not all(any((x + y == 11) for x, y in itertools.combinations(chosen, 2)) for chosen in itertools.combinations(range(1, 11), 5))


def payable(*stamps: int) -> set[int]:
    return {a * stamps[0] + b * stamps[1] for a in range(60) for b in range(60)}


def subtracting(a: int, b: int) -> list[tuple[int, int]]:
    steps = [(a, b)]
    while a != b:
        a, b = (a - b, b) if a > b else (a, b - a)
        steps.append((a, b))
    return steps


def test_stamps_boards_and_animals():
    assert set(range(8, 100)) <= payable(3, 5) and 7 not in payable(3, 5) and set(range(12, 100)) <= payable(4, 5) and 11 not in payable(4, 5)
    black = [(x, y) for x in range(8) for y in range(8) if (x + y) % 2 == 0]
    assert {(0, 0), (7, 7)} <= set(black) and len(set(black) - {(0, 0), (7, 7)}) == 30 and (7, 0) not in black
    shown = [tuple(map(int, p)) for p in re.findall(r"\((\d+), (\d+)\)", re.search(r"```math\n(\(48.*?)\n```", LESSONS[15].read_text(encoding="utf-8"))[1])]
    assert shown == subtracting(48, 18)
    seen, todo = set(), [(13, 15, 17)]  # the chameleons: every place that can be reached
    while todo:
        now = todo.pop()
        if now in seen:
            continue
        seen.add(now)
        todo += [tuple(v + (2 if i == k else -1) for i, v in enumerate(now)) for k in range(3) if all(v > 0 for i, v in enumerate(now) if i != k)]
    assert len(seen) > 100 and not any(sorted(s)[:2] == [0, 0] for s in seen)
    assert not any(turned(7, 2)[7:]) and not any(turned(9, 4)[9:])


def turned(cups: int, hand: int) -> list[bool]:
    """Which numbers of upright cups can be reached if you turn over ``hand`` of them in each move."""
    up, todo = {0}, [0]
    while todo:
        now = todo.pop()
        new = {now + hand - 2 * k for k in range(hand + 1) if k <= now and hand - k <= cups - now} - up
        up |= new
        todo += new
    return [k in up for k in range(cups + 1)]


# --- the practice problems ------------------------------------------------------

CASE = {"p": True, "q": False, "r": True}
#: For each lesson: what the answer has to start with. A statement is compared by its truth table, and a formula by its values.
PRACTICE = {
    0: ["A statement, and it's false", "No statement", "No statement", "A statement, and it's true", "x < 10", r"x \ne 4", "The door isn't open", "At least one", "False" if holds(r"\neg(\neg p)", {"p": False}) is False else "True"],
    1: [*(holds(t, CASE) for t in (r"p \land q", r"q \lor r", r"\neg q \land r", r"\neg(p \lor q)", r"p \land q \lor r")), 2 ** 5, sum(column(r"p \land q \land r")), sum(column(r"p \lor q \lor r")),
        "Yes" if all(column(r"(p \lor q) \lor \neg p")) else "No"],
    2: [False, True, all(x > 1 for x in range(-9, 99) if x > 3), all(x > 3 for x in range(-9, 99) if x > 1), "If you can divide", "Yes" if all(n % 10 == 0 for n in range(99) if n % 5 == 0) else "No", "If you can't divide",
        "Yes" if all(n % 10 for n in range(99) if n % 5) else "No", "You fail, and I don't"],
    3: [r"\neg(p \lor \neg q)", r"\neg(\neg p \land \neg q)", r"\neg(p \to \neg q)", r"x \le 0", r"x \ge 1", "The light is green, and", r"p \land (p \lor r)", r"(p \land q) \lor (p \land \neg q)", r"\neg p \to q"],
    4: [0, "A knave", "A knight", "A knight", "A knight", "A knave", "No", 2, 4 ** 3],
    5: [0, 1, 1, sum(column(r"a \leftrightarrow b")), r"a \leftrightarrow b", r"(a \land b) \lor (\neg a \land b)", r"(a \land b \land c) \lor (a \land \neg b \land c)", "Both are 1", int(f"{0b1011 + 0b0110:b}")],
    6: [False, True, False, True, 6, "a = 1", 2, "No", "Yes"],
    7: ["There is a swan", "For each number", r"\exists x: x^2 \le 3", r"\forall x: x \ge 0", r"\exists x \, \forall y: y \ge x", True, False, True, "Yes"],
    8: ["Valid", "Not valid", "Valid", "Not valid", "Valid", "I'm happy", "The key isn't", f"The code is {next(c for c in (17, 71) if c % 17 == 0)}", "At least one of them is false"],
    9: ["Even", "Odd", "Odd", lambda k: ((2 * k + 1) ** 2 - 1) / 2, "kn", lambda n: (3 * n + 3) / 3, "The sum of three", "n = 5k + 2", "Both numbers are the same"],
    10: ["If $`n`$ is even", r"If $`x \ne 0`$ and", r"If $`x \le 2`$", 7 + 1, 3 + 1, 3 * 2 + 1, 11, "From the back", "Two"],
    11: ["There is a largest", r"$`\sqrt{3}`$ is a fraction", "There is a real number", r"$`n + 1`$ is", r"$`\frac{x}{2}`$ is", r"Then $`\sqrt{2}`$", 31, "Yes" if is_prime(31) else "No", "Yes" if is_prime(106) else "No"],
    12: ["Ten cases", r"x \ge 3", "4k", 0, 0, False, True, False, False],
    13: [sum(range(1, 20, 2)), sum(range(61)), 1, "2^{n + 1}", lambda n: sum(2 ** k for k in range(n + 2)), "2 \\cdot", "Only the statement", r"n \ge 5", "Yes" if all(sum(range(2, 2 * n + 1, 2)) == n * (n + 1) for n in range(50)) else "No"],
    14: [next(n for n in range(1, 99) if all(3 ** m > 10 * m for m in range(n, 60))), (64 - 1) // 3, max(set(range(99)) - payable(3, 5)), 23, 4, 4, 28, "n = 1", 4 * 6 - 1],
    15: ["Yes", "No", "No", sum(range(11)), "Odd" if sum(range(11)) % 2 else "Even", subtracting(20, 8)[-1], subtracting(9, 7)[-1], "Yes" if (100 - 5) % 6 == 0 else "No", "No"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    _, body = parse_front_matter(LESSONS[lesson].read_text(encoding="utf-8"))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(re.sub(r"```graph.*?```", "", body, flags=re.S)).groups())
    assert [*problems] == [*answers] == [str(k + 1) for k in range(len(PRACTICE[lesson]))]
    for right, answer in zip(PRACTICE[lesson], answers.values()):
        first = (INLINE.findall(answer) or [""])[0]
        if isinstance(right, bool):
            assert re.match(r"True\b" if right else r"False\b", answer), answer
        elif isinstance(right, str) and is_logic(right) and "\\" in right and right != "kn":
            assert answer.startswith("$`") and same(first, right) and not re.search(r"\\to|\\neg\(", first), answer
        elif isinstance(right, str):
            assert answer.startswith((right, f"$`{right}")), (right, answer)
        elif callable(right):
            letter = "k" if "k" in first else "n"
            assert answer.startswith("$`") and all(is_near(value(first, {letter: x}), right(x)) for x in range(1, 7)), answer
        else:
            assert answer.startswith("$`") and value(first.split("=")[-1]) == right, (right, answer)


def test_the_rest_of_the_answers():
    assert {n * n % 4 for n in range(40)} == {0, 1} and {n * n % 5 for n in range(40)} == {0, 1, 4} and all(n * (n + 1) * (n + 2) % 3 == 0 for n in range(99))
    assert abs(1 - 2) != abs(1) - abs(2) and not 2 ** 2 > 2 ** 2 and not 2 ** 3 > 3 ** 2 and not 2 ** 4 > 4 ** 2
    a = [2]
    while len(a) < 4:
        a.append(3 * a[-1] - 2)
    assert a == [2, 4, 10, 28]
    assert len(names(r"p \land q \lor r")) == 3


def test_every_line_for_the_math_tools_works():
    """The link opens the line that is shown, and the tool finds what the lesson says."""
    found = {}
    for lesson, path in LESSONS.items():
        for shown, link in re.findall(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)", path.read_text(encoding="utf-8")):
            assert unquote(link) == shown
            found.setdefault(lesson, []).append(run(shown).text)
    assert found == {
        0: ["x <= 3"],
        1: ["not p and (p or q)", "p and q or r"],
        2: ["true"],
        3: ["not p or q and not r", "p and q"],
        4: ["a and not b", "c and not d"],
        5: ["a and b or not a and not b", "a and b or a and c or b and c"],
        6: ["false", "true"],
        7: ["true", "false"],
        8: ["true", "false"],
        9: ["true"],
        10: ["true"],
        11: ["59*509", "true"],
        12: ["true", "2"],
        13: ["true", "false"],
        14: ["true", "true"],
        15: ["6"],
    }


def test_the_graphs_can_be_drawn():
    blocks = {n: re.findall(r"^```graph\n(.*?)^```", p.read_text(encoding="utf-8"), flags=re.S | re.M) for n, p in LESSONS.items()}
    assert [n for n, b in blocks.items() for _ in b] == [n for n in UNIT if n not in (1, 4, 8)]
    for b in itertools.chain(*blocks.values()):
        parse_graph(b)


def test_the_checks_can_fail():
    assert not same(r"\neg(p \land q)", r"\neg p \land \neg q") and not same(r"p \to q", r"q \to p") and same(r"p \lor q \land r", r"p \lor (q \land r)")
    with pytest.raises(AssertionError):
        holds(r"p \land q)", {"p": True, "q": True})
