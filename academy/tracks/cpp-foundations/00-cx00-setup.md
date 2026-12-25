---
title: "CX0: Set up your workshop"
group: "Part 1: First tools"
summary: Install a C++ compiler on macOS, Linux or Windows, write your first program, and set up the three safety nets that catch your mistakes before an attacker does.
labs: [bash-basics]
---
## What you'll build

A small program that greets you, and a **build command that checks your work**. You'll use that command in every lesson after this one.

## What you'll learn

- Install a compiler that knows C++23
- What happens between a text file and a running program
- Read a compiler error, and fix it
- Three safety nets: warnings, a checked standard library, and sanitizers
- Why a program that prints the right answer can still be wrong

You don't need to know any programming language. You do need a terminal: if that's new, do the shell lab at the end of this page first.

## Why safety comes first here

C++ runs browsers, games, databases, trading systems and most of the software inside other software. It is fast because it trusts you: when you ask for the fourth item of a list of three, plain C++ doesn't stop you. It reads whatever happens to be there.

Attackers live off that. Many of the worst security holes in browsers and operating systems are exactly this kind of mistake. The good news is that modern C++ and its tools catch most of them, **if you turn the tools on**. So we turn them on now, before the first real program, and never turn them off.

## Install a compiler

A **compiler** translates the C++ you write into instructions your computer can run. You need one that knows **C++23**: GCC 14 or newer, Clang 18 or newer, or the one in Xcode 16 or newer.

**macOS:** Apple's command line tools include Clang.

```bash
xcode-select --install
c++ --version          # Apple clang version 16 or higher
```

**Linux (Debian, Ubuntu, Kali):**

```bash
sudo apt update
sudo apt install build-essential gdb
c++ --version          # look at the version number
```

If it says 13 or lower, install a newer one next to it and tell your shell to use that:

```bash
sudo apt install g++-14
echo 'export CXX=g++-14' >> ~/.bashrc
source ~/.bashrc
```

**Windows:** use **WSL** (Windows Subsystem for Linux). Run `wsl --install` in PowerShell, restart, open Ubuntu, and follow the Linux steps.

For writing code, use **VS Code** with the **clangd** extension. It underlines mistakes while you type.

> [!NOTE]
> The programs in this track were built and run on Linux with GCC 14, and checked with Clang 18 and its own standard library, which is the family Apple's compiler belongs to. They were not run on a Mac. Error messages there are worded a little differently.

## Your first program

Make a folder and a file in it:

```bash
mkdir -p ~/cpp/cx0
cd ~/cpp/cx0
code hello.cpp         # or any other editor
```

```cpp
// hello.cpp - greets whoever you name
#include <iostream>
#include <print>
#include <string>

int main() {
    std::print("What's your name? ");
    std::string name;
    if (!std::getline(std::cin, name)) {
        std::println(stderr, "\nhello: no name was given");
        return 1;
    }
    std::println("Hello, {}. Your name takes up {} bytes.", name, name.size());
    return 0;
}
```

Compile it, then run it:

```bash
c++ -std=c++23 hello.cpp -o hello      # on Linux with g++-14: g++-14 -std=c++23 hello.cpp -o hello
./hello
```

```text
What's your name? Ada
Hello, Ada. Your name takes up 3 bytes.
```

Line by line:

| Code | What it does |
|---|---|
| `// hello.cpp - ...` | a comment, for people; the compiler skips it |
| `#include <print>` | brings in a part of the **standard library**, the toolbox that comes with C++. `<iostream>` reads input, `<print>` writes text, `<string>` holds it |
| `int main() { ... }` | the program starts here. `{` and `}` mark where it begins and ends |
| `std::string name;` | makes a **variable**: a named place for a value. This one holds text, and starts empty |
| `std::getline(std::cin, name)` | reads one line from the keyboard into `name` |
| `if (!...) { ... }` | does the part in braces only if the line could **not** be read. `!` means "not" |
| `std::println("Hello, {}. ...", name, ...)` | prints text, with a value in place of each `{}` |
| `return 0;` | ends the program. `0` means "it worked", anything else means "it didn't" |

Almost every statement ends with a semicolon. `std::` in front of a name says it comes from the standard library.

It says *bytes*, not letters, on purpose. Type `Zoë` and it answers 4, because `ë` is stored as two bytes. You'll see in [CX1](/tracks/cpp-foundations/cx01-passcheck) why that matters.

> [!NOTE]
> Did you notice the `if`? Input can fail: someone presses Ctrl+D, or a file ends early. Most first programs ignore that and carry on with an empty value. You check it from day one. That's the first habit of this track.

## Read an error

