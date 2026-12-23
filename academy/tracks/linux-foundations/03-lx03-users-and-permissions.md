---
title: "LX3: Users and permissions"
group: "Part 1: The shell"
summary: Give a small team a shared folder where everyone can work, nobody can delete another person's files, an auditor can only read, and everyone else is kept out - and prove it.
labs: [linux-permissions, linux-admin-users]
---
## What you'll build

Maya and Tom look after a website together. Ines checks it but mustn't change it. Nobody else should see the files at all. You'll set that up with users, a group, permissions and one access list, in a script called `setup-team.sh`. Then `check.sh` tries things as each person and shows that the rules hold.

## What you'll learn

- What a user, a group and `root` are, and what `sudo` really does
- Reading `-rw-r--r--` at a glance, and changing it with `chmod`, `chown` and `chgrp`
- What `r`, `w` and `x` mean on a folder, which isn't what most people expect
- `umask`, setgid and the sticky bit
- Access lists (ACLs) for the one person who doesn't fit
- Finding risky permissions on a machine you've inherited

> [!NOTE]
> This lesson creates users and changes `/srv`. Do it on your practice machine. To clean up afterwards: `sudo userdel -r NAME` for each user, `sudo groupdel web`, and `sudo rm -r /srv/site`.

## Step 1: who are you?

```text
$ whoami
ubuntu
$ id
uid=1000(ubuntu) gid=1000(ubuntu) groups=1000(ubuntu),4(adm),20(dialout),24(cdrom),25(floppy),27(sudo),29(audio),30(dip),44(video),46(plugdev)
```

Everything on Linux runs as some **user**. The system knows users by number (the **uid**); names are for people. Each user has one main **group** and can be in several others. A group is how you give several people the same access.

```text
$ grep ubuntu /etc/passwd
ubuntu:x:1000:1000:Ubuntu:/home/ubuntu:/bin/bash
```

The seven fields, separated by colons, are: name, `x` (the password's hash is elsewhere), uid, main group's number, a comment, home folder, and shell. Despite its name, `/etc/passwd` holds no passwords and everyone may read it. The hashes are in `/etc/shadow`, which is only for root:

```text
$ cat /etc/shadow
cat: /etc/shadow: Permission denied
```

Many lines in `/etc/passwd` aren't people. Services get their own users, so that a break-in through one of them can't touch the rest. Users for people start at uid 1000.

## Step 2: root, and sudo

`root` (uid 0) is the administrator, and permissions don't stop it. You don't log in as root. You use `sudo` to run **one command** as root:

```text
$ sudo whoami
root
$ sudo head -n 1 /etc/shadow
root:*:20780:0:99999:7:::
```

`sudo` checks that you're allowed to (on Ubuntu, that you're in the group `sudo`), may ask for **your own** password, and records the command in the log. You can become someone else too, which is how you'll test this lesson: `sudo -u maya COMMAND`.

> [!PITFALL]
> `sudo echo hi > /etc/file` fails with "Permission denied". Your own shell opens the file for `>`, before `sudo` starts. Let a program running as root do the writing: `echo hi | sudo tee /etc/file`.

If something fails, read the message before you reach for `sudo`. A file created by root in your own folder is a nuisance to you later on.

## Step 3: create the team

```text
$ sudo groupadd web
$ sudo useradd -m -s /bin/bash maya
$ sudo useradd -m -s /bin/bash tom
$ sudo useradd -m -s /bin/bash ines
$ sudo usermod -aG web maya
$ sudo usermod -aG web tom
$ id maya
uid=1001(maya) gid=1002(maya) groups=1002(maya),1001(web)
$ getent group web
web:x:1001:maya,tom
```

- `-m` makes a home folder, and `-s` sets the shell.
- `usermod -aG` **a**dds the user to a **G**roup. Without the `-a` it *replaces* all their groups.
- These accounts have no password yet, so nobody can log in with one. `sudo passwd maya` would set it.

> [!PITFALL]
> Group changes only count from the **next login**. If you add yourself to a group and still get "Permission denied", log out and in again. `id` shows the groups your current session has.

## Step 4: read permissions

```text
$ echo 'draft' > ~/plan.txt
$ ls -l ~/plan.txt
-rw-rw-r-- 1 ubuntu ubuntu 6 Dec 23 01:06 /home/ubuntu/plan.txt
```

After the first character (the type), there are three groups of three:

