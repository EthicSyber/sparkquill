---
title: "C5: minish, a tiny shell"
group: "Part 3: Systems programming"
summary: Build a small Unix shell that runs programs, pipes them together and redirects files, and learn fork, execvp, waitpid, pipe, dup2 and signals.
labs: [linux-pipes-and-text, bash-basics]
---
## What you'll build

Every command you've typed in a terminal went through a shell. In this module you write one. `minish` shows the current folder and the last exit code, runs any program on the `PATH`, and supports quotes, `$VARIABLES`, redirection and pipelines:

```text
minish:~/play [0]$ ls
fruit.txt
minish:~/play [0]$ sort -r < fruit.txt | head -n 2
pear
fig
minish:~/play [0]$ cat nope.txt
cat: nope.txt: No such file or directory
minish:~/play [1]$ echo "last status was $?"
last status was 1
minish:~/play [0]$ cd ..
minish:~ [0]$ exit
```

It's about 300 lines of C, split into a parser you can unit-test and a runner that talks to the operating system. Once you've written it, you'll know what `bash` is doing when it runs `ls | wc -l`, why `cd` can't be a program, and why a pipeline hangs when someone forgets to close a pipe.

> [!NOTE]
> This module uses POSIX calls, so it runs on Linux, macOS and WSL, not plain Windows. Every file starts with `#define _POSIX_C_SOURCE 200809L` so the declarations are visible under strict `-std=c17` (see [POSIX files and processes](/c-reference/posix-files-and-processes)).

## What you'll learn

- How a shell runs a command: `fork`, `execvp` and `waitpid`
- Reading an exit status with `WIFEXITED`, `WEXITSTATUS` and `WIFSIGNALED`
- Splitting a command line into words, with quotes and `$` expansion, using the `strbuf` from [C3](/tracks/c-foundations/c03-strbuf)
- Built-ins that must run inside the shell: `cd`, `exit`, `export`
- Redirection with `open` and `dup2`
- Pipelines with `pipe`, and why every unused pipe end must be closed
- Ctrl+C with `sigaction`, so it stops the running program and not the shell
- Why `system()` with user input is dangerous

## Step 1: fork, exec, wait

A shell runs a program in three moves:

1. **`fork()`** copies the current process. Both copies carry on from the same line; `fork` returns `0` in the child and the child's process id in the parent.
2. **`execvp(file, argv)`** replaces the child's program with another one, searching the `PATH` for `file`. If it works, it never returns: the code after it is gone.
3. **`waitpid(pid, &status, 0)`** in the parent sleeps until that child ends and collects its exit status.

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <unistd.h>

/* run1 PROGRAM [ARGS...]: runs one program and reports how it ended */
int main(int argc, char *argv[]) {
    if (argc < 2) { fprintf(stderr, "usage: run1 PROGRAM [ARGS...]\n"); return 2; }

    pid_t pid = fork();                           // now there are two processes
    if (pid < 0) { perror("fork"); return 1; }
    if (pid == 0) {                               // the child: become the program
        execvp(argv[1], &argv[1]);                // argv[argc] is NULL, as execvp needs
        perror(argv[1]);                          // only reached if execvp failed
        _exit(127);
    }
    int ws;                                       // the parent: wait for the child
    if (waitpid(pid, &ws, 0) < 0) { perror("waitpid"); return 1; }
    if (WIFEXITED(ws))
        printf("[child %d exited with %d]\n", (int)pid, WEXITSTATUS(ws));
    else if (WIFSIGNALED(ws))
        printf("[child %d killed by signal %d]\n", (int)pid, WTERMSIG(ws));
    return 0;
}
```

```text
$ ./run1 echo hello
hello
[child 29944 exited with 0]
$ ./run1 ls /nope
ls: cannot access '/nope': No such file or directory
[child 29946 exited with 2]
$ ./run1 no-such-program
no-such-program: No such file or directory
[child 29948 exited with 127]
$ ./run1 sh -c 'kill -TERM $$'
[child 29950 killed by signal 15]
```

Three details matter:

- `argv` for `execvp` is an array of strings **ending in `NULL`**. The first entry is the program's own name.
- After a failed `execvp`, the child calls `_exit`, not `exit`. `exit` would flush the stdio buffers the child inherited from the parent, so anything the parent had buffered would be printed twice.
- `127` is the shell convention for "command not found", and `126` for "found but couldn't run". Shells report a program killed by a signal as `128 + signal`, so `$?` is `143` after `SIGTERM`.

> [!PITFALL]
> A parent that never calls `waitpid` leaves **zombies**: finished children whose exit status nobody collected. They show as `<defunct>` in `ps`. A shell must wait for every child it starts.

## Step 2: from a line to words

`execvp` needs an array of words, so the shell's first job is splitting `grep 'two words' < in.txt | sort` into commands, words and redirections. This is the part with the most edge cases, so it lives in `parse.c` with a small interface and its own tests:

```c
// parse.h (excerpt)
enum { MAX_ARGS = 64, MAX_CMDS = 16 };

