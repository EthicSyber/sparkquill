"""Build-time syntax highlighting for Academy code blocks.

A small hand-written lexer, so the site needs no highlighting library and no
JavaScript to colour code. It knows C#, JavaScript/TypeScript, Python, Rust,
Java, C, C++, assembly, shell, SQL, KQL, JSON, CSS and HTML well enough for teaching code: comments, strings,
numbers, keywords, built-in types and capitalised names. Anything else is
escaped and left plain.

Every character of the input appears in the output exactly once, HTML-escaped,
so ``html.unescape(strip_tags(highlight(code, lang))) == code`` (tested). The
output only ever contains ``<span class="tok-…">`` wrappers.
"""
from __future__ import annotations

import html
import re

__all__ = ["LANG_LABELS", "highlight", "language_label"]

LANG_LABELS = {
    "csharp": "C#", "cs": "C#", "c#": "C#",
    "js": "JavaScript", "javascript": "JavaScript", "mjs": "JavaScript",
    "ts": "TypeScript", "typescript": "TypeScript",
    "py": "Python", "python": "Python",
    "rust": "Rust", "rs": "Rust",
    "java": "Java", "jshell": "Java",
    "c": "C", "h": "C", "cpp": "C++", "c++": "C++", "hpp": "C++",
    "asm": "Assembly", "flint": "Flint",
    "bash": "Shell", "sh": "Shell", "shell": "Shell", "zsh": "Shell", "console": "Shell",
    "powershell": "PowerShell", "ps1": "PowerShell",
    "json": "JSON", "css": "CSS", "html": "HTML", "xml": "XML",
    "http": "HTTP", "sql": "SQL", "yaml": "YAML", "markdown": "Markdown", "md": "Markdown",
    "kql": "KQL", "kusto": "KQL",
    "toml": "TOML", "make": "Makefile", "makefile": "Makefile", "cmake": "CMake",
    "razor": "Razor", "ini": "INI", "editorconfig": "INI",
    "dockerfile": "Dockerfile", "docker": "Dockerfile", "caddyfile": "Caddyfile",
    "text": "text", "": "text",
}

_CS_KEYWORDS = set("""abstract as async await base break case catch checked class const continue default delegate do
else enum event explicit extension extern false finally fixed for foreach get goto if implicit in init interface
internal is lock namespace new not null and or operator out override params private protected public readonly record
ref required return sealed set sizeof stackalloc static struct switch this throw true try typeof union unchecked
unsafe using var virtual void volatile when where while with yield value global file scoped""".split())
_CS_TYPES = set("bool byte char decimal double dynamic float int long nint nuint object sbyte short string uint ulong ushort".split())

_JS_KEYWORDS = set("""async await break case catch class const continue debugger default delete do else export extends
false finally for from function get if import in instanceof let new null of return set static super switch this
throw true try typeof undefined var void while with yield as interface type enum implements readonly private public
protected keyof satisfies""".split())
_JS_TYPES = set("""Array Boolean Date Error JSON Map Math Number Object Promise RegExp Set String Symbol BigInt WeakMap
WeakSet console document window globalThis Intl string number boolean unknown any never""".split())

_PY_KEYWORDS = set("""False None True and as assert async await break class continue def del elif else except finally
for from global if import in is lambda nonlocal not or pass raise return try while with yield match case self""".split())
_PY_TYPES = set("int float str bool bytes list dict set tuple object type len print range open isinstance".split())

_RS_KEYWORDS = set("""as async await break const continue crate dyn else enum extern false fn for if impl in let loop match
mod move mut pub ref return self Self static struct super trait true type unsafe use where while""".split())
_RS_TYPES = set("i8 i16 i32 i64 i128 isize u8 u16 u32 u64 u128 usize f32 f64 bool char str String Vec Option Result Some None Ok Err".split())

_JAVA_KEYWORDS = set("""abstract assert break case catch class continue default do else enum exports extends false final finally
for if implements import instanceof interface module native new null package permits private protected public
record requires return sealed static super switch synchronized this throw throws transient true try var void volatile
when while yield""".split())
_JAVA_TYPES = set("boolean byte char double float int long short".split())