```text
-  rw-  rw-  r--   1 ubuntu ubuntu
   │    │    │       │      └ the group
   │    │    │       └ the owner
   │    │    └ everyone else ("other")
   │    └ members of the group
   └ the owner ("user")
```

Linux checks them in order and uses **only the first that fits**: the owner's set if you own the file, else the group's if you're a member, else the last one. What the letters allow depends on whether it's a file or a folder:

| | On a file | On a folder |
|---|---|---|
| `r` | read the contents | list the names in it |
| `w` | change the contents | create, rename and **delete** entries |
| `x` | run it as a program | enter it and reach what's inside |

Read the `w` row again. **Whether you can delete a file depends on the folder, not on the file.** Here root makes a file in your folder that you can't write to:

```text
$ mkdir ~/box
$ echo 'keep out' | sudo tee ~/box/roots-file.txt
keep out
$ sudo chmod 600 ~/box/roots-file.txt
$ ls -l ~/box
total 4
-rw------- 1 root root 9 Dec 23 01:06 roots-file.txt
$ cat ~/box/roots-file.txt
cat: /home/ubuntu/box/roots-file.txt: Permission denied
$ rm -f ~/box/roots-file.txt
$ ls ~/box
```

You couldn't read it, but the folder is yours, so you could delete it.

## Step 5: change permissions

`chmod` changes the mode. With letters, you say who (`u`, `g`, `o`, or `a` for all), then `+`, `-` or `=`, then what:

```text
$ chmod o-r ~/plan.txt
$ ls -l ~/plan.txt
-rw-rw---- 1 ubuntu ubuntu 6 Dec 23 01:06 /home/ubuntu/plan.txt
$ chmod u+x,g=r ~/plan.txt
$ ls -l ~/plan.txt
-rwxr----- 1 ubuntu ubuntu 6 Dec 23 01:06 /home/ubuntu/plan.txt
```

With numbers, you set all nine at once. `r` is 4, `w` is 2 and `x` is 1; add them up for each group of three:

| Mode | Letters | Typical use |
|---|---|---|
| `600` | `rw-------` | private files, SSH keys |
| `640` | `rw-r-----` | configuration with a secret, readable by one service's group |
| `644` | `rw-r--r--` | ordinary files |
| `700` | `rwx------` | private folders |
| `750` | `rwxr-x---` | a folder or program for one group |
| `755` | `rwxr-xr-x` | folders and programs for everyone |

```text
$ chmod 640 ~/plan.txt
$ stat -c '%a %A %U:%G %n' ~/plan.txt
640 -rw-r----- ubuntu:ubuntu /home/ubuntu/plan.txt
```

> [!PITFALL]
> `chmod 777` lets everyone on the machine change the file, including a web server somebody has just broken into. It's never the fix. Ask instead: which *user* runs this, and which *group* should they be in?

`chown` changes the owner, and only root may do it: `sudo chown maya:web file` sets owner and group in one go.

Where do new files get their mode? Programs ask for `666` (files) or `777` (folders), and the **umask** takes bits away:

```text
$ umask
0002
$ touch ~/new.txt; mkdir ~/newdir
$ ls -ld ~/new.txt ~/newdir
-rw-rw-r-- 1 ubuntu ubuntu    0 Dec 23 01:06 /home/ubuntu/new.txt
drwxrwxr-x 2 ubuntu ubuntu 4096 Dec 23 01:06 /home/ubuntu/newdir
```

`0002` removes `w` for others. Ubuntu can leave the group's `w` alone because each person has a main group of their own.

## Step 6: the shared folder

Try the obvious version first: a folder that belongs to the group `web`.

```text
$ sudo mkdir /srv/site
$ sudo chown root:web /srv/site
$ sudo chmod 770 /srv/site
$ ls -ld /srv/site
drwxrwx--- 2 root web 4096 Dec 23 01:06 /srv/site
$ sudo -u maya bash -c 'echo "<h1>Hello</h1>" > /srv/site/index.html'
$ sudo -u maya ls -l /srv/site
total 4
-rw-r--r-- 1 maya maya 15 Dec 23 01:06 index.html
$ sudo -u nobody ls /srv/site
ls: cannot open directory '/srv/site': Permission denied
```

Outsiders are kept out. But look at the group of `index.html`: it's `maya`, not `web`, because new files get their creator's main group. Tom isn't in it:

```text
$ sudo -u tom bash -c 'echo "<p>More</p>" >> /srv/site/index.html'
bash: line 1: /srv/site/index.html: Permission denied
```

