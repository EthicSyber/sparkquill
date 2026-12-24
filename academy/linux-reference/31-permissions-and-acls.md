---
title: Permissions and ACLs
group: Files
summary: Reading and changing modes, what r, w and x mean for folders, umask, SUID, SGID and the sticky bit, ACLs, attributes, and finding out why access is denied.
---
```text
$ cd ~/demo && touch plan && chmod 640 plan && ls -l plan
-rw-r----- 1 ubuntu ubuntu 0 Dec 24 19:33 plan
$ stat -c '%a %A %U:%G' plan
640 -rw-r----- ubuntu:ubuntu
```

Three groups of three: **owner**, **group**, **others**. `r` is 4, `w` is 2, `x` is 1.

| | On a file | On a folder |
|---|---|---|
| `r` | read it | list the names |
| `w` | change its contents | create, rename and **delete** files in it |
| `x` | run it | go through it to what's inside |

So whoever may write to a folder can delete files in it that they can't even read. The kernel uses the **first** group that fits. An owner without rights is refused, even if others may read.

## Changing

| Command | Does |
|---|---|
| `chmod 640 f` | exactly these rights |
| `chmod u+x,o= f` | the owner may run it, others get nothing |
| `chmod -R u=rwX,g=rX,o= d` | `X` sets `x` only for folders and for files that already have it |
| `chown ada:dev f`, `chgrp dev f` | owner and group |
| `umask 027` | what new files **don't** get: here 640 for files and 750 for folders |

## The special bits

| Bit | On a file | On a folder |
|---|---|---|
| SUID `4000` | runs as the owner | |
| SGID `2000` | runs as the group | new files get the group of the folder |
| sticky `1000` | | only the owner of a file can delete it, as in `/tmp` |

```text
$ ls -ld /tmp /usr/bin/passwd
drwxrwxrwt 8 root root   160 Dec 24 19:27 /tmp
-rwsr-xr-x 1 root root 93064 Dec 16 18:33 /usr/bin/passwd
$ mkdir -p team && sudo chgrp adm team && sudo chmod 2770 team && stat -c '%A %U:%G' team
drwxrws--- ubuntu:adm
```

## ACLs: one more person

```text
$ sudo setfacl -m u:www-data:r plan
$ getfacl -c plan
user::rw-
user:www-data:r--
group::r--
mask::r--
other::---
$ ls -l plan
-rw-r-----+ 1 ubuntu ubuntu 0 Dec 24 19:33 plan
$ sudo setfacl -b plan
```

The `+` at the end of the mode says that there's an ACL. `-m d:g:dev:rwX folder` sets a **default** that new files in the folder inherit. The **mask** limits what users and groups in the ACL get. `chmod g=...` changes the mask, which surprises everybody once.

## Attributes

`sudo chattr +i f` makes a file immutable: even root can't change it until `chattr -i`. `lsattr f` shows it. If root gets "Operation not permitted", look here.

## Why is it denied?

```text
$ namei -l /var/lib/private/x 2>&1 | head -6
f: /var/lib/private/x
drwxr-xr-x root root /
drwxr-xr-x root root var
drwxr-xr-x root root lib
drwx------ root root private
                      x - Permission denied
```

`namei -l` shows the rights of **every folder** on the way. One without `x` is enough. If all rights are fine, look at a read-only mount (`findmnt -T file`), at AppArmor (`journalctl -k | grep DENIED`), and at the sandbox of a service (`systemctl cat unit`).
