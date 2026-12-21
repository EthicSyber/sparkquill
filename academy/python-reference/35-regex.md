---
title: Regular expressions
group: Standard library
summary: The re module, pattern syntax, groups and named groups, findall vs search vs match, substitutions, flags, and when not to use a regex.
---
## The functions

```python
import re

re.search(r"\d+", "order 66 shipped")      # first match anywhere → Match or None
re.match(r"\d+", "66 shipped")             # only at the start
re.fullmatch(r"\d{5}", "90210")            # the whole string
re.findall(r"\d+", "1 fish 22 fish")       # ['1', '22']
re.finditer(r"\d+", text)                  # Match objects, lazily
re.sub(r"\s+", " ", "too   many  spaces")  # 'too many spaces'
re.split(r"[,;]\s*", "a, b;c")             # ['a', 'b', 'c']
```

Always write patterns as **raw strings** (`r"..."`) so backslashes reach the regex engine untouched.

## Syntax cheat sheet

| Pattern | Matches |
|---|---|
| `.` | any character except newline |
| `\d` `\w` `\s` | digit, word char (letter/digit/_), whitespace |
| `\D` `\W` `\S` | the opposites |
| `[abc]` `[a-z]` `[^0-9]` | one of, a range, not one of |
| `^` `$` | start, end (of line with `re.M`) |
| `\b` | word boundary |
| `*` `+` `?` | 0+, 1+, 0 or 1 |
| `{3}` `{2,4}` `{2,}` | exact, range, at least |
| `*?` `+?` | lazy: as few as possible |
| `a\|b` | either |
| `( )` | capture group |
| `(?P<name> )` | named group |
| `(?: )` | group without capturing |
| `(?= )` `(?! )` | lookahead, negative lookahead |
| `\.` `\(` | a literal dot, bracket |

## Groups

```python
line = "2026-12-21 14:05:09 ERROR [auth] login failed for ada"
m = re.search(r"(?P<date>\S+) (?P<time>\S+) (?P<level>[A-Z]+) \[(?P<module>\w+)\]", line)
if m:
    m["level"], m.group("module"), m.groupdict()

re.sub(r"(\w+)@(\w+)\.com", r"\2 → \1", "ada@example.com")   # 'example → ada'
re.sub(r"\d", lambda m: str(int(m[0]) * 2), "a1b2")           # 'a2b4'
```

## Compile and flags

```python
LOG = re.compile(r"""
    (?P<ip>\d{1,3}(?:\.\d{1,3}){3})   # IPv4
    \s.*?\s
    "(?P<method>GET|POST)\s(?P<path>\S+)
""", re.VERBOSE)
```

| Flag | Effect |
|---|---|
| `re.I` | ignore case |
| `re.M` | `^` and `$` match at each line |
| `re.S` | `.` matches newlines too |
| `re.X` / `re.VERBOSE` | allow whitespace and comments in the pattern |

> [!TIP]
> Don't reach for a regex when a string method will do: `s.startswith("http")`, `"@" in s`, `s.split(",")`. To validate emails, IP addresses and URLs, prefer `ipaddress`, `urllib.parse` or a library; perfect regexes for those are enormous.

> [!PITFALL]
> Nested quantifiers like `(a+)+$` can take exponential time on some inputs ("catastrophic backtracking"). Keep patterns specific, and never run user-supplied patterns on a server without a timeout.

## Try it

```python
import re

log = """10.0.0.5 - - [21/Dec/2026:10:01:02] "GET /login HTTP/1.1" 200
10.0.0.9 - - [21/Dec/2026:10:01:07] "POST /login HTTP/1.1" 401
10.0.0.9 - - [21/Dec/2026:10:01:09] "POST /login HTTP/1.1" 401"""

pattern = re.compile(r'^(?P<ip>\S+) .*?"(?P<method>[A-Z]+) (?P<path>\S+)[^"]*" (?P<status>\d{3})$', re.M)
for m in pattern.finditer(log):
    print(m["ip"], m["method"], m["path"], m["status"])
failed = [m["ip"] for m in pattern.finditer(log) if m["status"] == "401"]
print("failed logins:", sorted(set(failed)))
```
