---
title: "P1: Password generator CLI"
group: "Part 1: Everyday tools"
summary: Build a command-line password and passphrase generator with secrets, string and argparse, and measure how strong each password is.
decks: [python]
labs: [python-repl-basics, python-security-toolkit]
---
## What you'll build

A `pwgen` command you can run any time you need a password:

```text
$ pwgen
Xq7#mP2v!Lr9@Kd4
  length 16, 104.9 bits of entropy: very strong
$ pwgen --length 24 --no-symbols --count 3
$ pwgen --words 5 --separator -
cobalt-ripple-unpaid-lantern-mosaic
  5 words, 64.6 bits of entropy (with this 7,776-word list): strong
```

## What you'll learn

- Functions with default and keyword-only arguments
- Strings, `string` constants, `join` and comprehensions
- Why `secrets` and never `random` for anything security-related
- `argparse` options, flags and validation
- A little maths: entropy with `math.log2`
- Testing a function that's random

## Step 1: random characters, the right way

```python
import secrets
import string

alphabet = string.ascii_letters + string.digits + string.punctuation
password = "".join(secrets.choice(alphabet) for _ in range(16))
```

- `string.ascii_letters` is `a–z` plus `A–Z`; `string.digits` is `0–9`; `string.punctuation` is 32 symbols.
- `secrets.choice` picks one item using the operating system's cryptographically secure generator.
- `"".join(...)` glues the characters together. The `(... for _ in range(16))` part is a [generator expression](/python-reference/comprehensions-and-generators); `_` is the name for a value you don't use.

> [!WARNING]
> The `random` module is predictable: after seeing enough outputs, an attacker can work out the next ones. It's for games and simulations. For passwords, tokens and keys, always use `secrets`.

## Step 2: guarantee one of each kind

Many sites demand at least one lower-case letter, upper-case letter, digit and symbol. Picking 16 random characters usually gives you all four, but not always. The fix: keep generating until the rule passes (this is called *rejection sampling*, and it keeps every valid password equally likely).

```python
def generate(length: int = 16, *, symbols: bool = True) -> str:
    pools = [string.ascii_lowercase, string.ascii_uppercase, string.digits]
    if symbols:
        pools.append(string.punctuation)
    if length < len(pools):
        raise ValueError(f"length must be at least {len(pools)}")
    alphabet = "".join(pools)
    while True:
        candidate = "".join(secrets.choice(alphabet) for _ in range(length))
        if all(any(ch in pool for ch in candidate) for pool in pools):
            return candidate
```

The `*` makes `symbols` **keyword-only**: callers must write `generate(20, symbols=False)`, which reads much better than `generate(20, False)`. See [functions and arguments](/python-reference/functions-and-arguments).

:::hint
Read `all(any(ch in pool for ch in candidate) for pool in pools)` from the inside out: "for every pool, is there any character of the candidate in that pool?"
:::

## Step 3: passphrases

Several random words are easier to type and remember, and long enough to be strong. Put one word per line in a `words.txt` file next to your script (the solution falls back to a small built-in list of 128 words, which is only good for 7 bits a word; for real use, download the EFF large wordlist with 7,776 words, about 12.9 bits a word).

```python
from pathlib import Path

WORDS_FILE = Path(__file__).with_name("words.txt")

def load_words(path: Path = WORDS_FILE) -> list[str]:
    words = {w.strip().lower() for w in path.read_text(encoding="utf-8").splitlines()}
    return sorted(w for w in words if w.isalpha())

def passphrase(words: list[str], count: int = 5, separator: str = "-") -> str:
    return separator.join(secrets.choice(words) for _ in range(count))
```

Using a set first removes duplicate lines, which would otherwise make some words more likely.

## Step 4: how strong is it?

Entropy measures how many guesses an attacker needs: a password chosen uniformly from `N` possibilities has `log2(N)` bits. Each extra bit doubles the work.

```python
import math

def entropy_bits(pool_size: int, length: int) -> float:
    return length * math.log2(pool_size)

def rating(bits: float) -> str:
    if bits < 40: return "weak"
    if bits < 60: return "fair"
    if bits < 80: return "strong"
    return "very strong"
```

A 16-character password from 94 symbols: `16 × log2(94) ≈ 104.9` bits. Five words from 7,776: `5 × log2(7776) ≈ 64.6` bits.

> [!NOTE]
> This entropy only counts because the password was generated randomly. A human-chosen `Summer2026!` has the same characters, but attackers try patterns like that first, so its real strength is tiny.

## Step 5: the command line

