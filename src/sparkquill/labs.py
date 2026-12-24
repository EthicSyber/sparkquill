"""Terminal Lab: simulated shells with a scenario, objectives and realistic output.

A lab is one JSON file in ``labs/`` in the format ``sparkquill.lab/1``
(canonical definition: ``schema/lab.schema.json``). This module validates labs
and runs them; ``web/assets/js/core/lab.js`` is its mirror in the browser.
``tests/fixtures/lab-*.json`` (written by ``scripts/make_fixtures.py``) is
checked by both test suites, so a lab validates and answers the same way in
the terminal and the browser.

How a lab answers a line you type (:meth:`LabSession.run`):

1. A blank line just shows a new prompt.
2. The first objective whose ``accept`` matches is completed (or, if it is
   already done, its output is shown again).
3. Otherwise the first entry in ``commands`` that matches is shown.
   An entry with ``in`` only matches while the prompt is in that folder, so
   ``ls`` can answer differently in ``~`` and in ``/var/log``.
4. Otherwise, a request for help (``man ls``, ``dir /?``, ``Get-Help Get-Item``)
   prints a short manual page from :mod:`sparkquill.labman`.
5. Otherwise, in a lab with ``files``, :mod:`sparkquill.labfs` answers everyday
   commands (``ls``, ``cd``, ``cat``, ``grep`` ...) from those files. An objective
   without an ``output`` prints what the files say too.
6. Otherwise a built-in runs: ``help``, ``hint``, ``tasks``, ``history``,
   ``clear`` (also ``cls`` and ``Clear-Host``) and ``exit``.
7. Otherwise, if the first word is a command the lab knows, the lab says it has
   no output for those options; if not, the shell's own "not found" error.

Matching uses :mod:`sparkquill.matching`, exactly like typed-answer questions.
Nothing is executed: every output is text from the lab file, or worked out from its ``files``.
"""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Any, Mapping

from .errors import InvalidArgumentError, LabStateError, LabValidationError
from .labcode import CONTINUATION, indent_problem, needs_more, plain_code, same_block
from .iosconf import (MAX_CONFIG, IosConfig, check_config, is_show_startup, refused, saved_reply, section_heads,
                      understand)
from .labfs import POSIX_COMMANDS, LabFS, check_files
from .labman import CMD_PAGES, POWERSHELL_PAGES, POWERSHELL_SHORT, asked_manual, manual, no_manual
from .matching import CASE_SENSITIVE_DEFAULT, DEFAULT_MODE, MATCH_MODES, MAX_INPUT, is_match, regex_problem, trim
from .schema import DIFFICULTIES, ITEM_ID, LIMITS as DECK_LIMITS, SLUG, Adder, Issue, _text, _unknown_keys

LAB_SCHEMA = "sparkquill.lab/1"
LAB_CATALOG_SCHEMA = "sparkquill.labs/1"
PLATFORMS = ("linux", "macos", "windows", "cisco", "any")
SHELLS = ("bash", "zsh", "cmd", "powershell", "ios", "python", "csharp", "rust", "javascript", "go")
#: Interactive language consoles (REPLs): Python ``>>>``, C# ``>`` (csi / dotnet-script) and Rust ``>>`` (evcxr).
CODE_SHELLS = ("python", "csharp", "rust", "javascript", "go")
#: The shells that make sense on each platform. Code consoles run anywhere, so their platform is ``any``.
PLATFORM_SHELLS = MappingProxyType({"linux": ("bash", "zsh"), "macos": ("zsh", "bash"), "windows": ("cmd", "powershell"),
                                    "cisco": ("ios",), "any": CODE_SHELLS})
SESSION_VERSION = 1

LAB_LIMITS = MappingProxyType({
    "maxTitle": DECK_LIMITS["maxTitle"],
    "maxDescription": DECK_LIMITS["maxDescription"],
    "maxTags": DECK_LIMITS["maxTags"],
    "maxTag": DECK_LIMITS["maxTag"],
    "maxBriefing": 4000,
    "minObjectives": 1,
    "maxObjectives": 20,
    "maxCommands": 120,
    "maxTask": 500,
    "maxHint": 500,
    "maxExplanation": 2000,
    "maxOutput": 8000,
    "maxCwd": 200,
    "maxAccept": DECK_LIMITS["maxAccept"],
    "maxAcceptText": DECK_LIMITS["maxAcceptText"],
    "minTimeLimit": 30,
    "maxTimeLimit": 3600,
    "maxHistory": 200,
})

LAB_KEYS = ("$schema", "schema", "id", "title", "description", "tags", "platform", "shell", "difficulty", "host",
            "user", "cwd", "timeLimit", "briefing", "objectives", "commands", "files", "config")
OBJECTIVE_KEYS = ("id", "task", "hint", "accept", "match", "caseSensitive", "in", "output", "cwd", "explanation", "after", "section")
COMMAND_KEYS = ("accept", "match", "caseSensitive", "in", "output", "cwd")

HOST = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,38}[A-Za-z0-9])?$")
USER = re.compile(r"^[A-Za-z0-9._-]{1,32}$")
DEFAULT_HOST = "sparkbox"
DEFAULT_USER = "analyst"

BUILTINS = ("help", "hint", "tasks", "history", "clear", "cls", "clear-host", "exit", "logout")
#: Real commands of each shell. Typing one the lab has no output for says so, instead of "not found".
#: Lower case; mirrored in lab.js and checked by the parity fixtures.
COMMON_COMMANDS = MappingProxyType({
    "bash": frozenset("""
        adduser apt at atq atrm awk cargo cat cd chage chmod chown cp crontab curl cut date
        deluser df dig dnf du echo env export file find free gpasswd grep groupadd groups head
        history hostname htop id ifconfig ip journalctl kill last lastlog less ls lsof man mkdir
        more mv netstat nslookup passwd ping pkill ps pwd python3 rm rustc rustup sed sort ss stat
        sudo systemctl tail tee top touch tree uname uniq uptime useradd userdel usermod w wc wget
        who whoami xargs
    """.split()),
    "zsh": frozenset("""
        awk cat cd chmod chown cp crontab csrutil curl cut date defaults df dig dscl du echo env
        export file find free grep head history hostname htop id ifconfig ip journalctl kill last
        lastlog launchctl less log ls lsof man mdfind mkdir more mv netstat nslookup open
        osascript pbcopy pbpaste ping pkill plutil pmset profiles ps pwd rm say scutil sed
        shortcuts sort spctl ss stat sudo sw_vers system_profiler systemctl tail top touch tree
        uname uniq uptime w wc wget who whoami xargs
    """.split()),
    "cmd": frozenset("""
        arp attrib cd chdir cls copy del dir dotnet echo find findstr hostname ipconfig more move
        net netstat nslookup ping qprocess query quser reg sc schtasks set systeminfo taskkill
        tasklist tree type ver wevtutil whoami wmic
    """.split()),
    "powershell": frozenset("""
        cat cd clear-host dir disable-scheduledtask dotnet echo enable-scheduledtask
        export-scheduledtask gci gcm get-acl get-childitem get-ciminstance get-command get-content
        get-date get-eventlog get-filehash get-help get-item get-localgroupmember get-localuser
        get-location get-member get-netipaddress get-nettcpconnection get-process
        get-scheduledtask get-scheduledtaskinfo get-service get-winevent gps gsv ls
        measure-object new-scheduledtaskaction new-scheduledtasktrigger ps pwd
        register-scheduledtask schtasks select-object select-string set-location sort-object
        start-scheduledtask stop-process test-netconnection type unregister-scheduledtask
        where-object whoami
    """.split()),
    "ios": frozenset("""
        access-class access-list area auto-cost banner cdp channel-group clear clock configure copy
        crypto debug default default-information description disable do duplex enable encapsulation
        end erase exec-timeout exit hostname interface ip ipv6 lldp line logging login network
        no ntp passive-interface password ping redistribute reload router service show shutdown
        snmp-server spanning-tree speed standby switchport terminal traceroute transport undebug
        username vlan write
    """.split()),
    "python": frozenset("""
        abs all any bool dict dir divmod enumerate filter float format help hex import int isinstance
        len list map max min open ord chr print range repr reversed round set sorted str sum tuple
        type zip from def for if while lambda class
    """.split()),
    "csharp": frozenset("""
        console math string var int double bool char decimal list dictionary enumerable new using
        datetime timespan guid convert array foreach for if while class record
    """.split()),
    "rust": frozenset("""
        let mut fn println print format vec string struct enum impl match if for while loop use
        some none ok err option result box
    """.split()),
    "javascript": frozenset("""
        array async await boolean break class console const date delete error for function if import
        json let map math new number object parsefloat parseint promise regexp require return set
        string structuredclone switch throw try typeof var while
    """.split()),
    "go": frozenset("""
        append bool byte cap close const copy defer delete errors float64 fmt for func go if int len
        make map max min new os panic range return rune sort strconv string strings struct switch
        time type var
    """.split()),
})


