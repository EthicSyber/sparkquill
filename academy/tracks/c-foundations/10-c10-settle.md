---
title: "C10: settle, where every failure is tested"
group: "Part 4: Memory and shipping"
summary: "Load, check and save a settings file so that nothing half-done ever survives: strict number parsing, safe defaults, one clean way out of each function, files replaced in one step, and a test that makes every single system call fail in turn."
---
## What you'll build

Every server reads a settings file, and a small mistake in one can open a door. `settle` reads the file, reports **everything** that's wrong with it, and changes it safely:

```text
$ ./settle server.conf
line 2: port is "80800", expected a number from 1 to 65535
line 3: workers is "8O", expected a number from 1 to 64
line 4: unknown setting "uplaods"
settle: nothing was changed
$ ./settle good.conf port=9100
listening on 192.0.2.10 port 9100, 4 workers, 30 s timeout, uploads refused
```

[C7](/tracks/c-foundations/c07-bmpfilter) and [C9](/tracks/c-foundations/c09-ship-it) dealt with hostile **input**. This module is about the other half: what your program does when `malloc` returns `NULL`, the disk is full, or `rename` is refused. That code is in every C program, and hardly anyone has ever seen theirs run.

## What you'll learn

- Why `atoi` has no place in a program that matters
- Safe defaults, and why an unknown setting is an error
- Telling "the file is wrong" from "the system said no"
- One exit per function with `goto done`, and who owns what
- Changing something completely or not at all, in memory and on disk
- **Fault injection**: making each call fail, one at a time, and checking what's left

## Step 1: the hopeful version

```c
// naive.c - read a settings file, the hopeful way
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    char line[256], key[32], value[32], address[32] = "0.0.0.0";
    uint16_t port = 8080;
    int workers = 4, uploads = 1;

    FILE *f = fopen(argv[argc - 1], "r");
    while (fgets(line, sizeof line, f)) {
        if (sscanf(line, "%31s = %31s", key, value) != 2) continue;
        if (strcmp(key, "address") == 0) strcpy(address, value);
        if (strcmp(key, "port") == 0) port = atoi(value);
        if (strcmp(key, "workers") == 0) workers = atoi(value);
        if (strcmp(key, "uploads") == 0) uploads = strcmp(value, "no") != 0;
    }
    printf("listening on %s port %d, %d workers, uploads %s\n",
           address, port, workers, uploads ? "allowed" : "refused");
    return 0;
}
```

It compiles without a warning. Give it this file, with three typing mistakes:

```text
address = 127.0.0.1
port = 80800
workers = 8O
uplaods = no
```

```text
$ ./naive server.conf
listening on 127.0.0.1 port 15264, 8 workers, uploads allowed
```

Not one word of complaint, and look at what it does:

- **Port 15264.** 80800 doesn't fit into a `uint16_t`, so the top bits fell off.
- **8 workers.** That's `8O` with the letter O. `atoi` stops at the first strange character and says nothing.
- **Uploads allowed.** The owner wrote `uplaods = no`, and believes they're off. This is the worst of the three. A misspelled *safety* setting was ignored, and the default was "allowed".

`port = auto` gives port 0, because `atoi` returns 0 for text without a number, and nobody can tell that from a real 0. And with a file name that doesn't exist, it crashes.

## Step 2: safe defaults

Before any parsing, decide what happens when a setting is **missing**. The rule: what you get by doing nothing should be the safe choice.

```c
enum result settings_init(struct settings *s) {
    assert(s);
    *s = (struct settings){ .port = 8080, .workers = 4, .timeout = 30, .uploads = false };
    s->address = strdup("127.0.0.1");
    return s->address ? SET_OK : SET_SYSTEM;
}
```

The server listens only to its own machine, and uploads are off. Whoever wants more has to say so. The hopeful version did the opposite, with `0.0.0.0` (everyone) and uploads on.

It also means that an **unknown** setting has to be an error. Ignoring it is only friendly when it doesn't matter, and the program can't know that.

## Step 3: a number is a number, or it isn't

```c
bool parse_number(const char *text, long min, long max, long *out) {
    if (!isdigit((unsigned char)text[0])) return false;     /* no spaces, no sign, not empty */
    char *end;
    errno = 0;
    long n = strtol(text, &end, 10);
    if (errno != 0 || *end != '\0' || n < min || n > max) return false;
    *out = n;
    return true;
}
```

`strtol` can report everything that `atoi` hides, if you ask in the right way:

- `errno` must be set to 0 **before** the call, because `strtol` only sets it when something is wrong.
- `end` points to the first character it didn't use. If that isn't the end of the text, there was something else, like the O in `8O`.
- `strtol` quietly skips spaces and accepts `+` and `-`. The first line refuses those.
- The range is part of the question. A number outside it is just as wrong as a letter.

The result goes through a pointer and the return value says whether there is one. And `*out` is only written when everything is right.

> [!PITFALL]
> `isdigit(text[0])` without the cast is undefined behaviour for characters like `é`, because `char` may be negative and `isdigit` only accepts 0 to 255 and `EOF`. Cast to `unsigned char` every time you call a function from `ctype.h`.

## Step 4: two kinds of failure

```c
enum result {
    SET_OK,
    SET_INVALID,                    /* the file is wrong: a person must correct it */
    SET_SYSTEM                      /* the system said no: errno says why, trying again may help */
};
```

The difference matters to whoever gets the message. `SET_INVALID` means someone must edit the file, and trying again won't help. `SET_SYSTEM` means the file may be perfect, but memory or the disk isn't. Mix them up, and at night somebody will search for a typing mistake that isn't there.

A bug is a third kind. `assert(s && s->address)` says "whoever calls this has made a mistake". Never use `assert` for things that can really happen: with `-DNDEBUG`, which many release builds set, it isn't there.

## Step 5: one way out

A C function that opens a file and allocates memory has to undo both, whatever goes wrong, and at each point there's a different amount to undo. The clean way is one exit at the bottom:

```c
/* Reads all of path into a new string. The caller frees *text. */
static enum result read_all(const char *path, char **text, FILE *errs) {
    enum result result = SET_SYSTEM;
    char *buf = NULL;
    FILE *f = fopen(path, "rb");
    if (!f) goto done;
    buf = malloc(MAX_FILE + 1);
    if (!buf) goto done;

    size_t n = fread(buf, 1, MAX_FILE + 1, f);
    if (ferror(f)) goto done;
    if (n > MAX_FILE || memchr(buf, '\0', n)) {
        fprintf(errs, n > MAX_FILE ? "the file is over 64 KB\n" : "this is not a text file\n");
        result = SET_INVALID;
        goto done;
    }
    buf[n] = '\0';
    *text = buf;
    buf = NULL;                                             /* handed over: don't free it below */
    result = SET_OK;
done:;
    int why = errno;                                        /* cleaning up may change errno */
    free(buf);
    if (f) fclose(f);
    errno = why;
    return result;
}
```

This is the most respectable use of `goto`, and you'll find it all over the Linux kernel. It works because of three habits:

1. **Everything starts empty** (`NULL`), so the exit can tell what exists.
2. **The result starts as a failure.** Only the last line before `done` sets success. If you forget a case, you report an error too many, not one too few.
3. **Handing over is written down.** `buf = NULL` means "this belongs to the caller now", and the `free` below does nothing.

`errno` is saved, because `fclose` may change it, and then the message would name the wrong cause.

## Step 6: all or nothing, in memory

Imagine a running server that reloads its settings, with a mistake in line 4. If lines 1 to 3 have already been applied, it now runs with a mixture that nobody ever wrote. So work on a copy, and swap at the very end:

```c
enum result settings_load(struct settings *s, const char *path, FILE *errs) {
    assert(s && s->address && path && errs);
    char *text = NULL;
    struct settings fresh = {0};                            /* work on a copy */
    unsigned seen = 0;

    enum result result = read_all(path, &text, errs);
    if (result != SET_OK) goto done;
    result = settings_init(&fresh);
    if (result != SET_OK) goto done;

    int number = 1;
    for (char *line = text, *next; line; line = next, number++) {
        next = strchr(line, '\n');
        if (next) *next++ = '\0';
        char *start = trim(line);
        if (*start == '\0' || *start == '#') continue;
        enum result r = apply(&fresh, start, number, &seen, errs);
        if (r == SET_SYSTEM) { result = r; goto done; }
        if (r == SET_INVALID) result = r;                   /* note it, and look for more */
    }
    if (result != SET_OK) goto done;

    struct settings old = *s;                               /* all good: swap */
    *s = fresh;
    fresh = old;
done:
    settings_free(&fresh);
    free(text);
    return result;
}
```

After the swap, `fresh` holds the *old* settings, so the same `settings_free(&fresh)` cleans up in both cases. And a mistake doesn't end the loop: it's noted, and the rest is checked too, so one run shows every problem.

## Step 7: all or nothing, on disk

`fopen(path, "w")` empties the file before you've written anything. If the power fails at that moment, the settings are gone and the server won't start again.