Break the program on purpose. Delete the semicolon after `std::string name` and compile again:

```text
$ c++ -std=c++23 hello.cpp -o hello
hello.cpp: In function ‘int main()’:
hello.cpp:9:5: error: expected initializer before ‘if’
    9 |     if (!std::getline(std::cin, name)) {
      |     ^~
hello.cpp:13:61: error: ‘name’ was not declared in this scope; did you mean ‘tzname’?
   13 |     std::println("Hello, {}. Your name takes up {} bytes.", name, name.size());
      |                                                             ^~~~
      |                                                             tzname
```

`hello.cpp:9:5` is the file, the line and the column. The compiler noticed the problem at the `if` on line 9, because it was still waiting for the statement before it to end. The mistake itself is one line up. So when a line looks fine, **look at the line above it**.

There's a second error, about line 13, and nothing is wrong with line 13. It is only there because of the first one. Fix the **first** error, compile again, and see what's left. Put the semicolon back.

## A program that lies

Now something more dangerous. This program adds up three scores. Save it as `oops.cpp`:

```cpp
// oops.cpp - reads one number too many
#include <cstddef>
#include <print>
#include <vector>

int main() {
    std::vector<int> scores = {90, 72, 85};
    int total = 0;
    for (std::size_t i = 0; i <= scores.size(); i++)   // bug: <= goes one too far
        total += scores[i];
    std::println("total {}", total);
}
```

`std::vector<int>` is a list of whole numbers. Its items are numbered from 0, so a list of three has items 0, 1 and 2. The loop runs while `i <= 3`, so it also asks for item 3, which doesn't exist.

```text
$ c++ -std=c++23 -O2 oops.cpp -o oops
$ ./oops
total 247
```

No error, and 90 + 72 + 85 **is** 247. The program read memory that isn't part of the list, that memory happened to be zero, and nobody noticed. On another day it holds something else: a wrong total, or a piece of someone's password.

In C++ this is called **undefined behavior**. The language makes no promise at all about what happens next. That's why "I ran it and it worked" is not proof.

## Three safety nets

**Net 1: warnings.** The compiler can point out code that is allowed but suspicious.

**Net 2: a checked standard library.** The library can test every `scores[i]` and stop the program if `i` is out of range. The switch has a different name in GCC's library and in Clang's, so we pass both, and each compiler ignores the other's.

**Net 3: sanitizers.** The compiler adds checks around every use of memory (AddressSanitizer) and around calculations (UndefinedBehaviorSanitizer).

Put them all in one command. Add this to `~/.zshrc` on a Mac or `~/.bashrc` on Linux, then open a new terminal:

```bash
cxdev() {
    "${CXX:-c++}" -std=c++23 \
        -Wall -Wextra -Wpedantic -Wshadow -Wconversion \
        -D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_DEBUG \
        -g -fsanitize=address,undefined "$@"
}
```

| Part | What it does |
|---|---|
| `"${CXX:-c++}"` | uses the compiler named in `CXX`, or `c++` if you didn't set one |
| `-Wall -Wextra -Wpedantic` | turns on the useful warnings (`-Wall` is not all of them, whatever its name says) |
| `-Wshadow` | warns when two variables with the same name hide each other |
| `-Wconversion` | warns when a number is squeezed into a smaller type and may lose part of itself |
| `-D_GLIBCXX_ASSERTIONS` | the checked library in GCC |
| `-D_LIBCPP_HARDENING_MODE=...` | the checked library in Clang |
| `-g` | puts file names and line numbers in reports |
| `-fsanitize=address,undefined` | the sanitizers |

Try the same program again:

```text
$ cxdev oops.cpp -o oops
$ ./oops
/usr/include/c++/14/bits/stl_vector.h:1130: constexpr std::vector< <template-parameter-1-1>, <template-parameter-1-2> >::reference std::vector< <template-parameter-1-1>, <template-parameter-1-2> >::operator[](size_type) [with _Tp = int; _Alloc = std::allocator<int>; reference = int&; size_type = long unsigned int]: Assertion '__n < this->size()' failed.
```

The program **stops at the bad read** instead of making up an answer. The end of the message is the part that matters: `Assertion '__n < this->size()' failed`. In words: the number you asked for wasn't smaller than the size.

That was net 2. To see net 3 alone, leave the library checks out:

```text
$ c++ -std=c++23 -g -fsanitize=address,undefined oops.cpp -o oops
$ ./oops
...
==25452==ERROR: AddressSanitizer: heap-buffer-overflow on address 0x50200000001c at pc 0x5634d7b57eaa bp 0x7fffc4de84c0 sp 0x7fffc4de84b0
READ of size 4 at 0x50200000001c thread T0
    #0 0x5634d7b57ea9 in main /home/ada/cx0/oops.cpp:10
...
0x50200000001c is located 0 bytes after 12-byte region [0x502000000010,0x50200000001c)
...
SUMMARY: AddressSanitizer: heap-buffer-overflow /home/ada/cx0/oops.cpp:10 in main
...
```

