---
title: "F3.4: Understanding SQL"
group: "Level 3: Engine (coaldb)"
summary: Turn SQL into a tree with a tokenizer and a Pratt parser - with precise error messages, limits against nonsense, and SQLite as the judge.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

A program that reads SQL and understands it:

```text
$ coaldb parse "select name from people where age > 30 or not city = 'Oslo'"
Select(items=(Item(expr=Column(table=None, name='name'), name='name'),),
       sources=(Source(table='people', name='people', on=None, left=False),),
       where=Binary(op='or',
                    left=Binary(op='>',
                                left=Column(table=None, name='age'),
                                right=Literal(value=30)),
                    right=Unary(op='not',
                                arg=Binary(op='=',
                                           left=Column(table=None, name='city'),
                                           right=Literal(value='Oslo')))),
       ...
```

And one that tells you where it stopped understanding:

```text
$ coaldb parse "select name fro people"
coaldb: the statement should end here
  select name fro people
                  ^
```

Why is the mistake at `people`, and not at `fro`? Because `name fro` is good SQL: it calls the column `fro`. The parser is right, and it points at the first word that can't be there.

This lesson doesn't touch the disk at all. A language is a subject of its own, and the way to read one is the same for SQL, for Python and for a search box with `and` and `or`.

## What you'll learn

- Cutting text into tokens with one regular expression
- A tree of small, frozen classes, and `match` to take it apart
- The **Pratt parser**: all operators in one loop
- Error messages that point at the mistake
- Never crashing, whatever somebody types
- Letting another program check your understanding

## Break it: left to right

Reading a calculation looks easy: take a number, an operator, and then the rest.

```python
def calculate(words: list[str]) -> int:
    number = int(words[0])
    if len(words) == 1:
        return number
    rest = calculate(words[2:])
    return {"+": number + rest, "-": number - rest, "*": number * rest}[words[1]]
```

```text
2 + 3 * 4 = 14
10 - 4 - 3 = 9
2 * 3 + 4 = 14
```

The second and the third are wrong. `10 - 4 - 3` was read as `10 - (4 - 3)`. And `2 * 3 + 4` became `2 * (3 + 4)`. Then there are texts with spaces in them, parentheses, `not`, and `between 1 and 5`, where the `and` isn't an `and`. With `split` and a few `if`s, you'll never get out of this.

The way out is always the same, in two steps: **text → tokens → tree**.

## Step 1: tokens

```python
PATTERN = re.compile(
    r"""
    (?P<space>  \s+ | --[^\n]* )
  | (?P<blob>   [xX]'(?:[0-9a-fA-F]{2})*' )
  | (?P<number> (?: [0-9]+ (?: \.[0-9]* )? | \.[0-9]+ ) (?: [eE][+-]?[0-9]+ )? (?![\w.]) )
  | (?P<text>   '(?:[^']|'')*' )
  | (?P<name>   "(?:[^"]|"")+" )
  | (?P<word>   [^\W\d]\w* )
  | (?P<symbol> <= | >= | <> | != | \|\| | [-+*/%=<>(),.;?] )
    """,
    re.VERBOSE,
)
```

One regular expression with a named group for each kind of token. `re.VERBOSE` lets you write it as a table. The order matters: `<=` has to come before `<`, or it would be read as two symbols.

```python
def tokenize(sql: str) -> list[Token]:
    tokens = []
    at = 0
    while at < len(sql):
        match = PATTERN.match(sql, at)
        if match is None:
            raise SqlError("this text has no end" if sql[at] in "'\"" else f"unexpected {sql[at]!r}", sql, at)
        raw = match[0]
        match match.lastgroup:
            case "blob":
                tokens.append(Token(Kind.VALUE, raw, at, bytes.fromhex(raw[2:-1])))
            case "number":
                number = int(raw) if raw.isdigit() else float(raw)
                if isinstance(number, int) and number > LARGEST:
                    raise SqlError("this number doesn't fit into 64 bits", sql, at)
                tokens.append(Token(Kind.VALUE, raw, at, number))
            case "text":
                tokens.append(Token(Kind.VALUE, raw, at, raw[1:-1].replace("''", "'")))
            case "name":
                tokens.append(Token(Kind.WORD, raw[1:-1].replace('""', '"'), at, quoted=True))
            case "word":
                tokens.append(Token(Kind.WORD, raw.lower(), at))
            case "symbol":
                tokens.append(Token(Kind.SYMBOL, "!=" if raw == "<>" else raw, at))
        at = match.end()
    tokens.append(Token(Kind.END, "the end", len(sql)))
    return tokens
```

`match.lastgroup` says which kind it was. Each token remembers `at`, its place in the text. That's all it takes for good error messages later.

Look at `(?![\w.])` behind the number. Without it, `12abc` would be the number 12, and then a name `abc`. Then `select 12abc` would mean "12, and call it abc". Some databases really read it like this. An error is better.

## Step 2: a tree

```python
@dataclass(frozen=True)
class Unary:
    op: str  # -  not  is null
    arg: "Expr"


@dataclass(frozen=True)
class Binary:
    op: str  # or  and  =  !=  <  <=  >  >=  is  like  +  -  *  /  %  ||
    left: "Expr"
    right: "Expr"
```