_C_KEYWORDS = set("""auto break case const continue default do else enum extern for goto if inline register restrict return
sizeof static struct switch typedef union volatile while _Alignas _Alignof _Atomic _Bool _Generic _Noreturn
_Static_assert _Thread_local alignas alignof bool constexpr false nullptr static_assert thread_local true typeof""".split())
_C_TYPES = set("""char short int long float double signed unsigned void size_t ssize_t ptrdiff_t intptr_t uintptr_t int8_t int16_t
int32_t int64_t uint8_t uint16_t uint32_t uint64_t FILE NULL errno""".split())

_CPP_KEYWORDS = (_C_KEYWORDS - {"restrict", "typeof"}) | set("""and catch class co_await co_return co_yield concept consteval
constinit const_cast decltype delete dynamic_cast explicit export final friend mutable namespace new noexcept not operator or
override private protected public reinterpret_cast requires static_cast template this throw try typeid typename using
virtual""".split())
_CPP_TYPES = _C_TYPES | set("""char8_t char16_t char32_t wchar_t byte string string_view vector array map set span optional
expected unique_ptr shared_ptr pair tuple function""".split())

_SH_KEYWORDS = set("""if then else elif fi for while until do done case esac in function return export local readonly
sudo cd echo cat grep sed awk ls cp mv rm mkdir chmod chown curl git dotnet npm node npx brew code python3 pip""".split())

_PS_KEYWORDS = set("""function param if else elseif foreach for while do switch return try catch finally throw begin
process end""".split())

_SQL_KEYWORDS = set("""ADD ALL ALTER ALWAYS AND ANY AS ASC BEGIN BETWEEN BY CASCADE CASE CAST CHECK COALESCE COLLATE COLUMN
COMMIT CONFLICT CONSTRAINT CREATE CROSS CURRENT_DATE CURRENT_TIMESTAMP DATABASE DEFAULT DEFERRABLE DELETE DESC DISTINCT DO
DROP ELSE END ESCAPE EXCEPT EXISTS EXPLAIN FALSE FETCH FILTER FIRST FOLLOWING FOR FOREIGN FROM FULL FUNCTION GENERATED
GRANT GROUP GROUPING HAVING IDENTITY IF ILIKE IN INDEX INNER INSERT INTERSECT INTERVAL INTO IS JOIN KEY LAST LATERAL
LEFT LIKE LIMIT MATERIALIZED MERGE NATURAL NO NOT NOTHING NULL NULLS OFFSET ON ONLY OR ORDER OUTER OVER PARTITION
PRECEDING PRIMARY RANGE RECURSIVE REFERENCES RELEASE RENAME REPLACE RESTRICT RETURNING REVOKE RIGHT ROLLBACK ROW ROWS
SAVEPOINT SELECT SET SOME STRICT TABLE TEMP TEMPORARY THEN TO TRANSACTION TRIGGER TRUE TRUNCATE UNBOUNDED UNION UNIQUE
UPDATE USING VACUUM VALUES VIEW WHEN WHERE WINDOW WITH WITHOUT ANALYZE PRAGMA""".split())
_SQL_TYPES = set("""INT INTEGER BIGINT SMALLINT SERIAL BIGSERIAL REAL FLOAT DOUBLE NUMERIC DECIMAL TEXT VARCHAR CHAR BOOLEAN
BOOL DATE TIME TIMESTAMP TIMESTAMPTZ UUID JSON JSONB BLOB BYTEA""".split())

_KQL_KEYWORDS = set("""let where project extend summarize by order sort asc desc take limit top join kind on union
count distinct render as and or not in has has_any has_all contains startswith endswith matches regex between
parse with mv-expand make-series range datatable print evaluate invoke materialize lookup getschema search
inner leftouter rightouter fullouter leftanti rightanti leftsemi rightsemi innerunique true false""".split())
_KQL_TYPES = set("""ago now bin datetime timespan tostring toint tolong todouble tolower toupper strcat split
dcount countif sumif avg min max sum percentile make_set make_list arg_max arg_min iff case isempty isnotempty
isnull isnotnull extract parse_json format_datetime startofday dayofweek""".split())

# The small language that the "Build your own compiler" track compiles.
_FLINT_KEYWORDS = set("let if else while fn return true false and or not".split())

