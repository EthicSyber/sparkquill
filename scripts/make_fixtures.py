"""Regenerate the shared validation fixtures in tests/fixtures/.

    python scripts/make_fixtures.py          # rewrite fixtures + expected.json
    python scripts/make_fixtures.py --check  # exit 1 if they are out of date

The Python validator writes ``expected.json``; the JavaScript tests read the
same file, so any difference between the two validators fails CI. Review the
diff of expected.json whenever you change a validation rule.
"""
from __future__ import annotations

import base64
import copy
import json
import re
import sys
import zlib
from pathlib import Path

from sparkquill import iosconf, labman, tags
from sparkquill.errors import SparkQuillError
from sparkquill.generate import KINDS, build_question, generate_questions
from sparkquill.engine import mock_plan
from sparkquill.labs import COMMON_COMMANDS, IOS_SUBMODES, LabSession, check_lab
from sparkquill.matching import is_match
from sparkquill.mathkit import FORMS, TOOLS, check_answer, run as run_math, tex
from sparkquill.mathkit.graph import graph_data, graph_problem, parse_graph
from sparkquill.models import Deck
from sparkquill.schema import check_deck

ROOT = Path(__file__).resolve().parent.parent / "tests" / "fixtures"

BASE = {"schema": "sparkquill.deck/1", "id": "fixture", "title": "Fixture deck", "questions": [
    {"id": "q1", "type": "multiple-choice", "prompt": "Which layer routes packets?",
     "choices": [{"id": "A", "text": "Network"}, {"id": "B", "text": "Transport"}, {"id": "C", "text": "Session"}],
     "answer": "A"}]}

FULL = {"$schema": "../schema/deck.schema.json", "schema": "sparkquill.deck/1", "id": "fixture-full",
        "title": "  Everything deck  ", "description": "Uses every field.", "tags": ["CCNA", "ccna", "Networking"],
        "exam": {"questions": 100.0, "minutes": 120, "domains": [
            {"category": " Routing Table ", "weight": 60}, {"category": "Routing", "weight": 40}]},
        "questions": [
            {"id": "q1", "type": "multiple-choice", "prompt": "Which route wins?",
             "code": "\n\nR1# show ip route\n  O  10.0.0.0/8 [110/2]   \n\n",
             "choices": [{"id": "A", "text": "O"}, {"id": "B", "text": "S"}], "answer": "A",
             "image": {"file": "two-routes.svg", "alt": " R1 has two routes. "},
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

ARRANGE = {"$schema": "../schema/deck.schema.json", "schema": "sparkquill.deck/1", "id": "fixture-arrange",
           "title": "Ordering, matching and several lines", "questions": [
               {"id": "osi", "type": "ordering", "prompt": "Put these layers in order, lowest first.",
                "choices": [{"id": "A", "text": "Network"}, {"id": "B", "text": "Physical"}, {"id": "C", "text": "Data link"}],
                "answer": ["B", " C ", "A"], "explanation": "Physical, data link, network."},
               {"id": "ports", "type": "matching", "prompt": "Match each protocol to its port.",
                "choices": [{"id": "A", "text": "SSH", "pair": " 22 "}, {"id": "B", "text": "DNS", "pair": "53"}],
                "decoys": ["80", " 443"], "category": "Ports"},
               {"id": "kinds", "type": "matching", "prompt": "TCP or UDP?",
                "choices": [{"id": "A", "text": "SSH", "pair": "TCP"}, {"id": "B", "text": "TFTP", "pair": "UDP"},
                            {"id": "C", "text": "HTTPS", "pair": "TCP"}], "decoys": []},
               {"id": "block", "type": "command", "prompt": "Give G0/1 its address and turn it on.", "shell": "R1(config)#",
                "accept": ["interface g0/1\nip address 192.0.2.1 255.255.255.0\nno shutdown"], "match": "abbrev",
                "language": "cisco-ios", "multiline": True},
               {"id": "scan", "type": "command", "prompt": "Scan every TCP port of 192.0.2.5.", "multiline": False,
                "accept": ["nmap +(-p-|-p *1-65535) +192\\.0\\.2\\.5"], "match": "regex", "example": " nmap -p- 192.0.2.5 "}]}

#: (accepted answers, typed, mode, language) for multiline questions.
_IOS_BLOCK = "interface g0/1\n ip address 192.0.2.1 255.255.255.0\n no shutdown"
_PY_BLOCK = "for n in range(3):\n    if n:\n        print(n)\nprint('done')"
MULTILINE_CASES = [
    ([_IOS_BLOCK], "int g0/1\nip add 192.0.2.1 255.255.255.0\nno shut", "abbrev", "cisco-ios"),
    ([_IOS_BLOCK], "\n!\nint g0/1\n\n  ip add 192.0.2.1 255.255.255.0  \r\n no shut\n!\n", "abbrev", "cisco-ios"),
    ([_IOS_BLOCK], "int g0/1\nno shut\nip add 192.0.2.1 255.255.255.0", "abbrev", "cisco-ios"),
    ([_IOS_BLOCK], "int g0/1 ip add 192.0.2.1 255.255.255.0 no shut", "abbrev", "cisco-ios"),
    ([_IOS_BLOCK, "interface g0/1\nno shutdown"], "INT g0/1\nno shutdown", "abbrev", "cisco-ios"),
    (["cd /tmp\nls -la"], "cd  /tmp\nls   -la", "command", "bash"),
    (["cd /tmp\nls -la"], "cd /tmp ls -la", "command", "bash"),
    (["a:\n  b"], "a:   \n  b", "exact", "text"),
    (["a:\n  b"], "a:\nb", "exact", "text"),
    ([_PY_BLOCK], "for n in range( 3 ):\n  if n:\n     print( n )\n\nprint('done')  # end", "code", "python"),
    ([_PY_BLOCK], "for n in range(3):\n    if n:\n        print(n)\n    print('done')", "code", "python"),
    ([_PY_BLOCK], "for n in range(3): if n: print(n) print('done')", "code", "python"),
    (["if (a) {\n  b();\n}"], "if(a){ b(); }", "code", "javascript"),
    (["a+\nb+"], "a\nbb", "regex", "text"),
]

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
        "math-bad-answers": case(lambda d: d.update(questions=[
            {"id": "c", "type": "command", "prompt": "Type it.", "match": "math", "accept": ["2 +", "x = 1", "(x+1)(x+2)"], "form": "expanded",
             "tolerance": -1, "caseSensitive": True}, {"id": "d", "type": "command", "prompt": "Type it.", "match": "math", "accept": ["1"], "form": "neat"}])),
        "math-fields-elsewhere": case(lambda d: d.update(questions=[
            {"id": "c", "type": "command", "prompt": "Type it.", "accept": ["a"], "form": "simplest", "tolerance": 0.1},
            {**copy.deepcopy(q0(d)), "id": "d", "form": "any"}])),
        "math-bad-notation": case(lambda d: q0(d).update(prompt="What is $`\\frac{1}`$?", explanation="$`\\href{x}{y}`$", lesson="$`{`$")),
        "bad-graph": case(lambda d: d.update(questions=[{**copy.deepcopy(q0(d)), "id": "g1", "graph": "y = q"},
                                                        {**copy.deepcopy(q0(d)), "id": "g2", "graph": 5}])),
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
        "ordering-string-answer": _arranged(0, lambda q: q.update(answer="B")),
        "ordering-misses-one": _arranged(0, lambda q: q.update(answer=["B", "C"])),
        "ordering-twice": _arranged(0, lambda q: q.update(answer=["B", "C", "B"])),
        "ordering-two-choices": _arranged(0, lambda q: q.update(choices=q["choices"][:2], answer=["A", "B"], decoys=["x"])),
        "matching-with-answer": _arranged(1, lambda q: q.update(answer="A")),
        "matching-without-pair": _arranged(1, lambda q: q["choices"][0].pop("pair") and None),
        "matching-bad-decoys": _arranged(1, lambda q: q.update(decoys=["22", "80", "80", "", 5, *map(str, range(90, 97))])),
        "matching-decoys-not-a-list": _arranged(1, lambda q: q.update(decoys="80")),
        "matching-one-option": _arranged(1, lambda q: q.update(decoys=[], choices=[
            {"id": "A", "text": "SSH", "pair": "TCP"}, {"id": "B", "text": "HTTPS", "pair": "tcp"}])),
        "pair-and-decoys-elsewhere": case(lambda d: q0(d).update(decoys=["x"], choices=[
            {**c, "pair": "x"} for c in q0(d)["choices"]])),
        "command-bad-example": _arranged(4, lambda q: q.update(example="nmap 192.0.2.5", multiline="yes")),
        "command-example-on-bad-regex": _arranged(4, lambda q: q.update(example="x", accept=["(x"])),
        "image-not-an-object": case(lambda d: q0(d).update(image="a.svg")),
        "image-without-alt": case(lambda d: q0(d).update(image={"file": "a.svg"})),
        "image-bad-fields": case(lambda d: q0(d).update(image={"file": "../a.svg", "alt": "x" * 1001, "width": 5})),
        "exam-not-an-object": case(lambda d: d.update(exam=[90])),
        "exam-empty": case(lambda d: d.update(exam={})),
        "exam-bad-domains": case(lambda d: q0(d).update(category="Layers") or d.update(exam={
            "questions": 1.5, "minutes": 601, "pass": 75, "domains": [
                {"category": "Layers", "weight": 0}, {"category": "Layers", "weight": 101},
                {"category": "Nowhere", "weight": 50, "name": "x"}, "x", {"weight": True}]})),
        "example-elsewhere": case(lambda d: q0(d).update(example="x", multiline=True)),
    }


def _arranged(index, change):
    d = copy.deepcopy(ARRANGE)
    d["questions"] = [d["questions"][index]]
    change(d["questions"][0])
    return d


_LINE = "alt: The line y = x.\ny = x"
MATH = {**copy.deepcopy(BASE), "id": "fixture-math", "questions": [
    {"id": "m1", "type": "command", "prompt": "Solve $`2x + 3 = 11`$.", "accept": ["x = 4"], "match": "math"},
    {"id": "m2", "type": "command", "prompt": "Simplify $`\\frac{2}{4}`$.", "accept": ["1/2"], "match": "math", "form": "simplest", "graph": _LINE},
    {"id": "m3", "type": "command", "prompt": "Pi?", "accept": ["pi"], "match": "math", "tolerance": 0.01, "explanation": "$`\\pi \\approx 3.14`$"},
    {**copy.deepcopy(q0(BASE)), "id": "m4", "graph": _LINE}]}


def valid_cases():
    unicode_deck = copy.deepcopy(BASE)
    unicode_deck.update(id="fixture-unicode", title="Ünïcödé ⚡ deck")
    q0(unicode_deck)["prompt"] = "😀" * 1999 + "?"  # 3999 UTF-16 units: just inside the limit
    return {"minimal": BASE, "full": FULL, "unicode-at-limit": unicode_deck, "commands": COMMANDS, "arrange": ARRANGE, "math": MATH}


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

LAB_AFTER = {"schema": "sparkquill.lab/1", "id": "fixture-after", "title": "Fix it, then check it", "platform": "linux",
             "shell": "bash", "briefing": "The site is down.",
             "objectives": [{"id": "see", "task": "See the problem.", "accept": ["curl web1"], "output": "curl: (7) Failed to connect"},
                            {"id": "fix", "task": "Fix it.", "accept": ["systemctl start nginx"], "explanation": "Silent when it works."},
                            {"id": "check", "task": "Check the fix.", "accept": ["curl web1", "curl -s web1"], "after": "fix", "output": "<h1>Hi</h1>"}]}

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
                          "output": "'ADA!'"},
                         {"id": "twice", "task": "Write twice(n).", "accept": ["def twice(n):\n    return n * 2"], "match": "code",
                          "explanation": "Printed nothing: it's only defined."}],
          "commands": [{"accept": ["name"], "match": "code", "output": "'ada!'"}]}

LAB_CS = {"schema": "sparkquill.lab/1", "id": "fixture-csharp", "title": "C# fixture", "platform": "any",
          "shell": "csharp", "briefing": "Use csi.",
          "objectives": [{"id": "sum", "task": "Sum the array.", "accept": ["nums.Sum()"], "match": "code",
                          "output": "10"}]}

LAB_RS = {"schema": "sparkquill.lab/1", "id": "fixture-rust", "title": "Rust fixture", "platform": "any",
          "shell": "rust", "briefing": "Use evcxr.",
          "objectives": [{"id": "vec", "task": "Make a vector.", "accept": ["let v = vec![1, 2, 3];"],
                          "match": "code"}]}

LAB_JS = {"schema": "sparkquill.lab/1", "id": "fixture-javascript", "title": "JavaScript fixture", "platform": "any",
          "shell": "javascript", "briefing": "Use node.",
          "objectives": [{"id": "big", "task": "Filter.", "accept": ["nums.filter(n => n > 1)"], "match": "code", "output": "[ 2, 3 ]"},
                         {"id": "fn", "task": "Write a function.", "accept": ["function hi(name) {\n  return 'hi ' + name\n}"], "match": "code",
                          "output": "undefined"}]}

LAB_GO = {"schema": "sparkquill.lab/1", "id": "fixture-go", "title": "Go fixture", "platform": "any",
          "shell": "go", "briefing": "Use gore.",
          "objectives": [{"id": "len", "task": "Count them.", "accept": ["len(nums)"], "match": "code", "output": "3"},
                         {"id": "fn", "task": "Write a function.", "accept": ["func double(n int) int {\n\treturn n * 2\n}"], "match": "code",
                          "explanation": "It prints nothing."}]}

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


def _log(n):
    return "\n".join(f"Dec 20 03:1{i}:0{i} web01 sshd[{300 + i}]: " + (
        f"Failed password for root from 198.51.100.7 port 4000{i} ssh2" if i % 3 else
        f"Accepted publickey for ada from 10.0.0.{i} port 5000{i} ssh2") for i in range(n))


#: A lab with files in bash; the zsh one is the same disk on a Mac.
LAB_FILES = {"schema": "sparkquill.lab/1", "id": "fixture-files", "title": "Files fixture", "platform": "linux",
             "shell": "bash", "user": "ada", "host": "web01", "briefing": "Look around.",
             "objectives": [{"id": "log", "task": "Read the log.", "accept": ["cat /var/log/auth.log"]},
                            {"id": "go", "task": "Go to the log folder.", "accept": ["cd /var/log"]},
                            {"id": "count", "task": "Count the failures.", "accept": ["grep -c Failed auth.log"],
                             "in": "/var/log", "explanation": "Six."},
                            {"id": "note", "task": "Read your notes.", "accept": ["cat notes.txt"]},
                            {"id": "ada", "task": "Count the lines with ada.", "accept": ["grep -c ada /var/log/auth.log", "grep ada /var/log/auth.log | wc -l"]}],
             "commands": [{"accept": ["uptime"], "output": "up 3 days"}, {"accept": ["cd /srv/www"], "cwd": "/srv/www"}],
             "files": [{"path": "/home/ada/notes.txt", "content": "TODO\n- read auth.log\n- call Bob", "modified": "2026-12-20 12:01"},
                       {"path": "/home/ada/.bashrc", "content": "alias ll='ls -alF'"},
                       {"path": "/home/ada/README", "content": "read me"},
                       {"path": "/home/ada/data/users.csv", "content": "id,name,city\n1,Ada,Leeds\n2,Bob,York\n10,cy,Leeds\n2,Bob,York"},
                       {"path": "/home/ada/data/nums", "content": "10\n9\n-3\n9\n2.5\nabc\n100"},
                       {"path": "/home/ada/data/empty", "content": ""},
                       {"path": "/home/ada/my file.txt", "content": "spaced"},
                       {"path": "/home/ada/run.sh", "content": "#!/bin/bash\necho hi", "mode": "755"},
                       {"path": "/home/ada/photo.jpg", "size": 2457600, "modified": "2026-11-02 07:05"},
                       {"path": "/home/ada/Zoo", "content": "\u00e9 \u00fc \U0001f525"}, {"path": "/home/ada/zoo", "content": "1"},
                       {"path": "/var/log/auth.log", "content": _log(9), "owner": "root:adm", "modified": "2026-12-20 03:18"},
                       {"path": "/var/log/old/auth.log.1", "content": "Dec 13 01:00:00 web01 sshd[9]: Failed password for bob"},
                       {"path": "/etc/shadow", "content": "root:*:19000:0:99999:7:::", "owner": "root:shadow", "mode": "640"},
                       {"path": "/root", "dir": True, "mode": "700"}, {"path": "/root/key", "content": "secret", "mode": "600"},
                       {"path": "/usr/bin/passwd", "size": 64152, "mode": "4755"},
                       {"path": "/tmp", "dir": True, "mode": "1777"}]}
LAB_FILES_MAC = {**copy.deepcopy(LAB_FILES), "id": "fixture-files-mac", "platform": "macos", "shell": "zsh",
                 "files": [{**f, "path": f["path"].replace("/home/", "/Users/"),
                            **({"owner": f["owner"].split(":")[0]} if "owner" in f else {})} for f in LAB_FILES["files"]]}
LAB_FILES_CMD = {"schema": "sparkquill.lab/1", "id": "fixture-files-cmd", "title": "Files on Windows", "platform": "windows",
                 "shell": "cmd", "user": "jdoe", "host": "WS-042", "briefing": "Look around.",
                 "objectives": [{"id": "read", "task": "Read the log.", "accept": ["type C:\\Logs\\app.log"]},
                                {"id": "go", "task": "Go to the logs.", "accept": ["cd C:\\Logs"]},
                                {"id": "note", "task": "Read your notes.", "accept": ["type notes.txt"]},
                                {"id": "hits", "task": "Find ERROR.", "in": "C:\\Logs", "accept": ["findstr ERROR app.log", "dir /b *.zip", "find /c \"ERROR\" app.log", "type app.log | find /c \"ERROR\""]}],
                 "files": [{"path": "C:\\Logs\\app.log", "content": "08:40 INFO  started\n08:41 ERROR timeout\n08:45 INFO  ok\n08:52 error again",
                            "modified": "2026-12-20 08:59"},
                           {"path": "C:\\Logs\\app.log.1", "content": "old ERROR", "modified": "2026-12-19 23:12"},
                           {"path": "C:\\Logs\\Archive\\my notes.txt", "content": "10.0.0.1 is db01\n10x0y0z1 is not"},
                           {"path": "C:\\Logs\\dump.bin", "size": 412672}, {"path": "C:\\Logs\\secret.txt", "content": "hidden", "hidden": True},
                           {"path": "C:\\Users\\jdoe\\notes.txt", "content": "- look in C:\\Logs"},
                           {"path": "C:\\Users\\jdoe\\Desktop", "dir": True}]}
LAB_FILES_PS = {**copy.deepcopy(LAB_FILES_CMD), "id": "fixture-files-ps", "shell": "powershell",
                "objectives": [{"id": "read", "task": "Read the log.", "accept": ["Get-Content C:\\Logs\\app.log", "cat C:\\Logs\\app.log"]},
                               {"id": "go", "task": "Go to the logs.", "accept": ["cd C:\\Logs"]},
                               {"id": "note", "task": "Read your notes.", "accept": ["cat notes.txt", "sls nothing notes.txt", "sls nothing notes.txt | measure", "gc notes.txt | sls nothing | measure"]}]}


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
        "files-not-array": case(lambda d: d.update(files={"a": 1})),
        "files-too-many": case(lambda d: d.update(files=[{"path": f"/f{i}"} for i in range(201)])),
        "files-in-a-console": case(lambda d: d.update(platform="any", shell="python", files=[{"path": "/a"}])),
        "files-bad-fields": case(lambda d: d.update(files=[
            "x", {"path": "relative.txt"}, {"path": "/a/../b"}, {"path": "/a/"}, {"path": "/caf\u00e9"}, {"content": "x"},
            {"path": "/d", "dir": False}, {"path": "/e", "dir": True, "content": "x", "size": 3},
            {"path": "/f", "content": "x", "size": 3}, {"path": "/g", "size": -1}, {"path": "/h", "size": "3"},
            {"path": "/i", "modified": "2026-13-01 09:00"}, {"path": "/j", "owner": "Root", "mode": "rwx", "hidden": True},
            {"path": "/k", "content": 5, "colour": "red"}])),
        "files-clash": case(lambda d: d.update(files=[{"path": "/a", "content": "x"}, {"path": "/a"}, {"path": "/a/b"},
                                                      {"path": "/A"}])),
        "files-bad-windows": case(lambda d: d.update(platform="windows", shell="cmd", files=[
            {"path": "/etc/passwd"}, {"path": "C:\\a?b"}, {"path": "c:\\x"}, {"path": "C:\\dot."}, {"path": "C:\\Logs\\a", "owner": "root", "mode": "644"},
            {"path": "C:\\logs\\A"}, {"path": "C:\\h", "hidden": "yes"}])),
        "after-bad": case(lambda d: (lab0(d).update(after="ps"), d["objectives"].extend(
            {"id": f"o{i}", "task": "x", "accept": ["x"], "after": a} for i, a in enumerate(["later", "", 3, "o4", "ps"]))) and None),
        "config-not-ios": case(lambda d: d.update(config="hostname R1")),
        "config-bad": case(lambda d: d.update(platform="cisco", shell="ios", config="hostname R1\n bogus\nfoo bar\nint g0/1\n ip address 1.2.3\n shutdown")),
        "config-blank": case(lambda d: d.update(platform="cisco", shell="ios", config="  ")),
        "section-bad": case(lambda d: (d.update(platform="cisco", shell="ios", config="hostname R1"), lab0(d).update(section="ip route")) and None),
        "section-without-config": case(lambda d: lab0(d).update(section="router ospf 1")),
        "briefing-blank": case(lambda d: d.update(briefing="   ")),
    }


LAB_IOS_CONFIG = {
    "schema": "sparkquill.lab/1", "id": "fixture-ios-config", "title": "Cisco IOS with a configuration", "platform": "cisco",
    "shell": "ios", "host": "R1", "cwd": "#", "briefing": "Configure the router.",
    "config": ("version 15.9\nhostname R1\n!\nno ip domain lookup\nvlan 10\n name STAFF\ninterface GigabitEthernet0/1\n no ip address\n shutdown\n"
               "interface GigabitEthernet0/0\n ip address 10.0.0.1 255.255.255.0\n!\nline con 0\n logging synchronous\nline vty 0 4\n login\nend"),
    "objectives": [
        {"id": "ip", "task": "Address g0/1.", "accept": ["ip address 203.0.113.2 255.255.255.252"], "match": "abbrev",
         "in": "(config-if)#", "section": "interface g0/1"},
        {"id": "up", "task": "Turn it on.", "accept": ["no shutdown"], "match": "abbrev", "in": "(config-if)#",
         "section": "interface g0/1", "output": "%LINK-3-UPDOWN: Interface GigabitEthernet0/1, changed state to up"},
        {"id": "passive", "task": "Keep hellos off g0/0.", "accept": ["passive-interface GigabitEthernet0/0"], "match": "abbrev", "in": "(config-router)#"},
        {"id": "check", "task": "Show the router section.", "accept": ["show running-config | section router"], "match": "abbrev", "in": "#"},
        {"id": "save", "task": "Save.", "accept": ["copy running-config startup-config", "write memory"], "match": "abbrev", "in": "#"}],
    "commands": [{"accept": ["ip address 10.0.0.9 255.255.255.0"], "match": "abbrev", "in": "(config-if)#",
                  "output": "% 10.0.0.0 overlaps with GigabitEthernet0/0"}]}


def ios_config_cases() -> dict:
    """What sparkquill.iosconf makes of a line for every command it knows, typed in full, shortened and undone."""
    values = {"<word>": "NAME", "<num>": "7", "<ip>": "192.0.2.1", "<area>": "0", "<v6>": "2001:db8:1::1/64", "<mac>": "0050.56AB.cd01",
              "<if>": "gi 0/1", "<ifs>": "f0/1 - 3 , g0/2", "<vlans>": "10,20-22", "<line>": "Some more text", "<rest>": "metric 5",
              "<secret>": "Sp4rk", "<banner>": "#Keep out#"}
    lines = []
    for kind, rows in iosconf.GRAMMAR.items():
        for row in rows:
            words = [w for w in re.sub(r"\|(?![^(]*\))", " ", row.split(" = ")[0].split(" > ")[0]).split()]
            full = [values.get(w, w.strip("()").split("|")[-1]) for w in words]
            short = [v if w[0] == "<" else v[:4] for w, v in zip(words, full)]
            lines += [[kind, " ".join(full)], [kind, " ".join(short)]]
    lines += [["interface", t] for t in ("ip address 192.0.2.256 255.0.0.0", "ip", "ip address", "switchport mode dynamic desirable", "shut down")]
    lines += [["global", t] for t in ("int Vlan10", "int vl 10", "int l0", "int g0/0.10", "int nu0", "int range f0/9-3", "int range f0/1", "vlan ten",
                                      "line vty 0 15", "banner motd #oops", "enable secret 5 $1$x", "username ada secret 0 x", "ip route 0.0.0.0 0.0.0.0 null0 250", "")]
    read = []
    for kind, line in lines:
        found = iosconf.understand(kind, line)
        read.append({"kind": kind, "line": line, "result": found and {"text": found.text, "key": found.key, "order": found.order, "opens": found.opens}})
    start = LAB_IOS_CONFIG["config"]
    config = iosconf.IosConfig(start)
    heads: list[str] = []
    steps = []
    for typed in IOS_CONFIG_LINES:
        done = config.apply(typed, heads)
        heads = done[1] if done else heads
        steps.append({"typed": typed, "result": done and {"opened": done[0], "heads": done[1], "isGlobal": done[2]}, "text": config.text(everything=True)})
    shows = [{"typed": t, "output": config.show(t)} for t in IOS_CONFIG_SHOWS]
    return {"read": read, "start": start, "steps": steps, "shows": shows, "plain": config.text(),
            "heads": [{"line": t, "heads": iosconf.section_heads(t)} for t in ("int range g0/1 - 3", "vlan 5,7-8", "line vty 0 4", "ip route 1.1.1.1", "foo", "")]}


IOS_CONFIG_LINES = [
    "int gi 0/1", "ip add 203.0.113.2 255.255.255.252", "no sh", "ip nat out", "int g0/0", "ip nat inside", "ip nat outside", "ip nat inside",
    "ip add 10.0.9.1 255.255.255.0 secondary", "access-list 1 permit 10.0.0.0 0.0.0.255", "access-list 1 deny any", "ip nat ins so li 1 int g0/1 over",
    "ip nat inside source static 10.0.0.5 203.0.113.9", "router bgp 65010", "nei 203.0.113.1 remote-as 64500", "nei 198.51.100.1 rem 64501",
    "nei 203.0.113.1 route-map IN in", "nei 203.0.113.1 route-map OUT out", "nei 203.0.113.1 route-map IN2 in", "network 192.0.2.0 mask 255.255.255.0",
    "no nei 198.51.100.1", "bogus", "ip prefix-list P permit 10.0.0.0/8", "ip prefix-list P seq 12 deny 11.0.0.0/8", "ip prefix-list P permit 0.0.0.0/0 le 32",
    "ip domain-look", "ip domain-name lab.example", "line vty 0 15", "login local", "exec-t 5 0", "exec-t 10 0", "transport input ssh", "route-map X", "set local 200",
    "route-map X deny 20", "match ip add 1", "int lo0", "ip ad 1.1.1.1 255.255.255.255", "no ip ad", "int lo 10", "int g0/7", "router ospf 1", "passive default",
    "no passive g0/0", "no passive-interface g0/0", "network 10.0.0.0 0.0.0.255 area 0", "network 10.0.0.0 0.0.0.255 area 1", "no network 10.0.0.0 0.0.0.255 area 1",
    "default-information originate", "router eigrp 100", "passive g0/1", "no passive g0/1", "redistribute ospf 1 metric 1 2 3 4 5", "redistribute ospf 1 metric 9 2 3 4 5",
    "no redistribute ospf 1", "eigrp router-id 1.1.1.1", "int range g0/0 - 1", "description Both", "switchport port-security maximum 2", "switchport port-security maximum 1",
    "channel-group 1 mode active", "int po1", "switchport mode trunk", "no switchport mode trunk", "no int lo10", "no int g0/0", "no router bgp 65010", "vlan 20,30-31", "name LAB", "no vlan 30",
    "ip access-list extended WEB", "permit tcp any any eq 443", "deny ip any any", "no deny ip any any", "int g0/0.10", "enc dot1q 10", "ena sec foo", "banner motd #Keep out#",
    "ipv6 unicast-routing", "ipv6 route ::/0 2001:db8::1", "ipv6 router ospf 1", "router-id 1.1.1.1", "int g0/1", "ipv6 address 2001:db8:1::1/64", "ipv6 address fe80::1 link-local", "ipv6 ospf 1 area 0",
    "no spanning-tree vlan 1", "spanning-tree vlan 10 root primary", "vtp mode server", "hostname Edge-1", "no", "no bogus", "interface",
]
IOS_CONFIG_SHOWS = ["show running-config", "sh run", "sh run int g0/1", "sh run int g 0/9", "sh run int", "sh run | s ospf|access", "sh run | i ^ip", "sh run | include 0$",
                    "sh run | b router", "sh run | begin nope", "sh run | ex ^ ", "sh run | sec ^router ospf 1$", "sh run |", "sh run | nope x", "sh ver", "show run all", "sh"]


def valid_lab_cases():
    return {"minimal": LAB_BASE, "after": LAB_AFTER, "bash": LAB_BASH, "zsh": LAB_ZSH, "cmd": LAB_CMD, "powershell": LAB_PS,
            "python": LAB_PY, "csharp": LAB_CS, "rust": LAB_RS, "javascript": LAB_JS, "go": LAB_GO, "ios": LAB_IOS, "ios-config": LAB_IOS_CONFIG,
            "files": LAB_FILES, "files-mac": LAB_FILES_MAC, "files-cmd": LAB_FILES_CMD, "files-ps": LAB_FILES_PS}


#: Lines typed into each fixture lab. lab-sim.json records Python's replies, prompts and progress.
SIM_SCRIPTS = {
    "after": ["curl -s web1", "curl web1", "curl web1", "hint", "systemctl start nginx", "curl web1", "curl web1", "tasks"],
    "bash": ["", "whoami", "ps", "ps aux", "ps aux", "ss -tulpn", "ss -tlnp", "SS -TLNP", "foo --bar", "|| x",
             "help", "tasks", "hint", "HINT", "history", "clear", "cd /tmp", "cd", "cd /var/log",
             "grep -c \"failed password\" auth.log", "ls", "cd /tmp", "ls", "cd /var/log", "ls", "tasks", "hint",
             "exit"],
    "zsh": ["sw_vers", "cd /", "nmap", "ls ~/Library/LaunchAgents", "Clear-Host"],
    "cmd": ["dir", "cd C:\\Windows", "TASKLIST", "cls", "exit"],
    "powershell": ["Get-ChildItem", "gps", "get-service|where-object {$_.status -eq 'running'}", "Exit"],
    "python": ["def twice(n):\n    return n*2", "def twice(n):\nreturn n * 2", "def twice(n):\n  return n * 2", "def other():\n    pass", "name", "len( name )", "print(name)", "spam(1)", "'x' * 3", "_private", "help", "name.upper()"],
    "csharp": ["Console.WriteLine(1)", "nums.Sum()", "Nums.Sum()", "@x", "tasks"],
    "rust": ["println!(\"hi\")", "foo", "let v=vec![1,2,3];", "exit"],
    "javascript": ["nums.filter((n) => n > 1);", "Foo.bar", "console.log(1)", "[1]", "function hi(name) { return \"hi \" + name; }", ".exit"],
    "go": ["len( nums );", "foo", "fmt.Println(1)", "func double(n int) int {\nreturn n*2;\n}", ":q"],
    "ios": ["show ip int brief", "sh ver", "foo", "en", "show ip int br", "disable", "enable", "conf t", "sh run",
            "do sh ip int br", "hostname Edge-1", "int g0/0", "ip add 192.0.2.1 255.255.255.0", "no shut",
            "bogus words", "do show version", "router ospf 1", "exit", "line con 0", "end", "configure terminal",
            "interface range g0/1 - 2", "exit", "vlan 10", "ip dhcp pool LAN", "exit", "route-map OUT permit 10", "tacacs server T1", "end", "disable", "logout"],
    "ios-config": ["show startup-config", "sh run | s router", "conf t", "int g0/9", "int g0/0", "ip address 203.0.113.2 255.255.255.252", "no shut", "ip add 10.0.0.9 255.255.255.0",
                   "do sh run int g0/0", "int gi 0/1", "ip  add 203.0.113.2 255.255.255.252", "no shut", "router ospf 1", "passive g 0/0", "network 10.0.0.0 0.0.0.255 area 0", "nonsense here",
                   "hostname Edge", "exit", "sh run | sec router", "show running-config", "sh start", "wr", "show startup-config", "conf t", "int range g0/0 - 1", "desc Both", "exit", "vlan 20", "end",
                   "sh run | i desc", "copy run start", "sh run | i nope", "conf t", "ip access-list ext IN", "20 deny ip any any", "5 permit udp any any eq 67",
                   "do sh run | sec access-list", "remark last", "do sh run | sec access-list", "tacacs server T1", "address ipv4 10.0.0.5", "do sh run | sec tacacs"],
}