# --------------------------------------------------------------------------- validation

def _check_lines(raw: dict, path: str, add: Adder) -> dict[str, Any]:
    """accept / match / caseSensitive, shared by objectives and commands."""
    out: dict[str, Any] = {}
    mode = raw.get("match", DEFAULT_MODE)
    if mode not in MATCH_MODES:
        add(f"{path}.match", f"must be one of {', '.join(MATCH_MODES)}")
        mode = DEFAULT_MODE
    accept: list[str] = []
    raw_accept = raw.get("accept")
    if not isinstance(raw_accept, list) or not raw_accept:
        add(f"{path}.accept", "must be a non-empty array of accepted commands")
    else:
        if len(raw_accept) > LAB_LIMITS["maxAccept"]:
            add(f"{path}.accept", f"at most {LAB_LIMITS['maxAccept']} accepted commands")
        for i, a in enumerate(raw_accept[: LAB_LIMITS["maxAccept"]]):
            ap = f"{path}.accept[{i}]"
            text = _text(a, ap, LAB_LIMITS["maxAcceptText"], add, True)
            if not text:
                continue
            if text in accept:
                add(ap, "duplicate accepted command")
                continue
            if mode == "regex":
                problem = regex_problem(text)
                if problem:
                    add(ap, problem)
            accept.append(text)
    out["accept"] = accept
    if mode != DEFAULT_MODE:
        out["match"] = mode
    cs = raw.get("caseSensitive")
    if cs is not None:
        if not isinstance(cs, bool):
            add(f"{path}.caseSensitive", "must be true or false")
        elif cs != CASE_SENSITIVE_DEFAULT[mode]:
            out["caseSensitive"] = cs
    return out


def _check_output(raw: dict, path: str, add: Adder) -> dict[str, Any]:
    """in / output / cwd: where an entry applies, what it prints and where it moves the prompt."""
    out: dict[str, Any] = {}
    where = _text(raw.get("in"), f"{path}.in", LAB_LIMITS["maxCwd"], add, False)
    if where:
        out["in"] = where
    output = _text(raw.get("output"), f"{path}.output", LAB_LIMITS["maxOutput"], add, False, keep_whitespace=True)
    if output:
        out["output"] = output
    cwd = _text(raw.get("cwd"), f"{path}.cwd", LAB_LIMITS["maxCwd"], add, False)
    if cwd:
        out["cwd"] = cwd
    return out


