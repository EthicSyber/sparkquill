"""The small read-only filesystem behind a Terminal Lab.

A lab in a system shell (bash, zsh, Command Prompt or PowerShell) can list its
``files``. The simulator then answers everyday commands from that list, so
``ls``, ``cd``, ``cat`` and ``grep`` always agree with each other and the lab
file does not have to spell every output out. ``web/assets/js/core/labfs.js``
is the mirror of this module; ``tests/fixtures/labs/sim.json`` keeps the two in
step.

Nothing here touches the real disk. :class:`LabFS` is built from the lab file,
and a command it can't answer truthfully returns ``None``, which the simulator
reports as "no output for that exact command".
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import cmp_to_key
from types import MappingProxyType
from typing import Any, Callable, Iterable

from .matching import squash, trim
from .schema import Adder, _text, _unknown_keys

#: The shells that can have ``files``.
FS_SHELLS = ("bash", "zsh", "cmd", "powershell")
FILE_KEYS = ("path", "dir", "content", "size", "modified", "owner", "mode", "hidden")
FS_LIMITS = MappingProxyType({"maxFiles": 200, "maxPath": 200, "maxContent": 20000, "maxSize": 10**12,
                              "maxPrinted": 20000})
DEFAULT_MODIFIED = "2026-12-01 09:00"

_MODIFIED = re.compile(r"^[0-9]{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01]) (?:[01][0-9]|2[0-3]):[0-5][0-9]$")
_OWNER = re.compile(r"^[a-z_][a-z0-9_-]{0,31}(?::[a-z_][a-z0-9_-]{0,31})?$")
_MODE = re.compile(r"^[0-7]{3,4}$")
_POSIX_PATH = re.compile(r"^/(?:[!-.0-~][ -.0-~]*(?:/[!-.0-~][ -.0-~]*)*)?$")
_WINDOWS_PATH = re.compile(r"""^[A-Z]:\\(?:[^\\/:*?"<>|\x00-\x1f\x7f-\uffff]+(?:\\[^\\/:*?"<>|\x00-\x1f\x7f-\uffff]+)*)?$""")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_NUMBER = re.compile(r"^[0-9]{1,6}$")
_ASCII_ALNUM = re.compile(r"[^A-Za-z0-9]")
_ASCII_LOWER = {c: c + 32 for c in range(65, 91)}
_WIDTH = 80


def is_windows_shell(shell: str) -> bool:
    return shell in ("cmd", "powershell")


def _path_ok(path: str, shell: str) -> bool:
    if is_windows_shell(shell):
        return _WINDOWS_PATH.match(path) is not None and not any(p.endswith((" ", ".")) for p in path.split("\\")[1:])
    return _POSIX_PATH.match(path) is not None and not any(p in (".", "..") for p in path.split("/"))


def check_files(raw: object, shell: str | None, add: Adder) -> list[dict[str, Any]]:
    """Validate a lab's ``files``. Returns the normalised list; problems go to ``add``."""
    out: list[dict[str, Any]] = []
    if not isinstance(raw, list):
        add("files", "must be an array")
        return out
    if len(raw) > FS_LIMITS["maxFiles"]:
        add("files", f"at most {FS_LIMITS['maxFiles']} files")
        return out
    if shell is None:
        return out
    if shell not in FS_SHELLS:
        add("files", f"only work in a system shell ({', '.join(FS_SHELLS)})")
        return out
    windows = is_windows_shell(shell)
    seen: dict[str, bool] = {}
    for i, f in enumerate(raw):
        p = f"files[{i}]"
        if not isinstance(f, dict):
            add(p, "must be an object")
            continue
        _unknown_keys(f, FILE_KEYS, p, add)
        entry: dict[str, Any] = {}
        path = _text(f.get("path"), f"{p}.path", FS_LIMITS["maxPath"], add, True)
        if path and not _path_ok(path, shell):
            add(f"{p}.path", 'must be a full Windows path such as "C:\\Logs\\app.log"' if windows
                else 'must be a full path such as "/var/log/auth.log"')
            path = ""
        entry["path"] = path
        is_dir = False
        if f.get("dir") is not None:
            if f["dir"] is not True:
                add(f"{p}.dir", "must be true, or left out for a file")
            is_dir = f["dir"] is True
        if path:
            key = path.lower() if windows else path
            if key in seen:
                add(f"{p}.path", f'duplicate path "{path}"')
            seen[key] = is_dir
        if is_dir:
            entry["dir"] = True
            for k in ("content", "size"):
                if f.get(k) is not None:
                    add(f"{p}.{k}", "is for files, not folders")
        else:
            if f.get("content") is not None and f.get("size") is not None:
                add(p, "give content or a size, not both")
            elif f.get("size") is not None:
                size = f["size"]
                whole = isinstance(size, (int, float)) and not isinstance(size, bool) and float(size).is_integer()
                if not whole or not 0 <= size <= FS_LIMITS["maxSize"]:
                    add(f"{p}.size", f"must be a whole number of bytes from 0 to {FS_LIMITS['maxSize']}")
                else:
                    entry["size"] = int(size)
            else:
                entry["content"] = _text(f.get("content"), f"{p}.content", FS_LIMITS["maxContent"], add, False,
                                         keep_whitespace=True)
        if f.get("modified") is not None:
            if not isinstance(f["modified"], str) or not _MODIFIED.match(f["modified"]):
                add(f"{p}.modified", 'must be a date and time such as "2026-12-20 09:14"')
            else:
                entry["modified"] = f["modified"]
        for k, pattern, example in (("owner", _OWNER, '"root" or "root:adm"'), ("mode", _MODE, '"640" or "4755"')):
            if f.get(k) is None:
                continue
            if windows:
                add(f"{p}.{k}", "is only for bash and zsh labs")
            elif not isinstance(f[k], str) or not pattern.match(f[k]):
                add(f"{p}.{k}", f"must look like {example}")
            else:
                entry[k] = f[k]
        if f.get("hidden") is not None:
            if not windows:
                add(f"{p}.hidden", "is only for Windows labs; start the name with a dot instead")
            elif not isinstance(f["hidden"], bool):
                add(f"{p}.hidden", "must be true or false")
            elif f["hidden"]:
                entry["hidden"] = True
        out.append(entry)
    sep = "\\" if windows else "/"
    for i, entry in enumerate(out):
        parent = entry["path"]
        while parent.count(sep) > 1:
            parent = parent.rsplit(sep, 1)[0]
            if seen.get(parent.lower() if windows else parent) is False:
                add(f"files[{i}].path", f'"{parent}" is a file, so nothing can be inside it')
                break
    return out


# --------------------------------------------------------------------------- the tree

@dataclass
class Node:
    path: str
    name: str
    is_dir: bool
    modified: str
    owner: str
    group: str
    mode: int
    hidden: bool = False
    content: str | None = None
    size: int = 0
    children: dict[str, "Node"] = field(default_factory=dict)


def _utf8_length(text: str) -> int:
    return len(text.encode("utf-8", "surrogatepass"))


def _collate(text: str) -> tuple[str, str, str]:
    """Sort key close to the en_US.UTF-8 order: letters and digits first, then case, then punctuation."""
    letters = _ASCII_ALNUM.sub("", text)
    return letters.lower(), letters.swapcase(), text


class Need(Exception):
    """Raised inside a command the filesystem can't answer. Never leaves this module."""


#: What a command prints: ``(is_error, text)`` pieces in order.
Chunks = list