struct command {
    char *argv[MAX_ARGS + 1];   /* NULL-terminated, ready for execvp */
    int argc;
    char *in;                   /* < file, or NULL */
    char *out;                  /* > or >> file, or NULL */
    int append;                 /* 1 for >> */
};

struct pipeline {
    struct command cmds[MAX_CMDS];
    int ncmds;
    char **words;               /* every string allocated while parsing, freed by pipeline_free */
    size_t nwords, capwords;
};

int parse_line(const char *line, int last_status, struct pipeline *p, char *err, size_t errsize);
void pipeline_free(struct pipeline *p);
```

The tokenizer reads one token at a time: a word, `|`, `<`, `>` or `>>`. Words are built character by character into a `strbuf`, because quotes and variables mean the word in memory isn't a slice of the input:

| Input | Word | Rule |
|---|---|---|
| `'two  words'` | `two  words` | single quotes: everything literal |
| `"hi $USER"` | `hi alice` | double quotes: `$` expands; `\"`, `\\` and `\$` escape |
| `x\ y` | `x y` | a backslash outside quotes escapes the next character |
| `$HOME/notes` | `/home/alice/notes` | `$NAME` is the environment variable (empty if unset) |
| `$?` | `1` | the last exit status |

Unlike `bash`, `minish` never splits a variable's value into several words, so `$GREETING` with the value `hi there` stays one argument. That removes a whole class of quoting bugs.

Every string the parser allocates goes into `p->words`, so `pipeline_free` releases them all with one loop, whatever happened. The parser returns `0` for a pipeline, `1` for an empty line, or `-1` with a message:

```text
minish: missing command before |
minish: missing command after |
minish: expected a file name after >
minish: missing closing '
```

> [!TIP]
> Write `test_parse.c` before the runner. A parser is pure string-in, struct-out code, so it's easy to test under ASan and UBSan with hostile input: unclosed quotes, `| wc`, `ls >`, a line of only spaces.

## Step 3: built-ins

Try writing `cd` as a separate program: it would `chdir` in its own process and exit, and the shell's folder wouldn't change. A process can only change **its own** working directory and environment, so `cd`, `export` and `exit` must run inside the shell, before any `fork`:

```c
// minish.c (excerpt)
if (strcmp(name, "cd") == 0) {
    const char *dir = c->argc > 1 ? c->argv[1] : getenv("HOME");
    if (!dir) { fputs("minish: cd: HOME not set\n", stderr); return 1; }
    if (chdir(dir) != 0) { fprintf(stderr, "minish: cd: %s: %s\n", dir, strerror(errno)); return 1; }
    return 0;
}
```

`export NAME=value` calls `setenv`. Children inherit the environment at `fork`, so the next program sees the variable.

## Step 4: redirection with dup2

A program writes to file descriptor 1 and reads from 0; it doesn't know or care what they point at. `dup2(fd, 1)` makes descriptor 1 point at the same open file as `fd`. Do it in the child, between `fork` and `execvp`, and the program writes to the file:

```c
#define _POSIX_C_SOURCE 200809L
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>

/* Does what `ls -1 / > listing.txt` does */
int main(void) {
    int fd = open("listing.txt", O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) { perror("listing.txt"); return 1; }
    if (dup2(fd, STDOUT_FILENO) < 0) { perror("dup2"); return 1; }   // fd 1 now points at the file
    close(fd);                                                        // fd 1 keeps it open
    execlp("ls", "ls", "-1", "/", (char *)NULL);
    perror("execlp");
    return 127;
}
```

```text
$ ./redir && head -3 listing.txt
bin
bin.usr-is-merged
boot
```

The flags make the three redirections:

| Shell | `open` flags |
|---|---|
| `< file` | `O_RDONLY`, then `dup2(fd, 0)` |
| `> file` | `O_WRONLY \| O_CREAT \| O_TRUNC`, then `dup2(fd, 1)` |
| `>> file` | `O_WRONLY \| O_CREAT \| O_APPEND`, then `dup2(fd, 1)` |

`0644` is the permission for a new file (owner read and write, everyone else read); the user's `umask` can remove bits from it.

## Step 5: pipes

`pipe(fds)` creates a one-way channel: bytes written to `fds[1]` come out of `fds[0]`. For `ls / | wc -l`, the shell creates the pipe, forks twice, points `ls`'s output at the write end and `wc`'s input at the read end:

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