```python
import argparse

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pwgen", description="Generate strong passwords and passphrases.")
    p.add_argument("-l", "--length", type=int, default=16, help="characters per password (default 16)")
    p.add_argument("-c", "--count", type=int, default=1, help="how many to generate")
    p.add_argument("--no-symbols", action="store_true", help="letters and digits only")
    p.add_argument("-w", "--words", type=int, metavar="N", help="make a passphrase of N words instead")
    p.add_argument("-s", "--separator", default="-", help="passphrase separator (default -)")
    p.add_argument("-q", "--quiet", action="store_true", help="print only the passwords")
    return p
```

`argparse` turns `--no-symbols` into `args.no_symbols`, converts `--length 24` into the integer 24, and writes `--help` for you. See [argparse and logging](/python-reference/argparse-and-logging).

## Practice

**1.** Write `pin(digits=6)` that returns a numeric PIN as a string, keeping leading zeros.

:::solution
```python
import secrets

def pin(digits: int = 6) -> str:
    return "".join(secrets.choice("0123456789") for _ in range(digits))
    # or: f"{secrets.randbelow(10 ** digits):0{digits}d}"
```
:::

**2.** Some characters are easy to confuse: `0 O o 1 l I`. Add an `--unambiguous` option that removes them from every pool.

:::hint
Filter each pool with a comprehension: `"".join(ch for ch in pool if ch not in "0Oo1lI")`.
:::

**3.** How would you test `generate`, when its output is different every time?

:::answer
Test the **properties** instead of the exact value: the length is right, every pool is represented, no symbols appear with `symbols=False`, and two calls almost never match. Run it many times in a loop to make the test meaningful. (You can also pass in a fake `choice` function, but property tests are usually enough.)
:::

## Project solution

> [!PROJECT]
> Put it together as `pwgen.py`:
> 1. `pwgen` prints one 16-character password with all four character kinds, and its entropy and rating;
> 2. `--length`, `--count` and `--no-symbols` work, and a length that's too short gives a clear error (exit code 2);
> 3. `--words N` prints a passphrase instead, using `words.txt` if it exists and a built-in list if not;
> 4. `--quiet` prints only the passwords (so `pwgen -q | pbcopy` copies one to the clipboard on macOS).

:::hint
`parser.error("message")` prints the usage and the message to stderr and exits with code 2, the standard for bad arguments.
:::

:::solution Project solution
```python
"""pwgen: strong passwords and passphrases from the command line."""
import argparse
import math
import secrets
import string
from pathlib import Path

WORDS_FILE = Path(__file__).with_name("words.txt")
BUILT_IN_WORDS = """
acorn amber anchor apple arrow aspen atlas autumn badge bamboo banner basil beacon
bison blossom bonfire breeze bridge bright cactus candle canyon carbon cedar cherry
cinder citrus clover cobalt comet copper coral cosmic cotton crystal dagger dawn delta
desert dragon drift eagle echo ember falcon fern fiddle flint forest fossil galaxy
garnet glacier granite harbor hazel helmet hollow honey indigo iris island ivory jade
jasper jungle kettle kiwi lantern lava lemon lilac lotus lunar maple marble meadow
meteor mint mosaic nectar nimbus nova oasis olive onyx orbit orchid otter pebble pepper
pixel planet plume prism quartz quill radar raven reef ripple river rocket saffron
sapphire shadow silver sonic spark spruce summit tango thistle thunder tiger timber
topaz tulip tundra unpaid valley velvet violet walnut willow winter zephyr zinc
""".split()


def generate(length: int = 16, *, symbols: bool = True) -> str:
    pools = [string.ascii_lowercase, string.ascii_uppercase, string.digits]
    if symbols:
        pools.append(string.punctuation)
    if length < len(pools):
        raise ValueError(f"length must be at least {len(pools)}")
    alphabet = "".join(pools)
    while True:
        candidate = "".join(secrets.choice(alphabet) for _ in range(length))
        if all(any(ch in pool for ch in candidate) for pool in pools):
            return candidate


def load_words(path: Path = WORDS_FILE) -> list[str]:
    if not path.exists():
        return sorted(set(BUILT_IN_WORDS))
    words = {w.strip().lower() for w in path.read_text(encoding="utf-8").splitlines()}
    return sorted(w for w in words if w.isalpha())


def passphrase(words: list[str], count: int = 5, separator: str = "-") -> str:
    return separator.join(secrets.choice(words) for _ in range(count))


def entropy_bits(pool_size: int, length: int) -> float:
    return length * math.log2(pool_size)


def rating(bits: float) -> str:
    if bits < 40:
        return "weak"
    if bits < 60:
        return "fair"
    if bits < 80:
        return "strong"
    return "very strong"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pwgen", description="Generate strong passwords and passphrases.")
    p.add_argument("-l", "--length", type=int, default=16, help="characters per password (default 16)")
    p.add_argument("-c", "--count", type=int, default=1, help="how many to generate")
    p.add_argument("--no-symbols", action="store_true", help="letters and digits only")
    p.add_argument("-w", "--words", type=int, metavar="N", help="make a passphrase of N words instead")
    p.add_argument("-s", "--separator", default="-", help="passphrase separator (default -)")
    p.add_argument("-q", "--quiet", action="store_true", help="print only the passwords")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.count < 1:
        parser.error("--count must be at least 1")

    if args.words is not None:
        if args.words < 3:
            parser.error("--words must be at least 3")
        words = load_words()
        bits = entropy_bits(len(words), args.words)
        for _ in range(args.count):
            print(passphrase(words, args.words, args.separator))
        if not args.quiet:
            print(f"  {args.words} words, {bits:.1f} bits of entropy "
                  f"(with this {len(words):,}-word list): {rating(bits)}")
        return 0

    try:
        passwords = [generate(args.length, symbols=not args.no_symbols) for _ in range(args.count)]
    except ValueError as e:
        parser.error(str(e))
    pool = 62 if args.no_symbols else 94
    bits = entropy_bits(pool, args.length)
    print(*passwords, sep="\n")
    if not args.quiet:
        print(f"  length {args.length}, {bits:.1f} bits of entropy: {rating(bits)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

And a test file, `test_pwgen.py` (run with `uv run --with pytest pytest`):

```python
import string