def check_lab(raw: object) -> tuple[dict[str, Any] | None, list[Issue]]:
    """Validate a lab without raising. Returns ``(lab or None, issues)`` like :func:`sparkquill.check_deck`."""
    issues: list[Issue] = []

    def add(path: str, message: str) -> None:
        issues.append({"path": path, "message": message})

    if not isinstance(raw, dict):
        return None, [{"path": "lab", "message": "must be a JSON object"}]

    if raw.get("schema") != LAB_SCHEMA:
        add("schema", f'must be "{LAB_SCHEMA}"')
    _unknown_keys(raw, LAB_KEYS, "deck", add)  # "deck" = report top-level keys without a prefix
    if "$schema" in raw and not isinstance(raw["$schema"], str):
        add("$schema", "must be a string")

    lab_id = raw["id"].strip() if isinstance(raw.get("id"), str) else ""
    if not SLUG.match(lab_id):
        add("id", 'must be a lowercase slug such as "linux-triage"')
    title = _text(raw.get("title"), "title", LAB_LIMITS["maxTitle"], add, True)
    description = _text(raw.get("description"), "description", LAB_LIMITS["maxDescription"], add, False)

    tags: list[str] = []
    if "tags" in raw:
        raw_tags = raw["tags"]
        if not isinstance(raw_tags, list):
            add("tags", "must be an array of strings")
        else:
            if len(raw_tags) > LAB_LIMITS["maxTags"]:
                add("tags", f"at most {LAB_LIMITS['maxTags']} tags")
            for i, t in enumerate(raw_tags[: LAB_LIMITS["maxTags"]]):
                tag = _text(t, f"tags[{i}]", LAB_LIMITS["maxTag"], add, True)
                if tag and tag.lower() not in tags:
                    tags.append(tag.lower())

    platform = raw.get("platform")
    if platform not in PLATFORMS:
        add("platform", f"must be one of {', '.join(PLATFORMS)}")
        platform = None
    shell = raw.get("shell")
    if shell not in SHELLS:
        add("shell", f"must be one of {', '.join(SHELLS)}")
        shell = None
    elif platform and shell not in PLATFORM_SHELLS[platform]:
        add("shell", f"{shell} does not run on {platform}; use {' or '.join(PLATFORM_SHELLS[platform])}")

    difficulty = None
    if raw.get("difficulty") not in (None, ""):
        difficulty = raw["difficulty"] if raw["difficulty"] in DIFFICULTIES else None
        if not difficulty:
            add("difficulty", f"must be one of {', '.join(DIFFICULTIES)}")

    host = ""
    if raw.get("host") is not None:
        host = raw["host"].strip() if isinstance(raw["host"], str) else ""
        if not HOST.match(host):
            add("host", 'must be a host name of 1-40 letters, digits, "." or "-"')
    user = ""
    if raw.get("user") is not None:
        user = raw["user"].strip() if isinstance(raw["user"], str) else ""
        if not USER.match(user):
            add("user", 'must be a user name of 1-32 letters, digits, ".", "_" or "-"')
    cwd = _text(raw.get("cwd"), "cwd", LAB_LIMITS["maxCwd"], add, False)

    time_limit = None
    if raw.get("timeLimit") is not None:
        value = raw["timeLimit"]
        lo, hi = LAB_LIMITS["minTimeLimit"], LAB_LIMITS["maxTimeLimit"]
        whole = isinstance(value, (int, float)) and not isinstance(value, bool) and float(value).is_integer()
        if not whole or not lo <= value <= hi:
            add("timeLimit", f"must be a whole number of seconds from {lo} to {hi}")
        else:
            time_limit = int(value)

    briefing = _text(raw.get("briefing"), "briefing", LAB_LIMITS["maxBriefing"], add, True)

    objectives: list[dict[str, Any]] = []
    raw_obj = raw.get("objectives")
    if not isinstance(raw_obj, list):
        add("objectives", "must be an array")
    elif not LAB_LIMITS["minObjectives"] <= len(raw_obj) <= LAB_LIMITS["maxObjectives"]:
        add("objectives", f"must have {LAB_LIMITS['minObjectives']}-{LAB_LIMITS['maxObjectives']} objectives")
    else:
        seen: set[str] = set()
        for i, o in enumerate(raw_obj):
            p = f"objectives[{i}]"
            if not isinstance(o, dict):
                add(p, "must be an object")
                continue
            _unknown_keys(o, OBJECTIVE_KEYS, p, add)
            oid = o["id"].strip() if isinstance(o.get("id"), str) else ""
            if not ITEM_ID.match(oid):
                add(f"{p}.id", 'must be 1-40 letters, digits, "-" or "_"')
            elif oid in seen:
                add(f"{p}.id", f'duplicate objective id "{oid}"')
            seen.add(oid)
            obj: dict[str, Any] = {"id": oid, "task": _text(o.get("task"), f"{p}.task", LAB_LIMITS["maxTask"], add, True)}
            hint = _text(o.get("hint"), f"{p}.hint", LAB_LIMITS["maxHint"], add, False)
            if hint:
                obj["hint"] = hint
            obj.update(_check_lines(o, p, add))
            obj.update(_check_output(o, p, add))
            explanation = _text(o.get("explanation"), f"{p}.explanation", LAB_LIMITS["maxExplanation"], add, False)
            if explanation:
                obj["explanation"] = explanation
            if o.get("after") is not None:
                after = o["after"].strip() if isinstance(o["after"], str) else ""
                if after and after != oid and any(x["id"] == after for x in objectives):
                    obj["after"] = after
                else:
                    add(f"{p}.after", "must be the id of an objective above this one")
            if o.get("section") is not None:
                section = o["section"].strip() if isinstance(o["section"], str) else ""
                if "config" not in raw:
                    add(f"{p}.section", "needs the lab's config")
                elif not section_heads(section):
                    add(f"{p}.section", 'must be a line that opens a section, such as "interface GigabitEthernet0/1"')
                else:
                    obj["section"] = section
            objectives.append(obj)

    commands: list[dict[str, Any]] = []
    if "commands" in raw:
        raw_cmds = raw["commands"]
        if not isinstance(raw_cmds, list):
            add("commands", "must be an array")
        elif len(raw_cmds) > LAB_LIMITS["maxCommands"]:
            add("commands", f"at most {LAB_LIMITS['maxCommands']} commands")
        else:
            for i, c in enumerate(raw_cmds):
                p = f"commands[{i}]"
                if not isinstance(c, dict):
                    add(p, "must be an object")
                    continue
                _unknown_keys(c, COMMAND_KEYS, p, add)
                cmd = _check_lines(c, p, add)
                cmd.update(_check_output(c, p, add))
                if "output" not in c and "cwd" not in c:
                    add(p, "needs an output or a cwd")
                commands.append(cmd)

    files = check_files(raw["files"], shell, add) if "files" in raw else []
    config = ""
    if "config" in raw:
        if shell and shell != "ios":
            add("config", "is only for ios labs")
        else:
            config = check_config(raw["config"], add)

    if issues:
        return None, issues
    lab: dict[str, Any] = {"schema": LAB_SCHEMA, "id": lab_id, "title": title}
    if description:
        lab["description"] = description
    if tags:
        lab["tags"] = tags
    lab["platform"] = platform
    lab["shell"] = shell
    if difficulty:
        lab["difficulty"] = difficulty
    if host:
        lab["host"] = host
    if user:
        lab["user"] = user
    if cwd:
        lab["cwd"] = cwd
    if time_limit:
        lab["timeLimit"] = time_limit
    lab["briefing"] = briefing
    lab["objectives"] = objectives
    if commands:
        lab["commands"] = commands
    if files:
        lab["files"] = files
    if config:
        lab["config"] = config
    return lab, issues


def validate_lab(raw: object, *, source: str = "lab") -> dict[str, Any]:
    """Validate and normalise a lab, raising :class:`LabValidationError` with every issue."""
    lab, issues = check_lab(raw)
    if issues:
        if issues == [{"path": "lab", "message": "must be a JSON object"}]:
            raise LabValidationError(f"{source} is not a SparkQuill lab.", issues, details={"source": source})
        raise LabValidationError(f"{source} failed validation with {len(issues)} problem(s).", issues,
                                 details={"source": source})
    assert lab is not None
    return lab


# --------------------------------------------------------------------------- the simulated shell

def home_dir(lab: dict[str, Any]) -> str:
    user = lab.get("user", DEFAULT_USER)
    if lab["shell"] in ("cmd", "powershell") or (lab["platform"] == "windows"):
        return f"C:\\Users\\{user}"
    return f"/Users/{user}" if lab["platform"] == "macos" else f"/home/{user}"


def start_dir(lab: dict[str, Any]) -> str:
    if lab["shell"] == "ios":
        return lab.get("cwd") or ">"
    return lab.get("cwd") or home_dir(lab)


def prompt(lab: dict[str, Any], cwd: str) -> str:
    """The prompt each shell shows, e.g. ``analyst@web01:~$ `` or ``PS C:\\Users\\analyst> ``."""
    user = lab.get("user", DEFAULT_USER)
    host = lab.get("host", DEFAULT_HOST)
    home = home_dir(lab)
    shell = lab["shell"]
    if shell in CODE_PROMPTS:
        return CODE_PROMPTS[shell]
    if shell == "ios":
        return f"{lab.get('host', IOS_HOST)}{cwd}"
    if shell == "cmd":
        return f"{cwd}>"
    if shell == "powershell":
        return f"PS {cwd}> "
    short = "~" + cwd[len(home):] if cwd == home or cwd.startswith(home + "/") else cwd
    if shell == "zsh":
        base = "~" if short == "~" else (short.rstrip("/").rsplit("/", 1)[-1] or "/")
        return f"{user}@{host} {base} % "
    sigil = "#" if user == "root" else "$"
    return f"{user}@{host}:{short}{sigil} "


