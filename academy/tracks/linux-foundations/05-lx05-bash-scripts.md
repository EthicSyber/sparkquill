---
title: "LX5: Bash scripts that fail safely"
group: "Part 2: A running system"
summary: "Turn commands into scripts you can trust: arguments, tests, loops, functions, and stopping cleanly when something goes wrong."
status: outline
---
## What this module will cover

- Arguments, exit codes, `if`, `[[ ]]`, `case`, `for` and `while read`
- Why scripts carry on after an error, and how to stop that
- Functions, `local`, arrays and quoting
- `trap` and `mktemp`: cleaning up however the script ends
- ShellCheck, and testing a script

## Project

**keep**: a backup script that checks its own archives, keeps the last seven and refuses to run twice at once.