The **setgid** bit on a folder fixes this. New files in it take the *folder's* group, and new folders pass the rule on. It's a leading `2`, and shows as `s` in the group's `x` place:

```text
$ sudo chmod 2770 /srv/site
$ ls -ld /srv/site
drwxrws--- 2 root web 4096 Dec 23 01:06 /srv/site
$ sudo -u maya bash -c 'echo "<h1>About</h1>" > /srv/site/about.html'
$ sudo ls -l /srv/site
total 8
-rw-r--r-- 1 maya web  15 Dec 23 01:06 about.html
-rw-r--r-- 1 maya maya 15 Dec 23 01:06 index.html
```

`about.html` belongs to `web`. Existing files aren't changed, so correct the old one by hand:

```text
$ sudo chgrp web /srv/site/index.html
$ sudo ls -l /srv/site/index.html
-rw-r--r-- 1 maya web 15 Dec 23 01:06 /srv/site/index.html
```

But can the group *write* to it? That depends on the umask of whoever made the file, and you can't rely on everybody's being the same. Step 8 deals with that.

## Step 7: a drop folder nobody can wipe

Everyone in `web` has `w` on the folder, so anyone can delete anything. For a shared drop folder you want people to delete **only their own** files. That's the **sticky bit**, a leading `1`. `/tmp` has always worked this way:

```text
$ ls -ld /tmp
drwxrwxrwt 7 root root 140 Dec 23 01:06 /tmp
$ sudo mkdir /srv/site/drop
$ sudo chown root:web /srv/site/drop
$ sudo chmod 3770 /srv/site/drop
$ sudo ls -ld /srv/site/drop
drwxrws--T 2 root web 4096 Dec 23 01:06 /srv/site/drop
$ sudo -u maya bash -c 'echo notes > /srv/site/drop/maya.txt'
$ sudo -u tom rm -f /srv/site/drop/maya.txt
rm: cannot remove '/srv/site/drop/maya.txt': Operation not permitted
```

`3` is setgid (2) plus sticky (1). The `T` at the end means sticky without `x` for others; on `/tmp`, where others do have `x`, it's a small `t`.

## Step 8: one person who doesn't fit

Ines needs to read the site, and nothing more. She isn't the owner, putting her in `web` would let her write, and opening the folder to "others" would let everyone in. Three sets of permissions aren't enough, so use an **access list** (ACL), which adds rules for named users or groups. If the commands are missing, `sudo apt install acl` adds them.

```text
$ sudo setfacl -m u:ines:rx,g::rwx /srv/site
$ sudo setfacl -m d:u:ines:rx,d:g::rwx /srv/site
$ sudo setfacl -m u:ines:r /srv/site/index.html /srv/site/about.html
$ sudo getfacl -p /srv/site
# file: /srv/site
# owner: root
# group: web
# flags: -s-
user::rwx
user:ines:r-x
group::rwx
mask::rwx
other::---
default:user::rwx
default:user:ines:r-x
default:group::rwx
default:mask::rwx
default:other::---
```

- `-m u:ines:rx` modifies the list: the user `ines` may read and enter.
- The `d:` rules are **defaults**. The folder itself isn't affected; every *new* file in it starts with them. `d:g::rwx` also makes new files writable for the group, whatever the umask of the person creating them. That settles the question from Step 6. Files that already exist keep their old mode, and `sudo chmod g+w FILE` fixes those.

```text
$ sudo -u ines cat /srv/site/index.html
<h1>Hello</h1>
$ sudo -u ines bash -c 'echo oops >> /srv/site/index.html'
bash: line 1: /srv/site/index.html: Permission denied
$ sudo ls -l /srv/site
total 12
-rw-r--r--+ 1 maya web   15 Dec 23 01:06 about.html
drwxrws--T  2 root web 4096 Dec 23 01:06 drop
-rw-r--r--+ 1 maya web   15 Dec 23 01:06 index.html
```

A `+` after the mode is the sign that there's more to see with `getfacl`.

> [!PITFALL]
> `ls -l` can't show an access list, so people forget they exist. If permissions look right but don't behave, look for the `+`. Use ACLs for the exception, and groups for the rule.

## Step 9: look for trouble

When you take over a machine, two searches are worth doing on the first day. First, files that **anyone** may change:

```text
$ sudo touch /srv/site/oops.conf && sudo chmod 666 /srv/site/oops.conf
$ sudo find /srv /etc /home -xdev -type f -perm -0002
/srv/site/oops.conf
$ sudo rm /srv/site/oops.conf
```

`-perm -0002` means "at least this bit is set". Second, programs that run as their **owner** no matter who starts them. This is the **setuid** bit, shown as `s` in the owner's `x` place:

```text
$ ls -l /usr/bin/passwd
-rwsr-xr-x 1 root root 93064 Dec 16 18:33 /usr/bin/passwd
$ find /usr -xdev -type f -perm -4000 2> /dev/null
/usr/lib/cargo/bin/sudo
/usr/lib/cargo/bin/su
/usr/lib/openssh/ssh-keysign
/usr/lib/dbus-1.0/dbus-daemon-launch-helper
/usr/bin/gpasswd
/usr/bin/chfn
/usr/bin/umount
/usr/bin/mount
/usr/bin/passwd
/usr/bin/chsh
/usr/bin/su
/usr/bin/sudo.ws
```

`passwd` needs it: you may change your own password, and that means writing to `/etc/shadow`. A handful of setuid programs is normal, and they live in `/usr`. One in `/tmp` or somebody's home folder isn't normal at all: any user who runs it becomes root. (Most Linux systems ignore the bit on scripts.)

## Practice

**1.** What does each of these modes allow: `640`, `711` on a folder, `4755`?

:::answer
- `640`: the owner reads and writes, the group reads, others get nothing.
- `711` on a folder: the owner does everything. Everyone else can enter and open a file **if they know its name**, but can't list the names.
- `4755`: everyone may run it, and it runs as its owner (setuid).
:::

**2.** Make a folder `~/private` that only you can enter, with one command.

:::hint
`mkdir` has an option for the mode. See `man mkdir`.
:::

:::solution
```text
$ mkdir -m 700 ~/private
$ stat -c '%a %n' ~/private
700 /home/ubuntu/private
```
:::

**3.** Tom leaves the company. Stop his access, but keep his files.

:::hint
Think of two ways in: a password, and an SSH key.
:::

:::solution
```text
$ sudo usermod --lock --expiredate 1 tom
$ sudo chage -l tom | grep 'Account expires'
Account expires                                         : Jan 02, 1970
$ sudo gpasswd -d tom web
Removing user tom from group web
```

`--lock` blocks the password, but an SSH key would still work. The expiry date closes the whole account. Taking him out of the group means that a session he still has open is the only thing left to end.
:::

**4.** Which files on the machine belong to Maya?

:::solution
```text
$ sudo find / -xdev -user maya -type f
/home/maya/.bashrc
/home/maya/.bash_logout
/home/maya/.profile
/srv/site/about.html
/srv/site/index.html
/srv/site/drop/maya.txt
```

`-xdev` keeps `find` on this disk, so it skips `/proc` and other mounted file systems.
:::

## Project solution

> [!PROJECT]
> Write `setup-team.sh`: it creates the group, the three users, `/srv/site` and `/srv/site/drop` with the rules from this lesson, and can be run twice without errors. Ines reads the site but can't see into the drop folder. Prove it with `check.sh`, which tries things as each person.

:::hint
To make a step safe to repeat, test first: `getent group web > /dev/null || groupadd web` creates the group only if it's missing. `||` means "if that failed, do this".
:::

:::hint A second hint, about the drop folder
A folder made inside `/srv/site` *after* the default rules exist inherits them, Ines's included. `setfacl -b` removes every ACL from a path.
:::

:::solution Project solution
`setup-team.sh`:

```bash
#!/bin/bash
# setup-team.sh - a shared website folder for a small team. Run as root: sudo bash setup-team.sh
# Safe to run again: it creates what is missing and corrects what is wrong.
set -eu

[ "$(id -u)" -eq 0 ] || { echo "run this with sudo"; exit 1; }

getent group web > /dev/null || groupadd web
for person in maya tom; do
    id "$person" > /dev/null 2>&1 || useradd -m -s /bin/bash "$person"
    usermod -aG web "$person"
done
id ines > /dev/null 2>&1 || useradd -m -s /bin/bash ines   # the auditor: not in the group

mkdir -p /srv/site/drop
chown root:web /srv/site /srv/site/drop
chmod 2770 /srv/site            # team only; new files belong to the group
chmod 3770 /srv/site/drop       # the same, and only owners delete their files

setfacl -m g::rwx,d:g::rwx,u:ines:rx,d:u:ines:rx /srv/site
setfacl -b /srv/site/drop       # ines reads the site, not the drop folder
chmod 3770 /srv/site/drop

echo "/srv/site is ready"
```

