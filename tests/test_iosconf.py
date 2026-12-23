"""The running configuration of Cisco labs. The mirror is tested with the same cases in tests/js/lab.test.mjs."""
import json

import pytest

from sparkquill.iosconf import GRAMMAR, IosConfig, filtered, section_heads, understand
from sparkquill.labs import LabSession, load_lab, validate_lab
from tests.conftest import ROOT

CISCO = sorted(p for p in (ROOT / "labs").glob("*.json") if json.loads(p.read_text(encoding="utf-8"))["shell"] == "ios")


def lab(**more):
    return validate_lab({
        "schema": "sparkquill.lab/1", "id": "t", "title": "T", "platform": "cisco", "shell": "ios", "host": "R1", "cwd": "#", "briefing": "B",
        "config": "hostname R1\ninterface GigabitEthernet0/0\n no ip address\n shutdown\ninterface GigabitEthernet0/1\n no ip address\nline vty 0 4\n login",
        "objectives": [{"id": "a", "task": "Address it.", "accept": ["ip address 192.0.2.1 255.255.255.0"], "match": "abbrev",
                        "in": "(config-if)#", "section": "interface GigabitEthernet0/0", "explanation": "x"}], **more})


def play(lines, **more):
    session = LabSession.create(lab(**more))
    return session, [session.run(line) for line in lines]


def test_show_running_config_prints_what_was_typed():
    session, _ = play(["conf t", "int g0/0", "ip add 192.0.2.1 255.255.255.0", "no shut", "hostname Edge", "end"])
    assert session.prompt == "Edge#"
    assert session.run("sh run int g0/0").output.endswith("!\ninterface GigabitEthernet0/0\n ip address 192.0.2.1 255.255.255.0\nend")
    assert "hostname Edge\n" in session.run("show running-config").output


def test_an_objective_with_a_section_counts_only_there():
    session, replies = play(["conf t", "int g0/1", "ip add 192.0.2.1 255.255.255.0", "int g0/0", "ip address 192.0.2.1 255.255.255.0"])
    assert [r.completed for r in replies] == [[], [], [], [], ["a"]]


def test_no_removes_and_a_second_value_replaces():
    config = IosConfig("interface GigabitEthernet0/0\n description Old")
    heads = config.apply("int g0/0", [])[1]
    config.apply("description New", heads)
    assert " description New" in config.text() and "Old" not in config.text()
    config.apply("no description", heads)
    assert "description" not in config.text()
    assert config.apply("bogus", heads) is None
    assert config.apply("int g0/7", []) is None  # the router has no such port
    assert config.apply("int lo0", [])[1] == ["interface Loopback0"]


def test_a_refused_command_changes_nothing():
    refuse = [{"accept": ["ip address 10.0.0.1 255.0.0.0"], "match": "abbrev", "in": "(config-if)#", "output": "% 10.0.0.0 overlaps with GigabitEthernet0/1"}]
    session, replies = play(["conf t", "int g0/0", "ip address 10.0.0.1 255.0.0.0", "do sh run | i 10.0"], commands=refuse)
    assert replies[2].output.startswith("%") and replies[3].output == ""


def test_the_configuration_survives_a_pause():
    session, _ = play(["conf t", "int g0/0", "desc Uplink", "do wr"])
    again = LabSession.restore(session.lab, json.loads(json.dumps(session.to_dict())))
    again.run("mtu bogus")
    assert again.run("ip add 192.0.2.1 255.255.255.0").completed == ["a"]  # still on G0/0
    assert " description Uplink" in again.run("do show startup-config").output


def test_pipes_filter_the_configuration():
    text = "hostname R1\nrouter ospf 1\n network 10.0.0.0 0.0.0.255 area 0\nline vty 0 4\n login"
    assert filtered(text, "section router") == "router ospf 1\n network 10.0.0.0 0.0.0.255 area 0"
    assert filtered(text, "i ^line|login") == "line vty 0 4\n login"
    assert filtered(text, "begin line") == "line vty 0 4\n login"
    assert filtered(text, "nonsense x") is None


def test_every_command_of_the_grammar_belongs_to_a_section_that_exists():
    for kind, rows in GRAMMAR.items():
        for row in rows:
            if " > " in row:
                assert row.rsplit(" > ", 1)[1] in GRAMMAR, (kind, row)
    assert understand("interface", "ip address 192.0.2.256 255.0.0.0") is None
    assert section_heads("interface range f0/1 - 2") == ["interface FastEthernet0/1", "interface FastEthernet0/2"]


@pytest.mark.parametrize("path", CISCO, ids=lambda p: p.stem)
def test_published_configurations_print_back_the_same(path):
    data = load_lab(path)
    assert IosConfig(data["config"]).text(everything=True) == data["config"]