class LabFS:
    """The files of one lab, and the commands that read them."""

    def __init__(self, lab: dict[str, Any], *, home: str, start: str, user: str, host: str):
        self.shell: str = lab["shell"]
        self.windows = is_windows_shell(self.shell)
        self.mac = lab["platform"] == "macos"
        self.sep = "\\" if self.windows else "/"
        self.home = home
        self.user = user
        self.host = host
        self.start = start
        self.failed = False
        self.empty = False  # a search in this line had no match
        self.root = False
        top = self.start[:3] if self.windows and re.match(r"^[A-Za-z]:\\", start) else "C:\\" if self.windows else "/"
        self.top = top[:1].upper() + top[1:]
        listed = {self._key(f["path"]): f for f in lab.get("files", [])}
        self.nodes: dict[str, Node] = {}
        folders = [home, start]
        for entry in (*lab["objectives"], *lab.get("commands", [])):
            folders += [entry[k] for k in ("in", "cwd") if entry.get(k)]
        wanted = [(f["path"], f) for f in lab.get("files", [])]
        wanted += [(p, None) for p in folders if _path_ok(p, self.shell)]
        for path, _ in wanted:
            for part in self._lineage(path):
                key = self._key(part)
                if key not in self.nodes:
                    self.nodes[key] = self._make(part, listed.get(key))
        for node in list(self.nodes.values()):
            parent = self.parent(node)
            if parent is not node:
                parent.children[self._key(node.name)] = node
        for node in sorted(self.nodes.values(), key=lambda n: -n.path.count(self.sep)):
            if node.is_dir and "modified" not in listed.get(self._key(node.path), {}):
                times = [c.modified for c in node.children.values()]
                node.modified = max(times) if times else DEFAULT_MODIFIED

    # -- building ------------------------------------------------------------
    def _key(self, path: str) -> str:
        return path.lower() if self.windows else path

    def _lineage(self, path: str) -> list[str]:
        """The path's root, every folder on the way, and the path itself."""
        root = path[:3] if self.windows else "/"
        out = [root]
        for part in path[len(root):].split(self.sep):
            if part:
                out.append(out[-1] + ("" if out[-1].endswith(self.sep) else self.sep) + part)
        return out

    def _make(self, path: str, entry: dict[str, Any] | None) -> Node:
        entry = entry or {"dir": True}
        is_dir = bool(entry.get("dir"))
        name = path if path in ("/", path[:3]) and path.endswith(self.sep) else path.rsplit(self.sep, 1)[-1]
        mine = path == self.home or path.startswith(self.home + self.sep)
        owner, _, group = entry.get("owner", self.user if mine else "root").partition(":")
        if not group:
            group = ("staff" if owner == self.user else "wheel") if self.mac else owner
        content = entry.get("content")
        if content:
            content += "\n"
        return Node(path=path, name=name, is_dir=is_dir, modified=entry.get("modified", DEFAULT_MODIFIED), owner=owner,
                    group=group, mode=int(entry.get("mode", "755" if is_dir else "644"), 8),
                    hidden=bool(entry.get("hidden")) or (not self.windows and name.startswith(".")),
                    content=None if is_dir else content, size=entry["size"] if "size" in entry
                    else _utf8_length(content or ""))

    def parent(self, node: Node) -> Node:
        chain = self._lineage(node.path)
        return self.nodes[self._key(chain[-2] if len(chain) > 1 else chain[0])]

    def listing(self, node: Node) -> list[Node]:
        """A folder's entries in the order the shell lists them."""
        kids = list(node.children.values())
        if self.windows:
            return sorted(kids, key=lambda n: (n.name.lower(), n.name))
        if self.mac:
            return sorted(kids, key=lambda n: n.name)
        return sorted(kids, key=lambda n: _collate(n.name))

    # -- paths ---------------------------------------------------------------
    def absolute(self, path: str, cwd: str) -> str:
        """``path`` as typed at ``cwd``, made full and tidy. It need not exist."""
        if self.windows:
            path = path.replace("/", "\\")
            if self.shell == "powershell" and (path == "~" or path.startswith("~\\")):
                path = self.home + path[1:]
            if re.match(r"^[A-Za-z]:", path):
                drive, rest = path[:2].upper(), path[2:]
                if not rest.startswith("\\"):
                    here = cwd[3:] if drive == cwd[:2].upper() else ""
                    rest = "\\" + here + "\\" + rest
            elif path.startswith("\\"):
                drive, rest = cwd[:2], path
            else:
                drive, rest = cwd[:2], cwd[2:] + "\\" + path
            base = drive + "\\"
        else:
            if path == "~" or path.startswith("~/"):
                path = self.home + path[1:]
            rest = path if path.startswith("/") else f"{cwd}/{path}"
            base = "/"
        parts: list[str] = []
        for part in rest.split(self.sep):
            if part == "..":
                if parts:
                    parts.pop()
            elif part not in ("", "."):
                parts.append(part)
        return base + self.sep.join(parts)

    def find(self, path: str, cwd: str) -> Node | None:
        return self.nodes.get(self._key(self.absolute(path, cwd)))

    def _may(self, node: Node, bit: int) -> bool:
        """Whether the user has permission ``bit`` (4 read, 1 enter) on ``node``."""
        if self.windows or self.root or self.user == "root":
            return True
        if node.owner == self.user:
            return bool(node.mode >> 6 & bit)
        if node.group == self.user or (self.mac and node.group == "staff"):
            return bool(node.mode >> 3 & bit)
        return bool(node.mode & bit)

    def lookup(self, path: str, cwd: str) -> tuple[Node | None, str]:
        """``(node, "")``, or ``(None, reason)`` with the reason worded the Unix way."""
        full = self.absolute(path, cwd)
        chain = self._lineage(full)
        for part in chain[:-1]:
            node = self.nodes.get(self._key(part))
            if node is None:
                return None, "No such file or directory"
            if not node.is_dir:
                return None, "Not a directory"
            if not self._may(node, 1):
                return None, "Permission denied"
        node = self.nodes.get(self._key(chain[-1]))
        if node is None:
            return None, "No such file or directory"
        if not node.is_dir and len(path) > 1 and path.endswith(self.sep):
            return None, "Not a directory"
        return node, ""

    def canonical(self, line: str, cwd: str) -> str:
        """``line`` with every argument that names a file here replaced by its full path.

        ``cat auth.log`` in ``/var/log`` and ``cat /var/log/auth.log`` anywhere give the same text, so
        an objective written one way accepts the other.
        """
        out: list[str] = []
        for i, raw in enumerate(re.findall(r"""(?:[^ \t"']|"[^"]*"|'[^']*'|["'])+""", trim(line))):
            word = raw[1:-1] if len(raw) > 1 and raw[0] == raw[-1] and raw[0] in "\"'" else raw
            slash = self.windows and self.shell == "cmd" and word.startswith("/")
            node = None if i == 0 or not word or word.startswith("-") or slash else self.find(word, cwd)
            out.append(f'"{node.path}"' if node else raw)
        return squash(" ".join(out))

    # -- running a line ------------------------------------------------------
    def run(self, typed: str, cwd: str) -> tuple[str, str] | None:
        """``(output, folder)`` for a line this filesystem can answer, else ``None``.

        ``failed`` then says whether the line found nothing: an error, or no output and no move.
        """
        self.root = False
        self.failed = self.empty = False
        try:
            if self._key(cwd) not in self.nodes:
                return None
            if self.shell == "powershell":
                reply = self._run_powershell(typed, cwd)
            else:
                reply = self._run_cmd(typed, cwd) if self.windows else self._run_posix(typed, cwd)
            if reply is not None and (self.empty or not reply[0] and reply[1] == cwd):
                self.failed = True
            return reply
        except Need:
            return None
        finally:
            self.root = False

    def _fail(self, text: str) -> str:
        """An error message, noted in ``failed``."""
        self.failed = True
        return text

    def _show(self, chunks: Chunks) -> str:
        text = "".join(t for _, t in chunks)
        if len(text) > FS_LIMITS["maxPrinted"]:
            text = text[: FS_LIMITS["maxPrinted"]] + "\n[sim] The rest is cut off here."
        return text[:-1] if text.endswith("\n") else text

    def text_of(self, node: Node) -> str:
        if node.content is None:
            raise Need  # a binary file: its bytes are not in the lab
        return node.content

    # ================================================================= bash and zsh
    def _run_posix(self, typed: str, cwd: str) -> tuple[str, str] | None:
        stages, quiet = self._posix_words(typed)
        stdin: str | None = None
        shown: Chunks = []
        for i, words in enumerate(stages):
            last = i == len(stages) - 1
            self.root = False
            if words and words[0][0] == "sudo" and len(words) > 1 and not words[1][0].startswith("-"):
                self.root = True
                words = words[1:]
            name = words[0][0]
            if name == "cd":
                if len(stages) > 1 or self.root:
                    return None
                return self._posix_cd([w for w, _ in self._expand(words[1:], cwd)], cwd)
            command = POSIX.get(name)
            if command is None:
                return None
            args = [w for w, _ in self._expand(words[1:], cwd)]
            chunks = command(self, args, stdin, cwd, last)
            shown += [c for c in chunks if (last or c[0]) and not (c[0] and quiet)]
            stdin = "".join(t for err, t in chunks if not err)
        self.failed = not any(t for err, t in shown if not err)
        return self._show(shown), cwd

    def _posix_words(self, typed: str) -> tuple[list[list[tuple[str, bool]]], bool]:
        """Split a line into pipeline stages of ``(word, has a live wildcard)``. Refuses what isn't simulated."""
        quiet = False
        m = re.search(r"[ \t]+2>[ \t]*/dev/null$", typed)
        if m:
            quiet = True
            typed = typed[: m.start()]
        stages: list[list[tuple[str, bool]]] = [[]]
        word: str | None = None
        glob = False
        i, n = 0, len(typed)

        def variable(at: int) -> tuple[str, int]:
            m = re.compile(r"\$(?:([A-Za-z_][A-Za-z0-9_]*)|\{([A-Za-z_][A-Za-z0-9_]*)\})").match(typed, at)
            if m is None:
                if at + 1 < n and re.match(r"[({0-9?$!#@*-]", typed[at + 1]):
                    raise Need
                return "$", at + 1
            values = {"HOME": self.home, "USER": self.user}
            value = values.get(m.group(1) or m.group(2))
            if value is None:
                raise Need
            return value, m.end()
        while i < n:
            ch = typed[i]
            if ch in " \t":
                if word is not None:
                    stages[-1].append((word, glob))
                word, glob = None, False
                i += 1
            elif ch == "|":
                if word is not None:
                    stages[-1].append((word, glob))
                word, glob = None, False
                if not stages[-1] or typed[i + 1:i + 2] in ("|", "&"):
                    raise Need
                stages.append([])
                i += 1
            elif ch == "'":
                end = typed.find("'", i + 1)
                if end < 0:
                    raise Need
                word = (word or "") + typed[i + 1:end]
                i = end + 1
            elif ch == '"':
                word = word or ""
                i += 1
                while i < n and typed[i] != '"':
                    if typed[i] == "\\" and i + 1 < n and typed[i + 1] in '"\\$`':
                        word += typed[i + 1]
                        i += 2
                    elif typed[i] == "$":
                        value, i = variable(i)
                        word += value
                    elif typed[i] == "`":
                        raise Need
                    else:
                        word += typed[i]
                        i += 1
                if i >= n:
                    raise Need
                i += 1
            elif ch == "\\":
                if i + 1 >= n:
                    raise Need
                word = (word or "") + typed[i + 1]
                i += 2
            elif ch == "$":
                value, i = variable(i)
                word = (word or "") + value
            elif ch == "~" and word is None and typed[i + 1:i + 2] in ("", " ", "\t", "/", "|"):
                word = self.home
                i += 1
            elif ch in ";&<>()`{}!\n" or (ch == "#" and word is None):
                raise Need
            else:
                glob = glob or ch in "*?["
                word = (word or "") + ch
                i += 1
        if word is not None:
            stages[-1].append((word, glob))
        if any(not s for s in stages):
            raise Need
        return stages, quiet

    def _expand(self, words: list[tuple[str, bool]], cwd: str) -> list[tuple[str, bool]]:
        """Wildcards in the last part of a path, as the shell expands them."""
        out: list[tuple[str, bool]] = []
        for word, glob in words:
            head, slash, tail = word.rpartition("/")
            if not glob or word.startswith("-") or not re.search(r"[*?[]", tail):
                if glob and re.search(r"[*?[]", head):
                    raise Need
                out.append((word, False))
                continue
            if re.search(r"[*?[]", head):
                raise Need
            folder = self.find(head + slash if slash else ".", cwd)
            names = [] if folder is None or not folder.is_dir else [
                n.name for n in self.listing(folder) if glob_match(tail, n.name) and (tail.startswith(".") or not n.hidden)]
            if not names and self.shell == "zsh":
                raise Need
            out += [(head + slash + name, False) for name in names] or [(word, False)]
        return out

    def _posix_cd(self, args: list[str], cwd: str) -> tuple[str, str] | None:
        if len(args) > 1 or args[:1] == ["-"]:
            return None
        target = args[0] if args else self.home
        node, why = self.lookup(target, cwd)
        if node is not None and not node.is_dir:
            node, why = None, "Not a directory"
        if node is not None and not self._may(node, 1):
            node, why = None, "Permission denied"
        if node is not None:
            return "", node.path
        if self.shell == "zsh":
            return self._fail(f"cd: {why.lower()}: {target}"), cwd
        return self._fail(f"bash: cd: {target}: {why}"), cwd

    def _options(self, args: list[str], flags: str, values: str = "", long: dict[str, str] | None = None
                 ) -> tuple[dict[str, Any], list[str]]:
        """Read ``-abc``, ``-n 5``, ``-n5`` and ``--long`` options. An unknown one raises :class:`Need`."""
        opts: dict[str, Any] = {}
        rest: list[str] = []
        i = 0
        while i < len(args):
            a = args[i]
            i += 1
            if a == "--":
                rest += args[i:]
                break
            if a.startswith("--"):
                key, eq, value = a[2:].partition("=")
                short = (long or {}).get(key)
                if short is None or bool(eq) != (short in values):
                    raise Need
                opts[short] = value if eq else True
                continue
            if len(a) < 2 or a[0] != "-":
                rest.append(a)
                continue
            j = 1
            while j < len(a):
                ch = a[j]
                j += 1
                if ch in flags:
                    opts[ch] = True
                elif ch in values:
                    if j < len(a):
                        value = a[j:]
                    elif i < len(args):
                        value = args[i]
                        i += 1
                    else:
                        raise Need
                    opts.setdefault("order", []).append((ch, value))
                    opts[ch] = value
                    break
                else:
                    raise Need
        return opts, rest

    def _read(self, name: str, files: list[str], stdin: str | None, cwd: str
              ) -> list[tuple[str, str | None, str]]:
        """``(label, text or None, problem)`` for each file argument, or for the piped input."""
        if not files or files == ["-"]:
            if stdin is None:
                raise Need  # would wait for the keyboard
            return [("", stdin, "")]
        out: list[tuple[str, str | None, str]] = []
        for f in files:
            node, why = self.lookup(f, cwd)
            if node is not None and node.is_dir:
                why = "Is a directory"
            elif node is not None and not self._may(node, 4):
                why = "Permission denied"
            if node is None or why:
                out.append((f, None, why))
            else:
                out.append((f, self.text_of(node), ""))
        return out

    # -- ls ------------------------------------------------------------------
    def _date(self, node: Node) -> str:
        m = node.modified
        return f"{_MONTHS[int(m[5:7]) - 1]} {int(m[8:10]):>2} {m[11:]}"

    def _perms(self, node: Node) -> str:
        out = "d" if node.is_dir else "-"
        for shift, special, letter in ((6, 0o4000, "s"), (3, 0o2000, "s"), (0, 0o1000, "t")):
            bits = node.mode >> shift & 7
            x = "x" if bits & 1 else "-"
            if node.mode & special:
                x = letter if bits & 1 else letter.upper()
            out += ("r" if bits & 4 else "-") + ("w" if bits & 2 else "-") + x
        return out

    def _size(self, node: Node) -> int:
        if not node.is_dir:
            return node.size
        return 64 + 32 * len(node.children) if self.mac else 4096

    def _human(self, size: int) -> str:
        if size < 1024:
            return f"{size}B" if self.mac else str(size)
        units = "KMGTP"
        power = 0
        scale = 1024
        while size >= scale * 1024 and power < 4:
            scale *= 1024
            power += 1
        if self.mac:
            tenths = (size * 20 + scale) // (scale * 2)
            whole = (size * 2 + scale) // (scale * 2)
        else:
            tenths = -(-size * 10 // scale)
            whole = -(-size // scale)
        if tenths < 100:
            return f"{tenths // 10}.{tenths % 10}{units[power]}"
        if whole >= 1024 and power < 4:
            return f"1.0{units[power + 1]}"
        return f"{whole}{units[power]}"

    def _links(self, node: Node) -> int:
        if not node.is_dir:
            return 1
        return 2 + (len(node.children) if self.mac else sum(c.is_dir for c in node.children.values()))

    def _long(self, rows: list[tuple[str, Node]], human: bool) -> str:
        cells = [(str(self._links(n)), n.owner, n.group, self._human(self._size(n)) if human else str(self._size(n)))
                 for _, n in rows]
        wide = [max((len(c[k]) for c in cells), default=0) for k in range(4)]
        gap = "  " if self.mac else " "
        lead = "  " if self.mac else " "
        return "".join(f"{self._perms(n)}{lead}{c[0]:>{wide[0]}} {c[1]:<{wide[1]}}{gap}{c[2]:<{wide[2]}}{gap}"
                       f"{c[3]:>{wide[3]}} {self._date(n)} {name}\n" for (name, n), c in zip(rows, cells))

    def _columns(self, names: list[str]) -> str:
        """Names in columns that fit 80 characters, filled downwards like the real ``ls``."""
        if not names:
            return ""
        if self.mac:
            wide = (max(map(len, names)) + 8) // 8 * 8
            cols = max(1, _WIDTH // wide)
            rows = -(-len(names) // cols)
            return "".join("".join(names[k] + (" " * (wide - len(names[k])) if k + rows < len(names) else "")
                                   for k in range(r, len(names), rows)) + "\n" for r in range(rows))
        for rows in range(1, len(names) + 1):
            widths = [max(map(len, names[k:k + rows])) for k in range(0, len(names), rows)]
            if sum(widths) + 2 * (len(widths) - 1) < _WIDTH or rows == len(names):
                return "".join("".join(names[k] + (" " * (widths[k // rows] + 2 - len(names[k])) if k + rows < len(names)
                                                   else "") for k in range(r, len(names), rows)) + "\n"
                               for r in range(rows))
        return ""

    def _ls(self, args: list[str], stdin: str | None, cwd: str, tty: bool) -> Chunks:
        opts, paths = self._options(args, "alAh1drtSF", long={"all": "a", "almost-all": "A", "human-readable": "h",
                                                             "reverse": "r", "directory": "d"})
        chunks: Chunks = []
        files: list[tuple[str, Node]] = []
        folders: list[tuple[str, Node]] = []
        for p in paths or ["."]:
            node, why = self.lookup(p, cwd)
            if node is None:
                chunks.append((True, f"ls: {p}: {why}\n" if self.mac else f"ls: cannot access '{p}': {why}\n"))
            elif node.is_dir and not opts.get("d"):
                folders.append((p, node))
            else:
                files.append((p, node))

        def order(rows: list[tuple[str, Node]]) -> list[tuple[str, Node]]:
            rows = sorted(rows, key=lambda r: r[0] if self.mac else _collate(r[0]))
            if opts.get("S"):
                rows.sort(key=lambda r: -self._size(r[1]))
            elif opts.get("t"):
                newest = sorted({r[1].modified for r in rows}, reverse=True)
                rows = [r for when in newest for r in rows if r[1].modified == when]
            return rows[::-1] if opts.get("r") else rows

        def show(rows: list[tuple[str, Node]], total: bool) -> str:
            quoted = tty and not self.mac and any(_quote(name) != name for name, _ in rows)
            named = [((" " if quoted and _quote(name) == name else "") + (_quote(name) if quoted else name)
                      + ("/" if opts.get("F") and n.is_dir else "*" if opts.get("F") and n.mode & 0o111 else ""), n)
                     for name, n in rows]
            if not opts.get("l"):
                names = [name for name, _ in named]
                return "".join(f"{x}\n" for x in names) if opts.get("1") or not tty else self._columns(names)
            head = ""
            if total:
                if self.mac:
                    head = f"total {sum(-(-n.size // 4096) * 8 for _, n in rows if not n.is_dir)}\n"
                else:
                    blocks = sum(-(-self._size(n) // 4096) * 4 for _, n in rows)
                    head = f"total {self._human(blocks * 1024) if opts.get('h') else blocks}\n"
            return head + self._long(named, bool(opts.get("h")))
        if files:
            chunks.append((False, show(order(files), False)))
        for k, (p, node) in enumerate(order(folders) if len(folders) > 1 else folders):
            gap = "\n" if k or files else ""
            if len(paths) > 1:
                chunks.append((False, f"{gap}{p}:\n"))
            if not self._may(node, 4):
                chunks.append((True, f"ls: {node.name}: Permission denied\n" if self.mac
                               else f"ls: cannot open directory '{p}': Permission denied\n"))
                continue
            rows = [(n.name, n) for n in self.listing(node) if not n.hidden or opts.get("a") or opts.get("A")]
            if opts.get("a"):
                rows += [(".", node), ("..", self.parent(node))]
            chunks.append((False, show(order(rows), True)))
        return chunks

    # -- reading files -------------------------------------------------------
    def _cat(self, args: list[str], stdin: str | None, cwd: str, tty: bool, name: str = "cat") -> Chunks:
        opts, files = self._options(args, "n" if name == "cat" else "")
        chunks: Chunks = []
        number = 0
        for label, text, why in self._read(name, files, stdin, cwd):
            if text is None:
                chunks.append((True, f"{name}: {label if self.mac else _quote(label)}: {why}\n"))
            elif opts.get("n"):
                rows = []
                for line in _lines(text):
                    number += 1
                    rows.append(f"{number:>6}\t{line}\n")
                chunks.append((False, "".join(rows)))
            else:
                chunks.append((False, text))
        return chunks

    def _head_tail(self, name: str, args: list[str], stdin: str | None, cwd: str) -> Chunks:
        short = any(re.match(r"^-[0-9]+$", a) for a in args)
        args = [f"-n{a[1:]}" if re.match(r"^-[0-9]+$", a) else a for a in args]
        opts, files = self._options(args, "q", "n", {"lines": "n"})
        if short and name == "tail" and len(files) > 1:
            raise Need
        count = str(opts.get("n", "10"))
        skip = name == "tail" and count.startswith("+")
        if not _NUMBER.match(count.lstrip("+") if skip else count):
            raise Need
        n = int(count.lstrip("+"))
        chunks: Chunks = []
        shown = 0
        for label, text, why in self._read(name, files, stdin, cwd):
            if text is None and why != "Is a directory":
                chunks.append((True, f"{name}: {label}: {why}\n" if self.mac
                               else f"{name}: cannot open '{label}' for reading: {why}\n"))
                continue
            if len(files) > 1 and not opts.get("q"):
                chunks.append((False, f"{chr(10) if shown else ''}==> {label} <==\n"))
            shown += 1
            if text is None:
                chunks.append((True, f"{name}: error reading '{label}': {why}\n"))
                continue
            lines = _lines(text)
            part = lines[max(0, n - 1):] if skip else lines[:n] if name == "head" else lines[len(lines) - n if n < len(lines) else 0:]
            chunks.append((False, "".join(f"{x}\n" for x in part)))
        return chunks

    def _wc(self, args: list[str], stdin: str | None, cwd: str, tty: bool) -> Chunks:
        opts, files = self._options(args, "lwc", long={"lines": "l", "words": "w", "bytes": "c"})
        want = [k for k in "lwc" if opts.get(k)] or list("lwc")
        rows: list[tuple[str, dict[str, int] | None, str]] = []
        for label, text, why in self._read("wc", files, stdin, cwd):
            counts = None if text is None else {"l": len(_lines(text)), "w": len(re.findall(r"[^ \t\n\r\f\v]+", text)),
                                                "c": _utf8_length(text)}
            rows.append((label, counts, why))
        good = [c for _, c, _ in rows if c]
        total = {k: sum(c[k] for c in good) for k in "lwc"}
        if self.mac:
            wide = 8
        elif not files:
            wide = 7 if len(want) > 1 else 1
        elif len(files) == 1 and len(want) == 1:
            wide = 1
        else:
            wide = 7 if any(why == "Is a directory" for _, _, why in rows) else len(str(total["c"]))
        glue = "" if self.mac else " "

        def row(counts: dict[str, int], label: str) -> str:
            return glue.join(f"{counts[k]:>{wide}}" for k in want) + (f" {label}" if label else "") + "\n"
        chunks: Chunks = []
        for label, counts, why in rows:
            if counts is None:
                chunks.append((True, f"wc: {label}: {why}\n"))
                if why == "Is a directory" and not self.mac:
                    chunks.append((False, row({"l": 0, "w": 0, "c": 0}, label)))
            else:
                chunks.append((False, row(counts, label)))
        if len(files) > 1:
            chunks.append((False, row(total, "total")))
        return chunks

    # -- grep ----------------------------------------------------------------
    def _walk(self, node: Node) -> Iterable[Node]:
        yield node
        if node.is_dir and self._may(node, 5):
            for child in self.listing(node):
                yield from self._walk(child)

    def _grep(self, args: list[str], stdin: str | None, cwd: str, tty: bool, extended: bool = False) -> Chunks:
        args = [a for a in args if a not in ("--color", "--color=auto", "--color=always", "--colour=auto")]
        args = [f"-C{a[1:]}" if re.match(r"^-[0-9]+$", a) else a for a in args]
        opts, rest = self._options(args, "ivcnlLowrRHhEFqs", "eABCm", {
            "ignore-case": "i", "invert-match": "v", "count": "c", "line-number": "n", "files-with-matches": "l",
            "only-matching": "o", "word-regexp": "w", "recursive": "r", "extended-regexp": "E", "fixed-strings": "F",
            "no-filename": "h", "with-filename": "H"})
        patterns = [v for k, v in opts.get("order", []) if k == "e"]
        if not patterns:
            if not rest:
                raise Need
            patterns = [rest.pop(0)]
        kind = "fixed" if opts.get("F") else "extended" if extended or opts.get("E") else "basic"
        source = "|".join(f"(?:{regex_source(p, kind)})" for p in patterns)
        if opts.get("w"):
            source = f"(?<![A-Za-z0-9_])(?:{source})(?![A-Za-z0-9_])"
        rx = compile_regex(source, bool(opts.get("i")))
        around = {}
        for k in "ABCm":
            if k in opts:
                if not _NUMBER.match(opts[k]):
                    raise Need
                around[k] = int(opts[k])
        after, before = around.get("A", around.get("C", 0)), around.get("B", around.get("C", 0))
        deep = bool(opts.get("r") or opts.get("R"))
        if deep and not rest:
            rest = ["."]
            bare = True
        else:
            bare = False
        chunks: Chunks = []
        sources: list[tuple[str, str]] = []
        if not rest:
            sources = [(label, text or "") for label, text, _ in self._read("grep", [], stdin, cwd)]
        for p in rest:
            node, why = self.lookup(p, cwd)
            if node is not None and node.is_dir and not deep:
                why = "Is a directory"
            elif node is not None and not self._may(node, 4):
                why = "Permission denied"
            if node is None or why:
                if not opts.get("s"):
                    chunks.append((True, f"grep: {p}: {why}\n"))
                continue
            if not node.is_dir:
                sources.append((p, self.text_of(node)))
                continue
            base = "" if bare else p.rstrip("/") + "/"
            for found in self._walk(node):
                label = base + found.path[len(node.path.rstrip("/")) + 1:]
                if found is node:
                    continue
                if not self._may(found, 5 if found.is_dir else 4):
                    if not opts.get("s"):
                        chunks.append((True, f"grep: {label}: Permission denied\n"))
                elif found.content is not None:
                    sources.append((label, found.content))
        named = bool(opts.get("H")) or (not opts.get("h") and (len(rest) > 1 or deep and any(
            n is not None and n.is_dir for n in (self.find(p, cwd) for p in rest))))
        self.empty = True
        for label, text in sources:
            tag = f"{label or '(standard input)'}" if named else ""
            lines = _lines(text)
            hits = [k for k, line in enumerate(lines) if bool(rx.search(line)) != bool(opts.get("v"))]
            if "m" in around:
                hits = hits[: around["m"]]
            self.empty = self.empty and not hits
            if opts.get("q"):
                continue
            if opts.get("l") or opts.get("L"):
                if bool(hits) == bool(opts.get("l")):
                    chunks.append((False, f"{label or '(standard input)'}\n"))
                continue
            if opts.get("c"):
                chunks.append((False, f"{tag + ':' if tag else ''}{len(hits)}\n"))
                continue
            rows: list[str] = []
            chosen = set(hits)
            shown = -1
            for k in hits:
                if opts.get("o"):
                    if not opts.get("v"):
                        rows += [f"{tag + ':' if tag else ''}{f'{k + 1}:' if opts.get('n') else ''}{m.group(0)}\n"
                                 for m in rx.finditer(lines[k]) if m.group(0)]
                    continue
                start = max(k - before, shown + 1)
                if (before or after) and shown >= 0 and start > shown + 1:
                    rows.append("--\n")
                stop = min(k + after, len(lines) - 1)
                for x in range(start, stop + 1):
                    if x > k and x in chosen:
                        break
                    mark = ":" if x in chosen else "-"
                    rows.append(f"{tag + mark if tag else ''}{f'{x + 1}{mark}' if opts.get('n') else ''}{lines[x]}\n")
                    shown = x
            chunks.append((False, "".join(rows)))
        return chunks

    # -- text filters --------------------------------------------------------
    def _input_lines(self, name: str, files: list[str], stdin: str | None, cwd: str) -> tuple[list[str], Chunks]:
        lines: list[str] = []
        errors: Chunks = []
        for label, text, why in self._read(name, files, stdin, cwd):
            if text is None:
                errors.append((True, f"{name}: {label}: {why}\n"))
            else:
                lines += _lines(text)
        return lines, errors

    def _sort(self, args: list[str], stdin: str | None, cwd: str, tty: bool) -> Chunks:
        opts, files = self._options(args, "rnu", long={"reverse": "r", "numeric-sort": "n", "unique": "u"})
        lines, errors = self._input_lines("sort", files, stdin, cwd)
        if errors:
            return [(True, errors[0][1].replace("sort: ", "sort: cannot read: ", 1))] if not self.mac else errors[:1]

        def number(line: str) -> float:
            m = re.match(r"[ \t]*(-?[0-9]*(?:\.[0-9]*)?)", line)
            return float(m.group(1)) if m and re.search(r"[0-9]", m.group(1)) else 0.0

        def compare(a: str, b: str) -> int:
            if opts.get("n"):
                x, y = number(a), number(b)
                if x != y:
                    return -1 if x < y else 1
                if opts.get("u"):
                    return 0
            ka, kb = _collate(a), _collate(b)
            return -1 if ka < kb else 1 if ka > kb else 0
        lines.sort(key=cmp_to_key((lambda a, b: compare(b, a)) if opts.get("r") else compare))
        if opts.get("u"):
            lines = [x for k, x in enumerate(lines) if k == 0 or compare(lines[k - 1], x) != 0]
        return [(False, "".join(f"{x}\n" for x in lines))]

    def _uniq(self, args: list[str], stdin: str | None, cwd: str, tty: bool) -> Chunks:
        opts, files = self._options(args, "cdu", long={"count": "c", "repeated": "d", "unique": "u"})
        if len(files) > 1:
            raise Need
        lines, errors = self._input_lines("uniq", files, stdin, cwd)
        if errors:
            return errors
        groups: list[tuple[str, int]] = []
        for line in lines:
            if groups and groups[-1][0] == line:
                groups[-1] = (line, groups[-1][1] + 1)
            else:
                groups.append((line, 1))
        groups = [g for g in groups if (not opts.get("d") or g[1] > 1) and (not opts.get("u") or g[1] == 1)]
        wide = 4 if self.mac else 7
        return [(False, "".join(f"{n:>{wide}} {line}\n" if opts.get("c") else f"{line}\n" for line, n in groups))]

    def _cut(self, args: list[str], stdin: str | None, cwd: str, tty: bool) -> Chunks:
        opts, files = self._options(args, "s", "dfc", {"delimiter": "d", "fields": "f", "characters": "c"})
        if ("f" in opts) == ("c" in opts) or len(opts.get("d", "\t")) != 1:
            raise Need
        ranges: list[tuple[int, int]] = []
        for part in opts.get("f", opts.get("c")).split(","):
            m = re.match(r"^([0-9]{1,4})?(-)?([0-9]{1,4})?$", part)
            if not m or not part or part == "-":
                raise Need
            low = int(m.group(1) or 1)
            ranges.append((low, int(m.group(3)) if m.group(3) else 99999 if m.group(2) else low))
        lines, errors = self._input_lines("cut", files, stdin, cwd)
        out = []
        for line in lines:
            if "c" in opts:
                out.append("".join(ch for k, ch in enumerate(line, 1) if any(a <= k <= b for a, b in ranges)))
                continue
            sep = opts.get("d", "\t")
            if sep not in line:
                if not opts.get("s"):
                    out.append(line)
                continue
            out.append(sep.join(x for k, x in enumerate(line.split(sep), 1) if any(a <= k <= b for a, b in ranges)))
        return errors + [(False, "".join(f"{x}\n" for x in out))]

    def _awk(self, args: list[str], stdin: str | None, cwd: str, tty: bool) -> Chunks:
        """Only the everyday form: ``awk '{print $1, $NF}'``, with an optional ``-F``."""
        opts, rest = self._options(args, "", "F")
        if not rest:
            raise Need
        m = re.match(r"^[ \t]*\{[ \t]*print[ \t]*((?:\$(?:[0-9]{1,2}|NF)(?:[ \t]*,[ \t]*|[ \t]*))+)\}[ \t]*$",
                     re.sub(r"[ \t]+\}", "}", rest[0]))
        sep = opts.get("F")
        if not m or m.group(1).rstrip().endswith(",") or (sep is not None and (len(sep) != 1 or sep in " \\")):
            raise Need
        fields = [[x for x in re.findall(r"\$([0-9]+|NF)", group)] for group in m.group(1).split(",")]
        lines, errors = self._input_lines("awk", rest[1:], stdin, cwd)
        out = []
        for line in lines:
            cells = line.split(sep) if sep is not None else re.findall(r"[^ \t]+", line)
            if sep is not None and line == "":
                cells = []

            def cell(name: str) -> str:
                k = len(cells) if name == "NF" else int(name)
                return line if k == 0 else cells[k - 1] if k <= len(cells) else ""
            out.append(" ".join("".join(cell(x) for x in group) for group in fields))
        return errors + [(False, "".join(f"{x}\n" for x in out))]

    def _find(self, args: list[str], stdin: str | None, cwd: str, tty: bool) -> Chunks:
        starts = []
        while args and not args[0].startswith("-"):
            starts.append(args[0])
            args = args[1:]
        if not starts and self.mac:
            raise Need
        tests: list[Callable[[Node], bool]] = []
        depth = 99
        i = 0
        while i < len(args):
            key = args[i]
            if key == "-print":
                i += 1
                continue
            if i + 1 >= len(args):
                raise Need
            value = args[i + 1]
            i += 2
            if key in ("-name", "-iname"):
                fold = key == "-iname"
                tests.append(lambda n, v=value, fold=fold: glob_match(v.lower() if fold else v, n.name.lower() if fold else n.name))
            elif key == "-type" and value in ("f", "d"):
                tests.append(lambda n, v=value: n.is_dir == (v == "d"))
            elif key == "-user":
                tests.append(lambda n, v=value: n.owner == v)
            elif key == "-perm" and re.match(r"^[-/]?[0-7]{3,4}$", value):
                bits = int(value.lstrip("-/"), 8)
                sign = value[0] if value[0] in "-/" else ""
                tests.append(lambda n, b=bits, s=sign: n.mode & b == b if s == "-" else bool(n.mode & b) if s else n.mode == b)
            elif key == "-size" and re.match(r"^[+-]?[0-9]{1,6}[ckMG]$", value):
                unit = {"c": 1, "k": 1024, "M": 1024 ** 2, "G": 1024 ** 3}[value[-1]]
                amount = int(value.strip("+-ckMG"))
                sign = value[0] if value[0] in "+-" else ""
                tests.append(lambda n, u=unit, a=amount, s=sign: (lambda have: have > a if s == "+" else have < a if s == "-"
                                                                  else have == a)(-(-self._size(n) // u)))
            elif key == "-maxdepth" and _NUMBER.match(value):
                depth = int(value)
            else:
                raise Need
        chunks: Chunks = []

        def visit(node: Node, label: str, level: int) -> None:
            if all(t(node) for t in tests):
                chunks.append((False, f"{label}\n"))
            if not node.is_dir or level >= depth:
                return
            if not self._may(node, 4) or not self._may(node, 1):
                chunks.append((True, f"find: {label}: Permission denied\n" if self.mac
                               else f"find: \u2018{label}\u2019: Permission denied\n"))
                return
            for child in self.listing(node):
                visit(child, f"{label.rstrip('/')}/{child.name}", level + 1)
        for p in starts or ["."]:
            node, why = self.lookup(p, cwd)
            if node is None:
                chunks.append((True, f"find: {p}: {why}\n" if self.mac else f"find: \u2018{p}\u2019: {why}\n"))
            else:
                visit(node, p, 0)
        return chunks

    def _file(self, args: list[str], stdin: str | None, cwd: str, tty: bool) -> Chunks:
        if not args or any(a.startswith("-") for a in args):
            raise Need
        rows = []
        for p in args:
            node, why = self.lookup(p, cwd)
            if node is None:
                kind = f"cannot open `{p}' ({why})"
            elif node.is_dir:
                kind = "directory"
            elif not self._may(node, 4):
                kind = "regular file, no read permission"
            elif node.size == 0:
                kind = "empty"
            elif node.content is None:
                raise Need
            else:
                coding = "ASCII text" if re.match(r"^[\t\n\r -~]*$", node.content) else "Unicode text, UTF-8 text"
                m = re.match(r"^#! ?(?:/usr/bin/env |/usr/bin/|/bin/)(bash|sh|python3)\n", node.content)
                shells = {"bash": "Bourne-Again shell script", "sh": "POSIX shell script", "python3": "Python script"}
                kind = f"{shells[m.group(1)]}, {coding} executable" if m else coding
            rows.append((f"{p}:", kind))
        wide = max(len(r[0]) for r in rows)
        return [(False, "".join(f"{a:<{wide}} {b}\n" for a, b in rows))]

    def _echo(self, args: list[str], stdin: str | None, cwd: str, tty: bool) -> Chunks:
        if args[:1] and re.match(r"^-[neE]+$", args[0]):
            raise Need
        return [(False, " ".join(args) + "\n")]

    def _fact(self, args: list[str], value: str) -> Chunks:
        if args:
            raise Need
        return [(False, f"{value}\n")]

    # ================================================================= Command Prompt
    def _windows_words(self, typed: str) -> list[list[str]]:
        """Pipeline stages of words. Quotes stay on the word so the command can tell."""
        if self.shell == "cmd":
            values = {"userprofile": self.home, "username": self.user, "computername": self.host}
            typed = re.sub(r"%([A-Za-z_]+)%", lambda m: values.get(m.group(1).lower(), m.group(0)), typed)
            refused = "&<>^%"
        else:
            typed = re.sub(r"\$(?:home|env:userprofile)\b", lambda m: self.home, typed, flags=re.IGNORECASE)
            refused = "&<>$(){};@`#"
        stages: list[list[str]] = [[]]
        word = ""
        quote = ""
        for ch in typed:
            if quote:
                word += ch
                if ch == quote:
                    quote = ""
                elif ch in "$`" and quote == '"' and self.shell == "powershell":
                    raise Need
            elif ch == '"' or (ch == "'" and self.shell == "powershell"):
                quote = ch
                word += ch
            elif ch in " \t|":
                if word:
                    stages[-1].append(word)
                word = ""
                if ch == "|":
                    stages.append([])
            elif ch in refused:
                raise Need
            else:
                word += ch
        if word:
            stages[-1].append(word)
        if quote or any(not s for s in stages):
            raise Need
        return stages

    def _run_cmd(self, typed: str, cwd: str) -> tuple[str, str] | None:
        typed = re.sub(r"^(cd|chdir|dir|type)(?=[\\./])", r"\1 ", typed, flags=re.IGNORECASE)
        stages = self._windows_words(typed)
        stdin: str | None = None
        for i, words in enumerate(stages):
            name = words[0].lower()
            args = words[1:]
            if name in ("cd", "chdir"):
                if len(stages) > 1:
                    return None
                return self._cmd_cd(args, cwd)
            command = CMD.get(name)
            if command is None:
                return None
            stdin = command(self, args, stdin, cwd)
        return self._show([(False, stdin or "")]), cwd

    def _cmd_cd(self, args: list[str], cwd: str) -> tuple[str, str] | None:
        jump = bool(args) and args[0].lower() == "/d"
        target = _unquote(" ".join(args[1:] if jump else args))
        if not target:
            return (cwd, cwd) if not jump else None
        full = self.absolute(target, cwd)
        if full[:2].upper() != cwd[:2].upper() and not jump:
            return "", cwd
        node = self.nodes.get(self._key(full))
        if node is None:
            return self._fail("The system cannot find the path specified."), cwd
        return ("", node.path) if node.is_dir else (self._fail("The directory name is invalid."), cwd)

    def _pick(self, path: str, cwd: str) -> tuple[Node | None, list[Node]]:
        """``(folder, files)`` for a path whose last part may hold ``*`` or ``?``."""
        head, slash, tail = path.replace("/", "\\").rpartition("\\")
        if re.search(r"[*?]", head):
            raise Need
        if not re.search(r"[*?]", tail):
            node = self.find(path, cwd)
            if node is None:
                return self.find(head + slash if slash else ".", cwd), []
            return (node, self.listing(node)) if node.is_dir else (self.parent(node), [node])
        folder = self.find(head + slash if slash else ".", cwd)
        if folder is None or not folder.is_dir:
            return None, []
        tail = "*" if tail == "*.*" and self.shell == "cmd" else tail
        return folder, [n for n in self.listing(folder) if glob_match(tail.lower(), n.name.lower())]

    def _dir(self, args: list[str], stdin: str | None, cwd: str) -> str:
        flags = [a.lower() for a in args if a.startswith("/")]
        paths = [_unquote(a) for a in args if not a.startswith("/")]
        if len(paths) > 1 or any(f not in ("/a", "/b", "/s", "/ah", "/a:h", "/a-d", "/ad", "/a:d", "/a:-d") for f in flags):
            raise Need
        kind = next((f.replace(":", "") for f in flags if f.startswith("/a")), "")
        path = paths[0] if paths else "."

        def wanted(n: Node) -> bool:
            return (n.hidden if kind == "/ah" else not n.hidden or bool(kind)) and \
                (n.is_dir if kind == "/ad" else not n.is_dir if kind == "/a-d" else True)
        folder, found = self._pick(path, cwd)
        single = not re.search(r"[*?]", path) and self.find(path, cwd) is folder
        if folder is None:
            return ("" if "/b" in flags else _VOLUME + "\n") + self._fail("The system cannot find the path specified.\n") \
                if self.find(path, cwd) is None else self._fail("File Not Found\n")
        pattern = "*" if single else path.replace("/", "\\").rpartition("\\")[2].lower()
        places = [n for n in self._walk(folder) if n.is_dir and (n is folder or wanted(n) or bool(kind))] if "/s" in flags else [folder]
        out: list[str] = []
        files = size = folders = 0
        for place in places:
            rows = [n for n in (found if place is folder else self.listing(place))
                    if wanted(n) and (place is folder or glob_match(pattern, n.name.lower()))]
            if "/b" in flags:
                out += [f"{n.path if '/s' in flags else n.name}\n" for n in rows]
                files += len(rows)
                continue
            if not rows and not (single and "/s" not in flags):
                continue
            dots = [(".", place), ("..", self.parent(place))] if single and kind in ("", "/a", "/ad") and len(place.path) > 3 else []
            body = "".join(f"{_us_date(n.modified, True)}    <DIR>          {name}\n" if n.is_dir
                           else f"{_us_date(n.modified, True)} {n.size:>17,} {name}\n"
                           for name, n in dots + [(n.name, n) for n in rows])
            here = [n for n in rows if not n.is_dir]
            total = sum(n.size for n in here)
            out.append(f"\n Directory of {place.path}\n\n{body}{len(here):>16,} File(s) {total:>14,} bytes\n")
            files += len(here)
            size += total
            folders += len(dots) + len(rows) - len(here)
        if "/b" in flags:
            return "".join(out) or self._fail("File Not Found\n")
        if not out:
            return self._fail(f"{_VOLUME}\n Directory of {folder.path}\n\nFile Not Found\n")
        if "/s" in flags:
            out.append(f"\n     Total Files Listed:\n{files:>16,} File(s) {size:>14,} bytes\n")
        return _VOLUME + "".join(out) + f"{folders:>16,} Dir(s)  {_FREE:>14,} bytes free\n"

    def _cmd_text(self, path: str, cwd: str) -> tuple[list[tuple[str, str]], str]:
        """``(label, text)`` of each file a path or wildcard names, or an error."""
        path = _unquote(path)
        node = self.find(path, cwd)
        if node is not None and node.is_dir:
            return [], self._fail("Access is denied.\n")
        folder, found = self._pick(path, cwd)
        found = [n for n in found if not n.is_dir and not n.hidden or n is node]
        if not found:
            return [], self._fail("The system cannot find the file specified.\n")
        prefix = path.replace("/", "\\").rpartition("\\")
        return [(prefix[0] + prefix[1] + n.name if n is not node else path, self.text_of(n)) for n in found], ""

    def _type(self, args: list[str], stdin: str | None, cwd: str) -> str:
        if not args or any(a.startswith("/") for a in args):
            raise Need
        out = []
        for a in args:
            files, problem = self._cmd_text(a, cwd)
            many = len(args) > 1 or len(files) > 1
            out.append(problem)
            out += [(f"\n{label}\n\n\n" if many else "") + text for label, text in files]
        return "".join(out)

    def _more(self, args: list[str], stdin: str | None, cwd: str) -> str:
        if not args and stdin is not None:
            return stdin
        if len(args) != 1:
            raise Need
        files, problem = self._cmd_text(args[0], cwd)
        if problem.startswith("The system"):
            return self._fail(f"Cannot access file {self.absolute(_unquote(args[0]), cwd)}\n")
        return problem or "".join(text for _, text in files)

    def _findstr(self, args: list[str], stdin: str | None, cwd: str) -> str:
        flags: set[str] = set()
        patterns: list[str] = []
        rest: list[str] = []
        whole = False
        for a in args:
            low = a.lower()
            if low.startswith("/c:"):
                patterns.append(_unquote(a[3:]))
                whole = True
            elif re.match(r"^/[invlrmsbe]+$", low):
                flags |= set(low[1:])
            elif a.startswith("/"):
                raise Need
            else:
                rest.append(a)
        if not whole:
            if not rest:
                raise Need
            patterns = [w for w in _unquote(rest.pop(0)).split(" ") if w]
        if not patterns or "s" in flags:
            raise Need
        kind = "fixed" if "l" in flags or (whole and "r" not in flags) else "findstr"
        source = "|".join(f"(?:{regex_source(p, kind)})" for p in patterns)
        rx = compile_regex(f"{'^' if 'b' in flags else ''}(?:{source}){'$' if 'e' in flags else ''}", "i" in flags)
        texts: list[tuple[str, str]] = []
        out: list[str] = []
        if not rest:
            if stdin is None:
                raise Need
            texts = [("", stdin)]
        for p in rest:
            files, problem = self._cmd_text(p, cwd)
            if problem:
                out.append(self._fail(f"FINDSTR: Cannot open {_unquote(p)}\n"))
            texts += files
        named = len(rest) > 1 or any(re.search(r"[*?]", p) for p in rest)
        self.empty = True
        for label, text in texts:
            hits = [(k, x) for k, x in enumerate(_lines(text), 1) if bool(rx.search(x)) != ("v" in flags)]
            self.empty = self.empty and not hits
            if "m" in flags:
                out += [f"{label}\n"] if hits else []
            else:
                out += [f"{label + ':' if named else ''}{f'{k}:' if 'n' in flags else ''}{x}\n" for k, x in hits]
        return "".join(out)

    def _cmd_find(self, args: list[str], stdin: str | None, cwd: str) -> str:
        flags = [a.lower() for a in args if a.startswith("/")]
        rest = [a for a in args if not a.startswith("/")]
        if any(f not in ("/i", "/c", "/n", "/v") for f in flags) or not rest:
            raise Need
        if not (len(rest[0]) > 1 and rest[0][0] == '"' and rest[0][-1] == '"'):
            return self._fail("FIND: Parameter format not correct\n")
        fold = "/i" in flags
        needle = _unquote(rest[0])
        needle = needle.lower() if fold else needle

        def search(text: str) -> list[str]:
            return [f"[{k}]{x}" if "/n" in flags else x for k, x in enumerate(_lines(text), 1)
                    if (needle != "" and needle in (x.lower() if fold else x)) != ("/v" in flags)]
        if len(rest) == 1:
            if stdin is None:
                raise Need
            hits = search(stdin)
            self.empty = not hits
            return f"{len(hits)}\n" if "/c" in flags else "".join(f"{x}\n" for x in hits)
        out = []
        self.empty = True
        for p in rest[1:]:
            files, problem = self._cmd_text(p, cwd)
            if problem:
                out.append(self._fail(f"File not found - {_unquote(p).upper()}\n"))
            for label, text in files:
                hits = search(text)
                self.empty = self.empty and not hits
                out.append(f"\n---------- {label.upper()}" + (f": {len(hits)}\n" if "/c" in flags
                                                               else "\n" + "".join(f"{x}\n" for x in hits)))
        return "".join(out)

    def _cmd_echo(self, args: list[str], stdin: str | None, cwd: str) -> str:
        if not args or args[0].lower() in ("on", "off"):
            raise Need
        return " ".join(args) + "\n"

    # ================================================================= PowerShell
    def _run_powershell(self, typed: str, cwd: str) -> tuple[str, str] | None:
        stages = self._windows_words(typed)
        value: tuple[str, list[Any]] | None = None
        for words in stages:
            name = POWERSHELL_ALIASES.get(words[0].lower(), words[0].lower())
            if name == "set-location":
                if len(stages) > 1:
                    return None
                return self._set_location(words[1:], cwd)
            command = POWERSHELL.get(name)
            if command is None:
                return None
            value = command(self, words[1:], value, cwd)
        kind, data = value or ("lines", [])
        return self._show([(False, self._render(kind, data, cwd))]).strip("\n"), cwd

    def _params(self, args: list[str], switches: Iterable[str], values: Iterable[str], places: Iterable[str]
                ) -> dict[str, Any]:
        """Bind PowerShell arguments: ``-Name value``, unique prefixes of a name, and values by position."""
        switches, values = list(switches), list(values)
        out: dict[str, Any] = {}
        loose: list[str] = []
        i = 0
        while i < len(args):
            a = args[i]
            i += 1
            if not re.match(r"^-[A-Za-z]+$", a):
                loose.append(a)
                continue
            key = a[1:].lower()
            names = [n for n in switches + values if n == key] or [n for n in switches + values if n.startswith(key)]
            if len(names) != 1:
                raise Need
            if names[0] in switches:
                out[names[0]] = True
            elif i < len(args):
                out[names[0]] = args[i]
                i += 1
            else:
                raise Need
        for name in places:
            if loose and name not in out:
                out[name] = loose.pop(0)
        if loose or any(isinstance(v, str) and "," in v and v[0] not in "\"'" for v in out.values()):
            raise Need
        return {k: _unquote(v) if isinstance(v, str) else v for k, v in out.items()}

    def _missing(self, cmdlet: str, path: str, cwd: str) -> tuple[str, list[Any]]:
        return "error", [self._fail(f"{cmdlet}: Cannot find path '{self.absolute(path, cwd)}' because it does not exist.")]

    def _set_location(self, args: list[str], cwd: str) -> tuple[str, str] | None:
        p = self._params(args, (), ("path", "literalpath"), ("path",))
        path = p.get("path", p.get("literalpath"))
        if path is None:
            return "", self.home
        if path in ("-", "+") or re.search(r"[*?]", path):
            return None
        node = self.find(path, cwd)
        if node is None or not node.is_dir:
            shown = path if node is not None else self.absolute(path, cwd)
            return self._fail(f"Set-Location: Cannot find path '{shown}' because it does not exist."), cwd
        return "", node.path

    def _get_location(self, args: list[str], value: Any, cwd: str) -> tuple[str, list[Any]]:
        if args or value is not None:
            raise Need
        return "place", [cwd]

    def _get_childitem(self, args: list[str], value: Any, cwd: str) -> tuple[str, list[Any]]:
        p = self._params(args, ("force", "file", "directory", "hidden", "recurse", "name"),
                         ("path", "literalpath", "filter", "include"), ("path", "filter"))
        if value is not None:
            raise Need
        path = p.get("path", p.get("literalpath", "."))
        folder, found = self._pick(path, cwd)
        live = re.search(r"[*?]", path) is not None
        node = None if live else self.find(path, cwd)
        if folder is None or (not live and node is None):
            return self._missing("Get-ChildItem", path, cwd)

        def seen(n: Node) -> bool:
            return n.hidden if p.get("hidden") else bool(p.get("force")) or not n.hidden or n is node
        rows: list[Node] = []

        def add(items: list[Node], pattern: str) -> None:
            rows.extend(n for n in items if seen(n) and glob_match(pattern, n.name.lower())
                        and not (p.get("file") and n.is_dir) and not (p.get("directory") and not n.is_dir))
        tail = path.replace("/", "\\").rpartition("\\")[2].lower() if live else "*"
        narrow = p.get("filter", p.get("include"))
        if "include" in p and not p.get("recurse"):
            raise Need
        if p.get("recurse"):
            if narrow and live:
                raise Need
            for place in self._walk(folder):
                if place.is_dir and (place is folder or p.get("force") or not place.hidden):
                    items = self.listing(place)
                    add([n for n in items if n.is_dir] + [n for n in items if not n.is_dir], (narrow or tail).lower())
        else:
            add([n for n in found if n.is_dir] + [n for n in found if not n.is_dir], (narrow or "*").lower())
        if p.get("name"):
            base = len(folder.path.rstrip("\\")) + 1
            return "lines", [n.path[base:] for n in rows]
        return "items", rows

    def _get_content(self, args: list[str], value: Any, cwd: str) -> tuple[str, list[Any]]:
        p = self._params(args, ("raw",), ("path", "literalpath", "tail", "last", "totalcount", "head", "first"), ("path",))
        nodes: list[Node] = []
        path = p.get("path", p.get("literalpath"))
        if value is not None and path is None and value[0] == "items":
            nodes = [n for n in value[1]]
        elif value is not None or path is None:
            raise Need
        elif re.search(r"[*?]", path):
            nodes = [n for n in self._pick(path, cwd)[1] if not n.is_dir and not n.hidden]
        else:
            node = self.find(path, cwd)
            if node is None:
                return self._missing("Get-Content", path, cwd)
            nodes = [node]
        first = p.get("totalcount", p.get("head", p.get("first")))
        last = p.get("tail", p.get("last"))
        if (first and last) or any(x is not None and not _NUMBER.match(x) for x in (first, last)):
            raise Need
        lines: list[str] = []
        for node in nodes:
            if node.is_dir:
                return "error", [self._fail(f"Get-Content: Unable to get content because it is a directory: '{node.path}'. "
                                 "Please use 'Get-ChildItem' instead.")]
            here = _lines(self.text_of(node))
            if first is not None:
                here = here[: int(first)]
            if last is not None:
                here = here[max(0, len(here) - int(last)):]
            lines += here
        return "lines", lines

    def _select_string(self, args: list[str], value: Any, cwd: str) -> tuple[str, list[Any]]:
        p = self._params(args, ("casesensitive", "simplematch", "notmatch", "list", "quiet"),
                         ("pattern", "path", "literalpath"), ("pattern", "path"))
        if p.get("quiet") or not p.get("pattern"):
            raise Need
        pattern = p["pattern"]
        rx = compile_regex(regex_source(pattern, "fixed" if p.get("simplematch") else "net"), not p.get("casesensitive"))
        path = p.get("path", p.get("literalpath"))
        nodes: list[Node] = []
        if value is not None and path is None and value[0] == "lines":
            hits = [("", k, x) for k, x in enumerate(value[1], 1) if bool(rx.search(x)) != bool(p.get("notmatch"))]
            self.empty = not hits
            return "matches", hits[:1] if p.get("list") else hits
        if value is not None and path is None and value[0] == "items":
            nodes = [n for n in value[1] if not n.is_dir]
        elif value is not None or path is None:
            raise Need
        elif re.search(r"[*?]", path):
            nodes = [n for n in self._pick(path, cwd)[1] if not n.is_dir and not n.hidden]
        else:
            node = self.find(path, cwd)
            if node is None:
                return self._missing("Select-String", path, cwd)
            nodes = [] if node.is_dir else [node]
        out: list[Any] = []
        base = cwd.rstrip("\\") + "\\"
        for node in nodes:
            if node.content is None:
                if len(nodes) == 1:
                    raise Need
                continue
            label = node.path[len(base):] if node.path.lower().startswith(base.lower()) else node.path
            hits = [(label, k, x) for k, x in enumerate(_lines(node.content), 1)
                    if bool(rx.search(x)) != bool(p.get("notmatch"))]
            out += hits[:1] if p.get("list") else hits
        self.empty = not out
        return "matches", out

    def _piped(self, value: Any) -> tuple[str, list[Any]]:
        if value is None or value[0] not in ("lines", "items", "matches"):
            raise Need
        return value

    def _measure_object(self, args: list[str], value: Any, cwd: str) -> tuple[str, list[Any]]:
        p = self._params(args, ("line",), (), ())
        kind, data = self._piped(value)
        if p.get("line"):
            if kind != "lines":
                raise Need
            return "text", [f"Lines Words Characters Property\n----- ----- ---------- --------\n{sum(x != '' for x in data):>5}"]
        return "text", ["\n".join(f"{k:<17} :{f' {len(data)}' if k == 'Count' else ''}" for k in (
            "Count", "Average", "Sum", "Maximum", "Minimum", "StandardDeviation", "Property"))] if data or kind else []

    def _select_object(self, args: list[str], value: Any, cwd: str) -> tuple[str, list[Any]]:
        p = self._params(args, (), ("first", "last", "skip"), ())
        kind, data = self._piped(value)
        if not p or any(not _NUMBER.match(v) for v in p.values()) or ("first" in p and "last" in p):
            raise Need
        skip = int(p.get("skip", "0"))
        if "last" in p:
            data = data[: max(0, len(data) - skip)]
            return kind, data[max(0, len(data) - int(p["last"])):]
        data = data[skip:]
        return kind, data[: int(p["first"])] if "first" in p else data

    def _sort_object(self, args: list[str], value: Any, cwd: str) -> tuple[str, list[Any]]:
        p = self._params(args, ("descending", "unique"), ("property",), ("property",))
        kind, data = self._piped(value)
        by = p.get("property", "").lower()
        if kind == "items" and by in ("", "name", "length", "lastwritetime") and not p.get("unique"):
            keys: dict[str, Callable[[Node], Any]] = {
                "length": lambda n: -1 if n.is_dir else n.size, "lastwritetime": lambda n: n.modified}
            key = keys.get(by, lambda n: _collate(n.name))
        elif kind == "lines" and not by:
            def key(x: str) -> tuple[str, str]:
                return _collate(x)[0], x.translate(_ASCII_LOWER)
        else:
            raise Need
        ordered = sorted(data, key=key)
        if p.get("descending"):
            ordered = [x for k in sorted({key(x) for x in ordered}, reverse=True) for x in ordered if key(x) == k]
        if p.get("unique"):
            ordered = [x for i, x in enumerate(ordered) if i == 0 or ordered[i - 1].translate(_ASCII_LOWER) != x.translate(_ASCII_LOWER)]
        return kind, ordered

    def _test_path(self, args: list[str], value: Any, cwd: str) -> tuple[str, list[Any]]:
        p = self._params(args, (), ("path", "literalpath"), ("path",))
        path = p.get("path", p.get("literalpath"))
        if value is not None or not path or re.search(r"[*?]", path):
            raise Need
        return "lines", ["True" if self.find(path, cwd) else "False"]

    def _write_output(self, args: list[str], value: Any, cwd: str) -> tuple[str, list[Any]]:
        if value is not None or not args or any(a.startswith("-") for a in args):
            raise Need
        return "lines", [_unquote(a) for a in args]

    def _render(self, kind: str, data: list[Any], cwd: str) -> str:
        if kind == "place":
            return f"Path\n----\n{data[0]}\n"
        if kind == "matches":
            return "".join(f"{label}:{k}:{x}\n" if label else f"{x}\n" for label, k, x in data)
        if kind != "items":
            return "".join(f"{x}\n" for x in data)
        out: list[str] = []
        place = None
        for n in data:
            folder = self.parent(n)
            if folder is not place:
                out.append(f"\n    Directory: {folder.path}\n\nMode                 LastWriteTime         Length Name\n"
                           "----                 -------------         ------ ----\n")
                place = folder
            mode = ("d" if n.is_dir else "-") + ("-" if n.is_dir else "a") + "-" + ("h" if n.hidden else "-") + "-"
            out.append(f"{mode:<7} {_us_date(n.modified, False):>26} {'' if n.is_dir else n.size:>14} {n.name}\n")
        return "".join(out)

    # -- Tab completion ------------------------------------------------------
    def complete(self, part: str, cwd: str, folders_only: bool = False) -> list[tuple[str, bool]]:
        """``(path as typed, is a folder)`` for every file whose path starts with ``part``."""
        text = part.replace("/", "\\") if self.windows else part
        head, slash, tail = text.rpartition(self.sep)
        if text == "~" and not self.windows:
            return [("~", True)]
        folder = self.find(head + slash if slash else ".", cwd)
        if folder is None or not folder.is_dir or not self._may(folder, 5):
            return []
        low = self._key(tail)
        return [(head + slash + n.name, n.is_dir) for n in self.listing(folder)
                if self._key(n.name).startswith(low) and (n.is_dir or not folders_only)
                and (not n.hidden or (tail.startswith(".") and n.name.startswith(".")))]


# --------------------------------------------------------------------------- helpers

_VOLUME = " Volume in drive C has no label.\n Volume Serial Number is 5C1F-9A07\n"
_FREE = 88214503424


def _lines(text: str) -> list[str]:
    if text == "":
        return []
    return (text[:-1] if text.endswith("\n") else text).split("\n")


def _quote(name: str) -> str:
    """How GNU tools show a name the shell would split or expand."""
    return f"'{name}'" if re.search(r"[ \"$&*;<>?|`(){}!\\#~\[\]]", name) else name


def _unquote(word: str) -> str:
    return re.sub(r"""^(["'])(.*)\1$""", r"\2", word) if word[:1] in "\"'" and word else word.replace('"', "")


def _us_date(modified: str, padded: bool) -> str:
    """``12/20/2026  09:02 AM`` for ``dir``, ``12/20/2026  9:02 AM`` for ``Get-ChildItem``."""
    hour = int(modified[11:13])
    half = "PM" if hour >= 12 else "AM"
    hour = hour % 12 or 12
    if padded:
        return f"{modified[5:7]}/{modified[8:10]}/{modified[:4]}  {hour:02}:{modified[14:]} {half}"
    day = f"{int(modified[5:7])}/{int(modified[8:10])}/{modified[:4]}"
    return f"{day:>10} {f'{hour}:{modified[14:]} {half}':>8}"


def glob_match(pattern: str, name: str) -> bool:
    """``*``, ``?`` and ``[abc]`` against a whole name, without regular expressions (so no slow patterns)."""
    p = n = 0
    star = -1
    mark = 0
    while n < len(name):
        if p < len(pattern) and pattern[p] == "*":
            star, mark = p, n
            p += 1
            continue
        if p < len(pattern):
            size, ok = _glob_one(pattern, p, name[n])
            if ok:
                p += size
                n += 1
                continue
        if star < 0:
            return False
        mark += 1
        p, n = star + 1, mark
    while p < len(pattern) and pattern[p] == "*":
        p += 1
    return p == len(pattern)


def _glob_one(pattern: str, at: int, ch: str) -> tuple[int, bool]:
    """How many pattern characters one name character uses, and whether it matches."""
    if pattern[at] == "?":
        return 1, True
    end = pattern.find("]", at + 2)
    if pattern[at] != "[" or end < 0:
        return 1, pattern[at] == ch
    body = pattern[at + 1:end]
    negate = body[0] in "!^"
    body = body[1:] if negate else body
    hit = False
    k = 0
    while k < len(body):
        if k + 2 < len(body) and body[k + 1] == "-":
            hit = hit or body[k] <= ch <= body[k + 2]
            k += 3
        else:
            hit = hit or body[k] == ch
            k += 1
    return end - at + 1, hit != negate


_CLASSES = MappingProxyType({"alnum": "A-Za-z0-9", "alpha": "A-Za-z", "digit": "0-9", "lower": "a-z", "upper": "A-Z",
                             "space": " \\t", "blank": " \\t", "xdigit": "0-9A-Fa-f", "punct": "!-\\/:-@\\[-`{-~"})
_LETTER_CLASSES = MappingProxyType({"w": "[A-Za-z0-9_]", "W": "[^A-Za-z0-9_]", "s": "[ \\t]", "S": "[^ \\t]"})
_BOUNDARY = "(?:(?<![A-Za-z0-9_])(?=[A-Za-z0-9_])|(?<=[A-Za-z0-9_])(?![A-Za-z0-9_]))"


def _escape(ch: str) -> str:
    return "\\" + ch if ch in "\\^$.*+?()[]{}|/" else ch


def regex_source(pattern: str, kind: str) -> str:
    """A pattern as typed, rewritten into syntax Python and JavaScript read the same way.

    ``kind`` is ``fixed``, ``basic`` (grep), ``extended`` (grep -E), ``findstr`` or ``net`` (PowerShell).
    Raises :class:`Need` for anything outside the common subset.
    """
    if kind == "fixed":
        return "".join(map(_escape, pattern))
    ere = kind in ("extended", "net")
    out = ""
    i, n = 0, len(pattern)
    fresh = True  # at the start of an expression, where * is literal and ^ is an anchor
    repeated = False
    while i < n:
        ch = pattern[i]
        i += 1
        was_repeated, repeated = repeated, False
        if ch == "\\":
            if i >= n:
                raise Need
            nxt = pattern[i]
            i += 1
            if kind == "findstr":
                if nxt in "\\.*[]^$\"":
                    out += _escape(nxt)
                elif nxt in "<>":
                    out += _BOUNDARY
                else:
                    out += "\\\\"
                    i -= 1
            elif nxt in _LETTER_CLASSES:
                out += _LETTER_CLASSES[nxt]
            elif nxt == "d" and kind == "net":
                out += "[0-9]"
            elif nxt == "D" and kind == "net":
                out += "[^0-9]"
            elif nxt == "b" or (nxt in "<>" and kind != "net"):
                out += _BOUNDARY
            elif not ere and nxt in "|()":
                out += {"|": "|", "(": "(", ")": ")"}[nxt]
                fresh = nxt != ")"
                continue
            elif not ere and nxt in "+?" and not fresh and not was_repeated:
                out += nxt
                repeated = True
            elif not ere and nxt == "{" and not fresh and not was_repeated:
                m = re.compile(r"([0-9]{1,3}(?:,[0-9]{0,3})?)\\\}").match(pattern, i)
                if not m:
                    raise Need
                out += "{" + m.group(1) + "}"
                i = m.end()
                repeated = True
            elif re.match(r"[A-Za-z0-9]", nxt):
                raise Need
            else:
                out += _escape(nxt)
            fresh = False
        elif ch == "[":
            body, i = _bracket(pattern, i)
            out += body
            fresh = False
        elif ch == ".":
            out += "[^\\n]"
            fresh = False
        elif ch == "^":
            out += "^" if fresh or ere else "\\^"
        elif ch == "$":
            end = i == n or ere or (kind == "basic" and pattern[i:i + 2] in ("\\)", "\\|"))
            out += "$" if end else "\\$"
            fresh = False
        elif ch == "*" and not (fresh and not ere):
            if fresh or was_repeated:
                raise Need
            out += "*"
            repeated = True
        elif ere and ch in "+?":
            if fresh or was_repeated and not (kind == "net" and ch == "?"):
                raise Need
            out += ch
            repeated = True
        elif ere and ch == "{":
            m = re.compile(r"([0-9]{1,3}(?:,[0-9]{0,3})?)\}").match(pattern, i)
            if not m or fresh or was_repeated:
                raise Need
            out += "{" + m.group(1) + "}"
            i = m.end()
            repeated = True
        elif ere and ch in "()|":
            if ch == "(" and pattern[i:i + 1] == "?":
                if pattern[i:i + 2] != "?:" or kind != "net":
                    raise Need
                out += "(?:"
                i += 2
            else:
                out += ch
            fresh = ch != ")"
        else:
            out += _escape(ch)
            fresh = False
    return out


def _bracket(pattern: str, i: int) -> tuple[str, int]:
    """A ``[...]`` set starting after its ``[``."""
    out = "["
    n = len(pattern)
    if pattern[i:i + 1] == "^":
        out += "^\\n"
        i += 1
    first = True
    while i < n and (pattern[i] != "]" or first):
        m = re.compile(r"\[:([a-z]+):\]").match(pattern, i)
        if m:
            if m.group(1) not in _CLASSES:
                raise Need
            out += _CLASSES[m.group(1)]
            i = m.end()
        elif pattern[i] == "-":
            inner = not first and i + 1 < n and pattern[i + 1] != "]"
            out += "-" if inner else "\\-"
            i += 1
        else:
            out += "\\" + pattern[i] if pattern[i] in "\\[]^" else pattern[i]
            i += 1
        first = False
    if i >= n:
        raise Need
    return out + "]", i + 1


def compile_regex(source: str, fold: bool) -> re.Pattern[str]:
    # A repeated group that itself repeats can take exponential time, so it is not simulated.
    if re.search(r"(?:[*+]|,\})[^()]*\)(?:[*+]|\{[0-9]+,\})", source.replace("\\)", "").replace("\\*", "").replace("\\+", "")):
        raise Need
    try:
        return re.compile(source, re.IGNORECASE | re.ASCII if fold else re.ASCII)
    except (re.error, OverflowError):
        raise Need from None


#: The commands each shell's filesystem answers.
POSIX: dict[str, Callable[..., Chunks]] = {
    "ls": LabFS._ls,
    "cat": LabFS._cat,
    "less": lambda fs, a, i, c, t: fs._cat(a, i, c, t, "less"),
    "more": lambda fs, a, i, c, t: fs._cat(a, i, c, t, "more"),
    "head": lambda fs, a, i, c, t: fs._head_tail("head", a, i, c),
    "tail": lambda fs, a, i, c, t: fs._head_tail("tail", a, i, c),
    "wc": LabFS._wc,
    "grep": LabFS._grep,
    "egrep": lambda fs, a, i, c, t: fs._grep(a, i, c, t, True),
    "sort": LabFS._sort,
    "uniq": LabFS._uniq,
    "cut": LabFS._cut,
    "awk": LabFS._awk,
    "find": LabFS._find,
    "file": LabFS._file,
    "echo": LabFS._echo,
    "pwd": lambda fs, a, i, c, t: fs._fact(a, c),
    "whoami": lambda fs, a, i, c, t: fs._fact(a, "root" if fs.root else fs.user),
    "hostname": lambda fs, a, i, c, t: fs._fact(a, fs.host),
}
#: The bash and zsh commands a lab with ``files`` can answer.
POSIX_COMMANDS = tuple(POSIX)
CMD: dict[str, Callable[..., str]] = {
    "dir": LabFS._dir, "type": LabFS._type, "more": LabFS._more, "findstr": LabFS._findstr, "find": LabFS._cmd_find,
    "echo": LabFS._cmd_echo,
}
POWERSHELL: dict[str, Callable[..., tuple[str, list[Any]]]] = {
    "get-location": LabFS._get_location, "get-childitem": LabFS._get_childitem, "get-content": LabFS._get_content,
    "select-string": LabFS._select_string, "measure-object": LabFS._measure_object, "select-object": LabFS._select_object,
    "sort-object": LabFS._sort_object, "test-path": LabFS._test_path, "write-output": LabFS._write_output,
}
POWERSHELL_ALIASES = MappingProxyType({
    "ls": "get-childitem", "dir": "get-childitem", "gci": "get-childitem", "cd": "set-location", "sl": "set-location",
    "chdir": "set-location", "pwd": "get-location", "gl": "get-location", "cat": "get-content", "gc": "get-content",
    "type": "get-content", "sls": "select-string", "measure": "measure-object", "select": "select-object",
    "sort": "sort-object", "echo": "write-output", "write": "write-output",
})

__all__ = ["FS_SHELLS", "FS_LIMITS", "FILE_KEYS", "POSIX_COMMANDS", "LabFS", "check_files"]
