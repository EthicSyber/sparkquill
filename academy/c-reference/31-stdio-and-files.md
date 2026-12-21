---
title: stdio and files
group: Standard library
summary: Streams, printf and scanf, reading lines safely, text versus binary files, fread and fwrite, seeking, buffering, and checking for errors.
---
## Streams

A `FILE *` is a buffered stream. Three are open when your program starts:

| Stream | Is | Use for |
|---|---|---|
| `stdin` | standard input | reading input and pipes |
| `stdout` | standard output | your program's results |
| `stderr` | standard error (unbuffered) | messages, warnings and errors |

## Opening and closing

```c
FILE *f = fopen("report.txt", "w");
if (f == NULL) {
    perror("report.txt");          // "report.txt: Permission denied"
    return 1;
}
fprintf(f, "%-10s %5d\n", "errors", 42);
if (fclose(f) != 0) {               // fclose flushes: a full disk shows up here
    perror("closing report.txt");
    return 1;
}
```

| Mode | Opens for | If the file exists | If it doesn't |
|---|---|---|---|
| `"r"` | reading | reads it | fails |
| `"w"` | writing | **empties it** | creates it |
| `"a"` | appending | writes at the end | creates it |
| `"r+"` | reading and writing | keeps it | fails |
| `"wx"` | writing (C11) | **fails** (no overwrite) | creates it |
| add `"b"` | binary: `"rb"`, `"wb"` | no newline translation on Windows | |

## Reading text line by line

```c
FILE *f = fopen("/etc/passwd", "r");
if (!f) { perror("/etc/passwd"); return 1; }
char line[512];
int count = 0;
while (fgets(line, sizeof line, f) != NULL) {
    if (strncmp(line, "root:", 5) == 0) printf("found: %s", line);
    count++;
}
if (ferror(f)) perror("reading /etc/passwd");    // distinguish an error from the end of file
fclose(f);
printf("%d lines\n", count);
```

For lines of any length, POSIX `getline` grows a buffer for you:

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    char *line = NULL;      // getline allocates and reallocates this
    size_t cap = 0;
    ssize_t len;
    while ((len = getline(&line, &cap, stdin)) != -1) {
        printf("%zd chars\n", len);
    }
    free(line);             // one free at the end
    return 0;
}
```

## Reading numbers: avoid scanf for input

`scanf("%d", &n)` leaves bad input in the buffer, can loop forever on it, and `%s` without a width overflows. Read a line with `fgets`, then parse it with `strtol` or `sscanf`:

```c
char buf[64];
long n = 0;
if (fgets(buf, sizeof buf, stdin)) {
    char *end;
    n = strtol(buf, &end, 10);
    if (end == buf) puts("not a number");
}
int y, m, d;
if (sscanf("2026-12-21", "%d-%d-%d", &y, &m, &d) == 3) {     // check how many fields matched
    printf("%d/%d/%d %ld\n", d, m, y, n);
}
```

## Binary files

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint32_t values[] = {1, 2, 3, 0xDEADBEEF};
    FILE *out = fopen("/tmp/values.bin", "wb");
    if (!out) { perror("open"); return 1; }
    size_t written = fwrite(values, sizeof values[0], 4, out);   // returns items written
    fclose(out);

    uint32_t back[4];
    FILE *in = fopen("/tmp/values.bin", "rb");
    if (!in) { perror("open"); return 1; }
    size_t got = fread(back, sizeof back[0], 4, in);
    fseek(in, 0, SEEK_END);
    long size = ftell(in);
    fclose(in);
    printf("%zu %zu %lx %ld bytes\n", written, got, (unsigned long)back[3], size);
    return 0;
}
```

Writing raw integers like this is only portable between machines with the same byte order and sizes. For files other programs will read, encode each field explicitly (see [bits and bytes](/c-reference/bit-manipulation)).

## Copying a file in chunks

```c
#include <stdio.h>

int copy_file(const char *from, const char *to) {
    FILE *in = fopen(from, "rb");
    if (!in) return -1;
    FILE *out = fopen(to, "wb");
    if (!out) { fclose(in); return -1; }
    unsigned char buf[64 * 1024];
    size_t n;
    int rc = 0;
    while ((n = fread(buf, 1, sizeof buf, in)) > 0) {
        if (fwrite(buf, 1, n, out) != n) { rc = -1; break; }
    }
    if (ferror(in)) rc = -1;
    if (fclose(out) != 0) rc = -1;
    fclose(in);
    return rc;
}

int main(void) { return copy_file("/etc/hostname", "/tmp/hostname.copy") == 0 ? 0 : 1; }
```

## Buffering

`stdout` is **line buffered** on a terminal but **fully buffered** when redirected to a file or pipe, so output may appear late or in a surprising order with `stderr`. `fflush(stdout)` forces it out; `setvbuf(stdout, NULL, _IONBF, 0)` turns buffering off.

## Error checking cheat sheet

| Function | Fails with |
|---|---|
| `fopen` | `NULL`, and `errno` set |
| `fgets` | `NULL` at end of file **or** on error: tell them apart with `feof` / `ferror` |
| `fgetc` / `getchar` | `EOF` (store the result in an `int`, not a `char`!) |
| `fread` / `fwrite` | fewer items than asked |
| `fprintf` / `printf` | a negative number |
| `fclose` | `EOF` (a delayed write error) |