AddressSanitizer gives the file and the line, `oops.cpp:10`, and says how far off you were: 0 bytes after a region of 12 bytes, so just behind three numbers of 4 bytes each.

Fix the bug by changing `<=` to `<`. Better still, don't count at all:

```cpp
// oops.cpp (excerpt)
for (int score : scores)
    total += score;
```

Read it as "for each score in scores". There is no number to get wrong. **The safest check is the one you no longer need**, and you'll see that idea in every lesson.

> [!NOTE]
> The language itself is moving the same way. C++26 makes a checked standard library [part of the standard](https://herbsutter.com/2026/03/), after Apple and Google used one in their own products. According to that report, Google fixed more than 1,000 bugs with it, at a cost of about 0.3% in speed.

## What to ship

Sanitizers are for you, not for your users: they make a program slower and much bigger. The library checks are cheap, so they **stay on** in the program you give away. Add a second command next to the first:

```bash
cxship() {
    "${CXX:-c++}" -std=c++23 -O2 -Wall -Wextra -Wpedantic -Wshadow -Wconversion \
        -D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST \
        -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong "$@"
}
```

`-O2` makes the program fast. The last line adds two more guards that make common attacks harder. They come from the [OpenSSF hardening guide](https://best.openssf.org/Compiler-Hardening-Guides/Compiler-Options-Hardening-Guide-for-C-and-C++), which explains many more; the last lesson of this track goes through them.

## Practice

**1.** Change `hello.cpp` so that it refuses an empty name, prints `hello: that name is empty` and returns 1.

:::hint
A text can tell you whether it is empty: `name.empty()`.
:::

:::solution
```cpp
// hello.cpp
#include <iostream>
#include <print>
#include <string>

int main() {
    std::print("What's your name? ");
    std::string name;
    if (!std::getline(std::cin, name)) {
        std::println(stderr, "\nhello: no name was given");
        return 1;
    }
    if (name.empty()) {
        std::println(stderr, "hello: that name is empty");
        return 1;
    }
    std::println("Hello, {}.", name);
    return 0;
}
```
:::

**2.** After a program ends, `echo $?` prints the number it returned. What does it print after `./hello < /dev/null`, and why?

:::answer
`1`. `< /dev/null` gives the program an input with nothing in it, so `std::getline` can't read a line, and the `if` returns 1. Scripts use this number to find out whether a program worked, so an error that returns 0 is a silent one.
:::

**3.** Compile this with `cxdev`. What does the compiler say, and what would have happened without the warning?

```cpp
#include <print>

int main() {
    double price = 9.99;
    int whole = price;
    std::println("{}", whole);
}
```

:::answer
`-Wconversion` warns that the conversion from `double` to `int` may change the value. The program prints 9: the cents are cut off, not rounded. If you really mean that, say so with `static_cast<int>(price)`. If you don't, you've just found a bug that charges people the wrong amount.
:::

## Quick reference

| Need | Command |
|---|---|
| Build while you work | `cxdev app.cpp -o app` |
| Build to give away | `cxship app.cpp -o app` |
| Run | `./app` |
| See what it returned | `echo $?` |
| Which compiler | `c++ --version` |

## The habits so far

1. **Check every read.** Input can fail or be empty.
2. **Build with all three nets**, every time.
3. **Loop over the things**, not over their numbers.

## Self-check

**Q1.** A program reads past the end of a list and prints the right total. Is it correct?

:::answer
No. Reading past the end is undefined behavior: the memory behind the list held a zero this time. Another compiler, another computer or another day can give a wrong answer, a crash, or leak data.
:::

**Q2.** What does each of the three safety nets catch?

:::answer
Warnings catch suspicious code before it runs. The checked library catches wrong use of its own types, such as asking a vector for an item it doesn't have. Sanitizers catch bad memory use and undefined calculations anywhere in the program, but only on the paths you actually run.
:::

**Q3.** Which net stays on in the program you give away, and which one doesn't?

:::answer
The checked library stays on, because it is cheap and turns a security hole into a clean stop. Sanitizers are left out: they make the program slower and bigger, and are meant for testing.
:::

## Checkpoint

You have a compiler, a command that checks your work, and you've seen a program lie. Next: [CX1](/tracks/cpp-foundations/cx01-passcheck), where you write a password checker, and find out how a password check itself can go wrong.
