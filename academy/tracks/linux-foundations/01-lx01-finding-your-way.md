---
title: "LX1: Find your way around"
group: "Part 1: The shell"
summary: Explore a messy folder somebody left behind - move around, list, read, search, copy, rename, delete and archive - and hand it over tidy.
labs: [bash-basics, linux-find-files]
---
## What you'll build

Sam ran a small web server, then left. What remains is a folder called `oldserver`: a website, some logs, backups with odd names, and a file of passwords that should never have been there. You'll explore it from the command line and turn it into a clean `handover` folder, packed into one archive.

There's no script to write yet. The work *is* the commands, and they're the ones you'll use every day on any Linux machine.

## What you'll learn

- How the shell reads a command, and where you are in the filesystem
- `pwd`, `cd` and `ls`, absolute and relative paths, and hidden files
- `cat`, `less`, `head`, `tail` and `file` to see what's inside
- `find` and `du` to locate files by name, size, age and type
- `mkdir`, `cp`, `mv`, `rm` and `ln`, wildcards, and awkward file names
- `tar` to pack a folder into one file, and `man` to look anything up

## Step 1: make the mess

Save this as `make_oldserver.sh` in your home folder. You don't need to understand it yet; by [LX5](/tracks/linux-foundations/lx05-bash-scripts) you will.

```bash
#!/bin/bash
# make_oldserver.sh - build ~/oldserver, a messy folder to explore. Safe to run again: it starts over.
set -eu
cd ~
rm -rf oldserver
mkdir -p oldserver/{notes,logs,www/img,backup,scripts,tmp}
cd oldserver

echo 'Handover notes: the website is in www, backups are in backup. Sorry about the mess. - Sam' > README.txt
printf 'renew the domain\nclean up the logs\nmove the passwords OUT of the notes folder\n' > notes/todo.txt
printf 'Attendees: Sam, Maya\nDecision: archive the old site in January\n' > 'notes/meeting notes.txt'
printf 'db-admin: changeme-2019\nftp: spark1234\n' > notes/.old-passwords.txt

for day in 01 02 03 04 05; do
    for n in 1 2 3 4 5 6; do echo "2026-12-$day 0$n:00:00 INFO job $n finished"; done > "logs/app-2026-12-$day.log"
done
echo '2026-12-04 06:30:12 ERROR disk almost full' >> logs/app-2026-12-04.log
yes '2026-12-05 12:00:00 DEBUG heartbeat ok' | head -c 40000000 > logs/debug.log

echo '<!doctype html><title>Spark Garage</title><h1>Spark Garage</h1>' > www/index.html
echo 'h1 { color: teal }' > www/style.css
echo 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==' | base64 -d > www/img/logo.png
cp www/img/logo.png www/img/banner

tar -czf backup/site-2026-11.tar.gz www
cp backup/site-2026-11.tar.gz backup/site-2026-12.dat

printf '#!/bin/bash\necho "deploying the site"\n' > scripts/deploy.sh
chmod +x scripts/deploy.sh
touch tmp/empty.tmp tmp/report.tmp ./tmp/-old

# fixed dates, so everyone sees the same listing
find . -exec touch -d '2026-11-20 09:00' {} +
touch -d '2026-12-04 06:30' logs/app-2026-12-04.log
touch -d '2026-12-05 12:00' logs/debug.log logs/app-2026-12-05.log
echo "built ~/oldserver"
```

```text
$ bash make_oldserver.sh
built ~/oldserver
```

## Step 2: how a command is read

A command line is split into words at the spaces:

```text
ls   -l   oldserver
│    │    └── argument: what to act on
│    └─────── option: how to do it
└──────────── command: which program to run
```

Options usually start with a dash. One dash takes single letters, which can be joined (`-l -a` is the same as `-la`); two dashes take a whole word (`--all`). Linux is **case-sensitive**: `-r` and `-R` can mean different things, and `Notes` and `notes` are two different names.

## Step 3: where am I?

