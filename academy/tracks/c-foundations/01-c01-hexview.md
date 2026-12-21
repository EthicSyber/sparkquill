---
title: "C1: hexview, a hex viewer"
group: "Part 1: First tools"
summary: Build hexview, a hexdump-style viewer for any file, and learn bytes and unsigned char, printf formats, binary files, fread, command-line arguments, strtoll and exit codes.
labs: [bash-basics]
---
## What you'll build

`hexview` shows the raw bytes of any file, the way `hexdump -C` and `xxd` do. It's the tool you reach for to look inside a binary, check a file's magic number, or see what a "text" file really contains.

```text
$ hexview sample.bin
00000000  48 65 6c 6c 6f 2c 20 43  21 0a 00 01 02 ff 7f 20  |Hello, C!...... |
00000010  47 49 46 38 39 61 20 61  6e 64 20 6d 6f 72 65 20  |GIF89a and more |
00000020  74 65 78 74 20 68 65 72  65                       |text here|
$ hexview -s 0x10 -n 8 sample.bin
00000010  47 49 46 38 39 61 20 61                           |GIF89a a|
$ printf 'abc' | hexview
00000000  61 62 63                                          |abc|
```

Each line shows the **offset** (position in the file, in hex), up to 16 bytes in hex with a gap after the eighth, and the same bytes as characters, with a `.` for anything that isn't printable. The output matches `hexdump -C` byte for byte.

## What you'll learn

- Bytes, `unsigned char`, and why plain `char` is the wrong type for raw data
- `printf` formats: `%02x`, `%08llx`, field widths and padding
- Opening files in binary mode and reading blocks with `fread`
- Building a string piece by piece with `snprintf` without overflowing
- Parsing arguments by hand, and numbers safely with `strtoll`
- Exit codes and error messages that scripts can rely on

## Step 1: bytes and hex

A **byte** is 8 bits: a number from 0 to 255. Hex (base 16) writes each byte as exactly two digits, `00` to `ff`, which is why every hex tool uses it. In C, the type for a raw byte is `unsigned char`.

```c
#include <stdio.h>

int main(void) {
    unsigned char bytes[] = {72, 105, 0, 255, 0x7f};
    for (size_t i = 0; i < sizeof bytes; i++)
        printf("%02x ", bytes[i]);
    putchar('\n');
    return 0;
}
```

```text
48 69 00 ff 7f
```

`%x` prints in hex, the `2` is the minimum width, and the `0` pads with zeros, so `0` prints as `00`. See the [printf table](/c-reference/stdio-and-files) for every format.

> [!PITFALL]
> Don't use plain `char` for bytes. Whether `char` is signed depends on the platform: on x86 it is, so byte `0xff` reads as `-1`, prints as `ffffffff` with `%x`, and breaks comparisons such as `b >= 0x20`. `unsigned char` is always 0 to 255.

## Step 2: read a file in blocks

`fread` reads a block of bytes from a stream and returns how many it actually got. Open in **binary** mode (`"rb"`) so Windows doesn't translate line endings; on Linux and macOS the `b` changes nothing but documents intent.

```c
#include <stdio.h>

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "usage: %s FILE\n", argv[0]);
        return 2;
    }
    FILE *f = fopen(argv[1], "rb");
    if (f == NULL) {
        perror(argv[1]);
        return 1;
    }
    unsigned char buf[16];
    size_t got;
    long long offset = 0;
    while ((got = fread(buf, 1, sizeof buf, f)) > 0) {
        printf("%08llx ", (unsigned long long)offset);
        for (size_t i = 0; i < got; i++) printf(" %02x", buf[i]);
        putchar('\n');
        offset += (long long)got;
    }
    fclose(f);
    return 0;
}
```

`fread(buf, 1, sizeof buf, f)` asks for up to 16 items of 1 byte each. The last block of a file is usually shorter, so always use the returned count, never `sizeof buf`. When it returns 0, the file has ended or an error happened; `ferror(f)` tells them apart.

## Step 3: the ASCII column

Bytes from `0x20` (space) to `0x7e` (`~`) are printable ASCII. Everything else (control characters like newline, and bytes 128 and above) prints as `.`:

```c
#include <stdio.h>

static char shown(unsigned char b) {
    return (b >= 0x20 && b < 0x7f) ? (char)b : '.';
}

int main(void) {
    const unsigned char data[] = "Hi!\n\x01\xff";
    for (size_t i = 0; i < sizeof data - 1; i++) putchar(shown(data[i]));
    putchar('\n');
    return 0;
}
```

```text
Hi!...
```

`isprint` from `ctype.h` does a similar check, but its answer depends on the **locale**, so a byte like `0xe9` may count as printable in some settings. A fixed range makes the output the same everywhere.

## Step 4: format a line into a buffer

Printing piece by piece works, but building each line in a buffer first makes the logic testable and lets you pad short lines. `snprintf` writes at most `size` bytes, always adds the terminating `'\0'`, and returns how many characters it **wanted** to write, so you can track your position:

```c
#include <stdio.h>

int main(void) {
    char line[64];
    size_t used = 0;
    used += (size_t)snprintf(line + used, sizeof line - used, "%08x  ", 0x10u);
    used += (size_t)snprintf(line + used, sizeof line - used, "%02x ", 0x47u);
    printf("[%s] %zu characters\n", line, used);
    return 0;
}
```

```text
[00000010  47 ] 13 characters
```

`line + used` is a pointer to where the next piece goes (see [pointers](/c-reference/pointers)), and `sizeof line - used` is the room left. The full `format_line` in the project checks `used < size` before every write, so even a too-small buffer can't overflow. For a short last line it prints three spaces for each missing byte, which keeps the ASCII column lined up.

## Step 5: arguments and numbers

`hexview` takes `-s OFFSET`, `-n LENGTH` and `-w WIDTH`, then an optional file name. Loop over `argv` and look at each argument; options that take a value consume the next one with `i++`.

Converting text to a number safely takes more than `atoi`, which returns 0 for garbage and has undefined behaviour on overflow. `strtoll` reports everything:

```c
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

static bool parse_count(const char *text, long long *out) {
    if (text == NULL || *text == '\0' || *text == '-') return false;
    char *end;
    errno = 0;
    long long v = strtoll(text, &end, 0);     // base 0: "16", "0x10" and "020" all work
    if (errno != 0 || *end != '\0' || v < 0) return false;
    *out = v;
    return true;
}

int main(void) {
    const char *tests[] = {"16", "0x10", "12abc", "", "-5", "99999999999999999999"};
    for (size_t i = 0; i < sizeof tests / sizeof tests[0]; i++) {
        long long v = -1;
        bool ok = parse_count(tests[i], &v);
        printf("%-22s %s %lld\n", tests[i], ok ? "ok " : "bad", ok ? v : -1LL);
    }
    return 0;
}
```

```text
16                     ok  16
0x10                   ok  16
12abc                  bad -1
                       bad -1
-5                     bad -1
99999999999999999999   bad -1
```

The checks, in order: `errno` catches overflow (`ERANGE`), `*end != '\0'` catches trailing junk, and `end` equal to `text` (no digits at all) is covered because an empty string is rejected first and anything else without digits leaves junk at `*end`. The leading `-` check matters because `strtoll` happily parses negative numbers.

## Step 6: skipping and stopping

`-s` should jump ahead. `fseek(f, n, SEEK_SET)` moves straight there in a file, but standard input might be a **pipe**, where seeking fails. The fallback reads and throws bytes away:

```c
#include <limits.h>
#include <stdbool.h>
#include <stdio.h>

static bool skip_bytes(FILE *f, long long n) {
    if (n == 0) return true;
    if (n <= LONG_MAX && fseek(f, (long)n, SEEK_SET) == 0) return true;
    for (long long i = 0; i < n; i++)
        if (getc(f) == EOF) return false;
    return true;
}
```

For `-n`, ask `fread` for `min(width, bytes left)` each time and stop when nothing is left.

## Step 7: errors and exit codes

| Situation | Output | Exit code |
|---|---|---|
| Everything worked | the dump on stdout | `0` |
| File missing or unreadable | `hexview: NAME: reason` on stderr | `1` |
| Bad option or value | the problem and the usage, on stderr | `2` |