```c
static bool write_all(int fd, const char *data, size_t size) {
    while (size > 0) {
        ssize_t n = write(fd, data, size);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return false;
        data += n;                                          /* a short write is normal: go on */
        size -= (size_t)n;
    }
    return true;
}
```

```c
enum result settings_save(const struct settings *s, const char *path) {
    enum result result = SET_SYSTEM;
    int fd = -1;
    bool made = false;
    char text[512];
    int len = snprintf(text, sizeof text,
                       "address = %s\nport = %ld\nworkers = %ld\ntimeout = %ld\nuploads = %s\n",
                       s->address, s->port, s->workers, s->timeout, s->uploads ? "yes" : "no");
    if (len < 0 || (size_t)len >= sizeof text) return SET_INVALID;

    size_t size = strlen(path) + sizeof ".XXXXXX";
    char *temp = malloc(size);
    if (!temp) goto done;
    snprintf(temp, size, "%s.XXXXXX", path);

    fd = mkstemp(temp);
    if (fd < 0) goto done;
    made = true;
    if (!write_all(fd, text, (size_t)len) || fsync(fd) != 0) goto done;
    int closed = close(fd);
    fd = -1;
    if (closed != 0 || rename(temp, path) != 0) goto done;
    made = false;
    result = SET_OK;
done:;
    int why = errno;
    if (fd >= 0) close(fd);
    if (made) unlink(temp);
    free(temp);
    errno = why;
    return result;
}
```

Write a new file **next to** the old one, make sure it's on the disk (`fsync`), then `rename` it over the old one. On POSIX systems other programs see the old file or the new file, never something in between.

`write` may write **less** than you asked for. That isn't an error, it's how it works, and `write_all` goes round again. It almost never happens on your own machine, which is exactly why so much code gets it wrong. We'll make it happen in the next step.

> [!NOTE]
> `mkstemp` makes the new file readable only by you. For a file with passwords that's right. If another user has to read it, call `fchmod(fd, 0644)` before `fsync`. After a power cut, even the *rename* may be lost unless you also `fsync` the folder. You'd then have the old file, whole.

## Step 8: make everything fail

`settings_save` can fail in many places, and each one has its own bit of cleaning up. How do you know that it works? Filling up a real disk is no way to test. Instead, replace the calls with your own, which can be told to fail:

```c
extern int fail_at;     /* the call that should fail: 1 is the next one, 0 is none */
extern int live;        /* blocks allocated and not freed yet */

void *test_malloc(size_t n);
char *test_strdup(const char *s);
```

```c
static bool fails(int error) {
    if (fail_at == 0 || --fail_at > 0) return false;
    errno = error;
    return true;
}
```

```c
void *test_malloc(size_t n) {
    void *p = fails(ENOMEM) ? NULL : malloc(n);
    live += p != NULL;
    return p;
}
```

```c
/* A write that never takes more than 10 bytes at once: allowed, and hard on careless callers. */
ssize_t test_write(int fd, const void *data, size_t n) {
    return fails(ENOSPC) ? -1 : write(fd, data, n < 10 ? n : 10);
}
```

`fail_at` counts down and the call that reaches zero fails, with a suitable `errno`. `live` counts blocks that haven't been freed. And `test_write` never takes more than ten bytes, so every test also checks the loop in `write_all`.

How do they get into `settings.c`? Without changing it. `faults.h` ends with lines such as `#define malloc test_malloc`, and the test build puts that file in front:

```bash
cc -std=c17 -g -fsanitize=address,undefined -include faults.h -c settings.c -o settings-faulty.o
```

Now the test. Fail the first call and look at what's left. Then the second. Stop when a run succeeds because there was nothing left to fail:

```c
static void test_every_failure_while_saving(void) {
    int n = 0, fd = next_fd();
    enum result r;
    char text[512];
    struct settings s;
    CHECK(settings_init(&s) == SET_OK);
    s.port = 1234;
    put("the old file\n");
    do {
        int before = live;
        fail_at = ++n;
        r = settings_save(&s, FILE_NAME);
        get(text, sizeof text);
        if (fail_at > 0) CHECK(r == SET_OK && strstr(text, "port = 1234\n") && strstr(text, "uploads = no\n"));
        else CHECK(r == SET_SYSTEM && strcmp(text, "the old file\n") == 0);
        fail_at = 0;
        CHECK(live == before && next_fd() == fd && files_in_t() == 1);
    } while (r != SET_OK && n < 100);
    settings_free(&s);
    check_load(text, SET_OK, "");                   /* what we save, we can load */
    printf("saving: made each of %d calls fail\n", n - 1);
}
```

