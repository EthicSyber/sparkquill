---
title: string.h in practice
group: Standard library
summary: Comparing, searching, copying and joining strings safely, splitting with strtok_r and strsep, trimming, and the mem functions for raw bytes.
---
## Comparing

```c
const char *a = "apple", *b = "apricot";
printf("%d\n", strcmp(a, b) < 0);          // 1: "apple" sorts first
printf("%d\n", strncmp(a, b, 2) == 0);     // 1: same first two characters
printf("%d\n", a == b);                    // 0: == compares addresses, not text
```

POSIX `strcasecmp` (in `<strings.h>`) compares ignoring ASCII case.

## Searching

```c
const char *line = "Failed password for root from 203.0.113.9 port 22";
const char *from = strstr(line, " from ");     // pointer into line, or NULL
if (from) {
    const char *ip = from + 6;
    size_t len = strcspn(ip, " ");             // length up to the next space
    printf("ip = %.*s\n", (int)len, ip);       // print exactly len chars: 203.0.113.9
}
printf("%td\n", strchr(line, 'p') - line);     // index of the first 'p': 7
printf("%zu\n", strspn("   indent", " "));     // 3 leading spaces
```

`%.*s` prints part of a string without copying it: handy with `strcspn`.

## Copying and joining, safely

| Avoid | Because | Use |
|---|---|---|
| `strcpy(dst, src)` | no size: overflows | `snprintf(dst, size, "%s", src)` |
| `strcat(dst, src)` | no size: overflows | track the length and `snprintf` at the end |
| `strncpy(dst, src, n)` | leaves no `'\0'` when `src` is long; pads with zeros | `snprintf` |
| `sprintf(buf, …)` | no size | `snprintf(buf, sizeof buf, …)` |
| `gets(buf)` | no size (removed in C11) | `fgets(buf, sizeof buf, stdin)` |

Joining several pieces into one buffer:

```c
char out[32];
size_t used = 0;
const char *parts[] = {"alpha", "beta", "gamma", "delta", "epsilon"};
for (size_t i = 0; i < 5; i++) {
    int n = snprintf(out + used, sizeof out - used, "%s%s", i ? "," : "", parts[i]);
    if (n < 0 || (size_t)n >= sizeof out - used) { puts("(truncated)"); break; }
    used += (size_t)n;
}
printf("%s\n", out);
```

## Splitting

`strtok` keeps hidden state between calls (so it's not safe with threads or nested loops). Use POSIX `strtok_r`, which keeps the state in a variable you pass:

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <string.h>

int main(void) {
    char csv[] = "name,role,,team";      // strtok_r writes '\0' into the string: it must be modifiable
    char *save = NULL;
    for (char *tok = strtok_r(csv, ",", &save); tok; tok = strtok_r(NULL, ",", &save)) {
        printf("[%s] ", tok);            // [name] [role] [team]: empty fields are skipped
    }
    puts("");
    return 0;
}
```

When empty fields matter (CSV), use `strsep` (BSD, glibc and macOS) or find each comma with `strchr`.

## Trimming whitespace

```c
#include <ctype.h>
#include <stdio.h>
#include <string.h>

/* Trims in place; returns a pointer into s. */
static char *trim(char *s) {
    while (isspace((unsigned char)*s)) s++;
    char *end = s + strlen(s);
    while (end > s && isspace((unsigned char)end[-1])) end--;
    *end = '\0';
    return s;
}

int main(void) {
    char raw[] = "  \t ssh-ed25519 AAAA… ada@laptop \n";
    printf("[%s]\n", trim(raw));
    return 0;
}
```

## Raw bytes: the mem functions

| Function | Does |
|---|---|
| `memcpy(dst, src, n)` | copy `n` bytes; must not overlap |
| `memmove(dst, src, n)` | copy `n` bytes; may overlap |
| `memset(p, byte, n)` | fill |
| `memcmp(a, b, n)` | compare bytes (**not** constant-time: don't compare secrets with it) |
| `memchr(p, byte, n)` | find a byte |

Comparing passwords, tokens or MACs needs a constant-time comparison so timing doesn't leak how many bytes matched:

```c
#include <stddef.h>

int equal_ct(const unsigned char *a, const unsigned char *b, size_t n) {
    unsigned char diff = 0;
    for (size_t i = 0; i < n; i++) diff |= (unsigned char)(a[i] ^ b[i]);
    return diff == 0;
}
```

(libsodium's `sodium_memcmp` and OpenSSL's `CRYPTO_memcmp` do this for you.)
