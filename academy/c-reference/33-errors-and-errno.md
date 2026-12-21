---
title: Errors and errno
group: Standard library
summary: How C functions report failure, errno and perror and strerror, designing your own error codes, exit codes, and cleaning up on every path.
---
## How library functions fail

There are no exceptions. Each function tells you in its return value, and its documentation (`man 3 fopen`) says which value means failure:

| Returns on failure | Examples |
|---|---|
| `NULL` | `malloc`, `fopen`, `strchr` (well, "not found") |
| `-1` | POSIX `open`, `read`, `write`, `fork` |
| `EOF` | `fgetc`, `fclose`, `fputs` |
| fewer items than asked | `fread`, `fwrite` |
| `0` with `errno` set, or a special value | `strtol` (check `errno` and the end pointer) |
| a non-zero error number | `pthread_*` functions (they don't use `errno`) |

## errno

Many functions also store a reason in `errno` (from `<errno.h>`). Rules:

- Read `errno` **only** after a call reported failure; successful calls may leave junk in it.
- Read it **straight away**: the next library call (even `printf`) may change it.
- Set `errno = 0` before calls such as `strtol` that don't have a distinct failure value.

```c
#include <errno.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    FILE *f = fopen("/root/.ssh/id_ed25519", "r");
    if (f == NULL) {
        int err = errno;                                   // save it before anything else
        perror("fopen");                                   // fopen: Permission denied
        fprintf(stderr, "error %d: %s\n", err, strerror(err));
        if (err == ENOENT) fprintf(stderr, "(the file doesn't exist)\n");
        return 1;
    }
    fclose(f);
    return 0;
}
```

| `errno` | `strerror` says |
|---|---|
| `ENOENT` | No such file or directory |
| `EACCES` | Permission denied |
| `EEXIST` | File exists |
| `ENOMEM` | Cannot allocate memory |
| `EINVAL` | Invalid argument |
| `EINTR` | Interrupted system call (retry) |
| `ERANGE` | Numerical result out of range (`strtol` overflow) |

## Your own functions

Pick one convention per project and document each function. Two common ones:

```c
struct config;   /* defined in config.c; callers only hold pointers */

/* 1. Return 0 / -1, with details in a struct or errno. Results go through out-parameters. */
int config_load(const char *path, struct config *out);

/* 2. Return an error enum; 0 is success. Results through out-parameters. */
typedef enum { CFG_OK = 0, CFG_NOT_FOUND, CFG_SYNTAX, CFG_NO_MEMORY } cfg_err;
cfg_err config_parse(const char *text, struct config *out, int *error_line);
const char *cfg_strerror(cfg_err e);
```

An enum makes every failure explicit, and a `switch` over it gets `-Wswitch` checking. Pair it with a function that turns codes into messages.

## Clean up on every path

Most C bugs around errors are leaks or double closes on the failure path. Use one exit point with `goto` (see [control flow](/c-reference/control-flow)), or small functions that each own one resource.

## Exit codes

`return n;` from `main` or `exit(n)` sets the exit status the shell sees as `$?`.

| Code | Conventional meaning |
|---|---|
| `0` / `EXIT_SUCCESS` | success |
| `1` / `EXIT_FAILURE` | general failure |
| `2` | bad usage (wrong arguments) |
| `64`–`78` | BSD `<sysexits.h>`: `EX_USAGE` 64, `EX_NOINPUT` 66, `EX_SOFTWARE` 70, `EX_IOERR` 74… |
| `126` / `127` | (set by the shell) not executable / command not found |
| `128 + n` | (set by the shell) killed by signal `n`: 139 is a segfault (11), 130 is Ctrl+C (2) |

Write messages to `stderr`, start them with the program name, and say what you were doing: `logwatch: /var/log/auth.log: Permission denied`.
