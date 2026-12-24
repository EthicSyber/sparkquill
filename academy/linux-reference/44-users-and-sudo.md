---
title: Users and sudo
group: The system
summary: Creating, locking and removing users, groups, password rules, sudo rules that are really narrow, and who logged in when.
---
```text
$ sudo useradd -m -s /bin/bash -c 'Bo Lin' bo && sudo usermod -aG adm bo
$ id bo
uid=1001(bo) gid=1001(bo) groups=1001(bo),4(adm)
$ getent passwd bo
bo:x:1001:1001:Bo Lin:/home/bo:/bin/bash
$ sudo passwd -S bo
bo L 2026-12-24 0 99999 7 -1
$ sudo chage -l bo | head -2
Last password change                                    : Dec 24, 2026
Password expires                                        : never
```

| Command | Does |
|---|---|
| `useradd -r -s /usr/sbin/nologin app` | an account for a service |
| `usermod -aG group user` | one more group. **Without `-a`, all others are gone** |
| `usermod -L user`, `-U` | lock the password, unlock it |
| `usermod -e 1 user` | the account has expired. This also stops SSH keys |
| `userdel -r user` | remove, with the home folder |
| `passwd -e user` | a new password at the next login |

A new group counts after the next login. `newgrp group` gives you a shell with it now.

> [!PITFALL]
> `usermod -L` locks only the **password**. Somebody with an SSH key still gets in. When a person leaves: `usermod -e 1`, remove the keys, `pkill -u user`, and look for their cron jobs.

## sudo

```text
$ echo 'bo ALL=(root) NOPASSWD: /usr/bin/systemctl restart nginx.service' | sudo tee /etc/sudoers.d/bo > /dev/null
$ sudo chmod 440 /etc/sudoers.d/bo && sudo visudo -c
/etc/sudoers: parsed OK
$ sudo -l -U bo | tail -2
User bo may run the following commands on sparkbox:
    (root) NOPASSWD: /usr/bin/systemctl restart nginx.service
```

A line says: **who**, on which machine, as **whom**, with which options, may do **what**. Always change it with `visudo -f`, and keep a second root shell open while you do. A file with a dot or a `~` in its name is ignored.

These rules give away everything, although they don't look like it:

| Rule | Way to a root shell |
|---|---|
| `/usr/bin/vim`, `less`, `man` | they can start a shell |
| `/usr/bin/find`, `tar`, `awk`, `python3` | they can run commands |
| `/usr/bin/cp`, `tee`, `chmod`, `chown` | they can change `/etc/sudoers` |
| `/opt/app/*` | `*` also fits `../../bin/bash` |
| a script that others can change | they change it |
| `systemctl status x` | shows its output in a pager, and that can start a shell |

A rule without arguments allows **all** arguments. Write the whole command, or `""` for none.

## Who was here?

```text
$ who; w -h | wc -l
2
$ sudo journalctl _COMM=sudo -n 2 --no-pager -o cat | cut -c 1-110
pam_unix(sudo:session): session opened for user root(uid=0) by ubuntu(uid=1000)
ubuntu : TTY=/dev/pts/0 ; PWD=/home/ubuntu ; USER=root ; COMMAND=/usr/bin/journalctl _COMM=sudo -n 2 --no-page
$ sudo userdel -r bo 2>/dev/null; sudo rm /etc/sudoers.d/bo
```
