---
title: "How to: write a command-line tool"
group: How to
summary: A complete Unix-style tool in one file - options with getopt, files or standard input, errors on stderr, exit codes, help and version - plus the build and a quick test script.
---
Command-line tools are where C still shines: one small, fast binary with no runtime to install. This page builds `count`, a small `wc`, and points out each convention a good Unix tool follows.

## What a well-behaved tool does

| Convention | In `count` |
|---|---|
| Reads files named on the command line, or **standard input** when there are none | so it works in pipes: `grep ERROR app.log \| count -l` |
| Prints results to **stdout** and problems to **stderr** | so `count *.txt > out.txt` still shows errors |
| Prefixes errors with its name and the file | `count: nope.txt: No such file or directory` |
| **Exit codes**: `0` success, `1` something failed, `2` bad usage | scripts can test `$?` |
| Keeps going after one bad file, but still exits `1` | like `cat`, `wc` and `grep` |
| `-h` for help (on stdout, exit 0) and `-V` for the version | usage errors print help on stderr and exit 2 |
| Short options can be combined | `-lw` is the same as `-l -w` |

## The code

```c
// count.c - count lines, words and bytes, like a small wc
#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define VERSION "1.0.0"

enum { EXIT_USAGE = 2 };

struct counts { unsigned long long lines, words, bytes; };
struct options { bool lines, words, bytes; };

static void usage(FILE *out, const char *prog) {
    fprintf(out,
        "usage: %s [-lwc] [FILE...]\n"
        "Count lines, words and bytes in each FILE (or standard input).\n\n"
        "  -l  print the line count\n"
        "  -w  print the word count\n"
        "  -c  print the byte count\n"
        "  -h  show this help\n"
        "  -V  show the version\n", prog);
}

static int count_stream(FILE *f, struct counts *c) {
    bool in_word = false;
    int ch;
    while ((ch = getc(f)) != EOF) {
        c->bytes++;
        if (ch == '\n') c->lines++;
        if (isspace((unsigned char)ch)) {
            in_word = false;
        } else if (!in_word) {
            in_word = true;
            c->words++;
        }
    }
    return ferror(f) ? -1 : 0;
}

static void print_counts(const struct counts *c, const struct options *o, const char *name) {
    if (o->lines) printf("%8llu", c->lines);
    if (o->words) printf("%8llu", c->words);
    if (o->bytes) printf("%8llu", c->bytes);
    if (name) printf(" %s", name);
    putchar('\n');
}

int main(int argc, char **argv) {
    struct options opt = {0};
    int ch;
    while ((ch = getopt(argc, argv, "lwchV")) != -1) {
        switch (ch) {
        case 'l': opt.lines = true; break;
        case 'w': opt.words = true; break;
        case 'c': opt.bytes = true; break;
        case 'h': usage(stdout, argv[0]); return EXIT_SUCCESS;
        case 'V': puts("count " VERSION); return EXIT_SUCCESS;
        default:  usage(stderr, argv[0]); return EXIT_USAGE;   // getopt already printed the problem
        }
    }
    if (!opt.lines && !opt.words && !opt.bytes) opt.lines = opt.words = opt.bytes = true;

    if (optind == argc) {                       // no files: read standard input
        struct counts c = {0};
        if (count_stream(stdin, &c) != 0) { perror("stdin"); return EXIT_FAILURE; }
        print_counts(&c, &opt, NULL);
        return EXIT_SUCCESS;
    }

    int status = EXIT_SUCCESS;
    struct counts total = {0};
    for (int i = optind; i < argc; i++) {
        FILE *f = fopen(argv[i], "r");
        if (!f) {
            fprintf(stderr, "count: %s: %s\n", argv[i], strerror(errno));
            status = EXIT_FAILURE;              // keep going, but remember the failure
            continue;
        }
        struct counts c = {0};
        if (count_stream(f, &c) != 0) {
            fprintf(stderr, "count: %s: read error\n", argv[i]);
            status = EXIT_FAILURE;
        }
        fclose(f);
        print_counts(&c, &opt, argv[i]);
        total.lines += c.lines;
        total.words += c.words;
        total.bytes += c.bytes;
    }
    if (argc - optind > 1) print_counts(&total, &opt, "total");
    return status;
}
```

Points worth noticing:

- `getopt` (POSIX, in `unistd.h`) parses `-l -w -c`, combined forms like `-lw`, and `--` to end options. It prints `invalid option -- 'x'` itself, so the default case only shows the usage. After the loop, `argv[optind]` is the first file name.
- `isspace((unsigned char)ch)`: the `ctype.h` functions need a value that fits in `unsigned char` (or `EOF`); passing a negative `char` is undefined behaviour.
- Counts are `unsigned long long`, so a file bigger than 4 GB does not wrap.
- `strerror(errno)` turns the reason `fopen` failed into text, right after the failing call (see [errors and errno](/c-reference/errors-and-errno)).
- `getc` reads through the stream's buffer, so reading one character at a time is still fast.

For long options such as `--lines`, glibc, macOS and the BSDs all provide `getopt_long` in `getopt.h`; it is not part of POSIX, but it is available everywhere C tools usually run.

## Build and try it

```bash
cc -std=c17 -Wall -Wextra -Wpedantic -O2 count.c -o count
printf 'one two\nthree\n' > a.txt
printf 'hello world\n' > b.txt
./count a.txt b.txt
./count -l a.txt nope.txt; echo "exit $?"
printf 'x y z' | ./count -w
```

```text
       2       3      14 a.txt
       1       2      12 b.txt
       3       5      26 total
count: nope.txt: No such file or directory
       2 a.txt
       2 total
exit 1
       3
```

While developing, build with `-g -fsanitize=address,undefined` instead of `-O2` (see [debugging and sanitizers](/c-reference/debugging-and-sanitizers)).

## Test it from the shell

A tool's interface is its output and exit code, so test those directly. Save this as `test.sh` and run it after every change:

```bash
#!/bin/sh
set -eu
fail() { echo "FAIL: $1"; exit 1; }

printf 'one two\nthree\n' > /tmp/count-a.txt
[ "$(./count -l /tmp/count-a.txt)" = "       2 /tmp/count-a.txt" ] || fail "line count"
[ "$(printf 'x y z' | ./count -w)" = "       3" ] || fail "words from stdin"
[ "$(printf '' | ./count -c)" = "       0" ] || fail "empty input"

./count /does/not/exist 2>/dev/null && fail "missing file should exit 1"
rc=0; ./count -x 2>/dev/null || rc=$?
[ "$rc" -eq 2 ] || fail "bad option should exit 2"

echo "all tests passed"
```

## Installing it

```bash
sudo install -m 755 count /usr/local/bin/      # or ~/.local/bin without sudo
```

Make it a `make install` target (see [build tools](/c-reference/build-tools)) with a `PREFIX ?= /usr/local` variable so packagers can change it. A man page in `count.1` is the traditional finishing touch.

## Next steps

The track project [C1 hexview](/tracks/c-foundations/c01-hexview) builds a binary file viewer in the same style, and [C4 logwatch](/tracks/c-foundations/c04-logwatch) parses SSH logs for failed logins.