_C_LIKE = {
    "csharp": (_CS_KEYWORDS, _CS_TYPES, "//", True),
    "js": (_JS_KEYWORDS, _JS_TYPES, "//", True),
    "rust": (_RS_KEYWORDS, _RS_TYPES, "//", True),
    "java": (_JAVA_KEYWORDS, _JAVA_TYPES, "//", True),
    "c": (_C_KEYWORDS, _C_TYPES, "//", True),
    "cpp": (_CPP_KEYWORDS, _CPP_TYPES, "//", True),
    "python": (_PY_KEYWORDS, _PY_TYPES, "#", False),
    "shell": (_SH_KEYWORDS, set(), "#", False),
    "powershell": (_PS_KEYWORDS, set(), "#", False),
    "json": (set(["true", "false", "null"]), set(), None, False),
    "sql": (_SQL_KEYWORDS, _SQL_TYPES, "--", True),
    "kql": (_KQL_KEYWORDS, _KQL_TYPES, "//", False),
    "flint": (_FLINT_KEYWORDS, {"int", "bool", "text"}, "//", False),
}

_FAMILY = {
    "csharp": "csharp", "cs": "csharp", "c#": "csharp",
    "js": "js", "javascript": "js", "mjs": "js", "ts": "js", "typescript": "js",
    "py": "python", "python": "python",
    "rust": "rust", "rs": "rust",
    "java": "java", "jshell": "java",
    "c": "c", "h": "c", "cpp": "cpp", "c++": "cpp", "hpp": "cpp", "asm": "asm", "flint": "flint",
    "bash": "shell", "sh": "shell", "shell": "shell", "zsh": "shell", "console": "shell",
    "powershell": "powershell", "ps1": "powershell",
    "json": "json", "css": "css", "html": "html", "xml": "html", "razor": "html",
    "sql": "sql", "kql": "kql", "kusto": "kql",
}

_NUMBER = re.compile(r"0[xX][0-9A-Fa-f_]+|0[bB][01_]+|[0-9][0-9_]*(?:\.[0-9][0-9_]*)?(?:[eE][+-]?[0-9]+)?[A-Za-z]*")
#: C++ separates digits with ', as in 1'000'000.
_CPP_NUMBER = re.compile(r"(?:0[xX][0-9A-Fa-f']+|0[bB][01']+|[0-9](?:'?[0-9])*(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)[A-Za-z]*")
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def language_label(lang: str) -> str:
    """The label shown above a code block, e.g. ``csharp`` -> ``C#``."""
    return LANG_LABELS.get(lang.lower(), lang)


def _span(cls: str, text: str) -> str:
    return f'<span class="tok-{cls}">{html.escape(text, quote=False)}</span>'


def _string_end(code: str, i: int, quote: str, *, verbatim: bool = False, multiline: bool = False) -> int:
    """Index just past the string that opens at ``code[i] == quote``."""
    j = i + 1
    while j < len(code):
        c = code[j]
        if verbatim and c == quote and code[j + 1:j + 2] == quote:
            j += 2
            continue
        if not verbatim and c == "\\":
            j += 2
            continue
        if c == quote:
            return j + 1
        if c == "\n" and not multiline:
            return j
        j += 1
    return len(code)