The shell is always "in" one folder, called the **working directory**. Print it with `pwd`:

```text
$ pwd
/home/ubuntu
```

Everything on a Linux system hangs from one root folder, written `/`. There are no drive letters; a USB stick or a second disk appears as a folder somewhere under `/`. These are the folders worth knowing:

| Folder | What's in it |
|---|---|
| `/home` | one folder per person; yours is `/home/ubuntu`, also written `~` |
| `/etc` | configuration, almost all of it plain text |
| `/var/log` | logs |
| `/usr/bin` | most commands |
| `/tmp` | temporary files, emptied when the machine restarts |
| `/srv` | data this machine serves to others |
| `/root` | the home folder of `root`, the administrator |
| `/proc` | not real files: the kernel's live information about processes |

Move with `cd` (change directory):

```text
$ cd oldserver
$ pwd
/home/ubuntu/oldserver
$ cd notes
$ pwd
/home/ubuntu/oldserver/notes
$ cd ..
$ pwd
/home/ubuntu/oldserver
$ cd /var/log
$ pwd
/var/log
$ cd -
/home/ubuntu/oldserver
```

- `cd notes` is a **relative** path: it starts from where you are.
- `cd /var/log` is an **absolute** path: it starts with `/` and works from anywhere.
- `..` is the folder above, and `.` is this folder.
- `cd -` jumps back to where you just were. `cd` alone goes home.

> [!TIP]
> Press **Tab** while typing a name and the shell completes it. Press it twice to see the choices. It's faster than typing, and a name that won't complete is a name that isn't there. The **Up** arrow brings back earlier commands, and **Ctrl+R** searches them.

## Step 4: look around

```text
$ ls
README.txt  backup  logs  notes  scripts  tmp  www
$ ls -l
total 28
-rw-rw-r-- 1 ubuntu ubuntu   90 Nov 20 09:00 README.txt
drwxrwxr-x 2 ubuntu ubuntu 4096 Nov 20 09:00 backup
drwxrwxr-x 2 ubuntu ubuntu 4096 Nov 20 09:00 logs
drwxrwxr-x 2 ubuntu ubuntu 4096 Nov 20 09:00 notes
drwxrwxr-x 2 ubuntu ubuntu 4096 Nov 20 09:00 scripts
drwxrwxr-x 2 ubuntu ubuntu 4096 Nov 20 09:00 tmp
drwxrwxr-x 3 ubuntu ubuntu 4096 Nov 20 09:00 www
```

`-l` is the long listing. Each line reads like this:

```text
drwxrwxr-x  2   ubuntu ubuntu  4096  Nov 20 09:00  backup
│└───┬───┘  │     │      │      │         │          └ name
│    │      │     │      │      │         └ last changed
│    │      │     │      │      └ size in bytes
│    │      │     │      └ group
│    │      │     └ owner
│    │      └ number of links
│    └ permissions (LX3 explains these)
└ type: d folder, - file, l link
```

Now look in `notes`, first without and then with `-a` (all):

```text
$ ls -l notes
total 8
-rw-rw-r-- 1 ubuntu ubuntu 63 Nov 20 09:00 'meeting notes.txt'
-rw-rw-r-- 1 ubuntu ubuntu 78 Nov 20 09:00  todo.txt
$ ls -la notes
total 20
drwxrwxr-x 2 ubuntu ubuntu 4096 Nov 20 09:00  .
drwxrwxr-x 8 ubuntu ubuntu 4096 Nov 20 09:00  ..
-rw-rw-r-- 1 ubuntu ubuntu   39 Nov 20 09:00  .old-passwords.txt
-rw-rw-r-- 1 ubuntu ubuntu   63 Nov 20 09:00 'meeting notes.txt'
-rw-rw-r-- 1 ubuntu ubuntu   78 Nov 20 09:00  todo.txt
```

A name that starts with a dot is **hidden**: `ls` leaves it out unless you ask. It isn't protected in any way, only out of sight. That's how a file named `.old-passwords.txt` gets forgotten.

