---
title: A tour of the standard library
group: Standard library
summary: Every standard C header grouped by job, with the functions in each that you'll actually use, plus what C doesn't include.
---
The C standard library is small. Everything below is available with any compiler, on every platform.

## By job

| Job | Header | Start with |
|---|---|---|
| input and output, files | `<stdio.h>` | `printf`, `fprintf`, `snprintf`, `fopen`, `fgets`, `fread`, `fwrite`, `fclose`, `perror` |
| memory, conversions, process | `<stdlib.h>` | `malloc`, `calloc`, `realloc`, `free`, `strtol`, `strtod`, `qsort`, `bsearch`, `exit`, `getenv`, `abs` |
| strings and raw memory | `<string.h>` | `strlen`, `strcmp`, `strchr`, `strstr`, `memcpy`, `memmove`, `memset`, `memcmp` |
| characters | `<ctype.h>` | `isdigit`, `isalpha`, `isspace`, `tolower`, `toupper` |
| exact-size integers | `<stdint.h>`, `<inttypes.h>` | `uint8_t`…`int64_t`, `SIZE_MAX`, `PRIu64` |
| booleans | `<stdbool.h>` | `bool`, `true`, `false` (keywords in C23) |
| sizes and `NULL` | `<stddef.h>` | `size_t`, `ptrdiff_t`, `NULL`, `offsetof` |
| limits | `<limits.h>`, `<float.h>` | `INT_MAX`, `CHAR_BIT`, `DBL_EPSILON` |
| errors | `<errno.h>` | `errno`, `ENOENT`, `EINVAL` |
| assertions | `<assert.h>` | `assert`, `static_assert` |
| maths | `<math.h>` | `sqrt`, `pow`, `fabs`, `floor`, `round`, `sin`, `log` (link with `-lm` on Linux) |
| time and dates | `<time.h>` | `time`, `clock`, `localtime`, `gmtime`, `strftime`, `difftime`, `timespec_get` |
| variable arguments | `<stdarg.h>` | `va_list`, `va_start`, `va_arg`, `va_end` |
| signals | `<signal.h>` | `signal`, `raise`, `SIGINT` |
| jumps | `<setjmp.h>` | `setjmp`, `longjmp` (rarely a good idea) |
| locale | `<locale.h>` | `setlocale` |
| atomics (C11) | `<stdatomic.h>` | `atomic_int`, `atomic_fetch_add` |
| threads (C11, optional) | `<threads.h>` | `thrd_create`, `mtx_lock` (on Linux and macOS most code uses POSIX `pthread.h`) |
| bit utilities (C23) | `<stdbit.h>` | `stdc_count_ones`, `stdc_leading_zeros` |
| checked arithmetic (C23) | `<stdckdint.h>` | `ckd_add`, `ckd_sub`, `ckd_mul` |

## Time

```c
#define _POSIX_C_SOURCE 200809L   // for gmtime_r, which is POSIX, not standard C
#include <stdio.h>
#include <time.h>

int main(void) {
    time_t now = time(NULL);                        // seconds since 1970-01-01 UTC
    struct tm utc;
    gmtime_r(&now, &utc);                           // POSIX; gmtime_s on Windows
    char stamp[32];
    strftime(stamp, sizeof stamp, "%Y-%m-%dT%H:%M:%SZ", &utc);
    printf("%s\n", stamp);

    clock_t start = clock();                        // CPU time used by this program
    volatile double x = 0;
    for (int i = 0; i < 10000000; i++) x += i;
    printf("%.3f s of CPU\n", (double)(clock() - start) / CLOCKS_PER_SEC);
    return 0;
}
```

> [!NOTE]
> With a strict `-std=c17`, the headers hide POSIX extras such as `gmtime_r`, `getline` and `strdup`. Define `_POSIX_C_SOURCE` before the first `#include` (or compile with `-std=gnu17`) to get them.

## Sorting and searching

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int cmp_str(const void *a, const void *b) {
    return strcmp(*(const char *const *)a, *(const char *const *)b);
}

int main(void) {
    const char *names[] = {"linus", "ada", "grace", "ken"};
    size_t n = sizeof names / sizeof names[0];
    qsort(names, n, sizeof names[0], cmp_str);
    for (size_t i = 0; i < n; i++) printf("%s ", names[i]);
    const char *key = "grace";
    const char **hit = bsearch(&key, names, n, sizeof names[0], cmp_str);
    printf("\nfound at %td\n", hit ? hit - names : -1);
    return 0;
}
```

## Random numbers

`rand()` is fine for games and simulations, but it's weak and **never** suitable for passwords, tokens or keys. For those, ask the operating system: `getrandom()` on Linux, `arc4random_buf()` on macOS and the BSDs, `BCryptGenRandom` on Windows.

## What isn't in the standard library

No hash tables, dynamic arrays, linked lists, regular expressions, networking, directories, threads (portably), JSON or Unicode handling. You write them (the C track builds a hash table and a growable string), use POSIX (`regex.h`, sockets, `dirent.h`), or pick a library: **SQLite** (a database in one C file), **libcurl** (HTTP), **cJSON**, **zlib**, **OpenSSL** / **libsodium** (cryptography; never write your own).