/* Runs: ls / | wc -l */
int main(void) {
    int fds[2];                                   // fds[0] read end, fds[1] write end
    if (pipe(fds) != 0) { perror("pipe"); return 1; }

    pid_t left = fork();
    if (left == 0) {                              // ls writes into the pipe
        dup2(fds[1], STDOUT_FILENO);
        close(fds[0]);
        close(fds[1]);
        execlp("ls", "ls", "/", (char *)NULL);
        _exit(127);
    }
    pid_t right = fork();
    if (right == 0) {                             // wc reads from the pipe
        dup2(fds[0], STDIN_FILENO);
        close(fds[0]);
        close(fds[1]);
        execlp("wc", "wc", "-l", (char *)NULL);
        _exit(127);
    }
    close(fds[0]);                                // the parent uses neither end
    close(fds[1]);
    waitpid(left, NULL, 0);
    waitpid(right, NULL, 0);
    return 0;
}
```

```text
$ ./pipe1
26
```

> [!WARNING]
> `wc` only finishes when it reads end-of-file, and a pipe reports end-of-file only when **every** write end is closed, in every process. If the parent (or `wc` itself) still holds `fds[1]`, `wc` waits forever. Removing the parent's `close(fds[1])` from `minish` makes `printf "a\nb\n" | wc -l` hang until `timeout` kills it. Unused pipe ends are not just leaks; they're deadlocks.

For a pipeline of any length, keep the read end of the previous pipe in a variable as you loop over the commands:

```c
// minish.c (excerpt)
int prev_read = -1;                               /* read end of the previous pipe */
for (int i = 0; i < p->ncmds; i++) {
    int last = i == p->ncmds - 1;
    /* create fds unless last; fork; in the child:
         if (prev_read != -1) dup2(prev_read, 0);
         if (!last)           dup2(fds[1], 1);
       then close every pipe end and execvp */
    if (prev_read != -1) close(prev_read);        /* the child has its own copy now */
    if (!last) { close(fds[1]); prev_read = fds[0]; }
}
```

All the commands run at the same time, and the shell waits for all of them afterwards. The pipeline's status is the **last** command's status, as in `bash` without `set -o pipefail`.

You can check that nothing leaks: a program that lists its own descriptors should see only 0, 1, 2 and the one `ls` opened to read the folder:

```text
minish:~ [0]$ ls /proc/self/fd | cat
0
1
2
3
```

## Step 6: Ctrl+C

Pressing Ctrl+C sends `SIGINT` to every process in the terminal's foreground group: the shell **and** the program it's running. The default action is to end the process, which would close your shell. So the shell catches `SIGINT`, and each child puts the default back before `execvp`:

```c
#define _POSIX_C_SOURCE 200809L
#include <signal.h>
#include <stdio.h>
#include <unistd.h>

static volatile sig_atomic_t got_sigint = 0;

static void on_sigint(int sig) {
    (void)sig;
    got_sigint = 1;                               // only set a flag: nothing else is safe here
}

int main(void) {
    struct sigaction sa = {0};
    sa.sa_handler = on_sigint;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGINT, &sa, NULL);

    printf("pid %d: press Ctrl+C (or run kill -INT %d)\n", (int)getpid(), (int)getpid());
    while (!got_sigint)
        pause();                                  // sleep until any signal arrives
    puts("caught SIGINT, cleaning up and leaving");
    return 0;
}
```

A signal handler can interrupt the program anywhere, even inside `malloc` or `printf`, so it may only call async-signal-safe functions. Setting a `volatile sig_atomic_t` flag is always safe; `printf` is not.

`minish` installs its handler **without** `SA_RESTART`, so Ctrl+C at the prompt makes `getline` fail with `EINTR`. The shell clears the error, prints a newline and shows a fresh prompt. While a program runs, the program gets the signal and stops, and `waitpid` (retried on `EINTR`) reports `128 + 2 = 130`.

> [!NOTE]
> Handlers set with `sigaction` are reset to the default by `execvp`, but a signal set to *ignored* stays ignored. Resetting `SIGINT` to `SIG_DFL` in the child explicitly makes the intent clear and keeps working if you later switch the shell to ignoring it.

## Step 7: why not system()?

C has `system("ls -l")`, which runs a command through `/bin/sh`. It's fine for a fixed string, and dangerous with anything the user typed:

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    const char *name = "notes.txt; echo pwned";   // imagine this came from a web form
    char cmd[256];
    snprintf(cmd, sizeof cmd, "wc -l %s", name);
    return system(cmd);                           // runs wc, then echo: command injection
}
```

The shell parses the whole string, so `;`, `|`, `$(...)` and backticks in `name` run commands. `execvp` has no shell in the way: `argv[1]` is passed to the program as one literal argument, whatever characters it holds. That's why `minish` builds `argv` itself, and why the same rule applies in every language: Python's `subprocess.run([...])` with a list, Rust's `Command::new(...).arg(...)`, and C#'s `ProcessStartInfo.ArgumentList`. The [secure C](/c-reference/secure-c) page lists more.

## Practice

**1.** Why does the child call `_exit(127)` instead of `exit(127)` when `execvp` fails?

:::answer
After `fork`, the child has a copy of the parent's stdio buffers. `exit` flushes them, so any output the parent had buffered but not yet written would appear twice. `_exit` ends the process at once without running `atexit` handlers or flushing stdio.
:::

**2.** In `minish`, `cd` with a redirection (`cd /tmp > out.txt`) ignores the redirection. Why is that the easy choice, and how would a real shell handle it?