# --------------------------------------------------------------------------- Cisco IOS modes

#: Default host name in a Cisco IOS prompt (``Router>``).
IOS_HOST = "Router"
#: User EXEC and privileged EXEC. Every other mode is a configuration mode: ``(config)#``, ``(config-if)#`` …
IOS_EXEC_MODES = (">", "#")
IOS_EXIT = "exit"
IOS_DO_TIP = "[sim] show is an EXEC command. In configuration mode, put do in front: do show ..."
_IOS_CONF_T = ["configure terminal", "conf t", "config t", "configure t", "conf term", "config terminal"]
_INT = r"int(?:e|er|erf|erfa|erfac|erface)?"
#: Built-in moves into configuration sub-modes, tried in order (case-insensitive, whole line).
IOS_SUBMODES = (
    (_INT + r"[ \t]+range[ \t]+[^ \t].*", "(config-if-range)#"),
    (_INT + r"[ \t]*[A-Za-z-]+[0-9/]+\.[0-9]+", "(config-subif)#"),
    (_INT + r"[ \t]*[A-Za-z-]+[ \t]*[0-9/.:]+", "(config-if)#"),
    (r"ipv6[ \t]+router[ \t]+(?:ospf|eigrp)[ \t]+[0-9]+", "(config-rtr)#"),
    (r"router[ \t]+(?:ospf|eigrp|bgp|rip)(?:[ \t]+[0-9]+)?", "(config-router)#"),
    (r"line[ \t]+(?:con|console|vty|aux)(?:[ \t]+[0-9]+)*", "(config-line)#"),
    (r"vlan[ \t]+[0-9]+(?:[,-][0-9]+)*", "(config-vlan)#"),
    (r"ip[ \t]+access-list[ \t]+standard[ \t]+[^ \t]+", "(config-std-nacl)#"),
    (r"ip[ \t]+access-list[ \t]+extended[ \t]+[^ \t]+", "(config-ext-nacl)#"),
    (r"ip[ \t]+dhcp[ \t]+pool[ \t]+[^ \t]+", "(dhcp-config)#"),
    (r"route-map[ \t]+[^ \t]+(?:[ \t]+(?:permit|deny))?(?:[ \t]+[0-9]+)?", "(config-route-map)#"),
    (r"tacacs[ \t]+server[ \t]+[^ \t]+", "(config-server-tacacs)#"),
)
_IOS_HOSTNAME = re.compile(r"(?:hostname|hostnam|hostna|hostn|host|hos|ho)[ \t]+([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}[A-Za-z0-9])?)",
                           re.IGNORECASE | re.ASCII)
_IOS_SUBMODE_RES = tuple((re.compile(pattern, re.IGNORECASE | re.ASCII), mode) for pattern, mode in IOS_SUBMODES)


def ios_navigate(mode: str, typed: str) -> str | None:
    """Cisco IOS mode changes that every lab gets for free.

    ``enable``, ``disable``, ``configure terminal``, ``end``, ``exit`` and the
    sub-mode commands in :data:`IOS_SUBMODES` (``interface g0/1``, ``router ospf 1``,
    ``line vty 0 4``, ``vlan 10`` …). Returns the new mode, :data:`IOS_EXIT` to
    leave the lab, or ``None`` when the line is not a mode change.
    """
    t = trim(typed)
    config = mode not in IOS_EXEC_MODES
    if mode == ">" and is_match(t, ["enable"], "abbrev"):
        return "#"
    if mode == "#" and is_match(t, ["disable"], "abbrev"):
        return ">"
    if mode == "#" and is_match(t, _IOS_CONF_T, "abbrev"):
        return "(config)#"
    if config and is_match(t, ["end"], "abbrev"):
        return "#"
    if is_match(t, ["exit"], "abbrev") or (not config and is_match(t, ["logout"], "abbrev")):
        if mode == "(config)#":
            return "#"
        return "(config)#" if config else IOS_EXIT
    if config:
        for pattern, target in _IOS_SUBMODE_RES:
            if pattern.fullmatch(t):
                return target
    return None


#: The prompt of each language console.
CODE_PROMPTS = MappingProxyType({"python": ">>> ", "csharp": "> ", "rust": ">> ", "javascript": "> ", "go": "gore> "})
#: How some consoles are left in real life. ``exit`` works in every lab.
CODE_EXITS = MappingProxyType({"javascript": (".exit",), "go": (":quit", ":q")})
CODE_NO_OUTPUT = "[sim] This lab has no output for that line. Type hint if you are stuck."


def not_found(shell: str, word: str, *, mode: str = "", pad: int = 0) -> str:
    """The shell's own error for an unknown command (or, in a language console, an unknown name).

    In a console ``word`` is the name the line starts with, or ``""`` when it starts with something else.
    For Cisco IOS, ``mode`` is the prompt suffix (``>``, ``#``, ``(config)#`` …) and ``pad`` the prompt's
    width, so the ``^`` marker lines up under the typed line.
    """
    if shell == "ios":
        if mode in IOS_EXEC_MODES:
            return "% Unknown command or computer name, or unable to find computer address"
        return " " * pad + "^\n% Invalid input detected at '^' marker."
    if shell in CODE_SHELLS:
        if not word:
            return CODE_NO_OUTPUT
        if shell == "python":
            return (f'Traceback (most recent call last):\n  File "<stdin>", line 1, in <module>\n'
                    f"NameError: name '{word}' is not defined")
        if shell == "csharp":
            return f"(1,1): error CS0103: The name '{word}' does not exist in the current context"
        if shell == "javascript":
            return f"Uncaught ReferenceError: {word} is not defined"
        if shell == "go":
            return f"undefined: {word}"
        return f"error[E0425]: cannot find value `{word}` in this scope"
    if shell == "zsh":
        return f"zsh: command not found: {word}"
    if shell == "cmd":
        return f"'{word}' is not recognized as an internal or external command,\noperable program or batch file."
    if shell == "powershell":
        return (f"{word}: The term '{word}' is not recognized as a name of a cmdlet, function, script file, "
                "or executable program.\nCheck the spelling of the name, or if a path was included, "
                "verify that the path is correct and try again.")
    return f"bash: {word}: command not found"


_IOS_DO = re.compile(r"^[ \t]*do[ \t]+", re.IGNORECASE)
_LETTERS = re.compile(r"^[A-Za-z-]+$")
_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
NO_OUTPUT = "[sim] This lab has no output for that exact command. Type hint if you are stuck."
_FIRST_WORD = re.compile(r"^[^ \t\n|;&<>]+")
#: In a language console the "command" is the name a line starts with: ``print`` in ``print(x)``.
_FIRST_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*")


def _word_pattern(shell: str) -> re.Pattern[str]:
    return _FIRST_NAME if shell in CODE_SHELLS else _FIRST_WORD


def _first_word(text: str, shell: str = "bash") -> str:
    m = _word_pattern(shell).match(trim(text))
    return m.group(0).lower() if m else ""