After **every** failure it checks five things: the function said so, the old file is untouched, no memory is lost, no file is left open, and no temporary file is left lying around.

```text
$ make test
loading: made each of 4 calls fail
saving: made each of 11 calls fail
all tests passed
```

Eleven, because the text is written in pieces of ten bytes. Nobody had to list the places where it can fail. When someone adds another `malloc` or `write` next year, the test makes that one fail too.

### Does it find anything?

Make some mistakes on purpose. Replace `write_all(...)` with a single `write`, the most common version of this code:

```text
test_settings.c:117: failed: r == SET_OK && strstr(text, "port = 1234\n") && strstr(text, "uploads = no\n")
```

Settings cut off after ten bytes, reported as saved. Next, forget `unlink(temp)`:

```text
test_settings.c:120: failed: live == before && next_fd() == fd && files_in_t() == 1
```

And without `free(text)` in `settings_load`:

```text
test_settings.c:97: failed: live == before
```

All three would pass an ordinary test, on an ordinary day, with a disk that isn't full.

> [!TIP]
> When there are few enough possibilities, try **all** of them. `test_numbers` runs `parse_number` on every number from -70,000 to 70,000. That takes a moment, and there's no question left about 0, 1, 65535 and 65536.

## Practice

**1.** What does `parse_number("0080", 1, 65535, &n)` do? Is that a problem?

:::answer
It returns true with `n` = 80. Base 10 ignores the zeros in front. For a port that's harmless. With base 0 it would be a real trap: `strtol` would then read `0080` as octal, stop at the 8, and refuse it, while `0070` would become 56.
:::

**2.** In `settings_save`, `closed != 0` is checked. Take the check out and run the tests. What do you see, and why?

:::answer
Everything still passes. `close` isn't among the calls that `faults.h` replaces, so the tests never make it fail. A test like this is only as good as its list, and it's worth asking "which calls are missing?"
:::

**3.** Add `close` to the list, so that this mistake is found.

:::solution
In `faults.h`, declare `int test_close(int fd);` and add `#define close test_close`. In `faults.c`:

```c
int test_close(int fd) {
    bool broken = fails(EIO);
    int r = close(fd);                              /* really close it, or the test leaks a descriptor */
    return broken ? -1 : r;
}
```

`close` can report an earlier write that failed, for example on a network drive, so it needs a check. But the descriptor is gone either way, which is why `fd = -1` comes before the `if`: closing it a second time could close a file that another thread has just opened.
:::

## Project solution

:::solution settings.h and settings.c
```c
// settings.h - a server's settings: load, check and save them
#ifndef SETTINGS_H
#define SETTINGS_H
#include <stdbool.h>
#include <stdio.h>

struct settings {
    char *address;                  /* owned: free with settings_free */
    long port, workers, timeout;    /* timeout in seconds */
    bool uploads;
};

enum result {
    SET_OK,
    SET_INVALID,                    /* the file is wrong: a person must correct it */
    SET_SYSTEM                      /* the system said no: errno says why, trying again may help */
};

/* Fills *s with the safe defaults. */
enum result settings_init(struct settings *s);
void settings_free(struct settings *s);

/* Loads path into *s, which must be initialised. Problems are written to errs, one per line.
   Anything but SET_OK leaves *s exactly as it was. */
enum result settings_load(struct settings *s, const char *path, FILE *errs);

/* Replaces path in one step. Anything but SET_OK leaves the old file exactly as it was. */
enum result settings_save(const struct settings *s, const char *path);

/* All of text must be a whole number from min to max. */
bool parse_number(const char *text, long min, long max, long *out);
#endif
```