:::answer
Built-ins run in the shell process itself, so a `dup2` onto descriptor 1 would redirect the **shell's** output for good. A real shell saves the old descriptor with `dup(1)`, applies the redirection, runs the built-in, then restores it with `dup2(saved, 1)` and closes `saved`.
:::

**3.** Add a `pwd` built-in that prints the working directory, and a `history` built-in that prints the last 20 lines typed, numbered.

:::hint
`pwd` is `getcwd` plus `puts`. For `history`, keep a ring of 20 `char *` copies (`strdup` each line before parsing, `free` the one you overwrite) and print them oldest first.
:::

**4.** Make `minish` support `cmd1 && cmd2` (run `cmd2` only if `cmd1` succeeded) and `cmd1 ; cmd2`.

:::solution
Add `T_AND` and `T_SEMI` tokens to the tokenizer, and split the line into a list of pipelines with the operator that joins each to the next. Run them in order:

```c
// minish.c (excerpt)
for (int i = 0; i < nlist; i++) {
    if (i > 0 && list[i - 1].op == OP_AND && status != 0)
        continue;                                 /* && after a failure: skip */
    status = run_one(&list[i].pipeline, &should_exit);
    if (should_exit) break;
}
```

`a && b && c` skips both `b` and `c` when `a` fails, because the skipped `b` leaves `status` unchanged. Add parser tests for `&&` with a missing command on either side.
:::

## Project solution

> [!PROJECT]
> Build `minish`:
> 1. a prompt showing the folder (with `~` for home) and the last exit code, only when standard input is a terminal, so scripts can be piped in;
> 2. `parse.c` turns a line into a pipeline: words, `'...'`, `"..."`, `\` escapes, `$NAME`, `$?`, `<`, `>`, `>>` and `|`, with clear syntax errors (status 2);
> 3. built-ins `cd`, `exit [N]` and `export NAME=value`;
> 4. pipelines of up to 16 commands; status 127 for a missing program and `128 + signal` for a killed one;
> 5. Ctrl+C stops the running program, or starts a new line at the prompt, and never closes the shell;
> 6. no leaked memory or descriptors (`valgrind --leak-check=full --track-fds=yes`);
> 7. `make test` runs the parser tests and `test.sh` under ASan and UBSan.

:::hint
Build it in this order: `run1` from Step 1 inside a `getline` loop; then the parser and its tests; then built-ins; then redirection; then pipes. Run `test.sh` after each step.
:::

:::solution Project solution
`strbuf.h` and `strbuf.c` are the library from [C3](/tracks/c-foundations/c03-strbuf), copied in unchanged.

`parse.h`:

```c
// parse.h - turn a command line into a pipeline of commands
#ifndef PARSE_H
#define PARSE_H
#include <stddef.h>

enum { MAX_ARGS = 64, MAX_CMDS = 16 };

struct command {
    char *argv[MAX_ARGS + 1];   /* NULL-terminated, ready for execvp */
    int argc;
    char *in;                   /* < file, or NULL */
    char *out;                  /* > or >> file, or NULL */
    int append;                 /* 1 for >> */
};

struct pipeline {
    struct command cmds[MAX_CMDS];
    int ncmds;
    char **words;               /* every string allocated while parsing, freed by pipeline_free */
    size_t nwords, capwords;
};

/* Parses line. $NAME expands to the environment variable and $? to last_status.
   Returns 0 with p filled, 1 for an empty line, or -1 with a message in err.
   Call pipeline_free(p) after 0 or -1. */
int parse_line(const char *line, int last_status, struct pipeline *p, char *err, size_t errsize);
void pipeline_free(struct pipeline *p);

#endif
```

`parse.c`:

```c
// parse.c
#include "parse.h"
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "strbuf.h"

enum token_kind { T_WORD, T_PIPE, T_IN, T_OUT, T_APPEND, T_END };

/* Keeps a parsed string so pipeline_free can release it. Returns 0 or -1. */
static int keep(struct pipeline *p, char *s) {
    if (p->nwords == p->capwords) {
        size_t cap = p->capwords ? p->capwords * 2 : 16;
        char **w = realloc(p->words, cap * sizeof *w);
        if (!w) return -1;
        p->words = w;
        p->capwords = cap;
    }
    p->words[p->nwords++] = s;
    return 0;
}

/* Appends $NAME or $? starting at *s (just after the '$'). Advances *s. */
static int expand(const char **s, int last_status, strbuf *sb) {
    if (**s == '?') {
        (*s)++;
        return sb_appendf(sb, "%d", last_status);
    }
    const char *start = *s;
    while (isalnum((unsigned char)**s) || **s == '_') (*s)++;
    size_t n = (size_t)(*s - start);
    if (n == 0) return sb_append_char(sb, '$');            /* a lone $ stays as it is */
    char name[128];
    if (n >= sizeof name) n = sizeof name - 1;
    memcpy(name, start, n);
    name[n] = '\0';
    const char *value = getenv(name);
    return value ? sb_append(sb, value) : 0;
}