An expression is one of eight small classes, and each can hold others. `2 + 3 * 4` becomes `Binary("+", 2, Binary("*", 3, 4))`. The parentheses are gone, since the shape of the tree says it all.

The classes are frozen, so no step of the program can change what another one relies on. And they can be compared with `==`, which makes tests easy.

`between` has no class. `a between 1 and 5` becomes `a >= 1 and a <= 5`. Each special case that you remove here is one that the next three lessons don't have to know.

## Step 3: statements

SQL was made to be read from left to right. The first word says what's coming, and each part has a fixed place. So each kind of statement gets a method that reads one thing after the other:

```python
def update(self) -> Update:
    table = self.name("a table")
    self.expect("set")
    changes = []
    while True:
        column = self.name("a column")
        self.expect("=")
        changes.append((column, self.expression()))
        if not self.accept(","):
            return Update(table, tuple(changes), self.optional("where"))
```

You can read the grammar in the code. This style is called **recursive descent**, and the parsers of GCC and Go are written like this.

`accept` steps over a word if it's there, and says whether it was. `expect` demands it. With these two, a method like `select` is almost a description of the statement.

## Step 4: operators, in one loop

Expressions are harder, because of precedence. The Pratt parser needs a table and one idea.

```python
POWER = {
    "or": 1, "and": 2,
    "=": 4, "!=": 4, "is": 4, "in": 4, "like": 4, "between": 4, "not": 4,
    "<": 5, "<=": 5, ">": 5, ">=": 5,
    "+": 6, "-": 6, "*": 7, "/": 7, "%": 7, "||": 8,
}  # fmt: skip
```

A number between two operators, as the 3 in `2 + 3 * 4`, is pulled from both sides. The stronger one gets it. So we give each call the strength of the operator on its left:

```python
def expression(self, power: int = 0) -> Expr:
    """Read one operand, then every operator that is stronger than the one to our left."""
    before = self.depth
    self.deeper()
    left = self.operand()
    while (stronger := POWER.get(self.token.text, 0)) > power and self.token.kind is not Kind.VALUE:
        if self.token.quoted:
            break
        self.deeper()
        left = self.operator(left, self.advance().text, stronger)
    self.depth = before
    return left
```

> Read one operand. As long as the next operator is **stronger** than the one on our left, take it, and what we have so far becomes its left side.

Go through `10 - 4 - 3`:

1. `expression(0)` reads 10. Then comes `-` with 6, and 6 is more than 0. So it calls `expression(6)` for the right side.
2. That one reads 4 and sees `-` with 6. That isn't **more** than 6, so it returns 4.
3. Now we have `(10 - 4)`. The loop sees the next `-` and goes on: `((10 - 4) - 3)`.

A new operator is a new line in the table.

## Step 5: mistakes

```python
class SqlError(DatabaseError):
    """A mistake in a statement. It points at the place."""

    def __init__(self, message: str, sql: str = "", at: int = 0) -> None:
        self.message = message
        if sql:
            start = sql.rfind("\n", 0, at) + 1
            line = sql[start:].split("\n", 1)[0]
            message = f"{message}\n  {line}\n  {' ' * (at - start)}^"
        super().__init__(message)
```

```text
expected a value, not the end
  select 1 +
            ^
expected ',' here
  select count(a b)
                 ^
```

It takes ten lines. You'll be glad about them each time you forget a comma.

## Step 6: whatever somebody types

What does this do?

```python
parse("select " + "(" * 5000 + "1" + ")" * 5000)
```

Each parenthesis is a call in a call. After about a thousand of them, Python gives up with a `RecursionError`. If your program takes SQL from other people, that's a way to bring it down with 10 KB of text. So the parser counts:

```python
def deeper(self) -> None:
    self.depth += 1
    if self.depth > MAX_DEPTH:
        self.fail(f"an expression can't be deeper than {MAX_DEPTH}")
```

It counts operators as well. `1 + 1 + 1 ...` doesn't nest any calls here, but it makes a tree that is just as deep. The next lesson walks through that tree, and it would be hit instead.

And one test throws random words at it, 20,000 times. They're all taken from real SQL, so they get far into the parser. Whatever happens, it has to be a tree or an `SqlError`:

```python
def test_nonsense_never_crashes_the_parser():
    rng = random.Random(7)
    good = "select t.*, sum(a) x from t join u on a = b where c in (1, ?) group by d order by 1 desc limit 5 insert"
    pieces = [t.text for t in tokenize(good)[:-1]] + ["'x'", '"y"', "not", "between", "case", "when", "end", "values"]
    for _ in range(20_000):
        with suppress(SqlError):
            parse(" ".join(rng.choices(pieces, k=rng.randrange(1, 12))))
```

## Step 7: who says that we're right?

Do you know whether `not a = 1 or b < 2 = 1` means the same to us as to other databases? The rules are in the manual. But you can also ask. `show` writes a tree as text, with **all** parentheses. SQLite is a part of Python. So:

```python
def test_operators_bind_as_in_sqlite():
    """SQLite calculates a random expression as it is, and as we understood it."""
    rng = random.Random(5)
    sqlite = sqlite3.connect(":memory:")
    for _ in range(3000):
        parts = []
        for _ in range(rng.randrange(2, 8)):
            parts += [rng.choice(["", "", "-"]) + str(rng.randrange(5)), rng.choice(OPERATORS)]
        sql = " ".join(parts[:-1])
        if rng.random() < 0.3:
            sql = f"not {sql} between {rng.randrange(3)} and 3"
        ours = show(expression(sql))
        a, b = sqlite.execute(f"select {sql}, {ours}").fetchone()
        assert a == b, sql
```

It makes 3,000 random calculations without parentheses. SQLite calculates each one twice: as it was written, and as we understood it. If our table has a mistake, the results differ sooner or later. There's no list of expected results, and nobody had to think up cases.

> [!TIP]
> When there's a program that does the same thing and is trusted, use it as the judge. This is called **differential testing**. In F3.7, it'll test the whole database.

## Question marks

`where name = ?` becomes a `Param`. The value is never put into the text. So a value like `x' or 1 = 1 --` can't turn into SQL, because by the time it arrives, the parsing is over. SQL injection is only possible when values are glued into the text **before** it's parsed. Now you've seen why.

## Practice

**1.** Add a power operator: `2 ^ 3 ^ 2`. It's stronger than all others, and it goes from the right: `2 ^ (3 ^ 2)`.

:::solution
Add `^` to the symbols in `tokens.py` and `"^": 10` to `POWER`. Then add a case to `operator`:

```python
            case "^":
                return Binary(op, left, self.expression(power - 1))
```

With `power - 1`, the call on the right also takes a second `^`, because 10 is more than 9. So the direction of an operator is the difference between "stronger" and "at least as strong". And `-2 ^ 2` becomes `-(2 ^ 2)`, as in mathematics, since 10 is more than the 9 of the minus.
:::

**2.** `accept("not")` returns `False` if the next token is a text `'not'` or a name `"not"` in quotes. Where does the program make sure of that, and what would happen otherwise?

:::answer
In `next_is`: the token has to be a word or a symbol, and not in quotes. Without it, a column with the name `"from"` would end the list of columns, although the quotes are there to prevent exactly that.
:::

**3.** Why does `Column` have `at`, and why does `at` have `compare=False`?

:::answer
The parser can't know whether a column exists. The next lesson finds out, and then it needs the place for its error message. But for all questions like "is this the same expression as in `group by`?", the place in the text must not matter.
:::

## The files

:::solution src/coaldb/tokens.py
```python
"""SQL as words, numbers, texts and symbols."""

import re
from dataclasses import dataclass
from enum import Enum

from coaldb.errors import SqlError
from coaldb.records import LARGEST, Value


class Kind(Enum):
    WORD = "word"  # select, id, "strange name"
    VALUE = "value"  # 12, 1.5, 'text', x'c0a1'
    SYMBOL = "symbol"
    END = "the end"


@dataclass(frozen=True, slots=True)
class Token:
    kind: Kind
    text: str  # words are in lower case, unless they were in quotes
    at: int
    value: Value = None
    quoted: bool = False


PATTERN = re.compile(
    r"""
    (?P<space>  \s+ | --[^\n]* )
  | (?P<blob>   [xX]'(?:[0-9a-fA-F]{2})*' )
  | (?P<number> (?: [0-9]+ (?: \.[0-9]* )? | \.[0-9]+ ) (?: [eE][+-]?[0-9]+ )? (?![\w.]) )
  | (?P<text>   '(?:[^']|'')*' )
  | (?P<name>   "(?:[^"]|"")+" )
  | (?P<word>   [^\W\d]\w* )
  | (?P<symbol> <= | >= | <> | != | \|\| | [-+*/%=<>(),.;?] )
    """,
    re.VERBOSE,
)


def tokenize(sql: str) -> list[Token]:
    tokens = []
    at = 0
    while at < len(sql):
        match = PATTERN.match(sql, at)
        if match is None:
            raise SqlError("this text has no end" if sql[at] in "'\"" else f"unexpected {sql[at]!r}", sql, at)
        raw = match[0]
        match match.lastgroup:
            case "blob":
                tokens.append(Token(Kind.VALUE, raw, at, bytes.fromhex(raw[2:-1])))
            case "number":
                number = int(raw) if raw.isdigit() else float(raw)
                if isinstance(number, int) and number > LARGEST:
                    raise SqlError("this number doesn't fit into 64 bits", sql, at)
                tokens.append(Token(Kind.VALUE, raw, at, number))
            case "text":
                tokens.append(Token(Kind.VALUE, raw, at, raw[1:-1].replace("''", "'")))
            case "name":
                tokens.append(Token(Kind.WORD, raw[1:-1].replace('""', '"'), at, quoted=True))
            case "word":
                tokens.append(Token(Kind.WORD, raw.lower(), at))
            case "symbol":
                tokens.append(Token(Kind.SYMBOL, "!=" if raw == "<>" else raw, at))
        at = match.end()
    tokens.append(Token(Kind.END, "the end", len(sql)))
    return tokens
```
:::