def _c_like(code: str, family: str) -> str:
    keywords, types, line_comment, block_comments = _C_LIKE[family]
    out: list[str] = []
    i, n = 0, len(code)
    plain_from = 0

    def flush(upto: int) -> None:
        if upto > plain_from:
            out.append(html.escape(code[plain_from:upto], quote=False))

    while i < n:
        c = code[i]
        token: tuple[str, int] | None = None
        if line_comment and code.startswith(line_comment, i) and (family != "shell" or i == 0 or code[i - 1] in " \t\n;"):
            end = code.find("\n", i)
            token = ("comment", n if end < 0 else end)
        elif family in ("c", "cpp") and c == "#" and code[:i].rsplit("\n", 1)[-1].strip() == "":
            m = re.compile(r"#\s*[a-z]+").match(code, i)  # a preprocessor directive such as #include
            token = ("keyword", m.end()) if m else None
        elif block_comments and code.startswith("/*", i):
            end = code.find("*/", i + 2)
            token = ("comment", n if end < 0 else end + 2)
        elif family == "powershell" and code.startswith("<#", i):
            end = code.find("#>", i + 2)
            token = ("comment", n if end < 0 else end + 2)
        elif family == "python" and code.startswith(('"""', "'''"), i):
            q = code[i:i + 3]
            end = code.find(q, i + 3)
            token = ("string", n if end < 0 else end + 3)
        elif family == "cpp" and code.startswith('R"', i) and (m := re.compile(r'R"([^()\\\s"]{0,16})\(').match(code, i)):
            end = code.find(f'){m.group(1)}"', m.end())  # a raw string such as R"(C:\new)"
            token = ("string", n if end < 0 else end + len(m.group(1)) + 2)
        elif c in "\"'`" or (family == "csharp" and c in "$@" and code[i + 1:i + 3].lstrip("$@")[:1] == '"'):
            j = i
            verbatim = False
            while family == "csharp" and j < n and code[j] in "$@":
                verbatim = verbatim or code[j] == "@"
                j += 1
            if family in ("csharp", "java") and code.startswith('"""', j):
                end = code.find('"""', j + 3)
                token = ("string", n if end < 0 else end + 3)
            elif family == "rust" and c == "'" and not re.match(r"'(?:\\.|[^\\'])'", code[i:i + 4]):
                token = None  # a lifetime such as 'a
            else:
                q = code[j]
                token = ("string", _string_end(code, j, q, verbatim=verbatim, multiline=(q == "`" or verbatim)))
        elif c.isdigit() and (i == 0 or not (code[i - 1].isalnum() or code[i - 1] == "_")):
            m = (_CPP_NUMBER if family == "cpp" else _NUMBER).match(code, i)
            token = ("number", m.end()) if m else None
        elif c.isalpha() or c == "_":
            m = _WORD.match(code, i)
            if m:
                word = m.group(0)
                if family == "sql":
                    word = word.upper()  # SQL keywords are case-insensitive
                if word in keywords:
                    token = ("keyword", m.end())
                elif word in types:
                    token = ("type", m.end())
                elif word[0].isupper() and family not in ("shell", "json", "sql", "kql"):
                    token = ("name", m.end())
                else:
                    i = m.end()
                    continue
        if token is None:
            i += 1
            continue
        cls, end = token
        flush(i)
        out.append(_span(cls, code[i:end]))
        i = plain_from = end
    flush(n)
    return "".join(out)


# ARM64 and x86-64 (Intel syntax) as the assembly track writes them: `//` comments, one instruction per line.
_ASM = re.compile(r"""
    (?P<comment>//[^\n]*|/\*.*?(?:\*/|\Z))
  | (?P<string>"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])')
  | (?P<name>^[ \t]*[A-Za-z_.$][\w.$]*(?=:))
  | (?P<keyword>^[ \t]*[#.]?[A-Za-z][\w.]*)
  | (?P<type>\b(?:[xwvqdshb](?:[12]?\d|3[01])(?:\.\d*[bhsd])?|[xw]zr|sp|wsp|lr|fp
        |[re]?(?:[abcd]x|[sd]i|[bs]p|ip)|[abcd][lh]|(?:[sd]i|[bs]p)l|r(?:[89]|1[0-5])[dwb]?|[xy]mm(?:1[0-5]|\d))\b)
  | (?P<number>\#?-?\b(?:0[xX][0-9A-Fa-f]+|\d+(?:\.\d+)?)\b)
  | (?P<word>[A-Za-z_.$][\w.$]*)
""", re.X | re.M | re.S)


def _asm(code: str) -> str:
    out: list[str] = []
    at = 0
    for m in _ASM.finditer(code):
        out.append(html.escape(code[at:m.start()], quote=False))
        text = m.group(0)
        word = text.lstrip(" \t") if m.lastgroup in ("name", "keyword") else text
        out.append(text[:len(text) - len(word)])
        out.append(html.escape(word, quote=False) if m.lastgroup == "word" else _span(m.lastgroup or "", word))
        at = m.end()
    out.append(html.escape(code[at:], quote=False))
    return "".join(out)


