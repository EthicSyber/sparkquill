---
title: "CP12: flint, the finished tool"
group: "Part 3: A good compiler"
summary: Turn the project into a command that anybody can install, make the last rough edges smooth, and write programs in your own language, including an interpreter for another one.
---
## What you'll build

`flint` becomes a normal command, like any other on your computer:

```text
$ pip install .
$ echo 'print("hello from my own compiler");' > hello.fl
$ flint build hello.fl
$ ./hello
hello from my own compiler
```

And you'll use it for real programs. The last one runs programs in yet another language.

## What you'll learn

- To pack a Python project so that it can be installed
- The difference between a user's mistake and your own
- To use your language, and to find out what it lacks
- Where to go from here

## Step 1: a package

`pip` needs to know the name of the project, the version, and what the command should start. That goes into `pyproject.toml`, next to the folder `flint`:

```text
$ cat pyproject.toml
[build-system]
requires = ["setuptools>=77"]
build-backend = "setuptools.build_meta"

[project]
name = "flint-compiler"
version = "1.0.0"
description = "A compiler for the small language Flint"
requires-python = ">=3.12"

[project.scripts]
flint = "flint.__main__:main"

[tool.setuptools]
packages = ["flint"]

[tool.setuptools.package-data]
flint = ["runtime.c"]
```

- `[project.scripts]` says: the command `flint` calls the function `main` in `flint/__main__.py`.
- `package-data` adds `runtime.c`. Files that aren't Python are left out otherwise, and then everything works on your computer and nowhere else.

Install it in an environment of its own, so that nothing else changes on your computer:

```bash
python3 -m venv ~/flint-env
~/flint-env/bin/pip install .
~/flint-env/bin/flint run examples/tape.fl
```

## Step 2: whose mistake is it?

Three kinds of things can go wrong, and the user needs a different message for each:

| What happened | What the user should see |
|---|---|
| a mistake in the program | the place, and what is wrong |
| the file is missing, or `cc` isn't installed | what to do about it |
| a bug in the compiler | that it's **not** their fault, and all details |

The third one is easily forgotten. If the assembler doesn't like our output, then no change in the user's program is the right answer:

```python
def build(source: str, output: Path, simple: bool = False) -> None:
    """Make a program that runs. cc turns the assembly into machine code and adds the runtime."""
    assembly = compile_source(source, simple=simple)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "program.s")
        path.write_text(assembly)
        command = ["cc", "-O2", str(path), str(RUNTIME), "-o", str(output)]
        try:
            result = subprocess.run(command, capture_output=True, text=True)
        except FileNotFoundError:
            raise FlintError(
                "cc is missing: install Clang or GCC, as in lesson AS0", 0, 0
            ) from None
        if result.returncode != 0:
            raise FlintError(f"cc failed, which is a bug in Flint:\n{result.stderr}", 0, 0)
```

```text
$ python3 -m flint run missing.fl
flint: missing.fl: No such file or directory
```

## Step 3: use it

You only know a language after you've written something in it. Quicksort, on 300,000 numbers:

```text
$ cat examples/sort.fl
// Quicksort on numbers that only look random.
fn sort(items: [int], from: int, to: int) {
    if to - from < 2 { return; }
    let middle = items[(from + to) / 2];
    let low = from;
    let high = to - 1;
    while low <= high {
        while items[low] < middle { low = low + 1; }
        while items[high] > middle { high = high - 1; }
        if low <= high {
            let other = items[low];
            items[low] = items[high];
            items[high] = other;
            low = low + 1;
            high = high - 1;
        }
    }
    sort(items, from, high + 1);
    sort(items, low, to);
}

let numbers = list(300000, 0);
let seed = 42;
let i = 0;
while i < len(numbers) {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    numbers[i] = seed % 1000000;
    i = i + 1;
}
sort(numbers, 0, len(numbers));
let sorted = true;
i = 1;
while i < len(numbers) {
    if numbers[i - 1] > numbers[i] { sorted = false; }
    i = i + 1;
}
print(sorted);
print(numbers[0]);
print(numbers[len(numbers) - 1]);
$ python3 -m flint build examples/sort.fl -o sort
$ ./sort
true
0
999996
```

And primes up to five million, with a sieve:

```text
$ cat examples/primes.fl
// The sieve of Eratosthenes: how many primes are below the limit?
let limit = 5000000;
let crossed = list(limit, 0);
let count = 0;
let n = 2;
while n < limit {
    if crossed[n] == 0 {
        count = count + 1;
        let m = n * n;
        while m < limit {
            crossed[m] = 1;
            m = m + n;
        }
    }
    n = n + 1;
}
print(count);
$ python3 -m flint build examples/primes.fl -o primes
$ ./primes
348513
```

## Step 4: a language inside your language

There is a famous tiny language with only eight commands. A program in it moves along a tape of numbers:

| Command | What it does |
|---|---|
| `>` `<` | go one place to the right or left |
| `+` `-` | add or subtract 1 at this place |
| `.` `,` | write or read one character |
| `[` `]` | repeat the part between them while the number here isn't 0 |

An interpreter for it fits on one page of Flint:

```text
$ cat examples/tape.fl
// An interpreter for a language with eight commands, written in Flint.
fn run(code: text) {
    let tape = list(30000, 0);
    let at = 0;
    let i = 0;
    while i < len(code) {
        let c = code[i];
        if c == 62 { at = at + 1; }                                 // >
        else if c == 60 { at = at - 1; }                            // <
        else if c == 43 { tape[at] = (tape[at] + 1) % 256; }        // +
        else if c == 45 { tape[at] = (tape[at] + 255) % 256; }      // -
        else if c == 46 { put(tape[at]); }                          // .
        else if c == 44 { tape[at] = read(); }                      // ,
        else if c == 91 and tape[at] == 0 { i = partner(code, i, 1); }     // [
        else if c == 93 and tape[at] != 0 { i = partner(code, i, -1); }    // ]
        i = i + 1;
    }
}

// The place of the bracket that belongs to the one at `i`.
fn partner(code: text, i: int, step: int) -> int {
    let depth = 0;
    while true {
        if code[i] == 91 { depth = depth + 1; }
        if code[i] == 93 { depth = depth - 1; }
        if depth == 0 { return i; }
        i = i + step;
    }
    return 0;
}

run("++++++++[>++++[>++>+++>+++>+<<<<-]>+>+>->>+[<]<-]>>.>---.+++++++..+++.>>.<-.<.+++.------.--------.>>+.>++.");
$ python3 -m flint build examples/tape.fl -o tape
$ ./tape
Hello World!
```

Think about what just happened. Python ran your compiler, which turned your language into machine code, which ran a program in a third language.

## Step 5: what is missing?

Writing these programs shows what the language lacks. A few things you may have wished for:

| Wish | What it takes |
|---|---|
| `for` loops, `+=`, letters such as `'a'` | only the lexer and the parser |
| lists of texts, or lists of lists | the checker, and a second kind of elements |
| `break` | labels for the loops, and an exception in the interpreter |
| numbers with a fraction | a new type, and a second set of registers |
| your own kinds of values, with named fields | the checker, and a fixed place for each field |
| memory that is given back | a garbage collector in the runtime |

Each of them goes through the same stations: lexer, parser, checker, interpreter, steps, assembly, tests. You know them all.

## Practice

**1.** Write a Flint program that reads its input and prints the number of lines, words and bytes.

:::solution
```flint
let lines = 0;
let words = 0;
let bytes = 0;
let inside = false;
let c = read();
while c != -1 {
    bytes = bytes + 1;
    if c == 10 { lines = lines + 1; }
    let blank = c == 32 or c >= 9 and c <= 13;
    if not blank and not inside { words = words + 1; }
    inside = not blank;
    c = read();
}
print(lines);
print(words);
print(bytes);
```

```text
$ python3 -m flint build wc.fl -o wc
$ ./wc < flint/runtime.c
56
241
1794
$ wc < flint/runtime.c
  56  241 1794
```
:::

**2.** Which parts of the compiler would you change for a new target, such as RISC-V, and which stay as they are?

:::answer
A new class in `targets.py` and one in `machine.py`, and a name for it in `pick_target`. Everything before that works with trees and steps, and doesn't know any processor.
:::

**3.** A user reports: "The program prints 7 and it should print 8." What do you ask for, and what do you try first?

