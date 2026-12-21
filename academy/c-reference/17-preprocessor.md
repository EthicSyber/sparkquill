---
title: The preprocessor
group: Language
summary: include, define and macros (with their traps), conditional compilation, predefined macros, static_assert, and when to use const, enum or inline functions instead.
---
The preprocessor runs **before** the compiler and works on text: it pastes in headers, replaces macros, and drops code that's switched off. `gcc -E file.c` shows its output.

## #include

```c
// app.c
#include <stdio.h>      // angle brackets: system and library headers
#include "config.h"     // quotes: your project's headers, searched next to this file first
```

`#include` literally pastes the file's text in place. That's why headers need [include guards](/c-reference/headers-and-multiple-files).

## Object-like macros

```c
#define BUFFER_SIZE 4096
#define APP_NAME "logwatch"

char buf[BUFFER_SIZE];
```

For typed constants, prefer `enum { BUFFER_SIZE = 4096 };` or (in C23) `constexpr int BUFFER_SIZE = 4096;`: they have a type, obey scope, and show up in the debugger. Macros are still the way to size arrays at file scope in C17 and to configure a build (`-DDEBUG`).

## Function-like macros and their traps

```c
#define SQUARE_BAD(x) x * x
#define SQUARE(x) ((x) * (x))
#define MAX(a, b) ((a) > (b) ? (a) : (b))

printf("%d\n", SQUARE_BAD(1 + 2));   // 1 + 2 * 1 + 2 = 5, not 9
printf("%d\n", SQUARE(1 + 2));       // 9
int i = 3;
printf("%d\n", MAX(i++, 0));         // i++ runs twice: prints 4, and i ends as 5
printf("%d\n", i);
```

Rules for macros: parenthesise every parameter and the whole body, never pass arguments with side effects, and prefer a `static inline` function whenever one works:

```c
static inline int max_int(int a, int b) { return a > b ? a : b; }   // type-checked, evaluates once
```

Multi-statement macros go inside `do { … } while (0)` so they act like a single statement after an `if`:

```c
#define LOG_ERR(msg) do { fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, (msg)); } while (0)

if (1) LOG_ERR("disk full"); else puts("fine");
```

## Stringising and pasting

```c
#define STR(x) #x                 // turns a token into a string
#define CAT(a, b) a##b            // glues two tokens together

int CAT(port_, http) = 80;        // declares port_http
printf("%s = %d\n", STR(port_http), port_http);
```

## Conditional compilation

```c
#if defined(_WIN32)
    #define PATH_SEP '\\'
#else
    #define PATH_SEP '/'
#endif

#ifdef DEBUG
    #define DBG(...) fprintf(stderr, __VA_ARGS__)
#else
    #define DBG(...) ((void)0)
#endif

int main(void) {
    DBG("starting, separator %c\n", PATH_SEP);   // build with -DDEBUG to see it
    return 0;
}
```

| Common predefined macro | Means |
|---|---|
| `__FILE__`, `__LINE__`, `__func__` | where you are (`__func__` is technically a variable) |
| `__DATE__`, `__TIME__` | when it was compiled |
| `__STDC_VERSION__` | the C standard in use (`201710L` for C17) |
| `_WIN32`, `__linux__`, `__APPLE__` | the target operating system |
| `__GNUC__`, `__clang__`, `_MSC_VER` | the compiler |
| `NDEBUG` | if defined, `assert` does nothing (release builds) |

## Checks at compile time and run time

```c
#include <assert.h>
#include <stdint.h>

static_assert(sizeof(uint32_t) == 4, "uint32_t must be 4 bytes");   // C11 (_Static_assert); C23 keyword

int divide(int a, int b) {
    assert(b != 0 && "callers must not pass zero");   // checked at run time, unless NDEBUG
    return a / b;
}
```

`assert` is for **bugs**: conditions that can only fail if the code is wrong. Don't use it to check user input, because release builds usually define `NDEBUG` and remove it.

## X-macros: one list, many uses

```c
#include <stdio.h>

#define COLORS(X) X(RED) X(GREEN) X(BLUE)

#define AS_ENUM(name) COLOR_##name,
#define AS_STRING(name) #name,

enum color { COLORS(AS_ENUM) COLOR_COUNT };
static const char *color_names[] = { COLORS(AS_STRING) };

int main(void) {
    for (int c = 0; c < COLOR_COUNT; c++) printf("%d %s\n", c, color_names[c]);
    return 0;
}
```

The enum and the name table can never get out of step, because both are generated from `COLORS`.
