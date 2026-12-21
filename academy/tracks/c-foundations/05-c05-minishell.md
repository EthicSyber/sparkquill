---
title: "C5: minish, a tiny shell"
group: "Part 3: Systems programming"
summary: Build a small Unix shell that runs programs, pipes them together and redirects files, and learn fork, execvp, waitpid, pipe, dup2 and signals.
status: outline
---
## What this module will cover

- How a shell runs a command: `fork`, `execvp` and `waitpid`, and reading the exit status
- Splitting a command line into words, with quotes, using the `strbuf` library from C3
- Built-in commands that must run inside the shell: `cd`, `exit`, `export`
- Redirection with `open` and `dup2`: `<`, `>` and `>>`
- Pipelines with `pipe`: `ls -l | grep .c | wc -l`
- Ctrl+C handling with `sigaction`, so it stops the running program and not the shell
- Why `system()` with user input is dangerous, and how a real shell avoids the problem

## Project

**minish**: an interactive prompt that shows the current folder and the last exit code, runs any program on the `PATH`, supports `cd`, `exit`, redirection and pipelines of any length, and never leaks file descriptors (checked with `ls /proc/self/fd` and Valgrind's `--track-fds=yes`).

Like C1–C4, the full module will include explanations, hints, practice exercises with hidden solutions, the project with a step-by-step solution and tests, a quick-reference table and self-check questions. Until then, [POSIX files and processes](/c-reference/posix-files-and-processes) covers the calls.