_UNIX_LINES = """
cd /var/log ¦ cat notes.txt ¦ grep -c ADA /var/log/auth.log ¦ grep ADA /var/log/auth.log | wc -l ¦ grep ada /var/log/auth.log | wc -l ¦ cd ¦ cat ./notes.txt
ls ¦ ls -l ¦ ls -la ¦ ls -lah ¦ ls -A ¦ ls -F ¦ ls -1 ¦ ls -lt ¦ ls -lSr ¦ ls -a data /var/log ¦ ls data notes.txt nope ¦ ls -ld data ¦ ls *.txt ¦ ls -l /usr/bin
ls /root ¦ sudo ls -l /root ¦ ls -l / ¦ ls | wc -l ¦ ls --bogus ¦ ls -Z ¦ cat notes.txt ¦ cat -n notes.txt README ¦ cat nope notes.txt ¦ cat data
cat "my file.txt" ¦ cat my\\ file.txt ¦ cat 'my file.txt' $HOME/README ¦ cat $SHELL ¦ cat /etc/shadow ¦ sudo cat /etc/shadow ¦ cat photo.jpg ¦ cat notes.txt/
cat < notes.txt ¦ cat notes.txt > x ¦ cat notes.txt; ls ¦ cat ¦ cat "open ¦ cat Zoo ¦ less notes.txt ¦ more README ¦ head -n 2 /var/log/auth.log
tail -3 /var/log/auth.log ¦ tail -n +8 /var/log/auth.log ¦ head notes.txt README ¦ head data ¦ head -n x README ¦ tail -f notes.txt
wc notes.txt ¦ wc -l notes.txt README ¦ wc -c Zoo ¦ wc data notes.txt ¦ cat notes.txt | wc ¦ cat notes.txt | wc -w ¦ wc nope
grep Failed /var/log/auth.log ¦ grep -c Failed /var/log/auth.log ¦ grep -i FAILED /var/log/auth.log | wc -l ¦ grep -vn Failed /var/log/auth.log
grep -rn Failed /var/log ¦ grep -rl Failed /var ¦ grep -r TODO ¦ grep -r root /etc ¦ grep -r root /etc 2>/dev/null ¦ grep -w Bob data/users.csv notes.txt
grep -oE '([0-9]{1,3}\\.){3}[0-9]{1,3}' /var/log/auth.log | sort | uniq -c | sort -rn ¦ grep 'Ada\\|cy' data/users.csv ¦ grep -E 'Ada|cy' data/users.csv
grep '^2,' data/users.csv ¦ grep 'Leeds$' data/users.csv ¦ grep -A1 Accepted /var/log/auth.log ¦ grep -n -C 1 40004 /var/log/auth.log ¦ grep -m1 Failed /var/log/auth.log
grep x nope data ¦ grep -h Failed /var/log/auth.log /var/log/old/auth.log.1 ¦ grep -F '[301]' /var/log/auth.log ¦ grep '\\[30[1-3]\\]' /var/log/auth.log
grep '[[:upper:]]o' notes.txt ¦ grep '*' notes.txt ¦ grep -E '(a+)+b' notes.txt ¦ grep -P '\\d' notes.txt ¦ grep '\\bcall\\b' notes.txt ¦ grep -c "" notes.txt ¦ grep
sort data/nums ¦ sort -n data/nums ¦ sort -rn data/nums ¦ sort -nu data/nums ¦ sort -u data/users.csv ¦ sort data/users.csv | uniq -c ¦ sort data/users.csv | uniq -d
cut -d, -f2 data/users.csv ¦ cut -d , -f 1,3 data/users.csv ¦ cut -c1-3 data/users.csv ¦ cut -f2- -d: data/users.csv ¦ cut data/nums
awk '{print $1}' /var/log/auth.log ¦ awk '{print $1, $NF}' /var/log/auth.log ¦ awk -F, '{print $2}' data/users.csv ¦ awk -F, '{print $3 $1}' data/users.csv ¦ awk 'NR==1' notes.txt
find . -name '*.txt' ¦ find /var/log ¦ find . -type d ¦ find / -perm -4000 ¦ find / -perm -4000 2>/dev/null ¦ find . -maxdepth 1 -type f ¦ find . -size +1M ¦ find nope ¦ find . -mtime -1 ¦ find / -user ada -name 'n*'
file notes.txt data run.sh data/empty Zoo nope ¦ file photo.jpg ¦ echo hello   world ¦ echo "$HOME" ¦ echo '$HOME' done ¦ echo $(id) ¦ pwd ¦ whoami ¦ sudo whoami ¦ hostname
cd nope ¦ cd notes.txt ¦ cd /root ¦ cd data ¦ pwd ¦ cat users.csv | head -1 ¦ cd .. ¦ cd ../../var/log/old ¦ grep -c Failed auth.log ¦ cat ../auth.log ¦ cd ¦ cd /var//log/./ ¦ grep -c Failed ./auth.log ¦ cat ~/README ¦ wc ~/README ¦ cat ~/nope "~/README" a~ ¦ cat ~bob/x ¦ ls ~
cd - ¦ cd /srv/www ¦ ls ¦ ls -la ¦ man ls ¦ ls --help ¦ man nope ¦ man 5 crontab ¦ help cd ¦ man uptime ¦ man ¦ less ¦ uptime ¦ tree ¦ nonsense
"""
_CMD_LINES = """
cd C:\\Logs ¦ type notes.txt ¦ findstr error app.log ¦ find /c "Error" app.log ¦ type app.log | find /c "Error" ¦ dir /b *.zip ¦ findstr ERROR app.log ¦ cd C:\\Users\\jdoe ¦ type .\\notes.txt
dir ¦ dir /a ¦ DIR C:\\Logs ¦ dir C:\\Logs /a ¦ dir C:\\Logs\\*.log ¦ dir /b C:\\Logs ¦ dir /s /b C:\\Logs ¦ dir /s C:\\Logs ¦ dir /ad C:\\Logs ¦ dir /ah C:\\Logs ¦ dir nope ¦ dir C:\\nope\\x ¦ dir /o:d ¦ dir C:\\
type notes.txt ¦ type nope ¦ type C:\\Logs ¦ type C:\\Logs\\dump.bin ¦ type C:\\Logs\\*.txt ¦ more notes.txt ¦ type notes.txt | more ¦ type
cd ¦ cd C:\\Logs ¦ cd ¦ type app.log ¦ type .\\app.log ¦ type app.log app.log.1 ¦ findstr ERROR app.log ¦ findstr /i error app.log ¦ findstr /n /i "error ok" app.log ¦ findstr /c:"INFO  ok" app.log
findstr /i error app* ¦ findstr /m ERROR *.log ¦ findstr /v INFO app.log ¦ findstr 10.0.0.1 "Archive\\my notes.txt" ¦ findstr 10\\.0\\.0\\.1 "Archive\\my notes.txt" ¦ findstr /s x * ¦ findstr x nope ¦ type app.log | findstr /i error
find "ERROR" app.log ¦ find /c /i "error" app.log ¦ find ERROR app.log ¦ find /n "INFO" app.log ¦ find "x" nope ¦ type app.log | find /c "INFO"
cd archive ¦ type "my notes.txt" ¦ cd .. ¦ cd.. ¦ cd\\ ¦ cd /d C:\\users\\JDOE ¦ cd nope ¦ cd notes.txt ¦ cd D:\\ ¦ cd %userprofile% ¦ echo %username% on %computername% ¦ echo %nothing% ¦ echo a & b ¦ echo
dir /? ¦ help type ¦ help nope ¦ sc /? ¦ cd "C:\\Logs\\Archive" ¦ nonsense ¦ tree
"""
_PS_LINES = """
cd C:\\Logs ¦ cat notes.txt ¦ cd ~ ¦ sls nothing notes.txt ¦ sls nothing notes.txt | measure ¦ gc notes.txt | sls nothing | measure ¦ cat .\\notes.txt
ls ¦ Get-ChildItem C:\\Logs ¦ gci C:\\Logs -Force ¦ gci C:\\Logs -Hidden ¦ gci C:\\Logs *.log ¦ gci C:\\Logs\\*.log ¦ gci C:\\Logs -Recurse ¦ gci C:\\Logs -r -Filter *.txt ¦ gci C:\\Logs -Directory ¦ gci C:\\Logs -File -Name ¦ gci nope ¦ gci -F
pwd ¦ cd C:\\Logs ¦ cd nope ¦ cd app.log ¦ cat .\\app.log ¦ gc app.log -Tail 2 ¦ gc app.log -TotalCount 1 ¦ gc app.log -Head x ¦ gc nope ¦ gc Archive ¦ gc dump.bin ¦ gc app.log, app.log.1 ¦ gc 'Archive\\my notes.txt' ¦ gc "$env:USERPROFILE\\notes.txt"
Select-String ERROR app.log ¦ sls -Path *.log* -Pattern error ¦ sls ERROR app.log -CaseSensitive ¦ sls '\\d+:4\\d' app.log ¦ sls 10.0.0.1 'Archive\\my notes.txt' -SimpleMatch ¦ sls -NotMatch INFO app.log ¦ sls '(' app.log ¦ sls x nope
gc app.log | sls error ¦ gc app.log | sls error | measure ¦ gc app.log | Measure-Object -Line ¦ gci -r | sls ERROR ¦ gci | sort Length -Descending ¦ gci | Sort-Object LastWriteTime | select -First 1 ¦ gci | select -Last 2 -Skip 1 ¦ gci | where Length -gt 5
gc app.log | sort ¦ gc app.log | sort -Descending -Unique ¦ gci | measure ¦ Test-Path app.log ¦ test-path nope ¦ echo hello 'big world' ¦ (gc app.log).Count ¦ gc app.log > x ¦ cd ~ ¦ cd C:\\ ¦ cd ¦ cd ..\\..\\logs\\archive
Get-Help Get-ChildItem ¦ help sls -Examples ¦ man ls ¦ Get-Content -? ¦ Get-Help nope ¦ Get-Help Set-Acl ¦ gsv ¦ Get-Thing
"""


def _script(text):
    """The commands in a block of text: one on each line, or several with ¦ between them."""
    return [c for line in text.strip().split("\n") for c in line.split(" ¦ ")]


SIM_SCRIPTS |= {"files": _script(_UNIX_LINES), "files-mac": _script(_UNIX_LINES), "files-cmd": _script(_CMD_LINES), "files-ps": _script(_PS_LINES)}

#: What Tab does: (lab, lines typed first, the line when Tab is pressed).
TAB_CASES = [
    *[("files", (), t) for t in ("", "c", "ca", "cat", "cat ", "cat n", "cat no", "cat my", "cat 'my", "cat \"my f", "cat my\\ f", "ls /v", "ls /var/l",
                                 "cd d", "cd n", "cat .", "cat .b", "cat Z", "cat nope", "sudo ca", "cat notes.txt | gr", "ls ~", "ls /root/", "upt", "cd /srv/", "ls da")],
    *[("files-mac", (), t) for t in ("cat z", "launchc", "ls /Users/a")],
    *[("files-cmd", (), t) for t in ("ty", "TYPE N", "type C:\\Logs\\", "type C:\\Logs\\app", "cd d", "type C:\\Logs\\Archive\\m", "dir c:\\l", "find")],
    *[("files-ps", ("cd C:\\Logs",), t) for t in ("get-c", "Get-Chi", "gc a", "gc app.log | sel", "cat Archive\\", "cd a", "gc 'arch", "zz")],
    *[("ios", ("en", *more), t) for more, t in (((), "sh"), ((), "sho"), ((), "do sh"), (("conf t",), "do sho"), (("conf t",), "int"), ((), "show ip"), ((), ""))],
    ("bash", (), "ls /v"), ("bash", (), "whoa"), ("python", (), "pri"), ("powershell", (), "Get-P"),
]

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
    ("speedrun", 1, False, "2026-12-31"),
    ("speedrun", 16, True, "2027-01-01"),
    ("speedrun", 0, False, "2027-01-02"),
    ("topics", {"ccna/1.1": 1, "ceh/module-03": 2}),
    ("topics", {"ccna/1.1": 3, "ceh/module-03": 1, "ccna/1.2": 1}),
    ("topics", {"ccna/1.1": 2}),
    ("topics", {f"ccna/{n}.1": 2 for n in range(2, 12)}),
    ("achievements", {"kql-hunting/spray-spotter": 15}, "2027-01-02"),
    ("achievements", {"kql-hunting/spray-spotter": 15, "labs/first-shell": 40, "labs/way-in": 1000}, "2027-01-03"),
    ("achievements", {}, "2027-01-04"),
]
GAMIFY_PROFILES = [
    None, "junk", {"version": 2, "xp": 50},
    {"version": 1, "xp": -4, "cleared": ["a", "a", 3, ""], "shells": "bash", "quizzes": 2.5,
     "streak": {"days": 2, "best": 1, "last": "2026-02-30"}, "badges": ["flawless", "made-up", "first-root"],
     "lessons": ["docs/getting-started", "Bad/Key", "no-slash", "docs/getting-started", 7],
     "topics": {"ccna/1.1": 2, "ccna/1.2": 4, "ccna/1.3": True, "ccna": 1, "CCNA/1.4": 1, "ccna/1.5": 0, "ceh/module-03": 3},
     "achievements": {"labs/a": "2026-12-20", "labs/b": "2026-02-30", "no-slash": "2026-12-20", "labs/c": True, "Labs/d": "2026-12-20"},
     "actions": ["one", "one", 2]},
    {"version": 1, "xp": 6100, "streak": {"days": 9, "best": 9, "last": "2026-W51-1"}},
]


_P = {"version": 1, "xp": 120, "cleared": ["bash-basics"], "shells": ["bash"], "platforms": ["linux"], "quizzes": 3,
      "streak": {"days": 2, "best": 4, "last": "2026-12-20"}, "badges": ["first-root"], "lessons": ["sentinel/s01-a"],
      "topics": {"ccna/1.1": 2, "ccna/1.2": 1}, "achievements": {"labs/a": "2026-12-20", "labs/b": "2026-12-19"}, "actions": ["one"]}
GAMIFY_MERGES = [
    (None, None),
    (_P, None),
    (None, _P),
    (_P, {"version": 1, "xp": 300, "cleared": ["bash-basics", "ps-basics"], "shells": ["powershell"], "platforms": [],
          "quizzes": 1, "streak": {"days": 5, "best": 5, "last": "2026-12-22"}, "badges": ["first-root", "bookworm"],
          "lessons": ["docs/start", "sentinel/s01-a"], "topics": {"ccna/1.2": 3, "ccna/2.1": 1, "ccna/1.1": 1},
          "achievements": {"labs/a": "2026-12-18", "labs/b": "2026-12-21", "labs/c": "2026-12-22"}, "actions": ["two", "one"]}),
    (_P, {"version": 1, "xp": 10, "streak": {"days": 7, "best": 7, "last": "2026-12-19"}}),
    (_P, {"version": 1, "streak": {"days": 3, "best": 3, "last": "2026-12-20"}}),
    (_P, "junk"),
]