```c
// settings.c
#define _POSIX_C_SOURCE 200809L
#include "settings.h"

#include <arpa/inet.h>
#include <assert.h>
#include <ctype.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum { MAX_FILE = 64 * 1024, MAX_SHOWN = 40 };

enum result settings_init(struct settings *s) {
    assert(s);
    *s = (struct settings){ .port = 8080, .workers = 4, .timeout = 30, .uploads = false };
    s->address = strdup("127.0.0.1");
    return s->address ? SET_OK : SET_SYSTEM;
}

void settings_free(struct settings *s) {
    free(s->address);
    s->address = NULL;
}

bool parse_number(const char *text, long min, long max, long *out) {
    if (!isdigit((unsigned char)text[0])) return false;     /* no spaces, no sign, not empty */
    char *end;
    errno = 0;
    long n = strtol(text, &end, 10);
    if (errno != 0 || *end != '\0' || n < min || n > max) return false;
    *out = n;
    return true;
}

static bool parse_yes_no(const char *text, bool *out) {
    *out = strcmp(text, "yes") == 0;
    return *out || strcmp(text, "no") == 0;
}

/* Prints text from the file: short, and with nothing a terminal could act on. */
static void show(FILE *errs, const char *text) {
    fputc('"', errs);
    for (int i = 0; text[i] != '\0' && i < MAX_SHOWN; i++) {
        unsigned char c = (unsigned char)text[i];
        if (c < 0x20 || c > 0x7e || c == '"' || c == '\\') fprintf(errs, "\\x%02x", c);
        else fputc(c, errs);
    }
    fputc('"', errs);
}

static char *trim(char *text) {
    while (isspace((unsigned char)*text)) text++;
    char *end = text + strlen(text);
    while (end > text && isspace((unsigned char)end[-1])) end--;
    *end = '\0';
    return text;
}

enum { ADDRESS = 1, PORT = 2, WORKERS = 4, TIMEOUT = 8, UPLOADS = 16 };

/* One "key = value" line. Returns SET_INVALID after saying what's wrong with it. */
static enum result apply(struct settings *s, char *line, int number, unsigned *seen, FILE *errs) {
    char *equals = strchr(line, '=');
    if (!equals) {
        fprintf(errs, "line %d: expected key = value\n", number);
        return SET_INVALID;
    }
    *equals = '\0';
    const char *key = trim(line), *value = trim(equals + 1), *want;
    unsigned which;
    bool ok;

    if (strcmp(key, "address") == 0) {
        unsigned char ip[sizeof(struct in6_addr)];
        which = ADDRESS, want = "an IP address";
        ok = inet_pton(AF_INET, value, ip) == 1 || inet_pton(AF_INET6, value, ip) == 1;
        if (ok) {
            char *copy = strdup(value);
            if (!copy) return SET_SYSTEM;
            free(s->address);
            s->address = copy;
        }
    } else if (strcmp(key, "port") == 0) {
        which = PORT, want = "a number from 1 to 65535";
        ok = parse_number(value, 1, 65535, &s->port);
    } else if (strcmp(key, "workers") == 0) {
        which = WORKERS, want = "a number from 1 to 64";
        ok = parse_number(value, 1, 64, &s->workers);
    } else if (strcmp(key, "timeout") == 0) {
        which = TIMEOUT, want = "a number of seconds from 1 to 3600";
        ok = parse_number(value, 1, 3600, &s->timeout);
    } else if (strcmp(key, "uploads") == 0) {
        which = UPLOADS, want = "yes or no";
        ok = parse_yes_no(value, &s->uploads);
    } else {
        fprintf(errs, "line %d: unknown setting ", number);
        show(errs, key);
        fputc('\n', errs);
        return SET_INVALID;
    }

    if (*seen & which) {
        fprintf(errs, "line %d: %s is set twice\n", number, key);
        return SET_INVALID;
    }
    *seen |= which;
    if (!ok) {
        fprintf(errs, "line %d: %s is ", number, key);
        show(errs, value);
        fprintf(errs, ", expected %s\n", want);
    }
    return ok ? SET_OK : SET_INVALID;
}

/* Reads all of path into a new string. The caller frees *text. */
static enum result read_all(const char *path, char **text, FILE *errs) {
    enum result result = SET_SYSTEM;
    char *buf = NULL;
    FILE *f = fopen(path, "rb");
    if (!f) goto done;
    buf = malloc(MAX_FILE + 1);
    if (!buf) goto done;

    size_t n = fread(buf, 1, MAX_FILE + 1, f);
    if (ferror(f)) goto done;
    if (n > MAX_FILE || memchr(buf, '\0', n)) {
        fprintf(errs, n > MAX_FILE ? "the file is over 64 KB\n" : "this is not a text file\n");
        result = SET_INVALID;
        goto done;
    }
    buf[n] = '\0';
    *text = buf;
    buf = NULL;                                             /* handed over: don't free it below */
    result = SET_OK;
done:;
    int why = errno;                                        /* cleaning up may change errno */
    free(buf);
    if (f) fclose(f);
    errno = why;
    return result;
}

enum result settings_load(struct settings *s, const char *path, FILE *errs) {
    assert(s && s->address && path && errs);
    char *text = NULL;
    struct settings fresh = {0};                            /* work on a copy */
    unsigned seen = 0;

    enum result result = read_all(path, &text, errs);
    if (result != SET_OK) goto done;
    result = settings_init(&fresh);
    if (result != SET_OK) goto done;

    int number = 1;
    for (char *line = text, *next; line; line = next, number++) {
        next = strchr(line, '\n');
        if (next) *next++ = '\0';
        char *start = trim(line);
        if (*start == '\0' || *start == '#') continue;
        enum result r = apply(&fresh, start, number, &seen, errs);
        if (r == SET_SYSTEM) { result = r; goto done; }
        if (r == SET_INVALID) result = r;                   /* note it, and look for more */
    }
    if (result != SET_OK) goto done;

    struct settings old = *s;                               /* all good: swap */
    *s = fresh;
    fresh = old;
done:
    settings_free(&fresh);
    free(text);
    return result;
}

static bool write_all(int fd, const char *data, size_t size) {
    while (size > 0) {
        ssize_t n = write(fd, data, size);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return false;
        data += n;                                          /* a short write is normal: go on */
        size -= (size_t)n;
    }
    return true;
}

enum result settings_save(const struct settings *s, const char *path) {
    enum result result = SET_SYSTEM;
    int fd = -1;
    bool made = false;
    char text[512];
    int len = snprintf(text, sizeof text,
                       "address = %s\nport = %ld\nworkers = %ld\ntimeout = %ld\nuploads = %s\n",
                       s->address, s->port, s->workers, s->timeout, s->uploads ? "yes" : "no");
    if (len < 0 || (size_t)len >= sizeof text) return SET_INVALID;

    size_t size = strlen(path) + sizeof ".XXXXXX";
    char *temp = malloc(size);
    if (!temp) goto done;
    snprintf(temp, size, "%s.XXXXXX", path);

    fd = mkstemp(temp);
    if (fd < 0) goto done;
    made = true;
    if (!write_all(fd, text, (size_t)len) || fsync(fd) != 0) goto done;
    int closed = close(fd);
    fd = -1;
    if (closed != 0 || rename(temp, path) != 0) goto done;
    made = false;
    result = SET_OK;
done:;
    int why = errno;
    if (fd >= 0) close(fd);
    if (made) unlink(temp);
    free(temp);
    errno = why;
    return result;
}
```
:::

