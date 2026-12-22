"""Regenerate the shared validation fixtures in tests/fixtures/.

    python scripts/make_fixtures.py          # rewrite fixtures + expected.json
    python scripts/make_fixtures.py --check  # exit 1 if they are out of date

The Python validator writes ``expected.json``; the JavaScript tests read the
same file, so any difference between the two validators fails CI. Review the
diff of expected.json whenever you change a validation rule.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

from sparkquill.labs import COMMON_COMMANDS, IOS_SUBMODES, LabSession, check_lab
from sparkquill.matching import is_match
from sparkquill.schema import check_deck

ROOT = Path(__file__).resolve().parent.parent / "tests" / "fixtures"

BASE = {"schema": "sparkquill.deck/1", "id": "fixture", "title": "Fixture deck", "questions": [
    {"id": "q1", "type": "multiple-choice", "prompt": "Which layer routes packets?",
     "choices": [{"id": "A", "text": "Network"}, {"id": "B", "text": "Transport"}, {"id": "C", "text": "Session"}],
     "answer": "A"}]}

FULL = {"$schema": "../schema/deck.schema.json", "schema": "sparkquill.deck/1", "id": "fixture-full",
        "title": "  Everything deck  ", "description": "Uses every field.", "tags": ["CCNA", "ccna", "Networking"],
        "questions": [
            {"id": "q1", "type": "multiple-choice", "prompt": "Which route wins?",
             "code": "\n\nR1# show ip route\n  O  10.0.0.0/8 [110/2]   \n\n",
             "choices": [{"id": "A", "text": "O"}, {"id": "B", "text": "S"}], "answer": "A",
             "category": "Routing Table", "difficulty": "expert", "explanation": "Longest match.",
             "lesson": "  Routers pick the longest prefix first.\n\nThen `administrative distance`.  ",
             "timeLimit": 30.0},
            {"id": "q2", "type": "true-false", "prompt": "Switches flood unknown unicast.",
             "choices": [{"id": "A", "text": "True"}, {"id": "B", "text": "False"}], "answer": "A",
             "difficulty": "entry", "timeLimit": 900},
            {"id": "q3", "type": "multi-select", "prompt": "Pick the routing protocols.",
             "choices": [{"id": "A", "text": "OSPF"}, {"id": "B", "text": "EIGRP"}, {"id": "C", "text": "STP"}],
             "answer": ["A", "B", "A"], "category": "Routing", "difficulty": "intermediate"}]}


COMMANDS = {"$schema": "../schema/deck.schema.json", "schema": "sparkquill.deck/1", "id": "fixture-commands",
            "title": "Typed answers", "questions": [
                {"id": "ios", "type": "command", "prompt": "Show the routing table.", "shell": " R1# ",
                 "accept": ["show ip route", "show route"], "match": "abbrev", "language": "cisco-ios"},
                {"id": "py", "type": "command", "prompt": "Print hi.", "shell": ">>>",
                 "accept": ["print('hi')", 'print("hi")'], "match": "code", "caseSensitive": True,
                 "language": "python", "explanation": "print() writes to stdout."},
                {"id": "cs", "type": "command", "prompt": "Write hi to the console.",
                 "accept": ['Console.WriteLine("hi");'], "match": "code", "caseSensitive": False,
                 "language": "csharp"},
                {"id": "re", "type": "command", "prompt": "Any private 10.x address.",
                 "accept": ["10(\\.\\d{1,3}){3}"], "match": "regex", "language": "text"},
                {"id": "plain", "type": "command", "prompt": "List files.", "accept": ["ls -la"],
                 "match": "command", "caseSensitive": False, "timeLimit": 5,
                 "lesson": "ls lists a folder. -l is the long format, -a shows hidden files."}]}

#: (mode, caseSensitive or None, accepted answers, typed input). expected.json records Python's verdicts.
MATCH_CASES = [
    ("command", None, ["show ip route"], "  SHOW   ip  route "),
    ("command", None, ["show ip route"], "show ip routes"),
    ("command", True, ["show ip route"], "SHOW ip route"),
    ("command", None, ["ls -la", "ls -al"], "ls -al"),
    ("command", None, ["git status"], "   "),
    ("command", None, ["x"], "x" * 1001),
    ("abbrev", None, ["show ip interface brief"], "sh ip int br"),
    ("abbrev", None, ["show ip interface brief"], "s ip int br"),
    ("abbrev", None, ["show ip interface brief"], "sh ip int"),
    ("abbrev", None, ["interface gigabitethernet0/1"], "int gigabitethernet0/1"),
    ("abbrev", None, ["interface gigabitethernet0/1"], "int gi0/1"),
    ("abbrev", None, ["ip address 10.0.0.1 255.255.255.0"], "ip add 10.0.0.1 255.255.255.0"),
    ("abbrev", None, ["ip address 10.0.0.1 255.255.255.0"], "ip add 10.0.0.1 255.255.255"),
    ("abbrev", None, ["no shutdown"], "NO SHUT"),
    ("abbrev", None, ["copy running-config startup-config"], "copy run start"),
    ("code", None, ["print('hi')"], "print( 'hi' )"),
    ("code", None, ["print('hi')"], "print('hi' )"),
    ("code", None, ["print('hi')"], "print(' hi')"),
    ("code", None, ["print('hi')"], "Print('hi')"),
    ("code", False, ["Console.WriteLine(\"hi\");"], "console.writeline( \"hi\" ) ;"),
    ("code", None, ["for i in range(3):"], "for i in range( 3 ) :"),
    ("code", None, ["for i in range(3):"], "fori in range(3):"),
    ("code", None, ["x = 'a b'"], "x='a b'"),
    ("code", None, ["x = 'it\\'s'"], "x = 'it\\'s'"),
    ("code", None, ["<a href=\"/x\">Go</a>"], "<a  href=\"/x\" >Go</a>"),
    ("code", None, ["a\u00a0+ b"], "a+b"),
    ("exact", None, ["Hello World"], "  Hello World\n"),
    ("exact", None, ["Hello World"], "Hello  World"),
    ("exact", False, ["Hello World"], "hello world"),
    ("regex", None, ["10(\\.\\d{1,3}){3}"], "10.1.2.3"),
    ("regex", None, ["10(\\.\\d{1,3}){3}"], "10.1.2.3.4"),
    ("regex", None, ["get-(childitem|ci)"], "Get-ChildItem"),
    ("regex", True, ["get-(childitem|ci)"], "Get-ChildItem"),
]


def q0(d):
    return d["questions"][0]


def invalid_cases():
    def case(fn):
        d = copy.deepcopy(BASE)
        result = fn(d)
        return d if result is None else result
    return {
        "not-an-object": case(lambda d: [d]),
        "wrong-schema": case(lambda d: d.update(schema="sparkquill.deck/2")),
        "unknown-deck-field": case(lambda d: d.update(author="me")),
        "unknown-question-field": case(lambda d: q0(d).update(hint="x")),
        "unknown-choice-field": case(lambda d: q0(d)["choices"][0].update(correct=True)),
        "bad-deck-id": case(lambda d: d.update(id="Bad Id")),
        "missing-title": case(lambda d: d.pop("title") and None),
        "blank-prompt": case(lambda d: q0(d).update(prompt="   ")),
        "empty-questions": case(lambda d: d.update(questions=[])),
        "bad-type": case(lambda d: q0(d).update(type="essay")),
        "answer-not-a-choice": case(lambda d: q0(d).update(answer="Z")),
        "duplicate-question-id": case(lambda d: d["questions"].append(copy.deepcopy(q0(d)))),
        "duplicate-choice-id": case(lambda d: q0(d)["choices"][1].update(id="A")),
        "duplicate-choice-text": case(lambda d: q0(d)["choices"][1].update(text="NETWORK")),
        "true-false-three-choices": case(lambda d: q0(d).update(type="true-false")),
        "multi-select-one-answer": case(lambda d: q0(d).update(type="multi-select", answer=["A"])),
        "multi-select-all-answers": case(lambda d: q0(d).update(type="multi-select", answer=["A", "B", "C"])),
        "multi-select-string-answer": case(lambda d: q0(d).update(type="multi-select", answer="A")),
        "single-answer-array": case(lambda d: q0(d).update(answer=["A"])),
        "difficulty-alias": case(lambda d: q0(d).update(difficulty="easy")),
        "too-many-choices": case(lambda d: q0(d).update(choices=[{"id": c, "text": c} for c in "ABCDEFGHI"])),
        "prompt-too-long-utf16": case(lambda d: q0(d).update(prompt="😀" * 2001)),
        "tags-not-array": case(lambda d: d.update(tags="ccna")),
        "wrong-types": case(lambda d: d.update(title=5, questions=[
            {"id": 1, "type": "multiple-choice", "prompt": ["x"], "choices": "AB", "answer": None}])),
        "schema-hint-not-string": case(lambda d: d.update({"$schema": 1})),
        "command-with-choices": case(lambda d: q0(d).update(type="command", accept=["x"])),
        "choice-question-with-accept": case(lambda d: q0(d).update(accept=["x"], shell="$")),
        "command-without-accept": case(lambda d: d.update(questions=[
            {"id": "c", "type": "command", "prompt": "Type it."}])),
        "command-bad-fields": case(lambda d: d.update(questions=[
            {"id": "c", "type": "command", "prompt": "Type it.", "accept": ["a", " a ", "", 3],
             "match": "fuzzy", "caseSensitive": "yes", "language": "cobol", "shell": "x" * 41}])),
        "command-bad-regex": case(lambda d: d.update(questions=[
            {"id": "c", "type": "command", "prompt": "Type it.", "match": "regex",
             "accept": ["(unclosed", "(?P<n>x)", "(?<n>x)", "\\Ax\\Z", "(?i)x", "ok+"]}])),
        "command-too-many-accept": case(lambda d: d.update(questions=[
            {"id": "c", "type": "command", "prompt": "Type it.", "accept": [f"a{i}" for i in range(21)]}])),
        "bad-time-limits": case(lambda d: d.update(questions=[
            {**copy.deepcopy(q0(d)), "id": f"t{i}", "timeLimit": v}
            for i, v in enumerate(["30", 4, 901, 2.5, True, -10, None])])),
        "bad-lesson": case(lambda d: d.update(questions=[
            {**copy.deepcopy(q0(d)), "id": "l1", "lesson": ["x"]},
            {**copy.deepcopy(q0(d)), "id": "l2", "lesson": "x" * 4001}])),
    }


def valid_cases():
    unicode_deck = copy.deepcopy(BASE)
    unicode_deck.update(id="fixture-unicode", title="Ünïcödé ⚡ deck")
    q0(unicode_deck)["prompt"] = "😀" * 1999 + "?"  # 3999 UTF-16 units: just inside the limit
    return {"minimal": BASE, "full": FULL, "unicode-at-limit": unicode_deck, "commands": COMMANDS}


UPLOADS = {
    "legacy-ccna.json": {"Q1": {"type": "Multiple Choice", "category": "Routing", "text": "Q?",
                                "choices": {"A": "a", "B": "b"}, "answer_key": "A", "difficulty": "Entry",
                                "explanation": ""}},
    "legacy-quizmodel.json": [{"type": "multiple choice", "difficulty": "easy", "category": "x", "question": "Q?",
                               "correct_answer": "a", "answers": ["a", "b"]}],
    "random-json.json": {"hello": "world"},
}


# --------------------------------------------------------------------------- labs

LAB_BASE = {"schema": "sparkquill.lab/1", "id": "fixture-lab", "title": "Fixture lab", "platform": "linux",
            "shell": "bash", "briefing": "Find the process.",
            "objectives": [{"id": "ps", "task": "List processes.", "accept": ["ps aux", "ps -ef"],
                            "output": "PID CMD\n1 init"}]}

LAB_BASH = {"$schema": "../schema/lab.schema.json", "schema": "sparkquill.lab/1", "id": "fixture-bash",
            "title": "  Bash fixture  ", "description": "Every field.", "tags": ["Linux", "linux", "Triage"],
            "platform": "linux", "shell": "bash", "difficulty": "entry", "host": "web01", "user": "analyst",
            "timeLimit": 120, "briefing": "  Something is listening.\n\nFind it.  ",
            "objectives": [
                {"id": "procs", "task": "List every process.", "hint": "ps with BSD options",
                 "accept": ["ps aux", "ps -ef"], "output": "\n  PID TTY CMD\n    1 ?   init   \n"},
                {"id": "sockets", "task": "Show listening sockets with processes.", "hint": "ss -tulpn",
                 "accept": ["ss -(?=[a-z]*t)(?=[a-z]*l)(?=[a-z]*p)[tulpn]{3,5}", "netstat -[tulpn]{4,5}"],
                 "match": "regex", "explanation": "-l listening, -p process."},
                {"id": "logs", "task": "Go to /var/log.", "accept": ["cd /var/log"], "cwd": "/var/log"},
                {"id": "grep", "task": "Count failed logins.", "accept": ["grep -c 'Failed password' auth.log"],
                 "match": "code", "caseSensitive": False}],
            "commands": [
                {"accept": ["ss -tulpn", "ss -tlpn"], "output": "LISTEN 0 5 0.0.0.0:4444 users:((\"nc\",pid=4242))"},
                {"accept": ["cd", "cd ~"], "cwd": "/home/analyst"},
                {"accept": ["cd /tmp"], "cwd": "/tmp", "output": ""},
                {"accept": ["whoami"], "output": "analyst"},
                {"accept": ["ls"], "in": "/var/log", "output": "auth.log  syslog"},
                {"accept": ["ls"], "output": "notes.txt"}]}

LAB_ZSH = {"schema": "sparkquill.lab/1", "id": "fixture-zsh", "title": "Zsh fixture", "platform": "macos",
           "shell": "zsh", "briefing": "Look around.",
           "objectives": [{"id": "agents", "task": "List LaunchAgents.", "accept": ["ls ~/Library/LaunchAgents"],
                           "output": "com.example.updater.plist", "cwd": "/Users/analyst/Library/LaunchAgents"}],
           "commands": [{"accept": ["cd /"], "cwd": "/"}, {"accept": ["sw_vers"], "output": "ProductName: macOS"}]}

LAB_CMD = {"schema": "sparkquill.lab/1", "id": "fixture-cmd", "title": "CMD fixture", "platform": "windows",
           "shell": "cmd", "host": "WS-042", "user": "jdoe", "briefing": "Triage.",
           "objectives": [{"id": "tasks", "task": "List processes.", "accept": ["tasklist"], "output": "Image Name  PID"}],
           "commands": [{"accept": ["cd C:\\Windows"], "cwd": "C:\\Windows"}]}

LAB_PS = {"schema": "sparkquill.lab/1", "id": "fixture-ps", "title": "PowerShell fixture", "platform": "windows",
          "shell": "powershell", "cwd": "C:\\Logs", "briefing": "Triage.",
          "objectives": [{"id": "proc", "task": "List processes.", "accept": ["Get-Process", "gps", "ps"],
                          "output": "Handles  NPM(K)  ProcessName"},
                         {"id": "svc", "task": "Running services.",
                          "accept": ["Get-Service | Where-Object Status -eq Running",
                                     "Get-Service | Where-Object {$_.Status -eq 'Running'}"], "match": "code",
                          "caseSensitive": False}]}


LAB_PY = {"schema": "sparkquill.lab/1", "id": "fixture-python", "title": "Python fixture", "platform": "any",
          "shell": "python", "difficulty": "intermediate", "timeLimit": 120, "briefing": "Use the REPL.",
          "objectives": [{"id": "len", "task": "Length of name.", "accept": ["len(name)"], "match": "code",
                          "output": "4"},
                         {"id": "upper", "task": "Upper case.", "accept": ["name.upper()"], "match": "code",
                          "output": "'ADA!'"}],
          "commands": [{"accept": ["name"], "match": "code", "output": "'ada!'"}]}

LAB_CS = {"schema": "sparkquill.lab/1", "id": "fixture-csharp", "title": "C# fixture", "platform": "any",
          "shell": "csharp", "briefing": "Use csi.",
          "objectives": [{"id": "sum", "task": "Sum the array.", "accept": ["nums.Sum()"], "match": "code",
                          "output": "10"}]}

LAB_RS = {"schema": "sparkquill.lab/1", "id": "fixture-rust", "title": "Rust fixture", "platform": "any",
          "shell": "rust", "briefing": "Use evcxr.",
          "objectives": [{"id": "vec", "task": "Make a vector.", "accept": ["let v = vec![1, 2, 3];"],
                          "match": "code"}]}

LAB_IOS = {"schema": "sparkquill.lab/1", "id": "fixture-ios", "title": "Cisco IOS fixture", "platform": "cisco",
           "shell": "ios", "host": "R1", "briefing": "Configure the router.",
           "objectives": [{"id": "en", "task": "Enter privileged EXEC mode.", "accept": ["enable"], "match": "abbrev",
                           "cwd": "#"},
                          {"id": "int", "task": "Configure g0/0.", "accept": ["interface g0/0"], "match": "abbrev",
                           "in": "(config)#", "cwd": "(config-if)#"},
                          {"id": "ip", "task": "Address it.", "accept": ["ip address 192.0.2.1 255.255.255.0"],
                           "match": "abbrev", "in": "(config-if)#", "explanation": "IOS prints nothing on success."},
                          {"id": "ver", "task": "Show the version from config mode.", "accept": ["show version"],
                           "match": "abbrev", "in": "#", "output": "Cisco IOS Software, Version 15.9"}],
           "commands": [{"accept": ["show ip interface brief"], "match": "abbrev", "in": "#",
                         "output": "Interface  IP-Address  OK? Method Status Protocol"},
                        {"accept": ["no shutdown"], "match": "abbrev", "in": "(config-if)#",
                         "output": "%LINK-5-CHANGED: Interface GigabitEthernet0/0, changed state to up"}]}


def lab0(d):
    return d["objectives"][0]


def invalid_lab_cases():
    def case(fn):
        d = copy.deepcopy(LAB_BASE)
        result = fn(d)
        return d if result is None else result
    return {
        "not-an-object": case(lambda d: "lab"),
        "wrong-schema": case(lambda d: d.update(schema="sparkquill.deck/1")),
        "unknown-fields": case(lambda d: (d.update(author="me"), lab0(d).update(points=5)) and None),
        "missing-everything": case(lambda d: {"schema": "sparkquill.lab/1"}),
        "bad-platform-shell": case(lambda d: d.update(platform="bsd", shell="fish")),
        "shell-wrong-platform": case(lambda d: d.update(platform="windows", shell="bash")),
        "code-shell-on-linux": case(lambda d: d.update(platform="linux", shell="python")),
        "system-shell-on-any": case(lambda d: d.update(platform="any", shell="powershell")),
        "ios-on-linux": case(lambda d: d.update(platform="linux", shell="ios")),
        "bash-on-cisco": case(lambda d: d.update(platform="cisco", shell="bash")),
        "bad-host-user-cwd": case(lambda d: d.update(host="-bad host", user="no spaces", cwd="/" * 201)),
        "bad-time-limit": case(lambda d: d.update(timeLimit=29)),
        "bad-time-limit-type": case(lambda d: d.update(timeLimit="60")),
        "no-objectives": case(lambda d: d.update(objectives=[])),
        "objectives-not-array": case(lambda d: d.update(objectives={"a": 1})),
        "duplicate-objective-id": case(lambda d: d["objectives"].append(copy.deepcopy(lab0(d)))),
        "objective-bad-fields": case(lambda d: d.update(objectives=[
            {"id": "bad id", "task": " ", "accept": ["x", "x", 5], "match": "fuzzy", "caseSensitive": 1,
             "output": 7, "hint": "h" * 501}])),
        "objective-bad-regex": case(lambda d: lab0(d).update(match="regex", accept=["(open", "(?i)x"])),
        "command-without-output": case(lambda d: d.update(commands=[{"accept": ["ls"]}, "ls", {"output": "x"}])),
        "commands-not-array": case(lambda d: d.update(commands="ls")),
        "bad-in": case(lambda d: d.update(commands=[{"accept": ["ls"], "in": 5, "output": "x"}])),
        "briefing-blank": case(lambda d: d.update(briefing="   ")),
    }


def valid_lab_cases():
    return {"minimal": LAB_BASE, "bash": LAB_BASH, "zsh": LAB_ZSH, "cmd": LAB_CMD, "powershell": LAB_PS,
            "python": LAB_PY, "csharp": LAB_CS, "rust": LAB_RS, "ios": LAB_IOS}


#: Lines typed into each fixture lab. lab-sim.json records Python's replies, prompts and progress.
SIM_SCRIPTS = {
    "bash": ["", "whoami", "ps", "ps aux", "ps aux", "ss -tulpn", "ss -tlnp", "SS -TLNP", "foo --bar", "|| x",
             "help", "tasks", "hint", "HINT", "history", "clear", "cd /tmp", "cd", "cd /var/log",
             "grep -c \"failed password\" auth.log", "ls", "cd /tmp", "ls", "cd /var/log", "ls", "tasks", "hint",
             "exit"],
    "zsh": ["sw_vers", "cd /", "nmap", "ls ~/Library/LaunchAgents", "Clear-Host"],
    "cmd": ["dir", "cd C:\\Windows", "TASKLIST", "cls", "exit"],
    "powershell": ["Get-ChildItem", "gps", "get-service|where-object {$_.status -eq 'running'}", "Exit"],
    "python": ["name", "len( name )", "print(name)", "spam(1)", "'x' * 3", "_private", "help", "name.upper()"],
    "csharp": ["Console.WriteLine(1)", "nums.Sum()", "Nums.Sum()", "@x", "tasks"],
    "rust": ["println!(\"hi\")", "foo", "let v=vec![1,2,3];", "exit"],
    "ios": ["show ip int brief", "sh ver", "foo", "en", "show ip int br", "disable", "enable", "conf t", "sh run",
            "do sh ip int br", "hostname Edge-1", "int g0/0", "ip add 192.0.2.1 255.255.255.0", "no shut",
            "bogus words", "do show version", "router ospf 1", "exit", "line con 0", "end", "configure terminal",
            "interface range g0/1 - 2", "exit", "vlan 10", "ip dhcp pool LAN", "exit", "route-map OUT permit 10", "end", "disable", "logout"],
}

#: Profile events replayed by both suites: ("lab", lab name, results, seconds, today) or ("quiz", correct, total, today).
GAMIFY_LABS = {
    "py": {"id": "g-py", "shell": "python", "platform": "any", "difficulty": "intermediate", "timeLimit": 120},
    "cs": {"id": "g-cs", "shell": "csharp", "platform": "any"},
    "rs": {"id": "g-rs", "shell": "rust", "platform": "any", "difficulty": "expert"},
    "bash": {"id": "g-bash", "shell": "bash", "platform": "linux", "difficulty": "advanced", "timeLimit": 600},
    "mac": {"id": "g-mac", "shell": "zsh", "platform": "macos"},
    "win": {"id": "g-win", "shell": "powershell", "platform": "windows", "difficulty": "entry", "timeLimit": 60},
}


def _res(done, total, *, hints=0, misses=0, timed=True, timed_out=False):
    return {"done": done, "total": total, "complete": done == total and not timed_out, "hints": hints,
            "misses": misses, "timed": timed, "timedOut": timed_out}


GAMIFY_EVENTS = [
    ("lab", "py", _res(3, 7, timed_out=True), 120, "2026-12-18"),
    ("lab", "py", _res(7, 7, hints=1, misses=2), 70, "2026-12-19"),
    ("lab", "py", _res(7, 7), 30, "2026-12-20"),
    ("quiz", 10, 10, "2026-12-20"),
    ("quiz", 3, 4, "2026-12-22"),
    ("lab", "cs", _res(5, 5, misses=1), 400, "2026-12-23"),
    ("lab", "rs", _res(6, 6, hints=2), None, "2026-12-24"),
    ("lab", "bash", _res(7, 7, timed=False), 100, "2026-12-25"),
    ("lab", "mac", _res(2, 5), 90, "2026-12-26"),
    ("lab", "mac", _res(5, 5), 90, "2026-12-27"),
    ("lab", "win", _res(4, 4), 29, "2026-12-28"),
    ("quiz", 0, 0, "2026-12-29"),
    ("lesson", "sentinel/s00-the-business-case", "2026-12-30"),
    ("lesson", "sentinel/s00-the-business-case", "2026-12-30"),
    *[("lesson", f"javascript/j{n:02d}-lesson", "2026-12-31") for n in range(9)],
]
GAMIFY_PROFILES = [
    None, "junk", {"version": 2, "xp": 50},
    {"version": 1, "xp": -4, "cleared": ["a", "a", 3, ""], "shells": "bash", "quizzes": 2.5,
     "streak": {"days": 2, "best": 1, "last": "2026-02-30"}, "badges": ["flawless", "made-up", "first-root"],
     "lessons": ["docs/getting-started", "Bad/Key", "no-slash", "docs/getting-started", 7]},
    {"version": 1, "xp": 6100, "streak": {"days": 9, "best": 9, "last": "2026-W51-1"}},
]


_P = {"version": 1, "xp": 120, "cleared": ["bash-basics"], "shells": ["bash"], "platforms": ["linux"], "quizzes": 3,
      "streak": {"days": 2, "best": 4, "last": "2026-12-20"}, "badges": ["first-root"], "lessons": ["sentinel/s01-a"]}
GAMIFY_MERGES = [
    (None, None),
    (_P, None),
    (None, _P),
    (_P, {"version": 1, "xp": 300, "cleared": ["bash-basics", "ps-basics"], "shells": ["powershell"], "platforms": [],
          "quizzes": 1, "streak": {"days": 5, "best": 5, "last": "2026-12-22"}, "badges": ["first-root", "bookworm"],
          "lessons": ["docs/start", "sentinel/s01-a"]}),
    (_P, {"version": 1, "xp": 10, "streak": {"days": 7, "best": 7, "last": "2026-12-19"}}),
    (_P, {"version": 1, "streak": {"days": 3, "best": 3, "last": "2026-12-20"}}),
    (_P, "junk"),
]


def gamify_fixture() -> dict:
    from sparkquill.gamify import (merge_profiles, new_profile, normalise_profile, rank, record_lab, record_lesson,
                                   record_quiz)
    profile = new_profile()
    steps = []
    for ev in GAMIFY_EVENTS:
        if ev[0] == "lab":
            _, name, results, seconds, today = ev
            profile, award = record_lab(profile, GAMIFY_LABS[name], results, seconds, today)
        elif ev[0] == "lesson":
            _, key, today = ev
            profile, award = record_lesson(profile, key, today)
        else:
            _, correct, total, today = ev
            profile, award = record_quiz(profile, correct, total, today)
        steps.append({"event": list(ev), "award": award, "profile": profile})
    return {"labs": GAMIFY_LABS, "steps": steps,
            "normalise": [{"raw": raw, "profile": normalise_profile(raw)} for raw in GAMIFY_PROFILES],
            "ranks": [{"xp": xp, "rank": rank(xp)} for xp in (0, 99, 100, 299, 650, 1500, 5999, 6000, 99999)],
            "merge": [{"current": a, "incoming": b, "profile": merge_profiles(a, b)} for a, b in GAMIFY_MERGES]}


def backup_fixture() -> dict:
    """A terminal backup the website must accept (tests/js/backup.test.mjs)."""
    from sparkquill.gamify import export_backup
    return export_backup(_P, exported_at="2026-12-22T00:00:00.000Z")


def lab_sim() -> list[dict]:
    out = []
    labs = valid_lab_cases()
    for name, lines in SIM_SCRIPTS.items():
        lab, issues = check_lab(labs[name])
        assert lab and not issues, issues
        session = LabSession.create(lab)
        steps = [{"prompt": session.prompt}]
        for line in lines:
            reply = session.run(line)
            steps.append({"input": line, "reply": reply.to_dict(), "prompt": session.prompt, "done": session.done,
                          "hints": session.state["hints"], "misses": session.state["misses"]})
        out.append({"lab": f"valid/{name}", "steps": steps})
    return out


def dump(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def render() -> dict[Path, str]:
    files: dict[Path, str] = {}
    expected: dict[str, object] = {}
    for name, obj in invalid_cases().items():
        files[ROOT / "invalid" / f"{name}.json"] = dump(obj)
        deck, issues = check_deck(obj)
        assert issues, f"{name} should be invalid"
        expected[f"invalid/{name}"] = issues
    for name, obj in valid_cases().items():
        files[ROOT / "valid" / f"{name}.json"] = dump(obj)
        deck, issues = check_deck(obj)
        assert not issues, (name, issues)
        expected[f"valid/{name}"] = deck
    for name, obj in UPLOADS.items():
        files[ROOT / "uploads" / name] = dump(obj)
    files[ROOT / "uploads" / "broken.json"] = '{"schema": "sparkquill.deck/1",,}\n'
    files[ROOT / "expected.json"] = dump(expected)
    matching = [{"mode": m, "caseSensitive": cs, "accept": acc, "input": typed, "expected": is_match(typed, acc, m, cs)}
                for m, cs, acc, typed in MATCH_CASES]
    files[ROOT / "matching.json"] = dump(matching)

    lab_expected: dict[str, object] = {}
    for name, obj in invalid_lab_cases().items():
        files[ROOT / "labs" / "invalid" / f"{name}.json"] = dump(obj)
        lab, issues = check_lab(obj)
        assert issues, f"lab {name} should be invalid"
        lab_expected[f"invalid/{name}"] = issues
    for name, obj in valid_lab_cases().items():
        files[ROOT / "labs" / "valid" / f"{name}.json"] = dump(obj)
        lab, issues = check_lab(obj)
        assert not issues, (name, issues)
        lab_expected[f"valid/{name}"] = lab
    files[ROOT / "labs" / "expected.json"] = dump(lab_expected)
    files[ROOT / "labs" / "sim.json"] = dump({"commonCommands": {k: sorted(v) for k, v in COMMON_COMMANDS.items()},
                                              "iosSubmodes": [list(m) for m in IOS_SUBMODES],
                                              "runs": lab_sim()})
    files[ROOT / "gamify.json"] = dump(gamify_fixture())
    files[ROOT / "backup.json"] = dump(backup_fixture())
    return files


def main(argv: list[str]) -> int:
    files = render()
    if "--check" in argv:
        stale = [p for p, text in files.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
        for p in stale:
            print(f"out of date: {p.relative_to(ROOT.parent.parent)}")
        return 1 if stale else 0
    for p, text in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    print(f"wrote {len(files)} fixture files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