/* Reads one token from *s. For T_WORD, *word gets a new string (caller keeps it). */
static int next_token(const char **s, int last_status, enum token_kind *kind, char **word,
                      char *err, size_t errsize) {
    while (isspace((unsigned char)**s)) (*s)++;
    *word = NULL;
    switch (**s) {
    case '\0': *kind = T_END; return 0;
    case '|':  (*s)++; *kind = T_PIPE; return 0;
    case '<':  (*s)++; *kind = T_IN; return 0;
    case '>':
        (*s)++;
        if (**s == '>') { (*s)++; *kind = T_APPEND; } else *kind = T_OUT;
        return 0;
    default: break;
    }

    strbuf sb;
    if (sb_init(&sb) != 0) { snprintf(err, errsize, "out of memory"); return -1; }
    int rc = 0;
    while (rc == 0 && **s && !isspace((unsigned char)**s) && !strchr("|<>", **s)) {
        char c = *(*s)++;
        if (c == '\'') {                                   /* '...' : everything literal */
            const char *end = strchr(*s, '\'');
            if (!end) { snprintf(err, errsize, "missing closing '"); sb_free(&sb); return -1; }
            rc = sb_append_n(&sb, *s, (size_t)(end - *s));
            *s = end + 1;
        } else if (c == '"') {                             /* "..." : $ expands, \" and \\ escape */
            while (rc == 0 && **s && **s != '"') {
                char d = *(*s)++;
                if (d == '\\' && (**s == '"' || **s == '\\' || **s == '$')) rc = sb_append_char(&sb, *(*s)++);
                else if (d == '$') rc = expand(s, last_status, &sb);
                else rc = sb_append_char(&sb, d);
            }
            if (**s != '"') { snprintf(err, errsize, "missing closing \""); sb_free(&sb); return -1; }
            (*s)++;
        } else if (c == '\\' && **s) {
            rc = sb_append_char(&sb, *(*s)++);
        } else if (c == '$') {
            rc = expand(s, last_status, &sb);
        } else {
            rc = sb_append_char(&sb, c);
        }
    }
    if (rc != 0) { snprintf(err, errsize, "out of memory"); sb_free(&sb); return -1; }
    *kind = T_WORD;
    *word = sb_detach(&sb);
    return 0;
}

int parse_line(const char *line, int last_status, struct pipeline *p, char *err, size_t errsize) {
    memset(p, 0, sizeof *p);
    struct command *cmd = &p->cmds[0];
    p->ncmds = 1;
    const char *s = line;
    for (;;) {
        enum token_kind kind;
        char *word;
        if (next_token(&s, last_status, &kind, &word, err, errsize) != 0) return -1;
        if (word && keep(p, word) != 0) { free(word); snprintf(err, errsize, "out of memory"); return -1; }

        if (kind == T_WORD) {
            if (cmd->argc == MAX_ARGS) { snprintf(err, errsize, "too many arguments"); return -1; }
            cmd->argv[cmd->argc++] = word;
        } else if (kind == T_IN || kind == T_OUT || kind == T_APPEND) {
            char *file;
            enum token_kind k2;
            if (next_token(&s, last_status, &k2, &file, err, errsize) != 0) return -1;
            if (file && keep(p, file) != 0) { free(file); snprintf(err, errsize, "out of memory"); return -1; }
            if (k2 != T_WORD) {
                snprintf(err, errsize, "expected a file name after %s", kind == T_IN ? "<" : kind == T_OUT ? ">" : ">>");
                return -1;
            }
            if (kind == T_IN) cmd->in = file;
            else { cmd->out = file; cmd->append = kind == T_APPEND; }
        } else if (kind == T_PIPE || kind == T_END) {
            if (cmd->argc == 0) {
                if (kind == T_END && p->ncmds == 1 && !cmd->in && !cmd->out) return 1;   /* empty line */
                snprintf(err, errsize, "missing command%s", kind == T_PIPE ? " before |" : p->ncmds > 1 ? " after |" : "");
                return -1;
            }
            if (kind == T_END) return 0;
            if (p->ncmds == MAX_CMDS) { snprintf(err, errsize, "too many commands in the pipeline"); return -1; }
            cmd = &p->cmds[p->ncmds++];
        }
    }
}

void pipeline_free(struct pipeline *p) {
    for (size_t i = 0; i < p->nwords; i++) free(p->words[i]);
    free(p->words);
    memset(p, 0, sizeof *p);
}
```

`minish.c`:

```c
// minish.c - a tiny Unix shell: programs, pipes, redirection, cd, exit, export
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#include "parse.h"

#ifndef PATH_MAX
#define PATH_MAX 4096                                   /* POSIX lets a system leave it undefined */
#endif

static volatile sig_atomic_t interrupted = 0;
static void on_sigint(int sig) { (void)sig; interrupted = 1; }