import pytest

from pwgen import entropy_bits, generate, main, passphrase


def test_every_kind_is_present():
    for _ in range(200):
        pw = generate(8)
        assert len(pw) == 8
        assert any(c in string.ascii_lowercase for c in pw)
        assert any(c in string.ascii_uppercase for c in pw)
        assert any(c in string.digits for c in pw)
        assert any(c in string.punctuation for c in pw)


def test_no_symbols():
    assert all(c.isalnum() for c in generate(50, symbols=False))


def test_too_short():
    with pytest.raises(ValueError):
        generate(3)


def test_passphrase_shape():
    assert passphrase(["a", "b"], 4, "+").count("+") == 3


def test_entropy():
    assert entropy_bits(94, 16) == pytest.approx(104.87, abs=0.01)


def test_cli_quiet(capsys):
    assert main(["-q", "-c", "3", "-l", "12"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 3 and all(len(line) == 12 for line in lines)


def test_cli_bad_length():
    with pytest.raises(SystemExit) as exit_info:
        main(["--length", "2"])
    assert exit_info.value.code == 2
```
:::

> [!CHALLENGE]
> Add `--copy`, which puts the password on the clipboard instead of printing it (`pbcopy` on macOS, `clip` on Windows, `xclip` on Linux, through [subprocess](/python-reference/os-subprocess-shutil)). Then install your tool as a real command: see [how to build a command-line tool](/python-reference/how-to-cli-tool).

## Quick reference

| Need | Use |
|---|---|
| A secure random choice | `secrets.choice(seq)` |
| A secure random number below n | `secrets.randbelow(n)` |
| A URL-safe token | `secrets.token_urlsafe(32)` |
| Character sets | `string.ascii_letters`, `digits`, `punctuation` |
| Join characters | `"".join(chars)` |
| Keyword-only parameters | `def f(a, *, b): ...` |
| Fail with a usage error | `parser.error("msg")` (exit code 2) |

## Self-check

**Q1.** Why use `secrets.choice` and not `random.choice`?

:::answer
`random` is a fast but predictable generator meant for simulations; its future outputs can be reconstructed from past ones. `secrets` uses the operating system's cryptographically secure source, so outputs can't be predicted.
:::

**Q2.** Which is stronger: 12 characters from all 94 printable symbols, or 6 random words from a 7,776-word list?

:::answer
12 × log2(94) ≈ 78.7 bits; 6 × log2(7776) ≈ 77.5 bits. They're almost the same, and the passphrase is much easier to type and remember.
:::

**Q3.** What does the `*` in `def generate(length=16, *, symbols=True)` do?

:::answer
Everything after it is keyword-only, so callers must write `symbols=False` by name. It prevents unreadable calls like `generate(16, False)`.
:::