def _css(code: str) -> str:
    out: list[str] = []
    i, n = 0, len(code)
    depth = 0
    in_value = False
    while i < n:
        c = code[i]
        if code.startswith("/*", i):
            end = code.find("*/", i + 2)
            end = n if end < 0 else end + 2
            out.append(_span("comment", code[i:end]))
            i = end
        elif c in "\"'":
            end = _string_end(code, i, c)
            out.append(_span("string", code[i:end]))
            i = end
        elif c == "{":
            depth += 1
            in_value = False
            out.append(c)
            i += 1
        elif c == "}":
            depth = max(0, depth - 1)
            in_value = False
            out.append(c)
            i += 1
        elif c == ":" and depth and not in_value:
            in_value = True
            out.append(c)
            i += 1
        elif c == ";":
            in_value = False
            out.append(c)
            i += 1
        elif c.isspace() or c in ",()>+~":
            out.append(html.escape(c, quote=False))
            i += 1
        else:
            m = re.compile(r"[^\s{}:;,()\"'/]+|/").match(code, i)
            end = m.end() if m else i + 1
            word = code[i:end]
            ahead = re.search(r"[{};]", code[end:])
            if not depth or (not in_value and ahead is not None and ahead.group(0) == "{"):
                cls = "keyword"  # selector (also nested rules and @media)
            elif not in_value:
                cls = "type"  # property
            elif word[0].isdigit() or word[0] in "#.-":
                cls = "number"
            else:
                cls = "string"
            out.append(_span(cls, word))
            i = end
    return "".join(out)


_TAG = re.compile(r"<(/?)([A-Za-z][A-Za-z0-9-]*)((?:\s+[^\s=>/]+(?:\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+))?)*)\s*(/?)>", re.S)
_ATTR = re.compile(r"(\s+)([^\s=>/]+)(?:(\s*=\s*)(\"[^\"]*\"|'[^']*'|[^\s>]+))?")


def _html(code: str) -> str:
    out: list[str] = []
    i, n = 0, len(code)
    while i < n:
        if code.startswith("<!--", i):
            end = code.find("-->", i + 4)
            end = n if end < 0 else end + 3
            out.append(_span("comment", code[i:end]))
            i = end
            continue
        if code.startswith("<!", i):
            end = code.find(">", i)
            end = n if end < 0 else end + 1
            out.append(_span("keyword", code[i:end]))
            i = end
            continue
        m = _TAG.match(code, i) if code[i] == "<" else None
        if not m:
            j = code.find("<", i + 1)
            j = n if j < 0 else j
            out.append(html.escape(code[i:j], quote=False))
            i = j
            continue
        out.append(_span("keyword", "<" + m.group(1) + m.group(2)))
        attrs, pos = m.group(3), 0
        for a in _ATTR.finditer(attrs):
            # Text the attribute pattern can't place (Razor's href="@Assets["app.css"]") is kept as plain text.
            out.append(html.escape(attrs[pos:a.start()], quote=False))
            pos = a.end()
            out.append(html.escape(a.group(1), quote=False))
            out.append(_span("type", a.group(2)))
            if a.group(3) is not None:
                out.append(html.escape(a.group(3), quote=False))
                out.append(_span("string", a.group(4)))
        out.append(html.escape(attrs[pos:], quote=False))
        tail = code[m.start(3) + len(m.group(3)):m.end()]
        out.append(_span("keyword", tail) if tail.strip() else html.escape(tail, quote=False))
        i = m.end()
        name = m.group(2).lower()
        if not m.group(1) and name in ("script", "style"):
            close = re.compile(rf"</{name}\s*>", re.I).search(code, i)
            end = close.start() if close else n
            inner = code[i:end]
            out.append(_c_like(inner, "js") if name == "script" else _css(inner))
            i = end
    return "".join(out)


def highlight(code: str, lang: str) -> str:
    """Return ``code`` as escaped HTML with ``tok-*`` spans for ``lang`` (unknown languages stay plain)."""
    family = _FAMILY.get((lang or "").lower())
    if family is None:
        return html.escape(code, quote=False)
    if family == "css":
        return _css(code)
    if family == "html":
        return _html(code)
    if family == "asm":
        return _asm(code)
    return _c_like(code, family)