/* Points fd `target` (0 or 1) at a file. Used in the child, so errors end the child. */
static void redirect(const char *path, int flags, int target) {
    int fd = open(path, flags, 0644);
    if (fd < 0) {
        fprintf(stderr, "minish: %s: %s\n", path, strerror(errno));
        _exit(1);
    }
    if (dup2(fd, target) < 0) { perror("minish: dup2"); _exit(1); }
    close(fd);
}

/* Built-ins change the shell itself, so they can't run in a child. Returns -1 if not one. */
static int builtin(const struct command *c, int *should_exit) {
    const char *name = c->argv[0];
    if (strcmp(name, "exit") == 0) {
        long code = 0;
        if (c->argc > 1) {
            char *end;
            errno = 0;
            code = strtol(c->argv[1], &end, 10);
            if (errno != 0 || end == c->argv[1] || *end != '\0') {
                fprintf(stderr, "minish: exit: %s: numeric argument required\n", c->argv[1]);
                return 2;                                /* bad argument: stay in the shell */
            }
        }
        *should_exit = 1;
        return (int)(code & 0xff);                       /* exit codes are 0-255, as in sh */
    }
    if (strcmp(name, "cd") == 0) {
        const char *dir = c->argc > 1 ? c->argv[1] : getenv("HOME");
        if (!dir) { fputs("minish: cd: HOME not set\n", stderr); return 1; }
        if (chdir(dir) != 0) { fprintf(stderr, "minish: cd: %s: %s\n", dir, strerror(errno)); return 1; }
        return 0;
    }
    if (strcmp(name, "export") == 0) {
        for (int i = 1; i < c->argc; i++) {
            char *eq = strchr(c->argv[i], '=');
            if (!eq || eq == c->argv[i]) { fprintf(stderr, "minish: export: use NAME=value\n"); return 1; }
            *eq = '\0';                                  /* split NAME and value in place */
            int rc = setenv(c->argv[i], eq + 1, 1);
            *eq = '=';
            if (rc != 0) { perror("minish: export"); return 1; }
        }
        return 0;
    }
    return -1;
}

/* Runs every command of the pipeline, connected by pipes. Returns the last command's status. */
static int run_pipeline(const struct pipeline *p) {
    pid_t pids[MAX_CMDS];
    int prev_read = -1;                                  /* read end of the previous pipe */
    for (int i = 0; i < p->ncmds; i++) {
        const struct command *c = &p->cmds[i];
        int fds[2] = {-1, -1};
        int last = i == p->ncmds - 1;
        pid_t pid = -1;
        if (last || pipe(fds) == 0) pid = fork();
        if (pid < 0) {                                   /* pipe or fork failed: tidy up, reap */
            perror("minish: cannot start command");
            if (prev_read != -1) close(prev_read);
            if (fds[0] != -1) { close(fds[0]); close(fds[1]); }
            for (int j = 0; j < i; j++) waitpid(pids[j], NULL, 0);
            return 1;
        }
        if (pid == 0) {                                  /* child */
            struct sigaction dfl = {0};
            dfl.sa_handler = SIG_DFL;                    /* Ctrl+C stops the program, as usual */
            sigaction(SIGINT, &dfl, NULL);
            if (prev_read != -1) { dup2(prev_read, STDIN_FILENO); close(prev_read); }
            if (!last) { dup2(fds[1], STDOUT_FILENO); close(fds[0]); close(fds[1]); }
            if (c->in) redirect(c->in, O_RDONLY, STDIN_FILENO);
            if (c->out) redirect(c->out, O_WRONLY | O_CREAT | (c->append ? O_APPEND : O_TRUNC), STDOUT_FILENO);
            execvp(c->argv[0], c->argv);
            fprintf(stderr, "minish: %s: %s\n", c->argv[0], strerror(errno));
            _exit(errno == ENOENT ? 127 : 126);
        }
        pids[i] = pid;                                   /* parent */
        if (prev_read != -1) close(prev_read);           /* the child has its own copy now */
        if (!last) { close(fds[1]); prev_read = fds[0]; }
    }

    int status = 0;
    for (int i = 0; i < p->ncmds; i++) {
        int ws;
        while (waitpid(pids[i], &ws, 0) < 0) {
            if (errno != EINTR) { perror("minish: waitpid"); return 1; }
        }
        if (i == p->ncmds - 1)
            status = WIFEXITED(ws) ? WEXITSTATUS(ws) : 128 + WTERMSIG(ws);
    }
    return status;
}

static void prompt(int status) {
    char cwd[PATH_MAX];
    const char *home = getenv("HOME");
    if (!getcwd(cwd, sizeof cwd)) strcpy(cwd, "?");
    size_t h = home ? strlen(home) : 0;
    if (h > 1 && strncmp(cwd, home, h) == 0 && (cwd[h] == '/' || cwd[h] == '\0'))
        printf("minish:~%s [%d]$ ", cwd + h, status);
    else
        printf("minish:%s [%d]$ ", cwd, status);
    fflush(stdout);
}