def _matches(entry: dict[str, Any], typed: str, shell: str) -> bool:
    if shell == "python" and entry.get("match") == "code":  # indentation is part of the code
        case = entry.get("caseSensitive")
        return any(same_block(typed, a, case is not False) if "\n" in typed or a.count("\n") > 1
                   else is_match(typed, [a], "code", case) for a in entry["accept"])
    accept = entry["accept"]
    if entry.get("match") == "code":
        typed, accept = plain_code(shell, typed), [plain_code(shell, a) for a in accept]
    return is_match(typed, accept, entry.get("match", DEFAULT_MODE), entry.get("caseSensitive"))


@dataclass
class Reply:
    """What the shell prints for one line.

    ``kind`` is one of ``empty``, ``objective``, ``command``, ``builtin``,
    ``partial`` (a known command with options the lab has no output for),
    ``unknown`` (not a command here) or ``exit``.
    """

    kind: str
    output: str = ""
    completed: list[str] = field(default_factory=list)
    clear: bool = False
    finished: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "output": self.output, "completed": list(self.completed),
                "clear": self.clear, "finished": self.finished}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class LabSession:
    """One run through a lab. Mirrors ``LabSession`` in ``web/assets/js/core/lab.js``.

    ``to_dict()`` / ``restore()`` save and resume it.
    """

    def __init__(self, lab: dict[str, Any], state: dict[str, Any]):
        self.lab = lab
        self.state = state
        #: The lab's files, or ``None`` when it has none.
        self.fs = LabFS(lab, home=home_dir(lab), start=start_dir(lab), user=lab.get("user", DEFAULT_USER),
                        host=lab.get("host", DEFAULT_HOST)) if lab.get("files") else None
        #: The running configuration of a Cisco lab with ``config``, or ``None``.
        self.config = IosConfig(state.get("config", lab["config"])) if lab.get("config") else None

    @classmethod
    def create(cls, lab: dict[str, Any], *, timed: bool = True) -> "LabSession":
        """Start a lab. ``lab`` must come from :func:`validate_lab`. ``timed=False`` ignores ``timeLimit``."""
        if not isinstance(lab, dict) or lab.get("schema") != LAB_SCHEMA or "objectives" not in lab:
            raise InvalidArgumentError("LabSession.create needs a lab from validate_lab.")
        return cls(lab, {"version": SESSION_VERSION, "labId": lab["id"], "cwd": start_dir(lab), "done": [],
                         "hints": 0, "misses": 0, "history": [], "timed": bool(timed), "timedOut": False,
                         "startedAt": _now(), "finishedAt": None})

    @classmethod
    def restore(cls, lab: dict[str, Any], saved: Any) -> "LabSession":
        def fail(why: str) -> None:
            raise LabStateError(f"Saved lab cannot be resumed: {why}.", hint="Start the lab again.")
        if not isinstance(saved, dict):
            fail("no saved data")
        if saved.get("version") != SESSION_VERSION:
            fail("it was saved by a different SparkQuill version")
        if saved.get("labId") != lab["id"]:
            fail("it belongs to another lab")
        ids = [o["id"] for o in lab["objectives"]]
        done = saved.get("done")
        if not isinstance(done, list) or any(d not in ids for d in done) or len(set(done)) != len(done):
            fail("the lab has changed")
        if not isinstance(saved.get("cwd"), str) or not isinstance(saved.get("history"), list):
            fail("the saved state is damaged")
        if not isinstance(saved.get("hints"), int) or saved["hints"] < 0:
            fail("the saved state is damaged")
        if "host" in saved and not (isinstance(saved["host"], str) and HOST.match(saved["host"])):
            fail("the saved state is damaged")
        if "config" in saved:
            texts = [saved["config"], saved.get("startup", "")]
            if (not lab.get("config") or any(not isinstance(t, str) or len(t) > 2 * MAX_CONFIG for t in texts)
                    or IosConfig(saved["config"]).unknown or not isinstance(saved.get("section", []), list)):
                fail("the saved state is damaged")
        misses = saved.get("misses", 0)
        if not isinstance(misses, int) or isinstance(misses, bool) or misses < 0:
            fail("the saved state is damaged")
        return cls(lab, copy.deepcopy(saved))

    # -- state ---------------------------------------------------------------
    @property
    def cwd(self) -> str:
        return self.state["cwd"]

    @property
    def prompt(self) -> str:
        host = self.state.get("host")
        return prompt({**self.lab, "host": host} if host else self.lab, self.cwd)

    @property
    def done(self) -> list[str]:
        return list(self.state["done"])

    @property
    def total(self) -> int:
        return len(self.lab["objectives"])

    @property
    def is_complete(self) -> bool:
        return len(self.state["done"]) == self.total

    @property
    def is_over(self) -> bool:
        """Complete, or the clock ran out."""
        return self.is_complete or self.state["timedOut"]

    @property
    def time_limit(self) -> int | None:
        return self.lab.get("timeLimit") if self.state.get("timed", True) else None

    def objectives(self) -> list[tuple[dict[str, Any], bool]]:
        """Every objective with whether it is done."""
        return [(o, o["id"] in self.state["done"]) for o in self.lab["objectives"]]

    def next_objective(self) -> dict[str, Any] | None:
        return next((o for o, ok in self.objectives() if not ok), None)

    # -- actions -------------------------------------------------------------
    def run(self, line: str) -> Reply:
        """Type one line at the prompt and get the shell's reply."""
        if self.state["timedOut"]:
            raise LabStateError("Time is up for this lab.", hint="Start the lab again to retry.")
        if not isinstance(line, str):
            raise InvalidArgumentError("A lab line must be a string.")
        if len(line) > MAX_INPUT:
            return Reply("unknown", f"[sim] That line is too long (over {MAX_INPUT} characters).")
        typed = trim(line)
        if not typed:
            return Reply("empty")
        history = self.state["history"]
        history.append(typed)
        del history[: max(0, len(history) - LAB_LIMITS["maxHistory"])]

        attempts = self._attempts(typed)
        renamed = self._ios_hostname(typed)
        for obj in self._in_turn():
            hit = self._hit(obj, attempts)
            if hit is not None and not self._came_up_empty(obj, typed, attempts):
                fresh = obj["id"] not in self.state["done"]
                if fresh:
                    self.state["done"].append(obj["id"])
                here = self.state["cwd"]
                self._arrive(hit, obj)
                self._rename(renamed)
                shown = self._ios_exec(attempts)
                output = obj.get("output") or self._command_output(attempts) or shown or ""
                self._configure(typed, here, output)
                found = None if output or not self.fs else self.fs.run(typed, here)
                if found:
                    output = found[0]
                    if not obj.get("cwd") and self.state["cwd"] == here:
                        self.state["cwd"] = found[1]
                finished = fresh and self.is_complete
                if finished:
                    self.state["finishedAt"] = _now()
                return Reply("objective" if fresh else "command", output, [obj["id"]] if fresh else [],
                             finished=finished)
        for cmd in self.lab.get("commands", []):
            hit = self._hit(cmd, attempts)
            if hit is not None:
                here = self.state["cwd"]
                self._arrive(hit, cmd)
                self._rename(renamed)
                shown = self._ios_exec(attempts)
                self._configure(typed, here, cmd.get("output", ""))
                return Reply("command", cmd.get("output", "") or shown or "")
        shell = self.lab["shell"]
        if shell == "ios":
            shown = self._ios_exec(attempts)
            if shown is not None:
                return Reply("command", shown)
            if self._configure(typed, self.state["cwd"], ""):
                self._rename(renamed)
                return Reply("command")
            if self.config and self.state["cwd"] not in IOS_EXEC_MODES and section_heads(typed):  # no such interface
                self.state["misses"] = self.state.get("misses", 0) + 1
                return Reply("unknown", not_found(shell, "", mode=self.state["cwd"], pad=len(self.prompt)))
            target = ios_navigate(self.state["cwd"], typed)
            if target == IOS_EXIT:
                return Reply("exit")
            if target is not None:
                self.state["cwd"] = target
                self._leave_section()
                return Reply("command")
            if renamed:
                self._rename(renamed)
                self.state["cwd"] = "(config)#"
                return Reply("command")
        topic = asked_manual(shell, typed)
        if topic:
            return Reply("command", manual(shell, topic) or no_manual(shell, topic, self._is_known(topic.lower())))
        found = self.fs.run(typed, self.state["cwd"]) if self.fs else None
        if found:
            self.state["cwd"] = found[1]
            return Reply("command", found[0])
        wrong = indent_problem(typed) if shell == "python" and "\n" in typed else ""
        if wrong:
            self.state["misses"] = self.state.get("misses", 0) + 1
            return Reply("unknown", wrong)
        if typed in CODE_EXITS.get(shell, ()):
            return self._builtin("exit")
        word = _first_word(typed, shell)
        if word in BUILTINS and typed.lower() == word:
            return self._builtin(word)
        self.state["misses"] = self.state.get("misses", 0) + 1
        if shell == "ios" and self.state["cwd"] not in IOS_EXEC_MODES and len(word) >= 2 and "show".startswith(word):
            return Reply("unknown", not_found(shell, word, mode=self.state["cwd"], pad=len(self.prompt))
                         + "\n" + IOS_DO_TIP)
        if word and self._is_known(word):
            return Reply("partial", CODE_NO_OUTPUT if shell in CODE_SHELLS else NO_OUTPUT)
        if shell == "ios":
            return Reply("unknown", not_found(shell, word, mode=self.state["cwd"], pad=len(self.prompt)))
        if shell in CODE_SHELLS:
            return Reply("unknown", not_found(shell, _FIRST_NAME.match(typed).group(0) if word else ""))
        return Reply("unknown", not_found(shell, _FIRST_WORD.match(typed).group(0) if word else typed))

    def needs_more(self, text: str) -> bool:
        """Whether the shell waits for another line after ``text`` (lines so far, joined with ``\\n``).

        Show :attr:`continuation` as the prompt then, and :meth:`run` everything at once when this is ``False``.
        An empty line always ends the input.
        """
        return needs_more(self.lab["shell"], text)

    @property
    def continuation(self) -> str:
        """The prompt for the next line of an unfinished command, such as ``...``."""
        return CONTINUATION.get(self.lab["shell"], "> ")

    def complete(self, line: str) -> tuple[str, list[str]]:
        """What Tab does: ``(line, choices)``.

        ``line`` comes back longer when there is one way to go on, or a shared beginning. When there
        are several, ``choices`` lists them. Command names come from the shell; objectives are never
        used, so Tab does not give answers away. Language consoles have no completion.
        """
        shell = self.lab["shell"]
        if shell in CODE_SHELLS or len(line) > MAX_INPUT:
            return line, []
        posix = shell in ("bash", "zsh")
        if shell == "ios":
            lead = _IOS_DO.match(line) if self.state["cwd"] not in IOS_EXEC_MODES else None
            start = lead.end() if lead else 0
            part = line[start:]
            words = sorted(COMMON_COMMANDS["ios"]) if _LETTERS.match(part) else []
            return self._completed(line, start, [(w, False) for w in words if w.startswith(part.lower())])
        start = 0
        quote = ""
        for i, ch in enumerate(line):  # find where the word under the cursor starts
            if quote:
                quote = "" if ch == quote else quote
            elif ch == '"' or (ch == "'" and shell != "cmd"):
                quote = ch
            elif ch in " \t|;" and not (posix and i and line[i - 1] == "\\"):
                start = i + 1
        before = trim(re.split(r"[|;]", line[:start])[-1])
        part = line[start:]
        if posix and before == "sudo":
            before = ""
        if not before and _NAME.match(part):
            low = part if posix else part.lower()
            names = [n for n in self._command_names() if (n if posix else n.lower()).startswith(low)]
            return self._completed(line, start, [(n, False) for n in names])
        if not self.fs:
            return line, []
        mark = part[:1] if part[:1] in ('"', "'") else ""
        bare = part[1:] if mark else part.replace("\\ ", " ") if posix else part
        folders = _first_word(before, shell) in ("cd", "chdir", "sl", "set-location")
        return self._completed(line, start, self.fs.complete(bare, self.state["cwd"], folders), mark, bare)

    def _completed(self, line: str, start: int, found: list[tuple[str, bool]], mark: str = "",
                   bare: str | None = None) -> tuple[str, list[str]]:
        """Write the completion of ``line[start:]`` (``bare`` without its quotes) into the line."""
        if not found:
            return line, []
        posix = self.lab["shell"] in ("bash", "zsh")
        sep = "/" if posix else "\\"

        def written(text: str, whole: bool) -> str:
            if not mark and posix:
                return text.replace(" ", "\\ ")
            edge = mark or ('"' if " " in text else "")
            return edge + text + (edge if whole else "")
        if len(found) == 1:
            text, is_dir = found[0]
            return line[:start] + (written(text + sep, False) if is_dir else written(text, True) + " "), []
        shared = found[0][0]
        for text, _ in found[1:]:
            k = 0
            while k < min(len(shared), len(text)) and (shared[k] == text[k] or (not posix and shared[k].lower() == text[k].lower())):
                k += 1
            shared = shared[:k]
        if len(shared) > len(line[start:] if bare is None else bare):
            line = line[:start] + written(shared, False)
        return line, [text.rsplit(sep, 1)[-1] + (sep if is_dir else "") for text, is_dir in found]

    def _command_names(self) -> list[str]:
        """Every command name Tab knows, as the shell writes it. Objectives are left out."""
        shell = self.lab["shell"]
        names = {w: w for w in COMMON_COMMANDS[shell]}
        for entry in self.lab.get("commands", []):
            if entry.get("match") != "regex":
                for a in entry["accept"]:
                    w = _first_word(a, shell)
                    if _NAME.match(w):
                        names.setdefault(w, w)
        if shell == "powershell":
            names.update({w: w for w in POWERSHELL_SHORT if _NAME.match(w)})
            names.update({w.lower(): w for w in POWERSHELL_PAGES})
        return [names[w] for w in sorted(names)]

    def hint(self) -> str:
        """The next objective's hint (counted)."""
        nxt = self.next_objective()
        if nxt is None:
            return "Every objective is done."
        self.state["hints"] += 1
        return f"Hint: {nxt.get('hint') or nxt['task']}"

    def expire(self) -> None:
        """The countdown hit zero. Further input raises LabStateError."""
        if not self.is_over:
            self.state["timedOut"] = True
            self.state["finishedAt"] = _now()

    def results(self) -> dict[str, Any]:
        return {"labId": self.lab["id"], "title": self.lab["title"], "done": len(self.state["done"]),
                "total": self.total, "complete": self.is_complete, "timed": self.time_limit is not None,
                "timedOut": self.state["timedOut"],
                "hints": self.state["hints"], "misses": self.state.get("misses", 0),
                "commands": len(self.state["history"]),
                "startedAt": self.state["startedAt"], "finishedAt": self.state["finishedAt"]}

    def to_dict(self) -> dict[str, Any]:
        return copy.deepcopy(self.state)

    # -- helpers -------------------------------------------------------------
    def _move(self, entry: dict[str, Any]) -> None:
        if entry.get("cwd"):
            self.state["cwd"] = entry["cwd"]

    def _attempts(self, typed: str) -> list[tuple[str, str]]:
        """``(text, folder)`` pairs to match, in order.

        In a Cisco IOS configuration sub-mode a line is also tried as a global
        ``(config)#`` command (IOS drops back to global configuration for it),
        and in any configuration mode ``do CMD`` runs CMD as if at ``#``.
        """
        cwd = self.state["cwd"]
        attempts = [(typed, cwd)]
        if self.lab["shell"] == "ios" and cwd not in IOS_EXEC_MODES:
            if cwd != "(config)#":
                attempts.append((typed, "(config)#"))
            if typed[:3].lower() == "do " and trim(typed[3:]):
                attempts.append((trim(typed[3:]), "#"))
        return attempts

    def _ios_hostname(self, typed: str) -> str | None:
        """The new name when this line is ``hostname NAME`` in IOS configuration mode."""
        if self.lab["shell"] != "ios" or self.state["cwd"] in IOS_EXEC_MODES:
            return None
        m = _IOS_HOSTNAME.fullmatch(typed)
        return m.group(1) if m else None

    def _rename(self, name: str | None) -> None:
        if name:
            self.state["host"] = name

    def _arrive(self, hit: str, entry: dict[str, Any]) -> None:
        """Apply an entry that matched in folder ``hit``: a ``do`` command stays put; a global one leaves the sub-mode."""
        if hit != self.state["cwd"]:
            if hit == "#":
                return
            self.state["cwd"] = hit
        self._move(entry)

    def _configure(self, typed: str, mode: str, output: str) -> bool:
        """Put a configuration command typed in ``mode`` into the running configuration. ``False`` when it isn't one."""
        if not self.config:
            return False
        done = None
        if mode not in IOS_EXEC_MODES and not refused(output):
            done = self.config.apply(typed, self.state.get("section", []))
        if done:
            opened, heads, is_global = done
            if opened:
                self.state["cwd"] = "(config-if-range)#" if len(heads) > 1 and heads[0].startswith("interface ") \
                    else ios_navigate("(config)#", heads[0]) or self.state["cwd"]
            elif is_global:
                self.state["cwd"] = "(config)#"
            self.state["section"] = heads
            self.state["config"] = self.config.text(everything=True)
        self._leave_section()
        return done is not None

    def _leave_section(self) -> None:
        if self.config and self.state["cwd"] in ("(config)#", *IOS_EXEC_MODES):
            self.state["section"] = []

    def _ios_exec(self, attempts: list[tuple[str, str]]) -> str | None:
        """The output of an EXEC command that reads or saves the configuration, else ``None``."""
        if not self.config:
            return None
        for text, where in attempts:
            if where != "#":
                continue
            shown = self.config.show(text)
            if shown is not None:
                return shown
            saved = saved_reply(text)
            if saved:
                self.state["startup"] = self.config.text()
                return saved
            if is_show_startup(text):
                startup = self.state.get("startup") or IosConfig(self.lab["config"]).text()
                return f"Using {len(startup) + 1} out of 262136 bytes\n{startup}"
        return None

    def _same_config(self, entry: dict[str, Any], text: str, where: str) -> bool:
        """The same configuration command, written another way (only in labs with ``config``)."""
        if not self.config or where in IOS_EXEC_MODES or entry.get("match") != "abbrev":
            return False
        heads = self.state.get("section", [])
        kind = "global" if where == "(config)#" or not heads else understand("global", heads[0]).opens
        typed = understand(kind, text)
        if typed is None or "<removed>" in typed.text:  # a password has to be the right one
            return False
        return any(other is not None and other.text == typed.text for other in (understand(kind, a) for a in entry["accept"]))

    def _in_section(self, entry: dict[str, Any]) -> bool:
        """Whether the player is in the section an objective asks for (``section``)."""
        return "section" not in entry or set(section_heads(entry["section"])) <= set(self.state.get("section", []))

    def _hit(self, entry: dict[str, Any], attempts: list[tuple[str, str]]) -> str | None:
        """The folder (mode) an entry matched in, or ``None``."""
        for text, where in attempts:
            if entry.get("in", where) == where and self._in_section(entry) and (
                    _matches(entry, text, self.lab["shell"]) or self._same_files(entry, text, where) or self._same_config(entry, text, where)):
                return where
        return None

    def _same_files(self, entry: dict[str, Any], text: str, where: str) -> bool:
        """The same command on the same files, with the paths written another way (only in labs with ``files``)."""
        if not self.fs or entry.get("match", DEFAULT_MODE) != DEFAULT_MODE:
            return False
        typed = self.fs.canonical(text, where)
        base = entry.get("in", self.fs.start)
        return is_match(typed, [self.fs.canonical(a, base) for a in entry["accept"]], DEFAULT_MODE, entry.get("caseSensitive"))

    def _in_turn(self) -> list[dict[str, Any]]:
        """Objectives in the order a line is tried: open ones, then solved ones with the newest answer first.

        One that waits for another (``after``) is left out until that one is solved.
        """
        done = self.state["done"]
        waiting = [o for o in self.lab["objectives"] if o["id"] not in done]
        solved = {o["id"]: o for o in self.lab["objectives"]}
        return [o for o in waiting if o.get("after") is None or o["after"] in done] + [solved[i] for i in reversed(done)]

    def _came_up_empty(self, obj: dict[str, Any], typed: str, attempts: list[tuple[str, str]]) -> bool:
        """An accepted line that found nothing in the lab's files, such as the right name in the wrong folder."""
        if self.config and not obj.get("output") and any(where == "#" and self.config.show(text) == "" for text, where in attempts):
            return True
        if not self.fs or obj.get("output") or obj.get("cwd"):
            return False
        if any(self._hit(cmd, attempts) is not None for cmd in self.lab.get("commands", [])):
            return False
        return self.fs.run(typed, self.state["cwd"]) is not None and self.fs.failed

    def _command_output(self, attempts: list[tuple[str, str]]) -> str:
        for cmd in self.lab.get("commands", []):
            hit = self._hit(cmd, attempts)
            if hit is not None:
                self._arrive(hit, cmd)
                return cmd.get("output", "")
        return ""

    def _is_known(self, word: str) -> bool:
        """A command this shell or lab knows. IOS also knows abbreviations of 2+ letters (``sh`` = ``show``)."""
        known = self._known_words() | COMMON_COMMANDS[self.lab["shell"]]
        if self.lab["shell"] == "powershell":
            known |= {*POWERSHELL_SHORT, *(w.lower() for w in POWERSHELL_PAGES)}
        elif self.lab["shell"] == "cmd":
            known |= set(CMD_PAGES)
        elif self.fs:
            known |= set(POSIX_COMMANDS)
        if word in known:
            return True
        return self.lab["shell"] == "ios" and len(word) >= 2 and any(k.startswith(word) for k in known)

    def _known_words(self) -> set[str]:
        words = set()
        for entry in (*self.lab["objectives"], *self.lab.get("commands", [])):
            if entry.get("match") == "regex":
                continue
            for a in entry["accept"]:
                w = _first_word(a, self.lab["shell"])
                if w:
                    words.add(w)
        return words

    def _help_extras(self) -> list[str]:
        """The lines of ``help`` about manual pages and Tab, where the shell has them."""
        shell = self.lab["shell"]
        if shell in CODE_SHELLS:
            return []
        ask = {"bash": "man ls", "zsh": "man ls", "cmd": "dir /?", "powershell": "Get-Help Get-ChildItem"}.get(shell)
        return ["", *([f"  {ask}: a short manual page (works for most commands)"] if ask else []),
                "  Tab: finish the word you are typing"]

    def _builtin(self, word: str) -> Reply:
        if word == "help":
            lines = ["SparkQuill Terminal Lab: every output here is simulated. Nothing runs on your machine.",
                     "", "  help      this list", "  tasks     show the objectives", "  hint      a nudge for the next objective",
                     "  history   commands you have typed", "  clear     clear the screen (cls, Clear-Host)",
                     "  exit      leave the lab", *self._help_extras(), "", "Everything else is sent to the simulated shell."]
            return Reply("builtin", "\n".join(lines))
        if word == "tasks":
            lines = [f"[{'x' if ok else ' '}] {i + 1}. {o['task']}" for i, (o, ok) in enumerate(self.objectives())]
            return Reply("builtin", "\n".join(lines))
        if word == "hint":
            return Reply("builtin", self.hint())
        if word == "history":
            hist = self.state["history"]
            return Reply("builtin", "\n".join(f"{i + 1:>4}  {h}" for i, h in enumerate(hist)))
        if word in ("clear", "cls", "clear-host"):
            return Reply("builtin", clear=True)
        return Reply("exit", "logout" if self.lab["shell"] in ("bash", "zsh") else "")