:::solution src/coaldb/tree.py
```python
"""What a statement says, as a tree of small objects."""

from dataclasses import dataclass, field

from coaldb.records import Value

# Expressions


@dataclass(frozen=True)
class Literal:
    value: Value


@dataclass(frozen=True)
class Param:
    """A question mark. Its value comes with the statement, and never becomes part of the text."""

    index: int


@dataclass(frozen=True)
class Column:
    table: str | None
    name: str
    at: int = field(default=0, compare=False, repr=False)


@dataclass(frozen=True)
class Unary:
    op: str  # -  not  is null
    arg: "Expr"


@dataclass(frozen=True)
class Binary:
    op: str  # or  and  =  !=  <  <=  >  >=  is  like  +  -  *  /  %  ||
    left: "Expr"
    right: "Expr"


@dataclass(frozen=True)
class In:
    arg: "Expr"
    items: tuple["Expr", ...]


@dataclass(frozen=True)
class Case:
    whens: tuple[tuple["Expr", "Expr"], ...]
    otherwise: "Expr"


@dataclass(frozen=True)
class Call:
    name: str
    args: tuple["Expr", ...]  # none at all for count(*)
    distinct: bool = False
    at: int = field(default=0, compare=False, repr=False)


type Expr = Literal | Param | Column | Unary | Binary | In | Case | Call


# Statements


@dataclass(frozen=True)
class ColumnDef:
    name: str
    type: str  # integer  real  text  blob
    primary: bool = False
    not_null: bool = False
    unique: bool = False


@dataclass(frozen=True)
class CreateTable:
    name: str
    columns: tuple[ColumnDef, ...]


@dataclass(frozen=True)
class CreateIndex:
    name: str
    table: str
    columns: tuple[str, ...]
    unique: bool


@dataclass(frozen=True)
class Drop:
    kind: str  # table  index
    name: str


@dataclass(frozen=True)
class Insert:
    table: str
    columns: tuple[str, ...]  # none if the statement doesn't name them
    rows: tuple[tuple[Expr, ...], ...]


@dataclass(frozen=True)
class Update:
    table: str
    changes: tuple[tuple[str, Expr], ...]
    where: Expr | None


@dataclass(frozen=True)
class Delete:
    table: str
    where: Expr | None


@dataclass(frozen=True)
class Item:
    expr: Expr
    name: str


@dataclass(frozen=True)
class Star:
    table: str | None


@dataclass(frozen=True)
class Source:
    """A table in FROM. All but the first have a condition that joins them to the ones before."""

    table: str
    name: str
    on: Expr | None = None
    left: bool = False


@dataclass(frozen=True)
class Order:
    expr: Expr
    descending: bool


@dataclass(frozen=True)
class Select:
    items: tuple[Item | Star, ...]
    sources: tuple[Source, ...] = ()
    where: Expr | None = None
    group: tuple[Expr, ...] = ()
    having: Expr | None = None
    order: tuple[Order, ...] = ()
    limit: Expr | None = None
    offset: Expr | None = None
    distinct: bool = False


@dataclass(frozen=True)
class Explain:
    select: Select


@dataclass(frozen=True)
class Transaction:
    word: str  # begin  commit  rollback


type Statement = (
    CreateTable | CreateIndex | Drop | Insert | Update | Delete | Select | Explain | Transaction
)


def show(e: Expr) -> str:
    """An expression as text, with all the parentheses that nobody writes."""
    match e:
        case Literal(None):
            return "null"
        case Literal(str() as text):
            return "'" + text.replace("'", "''") + "'"
        case Literal(bytes() as blob):
            return f"x'{blob.hex()}'"
        case Literal(value):
            return str(value)
        case Param(index):
            return f"?{index + 1}"
        case Column(table, name):
            return f"{table}.{name}" if table else name
        case Unary("is null", arg):
            return f"({show(arg)} is null)"
        case Unary(op, arg):
            return f"({op} {show(arg)})"
        case Binary(op, left, right):
            return f"({show(left)} {op} {show(right)})"
        case In(arg, items):
            return f"({show(arg)} in ({', '.join(map(show, items))}))"
        case Case(whens, otherwise):
            return f"case{''.join(f' when {show(a)} then {show(b)}' for a, b in whens)} else {show(otherwise)} end"
        case Call(name, args, distinct):
            return f"{name}({'distinct ' * distinct}{', '.join(map(show, args)) or '*' * (name == 'count')})"
```
:::