`strerror(errno)` turns the reason `fopen` failed into text such as "No such file or directory". Call it right after the failure, before anything else can change `errno` (see [errors and errno](/c-reference/errors-and-errno)).

## Practice

**1.** Add `-u` to print hex digits in uppercase (`4F` instead of `4f`).

:::hint
`%02X` prints uppercase hex. Pass a flag into `format_line` and pick the format string with `? :`.
:::

**2.** Write `shown` without a comparison chain, using `isprint`. Why does the solution cast to `unsigned char` first, and why might its output differ from `hexdump -C`?

:::answer
`isprint(b)` works, but the `ctype.h` functions need a value that fits in `unsigned char` (or `EOF`); a negative `char` is undefined behaviour, so cast `(unsigned char)c` when the input is `char`. Its result also depends on the locale: in a UTF-8 or Latin-1 locale some bytes above `0x7f` may count as printable, while `hexdump -C` always shows them as `.`.
:::

**3.** What is wrong with this loop, and when does it show?

```c
// does not compile cleanly: illustration only
char buf[16];
while (fread(buf, 1, 16, f) > 0)
    for (int i = 0; i < 16; i++) printf("%02x ", buf[i]);
```

:::solution
Two bugs. It ignores how many bytes `fread` returned, so the last, shorter block prints leftover bytes from the previous block (or uninitialised memory on the first). And `buf` is plain `char`, so on x86 a byte like `0xff` is `-1` and prints as `ffffffff`. Fix:

```c
FILE *f = stdin;                 // or any file opened with "rb"
unsigned char buf[16];
size_t got;
while ((got = fread(buf, 1, sizeof buf, f)) > 0)
    for (size_t i = 0; i < got; i++) printf("%02x ", buf[i]);
```
:::

## Project solution

> [!PROJECT]
> Build `hexview`:
> 1. `hexview FILE` prints the whole file in the `hexdump -C` layout shown above; with no file, or `-`, it reads standard input;
> 2. `-s OFFSET` skips bytes first (decimal or `0x` hex), working on pipes too, and offsets in the output count from the start of the input;
> 3. `-n LENGTH` stops after that many bytes, and `-w WIDTH` sets bytes per line (1 to 64);
> 4. a missing file prints `hexview: NAME: reason` and exits 1; a bad option prints the usage and exits 2;
> 5. it builds without warnings using `-Wall -Wextra -Wpedantic -Wshadow -Wconversion`, and passes `test.sh` under ASan and UBSan.

:::hint
Keep `main` short: `parse_args` fills a `struct options`, `skip_bytes` handles `-s`, and `format_line` builds one line. Size the line buffer from `MAX_WIDTH`: 10 for the offset, 3 per hex byte, 1 per character, plus a few for gaps and bars.
:::

:::solution Project solution
`hexview.c`:

```c
// hexview.c - show the bytes of a file in hex and ASCII
#include <errno.h>
#include <limits.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { EXIT_USAGE = 2, MAX_WIDTH = 64 };

struct options {
    long long skip;      // -s: bytes to skip first
    long long length;    // -n: bytes to show, -1 for all
    int width;           // -w: bytes per line
    const char *path;    // NULL or "-" means standard input
};

static void usage(FILE *out) {
    fputs("usage: hexview [-s OFFSET] [-n LENGTH] [-w WIDTH] [FILE]\n"
          "Show FILE (or standard input) as hex and ASCII.\n\n"
          "  -s OFFSET  skip OFFSET bytes first (0x prefix for hex)\n"
          "  -n LENGTH  stop after LENGTH bytes\n"
          "  -w WIDTH   bytes per line, 1-64 (default 16)\n", out);
}

/* Parses a whole non-negative number (decimal, or hex with 0x). Returns false if text isn't one. */
static bool parse_count(const char *text, long long *out) {
    if (text == NULL || *text == '\0' || *text == '-') return false;
    char *end;
    errno = 0;
    long long v = strtoll(text, &end, 0);
    if (errno != 0 || *end != '\0' || v < 0) return false;
    *out = v;
    return true;
}

/* Formats one line of output into buf: offset, hex bytes, then the printable characters. */
static void format_line(char *buf, size_t size, long long offset,
                        const unsigned char *bytes, size_t n, int width) {
    size_t used = (size_t)snprintf(buf, size, "%08llx  ", (unsigned long long)offset);
    for (int i = 0; i < width && used < size; i++) {
        if ((size_t)i < n)
            used += (size_t)snprintf(buf + used, size - used, "%02x ", bytes[i]);
        else
            used += (size_t)snprintf(buf + used, size - used, "   ");    // pad a short last line
        if (i % 8 == 7 && i + 1 < width && used < size)
            used += (size_t)snprintf(buf + used, size - used, " ");      // extra gap every 8 bytes
    }
    if (used < size) used += (size_t)snprintf(buf + used, size - used, " |");
    for (size_t i = 0; i < n && used + 1 < size; i++)
        buf[used++] = (bytes[i] >= 0x20 && bytes[i] < 0x7f) ? (char)bytes[i] : '.';
    if (used + 1 < size) buf[used++] = '|';
    buf[used < size ? used : size - 1] = '\0';
}

static int parse_args(int argc, char **argv, struct options *o) {
    *o = (struct options){ .skip = 0, .length = -1, .width = 16, .path = NULL };
    for (int i = 1; i < argc; i++) {
        const char *a = argv[i];
        if (strcmp(a, "-h") == 0 || strcmp(a, "--help") == 0) { usage(stdout); exit(EXIT_SUCCESS); }
        if (strcmp(a, "-s") == 0 || strcmp(a, "-n") == 0 || strcmp(a, "-w") == 0) {
            long long v;
            if (i + 1 >= argc || !parse_count(argv[i + 1], &v)) {
                fprintf(stderr, "hexview: %s needs a non-negative number\n", a);
                return -1;
            }
            i++;
            if (a[1] == 's') o->skip = v;
            else if (a[1] == 'n') o->length = v;
            else if (v < 1 || v > MAX_WIDTH) {
                fprintf(stderr, "hexview: width must be 1-%d\n", MAX_WIDTH);
                return -1;
            } else o->width = (int)v;
        } else if (a[0] == '-' && a[1] != '\0') {
            fprintf(stderr, "hexview: unknown option %s\n", a);
            return -1;
        } else if (o->path == NULL) {
            o->path = a;
        } else {
            fprintf(stderr, "hexview: only one file, please\n");
            return -1;
        }
    }
    return 0;
}

/* Skips n bytes: seeks on files, reads and discards on pipes. Returns false at end of input. */
static bool skip_bytes(FILE *f, long long n) {
    if (n == 0) return true;
    if (n <= LONG_MAX && fseek(f, (long)n, SEEK_SET) == 0) return true;
    for (long long i = 0; i < n; i++)
        if (getc(f) == EOF) return false;
    return true;
}

int main(int argc, char **argv) {
    struct options o;
    if (parse_args(argc, argv, &o) != 0) { usage(stderr); return EXIT_USAGE; }

    bool from_stdin = o.path == NULL || strcmp(o.path, "-") == 0;
    FILE *f = from_stdin ? stdin : fopen(o.path, "rb");
    if (f == NULL) {
        fprintf(stderr, "hexview: %s: %s\n", o.path, strerror(errno));
        return EXIT_FAILURE;
    }
    if (!skip_bytes(f, o.skip)) {
        if (!from_stdin) fclose(f);
        return EXIT_SUCCESS;                      // skipped past the end: nothing to show
    }

    unsigned char bytes[MAX_WIDTH];
    char line[16 + MAX_WIDTH * 4 + 16];
    long long offset = o.skip, left = o.length;
    int status = EXIT_SUCCESS;
    while (left != 0) {
        size_t want = (size_t)o.width;
        if (left > 0 && left < (long long)want) want = (size_t)left;
        size_t got = fread(bytes, 1, want, f);
        if (got == 0) break;
        format_line(line, sizeof line, offset, bytes, got, o.width);
        puts(line);
        offset += (long long)got;
        if (left > 0) left -= (long long)got;
        if (got < want) break;
    }
    if (ferror(f)) {
        fprintf(stderr, "hexview: %s: read error\n", from_stdin ? "stdin" : o.path);
        status = EXIT_FAILURE;
    }
    if (!from_stdin) fclose(f);
    return status;
}
```