`check.sh`:

```bash
#!/bin/bash
# check.sh - try things as each person and compare with what should happen: sudo bash check.sh
bad=0
can()    { if sudo -u "$1" bash -c "$2" > /dev/null 2>&1; then echo "ok    $1 can:    $2"; else echo "FAIL  $1 should be able to: $2"; bad=1; fi; }
cannot() { if sudo -u "$1" bash -c "$2" > /dev/null 2>&1; then echo "FAIL  $1 should NOT be able to: $2"; bad=1; else echo "ok    $1 cannot: $2"; fi; }

cd /
rm -f /srv/site/check.html /srv/site/drop/check.txt
can    maya   'echo "<h1>hi</h1>" > /srv/site/check.html'
can    tom    'echo "<p>more</p>" >> /srv/site/check.html'
can    ines   'cat /srv/site/check.html'
cannot ines   'echo oops >> /srv/site/check.html'
cannot nobody 'ls /srv/site'
can    maya   'echo draft > /srv/site/drop/check.txt'
cannot tom    'rm -f /srv/site/drop/check.txt'
cannot ines   'ls /srv/site/drop'
if [ "$(stat -c %G /srv/site/check.html)" = web ]; then echo 'ok    new files belong to the group web'; else echo 'FAIL  wrong group on new files'; bad=1; fi
rm -f /srv/site/check.html /srv/site/drop/check.txt
if [ "$bad" -eq 0 ]; then echo 'all checks passed'; else exit 1; fi
```


```text
$ sudo bash setup-team.sh
/srv/site is ready
$ sudo bash setup-team.sh
/srv/site is ready
$ sudo bash check.sh
ok    maya can:    echo "<h1>hi</h1>" > /srv/site/check.html
ok    tom can:    echo "<p>more</p>" >> /srv/site/check.html
ok    ines can:    cat /srv/site/check.html
ok    ines cannot: echo oops >> /srv/site/check.html
ok    nobody cannot: ls /srv/site
ok    maya can:    echo draft > /srv/site/drop/check.txt
ok    tom cannot: rm -f /srv/site/drop/check.txt
ok    ines cannot: ls /srv/site/drop
ok    new files belong to the group web
all checks passed
```

The second run changes nothing, which is how a setup script should behave. `check.sh` tests what people can **do**, not which bits are set, so it would catch a mistake you hadn't thought of.
:::

## Quick reference

| Job | Command |
|---|---|
| who am I, which groups | `id`, `id NAME` |
| new user, new group, add to a group | `sudo useradd -m -s /bin/bash NAME`, `sudo groupadd G`, `sudo usermod -aG G NAME` |
| run as root, as someone else | `sudo CMD`, `sudo -u NAME CMD` |
| set a mode, owner and group | `chmod 640 F`, `sudo chown USER:GROUP F` |
| shared folder, new files get its group | `chmod 2770 DIR` |
| only owners may delete | `chmod +t DIR` |
| rule for one more person | `setfacl -m u:NAME:rx PATH`, `getfacl PATH` |
| files anyone may change, setuid programs | `find / -xdev -type f -perm -0002`, `-perm -4000` |

## Self-check

1. You can't write to a file, yet you can delete it. How?

:::answer
Deleting changes the *folder*, so it needs `w` (and `x`) on the folder. The file's own permissions only cover its contents. The sticky bit adds the rule that you must own the file.
:::

2. What does setgid do on a folder?

:::answer
New files and folders inside get the folder's group instead of their creator's main group. That's what makes a shared folder work.
:::

3. Why use `sudo` for single commands instead of logging in as root?

:::answer
You have full power only for the command that needs it, so a slip elsewhere does less damage. Each command is recorded with your name, and no one has to share a root password.
:::

4. `ls -l` shows `-rw-rw-r--+`. What's the plus?

:::answer
The file has an access list with more rules than the mode can show. Read it with `getfacl`.
:::

## Checkpoint

That's the end of Part 1. You can work in the shell, get answers out of text, and decide who may do what. The [permissions lab](/labs/linux-permissions) and the [users lab](/labs/linux-admin-users) practise both sides. Part 2 is about the running system, starting with [LX4](/tracks/linux-foundations/lx04-processes): what's running, and how to stop it.
