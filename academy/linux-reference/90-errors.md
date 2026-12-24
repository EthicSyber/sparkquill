---
title: Errors and what they mean
group: Troubleshooting
summary: The messages you'll meet most in the shell, from the kernel and from tools - with the usual cause and the first command to run.
---
Read the message from the right. The last part is the reason, and the part before it is the thing that it's about.

## From the shell

| Message | Usual cause |
|---|---|
| `command not found` | a typing error, not installed, or not in `PATH`. For your own script: `./script` |
| `Permission denied` for `./script` | not executable (`chmod +x`), or the disk is mounted with `noexec` |
| `bad interpreter`, or `cannot execute: required file not found` | the program in the `#!` line is missing. With line ends from Windows, it's looked for as `bash^M` |
| `syntax error near unexpected token` | often a missing quote or `done` **further up** |
| `[: too many arguments`, `unary operator expected` | a variable without quotes |
| `ambiguous redirect` | `> $file` with an empty name, or one with spaces |
| `Argument list too long` | too many names for one command. Use `find -exec ... +` or `xargs` |
| `unbound variable` | `set -u`, and a variable that isn't set |

```text
$ cd ~; printf '#!/bin/bash\r\necho hi\r\n' > win.sh; chmod +x win.sh; ./win.sh
bash: ./win.sh: /bin/bash^M: bad interpreter: No such file or directory
$ head -1 win.sh | od -c | head -1
0000000   #   !   /   b   i   n   /   b   a   s   h  \r  \n
$ sed -i 's/\r$//' win.sh; ./win.sh
hi
```

## From the kernel

Every program that passes on an error of the kernel uses these words:

| Message | Name | Usual cause, and where to look |
|---|---|---|
| `No such file or directory` | `ENOENT` | the path, a folder on the way, or a link to nowhere |
| `Permission denied` | `EACCES` | rights of the file **or of a folder above**: `namei -l` |
| `Operation not permitted` | `EPERM` | you'd need to be root. As root: `lsattr`, or a missing capability |
| `Device or resource busy` | `EBUSY` | still in use: `lsof +D`, `fuser -vm` |
| `No space left on device` | `ENOSPC` | `df -h`, and also `df -i`. It can be inotify, too |
| `Read-only file system` | `EROFS` | mounted so, or the kernel did it after an error: `dmesg` |
| `Too many open files` | `EMFILE` | `ulimit -n`, `LimitNOFILE=`, or a program that forgets to close |
| `Cannot allocate memory` | `ENOMEM` | `free -h`, or the limit of the cgroup |
| `Resource temporarily unavailable` | `EAGAIN` | no more processes allowed: `ulimit -u`, `TasksMax=` |
| `Text file busy` | `ETXTBSY` | the program is running. Write a new file, and `mv` it |
| `Invalid cross-device link` | `EXDEV` | a hard link or `rename` between two file systems |
| `Stale file handle` | `ESTALE` | a network share has gone. Mount it again |
| `Broken pipe` | `EPIPE` | the reader has stopped. With `head`, that's normal |
| `Connection refused` | `ECONNREFUSED` | nothing listens there |
| `No route to host` | `EHOSTUNREACH` | the routing, or a firewall that says no |
| `Address already in use` | `EADDRINUSE` | somebody has the port: `ss -tlnp` |

## Exit statuses

| Status | Means |
|---|---|
| 0 | fine |
| 1, 2 | a normal failure, a wrong call |
| 124 | `timeout` has ended it |
| 126, 127 | found but not executable, not found |
| 130 | Ctrl+C (128 + 2) |
| 137 | `KILL` (128 + 9): often the OOM killer. `journalctl -k -g oom` |
| 139 | a crash, `SEGV` (128 + 11) |
| 141 | `PIPE` (128 + 13) |
| 143 | `TERM` (128 + 15) |

## No message at all?

`echo $?` shows the status. `strace -f cmd 2>&1 | grep -E 'E[A-Z]+ ' | tail` shows the last errors that the program got from the kernel. For a service, `journalctl -u NAME -b` has its output.