def gamify_fixture() -> dict:
    from sparkquill.gamify import (merge_profiles, new_profile, normalise_profile, rank, record_achievements, record_lab, record_lesson,
                                   record_quiz, record_speedrun, record_topics, streak_days)
    profile = new_profile()
    steps = []
    for ev in GAMIFY_EVENTS:
        if ev[0] == "lab":
            _, name, results, seconds, today = ev
            profile, award = record_lab(profile, GAMIFY_LABS[name], results, seconds, today)
        elif ev[0] == "lesson":
            _, key, today = ev
            profile, award = record_lesson(profile, key, today)
        elif ev[0] == "achievements":
            profile, award = record_achievements(profile, *ev[1:])
        elif ev[0] == "topics":
            profile, award = record_topics(profile, ev[1])
        elif ev[0] == "speedrun":
            profile, award = record_speedrun(profile, *ev[1:])
        else:
            _, correct, total, today = ev
            profile, award = record_quiz(profile, correct, total, today)
        steps.append({"event": list(ev), "award": award, "profile": profile})
    return {"labs": GAMIFY_LABS, "steps": steps,
            "normalise": [{"raw": raw, "profile": normalise_profile(raw)} for raw in GAMIFY_PROFILES],
            "streaks": [{"streak": s, "today": t, "days": streak_days({"version": 1, "streak": s}, t)}
                        for s in ({"days": 5, "best": 6, "last": "2026-12-20"}, {"days": 0, "best": 0, "last": None})
                        for t in ("2026-12-19", "2026-12-20", "2026-12-21", "2026-12-22", "junk")],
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


#: Code over several lines: (shell, text) for needs_more, then (typed, accepted, case counts) for same_block.
CODE_MORE = [
    ("python", t) for t in ("x = 1", "def f(x):", "def f(x):\n    return x", "def f(x):\n    return x\n", "x = [1,", "x = [1,\n2]", "print('a:')",
                            "# note:", "x = \"\"\"a", "x = \"\"\"a\n\nb", "x = '''a\nb'''", "if a:  # why", "f('(')", "s = 'it\\'s ('", "", "   ", "d = {'a': 1}")
] + [("csharp", t) for t in ("int F(int x)", "int F(int x) {", "int F(int x) {\n return x; }", "var c = '{';", "var s = \"{\"; // {", "if (a) {\n\n")] + [
    ("rust", t) for t in ("fn f<'a>(x: &'a str) -> &'a str {", "fn f() {\n}", "let c = '{';", "let c = '\\u{41}';", "vec![1,")] + [
    ("javascript", t) for t in ("function f(x) {", "function f(x) {\n}", "`a", "`a\nb`", "`a\\``", "f('(', // (", "x = [\n1]", "const s = \"{\"")] + [
    ("go", t) for t in ("func f() {", "func f() {\n}", "s := `a\\`", "s := `a", "r := '{'", "for {\n\n")] + [
    ("bash", t) for t in ("for f in *.log; do", "for f in *.log\ndo\n echo $f", "for f in *.log; do echo $f; done", "if [ -f x ]; then", "if [ -f x ]; then\necho y\nfi",
                          "while read l; do\n if true; then\n x\n fi", "case $x in", "echo for", "echo 'for x'", "hi() {", "hi() {\n echo hi\n}", "ls |", "true &&",
                          "ls | while read f; do", "echo (", "for i in 1; do\n", "git commit -m 'if'")] + [
    ("powershell", t) for t in ("Get-Process |", "foreach ($f in $a) {", "foreach ($f in $a) {\n $f }", "\"{\"", "'it' # {", "gci | where {")] + [
    ("cmd", "for %f in ("), ("ios", "interface g0/1"), ("zsh", "until false; do")]
CODE_BLOCKS = [
    ("def f(x):\n  return x*2", "def f(x):\n    return x * 2", True), ("def f(x):\nreturn x", "def f(x):\n    return x", True),
    ("for x in a:\n    t += x\n    print(t)", "for x in a:\n    t += x\nprint(t)", True), ("for x in a:\n    t += x  # add\n\nprint( t )", "for x in a:\n    t += x\nprint(t)", True),
    ("def F():\n\tpass", "def f():\n    pass", True), ("def F():\n\tpass", "def f():\n    pass", False), ("x = [1,\n   2]", "x = [1, 2]", True),
    ("s = '#x'  # y", "s = '#x'", True), ("s = 'a  b'", "s = 'a b'", True), ("def f():\n    \"\"\"Hi.\n\n    there\"\"\"\n    return 1", "def f():\n    \"\"\"Hi.\n\n    there\"\"\"\n    return 1", True),
    ("try:\n    x\nexcept E:\ny", "x", True), ("x\n  y", "x", True), ("if a:\n    x\n  y", "x", True), ("async def f():\nx", "x", True), ("class A:\nx", "x", True), ("async with a:\nx", "x", True),
]


def code_cases() -> dict:
    from sparkquill.labcode import indent_problem, needs_more, same_block
    return {"more": [{"shell": s, "text": t, "more": needs_more(s, t)} for s, t in CODE_MORE],
            "blocks": [{"typed": a, "accepted": b, "case": c, "same": same_block(a, b, c), "problem": indent_problem(a)} for a, b, c in CODE_BLOCKS]}


def tab_cases() -> list[dict]:
    out = []
    labs = valid_lab_cases()
    for name, before, line in TAB_CASES:
        lab, _ = check_lab(labs[name])
        session = LabSession.create(lab)
        for typed in before:
            session.run(typed)
        done, choices = session.complete(line)
        out.append({"lab": f"valid/{name}", "before": list(before), "line": line, "result": done, "choices": choices})
    return out


def manuals_js() -> str:
    """web/assets/js/core/labman.js: the pages of sparkquill.labman, for the browser."""
    def pages(table) -> str:
        return "{\n" + "".join(f"  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)},\n" for k, v in table.items()) + "}"
    template = (ROOT.parent.parent / "scripts" / "labman.template.js").read_text(encoding="utf-8")
    for name in ("POSIX_PAGES", "CMD_PAGES", "POWERSHELL_PAGES", "POWERSHELL_SHORT"):
        template = template.replace(f"/*{name}*/", pages(getattr(labman, name)))
    return template


def ios_grammar_js() -> str:
    """web/assets/js/core/iosgrammar.js: the tables of sparkquill.iosconf, for the browser."""
    template = (ROOT.parent.parent / "scripts" / "iosgrammar.template.js").read_text(encoding="utf-8")
    for name in ("GRAMMAR", "DEFAULTS", "INSTEAD", "INTERFACES", "LOGICAL"):
        template = template.replace(f"/*{name}*/", json.dumps(getattr(iosconf, name), indent=2))
    return template


def tags_js() -> str:
    """web/assets/js/core/tags.js: the table of sparkquill.tags, for the browser."""
    def value(v) -> str:
        return "'" + v.replace("'", "\\'") + "'"

    def key(k: str) -> str:
        return k if k.isidentifier() else value(k)
    table = "{\n" + "".join(f"  {key(t)}: {{ {', '.join(f'{k}: {value(v)}' for k, v in about.items())} }},\n"
                            for t, about in tags.TAGS.items()) + "}"
    template = (ROOT.parent.parent / "scripts" / "tags.template.js").read_text(encoding="utf-8")
    return template.replace("/*GROUPS*/", f"[{', '.join(map(value, tags.GROUPS))}]").replace("/*TAGS*/", table)


#: Tag lists that both languages must sort, match and name in the same way.
TAG_CASES = [[], ["networking"], ["ospf", "ccna", "cisco-ios", "routing", "networking"], ["games", "csharp", "my own"],
             ["ccnp", "ccna", "ccna", "switching", "addressing"], ["cybersecurity", "programming", "python"],
             ["constructor", "exam"]]


def tag_cases() -> list[dict]:
    wanted = ["networking", "routing", "ccna", "cisco-ios", "ospf", "programming", "my own", "constructor"]
    return [{"tags": t, "sorted": tags.sort_tags(t), "exams": tags.exam_names(t),
             "about": [tags.describe_tag(x) for x in t], "under": [w for w in wanted if tags.has_tag(t, w)],
             "wanted": wanted} for t in TAG_CASES]


#: Runs of generated questions: (topic, options of generate_questions).
GENERATED_RUNS = [
    ("subnetting", {"count": 12, "seed": 1}),
    ("wildcard", {"count": 8, "seed": 4294967295, "style": "typed"}),
    ("numbers", {"count": 8, "seed": 2026, "style": "choice", "difficulty": "entry"}),
    # Only nine distances exist, so this one has to repeat itself.
    ("routing", {"count": 25, "seed": 7, "difficulty": "entry", "category": "Administrative distance"}),
    ("arithmetic", {"count": 12, "seed": 11}),
    ("equations", {"count": 12, "seed": 12, "style": "typed"}),
    ("quadratics", {"count": 12, "seed": 13, "difficulty": "intermediate"}),
    ("angles", {"count": 14, "seed": 14}),
]


def generated_fixture() -> dict:
    """Generated questions as Python makes them: some of every kind, typed and chosen, and whole runs."""
    questions = [build_question(f"{kind}-{style}-{(i * 2654435761 + n * 97) % 2 ** 32:08x}")
                 for n, (kind, about) in enumerate(KINDS.items()) for style in ("t", "c") if style == "c" or about.typed
                 for i in range(1, 5)]
    return {"questions": questions,
            "runs": [{"topic": topic, "options": options, "ids": [q["id"] for q in generate_questions(topic, **options)]}
                     for topic, options in GENERATED_RUNS]}


def math_catalog_js() -> str:
    """The math tools as data, for the list on the math page."""
    rows = [{"name": t.name, "call": t.call, "topic": t.topic, "about": t.about, "example": t.example, "least": t.least, "most": t.most}
            for t in TOOLS]
    return ("/** The math tools. Written by scripts/make_fixtures.py from src/sparkquill/mathkit/tools.py: change that file instead. */\n"
            f"export const TOOLS = {json.dumps(rows, indent=2, ensure_ascii=False)};\n")


def attempt(work) -> object:
    """What ``work`` gives, or the error it raises, as data."""
    try:
        return work()
    except SparkQuillError as err:
        return {"error": err.code.value, "message": err.message, "hint": err.hint or ""}


MATH_LINES = """
critical(x^3 + y^3 - 3x*y) | critical(x^4 + y^4 - 4x*y) | critical(x*y*(1 - x - y)) | critical(x*y + 8/x + 8/y) | critical(x*e^(-x^2 - y^2)) | critical(x^2 + y^2 + z^2 - x*y + 2z)
critical(x^2) | critical(x + y) | critical(sqrt(x^2 + y^2)) | critical(sin(x) + y^2) | critical(1/(x^2 + y^2 + 1)) | critical(x) | critical(a*b*c*d + g)
secondtest(x^4 + y^4, (0, 0)) | secondtest(-x^4 - y^4, (0, 0)) | secondtest(x^3 - 3x*y^2, (0, 0)) | secondtest(x^2*y^2, (0, 0)) | secondtest(x^2 + y^2 + 3z^2 + x*y, (0, 0, 0)) | secondtest(x*y, (1, 2))
secondtest(-x^2 - y^2 - z^2, (0, 0, 0)) | secondtest(x^2 - y^2 + z^2, (0, 0, 0)) | secondtest(x^4 + y^2 + z^2, (0, 0, 0)) | secondtest(-x^2 - 2y^2, (0, 0)) | secondtest(x^2, 1) | secondtest(5, (0, 0))
closeup(e^x*cos(y), (0, 0)) | closeup(ln(1 + x*y), (1, 1)) | closeup(x + y, (1, 2)) | closeup(x*y*z, (1, 1, 1)) | closeup(1/x, (0, 1))
square(x^2 + 4x*y + 5y^2 - 6y + 3) | square(x^2 + 6x*y + y^2) | square(x^2 - 2x + 3y) | square(-x^2 - y^2 + 4x) | square(x*y) | square(x^3 + y) | square(x*y + y^2 + x)
lagrange(x + 2y, x^2 + y^2 = 5) | lagrange(x*y, x + y = 10) | lagrange(x^2 + y^2, x + 2y = 5) | lagrange(x + y, x*y = 36) | lagrange(x*y*z, x + y + z = 12) | lagrange(x + y + z, x^2 + y^2 + z^2 = 27)
lagrange(z, x^2 + y^2 = 1, x + y + z = 1) | lagrange(x^2 + y^2, x^2 + y^2 = 1) | lagrange(x + y, y^2 = x^3) | lagrange(abs(x) + y, x^2 + y^2 = 1) | lagrange(x + y, x + y = 2, x - y = 0) | lagrange(x*y, x < 2)
lagrange(x*y, 2 = 2) | lagrange(y, x^2 = 0) | lagrange(x + y, x = 1)
within(x*y, x^2 + y^2 <= 2) | within(x + y, x <= 1) | within(x^2 + y^2, x + y >= 2) | within(x^2 - 2x*y + 2y, (0, 0), (3, 2)) | within(x*y - x - y, (0, 0), (4, 0), (0, 4)) | within(sin(x) + y, (0, 0), (3, 1))
within(1/x, (-1, -1), (1, 1)) | within(abs(x) + y^2, (-1, -1), (1, 1)) | within(x*y, (0, 0)) | within(x*y, (0, 0), (1, 1), (2, 2)) | within(x*y, x = 2) | within(x*y*z, (0, 0), (1, 1)) | within(x^2 + y^2 + z^2 - 2x, x^2 + y^2 + z^2 <= 4)
descend(x^2 + 3y^2, (4, 2), 0.1, 40) | descend(x^2 + 3y^2, (4, 2), 1, 100) | descend(x*y, (1, 1), 1/2, 3) | descend(x*y, (1, 1), 0.1, 0) | descend(x*y, (1, a), 0.1, 2)
velocity((cos(t), sin(t), t)) | velocity((cos(t), sin(t), t), pi) | velocity((t^2, t^3)) | velocity((t^2, t^3), 0) | velocity((3t, 3t^2, 2t^3), 1)
velocity((t - sin(t), 1 - cos(t))) | velocity((e^t*cos(t), e^t*sin(t))) | velocity((a*cos(w*t), a*sin(w*t))) | tangentline((t, t^2, t^3), 1) | tangentline((cos(t), sin(t)), pi/2)
tangentline((t^2, t^3), 0) | curvelength((cos(t), sin(t), t), (t, 0, 2pi)) | curvelength((3t, 4t), (t, 0, 2)) | curvelength((t, t^2), (t, 0, 1)) | curvelength((t^2, t^3), (t, 0, 1))
curvelength((3t, 3t^2, 2t^3), (t, 0, 1)) | curvelength((t - sin(t), 1 - cos(t)), (t, 0, 2pi)) | curvelength((cos(t)^3, sin(t)^3), (t, 0, pi/2)) | curvelength((e^t*cos(t), e^t*sin(t)), (t, 0, 1)) | curvelength((e^t, e^(-t), sqrt(2)*t), (t, 0, 1))
curvelength((2cos(t), sin(t)), (t, 0, 2pi)) | curvelength((t, t^2, t^3), (t, 0, 1)) | curvature((t, t^2), 0) | curvature((t, t^2)) | curvature((3cos(t), 3sin(t)))
curvature((cos(t), sin(t), t)) | curvature((2t, 3t + 1)) | curvature((t, t^2, t^3), 0) | curvature((t^2, t^3), 0) | curvature((2cos(t), sin(t)), 0)
motion((0, -10), (3, 20), (0, 2)) | motion((0, 0, -9.81), (5, 0, 12), (0, 0, 1)) | motion((cos(t), 6t), (0, 1), (0, 0)) | motion((0, -g), (a, b), (0, h)) | alongcurve(x*y, (cos(t), sin(t)), (t, 0, pi/2))
alongcurve(1, (3t, 4t), (t, 0, 1)) | alongcurve(x + y, (t, 2t), (t, 0, 1)) | alongcurve(z, (cos(t), sin(t), t), (t, 0, 2pi)) | alongcurve(y, (t, t^2), (t, 0, 1)) | alongcurve(x^2 + y^2, (2cos(t), 2sin(t)), (t, 0, 2pi))
work((-y, x), (cos(t), sin(t)), (t, 0, 2pi)) | work((y, x), (t, t^2), (t, 0, 1)) | work((y, x), (0, 0), (1, 1)) | work((y, -x), (0, 0), (1, 0), (1, 1)) | work((y, -x), (0, 0), (0, 1), (1, 1))
work((-y, x), (0, 0), (1, 0), (1, 1), (0, 1), (0, 0)) | work((-y/(x^2 + y^2), x/(x^2 + y^2)), (cos(t), sin(t)), (t, 0, 2pi)) | work((x, y, z), (cos(t), sin(t), t), (t, 0, 2pi)) | work((y, z, x), (t, t^2, t^3), (t, 0, 1)) | work((e^x, y), (t, t^2), (t, 0, 2))
potential((2x*y, x^2 + 1)) | potential((-y, x)) | potential((x, y)) | potential((y*z, x*z, x*y)) | potential((y*z + 1, x*z, x*y + 2z))
potential((-y/(x^2 + y^2), x/(x^2 + y^2))) | potential((x/(x^2 + y^2), y/(x^2 + y^2))) | potential((-x/(x^2+y^2+z^2)^(3/2), -y/(x^2+y^2+z^2)^(3/2), -z/(x^2+y^2+z^2)^(3/2))) | potential((e^x*cos(y), -e^x*sin(y))) | potential((0, x))
potential((0, y)) | potential((k*x, k*y)) | divergence((x*y, y^2, z)) | divergence((x, y)) | divergence((-y, x))
divergence((x^2, y), (1, 2)) | divergence((x^2, -2x*y), (3, 1)) | divergence((x/(x^2+y^2), y/(x^2+y^2))) | divergence((x/(x^2+y^2+z^2)^(3/2), y/(x^2+y^2+z^2)^(3/2), z/(x^2+y^2+z^2)^(3/2))) | curl((-y, x))
curl((x, y)) | curl((y, 0)) | curl((y*z, x^2, z*x)) | curl((-y, x, 0)) | curl((y*z, x^2, z*x), (1, 2, 3))
curl((-y/(x^2+y^2), x/(x^2+y^2))) | drift((-y, x), (1, 0), 0.1, 10) | drift((x, -y), (1, 2), 0.05, 40) | drift((y, -x, 1), (1, 0, 0), 0.1, 5) | curl((y*z, x^2))
velocity((1, 2)) | velocity((x*y, y)) | work((y, x, z), (t, t), (t, 0, 1)) | drift((1/x, 0), (0, 0), 0.1, 4) | drift((x, y), (1, 1), 0.1, 0)
work((1/x, 0), (t, 0), (t, -1, 1))
fluxacross((x, y), (cos(t), sin(t)), (t, 0, 2pi)) | fluxacross((-y, x), (2cos(t), 2sin(t)), (t, 0, 2pi)) | fluxacross((2, 3), (0, 0), (4, 0)) | fluxacross((x, y), (0, 0), (1, 0), (1, 1), (0, 1), (0, 0)) | fluxacross((x*y, y), (t, t^2), (t, 0, 1))
fluxacross((x/(x^2 + y^2), y/(x^2 + y^2)), (3cos(t), 3sin(t)), (t, 0, 2pi)) | enclosed((3cos(t), 2sin(t)), (t, 0, 2pi)) | enclosed((a*cos(t), b*sin(t)), (t, 0, 2pi)) | enclosed((cos(t)^3, sin(t)^3), (t, 0, 2pi)) | enclosed((sin(t), cos(t)), (t, 0, 2pi))
enclosed((0, 0), (4, 0), (1, 3)) | enclosed((0, 0), (0, 2), (2, 2), (2, 0), (0, 0)) | enclosed((t^2 - 1, t^3 - t), (t, -1, 1)) | circulation((-y, x), (y, 0, x), (x, 0, 2)) | circulation((x*y, x^2), (y, 0, 1), (x, 0, 2))
circulation((-y^3, x^3), (r, 0, 1), (t, 0, 2pi)) | circulation((-y/(x^2 + y^2), x/(x^2 + y^2)), (r, 1, 2), (t, 0, 2pi)) | circulation((e^x, y^2), (y, 0, 1), (x, 0, 1)) | outflow((x, y, z), (r, 0, 2), (p, 0, pi), (t, 0, 2pi)) | outflow((x^2, y^2, z^2), (z, 0, 1), (y, 0, 1), (x, 0, 1))
outflow((x*y, y), (y, 0, 1), (x, 0, 2)) | outflow((x^3, y^3, z^3), (r, 0, 1), (p, 0, pi), (t, 0, 2pi)) | outflow((x, y, z^2), (z, 0, 3), (r, 0, 2), (t, 0, 2pi)) | surfacenormal((r*cos(t), r*sin(t), r^2), (1, 0)) | surfacenormal((x, y, x^2 + y^2))
surfacenormal((u + v, u - v, u*v), (1, 2)) | surfacenormal((r*cos(t), r*sin(t), r), (0, 0)) | surfacearea((r*cos(t), r*sin(t), r^2), (r, 0, 1), (t, 0, 2pi)) | surfacearea((2sin(p)*cos(t), 2sin(p)*sin(t), 2cos(p)), (p, 0, pi), (t, 0, 2pi)) | surfacearea((R*sin(p)*cos(t), R*sin(p)*sin(t), R*cos(p)), (p, 0, pi), (t, 0, 2pi))
surfacearea((3cos(t), 3sin(t), z), (z, 0, 5), (t, 0, 2pi)) | surfacearea((r*cos(t), r*sin(t), r), (r, 0, 1), (t, 0, 2pi)) | surfacearea((x, y, 2x + 2y), (y, 0, 1), (x, 0, 3)) | surfacearea(((3 + cos(p))*cos(t), (3 + cos(p))*sin(t), sin(p)), (p, 0, 2pi), (t, 0, 2pi)) | surfacearea((r*cos(t), r*sin(t), t), (r, 0, 1), (t, 0, 2pi))
surfacearea((x, y, x*y), (y, 0, 1), (x, 0, 1)) | oversurface(z, (cos(t), sin(t), z), (z, 0, 2), (t, 0, 2pi)) | oversurface(z, (sin(p)*cos(t), sin(p)*sin(t), cos(p)), (p, 0, pi/2), (t, 0, 2pi)) | oversurface(x + y + z, (x, y, 1 - x - y), (y, 0, 1 - x), (x, 0, 1)) | oversurface(x^2 + y^2, (2sin(p)*cos(t), 2sin(p)*sin(t), 2cos(p)), (p, 0, pi), (t, 0, 2pi))
flux((x, y, z), (x, y, 1 - x - y), (y, 0, 1 - x), (x, 0, 1)) | flux((x, y, z), (2sin(p)*cos(t), 2sin(p)*sin(t), 2cos(p)), (p, 0, pi), (t, 0, 2pi)) | flux((0, 0, 1), (r*cos(t), r*sin(t), 1 - r^2), (r, 0, 1), (t, 0, 2pi)) | flux((x, y, 0), (cos(t), sin(t), z), (z, 0, 2), (t, 0, 2pi)) | flux((x/(x^2+y^2+z^2)^(3/2), y/(x^2+y^2+z^2)^(3/2), z/(x^2+y^2+z^2)^(3/2)), (3sin(p)*cos(t), 3sin(p)*sin(t), 3cos(p)), (p, 0, pi), (t, 0, 2pi))
stokes((-y, x, z), (r*cos(t), r*sin(t), 1 - r^2), (r, 0, 1), (t, 0, 2pi)) | stokes((z, x, y), (x, y, 1 - x - y), (y, 0, 1 - x), (x, 0, 1)) | stokes((2x, 2y, 2z), (r*cos(t), r*sin(t), 1 - r^2), (r, 0, 1), (t, 0, 2pi)) | laplacian(x^2*y - y^3/3) | laplacian(x^2 + y^2)
laplacian(x^2*y*z) | laplacian(x^3 + y^2, (2, 1)) | laplacian(ln(x^2 + y^2)) | laplacian(1/sqrt(x^2 + y^2 + z^2)) | laplacian(-x^2 - y^2, (0, 0))
laplacian(e^x*sin(y)) | fluxacross((x, y, z), (t, t), (t, 0, 1)) | fluxacross((x, z), (t, t), (t, 0, 1)) | enclosed((t, t^2), (t, 0, 1)) | enclosed((0, 0), (1, 1))
enclosed((0, 0, 1), (1, 1, 0), (2, 0, 0)) | circulation((x, y, z), (y, 0, 1), (x, 0, 1)) | circulation((x, y), (u, 0, 1), (v, 0, 1)) | outflow((x, y, z), (y, 0, 1), (x, 0, 1)) | surfacenormal((t, t^2, 1))
surfacenormal((x, y), (1, 2)) | surfacearea((x, y, 1), (y, 0, 1), (y, 0, 1)) | surfacearea((x, y, 1), (y, 0, 1), (x, 0, 1), (z, 0, 1)) | flux((x, y), (x, y, 1), (y, 0, 1), (x, 0, 1)) | stokes((x, y), (x, y, 1), (y, 0, 1), (x, 0, 1))
laplacian(x*y*z, (1, 2)) | laplacian(x, (1)) | flux((1/x, 0, 0), (x, y, x), (y, 0, 1), (x, -1, 1))
double(x*y, (y, 0, x), (x, 0, 2)) | triple(x, (z, 0, 1 - x - y), (y, 0, 1 - x), (x, 0, 1)) | swaporder(e^(y^2), (y, x, 1), (x, 0, 1)) | inpolar(x^2 + y^2, (r, 0, 2), (t, 0, 2pi)) | incylinder(z, (z, 0, 4 - r^2), (r, 0, 2), (t, 0, 2pi))
insphere(1, (r, 0, 3), (p, 0, pi), (t, 0, 2pi)) | areafactor(r*cos(t), r*sin(t)) | areafactor(r*sin(p)*cos(t), r*sin(p)*sin(t), r*cos(p)) | averageover(x*y, (y, 0, 3), (x, 0, 2)) | balance(1, (y, 0, x), (x, 0, 3))
balance(1, (r, 0, 2), (t, 0, pi)) | balance(1, (r, 0, 1), (p, 0, pi/2), (t, 0, 2pi)) | inertia(1, (r, 0, 2), (t, 0, 2pi)) | inertia(1, (r, 0, a), (p, 0, pi), (t, 0, 2pi)) | gridsum(x*y, (x, 0, 2, 2), (y, 0, 4, 2))
gridsum(x^2+y^2, (x, 0, 1, 20), (y, 0, 1, 20)) | double(e^(y^2), (y, x, 1), (x, 0, 1)) | double(x*e^(x*y), (x, 0, 1), (y, 0, 1)) | double(sin(x)/x, (y, 0, x), (x, 0, pi)) | inpolar(e^(-x^2-y^2), (r, 0, inf), (t, 0, 2pi))
inpolar(sqrt(4 - x^2 - y^2), (r, 0, 2cos(t)), (t, -pi/2, pi/2)) | inpolar(1, (r, 0, 2cos(3t)), (t, -pi/6, pi/6)) | swaporder(x*y, (y, x^2, x), (x, 0, 1)) | swaporder(x, (y, 0, 4 - x^2), (x, -1, 2)) | swaporder(x, (y, 0, sin(x)), (x, 0, pi/2))
swaporder(x, (y, 0, sin(x)), (x, 0, pi)) | swaporder(e^(-y), (y, x, inf), (x, 0, inf)) | double(1/(x+y)^2, (y, 1, 2), (x, 0, 1)) | double(1/(x+y)^2, (y, 0, 1), (x, 0, 1)) | double(1/(x-y), (y, 0, 1), (x, 0, 1))
double(1, (y, -sqrt(1-x^2), sqrt(1-x^2)), (x, -1, 1)) | double(x^2+y^2, (y, -sqrt(4-x^2), sqrt(4-x^2)), (x, -2, 2)) | double(cos(x^2+y^2), (y, 0, 1), (x, 0, 1)) | triple(x*y*z, (z, 0, 1), (y, 0, 2), (x, 0, 3)) | double(abs(x-y), (y, 0, 1), (x, 0, 1))
double(x*y, (y, 0, a), (x, 0, b)) | double(x, (y, x, 0), (x, 0, 1)) | averageover(sqrt(x^2+y^2), (r, 0, 1), (t, 0, 2pi)) | averageover(sqrt(x^2+y^2+z^2), (r, 0, 1), (p, 0, pi), (t, 0, 2pi)) | insphere(z, (r, 0, 2), (p, 0, pi/4), (t, 0, 2pi))
insphere(1, (r, 0, 1), (p, 0, pi/3), (t, 0, 2pi)) | incylinder(x^2, (z, r, 1), (r, 0, 1), (t, 0, 2pi)) | double(1, (y, x, 1), (y, 0, 1)) | inpolar(1, (r, 0, 1), (x, 0, 1)) | double(1/(x-2y), (y, 0, 1), (x, 0, 1))
double(1/sqrt(x+y), (y, 0, 1), (x, 0, 1)) | inpolar(1, (r, 0, 2cos(3t)), (t, 0, 2pi)) | averageover(x, (y, 0, 1), (z, 0, 1)) | inpolar(ln(x^2+y^2), (r, 0, 1), (t, 0, 2pi)) | inpolar(1/sqrt(x^2+y^2), (r, 0, 1), (t, 0, 2pi))
inpolar(1/(x^2+y^2), (r, 0, 1), (t, 0, 2pi)) | balance(x + y, (y, 0, 1), (x, 0, 1)) | balance(k*z, (z, 0, h), (r, 0, R), (t, 0, 2pi)) | swaporder(x, (y, 0, cos(x)), (x, 0, pi/2)) | swaporder(1, (y, x^3, 8), (x, 0, 2))
swaporder(1, (y, 0, 1/x), (x, 1, inf)) | swaporder(1, (x, 0, ln(y)), (y, 1, e))
solve(y*(1 - 2x - y) = 0, x*(1 - x - 2y) = 0) | solve(x*e^y = 0, x + y = 2) | solve(e^(x*y) = 0, x + y = 2) | solve(x*y = 0, x*z = 0, x + y + z = 1) | solve(y*z = k, x*z = k, x*y = k, x + y + z = 12)
partial(x^2*y^3, x) | partial(x^2*y^3, x, y) | partial(x^2+y^2+z^2=9, x) | gradient(x^2*y, (1, 3)) | gradient(x*y*z) | slopeto(x^2 + x*y, (1, 2), (3, 4))
steepest(x^2 + x*y, (1, 2)) | tangentplane(x^2 + y^2, (1, 2)) | tangentplane(x^2 + y^2+z^2=9, (1, 2,2)) | nearby(sqrt(x^2 + y^2), (3, 4), (3.1, 3.9)) | nearby(x*e^y,(2,0)) | errorof(x*y, (30, 20), (0.1, 0.2))
hessian(x^3 + x*y^2, (1, 2)) | level(x^2 + 4y^2, (2, 1)) | level(x*y,3) | cut(x^2 - y^2, x = 1) | cut(x^2+y^2+z^2=9,z=1) | cut(x^2 - y^2, y = 2x)
planelimit(x*y/(x^2 + y^2), (0, 0)) | planelimit(x^2*y/(x^2 + y^2), (0, 0)) | planelimit(x^2*y/(x^4 + y^2), (0, 0)) | planelimit(sin(x^2+y^2)/(x^2 + y^2), (0, 0)) | planelimit(sin(x*y)/(x*y), (0, 0)) | planelimit(x*y/sqrt(x^2 + y^2), (0, 0))
planelimit(x/sqrt(x^2 + y^2), (0, 0)) | planelimit(1/(x^2 + y^2), (0, 0)) | planelimit((x^2-y^2)/(x-y), (1, 1)) | planelimit(x*y+1, (2, 3)) | planelimit((x-1)*(y-2)/((x-1)^2+(y-2)^2), (1, 2)) | planelimit((x^3+y^3)/(x^2 + y^2), (0, 0))
planelimit((x^2+y^2)/(sqrt(x^2 + y^2+1)-1), (0, 0)) | planelimit(x^2*y^2/(x^2+y^4), (0, 0)) | planelimit(e^(-1/(x^2+y^2)), (0, 0)) | planelimit(x*sin(1/y), (0, 0)) | planelimit((x^2+3y^2)/(x^2+y^2), (0, 0)) | chain(x^2*y, x = t^2, y = t^3)
chain(x*y, x = s+t, y = s-t) | chain(x^2+y^2, x = r*cos(t), y=r*sin(t)) | chain(x*y+t, x = cos(t), y=sin(t)) | tangentplane(x^2-y^2, (0,0)) | steepest(5,(1,2)) | gradient(x^2,(1,2,3))
gradient(ln(x),(0,1)) | cut(x^2,y=1) | hessian(x*y*z) | slopeto(x*y,(1,1),(0,0)) | planelimit(sin(x+y)/(x+y), (0, 0)) | planelimit((x^2+y^2)*ln(x^2+y^2), (0, 0))
planelimit((1-cos(x*y))/(x*y)^2, (0, 0)) | planelimit(x^5/(x-y)^4, (0, 0)) | planelimit(x^5/(x^2+x*y+y^2)^2, (0, 0)) | planelimit(x^5/(x^2-y^2)^2, (0, 0)) | partial(x*y, x, y, x) | partial(x*y < 2, x)
partial(x + y = 2, x) | partial(x^2 + z = 1, x, z) | partial(x^2*w, w) | gradient(a*b*c*d) | gradient(a*b, (1, 2)) | gradient(a*b*c, (1, 2))
gradient(x*y, (a, 2)) | slopeto(x*y, (1, 1), (a, 1)) | slopeto(x*y, (1, 1), (1, -1)) | slopeto(x*y*z, (1, 2, 3), (1, 2, 2)) | steepest(x*y*z, (1, 1, 1)) | tangentplane(x*y, (1, 2, 3))
tangentplane(x^2 + y^2 = z^2, (0, 0, 0)) | tangentplane(x^2 + y^2 + z^2 = 9, (1, 1, 1)) | tangentplane(x*y*z = 6, (1, 2, 3)) | tangentplane(a*b, (1, 2)) | nearby(x*y*z, (1, 1, 1), (1.1, 0.9, 1)) | errorof(x/y, (10, 4), (0.1, -1))
errorof(x - y, (3, 3), (0.1, 0.1)) | hessian(x^2 + y^2) | hessian(sqrt(x), (4, 1)) | level(x*y, (0, 0)) | level(x + y + z, (1, 2, 3)) | cut(x^2 + y^2, z = 4)
cut(x*y, y = a) | cut(x^2 = y^2 + z^2, x = 2) | cut(x*y, 3) | planelimit(x*y/(x^2 + y^2 + z), (0, 0)) | planelimit(floor(x + y), (0, 0)) | planelimit(ln(x*y)/(x*y), (0, 0))
planelimit((x^4 - y^4)/(x^2 + y^2), (0, 0)) | planelimit(abs(x)*y/(x^2 + y^2), (0, 0)) | chain(x*y, x = t) | chain(x*y, x = 1, y = 2) | chain(x*y, x = t, x = t^2) | chain(x*y, x = y, y = t)
chain(x^2 + y + z, x = s*t, y = s + t, z = s/t)
{1,{2},{},(1,2),a} | union(pairs({1},{2}),{(2,3)}) | intersect(powerset({1}),{{1}}) | powerset(powerset({}))
powerset({1,2,3}) | sameset({1,2,2},{2,1}) | subset({1,5},{1,2}) | subset({1,2},{1,2})
symdiff({1,2,3},{3,4}) | complement({2,3},{1,2,3,4,5}) | complement({9},{1}) | regions({1,2,3,4},{3,4,5})
regions({1,2,3,4},{3,4,5},{4,5,6,1}) | relate(mod(x - y, 3) = 0, x, y, {1, 2, 3, 4, 5}) | relate(x < y, x, y, {1, 2, 3}, {2, 3}) | properties({(1, 1), (2, 2), (1, 2)}, {1, 2})
properties(relate(mod(x - y, 3) = 0, x, y, {1, 2, 3, 4, 5})) | properties({(1,2),(2,3),(2,1)}) | classes(relate(mod(x - y, 3) = 0, x, y, {1, 2, 3, 4, 5})) | classes({(1,2)})
closure({(1, 2), (2, 3), (3, 4)}) | closure({(1,2),(2,1)}) | hasse(relate(mod(y, x) = 0, x, y, {1,2,3,4,6,12})) | hasse({(1,2),(2,3),(3,1)})
toposort({(a,b),(c,b),(b,d)}) | toposort({(1,2),(2,3)}) | mapping({(1, a), (2, b), (3, b)}, {1, 2, 3}, {a, b}) | mapping({(1, a), (2, b)}, {1, 2}, {a, b})
mapping({(1, a), (1, b)}, {1, 2}, {a, b}) | mapping({(1, a)}, {1, 2}, {a, b}) | mapping({(1, a),(2,c)}, {1, 2}, {a, b, c, d}) | mapping({(1, a),(2,a)}, {1, 2}, {a, b, c, d})
compose({(a,x),(b,z)},{(1,a),(2,b)}) | inverse({(1,a),(2,b)}) | size({1,2,2}) | size(pairs({1,2,3},{a,b})) | pairs({(1,2),3},{4}) | {((1,2),(3,4)),[5]}
choices({a,b,c,d}, 2) | choices({1,2,3}, 0) | orders({a,b,c}) | orders({1,2,3,4}, 2) | choices({1,2}, -1) | multichoose(4, 6) | multichoose(3, 0) | multichoose(1/2, 3)
pigeonhole(30, 7) | pigeonhole(13, 12) | pigeonhole(3, 7) | pigeonhole(5, 0) | derange(4) | derange(0) | derange(12) | derange(-1) | catalan(3) | catalan(10) | catalan(3000)
stirling(5, 3) | stirling(8, 1) | stirling(3, 5) | bell(4) | bell(0) | bell(12) | surjections(5, 3) | surjections(3, 4) | partitions(5) | partitions(7, 3) | partitions(40)
change(10, {1, 2, 5}) | change(3, {2}) | change(5, {0, 1}) | unroll([1, 1], [1, 2], 9) | unroll([2], [0], 6, 1) | unroll([1/2, -1], [3, 2/3], 5) | unroll([1], [1], -1)
recur([5, -6], [2, 5]) | recur([4, -4], [1, 6]) | recur([1, 1], [0, 1]) | recur([2], [0], 1) | recur([1], [1], 3) | recur([6, -11, 6], [0, 1, 5]) | recur([0, -1], [1, 1]) | recur([1, 2], [1])
degseq({(a, b), (b, c), (c, d), (d, a), (a, c)}) | adjmatrix({(a, b), (b, c), (c, d), (d, a), (a, c)}) | samenet({(a, b), (b, c)}, {(1, 2), (1, 3)}) | components({(a, b), (b, c), (d, e)}) | bridges({(a, b), (b, c), (c, a), (c, d)}) | walks({(a, b), (b, c), (c, d), (d, a), (a, c)}, a, c, 3) | hops({(a, b), (b, c), (c, d), (d, a), (a, c)}, b, d) | route({(a, b, 4), (a, c, 2), (b, c, 1), (b, d, 5), (c, d, 8)}, a, d) | onestroke({(a, b), (b, c), (c, d), (d, a), (a, c)}) | roundtrip({(a, b, 4), (a, c, 2), (b, c, 1), (b, d, 5), (c, d, 8)}) | spantree({(a, b, 4), (a, c, 2), (b, c, 1), (b, d, 5), (c, d, 8)}) | treecount({(a, b), (b, c), (c, d), (d, a), (a, c)})
twoteams({(a, b), (b, c), (c, d), (d, a)}) | matching({(1, a), (1, b), (2, a), (3, b), (3, c)}) | colors({(a, b), (b, c), (c, d), (d, a), (a, c)}) | planar({(a, b), (b, c), (c, d), (d, a), (a, c)}) | maxflow({(s, a, 4), (s, b, 3), (a, b, 2), (a, t, 2), (b, t, 5)}, s, t) | hops({(a, b), c}, a, c) | twoteams({(a, b), (b, c), (c, a)}) | onestroke({(a, b), (a, c), (a, d)}) | matching({(1, a), (2, a), (3, b)}) | planar({(1, a), (1, b), (1, c), (2, a), (2, b), (2, c), (3, a), (3, b), (3, c)}) | degseq({(a, a)}) | spantree({(a, b), (c, d)}) | maxflow({(s, a, 2), (b, t, 3)}, s, t) | samenet({(1, 2), (2, 3), (3, 1), (4, 5), (5, 6), (6, 4)}, {(1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 1)})
ratio(12, 18) | ratio(3, 7) | ratio(0.5, 2, 1.25) | ratio(1/2, 3/4) | ratio(1, 0) | 12 : 18 | 1.5:2 | 15% of 80 | 33 1/3 % of 60 | 3/4 of 60 | 200 - 15% of 200 | share(60, 2, 3) | share(100, 1, 2) | share(90, 1, 1, 4) | share(0, 1, 2) | ruleofthree(3, 7.50, 5) | ruleofthree(3, 10, 6) | ruleofthree(1, 4, 1) | tradeoff(4, 6, 3) | tradeoff(3, 5, 7) | percent(12, 80) | percent(1, 3) | percent(3/8) | percent(5/4) | percent(1/300) | percent(-1) | percent(3, 0) | percentof(15%, 80) | percentof(1, 7) | percentof(-5, 80) | hundred(15, 12) | hundred(15%, 12) | hundred(1, 3) | hundred(30, 1) | percentchange(80, 92) | percentchange(90, 60) | percentchange(5, 0) | percentchange(5, 5) | percentchange(0, 5) | afterpercent(80, 20, -20) | afterpercent(80, 25, -20) | afterpercent(80, 33 1/3) | afterpercent(80, -120) | interest(1000, 3, 5) | interest(1000, 3.5%, 1) | interest(100, 5, 1.5) | interest(100, 101, 2)
places(40507) | places(0) | places(-3) | places(10^15) | words(1200034) | words(715) | words(0) | words(20000) | compare(4507, 4570) | compare(99, 100) | compare(7, 7) | compare(5, 3) | nearest(3450, 100) | nearest(3472, 100) | nearest(12, 5) | nearest(30, 10) | nearest(5, 0) | column(347 + 586 + 9) | column(5204 - 1768) | column(1000 - 347) | column(347 - 586) | column(47 * 36) | column(305 * 20) | column(7 * 8) | column(7384 / 6) | column(x + 1) | column(5 - 3 - 1) | boxes(23, 14) | boxes(7, 48) | boxes(0, 5) | longdiv(7384, 6) | longdiv(1224, 12) | longdiv(3, 7) | longdiv(5, 0) | 20 - 2*(1 + 3)^2/4 | (8 + 4)/(5 - 2) | 10 - 4 + 3 | -3^2 + 1 | 7/2 + 3*4 | 2^3^2 | (-2)^3*3 | 3 - 5*2 | bysteps(24/4*2) | bysteps(7 + 8) | -(3 + 4)*2 | 6*(5 + 2) | 3/4 + 5/6 | 1 3/4 - 5/6 | 2/3*4/5 | 1/2 + 1/3*3/4 | (5/7)/(2/3) | 3/(1/2) | (2/3)^3 | -(1/2 + 1/3) | 1/2 - 3/4 | 6/8 | 2 2/4 | 1/0 + 1/2 | 1/2 + x | shorten(84/126) | shorten(3/7) | shorten(5) | shorten(x) | mixed(17/5) | mixed(-17/5) | mixed(3/5) | mixed(4) | mixed(sqrt(2)) | samebottom(3/4, 5/6) | samebottom(1/7, 2/7) | samebottom(2/3, 3/5, 7/10) | compare(3/4, 5/6) | compare(3/5, 3/7) | compare(6/8, 9/12) | compare(-1/2, 1/3) | compare(-3, -5) | partof(3/4, 60) | partof(5/7, 3/4) | partof(-1/2, 3) | wholefrom(3/4, 45) | wholefrom(1/3, 5) | wholefrom(0, 3) | bysteps(3/4 + 5/6) | bysteps(1/2) | walk(5 - 8 + 1) | walk(-1.5 + 0.75 - (-2)) | walk(-4 + 4 + 0) | walk(7) | walk(-1/2 + 3/4) | walk(2*3) | gather(3 - 8 + 5 - 2 - (-4)) | gather(-3 - 4) | gather(2 - 2) | gather(6 + 1) | signs((-2)*3*(-4)) | signs((-2)^5) | signs(-2^4) | signs(-12/(-3)/(-0.5)) | signs(4*5) | signs(0*(-3)) | signs((-3)/0) | signs(2 + 3) | signs((-9)^40) | opposite(-2.5) | opposite(7) | opposite(0) | opposite(x) | howfar(-7, 12) | howfar(-3, -10.5) | howfar(4, 4) | howfar(0, -6) | howfar(-1/2, 3) | 3 - 8 | -3 + 5 | 5 - (-3) | -3*4 | (-12)/(-3) | (-2)^4 | -(-5) | -7 + 7 | words(-7.5) | words(-12) | places(3.075) | places(-1.5) | places(1/3) | words(12.05) | words(0.1) | compare(0.5, 0.45) | compare(2.10, 2.1) | compare(1.05, 2) | compare(-0.5, 0.25) | compare(0.5, 1/3) | nearest(3.499, 0.01) | nearest(2.5, 1) | nearest(7/3, 1/6) | nearest(1.5, 0) | column(3.75 + 12.4) | column(10 - 2.35) | column(0.05 - 0.8) | column(2.5*1.36) | column(7.5/4) | column(7.5/0.25) | column(0.1/3) | column(1.5/0) | column(1.5 + x) | column(1.5 - 1 - 1) | todecimal(3/8) | todecimal(3/16) | todecimal(5/12) | todecimal(1/7) | todecimal(1/97) | todecimal(5) | tofraction(0.375) | tofraction(2.5) | tofraction(0.1, 6) | tofraction(0, 09) | tofraction(0, 9) | tofraction(x) | tofraction(0.1, x) | 0.1 + 0.2 | 0.5*1.2 + 3 | 1.5^2/4 - 1 | 0.1/3 | 0.5 + 1/4 | bysteps(0.1 + 0.2)
gcd(252, 198) | lcm(12, 18) | gcd(0, 0) | mod(-7, 5) | base(47, 16) | base(0, 2) | bezout(252, 198) | dioph(5, 8, 71) | dioph(6, 9, 20) | dioph(0, 0, 1) | isprime(91) | isprime(97) | primefactors(360) | divisors(28) | divisorcount(360) | divisorsum(28) | divisorsum(12) | totient(360) | primecount(100) | primecount(1) | factpower(100, 5) | factpower(10, 4) | goldbach(28) | goldbach(27) | powmod(3, 100, 7) | modinv(3, 7) | modinv(2, 6) | crt([2, 3, 2], [3, 5, 7]) | crt([1, 2], [4, 6]) | congruence(6, 4, 10) | congruence(6, 5, 10) | order(3, 7) | order(2, 10) | timestable(6) | timestable(1) | luhn(7992739871) | ean(400638133393) | ean(-1) | xor(77, 42) | xor(0, 0) | xor(-1, 3) | affine(5, 8) | affine(1, 0) | affine(13, 1) | fermattest(341, 3) | fermattest(341) | fermattest(10, 3) | millerrabin(561, 2) | millerrabin(97, 5) | millerrabin(25, 7) | millerrabin(9, 1) | dlog(3, 13, 17) | dlog(3, 2, 11) | dlog(2, 1, 7) | dlog(2, 1, 4) | diffie(5, 23, 6, 15) | diffie(5, 23, 0, 15) | rsa(61, 53, 17) | rsa(5, 5, 3) | rsa(5, 7, 3) | legendre(5, 11) | legendre(2, 11) | legendre(22, 11) | legendre(3, 15) | sqrtmod(4, 15) | sqrtmod(2, 5) | squarerests(13) | squarerests(1) | fermatsplit(8051) | fermatsplit(7) | fermatsplit(8) | rho(8051) | rho(8051, 3) | rho(703) | rho(97) | curvepoints(2, 3, 7) | curvepoints(0, 0, 7) | curveadd(2, 2, 17, (5, 1), (6, 3)) | curveadd(2, 2, 17, (5, 1), (5, 1)) | curveadd(2, 2, 17, (5, 1), (5, 16)) | curveadd(2, 2, 17, (5, 2), (6, 3)) | curveadd(2, 2, 17, 5, 6) | curvetimes(2, 2, 17, (5, 1), 9) | curvetimes(2, 2, 17, (5, 1), 0) | curvetimes(2, 2, 17, (5, 1), 19) | fieldmul(87, 131, 283) | fieldmul(0, 3, 11) | fieldmul(9, 3, 11) | secret(17, (1, 8), (3, 10)) | secret(17, (1, 8), (1, 10)) | secret(17, (0, 8), (1, 10))
hasse({(1,3)}, 3) | properties({1,2}) | relate(x < y, 3, y, {1})
log2(8) | log10(1000) | log_2(8) | log_3 81 | log_b(x) | log_2(8, 3) | log_ab(3) | log2 x | lg2(8) | log(8)/log(2) | log(6) + log(5) - log(3) | ln(4)/2 | e^(2 - ln(3)) | log_e(e^3)
splitlogs(ln(x^2/y)) | splitlogs(log_2(8x^3*sqrt(y)/z)) | splitlogs(ln(x + 1)) | splitlogs(x) | joinlogs(2ln(x) - ln(y)) | joinlogs(3log_2(x) + log_2(5) + 4) | joinlogs(log(6) + log(5) - log(3)) | joinlogs(ln(x) + log(x))
2^(x + 1) = 3^x | 5*2^x = 3^(x + 1) | 4^x - 5*2^x + 4 = 0 | 3^(2x + 1) - 10*3^x + 3 = 0 | e^x + e^(x + 1) = 4 | 2^x + 2^(-x) = 5/2 | x^x = 4 | 0.5^x < 0.1 | 3*e^(x - 2) = 4*e^(x - 1) | 2^x = 3^x
log(x) + log(x - 3) = 1 | 2ln(x) = ln(x + 6) | log(x - 1) = log(3 - x) | log(x, 2) + log(x, 4) = 3 | ln(x + 1) - ln(x) = 1 | ln(x) + ln(x + 1) = 0 | ln(x^2) = 2ln(x) | ln(-x) + ln(x) - ln(x^2) = 1
log(x) < 2 | log(x) + log(x - 3) < 1 | log(x) + x^2 = log(x) + 4 | ln(x) + ln(x + 1) = ln(x) + ln(3) | x^2 - e*x + 5 = 0 | ln(x) = x | ln(x) + log(x) = 1 | ln(x^2 + x) = 1
asymptotes(3*0.5^x - 4) | asymptotes(2 - e^x) | asymptotes(log(x - 3) + 1) | asymptotes(ln(4 - 2x)) | asymptotes(e^x + x) | asymptotes(ln(x^2))
asymptotes((x^2 - 9)/(x^2 + 5x + 6)) | asymptotes(1/(x^2 + 1)) | asymptotes((x^2 + 1)/(x - 1)) | asymptotes((x^3 + 1)/(x - 1)) | asymptotes(x/x) | asymptotes(1/(1/x)) | asymptotes(x^2 + 1) | asymptotes(0/(x - 1))
asymptotes(1/x + 1/(x + 1)) | asymptotes(1/(x^2 - 2)) | asymptotes(1/(x^3 + x + 1)) | asymptotes(x^-2 + 3) | asymptotes(sqrt(x)/x) | asymptotes(a/x) | asymptotes(1/(x - x)) | asymptotes((x - 1)/(x - 1)^2) | asymptotes(x*(x^2 - 3)/((x^2 - 3)(x + 1)))
(x^2 - 1)/(x - 1) = x + 1 | 1/x = 1/x | 1/x + 1/(x + 1) = 5/6 | x/(x - 2) = 2/(x - 2) | x/(x + 1) = 1 | sqrt(x) = sqrt(x) | tan(x) = tan(x) | 1/(x - 1) <= 1/(x - 1) | 1/(x - 1) + x > 1/(x - 1) | 1/(x^3 + x + 1) > 2
1/(x^2 - 2) > 0 | sqrt(x) + 1/x >= 0 | (x - 1)/(x + 3) >= 2/(x + 1) | 3/(2x - 1/2) = x/0.5 | x^(2/3) - x^(1/3) - 2 = 0 | sqrt(x) - x^(1/4) - 2 = 0 | x^(1/2) = x^(1/3) | 5x + 6 = x^2
zeros(x^2 + 9) | zeros(x^2 = 6x - 9) | zeros(2x^2 + 2x + 1) | zeros(x^2 + x + 1) | zeros(x^4 - 16) | zeros(x^3 + 5) | zeros(x^4 + 1) | zeros(x^4 - 5) | zeros(x^4 + x^2 - 6)
zeros(x^4 + 3x^2 + 1) | zeros(x^4 + x^2 + 7) | zeros((x - 1)^2*(x^2 + 1)^3) | zeros(x^5 = 3) | zeros(t^2 + 2t + 5, t) | zeros(5) | zeros(0) | zeros(1/x) | zeros(x^2 > 3) | zeros(3x + 5)
sqrt(-12) | 1/2 + sqrt(-3) | isqrt(3) | 2isqrt(12) | xsqrt(x) | (1 + i)^8 | (5 + 10i)/(3 + 4i) | x*sqrt(-3)
2 + 3*4 | (2 + 3)*4 | 1/2 + 1/3 | 0.1 + 0.2 | 2^100 | sqrt(72) | cbrt(-8) | 20% * 50 | 7! | -3^2 | (-3)^2 | |3 - 5| | 1/0 | 0^0 | inf - inf
2x + 3 = 11 | 3(x - 2) = 3x - 6 | 3(x - 2) = 3x | x^2 = 2 | x^2 = -4 | x^2 - 5x + 6 = 0 | x^3 - 6x^2 + 11x - 6 = 0 | sqrt(x) = -1 | |x - 2| = 5
-2x + 1 < 7 | x^2 > 4 | 2x + y = 5, x - y = 1 | x + y = 1, 2x + 2y = 3 | sin(x) = 1/2 | e^x = 5 | ln(x) = 2 | 2^x = 32 | 3 > 2 | 1/x = 0
(x + 2)^3 | expand((x + 2)^3) | x + x | sin(x)^2 + cos(x)^2 | i^2 | (1 + i)(1 - i) | e^(i pi) | 2 ± 3 | p -> q | [1, 2] + [3, 4] | [[1, 2], [3, 4]] * [5, 6]
integrate(x*e^x) | integrate(1/x, x, 0, 1) | integrate(e^(-x^2), x, -inf, inf) | integrate(sin(x^2)) | limit(sin(x)/x, x, 0) | limit((1 + 1/x)^x, x, inf)
diff(x^x) | sum(1/2^n, n, 1, inf) | inv([[1, 2], [2, 4]]) | eigen([[2, 0], [0, 3]]) | mean(1, 2, 4) | quartiles([6, 7, 15, 36, 39, 40, 41, 42, 43, 47, 49])
|x - 3| = 5 | |x - 1| = 2x | |2x - 1| = |x + 4| | |x| = x | |x| + |x - 2| = 6 | |2x + 1| < 7 | |x - 1| >= 2x | |x - 1| < 0 | 2x <= 2x | x < x
-3 <= 2x + 1 < 7 | 7 > 1 - 2x >= -3 | -1 < 3 - x/2 <= 5 | 1 < 2 < 3 | 1 < x^2 < 9 | x > 1 and x < 4 | 2x < 6 or x - 1 >= 5 | x < 2 or x > 1 | x < 1 and x > 2
x = 3 or x = 5 | x > 0 and y > 0 | 1 < x + y < 3 | solve(-2 < x <= 5, x) | 3 < 2 or 1 = 1 | 2x - 3y <= 6 | solve(2x - 3y <= 6, x) | x*y < 3 | x^3 - x - 3 > 0 | x > 1/3000001 | y > 2x + 1
2^x = 32 | 4^x = 8 | 2^(2x - 1) = 8^x | (1/2)^x = 8 | 9^(x + 1) = 1/27 | (2/3)^x = 27/8 | 2^(x^2) = 16 | 2^x = 4*2^x | 3*2^x = 48 | 4^sqrt(x) = 64
x^(3/2) | x^(5/3)/y^(3/2) | sqrt(18x^3) | (2x^3)^4 | 6x^5*y^2/(9x^2*y^5) | 4.2x10^3 | 3 × 10^-2 * 2x10^5 | scientific(320000) | scientific(-1/3)
scientific(2/3, 3) | scientific(0) | scientific(7) | scientific(10^20) | scientific(1.5*10^-9) | scientific(pi) | scientific(9.99, 2)
expand((x + 3)^2) | expand((x + 3)(x - 5)) | expand(2x(x - 4)) | expand(5(x - 2)^2) | expand((2x - 1)(x^2 + 3x - 4)) | expand((x + 1)(x + 2)(x + 3))
expand((x + 3)^2 - (x - 3)^2) | expand((3 - x)(x + y)) | expand((x + sqrt(2))(x - sqrt(2))) | expand((x + 1)^5) | expand((x + y + 1)^3) | expand((x + 1)/(x + 2)^2)
expand(x + 1) | expand(-(x - 1)) | expand((sqrt(x + 1) + 1)^2) | expand(3(x + 1) + 2) | polydiv(x^3 - 2x + 5, x - 1) | polydiv(2x^3 + 3x^2 - 5, 2x + 1) | polydiv(x, x^2)
polydiv(6x^3 - 9x^2, 3x) | polydiv(x^3 - 8, x - 2) | polydiv(x^2, 2) | degree(3x^4 - x + 2) | degree(x^2*y + x) | degree(7) | degree(0) | degree(x^2*y^3, x) | degree(1/x)
degree(x + 1/y) | coefficients(3x^4 - x + 2) | coefficients(a*x^2 + b*x + c, x) | coefficients(sqrt(x)) | (x + 2)(x + 3) = x^2 + 16 | (x + 1)^2 < x^2 - 5 | x^3 + 2x = x^3 + 6
x^2 = 5x - 6 | (x - 1)(x + 2) = 0 | 2x(x + 3) = 0 | x^3 = 4x | x^2 = 49 | 4x^2 = 9 | x^2 + 2x = 4 | (x - 1)(x + 2) = 4 | x^4 = 16 | (x - 3)^2 = 0
(x-3)^2 = 16 | 2(x+1)^2-6 = 8 | (3-2x)^2 = 5 | (x+4)^2 = -9 | (x-6)^2+5 = 5 | 25 = (x-1)^2/4 | 3x^2+5x-1 = 0 | square(x^2+6x+4 = 0) | square(3x^2+5x-1 = 0) | square(x^2+2x+5 = 0)
square(2x^2 = 8x+10) | square(2x^2-12x+7) | square(-2x^2+3x+1) | square(x^2+4) | vertex(2x^2-12x+10) | vertex(-x^2/2+3x) | vertex(2x+1) | discriminant(2x^2-4x-1) | discriminant(a*x^2+b*x+c) | extremes(x^4-x^2+x)
factor(6x^2+9x) | factor(x^2+7x+12) | factor(x^2-5x-14) | factor(6x^2+7x-3) | factor(x^2-49) | factor(4x^2-20x+25) | factor(2x^3-18x) | factor(x^3+2x^2-9x-18) | factor(x^3-6x^2+11x-6) | factor(x^4-1) | factor(x^4-5x^2+4) | factor(x^3+8)
factor(x^2+4) | factor(x^2+3x+1) | factor(a*x+a*y+b*x+b*y) | factor(x^2-y^2) | factor(x^2*y+x*y^2) | factor(4a^2-12a*b+9b^2) | factor(x^3-y^3) | factor(x^2/2-2) | factor(-x^2+5x-6) | factor(x^4+4) | factor(x^2+x*y-6y^2) | factor(x) | factor((x+1)(x+2)) | factor((x+2)^3)
factor(x^3*y-x*y^3) | factor(x*y+2x+3y+6) | factor(x^2-2) | factor(x^6-1) | simplify((x^2-9)/(x^2+5x+6)) | simplify((x^2-x)/(x-1)) | together(1/(x-1)-1/(x+1)) | simplify((2x^2-8)/(x^2+4x+4)) | simplify((3-x)/(x-3))
simplify((x^2-y^2)/(x-y)) | (x^2-1)/(x-1) | solve(2x^2=8x) | x^2+x-12=0 | 6x^2+x-2=0 | x^3+3x^2-4x-12=0 | (x^2-4)/(x-2)=5 | x^2-6x+9=0 | (x+1)(x-2)=x+1 | x^2-y^2=0
integrate(x^4, x, 0, 43) | integrate(7x^4 - 5x^3, x, 27, 43) | integrate(x^9, x, -430, 43) | integrate(e^x, x, 0, 30) | integrate(1/x, x, 1, 10^6) | integrate(1/x, x, -1, 1)
f(x) = 2x + 1, f(3) | f(x) = 2x + 1 | f(x)=x^2, g(x)=x+1, f(g(x)) | f(x)=x^2, g(x)=x+1; g(f(3)) | f(x)=2x+1, f(x)=7 | f(x)=2x+1, f^-1(7) | f(x)=2x+1, f⁻¹(x) | f(x)=x^2, f^-1(4) | f(x)=2x+1, g(2) | f(x)=f(x)+1
f(x)=sqrt(x-2), domain(f(x)) | f(x)=1/x, g(x)=x-3, domain(f(g(x))) | domain(sqrt(x-2)/(x-5)) | domain((x^2-4)/(x-2)) | domain(1/(x^2-9)) | domain(ln(x)/x) | domain(3x+1) | domain(tan(x)) | domain(sqrt(x^2-9)) | domain(sqrt(-1-x^2))
domain(1/(x^2+1)) | domain(sqrt(5-2x)) | domain(1/sqrt(x)) | domain(x^(-2)) | domain(1/0) | domain(sqrt(x)-sqrt(x)) | domain(x/x) | domain(sqrt(x+y)) | domain(asin(2x)) | domain(1/(1/x-1))
parity(x^3-4x) | parity(x^2+1) | parity(x^2+x) | parity(1/x) | parity(sqrt(x)) | parity(0) | parity(5) | rate(x^2,1,4) | rate(x^2,x,x+h) | f(x)=x^2+x,rate(f(x),x,x+h)
rate(1/x,0,1) | rate(x,2,2) | inverse(sqrt(x-1)) | inverse(3-sqrt(x)) | inverse((x+1)/(x-2)) | inverse(x^3+1) | inverse(x^2) | inverse(5) | f(x)=x^2,(f(x+h)-f(x))/h | f(x)=1/x, f(f(x))
f(x)=x+1, f(f(f(x))) | f(x) = x^2, f(2) + f(3) | f(x)=x^2, [f(1), f(2)] | f(x)=x^2, 2f(3) | f(x)=x^2, f(3)^2 | f(x)=x^2, f 3 | f(x)=x, f(1,2) | f(x)=x^2, f(x) > 4 | f(x)=x^2, table(f(x),0,3) | f(t)=3t, f(x)
f(x)=x^2, diff(f(x)) | f(x)=3, f(7) | f(x)= | f(x)==3 | f(x)=3-2sqrt(x), f^-1(1) | f(x)=2x+1, f^-1(x) | f(x)=x+1, f(f^-1(5)) | f(x)=2,  | domain(root(x,4)+cbrt(x)) | inverse(2sqrt(x+1)-5)
f(x)=x^2+x+x^2+x, g(x)=f(x)*f(x)*f(x)*f(x), h(x)=g(x)*g(x)*g(x)*g(x), F(x)=h(x)*h(x)*h(x)*h(x)*h(x)*h(x)*h(x)*h(x), F(2) | F(x)=x, F(3) | domain(x^x) | domain(2^x) | domain(x^(1/2)/x) | f(x)=x^2, g(t)=t-1, f(g(t))=9 | f(x) = x^2, f(1,000) | domain(x!) | domain(5) | f(x)=sqrt(x), f^-1(-3)
f(x)=sqrt(x), f^-1(3) | f(x)=1/x, f^-1(0) | f(x)=x^3, f^-1(8) | f(x)=x^3, f^-1(y+1)
parity(|x|) | inverse(-sqrt(x + 4) + 1) | domain(sqrt(x)/(x^2 - 5x + 6))
sum(k,k,1,n) | sum(k^2,k,1,n) | sum(k^3,k,1,n) | sum(2k+1,k,1,n) | sum(2k-1,k,1,n) | sum(3*2^(k-1),k,1,n) | sum(1/2^k,k,1,n) | sum(r^k,k,0,n)
sum(a*r^(k-1),k,1,n) | sum(a+(k-1)*d,k,1,n) | sum(k,k,3,n) | sum(5,k,1,n) | sum(k,k,1,n-1) | sum(k^2+2^k,k,1,n) | sum(k*2^k,k,1,n) | sum(1/k,k,1,n)
sum(k,k,1,k) | sum(k,k,1,100) | sum(2k+1,k,1,20) | sum(k^2,k,1,20) | sum(k^2,k,1,4) | sum(3*2^(k-1),k,1,10) | sum(1/2^k,k,1,inf) | sum(9/10^k,k,1,inf)
sum(1/2^k+1/3^k,k,0,inf) | sum(x^k,k,0,inf) | sum((-1/2)^k,k,0,inf) | sum(2^k,k,0,inf) | sum(k,k,0,inf) | sum(1/k^2,k,1,inf) | sum(k,k,5,1)
sum(k,k,1,2.5) | sequence(2,5,8,11) | sequence(10,7,4) | sequence(3,6,12,24) | sequence(2,4,8) | sequence(8,4,2,1) | sequence(1,4,9,16,25)
sequence(1,3,6,10,15) | sequence(2,9,28,65,126) | sequence(1,3,7,15,31) | sequence(1,1,2,3,5,8) | sequence(1,-1,1,-1) | sequence(1,-2,3,-4)
sequence(-1,4,-9,16,-25) | sequence(1/2,2/3,3/4,4/5) | sequence(1/2,2/3,3/4) | sequence(1,1/4,1/9,1/16,1/25) | sequence(5,5,5) | sequence(1,2)
sequence(1,2,4) | sequence(1,2,4,7) | sequence(1,2,4,7,11) | sequence(2,3,5,7,11,13) | sequence(a,a+d,a+2d) | sequence(sqrt(2),2,2sqrt(2))
sequence(n,2n,3n) | sequence([7,9,11]) | sequence(0.5,0.8,1.1) | sequence(1000,1050,1102.5) | terms(3n-1,n,1,6) | terms(1/n,n,0,3) | terms(n^2,n,1,500)
iterate(2a+1,a,1,6) | iterate(a+b,[a,b],[1,1],10) | iterate(a+n,a,1,5) | iterate(a^2,a,3,40) | iterate(a+b,[a,b],1,10) | iterate(1.05a-200,a,1000,4)
sin(30deg) | cos((20+40) deg) | 90 degrees | 2 degree(x^3) | 2degrees(pi) | 30deg/2 | simplify(sin(pi-x)) | simplify(cos(pi+x)) | simplify(sin(pi/2-x)) | simplify(cos(pi/2-x)) | simplify(cos(x+2pi)) | simplify(tan(x+pi))
simplify(tan(pi/2-x)) | simplify(tan(x+pi/2)) | simplify(sin(x+3pi/2)) | simplify(cos(3pi/2-x)) | simplify(cos(2pi-x))
simplify(sin(x+pi/4)) | simplify(sin(x+pi/6-pi)) | simplify(sin(180°-x)) | simplify(sin(2x+7pi)) | simplify(sin(pi-x)^2+cos(x)^2)
simplify(sin(x+pi)/cos(x)) | simplify(sin(x+y-pi)) | simplify(cos(x)+i*sin(x)) | simplify(cos(i*x)) | unitcircle(210°) | unitcircle(5pi/6)
wave(3sin(2x - pi/2) + 1) | wave(-2cos(pi/6*(x-3)) - 2) | wave(2sin(-3x+1)) | wave(1/2*sin(x)) | wave(sin(x + 1/2) + sqrt(2) + 1)
wave(-cos(x)) | wave(tan(2x)) | wave(3cot(x - pi/4)) | wave(sec(x/2)) | wave(-csc(3x) + 1)
wave(sin(x)/cos(x)) | wave(7.5sin(0.25t - 1) + 12) | wave(sin(30°*t)) | wave(sin(x)^2) | wave(sin(x)*cos(x))
wave(sin(x^2)) | wave(3x) | wave(5) | wave(a*sin(x)) | wave(sin(x) + cos(x))
wave(sqrt(2)*sin(x)) | wave(0.5cos(2pi*x)) | wave(cos(x)/cos(x+1)) | wave(sin(i*x)) | wave(sin(x) = 1)
wave([1,2]) | wave(sin(880pi*t)) | wave(-3/4*cos(pi*n/2 + pi/3) - 1/4) | wave(ln(x)) | wave(1/tan(x))
wave(sin(x)+sin(x)) | wave(3sin(x) + 4cos(x) + 1) | wave(sin(x)^2) | amplitude(sin(x) + cos(x + pi/6)) | amplitude(sin(x) - cos(x - pi/2)) | amplitude(sin(x) + sin(2x)) | amplitude(sin(x) + tan(x)) | midline(6sin(2x)^2) | period(cos(x)^4) | wave(sin(x)^2 + cos(x)^2) | amplitude(onewave(8sin(x) + 6cos(x))) | amplitude(wave(2sin(x))) | simplify(onewave(sin(x)+cos(x)) - sin(x)) | diff(onewave(3sin(x) + 4cos(x)), x) | expand(factor(x^2 - 9)) | det([[onewave(sin(x)), 1], [2, 3]]) | integrate(vertex(x^2 + 2x), x) | period(x*sin(x)) | amplitude(-4cos(x) + 1) | amplitude(tan(x)) | amplitude(3sin(2x)+x) | midline(2sin(x) - 5)
midline(sin(x)) | midline(tan(x)) | period(sin(2x) + cos(3x)) | period(sin(x/2) + cos(x/3)) | period(sin(x) + sin(pi*x))
period(sin(x) + cos(x)) | period(sin(x) - cos(x - pi/2)) | period(sin(2pi*x) + sin(3pi*x) + 4) | period(sin(sqrt(2)*x) + sin(3sqrt(2)*x)) | period(tan(3x))
period(tan(x)+sin(x)) | period(cos(5x)) | period(sin(x)+1/x) | asymptotes(tan(x)) | asymptotes(tan(2x - pi/3))
asymptotes(sec(x) + 1) | asymptotes(csc(pi*n)) | asymptotes(cot(x)) | asymptotes(5sin(x)) | asymptotes(tan(x + 1))
asymptotes(tan(x) + x) | asymptotes(-2csc(x/2)+3) | period()
sin(15°) | cos(15°) | sin(195°) | cos(105°)
tan(75°) | tan(-15°) | tan(165°) | asin(sqrt(6)/4 - sqrt(2)/4)
acos((sqrt(2)-sqrt(6))/4) | atan(2+sqrt(3)) | atan(sqrt(3)-2) | unitcircle(75°)
expandtrig(sin(x + y)) | expandtrig(cos(x - y)) | expandtrig(tan(x + y)) | expandtrig(sin(2x))
expandtrig(cos(2x) + 1) | expandtrig(tan(2x)) | expandtrig(sin(3x)) | expandtrig(cos(4x))
expandtrig(sin(x + pi/3)) | expandtrig(tan(x + pi/4)) | expandtrig(sin(x)) | expandtrig(sin(3x/2))
expandtrig(sin(20x)) | expandtrig(3sin(2x)*cos(x + 1)) | expandtrig(sin(x + y + z)) | expandtrig(x^2)
jointrig(sin(x)*cos(x)) | jointrig(sin(x)^2) | jointrig(cos(x)^4) | jointrig(sin(x)cos(y) + cos(x)sin(y))
jointrig(sin(3x)*sin(5x)) | jointrig(2cos(5x)*cos(2x)) | jointrig(x*sin(x)^3) | jointrig(sin(x))
jointrig(sin(x)^50) | jointrig(sin(x)^2/cos(x)) | verify(tan(x)^2 + 1 = sec(x)^2) | verify(sin(2x) = 2sin(x)cos(x))
verify(sin(x)^2 + cos(x)^2 = 1) | verify(cos(3x) = 4cos(x)^3 - 3cos(x)) | verify(sin(x)/(1 - cos(x)) = (1 + cos(x))/sin(x)) | verify(sin(x + y) = sin(x) + sin(y))
verify(sin(x)^2 = sin(2x)) | verify(tan(x) + cot(x) = sec(x)*csc(x)) | verify((x + 1)^2 = x^2 + 2x + 1) | verify((x^2 - 1)/(x - 1) = x + 1)
verify((x + 1)^2 = x^2 + 1) | verify(sin(75°) = (sqrt(6) + sqrt(2))/4) | verify(1 = 2) | verify(sin(x + pi) = -sin(x))
verify(tan(x/2) = sin(x)/(1 + cos(x))) | verify(cos(x)^4 - sin(x)^4 = cos(2x)) | verify(sin(x) < 1) | verify(sin(x))
verify(sqrt(x^2) = x) | verify(sqrt(x^2) = |x|) | verify(sin(x + y)*sin(x - y) = sin(x)^2 - sin(y)^2) | verify(ln(x^2) = 2ln(x))
verify(i*x = x) | verify(sin(10x) = 2sin(5x)cos(5x)) | verify(cos(36°) = (1 + sqrt(5))/4) | onewave(3sin(x) + 4cos(x))
onewave(sin(x) + cos(x)) | onewave(sin(x) - sqrt(3)*cos(x) + 2) | onewave(-sin(2x) + cos(2x)) | onewave(-sin(x) - cos(x))
onewave(5cos(x)) | onewave(-cos(3x)) | onewave(sin(x) + sin(2x)) | onewave(sin(x + pi/3) + cos(x))
onewave(sin(x) - cos(x - pi/2)) | onewave(tan(x)) | onewave(2sin(pi*t) - 5cos(pi*t)) | solve(sin(2x) = 2sin(x)cos(x))
solve(sin(x) = 1/2) | solve(2sin(x)^2 - sin(x) - 1 = 0) | solve(sin(2x) = cos(x)) | solve(cos(2x) = sin(x))
solve(sin(x) + cos(x) = 1) | solve(sin(x)^2 = 1/4) | solve(tan(x)^2 = 3) | solve(3sin(x) + 4cos(x) = 5)
solve(3sin(x) + 4cos(x) = 2) | solve(sin(x) = cos(x)) | solve(sin(x)tan(x) = sin(x)) | solve(2sin(x)tan(x) = 3)
solve(sin(5x) = cos(2x)) | solve(cos(4x) = cos(x)) | solve(sin(3x) + sin(x) = 0) | solve(tan(3x) = tan(x)) | solve(tan(x) = cot(x))
solve(sin(x)^2 + 3sin(x)cos(x) = 4cos(x)^2) | solve(sin(x)cos(x) = 1/4) | solve(sin(x)^2 - sin(x)cos(x) = 1)
solve(cos(x)^2 = 1 + sin(x)) | solve(sec(x) + tan(x) = 1) | solve(sin(x/2) = cos(x)) | solve(cos(x) + cos(2x) + cos(3x) = 0)
solve(1 + cos(x) = sin(x)) | solve(sin(x)^2 + cos(x) = 5) | solve(sin(pi*x/3) = cos(pi*x/3)) | solve(sin(x) = x)
solve(sin(x) = 1/2, 0 <= x < 2pi) | solve(cos(2x) = 1/2, 0 <= x < 2pi) | solve(sin(2x) = cos(x), 0 <= x < 2pi)
solve(sin(x) = 0.3, 0 <= x < 2pi) | solve(3cos(pi/6*t) + 5 = 6.5, 0 <= t < 24) | solve(sin(x) = 1/2, 0 <= x < 360deg)
solve(x^2 = 4, 0 <= x < 5) | solve(2sin(x) > 1) | solve(2sin(x) > 1, 0 <= x < 2pi) | solve(cos(x) >= 1/2) | solve(tan(x) < 1)
solve(tan(x) >= 1, 0 <= x < 2pi) | solve(sin(x)^2 >= 0) | solve(sin(x) >= -1) | solve(sin(x) > -1) | solve(sin(x) <= -1)
solve(sin(2x) < cos(x), 0 <= x <= 2pi) | solve(cos(x) < 3) | solve(x^2 > 4, 0 <= x < 5) | sin(x) = 1/2, 0 <= x < 2pi | sin(acos(3/5))
cos(asin(x)) | tan(acos(x)) | sin(2atan(1/3)) | cos(asin(3/5) + acos(5/13)) | sin(asin(x)) | tan(asin(1/3)) | cos(2asin(x))
solve(sin(x) = 1/2, x > 3) | solve(asin(x) + acos(x) = 1) | solve(sin(x°) = 1/2, 0 <= x < 360) | solve(sin(x) >= 1/2, 0 <= x)
solve(sin(x) = 1/2, 2pi >= x > 0) | solve(sin(x) = 1/2, 2 <= x < 1) | solve(sin(x) = 1/2, 0 <= x < 5000)
solve(sin(x)^2 + sin(x)cos(2x) = cos(x)^3 + 1) | solve(x + y = 2, 0 <= x < 5) | solve(cos(x)=0, 0<x<inf)
solve(2sin(3x + 1) + cos(3x + 1) = 1/2) | solve(sin(x) = 1/2, 0 <= x < 2pi, x) | solve(1/sin(x) > 2)
solve(tan(x)^2 <= 3, -pi/2 < x < pi/2) | tan(asin(3/5) + atan(1)) | sin(asin(1/3) + acos(1/4)) | sin(12atan(1/2)) | sin(200atan(1/2))
2.5sin(pi/6*t) + 4 >= 5.25, 0 <= t < 24
polar(1+i) | polar(-2sqrt(3)+2i) | arg(-3-4i) | (1+i)^10 | (cos(20°)+i*sin(20°))^3 | (2(cos(20°)+i*sin(20°)))*(3(cos(40°)+i*sin(40°))) | zeros(z^3 - 8) | zeros(z^4+4) | zeros(z^3-8i) | solve(z^5=1)
(3,4)+(1,2) | 2*(3,4) | abs([3,4]) | [3,4]+2*[1,-1] | dot((3,4),(1,2)) | abs((3,4)) | (3,4) | (1+sqrt(3)i)^6 | sqrt(3+4i) | sqrt(i)
abs(3+4i) | e^(i*pi/3) | 2e^(i*pi/3) | |[3,4]| | 2*|[1,2]-[3,4]|+1 | |(3,4)| | |[[1,2],[3,4]]| | polar([-3,4]) | polar((0,-2)) | polar(-5)
polar(3-4i) | polar(x+i) | polar(cos(20°)+i*sin(20°)) | polar((2(cos(20°)+i*sin(20°)))*(3(cos(40°)+i*sin(40°)))) | arg(cos(72°)+i*sin(72°)) | frompolar(2,60°) | frompolar(-3,pi/4) | frompolar(5,2) | frompolar(r,t) | frompolar(4,37°)
demoivre(1+i,10) | demoivre(1-i,-3) | demoivre(3+4i,3) | demoivre(cos(20°)+i*sin(20°),3) | demoivre(cos(20°)+i*sin(20°),2) | demoivre(sqrt(3)+i,6) | roots(8i,3) | roots(-4,4) | roots(1,5) | roots(1,8)
roots(3+4i,2) | roots(1+2i,2) | roots(2+11i,3) | roots(1+i,3) | roots(1+2i,3) | roots(-8,3) | roots(32,5) | roots(16,1) | roots(0,2) | norm([1,-2,2])
unit([3,4]) | angle([1,2],[3,-1]) | angle([1,0],[1,1]) | dot([2,3],[-3,2]) | proj([3,4],[1,1]) | norm([a,b]) | norm([1+i,2]) | polar(10^400+i) | roots(10^400,2) | roots(10^400*i+1,2)
roots(10^400+10^400*i,3) | roots(-1,24) | polar(pi+i) | |[x,3]| | abs([1,2])^2 | roots(0,3) | demoivre(0,3) | roots(2,3) | roots(5i,7) | z^2 = 3+4i
z^2 = i | z^3 = 8i | z + 2 = 3i | 2i*z = 4 | z^2 = -4i | z^2 = 4 | z^4 = -4 | zeros(z^2-2i) | (z-1)^2 = 2i | z^2 + 2z = i
z^2 = a*i | i*z + 1 = i*z | 2z^3 + i = 5 | solve(z^2 = 1 + 2i, z) | solve(z^2 = i, w) | x^2 + i = i + 4 | z^5 = 1 + i | sin(z) = i | i = 2 | z^30 = i
w^2 = 3i | 1/z = i | z^2 - 2i*z - 1 = 0 | |[-4, 2]-[-9, -4]|*2 | proj([-6, -7, 1],[-4, 2, 8]) | |[1/2, -5]-[-6, 5]|*3 | angle([sqrt(2), pi],[4, a]) | polar(9-3i) | unit([5, 8]) | dot([5, -7, -3],[-4, -2, 6])
angle([0, -2],[9, -6]) | angle([-1, -2, -9],[2.5, 7, 1]) | demoivre(-7+4i,2) | roots(0+9i,6) | proj([0, -7, 4],[-6, 4, -3/4]) | polar(3+7i) | unit([4, pi, -7]) | unit([-8, 3]) | norm([-3/4, -4]) | frompolar(0,124°)
unit([7, sqrt(2)]) | angle([-5, 1/2, 4],[-7, -4, -2]) | dot([8, 0],[6, 1/2]) | polar([-1, a]) | |[-6, 7]-[3, -5]|*2 | demoivre(sqrt(2)-i,-1) | unit([-7, -3, 3]) | norm([4, -2, -9]) | polar([7, 3]) | polar([7, 7])
roots(4-2i,8) | arg(-6+5i) | demoivre(9-2i,4) | proj([-3, 8, -8],[2, 2.5, 1/2]) | proj([-1, 0, -4],[-9, 8, 1]) | roots(cos(100°)+i*sin(100°),3) | |[-7, 8]-[8, -4]|*4 | unit([-6, 2.5, 1]) | dot([6, 1/2],[3, 2.5]) | roots(0+9i,7)
|[-7, 2]-[-3, -3]|*1 | proj([6, -2, -4],[a, -4, 6]) | roots(5-9i,7) | arg(-3-6i) | |[6, pi]-[-7, 2]|*4 | norm([7, -4, 1]) | frompolar(3,345°) | arg(-5-8i) | frompolar(9,276°) | |[-6, -7]-[6, -2]|*4
norm([2.5, 7]) | |[-7, 8]-[-9, -9]|*2 | dot([2, 1, 5],[-7, sqrt(2), pi]) | polar(-3+5i) | arg(-6+4i) | unit([3, 2.5, 2.5]) | demoivre(cos(100°)+i*sin(100°),5) | roots(cos(100°)+i*sin(100°),8) | roots(-1+sqrt(3)i,8) | |[-5, -2]-[3, -6]|*1
frompolar(-3,388°) | arg(-7-3i) | angle([1/2, -1],[4, 1/2])
triangle(5, 6, 7) | triangle(3, 4, 5) | triangle(0.1, 0.2, 0.3) | triangle(1, 1, sqrt(2)) | triangle(2, 2, 2) | triangle(1, 2, 5) | triangle(1, -2, 2) | triangle(a = 5, b = 7, C = 60°) | triangle(a = 5, b = 8, C = 60°) | triangle(b = 5, c = 8, A = 100°) | triangle(a = 10, B = 40°, C = 60°)
triangle(a = 10, A = 30°, C = 45°) | triangle(c = 10, A = 37.5°, B = 71.2°) | triangle(a = 6, b = 8, A = 35°) | triangle(a = 4, b = 8, A = 30°) | triangle(a = 3, b = 8, A = 30°) | triangle(a = 9, b = 8, A = 30°) | triangle(a = 8, b = 8, A = 30°) | triangle(a = 5, b = 8, A = 130°) | triangle(a = 9, b = 8, A = 120°) | triangle(a = 7, b = 5sqrt(3), A = 30°) | triangle(a = 5, b = 6, c = 7)
triangle(A = 50°, B = 60°, C = 70°) | triangle(A = 50°, B = 140°, c = 7) | triangle(a = 5, b = 7, C = 60) | triangle(a = 5, b = 7, C = 1) | triangle(a = 5, b = 7, C = 200°) | triangle(a = 5, b = 7, D = 60°) | triangle(a = 5, a = 7, C = 60°) | triangle(a = 5, b = x, C = 60°) | triangle(5, b = 7, C = 60°) | triangle(a < 5, b = 7, C = 60°) | triangle(5, 7)
circumradius(3, 4, 5) | circumradius(5, 6, 7) | circumradius(13, 14, 15) | inradius(13, 14, 15) | inradius(5, 6, 7) | inradius(1, 1, 3) | triangle(b = 1/2, c = 3/4, B = 20°) | triangle(a = sqrt(3), B = 45°, C = pi/3) | triangle(a = 1000000, b = 1, C = 0.001°) | triangle(a = i, b = 1, C = 30°)
solve(tan(x) = sin(x)/cos(x)) | solve(1 + tan(x)^2 = 1/cos(x)^2) | solve(sin(x + pi) = -sin(x)) | solve(sin(x)^2 = 1)
simplify(sin(2x) - 2sin(x)cos(x)) | simplify(sec(x)^2 - tan(x)^2) | simplify(1/(1-sin(x))+1/(1+sin(x))) | simplify(cos(x) + sin(x)*tan(x))
simplify(sin(x)^4 - cos(x)^4) | simplify((1 - cos(x)^2)/(1 - cos(x))) | simplify(sin(2x)/sin(x)) | simplify((sin(x) + sin(x)*cos(x))/(1 + cos(x)))
simplify(sin(x)cos(y) + cos(x)sin(y)) | simplify(tan(x) + cot(x)) | simplify(sin(x)*x + cos(x)^2*x^2)
unitcircle(-840°) | unitcircle(90°) | unitcircle(270°) | unitcircle(0) | unitcircle(360°) | unitcircle(45°) | unitcircle(20°)
unitcircle(2) | unitcircle(-1) | unitcircle(100) | unitcircle(x) | unitcircle(2i) | unitcircle(75°) | unitcircle(1000000000)
unitcircle(12.5°) | coterminal(765°) | coterminal(-45°) | coterminal(17pi/3) | coterminal(2pi) | coterminal(30°) | coterminal(-10)
coterminal(sqrt(50)) | quadrant(200°) | quadrant(180°) | quadrant(-100°) | quadrant(5) | quadrant(-3pi/2) | quadrant(1/2)
reference(210°) | reference(135°) | reference(300°) | reference(11pi/6) | reference(3) | reference(4) | reference(6) | reference(180°)
reference(-270°) | reference(33.3°) | sin(reference(210°)) | cos(coterminal(765°)) | solve(sin(pi-x)=1/2) | solve(cos(x+pi)=0)
sin(x+pi)=-sin(x) | diff(sin(x+pi))
pascal(5) | pascal(0) | pascal(-1) | expand((x+2)^5) | expand((2x-1)^4) | expand(3(x+1)^4) | expand((x-y)^6) | expand((x+1)^3) | limit((-1)^n,n,inf)
limit((-1/2)^n,n,inf) | limit(2+(-1/2)^n,n,inf) | limit((-1)^n/n,n,inf) | limit((-2)^n,n,inf) | limit(5(1-(1/2)^n),n,inf) | sum(k^4-k,k,1,n)
sum(k^13,k,1,n) | sum(k^3-2k^2+5,k,0,n) | sum(k^3-2k^2+5,k,1,30) | sum(k,k,-3,n) | sum(n*k,k,1,n) | sum(x*k,k,1,4) | sum((-1/2)^k,k,1,n)
sum((-2)^k,k,1,9) | sum(sqrt(2)^k,k,1,n) | sum(0,k,1,n) | sum(0,k,1,inf) | sum(5,k,1,30) | sum(1/3^k,k,2,2n) | sum(x^k,k,1,8) | sum(pi^k,k,0,n)
sum((k+1)/2,k,1,m) | sum(1/2,k,1,inf) | sum(e^(-k),k,0,inf) | sum((1/2)^k+k,k,0,inf) | sequence(1,8,27,64,125,216) | sequence(1/2,1/4,1/8,1/16)
sequence(3,8,18,38,78) | sequence(100,60,40,30,25) | sequence(2,1,3,4,7,11) | sequence(1,3,7,17,41,99) | sequence(1,2,2,4,4,8)
sequence(1,2,3,6,9,18,27) | sequence(1/2,-1/4,1/6,-1/8) | sequence(2/3,4/5,8/7,16/9) | sequence(0,0,0) | sequence(0,1,0,1) | sequence(x,x^2,x^3)
sequence(1,i,-1,-i) | sequence(1,2,4,8,16,31) | sequence(0,7,26,63,124) | sequence(-5,-1,3) | sequence(5,3,1,-1,-3) | terms(2^n,n,-2,3)
terms(a*n,n,1,3) | terms(n^2,n,3,1) | terms(sin(n*pi/2),n,0,4) | terms(fibonacci(n),n,1,5) | iterate((a+2/a)/2,a,1,5) | iterate(a*n,a,1,6)
iterate(2a,[a,a],[1,1],5) | iterate(b-a,[a,b],[1,2],7) | iterate(x+n,n,1,3) | iterate(a+1,a,1,0) | iterate(a+1,a,1,201) | pascal(1.5) | pascal(61)
pascal(12) | expand((x^2+1)^4) | expand((x+sqrt(2))^4) | expand((x+1/x)^4) | expand((x/2+3)^5) | expand((1-x)^6) | expand(x*(x+2)^4) | expand(-(x+2)^4)
expand((x+1)^2*(x+2)^2) | expand((x+y+1)^4) | limit((-1)^x*x,x,inf) | limit((-3)^x/4^x,x,inf) | limit((-1/2)^x,x,-inf)
gcd(12, 180) | gcd(12,180) | mean(100,200,300) | mean(1,000, 2,000) | isprime(1,009) | gcd(1,000) | [1,200] | [1,000, 2,000] | distance((1,200),(3,400))
(3,200) | ((1,200+3)*2) | f(x)=x^2, f(1,000) | f(x)=x^2, [f(1),f(2)] | log(1,000) | 1,000,000/2 | sum(k,k,1,100) | mean({1,200}) | mean(3,(1,200))
sequence(100,200,300) | mean(2,sqrt(1,600))
sequence(-1/5, -1/4, -1/3, -1/2) | sequence(1/3, 1/2, 3/5, 2/3) | sequence(2, 3/2, 4/3, 5/4) | sequence(-1, 2, 5/4, 8/7) | sequence(1/2, -2/4, 3/6, -4/8) | sequence(1/3, -1/2, 3/5, -2/3) | sequence(1/2, 1/3, 1/7, 1/8)
decimal(comb(12, 9)) | fibonacci(gcd(12, 18)) | mean(gcd(4, 6), 2) | terms(comb(5, k), k, 0, 5) | sum(comb(5, k), k, 0, 5) | sum(fibonacci(k), k, 1, 10) | terms(fibonacci(n), n, 5, 1)
terms(comb(n, 2), k, 0, 2) | terms(k*comb(4, 2), k, 1, 3) | sum(comb(5, k), k, 0, n) | sum(comb(5, k), k, 0, 900) | product(fibonacci(k), k, 1, 5) | factor(mean(1, 3)) | sum(comb(6, k)*x^k, k, 0, 6) | terms(gcd(12, k), k, 1, 6)
2 + | (1 + 2 | foo(3) | solve() | 5 5 | x + "a" | 2x = | gcd(1.5, 2) | [1, 2] + 3 | det([[1, 2, 3]]) | 10^10^10 | 999999!
6y^2 - 4/y^2 + 32 = 0 | conic(4x^2 + 9y^2 - 16x + 18y = 11) | conic(x^2+y^2=25) | conic(2x^2+2y^2-8x=10) | conic(x^2/9-y^2/16=1)
conic(y^2-4x^2-2y-16x=19) | conic(y = x^2) | conic(x^2 - 4x - 8y + 20 = 0) | conic(y^2 = -12x) | conic(x*y = 4) | conic(5x^2 + 4x*y + 8y^2 = 36)
conic(x^2 + 2x*y + y^2 - 8x + 8y = 0) | conic(x^2 - y^2 = 0) | conic(x^2 + y^2 = 0) | conic(x^2 + y^2 = -1) | conic(x^2 = 4) | conic(x^2 = -4)
conic(x^2 - 2x + 1 = 0) | conic(x^2 + 2x*y + y^2 = 4) | conic(x^2 + 3x*y + 2y^2 = 0) | conic(x + y = 1) | conic(x^3 + y = 1) | conic(x^2 + a*y = 1)
conic(x^2 - 4) | conic(sin(x)=y) | conic((0,1), y = -1, 1) | conic((0,1), y = -1) | conic((3,0), x = 12, 1/2) | conic((3,0), x = 4/3, 3/2)
conic((1,1), x + y = 0, 1) | conic((1,1), x = 1, 1) | conic((1,1), x = 0, -1) | conic((1,1), 3) | circle(x^2 + y^2 - 4x + 6y = 12)
circle(x^2 + 4y^2 = 4) | circle((1, 0), (0, 1), (-1, 0)) | circle((1,0),(0,1)) | square(x^2 + y^2 - 4x + 6y = 12) | square(x^2 + 6x = 7)
asymptotes(x^2/9 - y^2/4 = 1) | asymptotes(x^2/9 + y^2/4 = 1) | asymptotes(y = 1/x) | conic(3x^2 + y^2 = 7) | conic(x^2 - 5y^2 + 3x = 2)
conic(sqrt(2)*x^2 + y^2 = 4) | solve(x^2+y^2=25, x^2-y^2=7) | solve(x^2+y^2=25, (x-4)^2+y^2=9) | solve(x^2+y^2=25, (x-7)^2+(y-1)^2=25)
solve(x*y=12, x^2+y^2=25) | solve(4x^2+9y^2=36, x^2+y^2=1) | solve(x^2+y^2=4, y=x^2-2) | solve(x^2+y^2=1, x^2+y^2=4) | solve(x^2+y^2=1, 2x^2+2y^2=2)
solve(x*y=0, x^2+y^2=4) | solve(x+y+z=6, x*y=2, z=3) | asymptotes(y = (2x+1)/(x-3)) | asymptotes(x*y = 4) | conic((0,0), x + 2y = 4, 1/3)
conic(x^2*y^2 = 1) | conic(x = 1) | conic((1,2,3), x = 1, 1) | conic((1,2), x = z, 1) | conic(x^2 + y^2 < 4) | conic(5) | conic(x^2 + x*y + y^2 = 3)
conic(x^2 - 4x*y + 4y^2 + 2x = 7) | conic(-6x^2 + 0x*y + 3y^2 + 6x - 5y = -7) | conic(-5x^2 + 0x*y + 4y^2 - 7x + 0y = 35)
conic(-1x^2 + 0x*y - 3y^2 - 8x + 3y = 1/2) | conic(1x^2 + 0x*y + 8y^2 + 5x + 9y = 49) | conic(-4x^2 + 0x*y + 3y^2 + 9x + 8y = 8)
conic(7x^2 - 8x*y + 8y^2 - 2x - 8y = -49) | conic(2x^2 + 0x*y - 4y^2 - 4x - 3y = -8) | conic(2x^2 + 0x*y + 8y^2 + 9x + 2y = 1/2)
conic(9x^2 + 0x*y + 2y^2 - 5x + 7y = 56) | conic(7x^2 + 5x*y - 3y^2 - 9x - 7y = 0) | conic(8x^2 + 0x*y - 4y^2 - 4x - 3y = 1/2)
conic(3x^2 + 0x*y + 2y^2 - 4x + 6y = -21) | conic(6x^2 + 0x*y + 4y^2 - 1x - 4y = 49) | conic(-7x^2 + 0x*y - 1y^2 + 4x + 5y = 1/2)
conic(-4x^2 + 0x*y + 9y^2 - 1x - 4y = 7) | conic(7x^2 + 0x*y + 3y^2 - 3x - 7y = 35) | conic(6x^2 + 0x*y + 1y^2 - 7x + 4y = 3)
conic(-2x^2 - 6x*y + 3y^2 - 1x - 1y = -56) | conic(1x^2 + 0x*y - 5y^2 + 9x - 4y = 1/2) | conic(0x^2 + 0x*y - 1y^2 - 1x - 1y = 9)
conic(9x^2 + 0x*y - 8y^2 + 5x + 7y = -4) | conic(-3x^2 - 1x*y + 2y^2 + 2x - 2y = 7) | conic(7x^2 + 0x*y - 8y^2 - 4x + 6y = 1/2)
conic(4x^2 + 0x*y - 8y^2 + 9x - 1y = 8) | conic(-6x^2 + 0x*y - 8y^2 - 6x - 9y = 63) | conic(-7x^2 + 0x*y + 7y^2 - 4x - 5y = 49)
conic(7x^2 + 0x*y - 6y^2 + 7x + 7y = -3) | conic(0x^2 + 0x*y + 1y^2 + 2x + 7y = 1/2) | conic(-1x^2 - 1x*y - 7y^2 + 1x + 8y = 0)
conic(5x^2 + 0x*y - 1y^2 + 6x - 1y = -1) | conic(9x^2 + 0x*y + 4y^2 - 9x - 4y = -7) | conic(3x^2 + 5x*y + 5y^2 + 9x + 8y = 1/2)
conic(7x^2 + 0x*y + 3y^2 - 9x + 9y = -6) | conic(-8x^2 + 0x*y + 3y^2 - 3x - 5y = -9) | conic(7x^2 + 2x*y + 6y^2 - 3x + 1y = -14)
conic(1x^2 + 0x*y - 7y^2 - 9x - 3y = -2) | conic(-4x^2 + 0x*y - 6y^2 - 8x - 4y = -8) | conic(-1x^2 + 8x*y + 5y^2 - 6x + 7y = 1/2)
conic(5x^2 + 0x*y - 8y^2 + 1x - 8y = 1/2) | conic(-5x^2 + 0x*y + 5y^2 + 7x + 5y = 1/2) | conic(-3x^2 + 0x*y + 0y^2 + 5x + 2y = 1/2)
conic(0x^2 + 0x*y + 5y^2 + 6x + 5y = 1) | conic(-2x^2 + 0x*y + 8y^2 + 2x + 0y = -35) | conic(-6x^2 + 0x*y - 5y^2 - 3x - 9y = -49)
conic(6x^2 + 0x*y - 4y^2 + 5x - 7y = 14) | conic(-4x^2 + 7x*y + 7y^2 - 6x + 2y = 1/2) | conic(-6x^2 + 0x*y - 9y^2 + 0x - 8y = -49)
conic(-9x^2 + 0x*y + 6y^2 - 9x - 2y = -7) | conic(-6x^2 + 0x*y + 8y^2 - 7x - 8y = 56) | conic(-7x^2 + 0x*y + 5y^2 - 7x + 3y = -35)
conic(0x^2 + 3x*y - 8y^2 + 9x - 2y = 1/2) | conic(0x^2 + 0x*y + 2y^2 - 6x + 4y = -14) | conic(-5x^2 + 0x*y - 6y^2 + 9x - 5y = 35)
conic(-1x^2 + 0x*y - 8y^2 - 9x - 2y = -5) | conic(-6x^2 + 0x*y + 1y^2 + 2x - 6y = 7) | conic(4x^2 + 0x*y + 1y^2 + 3x + 6y = 1/2)
conic(-5x^2 + 0x*y + 6y^2 + 3x + 8y = 3) | conic(3x^2 + 6x*y + 0y^2 - 7x + 6y = 0) | conic(-7x^2 + 0x*y + 3y^2 + 7x + 1y = -28)
conic(9x^2 - 7x*y - 5y^2 - 6x - 2y = 1/2) | conic(-2x^2 + 0x*y + 5y^2 - 7x + 1y = 0) | conic(6x^2 - 9x*y - 2y^2 - 4x + 4y = -21)
conic(-5x^2 + 0x*y + 8y^2 - 7x + 6y = 21) | conic(8x^2 + 0x*y - 5y^2 + 7x + 4y = 1/2) | conic((7, 0), 9x - 2y = -3, 3/4)
conic((1, -7), -4x + 3y = -2, 1) | conic((8, 6), 2x + 3y = -3, 2) | conic((-7, -3), -3x - 4y = 4, 3/4) | conic((3, -5), -2x + 7y = 5, 3/4)
conic((-8, 7), -9x + 3y = -1, 1) | conic((-7, 4), 7x + 2y = 3, sqrt(2)) | conic((-9, -6), -4x - 6y = -5, 1) | conic((-5, 0), 1x + 5y = -7, 1/2)
conic((5, -3), 6x + 9y = 6, 3/4) | conic((-8, -3), 8x - 1y = 1, 1) | conic((0, 2), -2x + 3y = -1, sqrt(2)) | conic((0, -7), -1x + 8y = 9, 1)
conic((-6, 1), 5x - 4y = -2, 2) | solve(-8x^2 + 8y^2 = -20, x^2 + 0x + y^2 = 5) | solve(5x^2 - 6y^2 = -20, x^2 + 9x + y^2 = 3)
solve(1x^2 + 1y^2 = -12, x*y = 8) | solve(-4x^2 - 5y^2 = 0, -6x^2 - 6y^2 = 12) | solve(8x^2 + 1y^2 = -8, y = 0x - 3)
solve(-4x^2 - 5y^2 = -8, 8x^2 - 6y^2 = 21) | solve(0x^2 - 1y^2 = -32, x^2 + 6x + y^2 = 0) | solve(-2x^2 + 4y^2 = 28, x*y = -2)
solve(-3x^2 - 8y^2 = 28, x^2 - 5x + y^2 = -7) | solve(-7x^2 - 8y^2 = 36, y = 0x - 3) | solve(-3x^2 - 5y^2 = 16, x^2 - 1x + y^2 = 4)
solve(4x^2 + 7y^2 = 12, -2x^2 + 7y^2 = -12) | solve(9x^2 - 4y^2 = 24, x^2 + 0x + y^2 = 0) | solve(-4x^2 + 6y^2 = -32, x*y = 1)
solve(5x^2 - 9y^2 = 8, x*y = 6) | solve(6x^2 + 0y^2 = -32, x*y = 7) | solve(-5x^2 - 6y^2 = -4, x^2 - 5x + y^2 = 8)
solve(6x^2 + 7y^2 = 24, 6x^2 - 9y^2 = -3) | solve(4x^2 - 2y^2 = -32, y = -9x + 7) | solve(-7x^2 + 1y^2 = 0, x*y = 0)
solve(2x^2 - 2y^2 = 0, y = -1x - 2) | solve(8x^2 - 3y^2 = 32, -9x^2 + 8y^2 = 27)
eliminate(x = 3cos(t), y = 2sin(t)) | eliminate(x = 2t + 1, y = t^2) | eliminate(x = t^2, y = t^4 + 1) | eliminate(x = t^2 - 1, y = t)
eliminate(x = t^2 + t, y = 2t - 3) | eliminate(x = e^t, y = e^(2t)) | eliminate(x = 3e^t, y = 2e^(-t) + 1) | eliminate(x = sqrt(t), y = t - 4)
eliminate(x = 1 + 2cos(t), y = 3 + 2sin(t)) | eliminate(x = 5sin(2t), y = 5cos(2t)) | eliminate(x = cos(t), y = cos(2t))
eliminate(x = cos(t), y = sin(t)^2) | eliminate(x = 2cos(t)+1, y = 4cos(t)) | eliminate(x = cos(t)+sin(t), y = cos(t)-sin(t))
eliminate(x = cos(t)+sin(t), y = 2cos(t)-sin(t)) | eliminate(x = cos(3t), y = sin(2t)) | eliminate(x = t - sin(t), y = 1 - cos(t))
eliminate(x = 20t, y = 15t - 5t^2) | eliminate(x = 3, y = 2t) | eliminate(x = t^3, y = t^2) | eliminate(x = 1/t, y = t^2)
eliminate(x = t^3 - t, y = t^2) | eliminate(x = a*t, y = t) | eliminate(x = 2t) | eliminate(y = 5 - t, x = 1 + 3t) | eliminate(x = t + 1/t, y = t - 1/t)
eliminate(x = 3sin(pi*t/6), y = 3cos(pi*t/6)) | eliminate(x = (t-1)^2, y = t + 2) | plane((1, 0, 0), (0, 2, 0), (0, 0, 3))
plane((1, 2, 3), (4, 5, 6), (7, 8, 9)) | plane((1, 1, 1), [2, -1, 3]) | plane(2x + 3y + z = 6) | plane(2x - z = 0) | plane(z = 4) | plane(x*y + z = 1)
plane(5) | plane(x + w = 1) | plane((0,0,0),(1,1,0),(0,1,1)) | sphere(x^2 + y^2 + z^2 - 2x + 4z = 4) | sphere(2x^2 + 2y^2 + 2z^2 - 4x = 6)
sphere(x^2+y^2+z^2 = 0) | sphere(x^2+y^2+z^2 = -3) | sphere(x^2+y^2 = 3) | sphere(x^2+y^2+2z^2 = 3) | sphere((1, -2, 3), 4) | sphere((1, 2), 4)
sphere((1,2,3), -1) | dist((1, 2, 3), 2x + 2y + z = 0) | dist((1, 2), 3x + 4y = 1) | dist((1, 2), y = 2x) | dist((1, 2), y = x + 3) | dist((1,2,3), 4)
dist((1,2,3),(4,6,3)) | line((1, 2, 3), (4, 6, 3)) | line((1, 2, 3), (1, 2, 3)) | line((1,2),(3,8)) | area((0,0,0),(3,0,0),(0,4,0))
area((1,2,3),(4,5,6),(0,0,1)) | area((0,0),(4,0),(4,3)) | cross([1, 2, 3], [4, 5, 6]) | cross([1, 2, 3], [2, 4, 6]) | cross([1,0,0],[0,1,0])
cross([a, 2, 3], [4, 5, 6]) | cross([1,2],[3,4]) | cross(cross([1,2,3],[4,5,6]),[1,0,0]) | sphere(2*(x^2+y^2+z^2)+(-8)*x+(9)*y+(-3)*z = 30)
sphere((7, -2, -8/2), 2) | eliminate(x = 3t^3, y = sqrt(t+3)) | eliminate(x = sqrt(t+3), y = -3e^(-t)) | eliminate(x = 7t^3, y = 6t^2-1t-7)
sphere((-7, 3/2, 2/3), 4) | dist((6/1, 5), (-7)*x+(2)*y = -2) | eliminate(x = sqrt(t+3), y = 5t^3) | sphere(3*(x^2+y^2+z^2)+(2)*x+(4)*y+(-3)*z = 19)
cross([-4, -8, 2], [-9/4, 5, 6]) | dist((1, 4), (2)*x+(-9)*y = -2) | dist((9, 3/4, 7), (6)*x+(-8)*y+(-3)*z = -3)
eliminate(x = 6-6cos(3t), y = -5+1sin(1t)) | eliminate(x = 5e^(-t), y = 6t^2-2) | plane((-6/1, -3, -5/2), (-6/1, 5, 5/1), (-6/1, 8, -4))
eliminate(x = 7e^(1t)+2, y = -8e^(-t)) | plane((-1/3, 5, 0), (0, -8/3, -6)) | eliminate(x = -3t^2+6t-9, y = 2t^2-7t-6)
dist((-2/1, 7/4), (9)*x+(9)*y = -4) | area((7, 1/3, -5), (9, 1, 3/4), (2/1, 9, 3)) | eliminate(x = 4-4t, y = -6t^2-7t+3)
plane((-3, -1/2, -9/4), (-2/4, 2, -8)) | sphere(3*(x^2+y^2+z^2)+(8)*x+(3)*y+(7)*z = 33) | plane((-6)*x+(-5)*y+(6)*z = -1)
plane((8)*x+(-6)*y+(5)*z = -3) | plane((-7/4, -1, -2), (-2, -4/2, -4), (-5, 9, -4)) | plane((3, -8, 6), (2/4, -5, -1/2), (-2, -3, -4/4))
plane((5, -5, -2), (5/3, -7, 7)) | plane((-8, 3, 4), (1, -3, -1), (1, 1, -8)) | area((6/3, -2/4, 6), (-1, 7/2, -6), (-3, -7, 2))
dist((-7/4, -9/2), (-3)*x+(-6)*y = 5) | dist((4, 8/2, 0), (4)*x+(4)*y+(-3)*z = -6) | eliminate(x = 9e^(-t), y = sqrt(t+0))
plane((7)*x+(3)*y+(-6)*z = 0) | plane((-4/2, 6/1, -7), (-1, 6, 5/2)) | eliminate(x = sqrt(t+0), y = -6e^(-t)) | plane((-9)*x+(5)*y+(3)*z = 5)
line((-6/2, 8, -8), (-4, -8, 1)) | eliminate(x = sqrt(t+1), y = -5e^(-t)) | sphere((8/1, 1/2, -4), 8) | sphere((6/2, -9, -2), 5)
sphere(1*(x^2+y^2+z^2)+(1)*x+(-7)*y+(8)*z = 5) | sphere(3*(x^2+y^2+z^2)+(1)*x+(-8)*y+(2)*z = 9) | dist((-3, 7/2), (2)*x+(0)*y = 3)
cross([7, 5, 5], [-9, -9/4, -7]) | eliminate(x = -2t^2+3, y = -3t^2+6) | sphere(3*(x^2+y^2+z^2)+(-4)*x+(7)*y+(7)*z = 13)
eliminate(x = 6cos(t)-3sin(t), y = -1cos(t)+7sin(t)) | eliminate(x = 5-3sin(3t), y = 3+7cos(1t)) | eliminate(x = 3e^(-t), y = -1e^(-t))
eliminate(x = -7-3cos(2t), y = -6t^2+1) | eliminate(x = -1cos(t)-4sin(t), y = -1+5sin(1t)) | plane((9)*x+(5)*y+(3)*z = -4)
eliminate(x = 1+7t, y = -8+7t) | eliminate(x = 1-1sin(2t), y = -7-9t) | plane((-5)*x+(6)*y+(-7)*z = -9) | cross([5, 6, 8/3], [9/3, 5, -5])
line((9, 1/3, -7/1), (6, 7/3, -2/4)) | plane((1/4, 6, -9), (-8/3, -3/3, 5/4), (8/2, 6, 6/2)) | eliminate(x = 2+9sin(1t), y = 1-7sin(2t))
gauss(x + y + z = 6, 2x - y + z = 3, x + 2y - z = 2) | gauss(x + y + z = 6, x - y + z = 2, 2x + 2z = 9)
gauss(x + y + z = 6, x - y + z = 2, 2x + 2z = 8) | gauss(3 = 3) | gauss(x) | cramer(x + y = 1) | apart(x + 1) | apart((x + 1)/(x^2 + x))
apart(sin(x)/x) | apart(x/y) | inverse([[2, 1], [5, 3]]) | inv([[1, 2], [2, 4]]) | det([[1, 2, 3]]) | matmul([[1, 2]], [[1, 2]])
det([[1, 6, 1], [0, 3, 0], [1, -5, -1]]) | inverse([[-6, 6/2, 6], [-1, 1/4, 6], [3, -6, 1]]) | apart(((4)x^0 + (3)x^1)/(x^3*x*(2x - 5)))
inverse([[3, -6], [0, -6/2]]) | matmul([[-3], [0]], [-3]) | det([[-5, 5], [-6, 1/5]]) | matmul([[-6, 5]], [[x+1, -2, -6], [-5, -4, -5]])
det([[2, -6/3], [3, 5]]) | augmented((5)x + (-2)y = -6, (-6)x + (-6)y = 9) | matmul([[-5/4, -3, 0, 0], [3, -3, 2, -2]], [-6, 1, -4, -3])
matmul([[3], [3], [3]], [-1]) | inv([[1, -5, -4], [-3, 2, -6], [4, 3, 3]]) | matmul([[-4], [-4]], [[3, 6]])
apart(((-2)x^0 + (5)x^1)/((x + 3)^2*(x^2 + x + 2)^3*(x - 2))) | det([[6]]) | det([[-2, -6/3, 5], [2, -6, -2], [-3, -4, 6]])
apart(((-5)t^0 + (-1)t^1 + (6)t^2 + (6)t^3 + (6)t^4)/((t^2 + t + 3)*t^3)) | matmul([[0/3, -3, -6], [6, -5, 3], [4, -3/4, a]], [[1], [-6], [-3]])
inv([[-5/2, -1/5], [-6, 3]]) | matmul([[4, 4, 5], [3, -5/3, 0], [-4, -1, 2]], [x+1, 5, 5]) | apart(((3)x^0)/((3x + 5)*(x^2 + 6)*(x + 1)))
matmul([[6, -6, 6], [-6, -2, -1], [-5, -3/3, -6/5]], [[-4], [-3], [-2]]) | inverse([[0/3, 4], [6, 0]]) | inv([[2, -4], [0, 0]])
matmul([[3, 6/2, -1], [-1, 0, 5], [1, -2, 5], [-4, -5, 6]], [-1, 1, -3]) | apart(((-6)t^0 + (1)t^1)/((t + 3)))
inv([[-3, -4, sqrt(2)], [2, 0, 0], [3, 3, 1]]) | matmul([[-2, -6, 4, -6], [-1, -3, 3, 6]], [5, -4, 0/3, 6])
apart(((-6)t^0 + (6)t^1 + (-4)t^2)/((3t + -2)*(3t + 1)*(t^2 + 3))) | det([[0, x+1], [0, 4/3]])
gauss((0)x + (-3)y = -1, (5)x + (1)y = -2, 2((0)x + (-3)y) = 1) | augmented((-3)x + (-4)y = -12, (5)x + (-4)y = -12) | matmul([[3, 6, 2]], [-3, 4, 4])
matmul([[0, -6], [-4, -3]], [[0, 0, 4/3, 4/5], [-2, a, -2/3, 4]]) | det([[-2/2, 3, 5], [4, 3, 2], [4, 1, -2/2]])
matmul([[-1, -3]], [[-5, 0, -3/2], [3, 0, 0]]) | det([[-2/3, -2], [5, -6]]) | cramer((6)x + (-1)y + (-6)z = 5)
cramer((-6)x + (0)y = -2, (-5)x + (-6)y = -7) | det([[a, -1, -1], [1, -3, 5], [5, -4, 1]]) | matmul([[0, -4], [1, -2]], [[-5, 3, -3], [5, 3, 6]])
inverse([[-1/5, 5], [3, 6]]) | det([[4/2, 1], [2, -5]]) | det([[0, sqrt(2)], [4, 0]]) | gauss((0)x + (1)y = -5, 2((0)x + (1)y) = -7)
matmul([[-5]], [[-4]]) | det([[1, 4, 4/3], [-2, -2, -6], [3, -2, 5]]) | inverse([[a]]) | gauss((-6)x + (1)y + (-1)z = -5, (3)x + (-4)y + (0)z = 0)
inv([[5, -2, -6/3], [-5/5, 4, -4/4], [-3, 6, 0]]) | cramer((-2)a + (2)b + (0)c + (-6)d = 8, (3)a + (4)b + (-5)c + (1)d = -8)
augmented((6)x + (5)y = -3, (3)x + (-5)y = -2, (3)x + (3)y = 7) | det([[-4/4]]) | gauss((4)x + (3)y = -11, (3)x + (-4)y = 2)
det([[1, 6, 0], [3, 6, -4], [0, 5, a]]) | apart(((-3)x^0)/((x + 4)^2*(x - 3)*(3x + 5))) | matmul([[-2], [-1]], [[-2]]) | det([[-5, -3], [-5, 0]])
matmul([[3, -5, -1, -3], [1, 1, -3, -5]], [3, 6, 2, 0]) | cramer((-2)x + (-2)y = -12, (0)x + (-5)y = 10) | det([[-3, -1], [-2, -3]])
matmul([[-2, a], [-2, 6], [-3, -5]], [[4, a], [-6, -1]]) | matmul([[6, 3], [0, 2]], [[5, 1, -1], [-5, -6, a]])
cramer((5)x + (6)y = -4, (2)x + (-5)y = 12) | matmul([[-2], [-4], [0]], [[2, 5, -5, -4]]) | gauss((-6)x + (6)y + (-1)z = 7, (6)x + (-6)y + (-1)z = 1)
apart(((2)x^0 + (4)x^1 + (-6)x^2)/((x^2 + 5)*(x + 1))) | apart(((1)x^0 + (0)x^1)/((x^2 + 1))) | gauss((3)x + (0)y = 1, 2((3)x + (0)y) = 2)
matmul([[2], [4]], [[3]]) | cramer((-4)x + (6)y = -12, (-5)x + (-6)y = 3) | matmul([[6, -2, 0, 2]], [[6, 3/4], [-2, -2], [1, 1], [-3, 2]])
inverse([[-1]]) | det([[3, -3, 4/3], [x+1, 6, -2], [0, 4, 0]]) | apart(((2)t^0)/((3t + 4))) | inverse([[1, 6, 0], [2/4, -1, 5], [6, 4, 3]])
matmul([[3, -6, 0]], [2, 1, -1]) | matmul([[2, 4, 1], [0, 2, 5], [a, 5, x+1], [-2, -6, -4/3]], [x+1, -1, -4])
apart(((1)x^0 + (-5)x^1)/((x - 4)^2*(x^2 + 1)^3*(x - 3))) | cramer((4)x + (1)y = -12, (-6)x + (5)y = 3) | matmul([[-1], [2], [-4]], [6])
inverse([[6, -2/3, a], [4, 3/2, 3], [-1, -5, a]]) | inverse([[1, 5, -6], [-3, 4, -3], [-4, -4/5, -6]]) | det([[3, 6], [6, 6]])
apart(((4)x^0 + (0)x^1)/((x + 3)*(x^2 + x + 2)^3*(x^2 + x + 3))) | inverse([[6, -4, 6], [6, -5, -5], [4, -4, 3]]) | inv([[4, 3], [0, 5/3]])
matmul([[4, -1], [-3, 0]], [-5, 0]) | gauss((2)x + (0)y = 2, 2((2)x + (0)y) = 4) | matmul([[2, -5], [-4, -2]], [[4, -3, -1], [-1, 3, 4]])
limit((x^2-4)/(x-2), x, 2) | limit((sqrt(x+9)-3)/x, x, 0) | limit((x-9)/(sqrt(x)-3), x, 9) | limit((1/(2+x)-1/2)/x, x, 0) | limit(1/(x-1)-2/(x^2-1), x, 1) | limit((x+1)/(x-2), x, 2) | limit((x+1)/(x-2), x, 2, left) | limit(5/(x-1)^2, x, 1)
limit((x^2-4)/(x-2)^3, x, 2) | limit((3x^2-5x+1)/(6x^2+7), x, inf) | limit((5x+1)/(x^2-3), x, -inf) | limit((x^3+1)/(x^2-3), x, -inf) | limit(4x^3-x, x, inf) | limit(sin(x)/x, x, 0) | limit(x^2+1, x, 3) | limit(abs(x)/x, x, 0)
limit(floor(x), x, 2) | limit(1/x, x, 0, up) | limit(((x+h)^2-x^2)/h, h, 0) | limit(e^(1/x), x, 0) | limit((sqrt(x+3)-2)/(x-1), x, 1) | near(sin(x)/x, 0) | near((x^2-4)/(x-2), 2) | near((2x+1)/x, inf)
near(abs(x)/x, 0) | near(ln(x), 0) | near(1/x, 0) | bisect(x^2-2, 1, 2) | bisect(x^3-x-1, 1, 2, 3) | bisect(x^2-1, 0, 2) | bisect(x^2+1, 0, 2) | bisect(x-3, 3, 4)
bisect(cos(x)-x, 0, 1, 20) | diffquotient(x^2) | diffquotient(x^2, 3) | diffquotient(1/x) | diffquotient(sqrt(x)) | diffquotient(x^3-2x) | diffquotient(sin(x)) | diffquotient(5)
diffquotient(3x-1) | diffquotient(1/(x+1), 2) | diffquotient(sqrt(x), 4) | diffquotient(abs(x), 0) | diffquotient(sqrt(x), 0) | rectangles(x^2, 0, 3, 6) | rectangles(x^2, 0, 3, 6, left) | rectangles(x^2, 0, 3, 3, middle)
rectangles(x^2, 0, 3, n) | rectangles(x^2, 0, 3, n, left) | rectangles(2x+1, 1, 4, n) | rectangles(sqrt(x), 0, 1, 100) | rectangles(sqrt(x), 0, 1, 4) | rectangles(4-x^2, -2, 2, 4) | rectangles(5, 0, 2, n) | rectangles(sin(x), 0, pi, 4)
rectangles(1/x, 0, 1, 4, left) | rectangles(1/x, 1, 2, n) | sin(1/x),x,0,1 | sin(x),x,inf | cos(1/x),x,0 | x*sin(1/x),x,0 | x-sqrt(x^2+4x),x,inf | x+sqrt(x^2+4x),x,-inf
sqrt(4x^2-3x)+2x-1,x,-inf | 2x-sqrt(4x^2+x+1),x,inf | sqrt(x^2+1)/x,x,-inf | sqrt(4x^2+1)/(x+3),x,inf | (x+1)/(x-2),x,2 | (x+1)/(x-2),x,2,-1 | (x+1)/(x-2),x,2,1 | -3/(x-2)^2,x,2
(1+1/x)^x,x,inf | tan(x),x,pi/2,-1 | floor(x),x,2,-1 | sin(x)/x,x,inf | x^2*sin(1/x),x,0 | (5x+sin(x))/x,x,inf | ln(x),x,0,1 | ln(x),x,0
ln(x),x,inf | ln(2-x),x,2,-1 | e^(1/x),x,0 | e^(1/x),x,0,-1 | e^(-1/x^2),x,0 | 1/(1+2^(1/x)),x,0,1 | e^x/x^3,x,inf | x^20/e^x,x,inf
x^3*2^x,x,-inf | 2^x/3^x,x,inf | (x^2-1)/(x-1)+1/1000000000*x,x,1 | ((x+h)^2-x^2)/h,h,0 | (1/(x+h)-1/x)/h,h,0 | (sqrt(x+h)-sqrt(x))/h,h,0 | (3(x+h)^2-2(x+h)-3x^2+2x)/h,h,0 | (x^2-a^2)/(x-a),x,a
x^2+3,x,a | (x^2-2)/(x-sqrt(2)),x,sqrt(2) | sin(5x)/(3x),x,0 | (1-cos(x))/x,x,0 | (1-cos(x))/x^2,x,0 | sin(x)*ln(x),x,0,1 | x*ln(x),x,0 | x^x,x,0,1
3+sin(x),x,inf | 2x+sin(x),x,inf | sin(x)^2+cos(x)^2,x,inf | e^(-x)*sin(x),x,inf | sin(x)/(2x)+4,x,inf | cos(1/x)*(x^2-x),x,0 | abs(x^2-4)/(x-2),x,2 | (x^2-4)/(x^2-4x+4),x,2
(x-1)^3/(x-1)^2,x,1 | atan(1/x),x,0 | atan(x),x,inf | 1/x-1/x^2,x,0 | ln(x)/x,x,inf | e^x-x^3,x,inf | x^2-x,x,inf | sin(1/x)*cos(1/x),x,0
sin(x)*x,x,inf | sin(1/x)/x,x,0 | sin(x+1/x)-sin(x),x,inf | 2x-ln(x),x,inf | 3e^x-e^(2x),x,inf | (x^2-4)/(x-2)^3,x,2 | 5/(x-1)^2,x,1 | ((x+h)^2*(x+h)-x^3)/h,h,0
(1/(x+h)^2-1/x^2)/h,h,0 | (sqrt(2x+2h+1)-sqrt(2x+1))/h,h,0 | sin(x+h),h,0 | (sin(x+h)-sin(x))/h,h,0 | (a*x^2-a)/(x-1),x,1 | 1/h+x,h,0 | sqrt(x),x,0,-1 | 1/x,x,0,1
1/(x^2-1),x,1,-1 | x/sqrt(x^2+1),x,-inf | (sqrt(x+9)-3)/x,x,0 | (sqrt(x)-2)/(x-4),x,4 | abs(x),x,-inf
diff(x^2*sin(x)) | diff((2x + 1)/(x - 3)) | diff((x^2 + 1)^5) | diff(sin(3x^2)) | diff(e^(-x^2)) | diff(ln(x^2 + 1)) | diff(sqrt(x + sqrt(x))) | diff(x^4 - 3x^2 + 7)
diff(1/x^3) | diff(5) | diff(x) | diff(a*x^2 + b*x + c) | diff(2^x) | diff(x^x) | diff(x*e^x*sin(x)) | diff(sin(cos(x)))
diff(asin(x)) | diff(atan(3x)) | diff(tan(x)) | diff(log(x)) | diff(abs(x)) | diff(x^5, x, 3) | diff(sin(x), x, 4) | diff(t^2*x, t)
diff(x^2*y, y) | diff(ln(sin(x))) | diff(sin(x)/x) | diff(x^2/(x^2 + 1), x, 2) | diff(cbrt(x)) | diff((x + 1)^2*(x - 1)^3) | diff(e^x/(1 + e^x)) | diff(a^(1/x^2))
diff(cos((3x - 2)*tan(1 - x^2))) | diff(x, x, 21) | diff(3 = x) | tangent(x^2, 3) | tangent(sqrt(x), 4) | tangent(cbrt(x), 0) | tangent(x^2 + y^2 = 25, (3, 4)) | tangent(x^2 + y^2 = 25, (5, 0))
tangent(x^2 + y^2 = 25, (1, 1)) | tangent(x^2 + y^2 = 25) | tangent(x^3 + y^3 = 6x*y, (3, 3)) | tangent(abs(x), 0) | normal(x^2, 1) | normal(x^2, 0) | normal(x^2 + y^2 = 25, (3, 4)) | normal(sin(x), pi/2)
normal(cbrt(x), 0) | normal(x*y = 6, (2, 3)) | implicit(x^2 + y^2 = 25) | implicit(x^2 + y^2 = 25, (3, 4)) | implicit(x^2 + y^2 = 25, (5, 0)) | implicit(x^2 + y^2 = 25, (3, 5)) | implicit(x^3 + y^3 = 6x*y) | implicit(sin(x*y) = x)
implicit(x = 3) | implicit(x^2 = y^2, (0, 0)) | implicit(x^2 + 1) | implicit(e^y = x) | implicit(y^5 + y = x) | implicit(x^2*y + x*y^2 = 6, (1, 2)) | implicit(sqrt(x) + sqrt(y) = 3, (4, 1)) | implicit(x^2 + z^2 = 1)
logdiff(x^x) | logdiff(x^sin(x)) | logdiff((x + 1)^3*sqrt(x)/(x^2 + 1)) | logdiff(x^2*e^x) | logdiff(5x) | logdiff(x + 1) | logdiff(sin(x)) | logdiff((2x - 1)^4/x^3)
climbs(x^3 - 3x) | climbs(1/x) | climbs(ln(x)) | climbs(x*e^(-x)) | climbs(sin(x)) | climbs(5) | climbs(8ln(x) - x^2) | climbs(a*x^2)
bends(x^3 - 6x^2 + 9x + 1) | bends(x^4) | bends(e^(-x^2)) | bends(2x + 1) | bends(sin(x)) | bends(x^2/(x - 1)) | extremes(x^2 - 8ln(x)) | extremes(cbrt(x)^2)
extremes(x^3 - 3x, -3, 2) | extremes(2, 1, x^2) | extremes(sin(x), 0, 2pi) | extremes(1/x, -1, 1) | extremes(abs(sin(x)), 1, 4) | extremes(tan(x), 1, 2pi) | extremes(x^2, 3, 3) | extremes(sqrt(x^2 - 1), -2, 2)
sketch(x^3 - 3x) | sketch(x^2/(x - 1)) | sketch(x*e^(-x)) | sketch(ln(x)/x) | meanvalue(x^3, 0, 2) | meanvalue(abs(x), -1, 2) | meanvalue(3x, 0, 1) | meanvalue(1/x, -1, 1)
linearize(sqrt(x), 4, 4.1) | linearize(sin(x), 0) | linearize(abs(x), 0) | newton(x^2 - 2, 1) | newton(cos(x) = x, 1) | newton(x^3 - 2x + 2, 0) | newton(x^2 - 4x + 1, 2) | newton(x^2 - 2, 1, 99)
lhopital((1 - cos(x))/x^2, x, 0) | lhopital(x*ln(x), x, 0, right) | lhopital((1 + 1/x)^x, x, inf) | lhopital(x^2/e^x, x, inf) | lhopital((x + 3)/(x + 1), x, 0) | limit(x*sin(1/x), x, inf) | solve(diff(x*e^x) = 0) | solve(2x*ln(x) + x = 0)
solve(abs(x^2 - 2x) = 3) | solve(ln(x^2 - 3x) = 1) | solve(sin(x^2 - x) = 1/2) | solve(abs(x^3 - x) = 0) | solve(cbrt(x^2 - 2x) = 2) | solve(abs(x/(x + 1)) = 2) | factor(x^2*e^x + x*e^x) | factor(2x*sin(x) - sin(x))
integrate(x^2 + 1/x) | integrate(sqrt(x)*(x - 1)) | integrate(x*e^x) | integrate(e^x*sin(x)) | integrate(1/(x^2 - 1)) | integrate(tan(x)) | integrate(sin(x)^2) | integrate(e^(-x^2)) | integrate(x^3*sqrt(x^2 + 1)) | integrate(abs(x)) | integrate(5)
integrate(x^2, 0, 3) | integrate(abs(x^2 - 4x + 3), 0, 4) | integrate(1/x^2, -1, 1) | integrate(sqrt(4 - x^2), -2, 2) | integrate(1/(x^2 + 1), 0, inf) | integrate(x^2, 3, 0) | integrate(ln(x)/x, 1, e)
usub(2x*cos(x^2), x^2) | usub(x*sqrt(x + 1), x + 1) | usub(2x*sqrt(x^2 + 5), x^2 + 5, 0, 2) | usub(cos(x^2), x^2) | usub(x, 3)
areabetween(x + 2, x^2) | areabetween(x^3, x) | areabetween(sin(x), cos(x), 0, pi) | areabetween(x, x + 1) | areabetween(x^2, 0, 0, 3)
avgvalue(x^2, 0, 3) | avgvalue(sin(x), 0, 2pi) | avgvalue(1/x, -1, 1) | avgvalue(x, 2, 2)
fromslope(2x, 1, 5) | fromslope(1/x, 1, 2) | fromslope(1/x, 0, 2) | fromslope(e^(-x^2), 0, 1)
diffint(cos(t^3), t, 0, x^2) | diffint(e^(t^2), t, x, 4) | diffint(1/t, t, x, 2x)
solve(atan(x^2 + 1)*ln(sin(x)) = cos(x))
byparts(x*e^x, x) | byparts(x^2*ln(x), ln(x)) | byparts(x*cos(x), x, 0, pi) | byparts(x*e^x) | byparts(ln(x), 1, e)
trapezoid(x^2, 0, 3, 6) | trapezoid(x, 0, 4, 2) | simpson(e^(-x^2), 0, 1, 4) | simpson(x^3, 0, 2, 3) | simpson(1/x, 1, 2, 4) | trapezoid(1/x, 0, 1, 4)
volume(sqrt(x), 0, 4) | volume(x, x^2) | volume(1/x, 1, inf) | volume(x, x^2 - 1) | shells(x^2, 0, 2) | shells(x, x^2, 0, 1) | shells(x^2, -1, 1)
arclength(cosh(x), 0, 1) | arclength(2x^(3/2)/3, 0, 3) | arclength(cos(t), sin(t), 0, 2pi) | arclength(sin(x), 0, pi) | surface(sqrt(x), 0, 2) | surface(x, -1, 1)
centroid(4 - x^2, 0) | centroid(x, x^2) | centroid(x^2, 0, 2) | polararea(1 + cos(t), 0, 2pi) | polararea(2cos(t), 0, pi)
integrate(1/x^2, 1, inf) | integrate(1/x, 1, inf) | integrate(1/sqrt(x), 0, 1) | integrate(1/(x*ln(x)^2), e, inf) | integrate(x*(x - ln(x))) | integrate(tan(x)^4) | integrate(sin(x)^2/cos(x)^2)
limit(1/ln(x), x, inf) | limit(1/tan(x), x, pi/2) | sinh(-1) | tanh(-x) | cosh(-x)
converges(1/n^2) | converges(1/n) | converges((-1)^n/n) | converges(n^2/2^n) | converges(n!/n^n) | converges(1/(n*ln(n)), n, 2) | converges((n/(2n+1))^n) | converges(sin(n)/n^2) | converges(n/(n+1))
converges(sin(n)/n) | converges(x^n) | converges(1/(n^2-4)) | converges(sqrt(n+1) - sqrt(n)) | converges(1 - cos(1/n)) | converges((1+1/n)^(-n^2)) | converges(0*n)
interval((x-2)^n/(n*3^n), n, x) | interval(x^n/n!, n, x, 0) | interval(n!*x^n, n, x) | interval((2x+1)^n/sqrt(n), n, x) | interval(x^(2n)/4^n, n, x, 0) | interval(n, n, x) | interval(sin(x)^n, n, x)
partialsums(1/n^2, n, 1, 10) | partialsums((-1)^n/n!, n, 0, 8) | partialsums(1/n, n, 1, 100) | partialsums(n, n, 1, 500) | partialsums(x^n, n, 1, 5)
sum(1/n^2, n, 1, inf) | sum(1/n^4, n, 3, inf) | sum(1/n^3, n, 1, inf) | sum(1/(n*(n+1)), n, 1, inf) | sum((-1)^n/(2n+1), n, 0, inf) | sum(n^2/n!, n, 0, inf) | sum(n/2^n, n, 1, inf) | sum((-1)^n/(2n)!, n, 0, inf)
sum(x^n/n!, n, 0, inf) | sum(x^n/n, n, 1, inf) | sum(n*x^n, n, 1, inf) | sum(1/((2n+1)*4^n), n, 0, inf) | sum(sin(n)/n^2, n, 1, inf) | sum(x^n/n^2, n, 1, inf) | sum(n^2*e^(-n), n, 1, inf)
taylor(sin(x), 0, 5) | taylor(ln(x), 1, 4) | taylor(e^x, 0, 0) | taylorerror(sin(x), 0, 5, 1) | taylorerror(e^x, 0, 3, 1/2) | taylorerror(a*x, 0, 1, 1)
powerseries(e^x) | powerseries(x*e^(-x^2), 0) | powerseries(sin(x)/x) | powerseries(ln(x), 2) | powerseries(1/x, 2) | powerseries(1/(1+x^2)) | powerseries(x^2/(3-x)^2) | powerseries(e^x*sin(x)) | powerseries(x^2)
limit(n!/n^n, n, inf) | limit(-n!, n, inf) | limit((-2)^n/n!, n, inf) | limit((-1)^n*2^n, n, inf) | limit(a^n/n!, n, inf) | e^(i*pi/3) | 3e^(i*pi/4) | e^(-i*pi/2) | e^(i*pi/7) | product(k/(k+1), k, 1, n)
y' = 2y, y(0) = 3 | y' = 2x*y | dy/dx = -x/y, y(0) = 5 | y' = y^2, y(0) = 1 | y' + y = x | x*y' + y = x^2, y(1) = 2 | y' + y = y^2*e^x | y' = y/x + y^2/x^2 | P' = 0.4P*(1 - P/500), P(0) = 50 | y' = sin(x*y)
2x*y + (x^2 + 2y)*y' = 0 | y' = (x + y)^2 | T' = -0.1*(T - 20), T(0) = 90 | y' = k*y, y(0) = a | y' = y - y^3 | y(0) = 3, y' = y | y''' = y | diff(y') | y' = y*(x - 1)^2, y(0) = 2
y'' - y' - 6y = 0, y(0) = 1, y'(0) = 8 | y'' - 4y' + 4y = 0 | y'' + 2y' + 5y = 0 | y'' + 4y = 4cos(2x), y(0) = 0, y'(0) = 0 | y'' + 3y' + 2y = 4x | y'' - y = 6e^x | y'' + y = 1/cos(x) | x^2*y'' - 2y = 0 | d^2y/dx^2 = 6x | y'' = x*y
dsolve(y' = 3x^2) | issolution(y = 5/x, x*y' + y = 0) | issolution(y = x^2, y' = 2y) | issolution(y = sin(x), y'' + y = 0) | rests(y' = y*(3 - y)) | rests(y' = y^2) | rests(y' = y^2 + 1) | rests(y' = x*y) | rests(P' = P*(1 - P/10) - 8/5)
euler(y' = x + y, y(0) = 1, 1, 4) | euler(y' = -10y, y(0) = 1, 1, 4) | euler(y' = y, 1, 3) | f(x) = x^3; f'(2) | g(t) = sin(2t); g''(t) | f(x) = x^2; f'(x) + f(x)
summary(12, 14, 15, 15, 17, 18, 21, 40) | summary(5) | summary(1/2, 1/3) | freq(3, 5, 3, 4, 5, 3) | freq(1/2, 0.5, -1) | bins([1, 2, 6, 7, 12], 5) | bins([-3, 0, 4.5], 2) | bins([1, 2], 0) | bins([1, 1000000], 1)
mean(2, 3, 5, 6, 9) | mean(1/2, 1/3, 2/3) | mean(a, a + 4) | mean(7) | median(11, 2, 8, 5, 17, 6) | median(14, 3, 9) | mode(2, 3, 3, 5, 5) | mode(1, 2) | quartiles(1, 3, 4, 7, 9, 10, 15) | quartiles(3) | range(7, -5, 12)
wmean([90, 80, 70], [20, 30, 50]) | wmean([1, 2], [1]) | wmean([1, 2], [0, 0]) | wmean([1, 2], [-1, 2]) | geomean(2, 8) | geomean(1.1, 1.2, 1.65) | geomean(1, -2) | harmean(60, 40) | harmean(1, 0)
iqr(10, 12, 15, 21, 22, 30) | outliers(12, 14, 15, 15, 17, 18, 21, 40) | outliers(1, 2, 3, 4) | percentile([11, 14, 15, 19, 22, 26, 31, 38], 70) | percentile([1, 2], 101) | zscore(82, 70, 8) | zscore(1, 2, 0)
pvar(3, 7, 8, 14) | pstdev(2, 4, 4, 4, 5, 5, 7, 9) | var(5, 9, 10, 12) | stdev(4, 8, 12) | stdev(0, 6) | stdev(4) | pstdev(1, 2, 3)
either(1/4, 1/13, 1/52) | either(0.6, 0.3, 0.2) | either(1/2, 3/4, 0) | given(0.36, 0.45) | given(1/2, 0) | given(1/2, 1/3) | bayes(0.01, 0.9, 0.05) | bayes(1/3, 1, 1/4) | bayes(0, 1, 0) | atleastone(1/6, 4) | atleastone(0.6, 3) | atleastone(1/2, 100000)
comb(10, 4) | comb(5, 2) | comb(20, 18) | comb(-1, 2) | perm(8, 3) | perm(5, 5) | rearrange(4, 4, 2, 1) | rearrange(5, 3) | rearrange(-1) | draws(3, 10, 4, 1) | draws(5, 4, 1, 1)
expected([300, 20, 0], [1/500, 10/500, 489/500]) | expected([2, 3, 7], [1/3, 1/3, 1/3]) | expected([1, 2], [1/2]) | expected([1, 2], [1/2, 1/3]) | expvar([0, 1], [0.7, 0.3]) | expsd([0, 1, 2, 3], [0.2, 0.3, 0.3, 0.2])
dice(2) | dice(1, 20) | dice(3) | dice(0) | birthday(23) | birthday(1200, 1000000) | birthday(400) | birthday(0) | tries(1/6, 1000) | tries(1/6, 1000, 7) | tries(1/2, 0)
binomial(5, 0.8) | binomial(3, 1/2) | binomial(101, 1/2) | binomial(3, 2) | binompdf(5, 0.8, 3) | binompdf(4, 1/3, 5) | binomcdf(10, 0.25, 4) | binomcdf(10, 1/2, 9) | binombetween(10, 0.25, 5, 10) | binombetween(100, 0.5, 40, 60) | binombetween(10, 1/2, 6, 3)
geompdf(1/6, 3) | geompdf(1/6, 0) | geomcdf(1/6, 4) | geomcdf(0, 4) | poissonpdf(3, 8) | poissonpdf(-1, 2) | poissoncdf(3, 2) | poissoncdf(1.8, 0) | expcdf(10, 5) | expcdf(0, 5) | expcdf(10, -1)
normcdf(1.25) | normcdf(180, 170, 8) | normcdf(180, 170, 0) | normbetween(-1, 1) | normbetween(162, 178, 170, 8) | normbetween(2, 1) | norminv(0.95) | norminv(0.95, 170, 8) | norminv(1/2, 170, 8) | norminv(1, 0, 1)
meanerror(8, 16) | meanerror(8, 0) | properror(0.4, 600) | properror(2, 600) | zinterval(498, 4, 25) | zinterval(498, 4, 25, 0.99) | zinterval(498, 4, 25, 2) | tinterval([12, 15, 11, 14, 13]) | tinterval([12]) | tinterval(40, 10, 25) | tinterval(40, 10, 25, 0.9)
propinterval(540, 1000) | propinterval(5, 3) | wilson(9, 10) | wilson(0, 20) | meandiff(52, 10, 100, 48, 12, 64) | propdiff(120, 200, 90, 200) | propdiff(120, 200, 90) | meansize(1, 4) | meansize(0, 4) | propsize(0.03) | propsize(0.03, 0.99, 0.1)
tinv(0.975, 4) | tinv(1, 4) | recapture(100, 80, 16) | recapture(100, 80, 0) | tanks(60, 4) | tanks(3, 4) | bootstrap([3, 5, 6, 8, 8, 9, 12, 15, 21, 40], 1000, 1) | bootstrap([3], 1000, 1) | meanerror(s, 9)
binomtest(16, 20, 1/2) | binomtest(7, 20, 1/6) | binomtest(3, 2, 1/2) | proptest(170, 200, 0.9) | proptest(120, 200, 90, 180) | proptest(5, 4, 1/2) | ztest(496, 500, 12, 36) | ztest(54, 8, 100, 50, 8, 100) | ztest(1, 2, 0, 4)
ttest([12, 15, 11, 14, 13], 11) | ttest([3, 1, 4, 2, 5]) | ttest([12, 15, 14, 17], [9, 11, 12, 10]) | ttest(52, 50, 5, 16) | ttest([1, 1, 1], 2) | fisher(7, 3, 2, 8) | fisher(0, 0, 3, 4) | shuffle([5, 9, 8], [4, 6, 2]) | shuffle([1, 5, 9, 8, 7, 3, 2, 6], [4, 6, 2, 1, 1, 3, 5, 2], 300, 7)
chisqfit([8, 12, 9, 11, 6, 14]) | chisqfit([315, 108, 101, 32], [9, 3, 3, 1]) | chisqfit([3]) | chisqtable([[30, 20], [15, 35]]) | chisqtable([[1, 2]]) | testpower(2, 6, 36) | testpower(2, 6, 36, 0.01) | testsize(2, 6, 0.8) | testsize(2, 6, 2) | chisqinv(0.95, 3) | chisqinv(1, 3) | binomtest(k, 5, 1/2)
linreg([1, 2, 3, 4, 5], [2, 4, 5, 4, 5]) | linreg([1, 1], [2, 3]) | linreg([1, 2, 3], [3, 2, 1]) | cov([1, 2, 3], [3, 2, 1.5]) | corr([1, 2, 3, 4, 5], [2, 4, 5, 4, 5]) | corr([1, 2], [3, 3]) | rsquared([1, 2, 3], [2, 4, 5]) | residuals([1, 2, 3], [2, 4, 6.5]) | predict([1, 2, 3, 4, 5], [2, 4, 5, 4, 5], 3.5) | predict([1, 2], [3, 4], x)
spearman([1, 2, 3, 4, 5], [2, 4, 5, 4, 5]) | slopetest([1, 2, 3, 4, 5], [2, 4, 5, 4, 5]) | slopetest([1, 2, 3], [2, 3, 4]) | slopetest([1, 2], [2, 3]) | slopeinterval([1, 2, 3, 4, 5], [2, 4, 5, 4, 5]) | slopeinterval([16, 18, 20, 22, 24, 26, 28, 30], [34, 38, 50, 49, 61, 65, 77, 82], 0.9) | forecast([16, 18, 20, 22, 24, 26, 28, 30], [34, 38, 50, 49, 61, 65, 77, 82], 25) | forecast([1, 2, 3], [2, 3, 5], 1, 95)
expreg([0, 1, 2, 3], [5, 8, 11, 17]) | expreg([1, 2], [0, 2]) | powreg([1, 2, 4, 8], [3, 8, 25, 70]) | powreg([-1, 2], [1, 2]) | corr([1, 2], [1, 2, 3])
combine([2, -1], [[1, 2], [3, 0]]) | combine([a, b], [[1, 2, 0], [3, 0, 1]]) | combine([1], [[1, 2], [3, 4]]) | combine([1, 2], [[1, 2], [3]]) | weights([7, 4], [[1, 2], [3, 0]]) | weights([1, 2, 3], [[1, 1, 1], [2, 2, 2]]) | weights([3, 3], [[1, 1], [2, 2], [1, 0]]) | weights([a, 1], [[1, 2]]) | weights([1, 2], [[1, 2, 3]])
independent([1, 2, 3], [4, 5, 6], [7, 8, 9]) | independent([[1, 0], [2, 0.5]]) | independent([0, 0], [1, 1]) | independent([1, 2]) | independent([[1, 2]]) | independent([a, 1], [1, 2]) | relation([2, 0], [0, 2], [-2, -1]) | relation([sqrt(2), 2], [1, sqrt(2)]) | relation([1, 2], [2, 4], [3, 6]) | relation([1, 0], [0, 1]) | relation([0, 0], [1, 1])
cosine([1, 2, 3, 4], [2, 4, 6, 9]) | cosine([1, 0], [0, 0]) | cosine([1, 2], [1, 2, 3]) | cosine([a, 1], [1, 0]) | cosine([1, 1], [-2, -2]) | rank([[1, 2], [2, 4]]) | rank([[0, 0]])
nullspace([[1, 2, 3], [2, 4, 6]]) | nullspace([[1, a], [0, 0]]) | nullspace([[0, 0]]) | nullity([[1, 2, 3], [2, 4, 6]]) | nullity([[0, 0]]) | nullity([[1, 0], [0, 1]]) | colspace([[1, 2, 0], [2, 4, 1]]) | colspace([[0, 0]]) | colspace([[a, 1], [0, 1]]) | rowspace([[1, 2, 0], [2, 4, 1]]) | rowspace([[0, 0]]) | rowspace([1, 2])
basis([1, 2], [2, 4], [0, 1]) | basis([[1, 1, 0], [0, 1, 1], [1, 2, 1], [1, 0, -1]]) | basis([0, 0]) | basis([a, 1]) | basis([1, 2], [3]) | coords([7, 4], [[1, 2], [3, 0]]) | coords([1, 2], [[1, 2], [2, 4]]) | coords([1, 2, 3], [[1, 0, 0]]) | coords([1, 1/2], [[2, 1], [1, sqrt(2)]])
inbasis([[2, 1], [1, 2]], [[1, 1], [1, -1]]) | inbasis([[a, 1], [0, 2]], [[1, 1], [0, 1]]) | inbasis([[2, 1], [1, 2]], [[1, 1, 0], [1, -1, 0]]) | inbasis([[2, 1], [1, 2]], [[1, 1], [2, 2]]) | inbasis([[1, 2]], [[1]])
cr([[1, 2, 3], [2, 4, 6]]) | cr([[1, 2, 3, 4], [2, 4, 6, 8], [1, 1, 1, 1]]) | cr([[0, 0]]) | cr([[1, 2], [3, 4]]) | interpolate([1, 2], [2, 5], [3, 10]) | interpolate([1, 1], [2, 2], [3, 3]) | interpolate([1/2, 1], [-1, 0]) | interpolate([1, 1], [1, 2]) | interpolate([1, 2, 3]) | interpolate([[0, 5], [2, 5]]) | interpolate([4, 7]) | interpolate([a, 1]) | interpolate(1, 2)
straighten([1, 1, 0], [0, 1, 1]) | straighten([[3, 1], [2, 2], [1, 0]]) | straighten([0, 0]) | straighten([a, 1]) | orthonormal([1, 1], [1, 0]) | orthonormal([[1, 0, 1], [1, 1, 0], [0, 1, 1]]) | orthonormal([0, 0]) | orthonormal([1, sqrt(3)]) | perp([1, 2, 3]) | perp([1, 1, 0], [0, 1, 1]) | perp([1, 0], [0, 1]) | perp([1, 2], [1])
onto([1, 2, 6], [[1, 1, 0], [0, 1, 1]]) | onto([3, 4], [[1, 1]]) | onto([2, 2], [[1, 1]]) | onto([1, 2], [[0, 0]]) | onto([1, 2, 3], [[1, 1]]) | onto([1, 0, 0], [[1, 1, 0], [2, 2, 0]]) | projector([1, 0, 1], [0, 1, 0]) | projector([2, 1]) | projector([1, 2], [3, 4]) | projector([0, 0]) | flip([1, 1, 1]) | flip([a, 1]) | flip([0, 0]) | flip([1, 2])
qr([[3, 1], [4, 3]]) | pq + qr - 2q*r | 2lu/l | cr^2 | lux/u | lu ([[2, 1], [6, 8]]) | qr([[1, 1], [0, 1], [1, 0]]) | qr([[1, 2], [2, 4]]) | qr([[1, 2, 3]]) | qr([[a]]) | leastsquares([[1, 0], [1, 1], [1, 2]], [1, 2, 4]) | leastsquares([[1, 2], [3, 4]], [5, 6]) | leastsquares([[1, 2], [2, 4]], [1, 1]) | leastsquares([[1, 2]], [1, 2]) | leastsquares([[a]], [1])
shortest([[1, 2, 2]], [9]) | shortest([[1, 2], [2, 4]], [1, 1]) | shortest([[1, 0], [1, 1], [1, 2]], [1, 2, 4]) | shortest([[0, 0]], [3]) | polyfit(1, [0, 1], [1, 2], [2, 4]) | polyfit(2, [-1, 1], [0, 0], [1, 1], [2, 5]) | polyfit(2, [0, 1], [1, 2], [2, 5]) | polyfit(0, [1, 4], [2, 6]) | polyfit(2, [0, 1], [1, 2]) | polyfit(1/2, [0, 1]) | polyfit(1, [1, 2, 3], [4, 5, 6]) | polyfit(x, [1, 2]) | polyfit(1, [a, 1], [2, 3])
eigen([[4,1],[2,3]]) | eigen([[0,-1],[1,0]]) | eigen([[1,2,3],[4,5,6],[7,8,10]]) | eigen([[1,-2,0],[2,1,0],[0,0,3]]) | eigen([[a,b],[b,a]])
eigen([[0,1,0],[0,0,1],[2,0,0]]) | diagonalize([[4,1],[2,3]]) | diagonalize([[0,1],[1,1]]) | diagonalize([[1,1],[0,1]]) | diagonalize([[0,-1],[1,0]])
matpower([[4,1],[2,3]], n) | matpower([[0,1],[1,1]], n) | matpower([[2,1],[0,2]], k) | matpower([[0.9,0.2],[0.1,0.8]], n) | matpower([[1,2],[2,4]], n)
matpower([[-1,2],[0,3]], n) | powermethod([[4,1],[2,3]], [1,0], 10) | powermethod([[0,1],[1,1]], [1,1]) | powermethod([[0,-1],[1,0]], [1,1], 5)
steady([[0.9,0.2],[0.1,0.8]]) | steady([[0,1],[1,0]]) | steady([[0.9,0.1],[0.2,0.8]]) | steady([[1,0],[0,1]]) | dsystem([[1,2],[2,1]],[3,1])
dsystem([[0,-1],[1,0]],[1,0]) | dsystem([[-1,-2],[2,-1]],[1,0]) | dsystem([[0,1],[-2,-3]],[1,0]) | dsystem([[2,1],[0,2]],[1,3]) | spectral([[2,1],[1,2]])
spectral([[2,1],[1,1]]) | spectral([[2,1,1],[1,2,1],[1,1,2]]) | quadform(5x^2 + 4x*y + 2y^2) | quadform(x^2 + 4x*y + y^2) | quadform(x^2 + 2x*y + y^2)
svd([[3,0],[4,5]]) | svd([[1,1],[0,1]]) | svd([[1,2],[2,4],[3,6]]) | lowrank([[3,0],[4,5]],1) | lowrank([[1,2,3],[4,5,6],[7,8,10]],1)
lowrank([[1,2,3],[4,5,6],[7,8,10]],2) | pca([1,1],[2,3],[3,2],[4,4]) | pca([1,2],[2,3],[4,8]) | eigen([[1,2],[3,4],[5,6]]) | eigen([[3]])
diagonalize([[1,2,3],[4,5,6],[7,8,10]]) | matpower([[2,1],[1,2]], 5) | matpower([[0,1],[0,0]], n) | matpower([[1,2],[3,4]], 1/2)
powermethod([[1,1],[1,1]], [1,-1]) | powermethod([[2,0],[0,1]], [1,1], 30) | powermethod([[2,0],[0,1]], [1,1], 500)
steady([[0,0,1/2],[1/2,0,1/2],[1/2,1,0]]) | steady([[1/2,1],[1/3,0]]) | steady([[-1,1],[2,0]]) | dsystem([[0,1],[0,0]],[1,2])
dsystem([[-1,0],[1,0]],[1,0]) | dsystem([[1,2],[2,1]],[1,2,3]) | spectral([[1,2],[3,4]]) | quadform(x^2 + y) | quadform(-x^2 - y^2) | quadform(3)
svd([[0,0],[0,0]]) | lowrank([[1,2],[2,4]],1) | lowrank([[1,2],[2,3]],0) | pca([1,1]) | pca([1,1],[1,1]) | pca([1,2,3],[2,4,6],[4,8,12]) | pca + 1
use([[3, 2], [2, 1], [1, 3]], [4, 5]) | use([[a, 1/2], [0, b]], [2, x]) | use([[1, 2]], [1]) | use([1, 2], [1, 2]) | sends([[1, 1], [1, -1]], [[3, 1], [1, 5]]) | sends([[2]], [[6, 4]]) | sends([[1, 2], [2, 4]], [[1, 0], [0, 1]]) | sends([[1, 2, 3]], [[1]]) | sends([[1, 0], [0, 1]], [[1, 2]]) | sends([[a, 1], [0, 1]], [[1, 2], [3, 4]])
turn(60°) | turn(pi/2) | turn(a) | turn(-45°, x) | turn(90°, y) | turn(90°, z) | turn(90°, w) | turn([1, 2]) | shadow([2, 1]) | shadow([1, 2, 2]) | shadow([a, 1]) | shadow([0, 0]) | mirror([2, 1]) | mirror([0, 3]) | mirror([1, 1, 1]) | mirror([0, 0]) | mirror([1, sqrt(3)]) | shift([5, -2]) | shift([1, 2, 3]) | shift([a]) | shift(3)
shift([2, 1])*turn(90°, z)*shift([-2, -1]) | lu([[2, 1, 1], [4, 3, 3], [8, 7, 9]]) | lu([[0, 1], [1, 0]]) | lu([[0, 2, 1], [1, 1, 0], [2, 2, 5]]) | lu([[1, 2], [2, 4]]) | lu([[0, 0], [0, 3]]) | lu([[1/2, 3], [1, a]]) | lu([[1, 2, 3], [4, 5, 6]]) | lu([[a, 1], [1, 2]]) | lu([[5]])
det([[1, 2, 1, 0], [2, 5, 3, 1], [0, 1, 3, 2], [1, 2, 3, 4]]) | det([[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]) | det([[1, 2, 3, 4], [2, 4, 6, 8], [0, 1, 0, 1], [1, 1, 1, 1]]) | det([[a, 0, 0, 1], [0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, a]])
truth(p and q -> p) | truth((p -> q) and not r) | truth(p and not p) | truth(p) | equiv(p -> q, q -> p) | equiv(p -> q, not q -> not p) | equiv(p, e) | p -> (q -> r)
negate(p and q -> (r or not s)) | negate(x > 3 and y = 2) | negate(p <-> q) | negate((p or q) or r) | negate(true) | negate(1 < x < 3) | negate(p) | negate(2x + 1)
follows([p -> q, not q], not p) | follows([p -> q, q], p) | follows([p, not p], q) | follows(p, p or q) | satisfy(a <-> not b, b <-> a and b) | satisfy(a <-> (b <-> not a))
satisfy(p, not p) | satisfy(p or not p) | satisfy(p or q, q or r, not q) | minimize(p and q or p and not q or not p and q) | minimize((a or b) and (a or c) and (b or c)) | minimize(a <-> b)
minimize(a or not a) | minimize(a and b and c and d or a and not b and c and d) | minimize(a and b and c and d and f) | dnf(p <-> q) | dnf(p and not p) | cnf(p <-> q) | cnf(p or not p) | cnf(p and q) | dnf(p -> q and r)
forall(isprime(n^2 + n + 41), n, 0, 50) | exists(n^2 = 2n + 15, n, 0, 10) | forall(exists(x + y = 5, y, 0, 5), x, 0, 5) | exists(forall(x*y = 0, y, 0, 5), x, 0, 5) | forall(x^2 >= x, x, {0, 1/2, 2})
forall(0 <= n < 5 -> n^2 < 20, n, -3, 30) | exists(n > 3, n, 5, 1) | forall(n > 3, n, 5, 1) | forall(n + 1, n, 1, 2) | forall(n > 0, n, 1, 9999) | forall(forall(m >= 0, m, 0, 99), n, 0, 99) | exists(isprime(n) and mod(n, 4) = 3, n, 1, 30) | forall(n > 0, 3, 1, 2)
induction(2k - 1, k, 1, n^2) | induction(k, k, 1, n^2) | induction(k*k!, k, 1, (n + 1)! - 1) | induction(2^k, k, 0, 2^(n + 1) - 1) | induction(k^2, k, 1, n^2) | induction(1/(k(k + 1)), k, 1, n/(n + 1)) | induction(k^3, k, 1, n^2(n + 1)^2/4)
induction(k, k, 1, k^2) | induction(k, k, 3, n(n + 1)/2) | satisfy(a or b, c or d, f or g, h) | truth(e and p) | exists(x > 1, x, 1/2, 3) | truth(p or false) | negate(p and True) | true + 1 | p true | 2true | satisfy(p <-> true) | truth(not false)
precisely(sqrt(2), 40) | precisely(1/4) | precisely(pi) | sigfigs(0.0040371, 3) | sigfigs(12345, 2) | sigfigs(1/3, 4)
sigfigs(9.996, 3) | offby(3.14, pi) | offby(2.5, 2) | relerror(22/7, pi) | relerror(1, 0) | offby(0.1, 0)
offby(-3, -4) | binary(0.1) | binary(5.375) | binary(13) | binary(-2/3) | binary(0.1, 10)
frombinary(101.011) | frombinary(1101) | frombinary(12) | frombinary(-0.1) | stored(0.1) | stored(0.5)
stored(-3) | stored(10^30) | stored(pi) | stored(10^400) | spacing(1000) | spacing(2^53)
spacing(1) | fewdigits(sqrt(101) - 10, 4) | fewdigits(x^2 - 2, 3, x = 1.414) | fewdigits(1/3 + 1/3 + 1/3, 3) | fewdigits(2 + 2, 3) | fewdigits(5, 3)
fewdigits(1/(1 - 0.9999), 3) | addup([1000, 0.4, 0.4, 0.4], 4) | addup([1/3, 2/3], 3) | condition(sqrt(x), 4) | condition(x - 1, 1.01) | condition(x^3)
condition(tan(x), 1.57) | condition(x-1, 1) | horner(2x^3 - 6x^2 + 2x - 1, 3) | horner(sin(x), 1) | orderof([0.1, 0.025, 0.00625]) | orderof([0.1, 0.05, 0.026])
orderof([1, 0.001], 10) | orderof([1, 0]) | tinysteps(x^2, 1, 6) | tinysteps(e^x, 0, 8) | stored(0) | stored(10^-400)
stored(1 - 10^-20) | spacing(0) | binary(1/7, 5) | binary(2^70) | binary(0.5, 99) | sigfigs(0, 2)
sigfigs(5, 0) | sigfigs(-0.000000123456, 2) | fewdigits(sin(0.5)/0.3 + 10%, 5) | fewdigits(y + 1, 3) | fewdigits(3!, 3) | fewdigits(-2^2 * 1 1/3, 3)
fewdigits(sqrt(1 - 2), 3) | addup([1, -1, 0.0005], 3) | addup(3, 2) | orderof(3) | orderof([1, 1]) | orderof([1, 0.5], 1)
horner(x^2 + a*x, 1) | horner(x + 1, 1/3) | tinysteps(1/x, 3, 8) | tinysteps(x^2, a, 4) | condition(1 - cos(x), 0.01) | condition(5x)
precisely(10^30 + 1/3, 45) | precisely(2, 60) | frombinary(111111111111111111) | frombinary(x) | 2*sigfigs(pi, 3) | decimal(condition(x^3, 1.5)) | sigfigs(offby(3.14, pi), 2)
signchanges(x^3 - 4x + 1, -3, 3, 6) | signchanges(1/x, -1, 1, 2) | signchanges(x^2 + 1, -1, 1, 4) | cuts(1, 2, 0.001) | cuts(0, 1, 2) | falseposition(x^2 = 2, 1, 2)
falseposition(x^2 = 2, 3, 4) | secant(x^2 = 2, 1, 2) | secant(x^2 + 1, 1, -1) | safenewton(x^3 - 2x + 2, -3, 0) | safenewton(atan(x), -3, 5) | fixedpoint(x = cos(x), 1)
fixedpoint(x = x^2, 2) | fixedpoint(4 - x^2, 1, 5) | fixedpoint((x + 2/x)/2, 1) | settles(cos(x), 0.739) | settles(x^2, 1) | settles(3x, 0)
speedup([1, 0.54, 0.858, 0.654]) | speedup([1, 2, 3]) | pace([1.5, 1.41667, 1.4142157], sqrt(2)) | pace([1, 1/2, 1/4, 1/8], 0) | deflate(x^3 - 6x^2 + 11x - 6, 1) | deflate(x^2 - 2, 1)
deflate(x^2 - 2, sqrt(2)) | newtonsystem((x^2 + y^2 - 4, x*y - 1), (2, 0.5)) | newtonsystem((x + y = 3, x - y = 1), (0, 0)) | newtonsystem((x^2 + y^2 - 4, x*y - 1), (0, 0)) | jacobi([[4, 1], [1, 3]], [9, 5]) | seidel([[4, 1], [1, 3]], [9, 5])
jacobi([[1, 4], [3, 1]], [9, 5]) | dominant([[4, 1], [1, 3]]) | dominant([[1, 4], [3, 1]]) | fixedpoint(cos(x), 1, 60) | fixedpoint(2x = 3, 1) | fixedpoint(ln(x), 1)
settles(-x, 0) | settles(3, 1) | speedup([1, 1, 1]) | speedup([1, 2]) | pace([1, 1, 1], 0) | pace([1, 2, 5], 0)
pace([1, 0.1, 0.02], 0) | deflate(sin(x), 1) | deflate(x^2 - a, 1) | newtonsystem(x^2, (1, 1)) | newtonsystem((x + y + z = 6, x - y = 0, x*y*z = 6), (1, 2, 4), 3) | jacobi([[0, 1], [1, 0]], [1, 2])
jacobi([[1, 9], [9, 1]], [1, 2], 30) | seidel([[4, 1], [1, 3]], [9, 5], 30) | jacobi([[4, a], [1, 3]], [9, 5]) | dominant([[1, 2, 3]]) | signchanges(x^2 - 4, 2, 1) | signchanges(x^2 - 4, 0, 4, 101)
signchanges(x^2 - 4, 0, 4, 4) | cuts(2, 1, 1) | secant(x^2, 1, 1) | secant(ln(x), 3, 4) | safenewton(x^21 - 2, 0, 40, 30) | falseposition(x - 1, 1, 2) | safenewton(x^3, -1, 2, 5)
newton(x^2 = 2, 1) | cuts(0, 1, 0.001) + 1
between([10, 50], [20, 80], 14) | between([0, 1/2], [3, -1], 4) | between([1, 2], [1, 3], 1) | turns([0, 1], [1, 3], [2, 2]) | turns([-1, 2], [1/2, 0], [0, 3]) | turns([1, 2, 3], [2, 3, 4])
divided([0, 1], [1, 3], [2, 2]) | divided([1, 0], [2, -1], [4, 5], [5, 5]) | divided([0, 0], [1, 0]) | neville(1.5, [0, 1], [1, 3], [2, 2]) | neville(5, [0, 1], [1, 3]) | neville(pi, [0, 1], [1, 2])
neville(0, [-0.184, 0.6], [0.043, 0.7], [0.312, 0.8]) | howoff(sin(x), [0, 1, 2, 3], 1.5) | howoff(x^2, [0, 1, 2], 5) | howoff(e^t, [1], 2) | howoff(x*y, [1, 2], 2) | howoff(sin(x), [1, 1], 2)
chebyshev(5, -1, 1) | chebyshev(1, 0, 4) | chebyshev(4, 0, pi) | chebyshev(0, 0, 1) | chebyshev(3, 2, 1) | howclose(1/(1 + 25x^2), -1, 1, 11)
howclose(sin(x), 0, pi, 6) | howclose(x^2, 0, 2, 3) | howclose(1/x, -1, 1, 3) | howclose(x, 0, 1, 21) | hermite([0, 0], 1, [1, 2], 0) | hermite([1, 2], -1, [3, 2], 1/2)
hermite([1, 0], 1, [0, 0], 1) | spline([0, 0], [1, 2], [2, 1], [3, 3]) | spline([2, 1], [0, 0]) | spline([0, 0], [0.5, 1], [2, -1]) | clamped(0, 0, [0, 0], [1, 2], [2, 1]) | clamped(1, a, [0, 0], [1, 2])
splineat(1.5, [0, 0], [1, 2], [2, 1], [3, 3]) | splineat(4, [0, 0], [1, 2]) | bezier([0, 0], [1, 2], [3, 0]) | bezier([0, 0], [0, 1], [1, 1], [1, 0]) | bezier([0, 0, 1], [1, 2, 3]) | bezier([0, 0], [1, 2, 3])
bezierat(1/2, [0, 0], [1, 2], [3, 0]) | bezierat(2, [0, 0], [1, 2]) | bezierat(t, [0, 0], [1, 1]) | leaveout([0, 1], [1, 2.8], [2, 5.1], [3, 7.2], [4, 8.9]) | leaveout([0, 0], [1, 1], [2, 4], [3, 9], [4, 16]) | leaveout([0, 0], [1, 1], [2, 2])
bothsides(sin(x), 1, 0.1) | bothsides(e^(-t^2), 1/2, 10^-6) | bothsides(x^2, 3, 2) | bothsides(5, 1, 0.1) | bendat(sin(x), 1, 0.1) | bendat(x^2, 7, 2) | bendat(ln(x), 0.1, 0.1) | stencil([-1, 0, 1], 2) | stencil([-1, 1], 1) | stencil([-2, -1, 0, 1, 2], 1) | stencil([0, 1/2, 3], 2) | stencil([1, 1], 1)
tableslope([0, 1], [1, 3], [2, 4], [4, 5]) | tableslope([3, 0], [0, 1/2], [1, -1]) | tableslope([0, 0], [1, 1]) | beststep(0.001, 1) | beststep(10^-16, 2) | beststep(0, 1) | richardson([0.75, 0.6875], 2) | richardson([1, 1.5, 1.75], 1) | richardson([pi, 3, sqrt(9), 2], 3) | richardson([1], 2)
tablearea([0, 1], [1, 3], [2, 4], [4, 5]) | tablearea([2, 1/3], [0, -1]) | middles(e^(-x^2), 0, 1, 4) | middles(1/sqrt(x), 0, 1, 10) | middles(3, 0, 2, 2) | middles(x, 1, 0, 2) | romberg(e^(-x^2), 0, 1, 3) | romberg(1/x, 0, 1, 2) | romberg(sqrt(t), 0, 1, 4)
gausspoints(1) | gausspoints(3) | gausspoints(12) | gausspoints(13) | gaussarea(e^(-x^2), 0, 1, 3) | gaussarea(x^5, 0, 2, 3) | gaussarea(sqrt(x^2), -1, 2, 3) | gaussarea(sin(10x), 0, 2, 5) | adaptive(sqrt(x), 0, 1, 0.0001) | adaptive(x^3, 0, 2, 0.01) | adaptive(1/x, 0, 1, 0.1) | adaptive(sin(1000x), 0, 10, 10^-9)
exactfor([0, 1, 2], [1/3, 4/3, 1/3], 0, 2) | exactfor([-1/sqrt(3), 1/sqrt(3)], [1, 1], -1, 1) | exactfor([0], [1], 0, 2) | exactfor([0, 1], [1], 0, 1) | arearace(e^x, 0, 1, 5) | arearace(1/(1 + 25x^2), -1, 1, 11) | arearace(sin(x)^2, 0, pi, 5) | arearace(abs(x), -1, 2, 5) | arearace(x, 0, 1, 4)
darts(x*y, (x, 0, 1), (y, 0, 2), 1000) | darts(4sqrt(1 - x^2), (x, 0, 1), 250) | darts(1, (x, 0, 1), 10) | darts(sqrt(1 - x^2 - y^2), (x, 0, 1), (y, 0, 1), 100) | darts(x*y, (x, 0, 1), 100) | darts(x, (x, 0, y), 50)
heun(y' = x + y, y(0) = 1, 1, 4) | heun(y' = y^2, y(0) = 1, 3, 21) | midstep(y' = x + y, y(0) = 1, 1, 4) | midstep(u' = u*t, u(0) = 1, 2, 30) | rungekutta(y' = x + y, y(0) = 1, 1, 4) | rungekutta(y' + 3y = x, y(1) = 1/2, 2, 1) | rungekutta(y' = x + z, y(0) = 1, 1, 4) | backward(y' = -10y, y(0) = 1, 1, 4) | backward(y' = -50(y - cos(x)), y(0) = 0, 1, 10) | backward(y' = y^2, y(0) = 1, 5, 2)
steprace(y' = x + y, y(0) = 1, 1, 8) | steprace(y' = y, y(0) = 1, 1, 6) | steprace(y' = y^2, y(0) = 1, 2, 8) | stepfit(y' = x + y, y(0) = 1, 1, 0.01) | stepfit(y' = -20(y - cos(x)), y(0) = 0, 3, 0.01) | stepfit(y' = 3, y(0) = 1, 2, 0.1) | stepfit(y' = y, y(0) = 1, 1, 0) | stepfit(y' = y, y(0) = 1, -1, 0.1) | onestep(-2.5) | onestep(1) | onestep(-1/3) | onestep(x) | onestep(200)
simulate([v, -x], (x, 1), (v, 0), 10, 100) | simulate([v, -9.81 + 0.25v^2], (h, 20), (v, 0), 2, 20) | simulate(-x + t, (x, 2), 3, 1) | simulate([v], (x, 1), (v, 0), 1, 10) | simulate([c, -i], (c, 1), (i, 0), 1, 10) | simulate([t], (t, 1), 1, 10) | simulate([x], (x, 1), 0, 10) | simulate([x^2], (x, 1), 5, 50) | simulate([x], (x, 1), 1, 20000)
tinypush([v, -sin(x)], (x, 1), (v, 0), 0.001, 10, 100) | tinypush([10(y - x), x*(28 - z) - y, x*y - 8/3*z], (x, 1), (y, 1), (z, 1), 0.001, 15, 1500) | tinypush([-x], (x, 1), 0.1, 3, 30) | tinypush([x], (x, 1), 0, 1, 10) | leapfrog(-x, (x, 1, 0), 10, 100) | leapfrog(3, (u, 0, -1), 2, 1) | leapfrog(-v, (x, 1, 0), 1, 10) | leapfrog(-x, (x, 1), 1, 10)
energyrace(-x, (x, 1, 0), 10, 100) | energyrace(-x, (x, 1, 0), 200pi, 2000) | energyrace(2, (x, 0, 1), 1, 4) | orbit([1, 0], [0, 1.2], 1, 10, 200) | orbit([1, 0], [0, 1.5], 1, 5, 100) | orbit([1, 0, 0], [0, 1], 1, 1, 10) | orbit([0, 0], [0, 1], 1, 1, 10) | orbit([a, 0], [0, 1], 1, 1, 10)
pendulum(pi/3, 1) | pendulum(170 deg, 2) | pendulum(pi, 1) | epidemic(0.4, 0.1, 0.001, 100) | epidemic(0.05, 0.1, 0.1, 30) | epidemic(2, 0.1, 10^-6, 5) | epidemic(0.4, 0, 0.1, 10) | epidemic(0.4, 0.1, 0.1, 2000) | heatrod([100, 0, 0, 0, 20], 1/4, 10) | heatrod([0, 100, 0], 1, 3) | heatrod([1, 2], 1/4, 1) | heatrod([1, 2, 3], 2, 1) | heatrod([1, 2, 3], 1/4, 500)
symmetries(5) | symmetries(2) | mixup([1, 3, 2], [4, 5]) | mixup([1, 2], [2, 3]) | undo([2, 3, 1]) | undo([1, 1]) | home([2, 3, 1, 5, 4]) | repeat([2, 3, 1, 5, 4], 100) | repeat([2, 1], -3) | swaps([2, 3, 1, 5, 4])
swaps([1, 2]) | riffle(52) | riffle(7) | fifteen([1, 2, 3, 4, 5, 6, 8, 7, 0]) | fifteen([1, 2, 3]) | optable(mod(a*b, 5), a, b, {1, 2, 3, 4}) | isgroup(mod(a*b, 6), a, b, {1, 2, 3, 4, 5}) | isgroup(mod(a + b, 4), a, b, {0, 1, 2, 3}) | isgroup(a - b, a, b, {0, 1, 2}) | around(3, 8)
around(3, 0) | generators(12) | clockorders(2, 4) | clockorders(3, 5) | samegroup([4, 6], [2, 12]) | samegroup([4], [2, 2]) | abelian(72) | abelian(0)
members(D_4) | members(Z_2*Z_4) | members(S_5) | members(Q_8) | makes(Z_12, {8, 6}) | makes(S_4, {(1, 2), (1, 2, 3, 4)}) | makes(D_6, {t^2, f}) | issubgroup(D_4, {e, t^2, f, t^2f}) | issubgroup(D_4, {e, t, f}) | issubgroup(D_4, {t}) | subgroups(S_3) | subgroups(S_4)
subgroups(Z_12) | subgroups(Q_8) | subgroups(A_5) | subgroups(Z_2^5) | subgroups(Z_1) | cosets(S_3, {e, (1, 2)}) | cosets(Z_12, {0, 4, 8}) | cosets(Z_12, {4, 8}) | conjugates(S_4) | conjugates(D_4, f) | conjugates(Q_8, i) | conjugates(Z_30)
center(D_4) | center(S_3) | center(Z_5) | commutes(D_4, f) | isnormal(D_4, {e, t^2}) | isnormal(D_4, {e, f}) | isnormal(Q_8, {1, -1, i, -i}) | isnormal(Z_12, {0, 6}) | quotient(D_4, {e, t^2}) | quotient(D_4, {e, f}) | quotient(Z_12, {0, 4, 8}) | quotient(S_4, {e, (1,2)(3,4), (1,3)(2,4), (1,4)(2,3)})
quotient(Z_4*Z_4, {(0,0), (2,2)}) | whichgroup(U_15) | whichgroup(U_20) | whichgroup(D_3*Z_2) | whichgroup(S_3*Z_3) | whichgroup(A_4, {e, (1,2)(3,4), (1,3)(2,4), (1,4)(2,3)}) | whichgroup(A_4*Z_1) | whichgroup(D_12) | whichgroup(A_5) | clockmaps(12, 8) | clockmaps(5, 7) | keepsrule(2x, x, Z_6, Z_12)
keepsrule(x + 1, x, Z_6, Z_6) | keepsrule(2^x, x, Z_4, U_5) | keepsrule(t^x, x, Z_4, D_4) | keepsrule(x^2, x, D_4, D_4) | keepsrule(t*x*t^-1, x, D_4, D_4) | keepsrule(x + y, (x, y), Z_4*Z_2, Z_2) | keepsrule(x + y, (x, y), Z_4*Z_3, Z_12) | keepsrule((x, x), x, Z_6, Z_2*Z_3) | kernel(x^2, x, U_15, U_15) | kernel(x + 1, x, Z_6, Z_6) | kernel(x, x, D_4, S_4) | automorphisms(Z_8)
automorphisms(D_4) | automorphisms(Z_2^3) | automorphisms(S_4) | automorphisms(Q_8) | automorphisms(Z_1) | automorphisms(Z_2^4) | members(X_4) | members(Z_500) | members(4) | members(S_6) | members(Q_7) | makes(S_3, {(1, 4)})
makes(A_4, {(1, 2)}) | makes(U_15, {3}) | makes(D_4, {g}) | makes(S_3, {[2, 1]}) | makes(S_3, {[2, 2]}) | makes(Z_6, {}) | makes(Q_8, {-j, k^3}) | commutes(S_3, (1, 2)(2, 3)) | center(Z_2^7) | keepsrule(x, 3, Z_6, Z_6) | members(D_4*S_3)
orbits({(1, 2, 3), (5, 6)}) | orbits({R, U}) | orbits(D_4) | orbits({[2, 1, 3], (4, 5)(6, 7)}) | orbits(Z_1) | orbits({e}) | orbits({}) | orbits(Q_8) | orbits(x) | orbits({x}) | orbits({R, (1, 2)}) | orbits({(1, 50)})
orbits({[1, 3]}) | orbits({(1, 2)(2, 3)}) | groupsize({(1, 2, 3, 4, 5), (1, 2)}) | groupsize({R, U, F, D, L, B}) | groupsize({R, U}) | groupsize({R^2, U^2}) | groupsize({R^2, L^2, U^2, D^2, F^2, B^2}) | groupsize(S_48) | groupsize(A_7) | groupsize(A_2) | groupsize(D_12) | groupsize(D_2)
groupsize(S_49) | groupsize({(1, 2, 3, 4, 5, 6, 7), (2, 3, 5)(4, 7, 6)}) | groupsize({e}) | groupsize(R U R' U') | groupsize({(1, 2, 3)(4, 5, 6), (1, 4)(2, 5)(3, 6)}) | stabilizer(D_6, 1) | stabilizer({R, U}, 3) | stabilizer(S_5, 6) | stabilizer(A_5, 2) | stabilizer({(1, 2, 3)}, 3) | solid(4) | solid(6)
solid(8) | solid(12) | solid(20) | solid(7) | patterns(D_4, 3) | patterns(S_6, 4) | patterns(Z_12, 2) | patterns({(1, 2)}, 1000) | patterns({(1, 2)}, 0) | patterns({R, U}, 2) | patterns(D_40, 3) | patterns(A_7, 2)
inventory(D_6, [3, 3]) | inventory(D_6, [2, 2, 2]) | inventory(Z_4, [4]) | inventory(Z_4, [3, 2]) | inventory(Z_4, [5, -1]) | inventory(S_5, [1, 1, 1, 1, 1]) | inventory(Z_5, [0, 5]) | cycleindex(D_4) | cycleindex(S_4) | cycleindex(Z_6) | cycleindex({e}) | cycleindex(A_5)
necklaces(6, 2) | necklaces(7, 3) | necklaces(1, 5) | necklaces(200, 2) | necklaces(201, 2) | necklaces(12, 1000) | bracelets(6, 2) | bracelets(7, 3) | bracelets(1, 5) | bracelets(2, 5) | bracelets(100, 3) | paint(6, 3)
paint(4, 2) | paint(8, 2) | paint(12, 2) | paint(20, 2) | paint(5, 2) | commutator((1, 2, 3), (3, 4, 5)) | commutator((1, 2), (3, 4)) | commutator((1, 2, 3), (1, 2)) | commutator([2, 1, 3], (2, 3)(4, 5)) | commutator((1, 2)^2, (1, 2, 3)) | commutator(R, U) | farthest({(1, 2), (1, 2, 3, 4)})
farthest(D_6) | farthest({R^2, U^2}) | farthest({R, U}) | farthest(A_5) | fewestmoves({(1, 2), (1, 2, 3, 4)}, (1, 3)) | fewestmoves({(1, 2, 3), (3, 4, 5)}, (1, 2)) | fewestmoves({(1, 2, 3), (3, 4, 5)}, (1, 2)(3, 4)) | fewestmoves(D_4, e) | fewestmoves({R^2, U^2}, (R^2 U^2)^3) | fewestmoves(D_5, [1, 5, 4, 3, 2]) | fewestmoves(S_4, (4, 5)) | fewestmoves(A_5, (1, 2, 3, 4, 5))
rubik(R U R' U') | rubik(R U) | rubik(R) | rubik(R R') | rubik(R U R' U R U^2 R') | rubik((R U R' U')^6) | rubik(F B^2 L D' R^-1) | rubik(R U R' U' R' F R^2 U' R' U' R U R' F') | rubik(R^2 L^2 U^2 D^2 F^2 B^2) | rubik(x) | rubik(R'' U) | rubik(2)
rubik(R' D' R D) | cubelaws(1, 0, 0) | cubelaws(2, 3, 2) | cubelaws(0, 1, 0) | cubelaws(0, -3, 0) | cubelaws(0, 2, 1) | cubelaws(-1, 0, 0)
ring(Z_12) | ring(Z_7) | ring(Z_8) | ring(Z_200) | ring(Z_201) | ring(Z_1) | ring(U_5) | ring(12) | zerodivisors(Z_12) | zerodivisors(Z_13) | zerodivisors(Z_4) | zerodivisors(Z_200)
idempotents(Z_30) | idempotents(Z_12) | idempotents(Z_9) | gaussdivide(7 + 3i, 2 - i) | gaussdivide(10, 3 + i) | gaussdivide(-5i, 2 + 2i) | gaussdivide(-27 + 23i, 8 + i) | gaussdivide(1 + i, 0) | gaussdivide(1/2, 3) | gaussgcd(11 + 3i, 1 + 8i) | gaussgcd(85, 1 + 13i) | gaussgcd(0, 3i)
gaussgcd(0, 0) | gaussgcd(3, 2) | gaussfactor(5) | gaussfactor(3) | gaussfactor(60 - 84i) | gaussfactor(7 + 3i) | gaussfactor(-i) | gaussfactor(0) | gaussfactor(999983 + 1000000i) | gaussfactor(1000001) | gaussfactor(1 + i) | gaussfactor(-90)
twosquares(65) | twosquares(21) | twosquares(0) | twosquares(1) | twosquares(5525) | twosquares(999997) | twosquares(1000000) | twosquares(-1) | twosquares(49) | polymod((x + 1)^5, Z_5) | polymod((x + 1)^5, Z_4) | polymod(x^2/2 + 3, Z_7)
polymod(x^2/2 + 3, Z_6) | polymod(5x^2 + 10, Z_5) | polymod((2t - 3)(t + 4), Z_9) | polymod(x*y, Z_5) | polymod(sin(x), Z_5) | polymod(x^61, Z_5) | polymod(7, Z_5) | zerosmod(x^2 - 1, Z_8) | zerosmod(x^2 + 1, Z_7) | zerosmod(x^2 + 1, Z_5) | zerosmod(x^5 - x, Z_5) | zerosmod(5x, Z_5)
zerosmod(x^2 + x, Z_6) | dividemod(x^4 + 1, x^2 + 2, Z_5) | dividemod(x^4 + 1, 2x + 1, Z_7) | dividemod(x^4 + 1, 2x + 1, Z_6) | dividemod(x^4 + 1, 5, Z_5) | dividemod(x, x^2, Z_3) | dividemod(x^10 - 1, x - 1, Z_2) | gcdmod(x^4 - 1, x^3 + x, Z_3) | gcdmod(x^3 + 4, x^2 + 1, Z_5) | gcdmod(0, 2x + 1, Z_5) | gcdmod(0, 0, Z_5) | gcdmod(3, x, Z_5)
factormod(x^4 + 1, Z_5) | factormod(x^4 + 1, Z_2) | factormod(x^4 + 1, Z_3) | factormod(x^15 - 1, Z_2) | factormod(3x^3 + 6x, Z_7) | factormod(x^2 + x + 1, Z_2) | factormod(x^8 + x^6 + x^4 + x^2 + 1, Z_2) | factormod(x^60 - 1, Z_7) | factormod(x^9 + 1, Z_3) | factormod(5, Z_7) | factormod(7, Z_7) | factormod(x^2, Z_4)
factormod(x^12 + x^6 + 2, Z_97) | factormod(t^5 - t, Z_5) | irreducible(x^4 + 1) | irreducible(x^4 - 10x^2 + 1) | irreducible(x^4 + 4) | irreducible(x^3 - 2) | irreducible(x^2 + x + 1) | irreducible(x^3 + x + 1) | irreducible(3x + 6) | irreducible(x^5 - x - 1) | irreducible(x^2/2 - 1) | irreducible(x^2 - 1)
irreducible(5) | irreducible(x^4 + x^3 + x^2 + x + 1) | irreducible(x^4 + 1, Z_5) | irreducible(x^2 + x + 1, Z_2) | irreducible(x^4 + x + 1, Z_2) | irreducible(x + 1, Z_2) | irreducible(4, Z_7) | irreducible(x^2 + 1, Z_6) | irreducibles(Z_2, 4) | irreducibles(Z_2, 1) | irreducibles(Z_3, 2) | irreducibles(Z_7, 12)
irreducibles(Z_2, 11) | irreducibles(Z_2, 21) | irreducibles(Z_6, 2) | restring(x^2 + x + 1, Z_2) | restring(x^2 + 1, Z_3) | restring(x^2 + 1, Z_2) | restring(x^2 + 1, Z_5) | restring(x^3 + x + 1, Z_2) | restring(x^2, Z_3) | restring(x^20 + 1, Z_97) | restring(3, Z_5) | restring(2x + 1, Z_3)
restinverse(x + 1, x^2 + 2, Z_5) | restinverse(x, x^2 + x + 1, Z_2) | restinverse(x + 1, x^2 + 1, Z_2) | restinverse(x^5, x^4 + x + 1, Z_2) | restinverse(0, x^2 + 1, Z_3) | restinverse(2, x^2 + 1, Z_3) | gaussfactor(6) | gaussfactor(6i) | gaussfactor(9 - 9i)
finitefield(16) | finitefield(12) | finitefield(7) | finitefield(2) | finitefield(1024) | finitefield(729) | finitefield(961) | finitefield(1) | finitefield(2000) | powertable(x, x^3 + x + 1, Z_2) | powertable(x + 1, x^2 + 1, Z_3) | powertable(x, x^4 + x^3 + x^2 + x + 1, Z_2)
powertable(x + 1, x^2 + 1, Z_2) | powertable(x, x^2 + 1, Z_2) | powertable(1, x^2 + 2, Z_5) | powertable(0, x^2 + 2, Z_5) | powertable(2x + 1, x^3 + 2x + 1, Z_3) | powertable(x, x^12 + 1, Z_2) | powertable(x, 3, Z_5) | powertable(t, t^2 + 1, Z_4) | restpower(x, 100, x^3 + x + 1, Z_2) | restpower(x + 1, 10^12, x^4 + x + 1, Z_7) | restpower(x + 1, 0, x^4 + x + 1, Z_7) | restpower(x, 5, x, Z_7)
restpower(x, -1, x^2 + 1, Z_7) | restpower(x, 8, x^2 + 1, Z_7) | minpoly(x + 1, x^4 + x + 1, Z_2) | minpoly(x^2 + x, x^4 + x + 1, Z_2) | minpoly(1, x^4 + x + 1, Z_2) | minpoly(0, x^4 + x + 1, Z_2) | minpoly(x, x^2 + 1, Z_3) | minpoly(x + 2, x^3 + 2x + 1, Z_3) | minpoly(x, x^2 + 1, Z_2) | minpoly(t, t^2 + 1, Z_7) | hamming([1, 0, 1, 1], [1, 1, 1, 0]) | hamming([1, 0], [1, 0])
hamming([1, 2, 3], [1, 2, 4]) | hamming([1, 0], [1, 0, 1]) | code([[1, 0, 0, 1, 1], [0, 1, 1, 0, 1]], Z_2) | code([[1, 0, 0, 0, 0, 1, 1], [0, 1, 0, 0, 1, 0, 1], [0, 0, 1, 0, 1, 1, 0], [0, 0, 0, 1, 1, 1, 1]], Z_2) | code([[1, 1, 1, 1, 1]], Z_2) | code([1, 1, 1, 1, 1], Z_2) | code([[1, 1, 0], [0, 1, 1], [1, 0, 1]], Z_2) | code([[1, 0, 1, 1], [0, 1, 1, 2]], Z_3) | code([[0, 0]], Z_2) | code([[1, 0], [0, 1]], Z_4) | code([[1, 0], [0, 1]], Z_97) | cycliccode(x^3 + x + 1, 7, Z_2)
cycliccode(x + 1, 7, Z_2) | cycliccode(x^2 + 1, 7, Z_2) | cycliccode(x^8 + x^7 + x^6 + x^4 + 1, 15, Z_2) | cycliccode(x^4 + x + 1, 15, Z_2) | cycliccode(x^11 + x^9 + x^7 + x^6 + x^5 + x + 1, 23, Z_2) | cycliccode(x^5 + x^4 + 2x^3 + x^2 + 2, 11, Z_3) | cycliccode(x - 1, 1, Z_5) | cycliccode(1, 4, Z_2) | checkbits([1, 0, 1, 1]) | checkbits([1]) | checkbits([1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 1]) | checkbits([1, 1])
checkbits([1, 2]) | repairbits([0, 1, 1, 0, 1, 1, 1]) | repairbits([0, 1, 1, 0, 0, 1, 1]) | repairbits([1, 1, 1]) | repairbits([1, 0, 0]) | repairbits([1, 1, 0, 1, 0, 1, 0, 0, 1, 0]) | repairbits([1, 0, 0, 1, 1, 1]) | repairbits([1, 1, 0, 1, 1]) | repairbits([1, 0]) | reedsolomon([3, 2], 6, Z_7) | reedsolomon([1, 2, 3], 7, Z_11) | reedsolomon([1, 0, 0], 3, Z_5)
reedsolomon([1, 2, 3], 2, Z_11) | reedsolomon([1, 2, 3], 12, Z_11) | rsrepair([3, 5, 0, 2, 6, 6], 2, Z_7) | rsrepair([3, 5, 1, 2, 6, 6], 2, Z_7) | rsrepair([3, 5, 0, 2, 4, 6], 2, Z_7) | rsrepair([1, 2, 3, 5, 1, 2], 2, Z_7) | rsrepair([4, 4, 4, 4], 1, Z_5) | rsrepair([4, 4, 1], 3, Z_5) | rsrepair([4, 4, 1], 4, Z_5) | minimal(sqrt(2) + sqrt(3)) | minimal(cbrt(2)) | minimal((1 + sqrt(5))/2)
minimal(sqrt(2) + cbrt(2)) | minimal(i + sqrt(2)) | minimal(3/4) | minimal(0) | minimal(sqrt(3 + 2sqrt(2))) | minimal(sqrt(1 + sqrt(2))) | minimal(1/(1 + sqrt(2))) | minimal(2^(1/4) - 1) | minimal(sqrt(2) + sqrt(3) + sqrt(5)) | minimal(pi) | minimal(x) | minimal((-1 + i*sqrt(3))/2)
minimal(sqrt(2/3) + 1) | rulerandcompass(17) | rulerandcompass(7) | rulerandcompass(9) | rulerandcompass(60) | rulerandcompass(3) | rulerandcompass(65537) | rulerandcompass(2) | rulerandcompass(1000000) | cardano(x^3 + 6x - 20) | cardano(x^3 - 6x - 9) | cardano(x^3 - 15x - 4)
cardano(x^3 + 3x^2 + 9x + 5) | cardano(x^3 - 3x + 2) | cardano(2x^3 + 3x - 5) | cardano(x^3) | cardano(x^2 - 1) | cardano(x^3 + y) | splittypes(x^5 - x - 1) | splittypes(x^4 + 1) | splittypes(x^3 - 2) | splittypes(x^2 - 2x + 1) | splittypes(x^9 + 1) | splittypes(x^4 - 10x^2 + 1)
galois(x^4 - 2) | galois(x^3 - 2) | galois(x^3 - 3x + 1) | galois(x^2 - 2) | galois((x - 1)(x - 2)) | galois(x^4 + 1) | galois(x^4 + x^3 + x^2 + x + 1) | galois(x^4 - x - 1) | galois(x^4 + 8x + 12) | galois(2x^4 - 3x + 5) | galois(x^5 - x - 1) | galois(x^5 - 4x + 2)
galois(x^5 - 2) | galois(3x^5 + 2) | galois(x^5 + 20x + 16) | galois(x^5 - 5x + 12) | galois((x^2 - 2)(x^3 - 2)) | galois((x^2 + 3)(x^3 - 2)) | galois((x^3 - 3x + 1)(x^2 + 1)) | galois((x^2 - 2)(x^2 - 3)) | galois((x^2 - 2)(x^2 - 8)) | galois((x^2 - 2)^2) | galois(x^6 + 1) | galois(x^5 + x + 1)
galois(x(x^4 - 2)) | galois(5) | solvable(S_4) | solvable(S_5) | solvable(A_5) | solvable(D_6) | solvable(Z_12) | solvable(Z_1) | solvable(Q_8) | solvable(S_3*Z_2) | solvable(A_4)
supremum(n/(n + 1)) | infimum(n/(n + 1)) | supremum(1/n) | infimum(1/n) | supremum((-1)^n/n) | infimum((-1)^n*(1 + 1/n)) | supremum(n^2) | infimum(-n) | infimum(n^2 - 7n) | supremum(n^2/2^n) | supremum(x^2 < 2) | infimum(x^2 <= 2)
supremum(1 < x < 3) | supremum(x^2 > 2) | infimum(x^2 = 2) | supremum({1, 1/2, sqrt(3)}) | supremum({}) | supremum(x^2 < -1) | supremum(5) | supremum(1/(n - 3)) | supremum(n*x) | supremum(sqrt(n)) | rising(n^2/2^n) | rising((2n + 1)/(n + 3))
rising(1/n) | rising((-1)^n) | rising(3n + (-1)^n) | rising(4) | rising(n^2 - 7n) | rising(n + (-1)^n) | rising(100n/(n^2 + 400)) | rising(5 - (1/2)^n) | fromwhere((2n + 1)/(n + 3), 1/100) | fromwhere(1/n, 1/1000) | fromwhere((-1)^n/n, 0.01) | fromwhere(n/2^n, 1/1000)
fromwhere((n^2 + 1)/(2n^2 - n), 1/50) | fromwhere(1/2^n, 10^(-6)) | fromwhere((-1)^n, 1/2) | fromwhere(n, 1/2) | fromwhere(3, 1/2) | fromwhere(1/n, 0) | fromwhere(1/n^2, 1/10^12) | fromwhere((1 + 2*(-1)^n)/n, 1/10) | cauchyfrom((-1)^n/n, 1/10) | cauchyfrom(1/n, 1/10) | cauchyfrom(n/(n + 1), 1/100) | cauchyfrom((-1)^n, 1/10)
cauchyfrom(1/2^n, 1/1000) | clusters((-1)^n*n/(n + 1)) | clusters(cos(n*pi/3)) | clusters(1/n) | clusters(n*(1 + (-1)^n)) | clusters(sin(n*pi/2) + 1/n) | clusters(cos(n*pi/4)) | clusters(cos(n)) | clusters(2^n) | clusters((-1/2)^n) | clusters((-2)^n) | fractionin(sqrt(2), 3/2)
fractionin(3.14, pi) | fractionin(1/3, 1/2) | fractionin(-1/3, 1/2) | fractionin(-1/2, -1/3) | fractionin(1/2, 1/2) | fractionin(355/113, pi) | fractionin(sqrt(2), 1.4142) | babylon(2, 1, 4) | babylon(9, 3, 2) | babylon(10, 3, 3) | babylon(2, 1, 9) | babylon(-2, 1, 3)
ebounds(1) | ebounds(100) | ebounds(1000) | ebounds(5000)
telescope(1/(n(n + 1))) | telescope(1/(n(n + 2))) | telescope(2/(n(n + 1)(n + 2))) | telescope((2n + 1)/(n^2*(n + 1)^2)) | telescope(1/(4n^2 - 1)) | telescope(1/(n^2 - 1), 2) | telescope(1/(n^2 - 1)) | telescope(1/n^2) | telescope(1/n) | telescope(n/(n + 1)) | telescope(1/(n^2 + 1)) | telescope(1/2^n)
telescope(1/(k(k + 3)), 2) | condense(1/n^2) | condense(1/n) | condense(1/sqrt(n)) | condense(1/(n*ln(n))) | condense(1/(n*ln(n)^2)) | condense(1/n^(3/2)) | condense(n) | condense(1/(n^2 + 1)) | condense((-1)^n/n) | restafter(1/n^2, 100) | restafter(1/n^3, 10)
restafter(1/3^n, 4) | restafter((-1)^n/n, 10) | restafter((-1)^(n + 1)/n^2, 5) | restafter((-1/2)^n, 5) | restafter(1/n, 10) | restafter(1/(n + 2)^4, 1000) | restafter(5/2^n, 1) | restafter(1/(n^2 + 1), 10) | restafter((-1)^n*n/(n^2 + 9), 8) | restafter((-1)^n, 8) | restafter(-1/n^2, 7) | enoughterms((-1)^n/n, 1/100)
enoughterms(1/n^2, 1/1000) | enoughterms(1/2^n, 1/10^6) | enoughterms(1/n^4, 1/10^6) | enoughterms((-1)^n/n^2, 1/10^4) | enoughterms((-1/3)^n, 1/500) | enoughterms(1/n^2, 0) | rootratio((3 + (-1)^n)/4^n) | rootratio(1/2^n) | rootratio(n^5/3^n) | rootratio(1/n^2) | rootratio((1 + (-1)^n)/2^(n + 1) + (1 - (-1)^n)/(2*3^n)) | rootratio((1 + (-1)^n)/2^n)
rootratio(3^n/n^3) | rootratio((2 + (-1)^n)*(1/2)^n) | greedy(2, 20) | greedy(0, 12) | greedy(pi/3, 100) | greedy(-1, 40) | greedy(4, 10) | greedy(1/2, 1) | reorder(2, 1) | reorder(1, 1) | reorder(1, 2) | reorder(1, 4)
reorder(3, 2) | reorder(9, 8) | reorder(0, 1) | seriesproduct(1/2^n, 1/3^n, 5) | seriesproduct(1, 1, 4) | seriesproduct((-1)^n/sqrt(n + 1), (-1)^n/sqrt(n + 1), 6) | seriesproduct(1/n!, 1/n!, 6) | seriesproduct(2^n, k, 6) | seriesproduct(1/n, 1/n, 3) | seriesproduct((-1)^n/(n + 1), (-1)^n/(n + 1), 25) | cantor(1/4) | cantor(1/3)
cantor(1/2) | cantor(0) | cantor(1) | cantor(2/9) | cantor(3/10) | cantor(1/13) | cantor(7/27) | cantor(4/27) | cantor(5/4) | cantor(1/99991) | dust(0) | dust(5)
dust(40) | dust(61) | offthelist([0.31, 1/3, 0.777]) | offthelist([0, 0.5, 0.05, 0.005]) | offthelist([1]) | offthelist(3) | blanket(1/10, 8) | blanket(1/100, 1) | blanket(2, 3) | blanket(1/1000, 40) | condense(sqrt(3 - n)) | seriesproduct(sqrt(n - 1), 1, 3)
telescope(1/((n + 5)(n + 1)) - 1/((n + 1/2)(n + 3/2)))
delta(x^2, 3, 1/10) | delta(3x - 1, 2, 1/100) | delta(1/x, 1/2, 1/10) | delta(sqrt(x), 4, 1/10) | delta(sqrt(x), 0, 1/10) | delta(sqrt(x), 1, 2) | delta((x^2 - 4)/(x - 2), 2, 1/100) | delta(abs(x)/x, 0, 1/2) | delta(sin(x), 0, 1/2) | delta(sin(x/10), 0, 1/2) | delta(sin(x), 0, 3) | delta(7, 2, 1/10)
delta(1/x, 0, 1/10) | delta(x^3, 2, 1/10) | delta(x^3 - x, 1, 1/10) | delta(exp(x), 0, 1/10) | delta(abs(x), 0, 1/10) | delta(floor(x), 2, 1/2) | delta(x^2, 0, 0) | delta(x*y, 0, 1) | kindofgap(abs(x)/x, 0) | kindofgap((x^2 - 4)/(x - 2), 2) | kindofgap(1/x, 0) | kindofgap(1/x^2, 0)
kindofgap(sin(1/x), 0) | kindofgap(x*sin(1/x), 0) | kindofgap(sin(x)/x, 0) | kindofgap(sqrt(x), 0) | kindofgap(sqrt(x), -1) | kindofgap(floor(x), 2) | kindofgap(x^2, 5) | kindofgap(exp(1/x), 0) | glue(x^2 + c, 3x, 2) | glue(c*x + 1, x^2, 0) | glue(c*x + 1, x^2, 3) | glue(x^2, 3x, 2)
glue(c^2, 4x, 1) | openclosed(x^2 < 2) | openclosed(x^2 <= 2) | openclosed(0 < x and x <= 1) | openclosed(x >= 3) | openclosed(x != 2) | openclosed({1, 2, 3}) | openclosed(x^2 >= 0) | openclosed(x^2 < 0) | openclosed(x^2 <= 0) | openclosed(x + 1) | subcover([[-1, 1/2], [0, 1/3], [1/4, 2]], 0, 1)
subcover([[0, 1/2], [1/4, 2]], 0, 1) | subcover([[-1, 1/2], [1/2, 2]], 0, 1) | subcover([[-1, 3]], 0, 1) | subcover([1, 2], 0, 1) | thomae(3/8) | thomae(6/8) | thomae(5) | thomae(sqrt(2)) | thomae(sqrt(2), 1/10) | thomae(1/2, 1/5) | thomae(pi, 1/100) | thomae(pi + e)
thomae(2sqrt(2)/3 + 1) | thomae(1/2, 2) | stairs(1/4) | stairs(1/3) | stairs(1/2) | stairs(7/9) | stairs(3/10) | stairs(1) | stairs(0) | stairs(5/9) | stairs(1/1000) | stairs(2)
lipschitz(x^2, 0, 3) | lipschitz(x^3 - 3x, -1, 1) | lipschitz(sin(x), 0, 1) | lipschitz(5 - 2x, 0, 1) | lipschitz(sqrt(x), 0, 1) | lipschitz(sqrt(x), 1, 4) | lipschitz(1/x, 1/2, 3) | lipschitz(x^4 - x^3 + x, -1, 2) | onedelta(x^2, 0, 3, 1/10) | onedelta(1/x, 1, 2, 1/100) | onedelta(4, 1, 2, 1/100) | farapart(x^2, 1, 1/100)
farapart(1/x, 1, 1/100) | farapart(2x, 1, 1/100) | farapart(sqrt(x), 1/10, 1/100) | farapart(exp(x), 1, 1/10) | farapart(1/(x - 3), 1, 1/10) | farapart(sin(1/x), 1, 1/10) | farapart(sin(x^2), 1, 1/10) | staysin(cos(x), 0, 1) | staysin(x^2, 0, 1) | staysin((x + 2/x)/2, 1, 2) | staysin(x + 1, 0, 1) | staysin(1 - x, 0, 1)
staysin(3, 0, 5) | staysin(x^3 + 1/4, 0, 1)
slopekind(abs(x), 0) | slopekind(x^2, 3) | slopekind(cbrt(x), 0) | slopekind(sqrt(abs(x)), 0) | slopekind(x*abs(x), 0) | slopekind(x^2*sin(1/x), 0) | slopekind(x*sin(1/x), 0) | slopekind(sqrt(x), 0) | slopekind(abs(x - 2) + 3x, 2) | slopekind(abs(x)/x, 0) | slopekind(1/x, 0) | slopekind(floor(x), 1)
slopekind(floor(x), 1/2) | slopekind(x^(3/2), 0) | slopekind(abs(x^2 - 4), 2) | slopekind(x^(2/3), 0) | slopekind(sin(x)/x, 0) | slopekind(ln(x), 1) | slopekind(5, 1) | slopekind(ln(x), -1) | slopekind(max(x, 0), 0) | slopekind(a*x + b, 1) | smoothglue(x^2, a*x + b, 3) | smoothglue(a*x^2 + b, 4x - 1, 2)
smoothglue(a*x^3 + b*x, x^2 + 4, 2) | smoothglue(sin(x), a*x + b, 0) | smoothglue(e^x, a*x^2 + b*x + 1, 1) | smoothglue(x^2, a*x, 3) | smoothglue(x^2, a*b*x + b, 3) | smoothglue(1/x, a*x + b, 0) | smoothglue(x^2, a + b, 3) | rolle(x^3 - 3x, 0, sqrt(3)) | rolle(x^2 - 4x, 0, 4) | rolle(sin(x), 0, pi) | rolle(abs(x), -1, 1) | rolle(x^2, 0, 1)
rolle(x^3 - x, -1, 1) | rolle(3, 0, 1) | rolle(1/x, -1, 1) | rolle(x^2, 1, 0) | rolle(x^4 - 2x^2, -2, 2) | rolle(x*(1 - x)*e^x, 0, 1) | cauchymean(x^3, x^2, 0, 2) | cauchymean(sin(x), cos(x), 0, pi/2) | cauchymean(x^2, x, 1, 5) | cauchymean(e^x, x^2, 0, 1) | cauchymean(x^3, x^2, -1, 1) | cauchymean(x^2, y, 0, 1)
cauchymean(ln(x), 1/x, 1, 2) | cauchymean(2x, 3x, 0, 1) | cauchymean(abs(x), x, -1, 1) | whereslope(x^3 - x, 2, 0, 3) | whereslope(x^2, 5, 0, 1) | whereslope(sin(x), 1/2, 0, pi) | whereslope(3x, 3, 0, 1) | whereslope(3x, 2, 0, 1) | whereslope(abs(x), 0, -1, 1) | whereslope(e^x, 2, 0, 1) | whereslope(x^3, 3, -2, 2) | whereslope(sqrt(x), 1, 0, 4)
restplace(e^x, 0, 2, 1) | restplace(x^3, 1, 1, 2) | restplace(x^2, 0, 1, 3) | restplace(1/x, 1, 1, 2) | restplace(sin(x), 0, 2, 1) | restplace(x^4, 0, 2, -1) | restplace(sqrt(x), 1, 0, 4) | restplace(x^2, 1, 1, 1) | restplace(ln(x), 1, 1, 2) | restplace(abs(x), -1, 0, 1) | restplace(e^x, 0, 13, 1) | restplace(1/x, 1, 1, -1)
darboux(x^2, 0, 1, 4) | darboux(x^2, [0, 1, 3]) | darboux(x^2 - 2x, 0, 3, 3) | darboux(sin(x), 0, pi, 4) | darboux(1/x, 1, 2, 5) | darboux(1/x, 0, 1, 5) | darboux(5, 0, 2, 3) | darboux(abs(x), -1, 2, 2) | darboux(x^3 - x, -1, 1, 5) | darboux(sqrt(x), 0, 4, 4) | darboux(e^x, 0, 1, 10) | darboux(x^2, 0, 1, 41)
darboux(x^2, 0, 1) | darboux(x^2, [0, 2, 1]) | darboux(x^2, [0]) | darboux(1/x, 1, 2, 40) | darboux(x*e^(-x), 0, 3, 6) | darboux(floor(x), 0, 3, 6) | enoughpieces(x^2, 0, 1, 1/100) | enoughpieces(x^2, -1, 1, 1/10) | enoughpieces(1/x, 1, 2, 1/1000) | enoughpieces(sin(x), 0, pi, 1/10) | enoughpieces(e^x, 0, 1, 0.01) | enoughpieces(sqrt(x), 0, 4, 1/2)
enoughpieces(5, 0, 1, 1/10) | enoughpieces(x^3, -1, 1, 1/10) | enoughpieces(1/x, 0, 1, 1/10) | enoughpieces(x, 0, 1, 2) | enoughpieces(sqrt(abs(x)), -1, 1, 1/10) | enoughpieces(abs(x), -1, 1, 1/10) | cutsum(x^2, [0, 1, 3], [1/2, 2]) | cutsum(1/x, [1, 3/2, 2], [1, 2]) | cutsum(x^2, [0, 1, 3], [2, 2]) | cutsum(x^2, [0, 1, 3], [1]) | cutsum(sin(x), [0, 1, 2], [0, 2]) | cutsum(1/x, [0, 1], [0])
cutsum(5, [0, 1, 4], [0, 2]) | cutsum(sqrt(x), [0, 1, 4], [1, 4]) | popcornsum(1) | popcornsum(2) | popcornsum(10) | popcornsum(100) | popcornsum(2000) | popcornsum(2001) | popcornsum(0) | cauchymean(e^x, x^2, 0, 1) | whereslope(x*exp(-x), 1/3, 0, 1)
pointlimit(x^n, [0, 1/2, 1]) | pointlimit(x^n, 1/2) | pointlimit(x^n, 2) | pointlimit(x^n, -1) | pointlimit(n*x/(1+n*x), [0, 1, 1/10]) | pointlimit((1+x/n)^n, [0, 1, 2, -1]) | pointlimit(atan(n*x), [-1, 0, 1]) | pointlimit(sin(n*x)/n, [0, 1, pi]) | pointlimit(x + y, 1) | pointlimit(x^2, 3) | pointlimit(sqrt(x^2+1/n), [0, 1, -2]) | pointlimit(n^2*x*(1-x)^n, [0, 1/2, 1])
supnorm(x^2 - x, 0, 1) | supnorm(x^2, x, 0, 1) | supnorm(sin(x), x, 0, 1) | supnorm(x^3 - 3x, -2, 2) | supnorm(abs(x), x^2, -1, 1) | supnorm(5, 0, 1) | supnorm(1/x, 0, 1) | supnorm(e^x, 1 + x, 0, 1) | supnorm(e^x, 1 + x + x^2/2, -1, 1) | supnorm(x^2, y, 0, 1) | supnorm(cos(x) - x^2, 0, 2) | distances(x/(1 + n*x^2), 0, 0, 2)
distances(x^n, 0, 0, 1/2) | distances(x^n, 0, 0, 1) | distances(x^n*(1-x), 0, 0, 1) | distances(n*x*(1-x)^n, 0, 0, 1) | distances(sin(n*x)/n, 0, 0, pi) | distances(sqrt(x^2+1/n), abs(x), -1, 1) | distances((1+x/n)^n, e^x, 0, 1) | distances(x/n, 0, 0, 10) | distances(x*e^(-n*x), 0, 0, 2) | distances(n*x*e^(-n*x), 0, 0, 2) | distances(x + 1/n, x, 0, 1) | distances(x^n, n, 0, 1)
distances(1/(1+n*x), 0, 1, 2) | uniformfrom(x/(1 + n*x^2), 0, 0, 2, 1/10) | uniformfrom(x/n, 0, 0, 1, 1/10) | uniformfrom(x/n, 0, 0, 1, 1/1000) | uniformfrom(x^n, 0, 0, 1/2, 1/100) | uniformfrom(x^n, 0, 0, 1, 1/100) | uniformfrom(sin(n*x)/n, 0, 0, 1, 1/20) | uniformfrom(x*e^(-n*x), 0, 0, 2, 1/100) | uniformfrom((1+x/n)^n, e^x, 0, 1, 1/100) | uniformfrom(sqrt(x^2+1/n), abs(x), -1, 1, 1/20) | uniformfrom(x^n*(1-x), 0, 0, 1, 1/50) | uniformfrom(x, x, 0, 1, 1/50)
limitareas(n*x*(1 - x^2)^n, 0, 0, 1) | limitareas(x^n, 0, 0, 1) | limitareas(n*x^n, 0, 0, 1) | limitareas(n^2*x*e^(-n*x), 0, 0, 1) | limitareas(sqrt(x^2+1/n), abs(x), -1, 1) | limitareas(x + 1/n, x, 0, 3) | limitareas(e^(-n*x^2), 0, 0, 1) | limitareas(5, 5, 0, 2) | limitareas(n^2*x*(1-x)^n, 0, 0, 1) | mtest(x^n/n^2, -1, 1) | mtest(x^n/n, -1, 1) | mtest(x^n, -1/2, 1/2)
mtest(x^n/(n!), -3, 3) | mtest(sin(n*x)/n^2, 0, 10) | mtest(cos(n^2*x)/2^n, 0, 1) | mtest(sin(n*x)/n, 0, 10) | mtest((-1)^n*x^n/n^3, 0, 1) | mtest(1/(n^2+x^2), 0, 5) | mtest(x/(n^2+x^2), 0, 5) | mtest(1/n^2, 0, 5) | mtest(x^n*(1-x), 0, 1) | mtest(n*x^n, 0, 1/2) | mtest(cos(3^n*x)/2^n, 0, 1) | bernstein(x^2, 4)
bernstein(x, 5) | bernstein(abs(x - 1/2), 4) | bernstein(sqrt(x), 3) | bernstein(1/x, 3) | bernstein(x^3, 3) | bernstein(x^2, 0) | bernstein(sin(pi*x), 2) | contraction(cos(x), 0, 1) | contraction(cos(x), 0, 1, 1/1000) | contraction(x/2 + 1, 0, 4) | contraction(x/2 + 1, 0, 4, 1/100) | contraction(x^2, 0, 1)
contraction(2x, 0, 1) | contraction(2x, 0, 1, 1/10) | contraction((x + 2/x)/2, 1, 2) | contraction((x + 2/x)/2, 1, 2, 1/1000) | contraction(3, 0, 4) | contraction(sqrt(x + 2), 0, 3) | picard(y, 0, 1, 4) | picard(x + y, 0, 1, 3) | picard(2x*y, 0, 1, 3) | picard(y^2, 0, 1, 3) | picard(1 + y^2, 0, 0, 3) | picard(x, 1, 2, 2)
picard(-y, 0, 3, 3) | picard(a*y, 0, 3, 3) | picard(x*y, 1, 1, 2) | picard(y, 0, 1, 9) | picard(sin(x) + y, 0, 0, 2) | seriessolve([-1, 0], [0, 1], 7) | seriessolve([-1, 0], [1, 0], 6) | seriessolve([1], [1], 5) | seriessolve([1, 1], [0, 1], 6) | seriessolve([2], [3], 4) | seriessolve([0, 0], [1, 2], 5) | seriessolve([1], [1, 2], 5)
seriessolve([-4, 0], [0, 2], 7) | blancmange(1/3) | blancmange(1/2) | blancmange(1/4) | blancmange(5/8) | blancmange(1/7) | blancmange(1/6) | blancmange(1/3, 4) | blancmange(sqrt(2)/2) | blancmange(0) | blancmange(-2/3) | blancmange(7/3)
blancmange(1/1009) | blancmange(x)
"""

#: (typed, right, form, tolerance)
MATH_ANSWERS = [
    ("{(1,2)}", "{(1,2)}"), ("(1,2)", "{(1,2)}"), ("{(2,1)}", "{(1,2)}"), ("{{1},{}}", "{{},{1}}"), ("{1,{}}", "{{},{1}}"), ("(1,2),(2,3)", "{(2,3),(1,2)}"), ("{{}}", "{}"), ("{}", "{{}}"), ("{ }", "{}"), ("{{ }}", "{{}}"), ("{{1,2},{2}}", "{{2},{2,1}}"), ("{(a,1),(b,1)}", "{(b, 1), (a, 1)}"), ("5", "{(1,2)}"), ("{1,2}", "{(1,2)}"), ("{1,(1,2)}", "{(1,2),1}"), ("{3, 1, 2}", "{1, 2, 3}"), ("no solution", "{}"),
    ("1/(5(1 - x^2/5))", "1/(5 - x^2)"),
    *((a, "not p or not q", f) for f in ("any", "inside") for a in ("not q or not p", "not (p and q)", "p -> not q", "not p and not q", "true", "p", "P and Q -> r", "x = 2", "3", "¬p ∨ ¬q", "not (not (not p or not q))")),
    ("p", "p and p"), ("not p", "p -> false"), ("q or p", "p or q"), ("p or q", "p or q", "inside"), ("not p -> q", "p or q", "inside"), ("true", "p or not p"), ("no solution", "p and q"),
    *((a, "x^3 + C", "general") for a in ("x^3 + c", "x^3 + K", "x^3 + 5 + C", "x^3 - 2C", "x^3", "x^3 + 5", "x^3 + C*x", "3x^2 + C", "C", "x^3 + C + D", "y = x^3 + c", "x = 2", "1/0", "(x^3, C)")),
    *((a, "ln(abs(x)) + C", "general") for a in ("ln|5x| + C", "ln(x) + C", "ln(abs(x))", "2ln(x) + C")),
    ("sin(x)^2 + C", "-cos(x)^2 + C", "general"), ("-cos(2x)/2 + C", "sin(x)^2 + C", "general"), ("a*x^2/2 + C", "a*x^2/2 + C", "general"), ("x^2", "x^2", "general"),
    ("asin(sqrt(3)/2)", "pi/3", "simplest"), ("asin(sin(3pi/4))", "pi/4", "simplest"), ("cos(asin(8/17))", "15/17", "simplest"), ("asin(1/3)", "asin(1/3)", "simplest"), ("x = asin(1/2)", "x = pi/6", "simplest"),
    ("sin(pi/7)", "sin(pi/7)", "simplest"), ("tan(acos(x))", "sqrt(1 - x^2)/x", "simplest"), ("sqrt(1 - x^2)/x", "tan(acos(x))", "simplest"), ("pi - asin(1/3)", "pi - asin(1/3)", "simplest"),
    ("x = pi/3 + 2pi n or x = 5pi/3 + 2pi n", "x = 2pi*n - pi/3 or x = 2pi*n + pi/3"),
    ("x = pi/3 + 2pi*k or x = -pi/3 + 2pi*k", "x = 2pi*n - pi/3 or x = 2pi*n + pi/3"),
    ("x = pi/3 + pi*n", "x = 2pi*n - pi/3 or x = 2pi*n + pi/3"),
    ("x = pi/3 + 2pi*n", "x = 2pi*n - pi/3 or x = 2pi*n + pi/3"),
    ("x = ±pi/3 + 360°n", "x = 2pi*n - pi/3 or x = 2pi*n + pi/3"),
    ("5pi/4 + n pi", "x = pi*n + pi/4"),
    ("x = pi/4 + 2pi*n or x = 5pi/4 + 2pi n", "x = pi*n + pi/4"),
    ("x = pi/4 + pi/2*n", "x = pi*n + pi/4"),
    ("x = pi/4 - pi*n", "x = pi*n + pi/4"),
    ("x = pi/4", "x = pi*n + pi/4"),
    ("y = pi/4 + pi n", "x = pi*n + pi/4"),
    ("3n + 2", "3n - 1"),
    ("2n + 1", "2n - 1"),
    ("x = atan(5) + pi*(n + 1)", "x = pi*n + atan(5)"),
    ("x = asin(2/3) + 2pi n or x = pi - asin(2/3) + 2pi n", "x = 2pi*n + pi - asin(2/3) or x = 2pi*n + asin(2/3)"),
    ("x = asin(2/3) + 2pi n or x = -asin(2/3) + 2pi n", "x = 2pi*n + pi - asin(2/3) or x = 2pi*n + asin(2/3)"),
    ("13pi/6 + 2pi n < x < 17pi/6 + 2pi n", "2pi*n + pi/6 < x < 2pi*n + 5pi/6"),
    ("13pi/6 + 2pi n <= x < 17pi/6 + 2pi n", "2pi*n + pi/6 < x < 2pi*n + 5pi/6"),
    ("pi/6 + pi n < x < 5pi/6 + pi n", "2pi*n + pi/6 < x < 2pi*n + 5pi/6"),
    ("2pi n < x < pi/2 + 2pi n or pi + 2pi n < x < 3pi/2 + 2pi n", "pi*n < x < pi*n + pi/2"),
    ("pi n < x < pi/2 + pi n", "2pi*n < x < 2pi*n + pi/2 or 2pi*n + pi < x < 2pi*n + 3pi/2"),
    ("x = pi/6 + 2pi n/1000 or x = pi/7 + 2pi*n/997", "x = pi*n + pi/4"),
    ("x = n pi/2", "x = pi*n or x = pi*n + pi/2"),
    ("pi n, pi/2 + pi n", "x = pi*n/2"),
    ("x = 2pi*n/3 or x = 2pi*n/5", "x = 2pi*n/5 or x = 2pi*n/3 or x = 2pi*n"),
    ("0.5", "1/2", "any", 0), ("2/4", "1/2", "any", 0), ("2/4", "1/2", "simplest", 0), ("1/2", "1/2", "simplest", 0), ("3+x", "x + 3", "any", 0),
    ("x = 5", "5", "any", 0), ("5", "x = 5", "any", 0), ("2, 3", "x = 3 or x = 2", "any", 0), ("x=2", "x = 3 or x = 2", "any", 0),
    ("x < 3", "x < 3", "any", 0), ("3 > x", "x < 3", "any", 0), ("x <= 3", "x < 3", "any", 0), ("(2, 3)", "x = 2, y = 3", "any", 0),
    ("y = 3, x = 2", "x = 2, y = 3", "any", 0), ("(x+1)(x+2)", "x^2 + 3x + 2", "any", 0), ("(x+1)(x+2)", "x^2 + 3x + 2", "expanded", 0),
    ("x^2 + 3x + 2", "(x + 1)(x + 2)", "factored", 0), ("(x+2)(x+1)", "(x + 1)(x + 2)", "factored", 0), ("2sqrt(2)", "sqrt(8)", "any", 0),
    ("sqrt(8)", "2sqrt(2)", "simplest", 0), ("3.14", "pi", "any", 0), ("3.14", "pi", "any", 0.01), ("3.2", "pi", "any", 0.01), ("1/3", "0.333", "any", 0.001),
    ("6", "5", "any", 0), ("", "5", "any", 0), ("5 +", "5", "any", 0), ("no solution", "no solution", "any", 0), ("4 >= x > -3", "-3 < x <= 4", "any", 0), ("4 > x >= -3", "-3 < x <= 4", "any", 0),
    ("(2x)^3", "8x^3", "simplest", 0), ("x^-2", "1/x^2", "simplest", 0), ("x^-2", "1/x^2", "any", 0), ("x*sqrt(x)", "sqrt(x^3)", "simplest", 0),
    ("sqrt(x^3)", "x*sqrt(x)", "simplest", 0), ("3x*sqrt(2x)", "sqrt(18x^3)", "simplest", 0), ("(x + 1)^3", "(x + 1)^3", "simplest", 0),
    ("2ln(x) + ln(y)", "ln(x^2*y)", "split", 0), ("2/(x-1) + 3/(x+1)", "2/(x - 1) + 3/(x + 1)", "split", 0), ("(5x-1)/(x^2-1)", "2/(x - 1) + 3/(x + 1)", "split", 0), ("x/(x+5)", "1 - 5/(x + 5)", "split", 0), ("(x+3)/(x^2+1) + 2/x", "2/x + (x + 3)/(x^2 + 1)", "split", 0),
    ("ln(x^2) + ln(y)", "ln(x^2*y)", "split", 0), ("log(100) + log(x)", "2 + log(x)", "split", 0), ("2 + log(x)", "2 + log(x)", "split", 0),
    *((a, b, form, 0) for form in ("simplest", "split", "joined") for a, b in (
        ("sin(x)^2", "1 - cos(x)^2"), ("1 - cos(x)^2", "sin(x)^2"), ("(1 - cos(2x))/2", "sin(x)^2"), ("1/2 - 1/2cos(2x)", "sin(x)^2"), ("sec(x)", "1/cos(x)"), ("1/cos(x)", "sec(x)"), ("csc(3x)", "csc(3x)"),
        ("sin(2x)", "2sin(x)cos(x)"), ("2sin(x)cos(x)", "sin(2x)"), ("-3cos(4x)", "-3cos(4x)"), ("sin(3x)/2", "sin(3x)/2"), ("x*sin(x)", "x*sin(x)"), ("cos(5x)cos(3x)", "(cos(2x) + cos(8x))/2"), ("(cos(2x) + cos(8x))/2", "cos(5x)cos(3x)"),
        ("sin(x)/cos(x)", "tan(x)"), ("tan(x)cos(x)", "sin(x)"), ("sqrt(2)sin(x + pi/4)", "sin(x) + cos(x)"), ("sin(30°)*sin(x)", "sin(x)/2"), ("y = 2sin(x)", "2sin(x)"))),
    ("ln(x*y^3)", "ln(x) + 3ln(y)", "joined", 0), ("ln(x) + ln(y^3)", "ln(x) + 3ln(y)", "joined", 0), ("3ln(y)", "ln(y^3)", "joined", 0),
    ("4.2*10^-4", "0.00042", "scientific", 0), ("4.2 x 10^-4", "0.00042", "scientific", 0), ("4.2 × 10⁻⁴", "0.00042", "scientific", 0),
    ("42*10^-5", "0.00042", "scientific", 0), ("0.00042", "0.00042", "scientific", 0), ("10^5", "100000", "scientific", 0), ("-3*10^2", "-300", "scientific", 0),
    ("[1, 2]", "[1, 2]", "any", 0),
    ("f(x) = 2x + 1", "2x + 1", "any", 0), ("g^-1(x) = (x - 1)/2", "x/2 - 1/2", "any", 0), ("f⁻¹(x) = x + 1", "f(x) = x + 1", "any", 0), ("f(g(x)) = x^2", "x^2", "any", 0),
    ("f(x) = 2x + 1", "2x + 2", "any", 0), ("2x + 1", "f(x) = 2x + 1", "simplest", 0), ("f(x) =", "3", "any", 0), ("x != 3 and x != -3", "x != -3 and x != 3", "any", 0),
    ("x < 3 or x > 3", "x != 3", "any", 0), ("x != 3", "x > 3", "any", 0), ("f(3) = 7", "7", "any", 0), ("f(g(-2)) = 1/2", "0.5", "any", 0), ("f(3) = 8", "7", "any", 0), ("8 != x", "x != 8", "any", 0), ("8 ≠ x", "x != 7", "any", 0),
    ("|x - 7| + 6", "|x - 6| + 7", "any", 0), ("|x - 7| + |x - 6|", "2x - 13", "any", 0), ("|7 - x|", "|x - 7|", "any", 0), ("sqrt(9x - 90)", "3sqrt(x - 10)", "any", 0),
    ("|x - 40|", "40 - x", "any", 0), ("sqrt(x^2 - 100)", "x - 10", "any", 0), ("|x^2 - 900|", "900 - x^2", "any", 0), ("|a - 12| + b", "b + 12 - a", "any", 0),
]

MATH_TEX = ["a \\not\\equiv b \\pmod 7", "a \\not = b", "x \\not\\in A", "a \\not b", "a \\not", "\\mathcal{P}(A) = \\mathcal{B}", "\\mathcal{p}", "a \\mathrel{R} b", "A \\mathbin{\\triangle} B", "\\square + 3 = 4 \\times 6", "17 \\bmod 5", "a \\equiv b \\pmod{12}", "a \\equiv b \\pmod n", "\\pmod", "x^2 + \\frac{1}{2}", "\\dfrac{x^2 + 1}{x - 1}", "\\sqrt[3]{x}", "\\sum_{k=1}^{n} k^2", "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}", "x \\le 3 \\text{ or } x > 5",
            "\\begin{cases} x + y = 1 \\\\ x - y = 3 \\end{cases}", "\\int_0^1 x\\,dx", "\\frac{1}", "\\href{x}{y}", "{", "x_1 < y", "90^\\circ", "",
            "2|x| - |-5|", "||x| - 1|^2 < 3", "P(A | B)", "x | |x| < 3", "\\text{by } -2", "5\\text{ m} - 2", "|",
            "\\begin{cases} x + 1 & \\text{for } x < 0 \\\\ 2 & \\text{for } x \\ge 0 \\end{cases}", "f^{-1}(x)", "(f \\circ g)(x)",
            "\\overleftrightarrow{AB} \\parallel \\overline{CD}", "\\angle ABC = 50^\\circ", "\\triangle ABC \\cong \\triangle DEF"]

MATH_GRAPHS = [
    "alt: saddle\nslider a = 35 (0..360)\nview: a, 25\nx: -3..3\ny: -2.5..2.5\nsurface (x^2 - y^2)/2 for x in -1.6..1.6, y in -1.6..1.6\naxes 2.5\npoint P = (1, 1, 0) \"P\"\nvector P (1, 1, 1)\ncurve (t, 0, t^2/2) for t in -1.6..1.6",
    "alt: hills\nx: -3..3\ny: -2..2\nlevels x^2 + 2y^2 at 0.5, 1, 2, 4, 6\narrows (2x, 4y)\npoint (1, 1) \"P\"",
    "alt: saddle levels\nx: -3..3\ny: -2..2\nlevels x*y at -3, -2, -1, 0, 1, 2, 3",
    "alt: pole\nx: -3..3\ny: -2..2\nlevels x/y at -2, -1, 1, 2",
    "alt: sphere\nview: 30, 25\nx: -2..2\ny: -1.5..1.5\nsurface (cos(u)*sin(v), sin(u)*sin(v), cos(v)) for u in 0..2pi, v in 0..pi\naxes 1.7",
    "alt: Turning.\nslider a = 30 (0..360)\nslider h = 1 (0..2)\nview: a, 20, 2\npoint P = (1, 2, h) \"P\"\npoint Q = (0, 0, 0)\nsegment P Q\ndashed segment (1, 2, 0) P\nsurface (x + y)*(x - y) for y in 0..2, x in 0..h\nsurface x*y for x in 0..1, y in 0..x\nshow \"height\" = h",
    "alt: x\nsurface x*y for x in 0..1, y in 0..1",
    "alt: x\nview: 30\naxes 3",
    "alt: x\nview: 30, 20\naxes 1, 2\npoint (1, 2)\ny = x\ndrag A = (1, 2)",
    "alt: x\nview: 30, 20\nsurface x*y\nsurface (u, v) for u in 0..1, v in 0..1\nsurface x*y for x in 0..1, z in 0..1",
    "alt: x\npoint A = (1, 2)\nview: 30, 20\naxes 2",
    "alt: x\nview: 30, 20\npoint A = (1, 2, 3)\npoint B = (0, 0, 0)\nshow \"d\" = dist(A, B)",
    "alt: x\nview: 30, 20\ncurve (t, t) for t in 0..1\nshow \"p\" = A_x",
    "alt: x\nlevels x*y",
    "alt: x\nlevels x*q at 1",
    "alt: x\narrows x, y",
    "alt: x\narrows (x, y, z)",
    "alt: x\nlevels x*y at 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20",
    "alt: Levels that move.\nslider c = 1 (0..4)\ndrag P = (1, 1)\nlevels x^2 + y^2 at c, P_x^2 + P_y^2 \"here\"\narrows (c*y, -x) \"wind\"",
    "alt: Two sets.\nvenn A and not B \"only A\"\ntext (0, 0) \"3\"", "alt: Three sets.\nx: -9..9\nvenn (A or B) and not C\nvenn C of 3", "alt: Outside.\nvenn not (A or B)", "alt: x\nvenn of 3", "alt: x\nvenn", "alt: x\nvenn D", "alt: x\nvenn C of 2",
    "alt: x\nvenn A and", "alt: x\nvenn 2", "alt: x\nvenn A\nvenn C", "alt: x\nvenn A of 4",
    "alt: A flag.\nx: -6..6\ny: -4..4\nslider a = 1 (-2..2)\ndrag U = (2, 1)\ndashed flag (1, 0) (0, 1)\nflag U (a, 1) \"after\"\nflag (1, 0) (0, 1) at (a, 2) \"moved\"", "alt: x\nflag (1, 2)", "alt: x\nflag (1, 2) (q, 1)", "alt: x\nflag (1, 0) (0, 1) at 3", "alt: x\ndashed lattice (1, 0) (0, 1)",
    "alt: A grid of two arrows.\nx: -6..6\ny: -4..4\nslider a = 2 (-2..2)\ndrag V = (-1, 1)\nlattice (a, 1) V\nvector (0, 0) V", "alt: x\nlattice (1, 2)", "alt: x\nlattice (1, 2) (q, 1)",
    "alt: Pairs.\nx: 0..6\ny: 0..8\nslider m = 1 (0..3)\ndrag P = (4, 3)\nscatter (1, 2) (2, 4) P\nfit (1, 2) (2, 4) P \"r\"\ngaps m*x + 1 to (1, 2) (2, 4) P \"sum of squares\"\ndashed segment (1, 2) P",
    "alt: x\nscatter", "alt: x\nfit (1, 2)", "alt: x\ngaps 2x + 1", "alt: x\ngaps q*x to (1, 2)", "alt: x\ngaps 2x to ", "alt: x\nscatter " + "(1, 2) " * 61,
    "alt: Chi-squared.\nx: -1..20\ny: 0..0.5\nslider n = 3 (1..10)\nchisquare n from 7.81 to 60 \"right\"", "alt: x\nchisquare 0", "alt: x\nchisquare 3, 4",
    "alt: Nets.\nx: 160..180\ny: 0..21\nslider k = 1 (1..50)\nnets 170, 2, 1.96 for 20 from k \"caught\"\nx = 170", "alt: Means.\nx: 160..180\ny: 0..1\nslider n = 16 (4..64)\nmeans 170, 8/sqrt(n) for 1000 from 3", "alt: A t curve.\nx: -5..5\ny: 0..0.5\nslider d = 2 (1..40)\nstudent d from -2 to 2 \"middle\"",
    "alt: x\nstudent 0", "alt: x\nstudent 3, 4", "alt: x\nmeans 170, 2 for 3 from 1", "alt: x\nmeans 170 for 100 from 1", "alt: x\nnets 170, 2 for 20 from 1", "alt: x\nnets 170, 0, 2 for 20 from 1", "alt: x\nnets 170, 2, 1.96",
    "alt: Hits.\nx: -1..11\ny: 0..0.5\nslider p = 1/2 (0..1)\nbinomial 10, p from 2 to 5 \"part\"\nbell 10p, sqrt(10p*(1 - p))", "alt: Waits.\nx: 0..20\ny: 0..0.5\ndrag A = (3, 0) step 1\ngeometric 1/6 from 1 to A_x \"by then\"", "alt: Events.\nx: 0..9\ny: 0..1\npoisson 3",
    "alt: x\nbinomial 10", "alt: x\nbell 0, 1 from 2", "alt: x\npoisson 3, 4", "alt: x\ngeometric 1/6 from a to b",
    "alt: A long run.\nx: 0..500\ny: 0..0.5\nslider k = 1 (1..20 step 1)\ntries 1/6 for 500 from k \"share\"", "alt: x\ntries 2 for 500 from 1", "alt: x\ntries 1/2 for 3 from 1", "alt: x\ntries 1/2",
    "alt: A list.\nnumber line: 0..12\ny: -0.8..2.6\ndrag A = (9, 0) step 1\nslider s = 1 (0..2)\ndots 2, 3 + s, 3, 6, A_x\nboxplot 2, 3, 3, 6, A_x at 1.4 \"name\"\nshow \"mean\" = mean(2, 3, 5, A_x)\nshow \"median\" = median(2, 3, 5, A_x)\nshow \"spread\" = pstdev(2, 3, 5, A_x)",
    "alt: Groups.\nx: 0..20\ny: -1..5\nslider w = 5 (1..10 step 1)\nhistogram 1, 2, 6, 7, 12 by w",
    "alt: Bars.\nx: 0..4\ny: -2..14\nbars 12, 7, 4 \"bus, bike, walk\"", "alt: x\nbars 1, 2 \"one\"", "alt: x\nhistogram 1, 2", "alt: x\ndots", "alt: x\nboxplot 1, 2 at z",
    "alt: Slopes and a path.\nx: -3..3\ny: -3..3\ndrag A = (0, 1)\nslider k = 1 (0..2)\nslopes k*x - y\nfollow k*x - y from A \"path\"\ndashed follow x - y from (0, -1)",
    "alt: x\nslopes x - z", "alt: x\nfollow x - y", "alt: x\nfollow x - y from 3",
    "alt: Polar curves.\ngrid: polar\nx: -3..3\ny: -3..3\nslider a = 1 (0..2)\nr = 1 + a*cos(t) \"heart\"\nr = t/2 for t in 0..3pi\ndashed r = 1/2\nr = 3cos(2t) for 0..pi",
    "alt: x\ngrid: polar\nr = a + 1 for a in 0..1", "alt: x\ngrid: round\nr = x", "alt: x\nr < 2",
    "alt: A line you can tilt.\nx: -5..5\nslider m = 1 (-3..3 step 0.5)\ny = m*x + 1 \"line\"\nshow \"Slope\" = m",
    "alt: A triangle.\nsize: equal\ndrag A = (0, 0)\ndrag B = (4, 0) step 1\npoint C = (A_x, B_y + 3)\npolygon A B C\nangle B A C\nshow \"Area\" = area(A, B, C)",
    "alt: Waves.\nxstep: pi/2\nystep: 0.5\ncurve (cos(t), sin(t)) for t in 0..2pi\narea sin(x) for 0..pi\ny > x^2\nx = 3\ncircle (0, 0) 2\ntext (1, 1) \"hi\"",
    "y = x", "alt: nothing", "alt: x\ny = q", "alt: x\nx: 5..1\ny = x\nfoo", "alt: x\nslider x = 1 (0..2)\ny = x",
    "alt: A line.\nnumber line: -5..5\nslider a = 1 (-3..3)\nmark x > a \"more\"\nmark -1 <= x < 5/2\nmark x<=-4 or x = 3 or x >= 4",
    "alt: A shape.\ngrid: none\npoint A = (0, 0)\npoint B = (4, 0)\npoint C = (2, 3)\npolygon A B C\nray A C\nequal 2 A C\nequal B C\nparallel 3 A B\nangle 2 B A C \"a\"",
    "alt: x\ngrid: some\nequal 4 (0, 0) (1, 1)\nray (0, 0)\nsegment 2 (0, 0) (1, 1)",
    "alt: x\nmark x > 2", "alt: x\nnumber line: 0..5\nmark x\nmark 1 > x > 0\nmark x != 2",
    "alt: A cylinder.\ngrid: none\nsegment (0, 0) (0, 3)\ndashed segment (0, 0) (4, 0) \"r\"\ndashed curve (4cos(t), sin(t)) for t in 0..pi",
    "alt: A jump.\ny = 1 for -3..0\nhollow point (0, 1)\nhollow point A = (0, 2) \"open\"", "alt: x\nhollow line (0, 0) (1, 1)\nhollow\nhollow point 3",
    "alt: x\ndashed point (0, 0)\ndashed\ndashed dashed line (0, 0) (1, 1)\ndashed segment (0, 0)",
]


def math_fixture() -> dict:
    """What the Python math core says, for the JavaScript one to repeat (tests/js/math.test.mjs)."""
    lines = [t.example for t in TOOLS] + [x.strip() for row in MATH_LINES.strip().split("\n") for x in re.split(r" \| ", row)]
    return {"forms": list(FORMS), "run": [{"line": x, "result": attempt(lambda: run_math(x).to_dict())} for x in lines],
            "answers": [{"call": list(c), "result": attempt(lambda: check_answer(*c))} for c in MATH_ANSWERS],
            "tex": [{"tex": x, "result": attempt(lambda: [tex.to_mathml(x), tex.to_plain(x)])} for x in MATH_TEX],
            "graphs": [{"lines": x, "problem": graph_problem(x), "result": attempt(lambda: graph_data(parse_graph(x)))} for x in MATH_GRAPHS]}


def dump(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


# (questions in the real exam, its minutes, [(questions the deck has, percent)])
MOCK_CASES = [
    (90, 90, [(6, 16), (10, 24), (8, 19), (11, 27), (5, 14)]),
    (125, 240, [(2, 6), (7, 17), (6, 15), (9, 24), (6, 14), (2, 5), (4, 10), (2, 5), (2, 5)]),
    (45, None, [(10, 25), (10, 25), (14, 35), (6, 15)]),
    (10, 15, [(50, 50), (50, 50)]),       # more questions than the exam asks
    (100, 120, [(1, 50), (30, 50)]),      # one thin domain holds the rest back
    (60, 60, [(1, 1), (30, 99)]),         # a small domain gets no question
    (9, 7, [(5, 1), (5, 1), (5, 1)]),     # equal weights, equal remainders
]


def mock_deck(questions: int, minutes: int | None, domains: list[tuple[int, int]]) -> dict:
    names = [f"Domain {i + 1}" for i in range(len(domains))]
    return {"schema": "sparkquill.deck/1", "id": "mock", "title": "Mock", "exam": {
        "questions": questions, **({"minutes": minutes} if minutes else {}),
        "domains": [{"category": n, "weight": w} for n, (_, w) in zip(names, domains)]},
        "questions": [{**q0(BASE), "id": f"d{i}-{k}", "category": n}
                      for i, (n, (have, _)) in enumerate(zip(names, domains)) for k in range(have)]}


def mock_fixture() -> list[dict]:
    out = []
    for case in MOCK_CASES:
        plan = mock_plan(Deck.from_dict(mock_deck(*case)))
        out.append({"deck": mock_deck(*case), "plan": {"questions": plan.questions, "minutes": plan.minutes, "shares": [
            {"category": c, "count": n} for c, n in plan.shares.items()]}})
    return out


#: A token as zlib made it once. Written out, because another zlib may pack the same deck differently.
SHARE_TOKEN = ("1.eNpNjjFOAzEQRa9iTb0hoo2iIEhPEySKKIXjTLQje9fembGSKNpb0FNRcA4uxBGwCdJSet77T76CuBY7CwuQZNkPmUK4O6Dz83togA4FHOms"
               "mbE8lTRguazt8evTfL-_fZjlfhWo97Kc71fFGDKKUuwFFtvrbT7UkF5SHXY5KKWAM9dGcjWZOHZJC3ptybUm2Auy4ZgVxSTrPKo8FO3m_6s-1i"
               "ie6_IZ9RTZw9j8saeJvbDtJUXWia4nukGR8lkYdw0U74T8Wx534w9H611N")


def stored_token(data: bytes, *, version: str = "1", tail: bytes = b"") -> str:
    """A token whose zlib data is not compressed, so it is the same with every zlib (one block, up to 65,535 bytes)."""
    block = b"\x01" + len(data).to_bytes(2, "little") + (len(data) ^ 0xFFFF).to_bytes(2, "little") + data
    packed = b"\x78\x01" + block + zlib.adler32(data).to_bytes(4, "big") + tail
    return f"{version}." + base64.urlsafe_b64encode(packed).decode("ascii").rstrip("=")


def share_fixture() -> dict:
    """Links that hold a deck or lab, and what is wrong with the ones that don't (sparkquill.share and core/share.js)."""
    page = "https://example.org/quiz/shared.html#deck="
    lab_page = page.replace("deck", "lab")
    lab = {**copy.deepcopy(LAB_BASH), "title": "Caf\u00e9 \U0001f525 lab"}
    lab_token = stored_token(json.dumps(lab, ensure_ascii=False).encode())
    deck = {**copy.deepcopy(BASE), "title": "Caf\u00e9 \U0001f525 <b>links</b>"}
    token = stored_token(json.dumps(deck, ensure_ascii=False).encode())
    bad = {
        "cut off": (page + token[:-9], "SQ_SHARE_LINK"),
        "changed": (page + token[:60] + ("A" if token[60] != "A" else "B") + token[61:], "SQ_SHARE_LINK"),
        "something after the deck": (page + stored_token(b"{}", tail=b"more"), "SQ_SHARE_LINK"),
        "not base64": (page + "1.ab!cd", "SQ_SHARE_LINK"),
        "one character too many": (page + "1.abcde", "SQ_SHARE_LINK"),
        "empty": (page, "SQ_SHARE_LINK"),
        "no version": (page + token[2:], "SQ_SHARE_LINK"),
        "a newer version": (page + "2" + token[1:], "SQ_SHARE_LINK"),
        "too long": (page + "1." + "A" * 32000, "SQ_SHARE_LINK"),
        "not UTF-8": (page + stored_token(b'{"a": "\xff"}'), "SQ_SHARE_LINK"),
        "not JSON": (page + stored_token(b"{"), "SQ_SHARE_LINK"),
        "a byte order mark": (page + stored_token(b"\xef\xbb\xbf{}"), "SQ_SHARE_LINK"),
        "not a deck": (page + stored_token(b'{"hello": 1}'), "SQ_LEGACY_FORMAT"),
        "a list": (page + stored_token(b"[]"), "SQ_LEGACY_FORMAT"),
        "a broken deck": (page + stored_token(json.dumps({**deck, "extra": 1}).encode()), "SQ_DECK_INVALID"),
        "a lab cut off": (lab_page + lab_token[:-9], "SQ_SHARE_LINK"),
        "a deck called a lab": (lab_page + token, "SQ_LEGACY_FORMAT"),
        "a lab called a deck": (page + lab_token, "SQ_LEGACY_FORMAT"),
        "a list called a lab": (lab_page + stored_token(b"[]"), "SQ_LEGACY_FORMAT"),
        "a broken lab": (lab_page + stored_token(json.dumps({**lab, "extra": 1}).encode()), "SQ_LAB_INVALID"),
    }
    good_labs = {
        "stored": lab_page + lab_token,
        "in a sentence, with an encoded equals sign": "<" + lab_page.replace("=", "%3D") + lab_token + ">.",
    }
    good = {
        "stored": page + token,
        "compressed": page + SHARE_TOKEN,
        "broken into lines by a mail program": " " + page[:20] + "\n" + page[20:] + token[:50] + "\r\n " + token[50:] + "\n",
        "with the full stop of the sentence around it": page + token + ").",
        "with an encoded equals sign": page.replace("=", "%3D") + token,
    }
    return {"deck": check_deck(deck)[0], "lab": check_lab(lab)[0], "good": good, "goodLabs": good_labs,
            "bad": {name: {"link": link, "code": code} for name, (link, code) in bad.items()}}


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
    matching += [{"mode": m, "caseSensitive": None, "accept": acc, "input": typed, "multiline": True, "language": lang,
                  "expected": is_match(typed, acc, m, None, multiline=True, language=lang)}
                 for acc, typed, m, lang in MULTILINE_CASES]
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
                                              "runs": lab_sim(), "tabs": tab_cases()})
    files[ROOT / "labs" / "code.json"] = dump(code_cases())
    files[ROOT.parent.parent / "web" / "assets" / "js" / "core" / "labman.js"] = manuals_js()
    files[ROOT.parent.parent / "web" / "assets" / "js" / "core" / "iosgrammar.js"] = ios_grammar_js()
    files[ROOT.parent.parent / "web" / "assets" / "js" / "core" / "tags.js"] = tags_js()
    files[ROOT / "tags.json"] = dump(tag_cases())
    files[ROOT / "labs" / "iosconf.json"] = dump(ios_config_cases())
    files[ROOT.parent.parent / "web" / "assets" / "js" / "core" / "math" / "catalog.js"] = math_catalog_js()
    files[ROOT / "math.json"] = dump(math_fixture())
    files[ROOT / "generate.json"] = dump(generated_fixture())
    files[ROOT / "mock.json"] = dump(mock_fixture())
    files[ROOT / "gamify.json"] = dump(gamify_fixture())
    files[ROOT / "backup.json"] = dump(backup_fixture())
    files[ROOT / "share.json"] = dump(share_fixture())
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
