---
title: POSIX files and processes
group: Standard library
summary: The Unix calls behind most C tools - file descriptors, open/read/write, stat, directories, fork/exec/wait, pipes, signals and environment - on Linux and macOS.
---
The C standard library stops at `FILE *`. Real tools on Linux and macOS also use **POSIX**: the Unix system interface in headers like `unistd.h`, `fcntl.h`, `sys/stat.h` and `dirent.h`. Windows does not have most of these (use WSL, or the Win32 API).

Put this line **before any `#include`** when you compile with a strict `-std=c17`, or the POSIX names are hidden:

```c
#define _POSIX_C_SOURCE 200809L
```

> [!NOTE]
> With `-std=gnu17` (GCC's default before GCC 15) or `-std=gnu23` (the default from GCC 15), POSIX names are visible without the define. Adding it anyway keeps your code portable to strict builds.

## File descriptors

A **file descriptor** is a small `int` that names an open file, pipe or socket. `0`, `1` and `2` are standard input, output and error. `FILE *` streams sit on top of descriptors and add buffering.

| Call | Does | Returns on error |
|---|---|---|
| `open(path, flags, mode)` | opens or creates a file | `-1` and sets `errno` |
| `read(fd, buf, n)` | reads up to `n` bytes; `0` means end of file | `-1` |
| `write(fd, buf, n)` | writes up to `n` bytes (may write fewer) | `-1` |
| `close(fd)` | releases the descriptor | `-1` |
| `lseek(fd, off, whence)` | moves the file offset | `-1` |
| `dup2(old, new)` | makes `new` a copy of `old` (used for redirection) | `-1` |

## Copying a file with read and write

```c
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>

static int write_all(int fd, const char *buf, size_t n) {
    while (n > 0) {
        ssize_t w = write(fd, buf, n);
        if (w < 0) {
            if (errno == EINTR) continue;   // interrupted by a signal: try again
            return -1;
        }
        buf += w;
        n -= (size_t)w;                     // write may be partial: loop until done
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: %s SRC DST\n", argv[0]); return 2; }
    int in = open(argv[1], O_RDONLY);
    if (in < 0) { perror(argv[1]); return 1; }
    int out = open(argv[2], O_WRONLY | O_CREAT | O_EXCL, 0644);   // O_EXCL: never overwrite
    if (out < 0) { perror(argv[2]); close(in); return 1; }

    char buf[64 * 1024];
    ssize_t r;
    int rc = 0;
    while ((r = read(in, buf, sizeof buf)) != 0) {
        if (r < 0) {
            if (errno == EINTR) continue;
            perror("read"); rc = 1; break;
        }
        if (write_all(out, buf, (size_t)r) < 0) { perror("write"); rc = 1; break; }
    }
    close(in);
    if (close(out) < 0) { perror("close"); rc = 1; }
    return rc;
}
```

Common `open` flags: `O_RDONLY`, `O_WRONLY`, `O_RDWR`, plus `O_CREAT` (create), `O_EXCL` (fail if it exists), `O_TRUNC` (empty it), `O_APPEND` (always write at the end) and `O_CLOEXEC` (close automatically in `exec`). The third argument is the permission mode, such as `0644` or `0600`, and is only used with `O_CREAT`.

## File information with stat

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <sys/stat.h>

int main(void) {
    struct stat st;
    if (stat("/etc/passwd", &st) != 0) { perror("stat"); return 1; }
    printf("size %lld bytes\n", (long long)st.st_size);
    printf("mode %o\n", (unsigned)(st.st_mode & 07777));
    printf("regular file: %d\n", S_ISREG(st.st_mode) != 0);
    printf("world-writable: %d\n", (st.st_mode & S_IWOTH) != 0);
    return 0;
}
```

Use `lstat` to look at a symbolic link itself instead of what it points to, and `fstat` for a descriptor you already have open. Checking a file with `stat` and then opening it is a race (see [secure C](/c-reference/secure-c)): open first, then `fstat` the descriptor.

## Walking a directory

```c
#define _POSIX_C_SOURCE 200809L
#include <dirent.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    DIR *d = opendir("/etc");
    if (!d) { perror("/etc"); return 1; }
    struct dirent *e;
    int count = 0;
    while ((e = readdir(d)) != NULL) {
        if (strcmp(e->d_name, ".") == 0 || strcmp(e->d_name, "..") == 0) continue;
        count++;
    }
    closedir(d);
    printf("%d entries in /etc\n", count);
    return 0;
}
```

`readdir` returns entries in no particular order; collect the names and `qsort` them if you print them. For a whole tree, POSIX has `nftw`, which calls your function for every file.

## Running another program

`fork` makes a copy of the current process. In the child, `exec` replaces the program; the parent `waitpid`s for it to finish.

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    pid_t pid = fork();
    if (pid < 0) { perror("fork"); return 1; }
    if (pid == 0) {                                   // child
        char *args[] = {"echo", "hello from the child", NULL};
        execvp(args[0], args);                        // only returns on failure
        perror("execvp");
        _exit(127);                                   // _exit: skip the parent's atexit and stdio flush
    }
    int status;
    if (waitpid(pid, &status, 0) < 0) { perror("waitpid"); return 1; }
    if (WIFEXITED(status)) printf("child exited with %d\n", WEXITSTATUS(status));
    else if (WIFSIGNALED(status)) printf("child killed by signal %d\n", WTERMSIG(status));
    return 0;
}
```

