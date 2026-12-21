---
title: "Optional: C next to C#, Python and Rust"
group: Start here
summary: An optional side-by-side map for readers who already know C#, Python or Rust, plus what C leaves up to you and the habits that keep C code safe.
---
This page is optional. Nothing else on this shelf or in the [C track](/tracks/c-foundations) assumes you know another language. If you already know C#, Python or Rust, the table maps those ideas to C; the sections after it matter to everyone.

C is small: a handful of types, functions, pointers and structs. What makes it hard is what it **doesn't** do for you.

## Side by side

| Idea | C# | Python | Rust | C |
|---|---|---|---|---|
| string | `string` | `str` | `String` / `&str` | `char` array ending in `'\0'` |
| list | `List<T>` | `list` | `Vec<T>` | an array, or a pointer + length you manage |
| dictionary | `Dictionary` | `dict` | `HashMap` | none: write one or use a library |
| null | `null` | `None` | `Option` | `NULL` (and nothing stops you using it) |
| errors | exceptions | exceptions | `Result` | return codes and `errno` |
| memory | GC | GC | ownership | `malloc` and `free`, by hand |
| bounds checks | yes | yes | yes | **no** |
| objects | classes | classes | structs + traits | structs + functions |
| generics | yes | duck typing | yes | `void *` and macros |
| package manager | NuGet | pip | Cargo | none built in (system packages, vcpkg, Conan) |
| build | `dotnet build` | none | `cargo build` | a compiler call, Make or CMake |
| modules | namespaces | modules | modules | `#include` text and the linker |

## What C leaves to you

**1. Memory.** You allocate with `malloc` and free with `free`, exactly once each. Forget and you leak; free twice or use after freeing and you corrupt memory. Decide, for every pointer, **who owns it** (who will free it), and write that in a comment. If you know Rust, you already know the rules; in C nobody checks them.

**2. Bounds.** `a[10]` on a 10-element array reads whatever is next in memory. There's no exception and often no crash, just wrong data or a security hole. Always pass a length with an array.

**3. Strings.** A string is bytes ending at the first `'\0'`. `strlen` walks until it finds one. Lose the terminator and everything that reads the string runs off the end.

```c
const char *user = getenv("USER");             // any length, decided at run time
if (user == NULL) user = "?";
char word[4];
int needed = snprintf(word, sizeof word, "%s", user); // safe: copies at most 3 chars and the '\0'
if (needed >= (int)sizeof word) {
    printf("truncated to \"%s\" (needed %d bytes)\n", word, needed + 1);
}
```

**4. Errors.** Functions report failure through their return value (`NULL`, `-1`, `EOF`), often with details in `errno`. Nothing forces you to check. **Check every call that can fail.**

```c
FILE *f = fopen("/no/such/file", "r");
if (f == NULL) {
    perror("fopen");   // prints "fopen: No such file or directory"
    return 1;
}
fclose(f);
```

**5. Undefined behaviour.** Some mistakes (signed overflow, reading uninitialised variables, out-of-bounds access) don't have a defined result at all, and the optimiser assumes they never happen. See [undefined behaviour](/c-reference/undefined-behavior).

## What you gain

- **Control**: you decide exactly how data is laid out in memory, which is why operating systems, databases, interpreters (CPython is C), and embedded firmware are written in C.
- **Reach**: every language can call C, and C runs on everything from microcontrollers to supercomputers.
- **Understanding**: pointers, the stack and the heap are what every higher-level language is built on. After C, a `NullReferenceException` or a Rust borrow error makes much more sense.

## Habits that keep C safe

| Habit | Why |
|---|---|
| compile with `-Wall -Wextra`, and test with `-fsanitize=address,undefined` | catches most mistakes the moment they happen |
| pass `(pointer, length)` pairs, never a bare array | the callee can check bounds |
| `snprintf`, `fgets`, `strnlen` instead of `sprintf`, `gets`, `strcpy` | they take a size |
| check every `malloc`, `fopen`, `read`… | failures are silent otherwise |
| one owner per allocation; set pointers to `NULL` after `free` | avoids double frees and use-after-free |
| initialise every variable | uninitialised reads are undefined behaviour |
| `size_t` for sizes, `<stdint.h>` types for exact widths | avoids sign and overflow surprises |
| keep functions small and `static` unless shared | smaller surface, easier to reason about |

See [secure C](/c-reference/secure-c) for the bugs attackers look for first.