`-h` prints sizes for people, and `-t` sorts by time, newest first. Together they answer "what changed last, and how big is it?":

```text
$ ls -lht logs
total 39M
-rw-rw-r-- 1 ubuntu ubuntu 39M Dec  5 12:00 debug.log
-rw-rw-r-- 1 ubuntu ubuntu 240 Dec  5 12:00 app-2026-12-05.log
-rw-rw-r-- 1 ubuntu ubuntu 283 Dec  4 06:30 app-2026-12-04.log
-rw-rw-r-- 1 ubuntu ubuntu 240 Nov 20 09:00 app-2026-12-01.log
-rw-rw-r-- 1 ubuntu ubuntu 240 Nov 20 09:00 app-2026-12-02.log
-rw-rw-r-- 1 ubuntu ubuntu 240 Nov 20 09:00 app-2026-12-03.log
```

One file is 39 MB and the rest are a few hundred bytes. Remember that one.

> [!NOTE]
> A long listing shows the year instead of the time for files more than about six months old, so your dates may look different from these.

## Step 5: read files

`cat` prints a whole file:

```text
$ cat README.txt
Handover notes: the website is in www, backups are in backup. Sorry about the mess. - Sam
$ cat notes/.old-passwords.txt
db-admin: changeme-2019
ftp: spark1234
```

That second file is a finding. Real passwords belong in a password manager, never in a text file.

Never `cat` a file before you know its size: 39 MB of heartbeats would scroll past for a while (**Ctrl+C** stops it). Look at the ends instead:

```text
$ head -n 2 logs/debug.log
2026-12-05 12:00:00 DEBUG heartbeat ok
2026-12-05 12:00:00 DEBUG heartbeat ok
$ tail -n 2 logs/app-2026-12-04.log
2026-12-04 06:00:00 INFO job 6 finished
2026-12-04 06:30:12 ERROR disk almost full
$ wc -l logs/debug.log
1025641 logs/debug.log
```

For anything longer than a screen, use `less logs/debug.log`. It opens instantly, however big the file is. The keys:

| Key | Does |
|---|---|
| Space, `b` | a page down, a page up |
| `g`, `G` | jump to the start, the end |
| `/word` then `n` | search, then the next match |
| `q` | quit |

What about files whose names don't tell you what they are? `file` looks at the contents:

```text
$ file www/img/banner backup/* scripts/deploy.sh
www/img/banner:             PNG image data, 1 x 1, 8-bit/color RGBA, non-interlaced
backup/site-2026-11.tar.gz: gzip compressed data, from Unix, original size modulo 2^32 10240
backup/site-2026-12.dat:    gzip compressed data, from Unix, original size modulo 2^32 10240
scripts/deploy.sh:          Bourne-Again shell script, ASCII text executable
```

`banner` is a PNG image that lost its ending, and `site-2026-12.dat` is a gzip archive. In Linux an ending like `.png` is only a habit; the contents decide what a file is.

## Step 6: find things

`find` walks a folder and everything below it. First say where to look, then what to look for:

```text
$ find . -name '*.log'
./logs/app-2026-12-01.log
./logs/app-2026-12-04.log
./logs/app-2026-12-02.log
./logs/debug.log
./logs/app-2026-12-05.log
./logs/app-2026-12-03.log
$ find . -name '.*' -type f
./notes/.old-passwords.txt
$ find . -type f -size +10M
./logs/debug.log
$ find . -type f -empty
./tmp/report.tmp
./tmp/-old
./tmp/empty.tmp
$ find . -type f -newermt '2026-12-01'
./logs/app-2026-12-04.log
./logs/debug.log
./logs/app-2026-12-05.log
```

`find` prints names in whatever order the disk gives them, so yours may come in a different order.