:::solution settle.c and the Makefile
```c
// settle.c - check a settings file, and set one value in it
#include "settings.h"

#include <errno.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc < 2 || argc > 3 || (argc == 3 && strncmp(argv[2], "port=", 5) != 0)) {
        fprintf(stderr, "usage: settle FILE [port=NUMBER]\n");
        return 2;
    }
    struct settings s;
    enum result r = settings_init(&s);
    if (r == SET_OK) r = settings_load(&s, argv[1], stderr);
    if (r == SET_OK && argc == 3) {
        if (parse_number(argv[2] + 5, 1, 65535, &s.port)) r = settings_save(&s, argv[1]);
        else r = SET_INVALID;
    }
    if (r == SET_SYSTEM) fprintf(stderr, "settle: %s: %s\n", argv[1], strerror(errno));
    if (r == SET_INVALID) fprintf(stderr, "settle: nothing was changed\n");
    if (r == SET_OK)
        printf("listening on %s port %ld, %ld workers, %ld s timeout, uploads %s\n",
               s.address, s.port, s.workers, s.timeout, s.uploads ? "allowed" : "refused");
    settings_free(&s);
    return r == SET_OK ? 0 : 1;
}
```

```text
CC     ?= cc
CFLAGS ?= -std=c17 -g -O1 -Wall -Wextra -Wconversion -Wshadow
SAN     = -fsanitize=address,undefined

settle: settle.c settings.c settings.h
	$(CC) $(CFLAGS) settle.c settings.c -o $@

test: test_settings.c settings.c settings.h faults.c faults.h
	$(CC) $(CFLAGS) $(SAN) -include faults.h -c settings.c -o settings-faulty.o
	$(CC) $(CFLAGS) $(SAN) test_settings.c faults.c settings-faulty.o -o test_settings
	rm -rf t && mkdir t && ./test_settings

clean:
	rm -rf settle test_settings *.o t

.PHONY: test clean
```
:::

:::solution faults.h and faults.c
```c
// faults.h - calls that fail on demand. Compile settings.c with -include faults.h
#ifndef FAULTS_H
#define FAULTS_H
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

extern int fail_at;     /* the call that should fail: 1 is the next one, 0 is none */
extern int live;        /* blocks allocated and not freed yet */

void *test_malloc(size_t n);
char *test_strdup(const char *s);
void test_free(void *p);
FILE *test_fopen(const char *path, const char *mode);
ssize_t test_write(int fd, const void *data, size_t n);
int test_mkstemp(char *name);
int test_fsync(int fd);
int test_rename(const char *from, const char *to);

#ifndef FAULTS_IMPLEMENTATION
#define malloc  test_malloc
#define strdup  test_strdup
#define free    test_free
#define fopen   test_fopen
#define write   test_write
#define mkstemp test_mkstemp
#define fsync   test_fsync
#define rename  test_rename
#endif
#endif
```

