"""Generated questions: right by Python's own ipaddress module, valid, repeatable and varied."""
import io
import ipaddress
import json
import re

import pytest

from sparkquill import LIMITS, QuizStateError, load_deck
from sparkquill.cli import run
from sparkquill.errors import InvalidArgumentError
from sparkquill.generate import KINDS, TOPICS, build_question, generate_deck, generate_questions
from sparkquill.matching import is_match

SEEDS = [(n * 2654435761) % 2 ** 32 for n in range(150)]
IP = r"\d+\.\d+\.\d+\.\d+"


def right(q):
    return next(c["text"] for c in q["choices"] if c["id"] == q["answer"])


def interface(text):
    """The first address/prefix, or address and mask, in the text."""
    m = re.search(rf"({IP})(?:/(\d+)| ({IP}))", text)
    return ipaddress.ip_interface(f"{m[1]}/{m[2] or m[3]}")


def by_wildcard(text):
    m = re.search(rf"permit ({IP}) ({IP})", text)
    return ipaddress.ip_network(f"{m[1]}/{m[2]}")  # ipaddress reads a wildcard as a host mask


def number(text):
    return int(re.search(r"\d+", text)[0])


def prefix(n):
    return ipaddress.ip_network(f"0.0.0.0/{n}")


def longest(q):
    host = ipaddress.ip_address(re.search(IP, q["prompt"])[0])
    routes = [(ipaddress.ip_network(net), hop) for net, hop in re.findall(rf"({IP}/\d+) \[1/0\] via ({IP})", q["code"])]
    return max((r for r in routes if host in r[0]), key=lambda r: r[0].prefixlen)[1]


def fit(q):
    need = number(q["prompt"])
    return next(f"/{p}" for p in range(30, 0, -1) if prefix(p).num_addresses - 2 >= need)


def next_net(q):
    net = interface(q["prompt"].split("right after ")[1]).network
    return str(net.broadcast_address + 1)


def subnets(q):
    new, big = int(re.search(r"/(\d+) subnets", q["prompt"])[1]), interface(q["prompt"].split(" in ")[1]).network
    return str(len(list(big.subnets(new_prefix=new))))