| Test | Matches |
|---|---|
| `-name '*.log'` | names that fit the pattern (`-iname` ignores case) |
| `-type f`, `-type d` | files, folders |
| `-size +10M` | bigger than 10 MB (`-10M` for smaller) |
| `-newermt DATE` | changed after a date |
| `-mtime -7` | changed in the last 7 days |
| `-empty` | nothing inside |

> [!PITFALL]
> Put quotes around patterns in `find`. Without them the shell replaces `*.log` with matching names in the current folder *before* `find` runs, and you search for the wrong thing.

To see where the space went, `du` (disk usage) adds up folders. `-s` gives one total for each, `-h` makes it readable, and `sort -h` puts the biggest last:

```text
$ du -sh * | sort -h
4.0K    README.txt
4.0K    tmp
8.0K    scripts
12K     backup
16K     notes
24K     www
39M     logs
```

(The `|` sends one command's output into the next. That's the subject of [LX2](/tracks/linux-foundations/lx02-text-and-pipes).)

## Step 7: copy, move and rename

Build the new folder next to the old one. `mkdir -p` makes parent folders as needed and doesn't complain if they exist. The braces are shorthand: the shell expands them into three paths.

```text
$ cd ~
$ mkdir -p handover/{logs,notes}
$ cp -r oldserver/www handover/site
$ cp -v oldserver/logs/app-*.log handover/logs/
'oldserver/logs/app-2026-12-01.log' -> 'handover/logs/app-2026-12-01.log'
'oldserver/logs/app-2026-12-02.log' -> 'handover/logs/app-2026-12-02.log'
'oldserver/logs/app-2026-12-03.log' -> 'handover/logs/app-2026-12-03.log'
'oldserver/logs/app-2026-12-04.log' -> 'handover/logs/app-2026-12-04.log'
'oldserver/logs/app-2026-12-05.log' -> 'handover/logs/app-2026-12-05.log'
```

- `cp -r` copies a folder and everything in it (recursive). `handover/site` didn't exist, so the copy gets that name.
- `-v` (verbose) says what it did.
- `app-*.log` is a **wildcard**. The shell expands it to every matching name, so `cp` receives five file names. `*` is any run of characters, `?` is exactly one, and `[1-3]` is one from a range.

`mv` moves, and renaming is just moving to a new name in the same folder:

```text
$ mv handover/site/img/banner handover/site/img/banner.png
$ cp 'oldserver/notes/meeting notes.txt' handover/notes/meeting-notes.txt
$ cp oldserver/notes/todo.txt handover/notes/
$ ls -R handover
handover:
logs  notes  site

handover/logs:
app-2026-12-01.log  app-2026-12-02.log  app-2026-12-03.log  app-2026-12-04.log  app-2026-12-05.log

handover/notes:
meeting-notes.txt  todo.txt

handover/site:
img  index.html  style.css

handover/site/img:
banner.png  logo.png
```

The meeting notes have a **space** in the name. Without quotes, the shell sees two words and `cp` looks for two files:

```text
$ cp oldserver/notes/meeting notes.txt handover/notes/
cp: cannot stat 'oldserver/notes/meeting': No such file or directory
cp: cannot stat 'notes.txt': No such file or directory
```

Quote any name with spaces, and avoid spaces in names you choose.

> [!PITFALL]
> `cp` and `mv` **overwrite without asking**. Add `-i` (interactive) to be asked first, or `-n` to never overwrite.

## Step 8: delete, carefully

There's no recycle bin here. `rm` deletes, and it's gone. So look first: run `ls` with the same pattern, read the list, then swap `ls` for `rm`.

```text
$ ls -lh oldserver/logs/debug.log oldserver/notes/.old-passwords.txt
-rw-rw-r-- 1 ubuntu ubuntu 39M Dec  5 12:00 oldserver/logs/debug.log
-rw-rw-r-- 1 ubuntu ubuntu  39 Nov 20 09:00 oldserver/notes/.old-passwords.txt
$ rm oldserver/logs/debug.log oldserver/notes/.old-passwords.txt
```

