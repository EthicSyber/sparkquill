---
title: Arrays and strings
group: Language
summary: Arrays and their lengths, multi-dimensional arrays, array decay, C strings and the null terminator, safe string functions, and parsing numbers from text.
---
## Arrays

```c
int scores[5] = {90, 72, 88};          // the rest are 0
int zeros[100] = {0};                  // all zero
int days[] = {31, 28, 31, 30};         // length 4, worked out by the compiler
int sparse[10] = {[2] = 5, [9] = 1};   // designated initialisers (C99)
size_t n = sizeof days / sizeof days[0];
printf("%zu %d %d\n", n, scores[4], sparse[2]);
```

- Indexes run from `0` to `length - 1`. **Nothing checks the bounds**: `scores[5]` reads or writes whatever is next in memory.
- The `sizeof a / sizeof a[0]` trick only works where the real array is in scope. Inside a function that received it as a parameter, `sizeof` gives the size of a pointer.

A common macro:

```c
#define COUNT_OF(a) (sizeof(a) / sizeof((a)[0]))
```

## Arrays decay to pointers

When you pass an array to a function, it **decays** into a pointer to its first element. The length is lost, so pass it too:

```c
#include <stdio.h>

static long sum(const int *values, size_t count) {   // same as (const int values[], size_t count)
    long total = 0;
    for (size_t i = 0; i < count; i++) total += values[i];
    return total;
}

int main(void) {
    int data[] = {3, 1, 4, 1, 5, 9};
    printf("%ld %ld\n", sum(data, 6), sum(data + 2, 3)); // 23, and 10 for {4, 1, 5}
    return 0;
}
```

## Two dimensions

```c
int grid[3][4] = {
    {1, 2, 3, 4},
    {5, 6, 7, 8},
    {9, 10, 11, 12},
};
for (int r = 0; r < 3; r++) {
    for (int c = 0; c < 4; c++) printf("%3d", grid[r][c]);
    puts("");
}
```

Rows are stored one after another in memory ("row-major"), so looping over the last index in the inner loop is the cache-friendly order.

## Strings are char arrays

A C string is a sequence of `char` ending with a **null terminator**, `'\0'`. A string literal `"cat"` is 4 bytes: `'c' 'a' 't' '\0'`.

```c
char name[] = "cat";        // a modifiable array of 4 chars
const char *lit = "dog";    // points at a read-only literal: never write through it
printf("%zu %zu\n", sizeof name, strlen(name)); // 4 3
name[0] = 'b';
printf("%s %s\n", name, lit);                    // bat dog
```

> [!WARNING]
> Writing to a string literal (`char *s = "dog"; s[0] = 'f';`) is undefined behaviour and usually crashes. Point at literals with `const char *`, and the compiler will stop you.

## string.h essentials

| Function | Does | Watch out |
|---|---|---|
| `strlen(s)` | length, not counting `'\0'` | walks the whole string each call |
| `strcmp(a, b)` | `0` if equal, `<0` / `>0` for order | never compare strings with `==` (that compares addresses) |
| `strncmp(a, b, n)` | compare at most `n` chars | handy for prefixes |
| `strchr(s, c)` / `strrchr` | first / last `c`, or `NULL` | |
| `strstr(hay, needle)` | first substring, or `NULL` | |
| `strcpy(dst, src)` | copy | **no size check: avoid** |
| `strncpy(dst, src, n)` | copy at most `n` | doesn't always add `'\0'`: avoid |
| `snprintf(dst, size, "%s", src)` | safe copy, format and concatenate | returns the length it **wanted** |
| `memcpy(dst, src, n)` | copy `n` bytes | regions must not overlap (`memmove` if they might) |
| `memset(p, 0, n)` | fill bytes | |
| `strtok(s, delims)` | split in place | modifies `s`, not thread-safe: prefer `strtok_r` (POSIX) |

More on [the string.h page](/c-reference/string-functions).

## Building strings safely

```c
char path[64];
const char *dir = "/var/log", *file = "auth.log";
int n = snprintf(path, sizeof path, "%s/%s", dir, file);
if (n < 0 || (size_t)n >= sizeof path) {
    fprintf(stderr, "path too long\n");
    return 1;
}
printf("%s\n", path);
```

`snprintf` never writes past `size` bytes and always ends with `'\0'`. Compare its return value with the buffer size to detect truncation.

## Reading a line

```c
char line[128];
if (fgets(line, sizeof line, stdin) != NULL) {
    line[strcspn(line, "\n")] = '\0';    // remove the newline, if there is one
    printf("[%s]\n", line);
}
```

`fgets` stops at a newline or when the buffer is full, and always adds `'\0'`. If the line was longer than the buffer, the rest stays waiting for the next call. (Never use `gets`: it has no size and was removed from C11.) For lines of any length, POSIX `getline` allocates for you; see [stdio and files](/c-reference/stdio-and-files).

## Text to numbers

```c
char *end;
errno = 0;
long n = strtol("  42abc", &end, 10);     // 42; end points at "abc"
double d = strtod("3.5e2", NULL);         // 350.0
unsigned long hex = strtoul("ff", NULL, 16);
printf("%ld [%s] %.1f %lu\n", n, end, d, hex);
```

Use the `strto*` functions and check `errno` and `end`; `atoi` can't report errors at all (`atoi("hello")` is just `0`).

## Characters: ctype.h

`isdigit`, `isalpha`, `isalnum`, `isspace`, `isupper`, `tolower`, `toupper`. Pass an `unsigned char` value: `isdigit((unsigned char)c)`. A negative `char` (a byte above 127 where `char` is signed) is undefined behaviour for these functions.
