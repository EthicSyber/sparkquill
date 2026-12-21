---
title: "C0: Set up your workshop"
group: "Part 1: First tools"
summary: Install a C compiler on macOS, Linux or Windows, set up VS Code with clangd, and learn the compile, warn, sanitize and debug loop on your first program.
labs: [bash-basics]
---
## What you'll learn

- Install a C compiler (GCC or Clang) on your system
- Compile and run a program, and what each step produces
- The flags to use every time: `-std=c17 -Wall -Wextra`, and sanitizers while developing
- Set up VS Code with **clangd** and a debugger
- Read a compiler error and a sanitizer report, and fix them

## Checklist

- [ ] `cc --version` shows GCC 12+ or Clang 15+ (or Apple clang)
- [ ] `make --version` works
- [ ] VS Code has the **clangd** extension (or Microsoft's C/C++ extension)
- [ ] `git --version` works

## Install a compiler

**macOS:** Apple's command line tools include Clang (as `cc`, `clang` and, confusingly, `gcc`), `make` and `lldb`:

```bash
xcode-select --install
cc --version          # Apple clang version ...
```

**Linux (Debian, Ubuntu, Kali):**

```bash
sudo apt update
sudo apt install build-essential gdb valgrind clangd
cc --version          # cc (Ubuntu ...) 13.3.0 or newer
```

On Fedora: `sudo dnf install gcc make gdb valgrind clang-tools-extra`.

**Windows:** the simplest path is **WSL** (Windows Subsystem for Linux): run `wsl --install` in PowerShell, restart, open Ubuntu and follow the Linux steps. This track uses POSIX calls (from C4 on) that only Linux and macOS have, so WSL is worth it. Visual Studio's MSVC compiler also builds C, but its flags and warnings differ from this track's.

> [!NOTE]
> Any GCC from 12 or Clang from 15 works for this track. GCC 15 and later default to C23; we pass `-std=c17` everywhere so every compiler behaves the same. See [standards and compilers](/c-reference/standards-and-compilers).

## Your first program

Make a folder for the track and a file called `hello.c`:

```c
// hello.c
#include <stdio.h>

int main(int argc, char **argv) {
    const char *name = argc > 1 ? argv[1] : "world";
    printf("hello, %s\n", name);
    return 0;
}
```

```bash
cc -std=c17 -Wall -Wextra hello.c -o hello
./hello
./hello Ada
echo $?               # the exit code: 0 means success
```

```text
hello, world
hello, Ada
0
```

What happened:

1. The **preprocessor** pasted in the declarations from `stdio.h` (that is what `#include` does).
2. The **compiler** turned your C into machine code in an object file.
3. The **linker** joined it with the C library, which holds `printf`, into the program `hello`.

`argc` is the number of command-line arguments, and `argv` is the array of them: `argv[0]` is the program's name, `argv[1]` the first argument. The `? :` picks a default when there is none. The [syntax cheat sheet](/c-reference/syntax-cheat-sheet) has everything on one page.

## The flags, and why

Make this your default command while learning:

```bash
cc -std=c17 -Wall -Wextra -g -fsanitize=address,undefined hello.c -o hello
```

| Flag | Why |
|---|---|
| `-std=c17` | the same language on every compiler |
| `-Wall -Wextra` | warnings for the mistakes that become bugs; read every one |
| `-g` | file and line numbers in debuggers and sanitizer reports |
| `-fsanitize=address,undefined` | stops the program at the first out-of-bounds access, use after free, leak, or undefined behaviour |

Add a shell alias so you don't have to type it:

```bash
alias cdev='cc -std=c17 -Wall -Wextra -g -fsanitize=address,undefined'
cdev hello.c -o hello
```

Put the alias in `~/.zshrc` (macOS) or `~/.bashrc` (Linux) to keep it. Leave the sanitizers out of programs you give to other people; they make code about twice as slow.

## Read an error

Break the program on purpose: delete the semicolon after the `printf` line and compile.

```text
hello.c: In function 'main':
hello.c:6:32: error: expected ';' before 'return'
    6 |     printf("hello, %s\n", name)
      |                                ^
      |                                ;
    7 |     return 0;
      |     ~~~~~~
```

`hello.c:6:32` is the file, line and column. The compiler noticed the problem at `return` on line 7, but the fix is at the end of line 6, which it even shows. Fix the **first** error first: later ones are often caused by it. [Warnings and crashes](/c-reference/warnings-and-crashes) decodes the common ones.

Now put the semicolon back and change `%s` to `%d`:

```text
hello.c:6:21: warning: format '%d' expects argument of type 'int', but argument 2 has type 'const char *' [-Wformat=]
```

It still compiles, but this is a real bug: `printf` would read a pointer as an int. Treat warnings as errors in your head.

## Catch a memory bug

Save this as `oops.c`. It writes one element past the end of an array, which C does not check:

```c
// oops.c
#include <stdio.h>

int main(void) {
    int scores[3] = {90, 72, 85};
    int total = 0;
    for (int i = 0; i <= 3; i++)     // bug: <= goes one too far
        total += scores[i];
    printf("total %d\n", total);
    return 0;
}
```

Built without sanitizers, it prints a wrong total (or the right one, by luck) and exits normally. With them:

```bash
cc -std=c17 -Wall -Wextra -g -fsanitize=address,undefined oops.c -o oops && ./oops
```

```text
oops.c:8:24: runtime error: index 3 out of bounds for type 'int [3]'
...
==29309==ERROR: AddressSanitizer: stack-buffer-overflow on address 0x7f54a810002c ...
READ of size 4 at 0x7f54a810002c thread T0
    #0 0x561b8793a3e1 in main /tmp/c0/oops.c:8
...
SUMMARY: AddressSanitizer: stack-buffer-overflow /tmp/c0/oops.c:8 in main
```

UBSan names the exact problem (index 3 of a 3-element array) and ASan stops the program at line 8, the read inside the loop. Change `<=` to `<` and it prints `total 247`. [Debugging and sanitizers](/c-reference/debugging-and-sanitizers) explains every part of these reports.

## Set up VS Code

1. Install **VS Code** and the **clangd** extension (by LLVM). It gives completion, errors as you type and go-to-definition. Microsoft's **C/C++** extension works too; don't enable both IntelliSense engines at once.
2. For multi-file projects, clangd reads `compile_commands.json`. CMake writes it with `-DCMAKE_EXPORT_COMPILE_COMMANDS=ON`; for a Makefile, `bear -- make` creates it.
3. To debug, install **CodeLLDB** (macOS and Linux) or use the C/C++ extension's gdb support, then set a breakpoint by clicking left of a line number and press F5.

A `.clangd` file in the project folder sets the flags clangd uses for loose files:

```yaml
CompileFlags:
  Add: [-std=c17, -Wall, -Wextra]
```

## Debug from the terminal

```bash
cc -std=c17 -Wall -Wextra -g -O0 hello.c -o hello
gdb ./hello            # lldb ./hello on macOS
```

```text
(gdb) break main
(gdb) run Ada
(gdb) next
(gdb) print name
$1 = 0x7fffffffe3a1 "Ada"
(gdb) continue
```

The table of commands is in [debugging and sanitizers](/c-reference/debugging-and-sanitizers).

## Practice

**1.** Change `hello.c` so it greets every argument: `./hello Ada Linus` prints two lines.

:::solution
```c
#include <stdio.h>

int main(int argc, char **argv) {
    if (argc < 2) {
        printf("hello, world\n");
        return 0;
    }
    for (int i = 1; i < argc; i++)
        printf("hello, %s\n", argv[i]);
    return 0;
}
```
:::

**2.** Make the program exit with code `2` and print `usage: hello NAME...` to **stderr** when given no arguments. How do you check the exit code?

:::hint
`fprintf(stderr, ...)` writes to standard error. `return 2;` from `main` sets the exit code; `echo $?` shows it.
:::

**3.** Why does `printf("%d\n", 3.5);` print a strange number instead of `3`, and what tells you about it?

:::answer
`printf` takes its extra arguments without type checking at run time: it trusts the format. `%d` reads an `int`, but a `double` was passed (in a different register on most systems), so it prints whatever happens to be there. `-Wall` warns: "format '%d' expects argument of type 'int', but argument 2 has type 'double'". Use `%f`, or convert with `(int)3.5`.
:::

## Quick reference

| Need | Command |
|---|---|
| Build while learning | `cc -std=c17 -Wall -Wextra -g -fsanitize=address,undefined app.c -o app` |
| Build to share | `cc -std=c17 -Wall -Wextra -O2 app.c -o app` |
| Run | `./app args` |
| See the exit code | `echo $?` |
| Debugger | `gdb ./app` (Linux), `lldb ./app` (macOS) |
| Leak check without rebuilding | `valgrind --leak-check=full ./app` (Linux) |
| Which compiler and version | `cc --version` |

## Self-check

**Q1.** What are the three steps between `hello.c` and the program `hello`?

:::answer
Preprocessing (expanding `#include` and macros), compiling (C to machine code in an object file), and linking (joining object files and libraries such as the C library into one program).
:::

**Q2.** A program with an out-of-bounds read printed the right answer. Is it correct?

:::answer
No. Reading past an array is undefined behaviour: it may give the right answer today and crash or leak data tomorrow, or with another compiler or optimisation level. That is why every build while developing uses the sanitizers.
:::

**Q3.** Why pass `-std=c17` when your compiler might default to something newer?

:::answer
So the code means the same thing on every compiler and version. GCC 15 and later default to C23, older ones to C17, and Apple clang to its own default; naming the standard makes builds repeatable.
:::