Next, the `tmp` folder. One of its files is named to cause trouble:

```text
$ ls oldserver/tmp
-old  empty.tmp  report.tmp
$ cd oldserver/tmp
$ rm -old
rm: invalid option -- 'o'
Try 'rm ./-old' to remove the file '-old'.
Try 'rm --help' for more information.
```

`rm` took `-old` for options. Give it a path that doesn't start with a dash, or use `--`, which means "no more options":

```text
$ rm ./-old
$ rm -- *.tmp
$ cd ~
$ rmdir oldserver/tmp
```

`rmdir` removes only **empty** folders, which makes it a safe last step. To delete a folder with its contents, use `rm -r`.

> [!PITFALL]
> `rm -rf` deletes everything below a folder, and `-f` (force) silences every question. One stray space is enough: `rm -rf ~ /old`, typed when you meant `~/old`, empties your home folder. Check with `pwd` and `ls` first, never use `-f` out of habit, and take a snapshot of your practice machine before you experiment.

## Step 9: a link to the newest log

A **symbolic link** is a small file that points at another path. Opening the link opens the target:

```text
$ cd handover
$ ln -s logs/app-2026-12-05.log latest.log
$ ls -l latest.log
lrwxrwxrwx 1 ubuntu ubuntu 23 Dec 23 01:06 latest.log -> logs/app-2026-12-05.log
$ head -n 1 latest.log
2026-12-05 01:00:00 INFO job 1 finished
$ cd ~
```

The target is read **relative to the link's own folder**, not to where you're standing. Links are everywhere on Linux: `ls -l /bin` shows that `/bin` itself is one.

## Step 10: pack it up

`tar` puts a folder into one file, and `-z` compresses it with gzip:

```text
$ tar -czf handover.tar.gz handover
$ ls -lh handover.tar.gz
-rw-rw-r-- 1 ubuntu ubuntu 899 Dec 23 01:06 handover.tar.gz
$ tar -tzf handover.tar.gz | head -n 5
handover/
handover/latest.log
handover/notes/
handover/notes/todo.txt
handover/notes/meeting-notes.txt
```

Read the options as a sentence: **c**reate, **z**ipped, into this **f**ile. To look inside, `-t` (list); to unpack, `-x` (extract). Always list an archive from someone else before you extract it. To unpack into another folder:

```text
$ mkdir -p /tmp/try
$ tar -xzf handover.tar.gz -C /tmp/try
$ ls /tmp/try/handover
latest.log  logs  notes  site
$ rm -r /tmp/try
```

## Look anything up

You don't need to remember every option. Nobody does.

```text
$ man ls
LS(1)                                 General Commands Manual                                 LS(1)

NAME
       ls - List directory contents.  Ignore files and directories starting with a '.' by default

SYNOPSIS
       ls  [--help]  [--format]  [-C ] [-l|--long] [-x ] [-T|--tabsize] [-m ] [--zero] [-D|--dired]
       [--hyperlink] [-1 ] [-o ]  [-g  ]  [-n|--numeric-uid-gid]  [--quoting-style]  [-N|--literal]
       [-b|--escape]  [-Q|--quote-name]  [-q|--hide-control-chars]  [--show-control-chars] [--time]
       [-c ] [-u ] [--hide] [-I|--ignore] [-B|--ignore-backups] [--sort] [-S ] [-t ] [-v  ]  [-X  ]
       [-U  ] [-L|--dereference] [--dereference-command-line-symlink-to-dir] [-H|--dereference-com‐
       mand-line] [-G|--no-group] [--author] [-a|--all] [-A|--almost-all]  [-f  ]  [-d|--directory]
...
```

`man` opens in `less`, so the same keys work: `/` to search, `q` to quit. Most commands also have a shorter `--help`. For commands built into the shell itself, such as `cd`, use `help cd`. If you know the job but not the command, search the one-line descriptions:

```text
$ apropos 'working directory'
git-stash (1)        - Stash the changes in a dirty working directory away
gnupwd (1)           - print name of current/working directory
proc_pid_cwd (5)     - symbolic link to current working directory
pwd (1)              - Display the full filename of the current working directory.
pwdx (1)             - report current working directory of a process
rust-pwd (1)         - Display the full filename of the current working directory.
$ type cd du
cd is a shell builtin
du is /usr/bin/du
```

## Practice

Rebuild the folder first with `bash make_oldserver.sh`, so the deleted files are back.

**1.** List every `.sh` or `.html` file below `oldserver`, with one command.

:::hint
`find` joins tests with `-o` (or).
:::

:::solution
```text
$ find oldserver -name '*.sh' -o -name '*.html'
oldserver/www/index.html
oldserver/scripts/deploy.sh
```
:::

**2.** Which app log is bigger than the others, and what's the extra line?

:::hint
`ls -lS` sorts by size, biggest first. `tail` shows the end of a file.
:::

:::solution
```text
$ ls -lS oldserver/logs/app-*.log
-rw-rw-r-- 1 ubuntu ubuntu 283 Dec  4 06:30 oldserver/logs/app-2026-12-04.log
-rw-rw-r-- 1 ubuntu ubuntu 240 Nov 20 09:00 oldserver/logs/app-2026-12-01.log
-rw-rw-r-- 1 ubuntu ubuntu 240 Nov 20 09:00 oldserver/logs/app-2026-12-02.log
-rw-rw-r-- 1 ubuntu ubuntu 240 Nov 20 09:00 oldserver/logs/app-2026-12-03.log
-rw-rw-r-- 1 ubuntu ubuntu 240 Dec  5 12:00 oldserver/logs/app-2026-12-05.log
$ tail -n 1 oldserver/logs/app-2026-12-04.log
2026-12-04 06:30:12 ERROR disk almost full
```

Four logs have the same size, so one that's larger stands out before you've read a single line.
:::

**3.** `backup/site-2026-12.dat` turned out to be a gzip archive. List what's inside without unpacking it.

:::solution
```text
$ tar -tzf oldserver/backup/site-2026-12.dat
www/
www/style.css
www/img/
www/img/logo.png
www/img/banner
www/index.html
```

`tar` doesn't care about the ending either.
:::

**4.** Are the two files in `backup` the same? Find out without opening them.

:::hint
`sha256sum` prints a fingerprint of a file's contents.
:::

:::solution
```text
$ cmp oldserver/backup/site-2026-11.tar.gz oldserver/backup/site-2026-12.dat && echo identical
identical
```

`cmp` prints nothing when two files match, and `&&` runs the next command only if the first one succeeded. Comparing two `sha256sum` lines works too, even when the files are on different machines. So the December "backup" is only a copy of November's.
:::

## Project solution

> [!PROJECT]
> Start again from a fresh `make_oldserver.sh`, and remove the old `handover` folder and archive. Produce `handover/` with: the site in `site`, the banner with its proper ending, the five app logs in `logs`, the to-do list and the renamed meeting notes in `notes`, and a `latest.log` link. From `oldserver`, delete the debug log, the password file and the whole `tmp` folder. Pack it into `handover.tar.gz`, then prove it with `check.sh`.

`check.sh` tests the result, so you can see what's still missing:

```bash
#!/bin/bash
# check.sh - is the handover tidy? Run it after the project: bash check.sh
cd ~ || exit 1
bad=0
want() {   # want "what it checks" command...
    local what=$1; shift
    if "$@" > /dev/null 2>&1; then echo "ok    $what"; else echo "FAIL  $what"; bad=1; fi
}
gone() { [ ! -e "$1" ]; }

want 'the website is in handover/site'           test -f handover/site/index.html
want 'handover/site/img/banner.png has its name' test -f handover/site/img/banner.png
want 'all five app logs are in handover/logs'    test "$(find handover/logs -name 'app-*.log' | wc -l)" -eq 5
want 'the 40 MB debug log is gone'               gone oldserver/logs/debug.log
want 'and was not copied'                        gone handover/logs/debug.log
want 'the password file is gone'                 gone oldserver/notes/.old-passwords.txt
want 'the meeting notes were renamed'            test -f handover/notes/meeting-notes.txt
want 'tmp is gone, odd file name included'       gone oldserver/tmp
want 'latest.log points at the newest app log'   grep -q '2026-12-05' handover/latest.log
want 'handover.tar.gz opens and holds the site'  tar -tzf handover.tar.gz handover/site/index.html
if [ "$bad" -eq 0 ]; then echo 'all checks passed'; else exit 1; fi
```

