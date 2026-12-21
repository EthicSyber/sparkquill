---
title: Types and variables
group: Language
summary: Integer and floating types and their real sizes, stdint.h exact-width types, char and bool, const, storage duration and scope, initialisation, and the integer promotion rules that cause surprising bugs.
---
## Integer types

The standard gives **minimum** sizes; the real ones depend on the platform. On every 64-bit desktop today (Linux, macOS, Windows):

| Type | Typical size | Notes |
|---|---|---|
| `char` | 1 byte | may be signed or unsigned, depending on the platform |
| `signed char` / `unsigned char` | 1 byte | use `unsigned char` (or `uint8_t`) for raw bytes |
| `short` | 2 bytes | |
| `int` | 4 bytes | the default integer |
| `long` | **8** on Linux and macOS, **4** on Windows | the one that differs |
| `long long` | 8 bytes | |
| `size_t` | 8 bytes (64-bit) | unsigned; sizes and indexes |
| `ptrdiff_t` | 8 bytes (64-bit) | signed difference between two pointers |

When the exact width matters (file formats, network protocols, hashing), use `<stdint.h>`:

```c
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>

int main(void) {
    int8_t   a = -128;          // exactly 8 bits, signed
    uint16_t port = 8080;
    int32_t  delta = -40000;
    uint64_t bytes = 18446744073709551615u;  // UINT64_MAX
    printf("%" PRId8 " %" PRIu16 " %" PRId32 " %" PRIu64 "\n", a, port, delta, bytes);
    printf("int is %zu bytes, long is %zu, pointers are %zu\n", sizeof(int), sizeof(long), sizeof(void *));
    return 0;
}
```

Limits are in `<limits.h>` (`INT_MAX`, `LONG_MIN`, `CHAR_BIT`) and `<stdint.h>` (`INT32_MAX`, `SIZE_MAX`).

## Floating point

| Type | Size | Precision |
|---|---|---|
| `float` | 4 bytes | about 7 decimal digits |
| `double` | 8 bytes | about 15–16 digits; the default (`3.14` is a `double`) |
| `long double` | 8–16 bytes | platform-dependent |

```c
double a = 0.1 + 0.2;
printf("%.17f %d\n", a, a == 0.3);          // 0.30000000000000004 0
printf("%d\n", fabs(a - 0.3) < 1e-9);         // compare with a tolerance: 1
```

Never store money in floating point; use integer cents.

## char and bool

A `char` is a small integer that holds one byte, and character literals are just numbers:

```c
char c = 'A';
printf("%c %d %c\n", c, c, c + 2);   // A 65 C
printf("%d\n", '7' - '0');           // 7: digit character to its value
bool ready = true;                   // <stdbool.h> before C23; a keyword in C23
printf("%d\n", ready);               // 1
```

In C, **any** scalar can be a condition: `0`, `0.0` and `NULL` are false, everything else is true.

## Declarations and initialisation

```c
int count = 0;                  // always initialise: reading an uninitialised local is undefined
int a = 1, b = 2;
const int max_retries = 3;      // can't be assigned through this name
int grid[3][4] = {0};           // every element zero
static int calls;               // static storage: starts at zero automatically
```

| Where declared | Storage | Initial value if you don't give one |
|---|---|---|
| inside a function | automatic (stack): until the block ends | **garbage** (indeterminate) |
| inside a function, `static` | the whole program run | zero |
| outside any function | the whole program run | zero |
| from `malloc` | until `free` | garbage (`calloc` gives zeros) |

## Scope and linkage

```c
static int file_private = 0;    // visible only in this .c file
int shared_counter = 0;         // visible to other files that declare: extern int shared_counter;

void tick(void) {
    static int times = 0;       // keeps its value between calls
    times++;
    shared_counter++;
    file_private = times;
}
```

Make file-level functions and variables `static` unless another file needs them. It's the closest thing C has to "private".

## Integer conversions: where the bugs hide

C converts integers silently, by these rules:

- **Integer promotion**: `char` and `short` become `int` in arithmetic.
- **Usual arithmetic conversions**: when two operands differ, the "smaller" is converted; and if one is **unsigned** and the other signed of the same rank, the signed one becomes unsigned.

```c
int balance = -1;
unsigned int limit = 10;
if (balance < limit) {
    puts("expected");
} else {
    puts("surprise: -1 became 4294967295");  // this one prints
}

size_t len = 0;
for (size_t i = len - 1; i < len; i--) { }    // len - 1 wraps to SIZE_MAX: the loop never runs
```

`-Wall -Wextra` warns about the first one ("comparison of integer expressions of different signedness"). Fix it by making both sides the same type.

> [!PITFALL]
> **Signed** overflow (`INT_MAX + 1`) is undefined behaviour; **unsigned** overflow wraps around by definition. Check before you add: `if (a > INT_MAX - b) { /* would overflow */ }`. C23 adds `ckd_add`, `ckd_sub` and `ckd_mul` in `<stdckdint.h>` that do it for you.