`test.sh` checks the output and the exit codes:

```bash
#!/bin/sh
# test.sh - run after every change: sh test.sh
set -eu
fail() { echo "FAIL: $1"; exit 1; }
printf 'Hello, C!\n\000\001\002\377' > /tmp/hv-sample.bin

[ "$(./hexview /tmp/hv-sample.bin)" = \
  "00000000  48 65 6c 6c 6f 2c 20 43  21 0a 00 01 02 ff        |Hello, C!.....|" ] \
  || fail "full dump"
[ "$(./hexview -s 7 -n 2 /tmp/hv-sample.bin)" = \
  "00000007  43 21                                             |C!|" ] || fail "skip and length"
[ "$(./hexview -w 4 -n 4 /tmp/hv-sample.bin)" = "00000000  48 65 6c 6c  |Hell|" ] || fail "width"
[ "$(printf 'abc' | ./hexview)" = \
  "00000000  61 62 63                                          |abc|" ] || fail "stdin"
[ -z "$(printf '' | ./hexview)" ] || fail "empty input prints nothing"
[ -z "$(./hexview -s 1000 /tmp/hv-sample.bin)" ] || fail "skip past the end"

rc=0; ./hexview /does/not/exist 2>/dev/null || rc=$?
[ "$rc" -eq 1 ] || fail "missing file exits 1"
rc=0; ./hexview -w 0 /tmp/hv-sample.bin 2>/dev/null || rc=$?
[ "$rc" -eq 2 ] || fail "bad width exits 2"
rc=0; ./hexview -n -5 /tmp/hv-sample.bin 2>/dev/null || rc=$?
[ "$rc" -eq 2 ] || fail "negative length exits 2"

echo "all tests passed"
```

```bash
cc -std=c17 -Wall -Wextra -Wpedantic -Wshadow -Wconversion -g \
   -fsanitize=address,undefined -fno-sanitize-recover=all hexview.c -o hexview
sh test.sh
cc -std=c17 -Wall -Wextra -O2 hexview.c -o hexview      # the build to keep
```
:::

> [!CHALLENGE]
> Add `-r` to reverse a dump: read `hexview` output and write the original bytes back, like `xxd -r`. Parse each line's hex pairs with `sscanf(p, "%2hhx", &byte)`, write them with `fwrite`, and check the round trip with `cmp`.

## Quick reference

| Need | Use |
|---|---|
| A raw byte | `unsigned char` |
| Two hex digits | `printf("%02x", b)` (`%02X` for uppercase) |
| A 64-bit offset in hex | `printf("%08llx", (unsigned long long)off)` |
| Open for raw bytes | `fopen(path, "rb")` |
| Read a block | `size_t got = fread(buf, 1, sizeof buf, f);` and use `got` |
| End of file or error? | `feof(f)` / `ferror(f)` after a short read |
| Build a string safely | `snprintf(buf + used, size - used, ...)` |
| Text to number | `strtoll(text, &end, 0)` with `errno` and `*end` checks |
| Jump ahead | `fseek(f, n, SEEK_SET)`; on a pipe, read and discard |
| Why it failed | `strerror(errno)` or `perror(name)` |

## Self-check

**Q1.** Why is the buffer `unsigned char buf[16]` and not `char buf[16]`?

:::answer
Plain `char` is signed on x86 and most Linux and macOS systems, so bytes from `0x80` to `0xff` become negative numbers. They print as `ffffff80` with `%x` and fail range checks like `b >= 0x20`. `unsigned char` always holds 0 to 255.
:::

**Q2.** `fread` returned 9 when you asked for 16. What does that mean, and what must the code do?

:::answer
Only 9 bytes were read: either the input ended (the usual case for the last block) or an error happened. Process exactly 9 bytes, then check `ferror(f)` to see whether it was an error rather than the end.
:::

**Q3.** Why does `parse_count` check `*end != '\0'`?

:::answer
`strtoll` stops at the first character that isn't part of a number and reports where through `end`. If that isn't the end of the string, the argument had trailing junk (like `12abc`), and accepting it silently would hide a typo.
:::