:::hint
Do the steps in the lesson's order. If a check fails, use `ls -la` on the path it names before changing anything.
:::

:::solution Project solution
```bash
cd ~
bash make_oldserver.sh
mkdir -p handover/{logs,notes}
cp -r oldserver/www handover/site
mv handover/site/img/banner handover/site/img/banner.png
cp oldserver/logs/app-*.log handover/logs/
cp oldserver/notes/todo.txt handover/notes/
cp 'oldserver/notes/meeting notes.txt' handover/notes/meeting-notes.txt
rm oldserver/logs/debug.log oldserver/notes/.old-passwords.txt
rm -r oldserver/tmp
ln -s logs/app-2026-12-05.log handover/latest.log
tar -czf handover.tar.gz handover
```

```text
$ bash check.sh
ok    the website is in handover/site
ok    handover/site/img/banner.png has its name
ok    all five app logs are in handover/logs
ok    the 40 MB debug log is gone
ok    and was not copied
ok    the password file is gone
ok    the meeting notes were renamed
ok    tmp is gone, odd file name included
ok    latest.log points at the newest app log
ok    handover.tar.gz opens and holds the site
all checks passed
```

`rm -r oldserver/tmp` deals with the file called `-old` too: it's reached through its folder, so its name never appears on the command line.
:::

## Quick reference

| Job | Command |
|---|---|
| where am I, go home, go back | `pwd`, `cd`, `cd -` |
| list everything, newest first, readable sizes | `ls -laht` |
| first or last lines, or page through | `head`, `tail`, `less` |
| what kind of file is it | `file NAME` |
| find by name, size, age | `find . -name '*.log' -size +10M -mtime -7` |
| what's using the space | `du -sh * \| sort -h` |
| copy a folder, move or rename | `cp -r A B`, `mv A B` |
| delete a file, an empty folder, a full folder | `rm`, `rmdir`, `rm -r` |
| link, pack, list, unpack | `ln -s TARGET NAME`, `tar -czf`, `tar -tzf`, `tar -xzf` |
| help | `man CMD`, `CMD --help`, `help CMD`, `apropos WORD` |

## Self-check

1. What's the difference between `cd logs` and `cd /logs`?

:::answer
`logs` is relative: a folder called `logs` inside the one you're in. `/logs` is absolute: a folder called `logs` directly under the root of the filesystem, wherever you happen to be.
:::

2. Why did the password file not show up in `ls -l notes`?

:::answer
Its name starts with a dot, so `ls` hides it unless you add `-a`. Hidden only means "not listed by default"; anyone who may read the folder can still see and read it.
:::

3. Who expands `*.log`: the shell, or the command?

:::answer
The shell, before the command starts. `cp *.log x/` really runs `cp` with a list of names. That's why patterns meant for `find` need quotes: they stop the shell so `find` gets the pattern itself.
:::

4. What should you do before running `rm` with a wildcard?

:::answer
Run `ls` with exactly the same pattern and read the list. `rm` has no undo.
:::

## Checkpoint

You can move around, read, search and tidy any folder on a Linux machine, and you know how to look up the rest. Try the [finding files lab](/labs/linux-find-files) to do it against the clock. Next, [LX2](/tracks/linux-foundations/lx02-text-and-pipes) puts small commands together to answer questions about thousands of lines at once.