:::solution src/coaldb/parser.py
```python
"""From tokens to a tree. One method for each kind of statement, and one loop for all the operators."""

from collections.abc import Callable
from typing import NoReturn

from coaldb.errors import SqlError
from coaldb.tokens import Kind, Token, tokenize
from coaldb.tree import (
    Binary,
    Call,
    Case,
    Column,
    ColumnDef,
    CreateIndex,
    CreateTable,
    Delete,
    Drop,
    Explain,
    Expr,
    In,
    Insert,
    Item,
    Literal,
    Order,
    Param,
    Select,
    Source,
    Star,
    Statement,
    Transaction,
    Unary,
    Update,
)  # fmt: skip

# These can't be names, unless they're in quotes
RESERVED = {
    "all", "and", "as", "asc", "between", "by", "case", "create", "delete", "desc", "distinct", "drop", "else",
    "end", "exists", "explain", "from", "group", "having", "in", "index", "inner", "insert", "into", "is",
    "join", "left", "like", "limit", "not", "null", "offset", "on", "or", "order", "primary", "select", "set",
    "table", "then", "union", "unique", "update", "values", "when", "where",
}  # fmt: skip
TYPES = {"integer": "integer", "int": "integer", "real": "real", "text": "text", "blob": "blob"}
MAX_DEPTH = 100

# How strongly an operator holds on to what's next to it
NOT, NEGATIVE = 3, 9
POWER = {
    "or": 1, "and": 2,
    "=": 4, "!=": 4, "is": 4, "in": 4, "like": 4, "between": 4, "not": 4,
    "<": 5, "<=": 5, ">": 5, ">=": 5,
    "+": 6, "-": 6, "*": 7, "/": 7, "%": 7, "||": 8,
}  # fmt: skip


def parse(sql: str) -> Statement:
    """Exactly one statement."""
    parser = Parser(sql)
    statement = parser.statement()
    parser.accept(";")
    if parser.token.kind is not Kind.END:
        parser.fail("the statement should end here")
    return statement


class Parser:
    def __init__(self, sql: str) -> None:
        self.sql = sql
        self.tokens = tokenize(sql)
        self.position = 0
        self.params = 0
        self.depth = 0

    # Small steps

    @property
    def token(self) -> Token:
        return self.tokens[self.position]

    def fail(self, message: str) -> NoReturn:
        raise SqlError(message, self.sql, self.token.at)

    def advance(self) -> Token:
        token = self.token
        self.position += 1
        return token

    def next_is(self, text: str) -> bool:
        token = self.token
        return token.text == text and token.kind in (Kind.WORD, Kind.SYMBOL) and not token.quoted

    def accept(self, *texts: str) -> bool:
        """Step over these tokens if they come next, all of them or none."""
        start = self.position
        for text in texts:
            if not self.next_is(text):
                self.position = start
                return False
            self.position += 1
        return True

    def expect(self, *texts: str) -> None:
        for text in texts:
            if not self.accept(text):
                self.fail(f"expected '{text}' here")

    def name(self, what: str = "a name") -> str:
        token = self.token
        if token.kind is not Kind.WORD or (token.text in RESERVED and not token.quoted):
            self.fail(f"expected {what}, not {token.text}")
        return self.advance().text

    def names(self) -> tuple[str, ...]:
        self.expect("(")
        names = [self.name("a column")]
        while self.accept(","):
            names.append(self.name("a column"))
        self.expect(")")
        return tuple(names)

    # Statements

    def statement(self) -> Statement:
        methods: dict[str, Callable[[], Statement]] = {
            "select": self.select, "insert": self.insert, "update": self.update, "delete": self.delete,
            "create": self.create, "drop": self.drop,
        }  # fmt: skip
        for word, method in methods.items():
            if self.accept(word):
                return method()
        if self.accept("explain"):
            self.expect("select")
            return Explain(self.select())
        for word in ("begin", "commit", "rollback"):
            if self.accept(word):
                return Transaction(word)
        self.fail(f"a statement can't start with {self.token.text}")

    def create(self) -> CreateTable | CreateIndex:
        if self.accept("table"):
            name = self.name("the name of the table")
            self.expect("(")
            columns = [self.column()]
            while self.accept(","):
                columns.append(self.column())
            self.expect(")")
            return CreateTable(name, tuple(columns))
        unique = self.accept("unique")
        self.expect("index")
        name = self.name("the name of the index")
        self.expect("on")
        return CreateIndex(name, self.name("a table"), self.names(), unique)

    def column(self) -> ColumnDef:
        name = self.name("a column")
        if self.token.text not in TYPES:
            self.fail(f"expected a type (integer, real, text or blob), not {self.token.text}")
        kind = TYPES[self.advance().text]
        primary = not_null = unique = False
        while True:
            if self.accept("primary", "key"):
                primary = True
            elif self.accept("not", "null"):
                not_null = True
            elif self.accept("unique"):
                unique = True
            else:
                return ColumnDef(name, kind, primary, not_null, unique)

    def drop(self) -> Drop:
        kind = "index" if self.accept("index") else "table"
        if kind == "table":
            self.expect("table")
        return Drop(kind, self.name())

    def insert(self) -> Insert:
        self.expect("into")
        table = self.name("a table")
        columns = self.names() if self.next_is("(") else ()
        self.expect("values")
        rows = [self.in_parentheses()]
        while self.accept(","):
            rows.append(self.in_parentheses())
        return Insert(table, columns, tuple(rows))

    def in_parentheses(self) -> tuple[Expr, ...]:
        self.expect("(")
        items = [self.expression()]
        while self.accept(","):
            items.append(self.expression())
        self.expect(")")
        return tuple(items)

    def update(self) -> Update:
        table = self.name("a table")
        self.expect("set")
        changes = []
        while True:
            column = self.name("a column")
            self.expect("=")
            changes.append((column, self.expression()))
            if not self.accept(","):
                return Update(table, tuple(changes), self.optional("where"))

    def delete(self) -> Delete:
        self.expect("from")
        return Delete(self.name("a table"), self.optional("where"))

    def optional(self, *words: str) -> Expr | None:
        return self.expression() if self.accept(*words) else None

    def select(self) -> Select:
        distinct = self.accept("distinct")
        items = [self.item()]
        while self.accept(","):
            items.append(self.item())
        sources = self.sources() if self.accept("from") else ()
        where = self.optional("where")
        group: list[Expr] = []
        if self.accept("group", "by"):
            group.append(self.expression())
            while self.accept(","):
                group.append(self.expression())
        having = self.optional("having")
        order: list[Order] = []
        if self.accept("order", "by"):
            order.append(self.order())
            while self.accept(","):
                order.append(self.order())
        limit = self.optional("limit")
        offset = self.optional("offset")
        return Select(tuple(items), sources, where, tuple(group), having, tuple(order), limit, offset, distinct)

    def item(self) -> Item | Star:
        if self.accept("*"):
            return Star(None)
        after = [t.text for t in self.tokens[self.position + 1 : self.position + 3]]
        if self.token.kind is Kind.WORD and after == [".", "*"]:
            table = self.name("a table")
            self.expect(".", "*")
            return Star(table)
        start = self.token.at
        expr = self.expression()
        written = self.sql[start : self.token.at].strip()
        if self.accept("as") or (self.token.kind is Kind.WORD and self.token.text not in RESERVED):
            return Item(expr, self.name())
        return Item(expr, expr.name if isinstance(expr, Column) else written)

    def sources(self) -> tuple[Source, ...]:
        sources = [self.source()]
        while True:
            left = self.accept("left")
            if left:
                self.accept("outer")
                self.expect("join")
            elif not self.accept("join") and not self.accept("inner", "join"):
                return tuple(sources)
            source = self.source()
            self.expect("on")
            sources.append(Source(source.table, source.name, self.expression(), left))

    def source(self) -> Source:
        table = self.name("a table")
        if self.accept("as") or (self.token.kind is Kind.WORD and self.token.text not in RESERVED):
            return Source(table, self.name())
        return Source(table, table)

    def order(self) -> Order:
        expr = self.expression()
        descending = self.accept("desc")
        if not descending:
            self.accept("asc")
        return Order(expr, descending)

    # Expressions

    def deeper(self) -> None:
        self.depth += 1
        if self.depth > MAX_DEPTH:
            self.fail(f"an expression can't be deeper than {MAX_DEPTH}")

    def expression(self, power: int = 0) -> Expr:
        """Read one operand, then every operator that is stronger than the one to our left."""
        before = self.depth
        self.deeper()
        left = self.operand()
        while (stronger := POWER.get(self.token.text, 0)) > power and self.token.kind is not Kind.VALUE:
            if self.token.quoted:
                break
            self.deeper()
            left = self.operator(left, self.advance().text, stronger)
        self.depth = before
        return left

    def operator(self, left: Expr, op: str, power: int) -> Expr:
        match op:
            case "not":
                word = self.token.text
                if word not in ("in", "like", "between"):
                    self.fail(f"expected in, like or between, not {word}")
                return Unary("not", self.operator(left, self.advance().text, power))
            case "is":
                negated = self.accept("not")
                self.expect("null")
                test = Unary("is null", left)
                return Unary("not", test) if negated else test
            case "in":
                return In(left, self.in_parentheses())
            case "between":
                low = self.expression(power)
                self.expect("and")
                return Binary("and", Binary(">=", left, low), Binary("<=", left, self.expression(power)))
            case _:
                return Binary(op, left, self.expression(power))

    def operand(self) -> Expr:
        token = self.token
        if token.kind is Kind.VALUE:
            return Literal(self.advance().value)
        if self.accept("("):
            inner = self.expression()
            self.expect(")")
            return inner
        if self.accept("-"):
            return Unary("-", self.expression(NEGATIVE))
        if self.accept("not"):
            return Unary("not", self.expression(NOT))
        if self.accept("null"):
            return Literal(None)
        if self.accept("?"):
            self.params += 1
            return Param(self.params - 1)
        if self.accept("case"):
            return self.case()
        name = self.name("a value")
        if self.accept("("):
            return self.call(name, token.at)
        if self.accept("."):
            return Column(name, self.name("a column"), token.at)
        return Column(None, name, token.at)

    def call(self, name: str, at: int) -> Call:
        if self.accept("*"):
            self.expect(")")
            if name != "count":
                raise SqlError(f"only count can take a *, not {name}", self.sql, at)
            return Call(name, (), at=at)
        distinct = self.accept("distinct")
        args: list[Expr] = []
        while not self.accept(")"):
            if args:
                self.expect(",")
            args.append(self.expression())
        return Call(name, tuple(args), distinct, at)

    def case(self) -> Case:
        whens = []
        while self.accept("when"):
            condition = self.expression()
            self.expect("then")
            whens.append((condition, self.expression()))
        if not whens:
            self.fail(f"expected when, not {self.token.text}")
        otherwise = self.optional("else") or Literal(None)
        self.expect("end")
        return Case(tuple(whens), otherwise)
```
:::