def is_code_lab(lab: dict[str, Any]) -> bool:
    """True for labs in a language console (Python, C#, Rust) rather than a system shell."""
    return lab.get("shell") in CODE_SHELLS


# --------------------------------------------------------------------------- files and catalog

@dataclass(frozen=True)
class LabFolderReport:
    labs: list[tuple[Any, dict[str, Any]]]
    errors: list[tuple[Any, Exception]]


def load_lab(path: Any) -> dict[str, Any]:
    """Read and validate one lab file (named ``<id>.json``)."""
    from pathlib import Path
    from .files import read_json
    p = Path(path)
    lab = validate_lab(read_json(p), source=p.name)
    if p.name != f"{lab['id']}.json":
        raise LabValidationError(f"{p.name} holds lab {lab['id']!r}.",
                                 [{"path": "id", "message": f'file must be named "{lab["id"]}.json"'}],
                                 details={"source": p.name})
    return lab


def load_labs_dir(folder: Any) -> LabFolderReport:
    """Load every lab in ``folder``. Anything but ``<id>.json`` labs (and README.md) is an error."""
    from pathlib import Path
    from .errors import SparkQuillError, wrap_error
    labs: list[tuple[Any, dict[str, Any]]] = []
    errors: list[tuple[Any, Exception]] = []
    folder = Path(folder)
    if not folder.is_dir():
        return LabFolderReport(labs, errors)
    seen: dict[str, Any] = {}
    for p in sorted(folder.iterdir()):
        if p.name == "README.md":
            continue
        if p.is_dir() or p.suffix != ".json" or p.name.startswith("."):
            errors.append((p, LabValidationError(f"{p.name} is not a lab file.",
                                                 [{"path": "lab", "message": "labs/ holds only <id>.json lab files"}])))
            continue
        try:
            lab = load_lab(p)
        except SparkQuillError as err:
            errors.append((p, err))
            continue
        except Exception as err:  # noqa: BLE001 - reported, never swallowed
            errors.append((p, wrap_error(err, LabValidationError)))
            continue
        if lab["id"] in seen:
            errors.append((p, LabValidationError(f"Duplicate lab id {lab['id']!r}.",
                                                 [{"path": "id", "message": "is used by another lab"}])))
            continue
        seen[lab["id"]] = p
        labs.append((p, lab))
    return LabFolderReport(labs, errors)