:::answer
Ask for the program, its input, the exact command, and the kind of computer. Then run it with `flint run`, and with `build --simple`. If they print 8, the optimizer or the allocator is to blame. If all print 7, look at the parser first, and at the program itself. The shrinker from CP11 makes the rest easy.
:::

## Project solution

> [!PROJECT]
> Add `pyproject.toml` and the examples, install your compiler, and write a program of at least 50 lines in Flint that you can use or play with. Then add the one thing to the language that you missed most.

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 8 tests in 21.384s

OK
```

:::solution flint/__main__.py, what changes
Replace `main`:

```python
def main() -> int:
    commands = ["tokens", "tree", "run", "steps", "asm", "build"]
    parser = argparse.ArgumentParser(prog="flint", description="The Flint compiler.")
    parser.add_argument("command", choices=commands)
    parser.add_argument("file", type=Path)
    parser.add_argument("-o", "--output", type=Path, help="where build puts the program")
    parser.add_argument("--target", default="", help="for asm, such as arm64-macos or x86-64-linux")
    parser.add_argument("--simple", action="store_true", help="leave out the optimizer")
    args = parser.parse_args()
    source = ""
    try:
        source = args.file.read_text()
        run(args, source)
    except FlintError as error:
        sys.stdout.flush()
        print(error.show(str(args.file), source), file=sys.stderr)
        return 1
    except (OSError, UnicodeDecodeError) as error:
        reason = getattr(error, "strerror", None) or error
        print(f"flint: {args.file}: {reason}", file=sys.stderr)
        return 1
    return 0
```
:::

:::solution flint/driver.py, what changes
The imports at the top:

```python
import subprocess
import tempfile
from pathlib import Path
from .checker import check
from .codegen import generate
from .errors import FlintError
from .ir import Code, lower
from .machine import write
from .optimizer import optimize
from .parser import parse
from .targets import pick_target
```

Replace `build`:

```python
def build(source: str, output: Path, simple: bool = False) -> None:
    """Make a program that runs. cc turns the assembly into machine code and adds the runtime."""
    assembly = compile_source(source, simple=simple)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "program.s")
        path.write_text(assembly)
        command = ["cc", "-O2", str(path), str(RUNTIME), "-o", str(output)]
        try:
            result = subprocess.run(command, capture_output=True, text=True)
        except FileNotFoundError:
            raise FlintError(
                "cc is missing: install Clang or GCC, as in lesson AS0", 0, 0
            ) from None
        if result.returncode != 0:
            raise FlintError(f"cc failed, which is a bug in Flint:\n{result.stderr}", 0, 0)
```
:::

`pyproject.toml` and the three examples are shown in full above.

> [!CHALLENGE]
> The highest honor for a language is a compiler that is written in the language itself. Begin with the smallest part: write the lexer in Flint. It reads a program from the input and prints one line for each token. Compare its output with `flint tokens`.

## Where to go from here

You have built every part of a real compiler: about 2,400 lines that turn text into machine code for two processors. The large ones have more of everything, but no other kind of magic.

- **Read** what your C compiler does with small functions: `cc -O2 -S`. You'll recognize most of it.
- **Look up** the words that you now have a feeling for: SSA form, graph coloring, LLVM, just-in-time compilation.
- **Use** the parts by themselves. A lexer and a parser are what you need for a search language, a configuration file or a set of detection rules.

## Quick reference

| Command | What it does |
|---|---|
| `flint run FILE` | runs it in the interpreter |
| `flint build FILE -o NAME` | makes a program |
| `flint asm FILE --target arm64-macos` | shows the assembly |
| `flint steps FILE` | shows the steps after optimizing |
| `flint tree FILE`, `flint tokens FILE` | show what the first parts see |
| `--simple` | without the optimizer |

## Self-check

**Q1.** Why does a failing `cc` lead to the message "a bug in Flint"?

:::answer
All mistakes that a user can make are found before that. If the assembly is still wrong, only our compiler can have caused it.
:::

**Q2.** Your compiler is fast enough, and written in Python. What would be a reason to rewrite it in another language?

:::answer
Very large programs, or the wish to use it without having Python installed. The speed of the **compiled** programs wouldn't change at all.
:::

**Q3.** Which part would you write first if you started again with a new language?

:::answer
There is no single right answer. A good one: the smallest version that goes all the way from text to a running program, as in CP0. From then on, there is always something that works.
:::