Output:

```text
hello from the child
child exited with 0
```

> [!WARNING]
> Never build a command line by pasting user input into `system()` or `popen()`: both run `/bin/sh`, so a filename like `x; rm -rf ~` runs the second command. Pass arguments as an array to `execvp` (or `posix_spawnp`) instead.

## Pipes

`pipe(fds)` gives two descriptors: bytes written to `fds[1]` come out of `fds[0]`. A shell runs `ls | wc -l` with a pipe, two forks and `dup2`. To read another program's output, `popen` is the short version, and safe when the command is a fixed string:

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>

int main(void) {
    FILE *p = popen("uname -s", "r");
    if (!p) { perror("popen"); return 1; }
    char line[128];
    if (fgets(line, sizeof line, p)) printf("kernel: %s", line);
    int status = pclose(p);
    printf("status %d\n", status);
    return 0;
}
```

## Signals

A **signal** interrupts a process: `SIGINT` for Ctrl+C, `SIGTERM` to ask it to stop, `SIGPIPE` when writing to a closed pipe. Handlers may only do very little; the safe pattern is to set a flag and check it in your main loop.

```c
#define _POSIX_C_SOURCE 200809L
#include <signal.h>
#include <stdio.h>
#include <unistd.h>

static volatile sig_atomic_t stop = 0;

static void on_signal(int sig) { (void)sig; stop = 1; }

int main(void) {
    struct sigaction sa = {0};
    sa.sa_handler = on_signal;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGINT, &sa, NULL);
    sigaction(SIGTERM, &sa, NULL);

    raise(SIGTERM);                 // pretend someone ran `kill`
    while (!stop) sleep(1);
    puts("shutting down cleanly");
    return 0;
}
```

> [!PITFALL]
> Do not call `printf`, `malloc` or `exit` inside a signal handler. They are not **async-signal-safe** and can deadlock if the signal lands while the main code is inside the same function. `write` and `_exit` are safe.

## Environment and identity

| Call | Gives |
|---|---|
| `getenv("HOME")` | a variable's value, or `NULL` (standard C) |
| `setenv(name, value, 1)` / `unsetenv(name)` | change your own environment |
| `getpid()` / `getppid()` | your process ID and your parent's |
| `getuid()` / `geteuid()` | real and effective user ID (`0` is root) |
| `isatty(STDOUT_FILENO)` | `1` when output goes to a terminal (decide whether to print colour) |
| `getcwd(buf, size)` / `chdir(path)` | working directory |
| `sysconf(_SC_NPROCESSORS_ONLN)` | number of CPUs online |

## Where to look

`man 2 open` shows system calls and `man 3 getline` library functions. On Linux, `man 7 signal` and `man 7 signal-safety` list every signal and the safe calls. The track project [C4](/tracks/c-foundations/c04-logwatch) reads files with these calls, and C5 builds a small shell with `fork`, `execvp`, `pipe` and `dup2`.