:::solution src/coaldb/errors.py
```python
"""Everything that coaldb raises on purpose."""


class DatabaseError(Exception):
    """Something is wrong, and the message says what."""


class CorruptError(DatabaseError):
    """The file isn't what we wrote."""


class SqlError(DatabaseError):
    """A mistake in a statement. It points at the place."""

    def __init__(self, message: str, sql: str = "", at: int = 0) -> None:
        self.message = message
        if sql:
            start = sql.rfind("\n", 0, at) + 1
            line = sql[start:].split("\n", 1)[0]
            message = f"{message}\n  {line}\n  {' ' * (at - start)}^"
        super().__init__(message)
```
:::

:::solution src/coaldb/cli.py
```python
"""coaldb load people.csv people.coal"""

import argparse
import csv
import pprint
import sys
import time
from pathlib import Path

from coaldb.btree import BTree
from coaldb.errors import CorruptError, DatabaseError
from coaldb.page import PAGE_SIZE
from coaldb.pager import Pager
from coaldb.parser import parse
from coaldb.records import Value, decode_row, encode_key, encode_row

ROOT = 1  # the only tree in the file, for now


def typed(text: str) -> Value:
    """What a field of a CSV file probably means."""
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text or None


def load(source: Path, tree: BTree, every: int) -> int:
    """One row for each line. The key is the number in the first column."""
    n = 0
    with source.open(newline="") as file:
        reader = csv.reader(file)
        next(reader, None)  # the names of the columns
        for fields in reader:
            row = [typed(f) for f in fields]
            tree.put(encode_key(row[:1]), encode_row(row))
            n += 1
            if n % every == 0:
                tree.pager.commit()
                print(f"\r{n} rows are safe", end="", flush=True)
    print()
    tree.pager.commit()
    return n


def check(pager: Pager) -> int:
    """Every page has to be used exactly once: page 0, the tree, or the list of free pages."""
    tree = BTree(pager, ROOT)
    used = [0, *tree.pages()]
    pages, free = pager.meta
    while free and len(used) <= pages:
        used.append(free)
        free = pager.get(free).link
    if sorted(used) != list(range(pages)):
        raise CorruptError("some pages are lost, or used twice")
    return sum(1 for _ in tree.scan())


def show_page(pager: Pager, no: int) -> None:
    page = pager.get(no)
    print(f"page {no}: kind {page.kind}, {page.count} cells, {page.room} bytes free, link {page.link}")
    for i, (key, value) in enumerate(page.cells()):
        print(f"  {i:3}  {key.hex(' ', -4)}  {value[:60]!r}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="coaldb")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("load", help="make a new file from a CSV file")
    p.add_argument("csv", type=Path)
    p.add_argument("file", type=Path)
    p.add_argument("--every", type=int, default=10_000, metavar="N", help="commit after so many rows")
    p = sub.add_parser("get", help="find a row by its number")
    p.add_argument("file", type=Path)
    p.add_argument("id", type=int)
    p.add_argument("last", type=int, nargs="?", help="and all the rows up to this one")
    p = sub.add_parser("page", help="look inside a page")
    p.add_argument("file", type=Path)
    p.add_argument("no", type=int)
    p = sub.add_parser("check", help="look for damage")
    p.add_argument("file", type=Path)
    p = sub.add_parser("parse", help="show what a statement means")
    p.add_argument("sql")
    args = parser.parse_args()
    try:
        if args.command == "parse":
            pprint.pp(parse(args.sql), width=100)
            return
        if args.command == "load":
            if args.file.exists():
                raise DatabaseError(f"{args.file} exists already")
        elif not args.file.exists():
            raise DatabaseError(f"there's no file {args.file}")
        pager = Pager(args.file)
        start = time.perf_counter()
        if args.command == "load":
            n = load(args.csv, BTree.create(pager), args.every)
            print(f"{n} rows in {pager.meta[0]} pages, {pager.meta[0] * PAGE_SIZE // 1024} KB")
        elif args.command == "get":
            first, last = encode_key([args.id]), encode_key([(args.last or args.id) + 1])
            for _, value in BTree(pager, ROOT).scan(first, last):
                print(decode_row(value))
            print(f"{pager.reads} pages read, {(time.perf_counter() - start) * 1000:.1f} ms")
        elif args.command == "check":
            print(f"{check(pager)} rows, no damage")
        else:
            show_page(pager, args.no)
        pager.close()
    except (DatabaseError, OSError) as e:
        sys.exit(f"coaldb: {e}")
```
:::