```c
// faults.c
#define FAULTS_IMPLEMENTATION
#include "faults.h"

#include <errno.h>
#include <stdbool.h>

int fail_at, live;

static bool fails(int error) {
    if (fail_at == 0 || --fail_at > 0) return false;
    errno = error;
    return true;
}

void *test_malloc(size_t n) {
    void *p = fails(ENOMEM) ? NULL : malloc(n);
    live += p != NULL;
    return p;
}

char *test_strdup(const char *s) {
    char *p = fails(ENOMEM) ? NULL : strdup(s);
    live += p != NULL;
    return p;
}

void test_free(void *p) {
    live -= p != NULL;
    free(p);
}

FILE *test_fopen(const char *path, const char *mode) { return fails(EMFILE) ? NULL : fopen(path, mode); }

/* A write that never takes more than 10 bytes at once: allowed, and hard on careless callers. */
ssize_t test_write(int fd, const void *data, size_t n) {
    return fails(ENOSPC) ? -1 : write(fd, data, n < 10 ? n : 10);
}

int test_mkstemp(char *name) { return fails(EACCES) ? -1 : mkstemp(name); }
int test_fsync(int fd) { return fails(EIO) ? -1 : fsync(fd); }
int test_rename(const char *from, const char *to) { return fails(EACCES) ? -1 : rename(from, to); }
```
:::

:::solution test_settings.c
```c
// test_settings.c
#define FAULTS_IMPLEMENTATION
#include "faults.h"
#include "settings.h"

#include <dirent.h>
#include <limits.h>

static int failures;
#define CHECK(cond) \
    do { if (!(cond)) { failures++; fprintf(stderr, "%s:%d: failed: %s\n", __FILE__, __LINE__, #cond); } } while (0)

static const char *FILE_NAME = "t/server.conf";
static const char *GOOD = "# office\naddress = 192.0.2.10\nport = 9000\n\nuploads=yes\n";

static void put(const char *text) {
    FILE *f = fopen(FILE_NAME, "wb");
    if (!f || fputs(text, f) == EOF || fclose(f) != 0) { perror(FILE_NAME); exit(1); }
}

static void get(char *buf, size_t size) {
    FILE *f = fopen(FILE_NAME, "rb");
    size_t n = f ? fread(buf, 1, size - 1, f) : 0;
    buf[n] = '\0';
    if (f) fclose(f);
}

static int files_in_t(void) {
    int n = 0;
    DIR *d = opendir("t");
    while (d && readdir(d)) n++;
    if (d) closedir(d);
    return n - 2;                                   /* without . and .. */
}

static int next_fd(void) { int fd = dup(0); close(fd); return fd; }

/* Loads text and compares what is reported with what we expect. */
static void check_load(const char *text, enum result want, const char *report) {
    char got[1024] = "";
    FILE *errs = tmpfile();
    struct settings s;
    settings_init(&s);
    put(text);
    CHECK(settings_load(&s, FILE_NAME, errs) == want);
    rewind(errs);
    got[fread(got, 1, sizeof got - 1, errs)] = '\0';
    fclose(errs);
    if (strcmp(got, report) != 0) {
        failures++;
        fprintf(stderr, "expected: %s     got: %s", report, got);
    }
    if (want != SET_OK) CHECK(s.port == 8080 && strcmp(s.address, "127.0.0.1") == 0);
    settings_free(&s);
}

static void test_numbers(void) {
    long n = -1;
    char text[32];
    for (long i = -70000; i <= 70000; i++) {        /* every one, not a sample */
        snprintf(text, sizeof text, "%ld", i);
        bool ok = parse_number(text, 1, 65535, &n);
        CHECK(ok == (i >= 1 && i <= 65535) && (!ok || n == i));
    }
    const char *bad[] = { "", " 80", "80 ", "+80", "8O", "0x50", "80.0", "99999999999999999999" };
    for (size_t i = 0; i < sizeof bad / sizeof *bad; i++) CHECK(!parse_number(bad[i], 1, LONG_MAX, &n));
}

static void test_files(void) {
    check_load(GOOD, SET_OK, "");
    check_load("", SET_OK, "");
    check_load("port = 80\r\nworkers = 2\r\n", SET_OK, "");
    check_load("port = 80800\nworkers = 8O\nuplaods = no\nuploads = No\njust words\n", SET_INVALID,
               "line 1: port is \"80800\", expected a number from 1 to 65535\n"
               "line 2: workers is \"8O\", expected a number from 1 to 64\n"
               "line 3: unknown setting \"uplaods\"\n"
               "line 4: uploads is \"No\", expected yes or no\n"
               "line 5: expected key = value\n");
    check_load("port = 1\nport = 2\n", SET_INVALID, "line 2: port is set twice\n");
    check_load("address = \x1b[2Jexample\n", SET_INVALID, "line 1: address is \"\\x1b[2Jexample\", expected an IP address\n");
}

/* Fail the first call, then the second, and so on, until a run needs no more calls. */
static void test_every_failure_while_loading(void) {
    int n = 0, fd = next_fd();
    enum result r;
    put(GOOD);
    do {
        struct settings s;
        CHECK(settings_init(&s) == SET_OK);
        int before = live;
        fail_at = ++n;
        r = settings_load(&s, FILE_NAME, stderr);
        bool untouched = s.port == 8080 && strcmp(s.address, "127.0.0.1") == 0;
        CHECK(fail_at > 0 ? r == SET_OK && s.port == 9000 : r == SET_SYSTEM && untouched);
        fail_at = 0;
        CHECK(live == before);
        settings_free(&s);
        CHECK(next_fd() == fd);
    } while (r != SET_OK && n < 100);
    printf("loading: made each of %d calls fail\n", n - 1);
}

static void test_every_failure_while_saving(void) {
    int n = 0, fd = next_fd();
    enum result r;
    char text[512];
    struct settings s;
    CHECK(settings_init(&s) == SET_OK);
    s.port = 1234;
    put("the old file\n");
    do {
        int before = live;
        fail_at = ++n;
        r = settings_save(&s, FILE_NAME);
        get(text, sizeof text);
        if (fail_at > 0) CHECK(r == SET_OK && strstr(text, "port = 1234\n") && strstr(text, "uploads = no\n"));
        else CHECK(r == SET_SYSTEM && strcmp(text, "the old file\n") == 0);
        fail_at = 0;
        CHECK(live == before && next_fd() == fd && files_in_t() == 1);
    } while (r != SET_OK && n < 100);
    settings_free(&s);
    check_load(text, SET_OK, "");                   /* what we save, we can load */
    printf("saving: made each of %d calls fail\n", n - 1);
}

int main(void) {
    test_numbers();
    test_files();
    test_every_failure_while_loading();
    test_every_failure_while_saving();
    printf("%s\n", failures ? "FAILED" : "all tests passed");
    return failures != 0;
}
```

