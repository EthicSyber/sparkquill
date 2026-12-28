"""The math tools for networks against trying every case, with random networks from a fixed seed."""
import itertools
import random

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError, SparkQuillError
from sparkquill.mathkit import run

from .test_network_lessons import Network, cube, full, net, ring, sides


def text(line: str) -> str:
    return run(line).text


def write(one: Network, size: bool = False) -> str:
    """The network as a set of pairs. A dot without a line stands alone."""
    lines = [f"({a}, {b}, {w})" if size else f"({a}, {b})" for (a, b), w in one.size.items()]
    return f"{{{', '.join(lines + [str(d) for d, k in zip(one.dots, one.degrees()) if not k])}}}"


def some_network(seed: int, dots: int = 5) -> Network:
    rng = random.Random(seed)
    pairs = [*itertools.combinations("abcdefg"[:dots], 2)]
    return Network("abcdefg"[:dots], [(*p, rng.randint(1, 9)) for p in sorted(rng.sample(pairs, rng.randint(2, len(pairs))))])


def said(found: str) -> str:
    """A list of dots such as [a, b, c] as one word."""
    return "".join(d for d in found if d.isalpha())


@pytest.mark.parametrize("seed", range(80))
def test_against_every_case(seed):
    one = some_network(seed)
    plain, sized = write(one), write(one, size=True)
    joined = one.parts() == 1
    assert text(f"degseq({plain})") == str(sorted(one.degrees(), reverse=True))
    assert text(f"walks({plain}, a, b, 3)") == str(one.walks("a", "b", 3))
    assert text(f"components({plain})").count("{") - 1 == one.parts()
    found = text(f"bridges({plain})")
    assert {*net(found).size} == one.bridges() if "(" in found else not one.bridges()
    assert text(f"colors({plain})") == str(one.chi()) and text(f"treecount({plain})") == str(len(one.trees()))
    if "b" in {d for p in one.paths("a", "b") for d in p}:
        steps, way = said(text(f"hops({plain}, a, b)")), said(text(f"route({sized}, a, b)"))
        assert one.is_walk(steps) and len(steps) - 1 == one.far("a", "b") and one.length(way) == one.shortest("a", "b")
    if joined:
        tree = net(text(f"spantree({sized})"))
        assert one.parts([*tree.size]) == 1 and len(tree.size) == 4 and sum(one.size[p] for p in tree.size) == one.cheapest()
        if one.strokes():
            row = said(text(f"onestroke({plain})"))
            assert one.is_walk(row) and len({frozenset(p) for p in itertools.pairwise(row)}) == len(one.size) == len(row) - 1
        if one.rounds():
            row = said(text(f"roundtrip({sized})"))
            assert len({*row}) == 5 and one.length(row) == min(map(one.length, one.rounds()))
    if one.chi() < 3:
        teams = [said(t) for t in text(f"twoteams({plain})").split("}, {")]
        assert sorted("".join(teams)) == [*"abcde"] and not any(p in one.both for t in teams for p in itertools.permutations(t, 2))
        pairs = net(text(f"matching({plain})"))
        assert len(pairs.size) == one.most_pairs() and all(p in one.both for p in pairs.size) and set(pairs.degrees()) == {1}


@pytest.mark.parametrize("seed", range(60))
def test_the_largest_flow_is_the_smallest_cut(seed):
    rng = random.Random(seed)
    lines = [(a, b, rng.randint(1, 9)) for a, b in itertools.permutations("sabct", 2) if a != "t" and b != "s" and rng.random() < 0.6]
    pipes = Network("sabct", lines, one_way=True)
    if {"s", "t"} <= {d for line in lines for d in line[:2]}:
        listed = ", ".join(f"({a}, {b}, {w})" for a, b, w in lines)
        assert text(f"maxflow({{{listed}}}, s, t)") == str(pipes.smallest_cut("s", "t"))


@pytest.mark.parametrize("seed", range(40))
def test_the_same_network_with_other_names(seed):
    rng = random.Random(seed)
    one = some_network(seed)
    names = dict(zip("abcde", rng.sample("vwxyz", 5)))
    other = Network("vwxyz", [(names[a], names[b]) for a, b in one.size])
    found = net(text(f"samenet({write(one)}, {write(other)})"))
    assert {a: b for a, b in found.size} in one.same_as(other)
    less = Network("abcde", [*one.size][1:])
    assert not text(f"samenet({write(one)}, {write(less)})").startswith("{(")


def test_what_can_be_drawn_without_crossings():
    def named(one: Network) -> str:
        return write(Network([100 + d for d in one.dots], [(100 + a, 100 + b) for a, b in one.size]))
    for one, flat in ((full(4), True), (full(5), False), (sides(2, 5), True), (sides(3, 3), False), (cube(3), True), (ring(9), True), (full(6), False)):
        assert text(f"planar({named(one)})") == str(flat).lower()
    for out in full(5).size:
        assert text(f"planar({named(Network(range(5), [p for p in full(5).size if p != out]))})") == "true"
    # K5 with an extra dot on every line, so no count of lines gives it away.
    halves = [half for a, b in full(5).size for half in ((a, 10 * a + b + 10), (10 * a + b + 10, b))]
    assert text(f"planar({named(Network({d for h in halves for d in h}, halves))})") == "false"


def test_what_does_not_work_is_explained():
    apart = "{(a, b), (c, d)}"
    for line in (f"hops({apart}, a, c)", f"route({apart}, a, d)", "onestroke({(a, b), (a, c), (a, d)})", "roundtrip({(a, b), (b, c)})", "twoteams({(a, b), (b, c), (c, a)})"):
        assert run(line).steps and not text(line).startswith("["), line


@pytest.mark.parametrize("line,error,said", [
    ("degseq({(a, a)})", MathDomainError, "two different dots"),
    ("degseq([1, 2])", MathSyntaxError, "a set of lines"),
    ("hops({(a, b)}, x)", MathDomainError, "x isn't a dot"),
    ("route({(a, b, -1)}, a, b)", MathDomainError, "negative"),
    ("matching({(a, b), (b, c), (c, a)})", MathDomainError, "a → b → c → a"),
    ("spantree({(a, b), (c, d)})", MathDomainError, "isn't connected"),
    ("walks({(a, b)}, a, b, -1)", MathDomainError, "from 0 up"),
    ("maxflow({(s, t, 3)}, s, s)", MathDomainError, "different"),
    (f"roundtrip({{{', '.join(f'({i}, {i + 1})' for i in range(12))}}})", MathLimitError, "at most 10 dots"),
])
def test_errors_belong_to_the_family(line, error, said):
    with pytest.raises(error, match=said) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError)


def test_a_line_that_comes_twice_counts_once():
    assert text("degseq({(a, b), (b, a)})") == "[1, 1]"