int main(void) {
    struct sigaction sa = {0};
    sa.sa_handler = on_sigint;                           /* no SA_RESTART: Ctrl+C interrupts getline */
    sigemptyset(&sa.sa_mask);
    sigaction(SIGINT, &sa, NULL);

    int interactive = isatty(STDIN_FILENO);
    char *line = NULL;
    size_t cap = 0;
    int status = 0, should_exit = 0;
    while (!should_exit) {
        if (interactive) prompt(status);
        errno = 0;
        if (getline(&line, &cap, stdin) == -1) {
            if (errno == EINTR || interrupted) {         /* Ctrl+C at the prompt: start a new line */
                interrupted = 0;
                clearerr(stdin);
                putchar('\n');
                continue;
            }
            break;                                       /* end of input (Ctrl+D) */
        }
        char err[128];
        struct pipeline p;
        int rc = parse_line(line, status, &p, err, sizeof err);
        if (rc == -1) {
            fprintf(stderr, "minish: %s\n", err);
            status = 2;
        } else if (rc == 0) {
            int b = p.ncmds == 1 ? builtin(&p.cmds[0], &should_exit) : -1;
            status = b >= 0 ? b : run_pipeline(&p);
        }
        pipeline_free(&p);
    }
    free(line);
    if (interactive && !should_exit) putchar('\n');
    return status;
}
```

`test_parse.c`:

```c
// test_parse.c
#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "parse.h"

static struct pipeline p;
static char err[128];

static void check_ok(const char *line) {
    int rc = parse_line(line, 3, &p, err, sizeof err);
    if (rc != 0) { fprintf(stderr, "parse failed for [%s]: %s\n", line, err); exit(1); }
}

int main(void) {
    check_ok("ls -l /tmp");
    assert(p.ncmds == 1 && p.cmds[0].argc == 3);
    assert(strcmp(p.cmds[0].argv[2], "/tmp") == 0 && p.cmds[0].argv[3] == NULL);
    pipeline_free(&p);

    check_ok("grep 'two words' < in.txt | sort -r >> out.txt");
    assert(p.ncmds == 2);
    assert(strcmp(p.cmds[0].argv[1], "two words") == 0 && strcmp(p.cmds[0].in, "in.txt") == 0);
    assert(strcmp(p.cmds[1].out, "out.txt") == 0 && p.cmds[1].append == 1);
    pipeline_free(&p);

    setenv("GREETING", "hi there", 1);
    check_ok("echo $GREETING \"$GREETING!\" '$GREETING' $? $NOPE_NOT_SET x\\ y \"a\\\"b\"");
    char **a = p.cmds[0].argv;
    assert(strcmp(a[1], "hi there") == 0);
    assert(strcmp(a[2], "hi there!") == 0);
    assert(strcmp(a[3], "$GREETING") == 0);                       /* single quotes: literal */
    assert(strcmp(a[4], "3") == 0);                               /* $? */
    assert(strcmp(a[5], "") == 0);                                /* unset: empty word */
    assert(strcmp(a[6], "x y") == 0 && strcmp(a[7], "a\"b") == 0);
    pipeline_free(&p);

    assert(parse_line("   ", 0, &p, err, sizeof err) == 1);
    pipeline_free(&p);

    const char *bad[] = {"| wc", "ls |", "ls >", "echo 'open", "cat < | wc"};
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        assert(parse_line(bad[i], 0, &p, err, sizeof err) == -1);
        pipeline_free(&p);
    }
    assert(parse_line("ls |", 0, &p, err, sizeof err) == -1 && strcmp(err, "missing command after |") == 0);
    pipeline_free(&p);

    assert(parse_line("> out.txt", 0, &p, err, sizeof err) == -1 && strcmp(err, "missing command") == 0);
    pipeline_free(&p);

    puts("all tests passed");
    return 0;
}
```

`test.sh` feeds lines on standard input, which works because the prompt only appears on a terminal:

```bash
#!/bin/sh
# test.sh - feeds lines to minish on stdin and compares what comes out.
set -u
SH=${1:-./minish}
pass=0; fail=0
check() {   # check NAME INPUT EXPECTED
    got=$(printf '%s\n' "$2" | "$SH" 2>&1)
    if [ "$got" = "$3" ]; then pass=$((pass + 1)); else
        fail=$((fail + 1)); printf 'FAIL %s\n  expected: %s\n  got:      %s\n' "$1" "$3" "$got"; fi
}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf 'pear\napple\nfig\n' > "$tmp/fruit.txt"

