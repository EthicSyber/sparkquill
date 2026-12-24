---
title: SSH
group: The network
summary: Keys, the agent, the client configuration, tunnels and jump hosts, keys that can do only one thing, a safe server configuration, and what the error messages mean.
---
```text
$ ssh-keygen -t ed25519 -N '' -C 'ada@laptop' -f ~/.ssh/demo
Generating public/private ed25519 key pair.
Created directory '/home/ubuntu/.ssh'.
Your identification has been saved in /home/ubuntu/.ssh/demo
Your public key has been saved in /home/ubuntu/.ssh/demo.pub
The key fingerprint is:
SHA256:5antjgfnMK+5fT5AUJOK9amexIh/U9DfZT3wcmYUOKI ada@laptop
The key's randomart image is:
+--[ED25519 256]--+
|         .o.  ...|
|        o .o + . |
|       o =o.. = .|
|      . oE=. . *+|
|     . oS+o. .=o.|
|    . . Bo+ . .  |
|     . o.X..     |
|      . ==+ o    |
|       .=*+o..   |
+----[SHA256]-----+
$ ssh-keygen -lf ~/.ssh/demo.pub
256 SHA256:5antjgfnMK+5fT5AUJOK9amexIh/U9DfZT3wcmYUOKI ada@laptop (ED25519)
```

Give real keys a passphrase. `ssh-copy-id -i ~/.ssh/demo.pub ada@web1` puts the **public** part on the server. The file without `.pub` never leaves your machine.

## `~/.ssh/config`

```text
Host web1
    HostName 192.0.2.20
    User ada
    IdentityFile ~/.ssh/demo
    IdentitiesOnly yes

Host 10.0.*
    ProxyJump gate.example.org

Host *
    ServerAliveInterval 30
```

The **first** value that fits wins, so the general part belongs at the end. `ssh -G web1` shows what applies.

## Tunnels and other things

| Command | Does |
|---|---|
| `ssh -L 5433:db1:5432 web1` | `localhost:5433` here becomes port 5432 of `db1`, as `web1` sees it |
| `ssh -R 8080:localhost:3000 web1` | port 8080 there becomes port 3000 here |
| `ssh -D 1080 web1` | a SOCKS proxy through `web1` |
| `ssh -J gate web1` | through a jump host |
| `ssh -N -f ...` | only the tunnel, in the background |
| `ssh web1 'cmd' < file` | runs a command, with `file` as its input |
| `sftp`, `scp`, `rsync` | files |

In a session that hangs, type Enter, `~` and `.` to end it.

> [!PITFALL]
> `ssh -A` lends your agent to the server. While you're there, root on that server can log in everywhere as you. Use `-J` instead.

## A key that can do one thing

```text
restrict,command="/usr/local/bin/backup-receive",from="192.0.2.0/24" ssh-ed25519 AAAA... backup@db1
```

In `authorized_keys` on the server. `restrict` forbids tunnels, a terminal and the agent. `$SSH_ORIGINAL_COMMAND` holds what was asked for.

## The server

```text
# /etc/ssh/sshd_config.d/10-local.conf
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
AllowGroups ssh-users
```

```text
$ sudo sshd -t && echo fine
fine
$ sudo sshd -T | grep -E '^(passwordauth|permitroot|maxauth)'
maxauthtries 6
permitrootlogin prohibit-password
passwordauthentication yes
```

`sshd -t` checks the files, and `sshd -T` shows the values in force. The first value counts here, too, and files in `sshd_config.d` are read **before** the rest. Reload with `sudo systemctl reload ssh`, and **keep your session open** until a second one has worked.

## Messages

| Message | Means |
|---|---|
| `Permission denied (publickey)` | the server doesn't take your key. `ssh -v` shows which ones were offered |
| the same, although the key is there | the home folder, `.ssh` or `authorized_keys` can be written by others. The server's log says so |
| `REMOTE HOST IDENTIFICATION HAS CHANGED` | a new machine at this address, or somebody in between. Find out which. Then `ssh-keygen -R NAME` |
| `Too many authentication failures` | your agent offers too many keys: `IdentitiesOnly yes` |
| `Connection refused`, a timeout | see [where does it fail?](/linux-reference/addresses-routes-and-sockets) |
| `kex_exchange_identification: Connection closed` | the server closed at once: too busy, or you're blocked |