def eigrp(q):
    rows = [(int(b), int(d)) for b, d in re.findall(r"BW (\d+) Kbit/sec, DLY (\d+) usec", q["code"])]
    return str(256 * (10 ** 7 // min(b for b, _ in rows) + sum(d for _, d in rows) // 10))


KBPS = {"10 Mbps": 10_000, "100 Mbps": 100_000, "1 Gbps": 1_000_000, "10 Gbps": 10_000_000, "T1 (1.544 Mbps)": 1_544}
AD = {"connected interface": 0, "static route": 1, "external bgp": 20, "internal eigrp": 90, "ospf": 110, "is-is": 115,
      "rip": 120, "external eigrp": 170, "internal bgp": 200}


def distance(text):
    return next(ad for name, ad in AD.items() if name in text.lower())


#: The right answer worked out a second way, from the text of the question alone.
SOLVE = {
    "mask": lambda q: str(prefix(number(q["prompt"])).netmask),
    "prefix": lambda q: f"/{ipaddress.ip_network('0.0.0.0/' + re.search(IP, q['prompt'])[0]).prefixlen}",
    "hosts": lambda q: str(prefix(number(q["prompt"])).num_addresses - 2),
    "network": lambda q: str(interface(q["prompt"]).network.network_address),
    "broadcast": lambda q: str(interface(q["prompt"]).network.broadcast_address),
    "first-host": lambda q: str(interface(q["prompt"]).network[1]),
    "last-host": lambda q: str(interface(q["prompt"]).network[-2]),
    "next-subnet": next_net,
    "fit-hosts": fit,
    "subnets-in": subnets,
    "summary": lambda q: str(next(ipaddress.collapse_addresses(map(ipaddress.ip_network, q["code"].split())))),
    "wildcard-prefix": lambda q: str(prefix(number(q["prompt"])).hostmask),
    "wildcard-mask": lambda q: str(ipaddress.ip_network("0.0.0.0/" + re.search(IP, q["prompt"])[0]).hostmask),
    "mask-wildcard": lambda q: str(ipaddress.ip_network("0.0.0.0/" + re.search(IP, q["prompt"])[0]).netmask),
    "acl-entry": lambda q: interface(q["prompt"]).network.with_hostmask.replace("/", " "),
    "acl-last": lambda q: str(by_wildcard(q["code"]).broadcast_address),
    "ospf-network": lambda q: "network {} area {}".format(interface(q["prompt"]).network.with_hostmask.replace("/", " "),
                                                          re.search(r"area (\d+)", q["prompt"])[1]),
    "power": lambda q: str(2 ** int(re.findall(r"\d+", q["prompt"])[1])),
    "bin-dec": lambda q: str(int(re.search(r"[01]{8}", q["prompt"])[0], 2)),
    "dec-bin": lambda q: f"{number(q['prompt']):08b}",
    "hex-bin": lambda q: f"{int(q['prompt'].split()[2], 16):08b}",
    "bin-hex": lambda q: f"{int(q['prompt'].split()[2], 2):02X}",
    "hex-dec": lambda q: str(int(q["prompt"].split()[2], 16)),
    "dec-hex": lambda q: f"{number(q['prompt']):02X}",
    "hex3-dec": lambda q: str(int(q["prompt"].split()[2], 16)),
    "distance": lambda q: str(distance(q["prompt"])),
    "best-source": lambda q: min(q["code"].split("\n"), key=distance).split(", metric")[0],
    "ospf-cost": lambda q: str(max(1, number(q["prompt"]) * 1000 // KBPS[re.search(r"cost of a (.*) interface", q["prompt"])[1]])),
    "ospf-path": lambda q: str(sum(10 ** 7 // KBPS[line.split(": ")[1]] for line in q["code"].split("\n"))),
    "floating-static": lambda q: str(distance(q["prompt"].split("while")[1]) + 1),
    "longest-match": longest,
    "eigrp-metric": eigrp,
}
SOLVE["network-wide"], SOLVE["broadcast-wide"] = SOLVE["network"], SOLVE["broadcast"]


#: Math kinds have their own second opinion, the solver: tests/test_mathkit.py.
MATH = {k for k, v in KINDS.items() if v.topic in {t.id for t in TOPICS if t.tag == "math"}}


@pytest.mark.parametrize("kind", [k for k in KINDS if k not in MATH])
def test_every_answer_is_right(kind):
    for seed in SEEDS:
        q = build_question(f"{kind}-c-{seed:08x}")
        assert len(q["choices"]) == 4
        if kind in SOLVE:
            assert right(q) == SOLVE[kind](q), q
        if KINDS[kind].typed:
            typed = build_question(f"{kind}-t-{seed:08x}")
            assert (typed["prompt"], typed["explanation"]) == (q["prompt"], q["explanation"])
            for text in (c["text"] for c in q["choices"]):
                assert is_match(text, typed["accept"], typed.get("match", "command")) == (text == right(q)), typed


def test_only_one_choice_is_in_the_subnet():
    for seed in SEEDS:
        q = build_question(f"same-subnet-c-{seed:08x}")
        host = interface(q["prompt"])
        inside = [c["text"] for c in q["choices"] if ipaddress.ip_address(c["text"]) in host.network]
        assert inside == [right(q)] and right(q) != str(host.ip)
        assert right(q) not in (str(host.network.network_address), str(host.network.broadcast_address))
        q = build_question(f"wildcard-match-c-{seed:08x}")
        assert [c["text"] for c in q["choices"] if ipaddress.ip_address(c["text"]) in by_wildcard(q["code"])] == [right(q)]


def test_every_kind_has_a_second_opinion():
    unchecked = {"same-subnet", "wildcard-match", "distance-source", "route-code"}
    assert set(SOLVE) | unchecked | MATH == set(KINDS)
    for seed in SEEDS:
        q = build_question(f"distance-source-c-{seed:08x}")
        assert distance(right(q)) == number(q["prompt"])


def test_runs_repeat_with_a_seed_and_differ_without():
    a = generate_questions("subnetting", 30, seed=5)
    assert a == generate_questions("subnetting", 30, seed=5)
    assert a != generate_questions("subnetting", 30)
    assert len({q["prompt"] + q.get("code", "") for q in a}) == 30
    assert len({q["category"] for q in a}) == 5
    assert all(build_question(q["id"]) == q for q in a)


def test_settings_narrow_the_run():
    qs = generate_questions("routing", 12, difficulty="intermediate", style="typed", seed=1)
    assert {q["type"] for q in qs} == {"command"} and {q["difficulty"] for q in qs} == {"intermediate"}
    assert {q["category"] for q in generate_questions("wildcard", 9, category="Access lists", seed=1)} == {"Access lists"}
    # Few different questions exist here, and the run still gets its length.
    qs = generate_questions("routing", 60, difficulty="entry", category="Administrative distance", seed=1)
    assert len({q["id"] for q in qs}) == 60


def test_the_largest_run_is_a_valid_deck(tmp_path):
    for t in TOPICS:
        assert len(generate_deck(t.id, LIMITS["maxQuestions"], seed=3)) == LIMITS["maxQuestions"]


@pytest.mark.parametrize("args, options", [(("nope",), {}), (("subnetting", 0), {}), (("subnetting", True), {}),
                                           (("subnetting",), {"style": "sung"}), (("subnetting",), {"difficulty": "easy"})])
def test_bad_settings_are_refused(args, options):
    with pytest.raises(InvalidArgumentError):
        generate_questions(*args, **options)


@pytest.mark.parametrize("bad", ["", "network", "network-t", "network-x-00000000", "nope-c-00000000", "same-subnet-t-00000000",
                                 "network-t-0000000G", None])
def test_unknown_ids_are_refused(bad):
    with pytest.raises(InvalidArgumentError):
        build_question(bad)


def test_empty_selection():
    with pytest.raises(QuizStateError):
        generate_questions("subnetting", 5, difficulty="expert", category="Host ranges")


def test_command_line(tmp_path, capsys, monkeypatch):
    assert run(["generate"]) == 0
    assert "subnetting" in capsys.readouterr().out
    out = tmp_path / "generated.json"
    assert run(["generate", "numbers", "--count", "5", "--seed", "9", "-o", str(out)]) == 0
    assert [q.to_dict() for q in load_deck(out)] == generate_questions("numbers", 5, seed=9)
    assert json.loads(out.read_text(encoding="utf-8"))["id"] == "generated-numbers"
    assert run(["generate", "numbers", "-o", str(out)]) == 1  # never overwrites without --force
    replies = "\n".join(q["accept"][0] for q in generate_questions("numbers", 3, seed=9, style="typed"))
    monkeypatch.setattr("sys.stdin", io.StringIO(replies + "\n"))
    assert run(["generate", "numbers", "--count", "3", "--seed", "9", "--answers", "typed"]) == 0
    assert "100%" in capsys.readouterr().out
    assert run(["generate", "nope"]) == 1