check "runs a program"     "echo hello"                                   "hello"
check "quotes"             "echo 'a  b' \"c  d\""                           "a  b c  d"
check "pipe"               "printf 'b\\na\\n' | sort"                     "a
b"
check "three-stage pipe"   "cat $tmp/fruit.txt | sort | head -n 1"         "apple"
check "redirect in"        "wc -l < $tmp/fruit.txt"                        "3"
check "redirect out"       "echo one > $tmp/o.txt
echo two >> $tmp/o.txt
cat $tmp/o.txt"                                                             "one
two"
check "status"             "false
echo \$?"                                                                   "1"
check "missing program"    "no-such-program
echo \$?"                                                                   "minish: no-such-program: No such file or directory
127"
check "cd"                 "cd $tmp
pwd"                                                                        "$(cd "$tmp" && pwd -P)"
check "export"             "export COLOR=teal
echo \$COLOR"                                                               "teal"
check "syntax error"       "ls |
echo \$?"                                                                   "minish: missing command after |
2"
check "exit code"          "exit 7"                                         ""
check "bad exit argument"  "exit seven
echo still here \$?"                                                        "minish: exit: seven: numeric argument required
still here 2"
printf 'exit 7\n' | "$SH"; [ $? -eq 7 ] && pass=$((pass + 1)) || { fail=$((fail + 1)); echo "FAIL exit status"; }

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
```

`Makefile`:

```makefile
# Makefile
CC      ?= cc
CFLAGS  ?= -std=c17 -Wall -Wextra -Wpedantic -O2 -g
SAN     := -std=c17 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all
SRC     := parse.c strbuf.c
HDR     := parse.h strbuf.h

.PHONY: all test clean

all: minish

minish: minish.c $(SRC) $(HDR)
	$(CC) $(CFLAGS) minish.c $(SRC) -o $@

test: test_parse.c minish.c $(SRC) $(HDR)
	$(CC) $(SAN) test_parse.c $(SRC) -o test_parse
	./test_parse
	$(CC) $(SAN) minish.c $(SRC) -o minish_san
	./test.sh ./minish_san

clean:
	rm -f minish test_parse minish_san
```

```text
$ make test
cc -std=c17 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all test_parse.c parse.c strbuf.c -o test_parse
./test_parse
all tests passed
cc -std=c17 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all minish.c parse.c strbuf.c -o minish_san
./test.sh ./minish_san
14 passed, 0 failed
$ printf 'printf "a\\nb\\n" | sort -r | cat\n' | valgrind --leak-check=full --track-fds=yes ./minish 2>&1 | grep -E 'FILE DESC|in use|ERROR SUMMARY'
==29717== FILE DESCRIPTORS: 3 open (3 std) at exit.
==29717==     in use at exit: 0 bytes in 0 blocks
==29717== ERROR SUMMARY: 0 errors from 0 contexts (suppressed: 0 from 0)
```
:::

> [!CHALLENGE]
> Add job control lite: a trailing `&` runs the pipeline in the background and prints its process id, and the shell reaps finished background jobs before each prompt with `waitpid(-1, &ws, WNOHANG)`, printing `[done] pid status`. Then read about process groups (`setpgid`, `tcsetpgrp`) to see what full `fg`/`bg` support needs.

## Quick reference

| Need | Use |
|---|---|
| Start a process | `pid_t pid = fork();` (0 in the child) |
| Run a program | `execvp(argv[0], argv)`; `argv` ends with `NULL` |
| Leave a failed child | `_exit(127)` (not `exit`) |
| Wait and read the status | `waitpid(pid, &ws, 0)`, `WIFEXITED`/`WEXITSTATUS`, `WIFSIGNALED`/`WTERMSIG` |
| Redirect a descriptor | `fd = open(...)`, `dup2(fd, 1)`, `close(fd)` |
| Connect two programs | `pipe(fds)`; writer `dup2(fds[1], 1)`, reader `dup2(fds[0], 0)`; close every unused end |
| Change the shell's folder | `chdir(dir)`, only in the shell itself |
| Set a variable for children | `setenv(name, value, 1)` |
| Catch Ctrl+C | `sigaction(SIGINT, ...)` with a handler that sets a `volatile sig_atomic_t` |
| Check for leaked descriptors | `ls /proc/self/fd`, `valgrind --track-fds=yes` |

## Self-check

**Q1.** What does `fork` return, and to whom?

:::answer
`0` in the child, the child's process id (greater than 0) in the parent, and `-1` in the parent if no child could be created.
:::

**Q2.** A pipeline `producer | consumer` hangs after the producer finishes. What's the most likely cause?

:::answer
A write end of the pipe is still open somewhere: in the shell, in the consumer, or in another child that inherited it. The consumer never sees end-of-file until every copy of the write end is closed. Close both ends in every process that doesn't use them.
:::

**Q3.** Why is `cd` a built-in and `ls` not?

:::answer
`cd` must change the shell's own working directory, which only the shell process can do. `ls` only needs to read the directory and print, which any child process can do, so the shell runs it as a separate program.
:::

**Q4.** What's wrong with `snprintf(cmd, sizeof cmd, "rm %s", filename); system(cmd);`?

:::answer
`system` passes the string to `/bin/sh`, so a file name containing `;`, `$(...)` or backticks runs extra commands (command injection), and spaces split the name into several arguments. Use `fork` and `execvp` with an `argv` array (or `posix_spawnp`), which passes the name as one literal argument.
:::