It builds without warnings with GCC 14 and Clang, and passes under AddressSanitizer, UBSan and Valgrind.
:::

> [!CHALLENGE]
> Take [`strbuf` from C3](/tracks/c-foundations/c03-strbuf) and build it with `-include faults.h`, after adding `realloc` to the list. Append to a string until it has to grow, make each allocation fail, and check that the old contents are still there. The classic mistake is `p = realloc(p, n)`, which loses the only pointer to the old block when it fails.

## Quick reference

| Instead of | Use |
|---|---|
| `atoi(text)` | `strtol` with `errno = 0`, `end` and a range |
| ignoring unknown settings | an error that names the line |
| generous defaults | the choice that's safe if nobody decides |
| cleaning up before every `return` | `goto done` and one exit |
| `write(fd, p, n)` once | a loop until everything is written |
| `fopen(path, "w")` over the old file | `mkstemp`, `write`, `fsync`, `close`, `rename` |
| hoping the error code works | `-include faults.h` and make each call fail |

## Self-check

**Q1.** Why does `result` start as `SET_SYSTEM` and not `SET_OK`?

:::answer
So that a forgotten case reports a failure. If it started as success, a `goto done` without setting it would claim that everything went well.
:::

**Q2.** The file has one mistake. Why not apply the good lines and warn about the bad one?

:::answer
Then the server runs with settings nobody wrote. The bad line may be the one that protects you, like `uploads = no`. Keep the old, complete settings and say what's wrong.
:::

**Q3.** Why must the temporary file be in the same folder as the real one?

:::answer
`rename` only works in one step within a file system. `/tmp` is often a different one, and then `rename` fails with `EXDEV`.
:::

**Q4.** What does the fault test check that a fuzzer doesn't?

:::answer
A fuzzer varies the **input** and finds code that can't cope with it. The fault test varies the **system's answers** with input that's perfectly good. The code after a failed `malloc` or `fsync` is never reached by strange input alone.
:::