PLATFORM_ORDER = {p: i for i, p in enumerate(PLATFORMS)}
SHELL_ORDER = {s: i for i, s in enumerate(SHELLS)}


def build_lab_catalog(labs: list[dict[str, Any]], guides: Mapping[str, list[dict[str, str]]] | None = None) -> dict[str, Any]:
    """The generated ``labs/index.json`` the web app reads. ``guides`` maps a lab id to its study guides, as ``{"title", "url"}``."""
    guides = guides or {}
    tier = {d: i for i, d in enumerate(DIFFICULTIES)}

    def rank(lab: dict[str, Any]) -> tuple[int, int, int, str]:
        return (PLATFORM_ORDER[lab["platform"]], SHELL_ORDER[lab["shell"]], tier.get(lab.get("difficulty", ""), 9),
                lab["title"].lower())
    entries = []
    for lab in sorted(labs, key=rank):
        entry = {"id": lab["id"], "file": f"{lab['id']}.json", "title": lab["title"],
                 "description": lab.get("description", ""), "platform": lab["platform"], "shell": lab["shell"],
                 "difficulty": lab.get("difficulty", ""), "objectives": len(lab["objectives"]),
                 "timeLimit": lab.get("timeLimit", 0), "tags": lab.get("tags", [])}
        if guides.get(lab["id"]):
            entry["guides"] = guides[lab["id"]]
        entries.append(entry)
    return {"schema": LAB_CATALOG_SCHEMA, "labs": entries}


def dumps_lab(lab: dict[str, Any]) -> str:
    import json
    return json.dumps({"$schema": "../schema/lab.schema.json", **lab}, indent=2, ensure_ascii=False) + "\n"


__all__ = [
    "LAB_SCHEMA", "LAB_LIMITS", "PLATFORMS", "SHELLS", "CODE_SHELLS", "is_code_lab", "ios_navigate",
    "IOS_SUBMODES", "LabSession", "Reply", "check_lab", "validate_lab",
    "load_lab", "load_labs_dir", "build_lab_catalog", "dumps_lab", "prompt", "not_found",
]