:::solution tests/test_parser.py
```python
import random
import sqlite3
from contextlib import suppress

import pytest

from coaldb.errors import SqlError
from coaldb.parser import parse
from coaldb.tokens import tokenize
from coaldb.tree import Binary, Call, Case, Column, Expr, In, Item, Literal, Param, Select, Star, Unary, show


def expression(sql: str) -> Expr:
    statement = parse(f"select {sql}")
    assert isinstance(statement, Select)
    item = statement.items[0]
    assert isinstance(item, Item)
    return item.expr


@pytest.mark.parametrize(
    ("sql", "means"),
    [
        ("2 + 3 * 4", "(2 + (3 * 4))"),
        ("10 - 4 - 3", "((10 - 4) - 3)"),
        ("-2 * 3", "((- 2) * 3)"),
        ("a or b and not c = d", "(a or (b and (not (c = d))))"),
        ("a between 1 and 2 and b", "(((a >= 1) and (a <= 2)) and b)"),
        ("a not in (1, 2) or b is not null", "((not (a in (1, 2))) or (not (b is null)))"),
        ("a not like 'x%' = 0", "((not (a like 'x%')) = 0)"),
        ("'it''s' || t.\"order\"", "('it''s' || t.order)"),
        ("COUNT(*) + sum(DISTINCT a)", "(count(*) + sum(distinct a))"),
        ("case when a then 1 end", "case when a then 1 else null end"),
        ("? + ?", "(?1 + ?2)"),
        ("x'00ff' -- a comment", "x'00ff'"),
    ],
)
def test_what_an_expression_means(sql, means):
    assert show(expression(sql)) == means


OPERATORS = ["or", "and", "=", "!=", "<", "<=", ">", ">=", "+", "-", "*", "/", "%"]


def test_operators_bind_as_in_sqlite():
    """SQLite calculates a random expression as it is, and as we understood it."""
    rng = random.Random(5)
    sqlite = sqlite3.connect(":memory:")
    for _ in range(3000):
        parts = []
        for _ in range(rng.randrange(2, 8)):
            parts += [rng.choice(["", "", "-"]) + str(rng.randrange(5)), rng.choice(OPERATORS)]
        sql = " ".join(parts[:-1])
        if rng.random() < 0.3:
            sql = f"not {sql} between {rng.randrange(3)} and 3"
        ours = show(expression(sql))
        a, b = sqlite.execute(f"select {sql}, {ours}").fetchone()
        assert a == b, sql


def random_tree(rng: random.Random, depth: int) -> Expr:
    if depth == 0:
        leaves = [Literal(rng.randrange(100)), Literal("it's"), Literal(None), Literal(b"\1"), Column("t", "c")]
        return rng.choice(leaves)
    a, b = random_tree(rng, depth - 1), random_tree(rng, depth - 1)
    return rng.choice([
        Unary(rng.choice(["-", "not", "is null"]), a), Binary(rng.choice([*OPERATORS, "like", "||"]), a, b),
        In(a, (b, a)), Case(((a, b),), a), Call("f", (a, b)), Call("sum", (a,), distinct=True),
    ])  # fmt: skip


def test_a_tree_that_is_written_out_and_read_again_is_the_same():
    rng = random.Random(6)
    for _ in range(2000):
        tree = random_tree(rng, rng.randrange(4))
        assert expression(show(tree)) == tree


@pytest.mark.parametrize(
    ("sql", "message", "at"),
    [
        ("select 1 +", "expected a value, not the end", 10),
        ("select 'abc", "this text has no end", 7),
        ("select a from t where a = = 1", "expected a value", 26),
        ("select a fro t", "should end here", 13),
        ("create table t (a varchar)", "expected a type", 18),
        ("create table select (a int)", "the name of the table, not select", 13),
        ("select count(a b)", "expected ',' here", 15),
        ("select a not 5", "expected in, like or between", 13),
        ("select 12abc", "unexpected '1'", 7),
        ("select 9223372036854775808", "64 bits", 7),
        ("grant all", "can't start with grant", 0),
        ("select sum(*)", "only count", 7),
    ],
)
def test_a_mistake_is_shown_where_it_is(sql, message, at):
    with pytest.raises(SqlError, match=message) as e:
        parse(sql)
    _, line, pointer = str(e.value).split("\n")
    assert line.strip() == sql
    assert pointer.index("^") - 2 == at


def test_the_pointer_is_right_in_the_second_line():
    with pytest.raises(SqlError) as e:
        parse("select a\nfrom t wher b")
    assert str(e.value).split("\n")[1:] == ["  from t wher b", "              ^"]


ENDLESS = ["(" * 5000 + "1" + ")" * 5000, "not " * 5000 + "1", "1" + " + 1" * 5000, "- " * 5000 + "1"]


@pytest.mark.parametrize("sql", ENDLESS)
def test_an_endless_expression_is_an_error_and_no_crash(sql):
    with pytest.raises(SqlError, match="deeper than 100"):
        parse(f"select {sql}")


def test_nonsense_never_crashes_the_parser():
    rng = random.Random(7)
    good = "select t.*, sum(a) x from t join u on a = b where c in (1, ?) group by d order by 1 desc limit 5 insert"
    pieces = [t.text for t in tokenize(good)[:-1]] + ["'x'", '"y"', "not", "between", "case", "when", "end", "values"]
    for _ in range(20_000):
        with suppress(SqlError):
            parse(" ".join(rng.choices(pieces, k=rng.randrange(1, 12))))


def test_stars():
    select = parse("select *, t.* from t")
    assert isinstance(select, Select)
    assert select.items == (Star(None), Star("t"))
    assert expression("a * 2") == Binary("*", Column(None, "a"), Literal(2))
    assert expression("?") == Param(0)
```
:::

## Self-check

> [!CHECK]
> - What does a tokenizer do that `split` can't?
> - How does the Pratt parser decide who gets the 3 in `2 + 3 * 4`?
> - Why does the parser limit the depth, and why does it count `+` too?
> - Why can a value for a question mark never become SQL?

## Checkpoint

You can turn any statement into a tree. Next: [F3.5: Answers](/tracks/python-full-scale/f3-5-answers) makes the tree do something.
