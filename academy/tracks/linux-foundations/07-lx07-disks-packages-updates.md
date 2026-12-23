---
title: "LX7: Disks, packages and updates"
group: "Part 2: A running system"
summary: Add a disk, mount it so it survives a restart, fill it up on purpose and rescue it, then install, inspect, undo and automatically update the software on the machine.
labs: [linux-disk-space]
---
## What you'll build

A data disk that's mounted at every boot, and `diskcheck.sh`, which warns you before a disk is full, whether it runs out of space or out of room for more files. On the way you'll fill a disk completely and get it working again.

## What you'll learn

- Disks, partitions, file systems and mounts, and how they fit together
- `/etc/fstab`, without locking yourself out of the machine
- The two ways a disk can be full
- Making a file system bigger while it's in use
- `apt`: finding, installing, holding and undoing packages
- Automatic security updates, and what still needs a restart

## Step 1: a disk to practise with

You need a second disk. A cloud provider or a virtual machine can add one, but there's an easier way: a **file** that pretends to be a disk. Everything you do with it works the same on a real one.

```text
$ mkdir -p ~/disk && cd ~/disk
$ truncate -s 200M data.img
$ disk=$(sudo losetup --find --show data.img)
$ echo "$disk"
/dev/loop0
$ lsblk "$disk"
NAME  MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
loop0   7:0    0  200M  0 loop
```

`losetup` connects a file to a **loop device**, and from then on Linux treats it as a disk. `lsblk` lists disks; without a name, it shows all of them. On a real machine the first one is `/dev/sda`, `/dev/vda` or `/dev/nvme0n1`, and its **partitions** have numbers: `/dev/sda1`, `/dev/nvme0n1p1`.

> [!PITFALL]
> The next command erases whatever is on the disk you name. On a real machine, run `lsblk -f` first and make sure that the disk has no file system and no mount point. There's no undo.

## Step 2: a file system

A new disk is only a long row of blocks. A **file system** adds the structure for names, folders and permissions. `ext4` is Ubuntu's usual choice:

```text
$ sudo mkfs.ext4 -q -L data "$disk"
$ sudo blkid "$disk"
/dev/loop0: LABEL="data" UUID="9a32111a-10c5-494c-a72a-b9413133a165" BLOCK_SIZE="4096" TYPE="ext4"
```

`-L` gives it a label. The **UUID** is a unique number for this file system. Names such as `/dev/sdb` can change when you add a disk, but the UUID stays the same.

## Step 3: mount it

To use a file system, attach it to a folder, the **mount point**:

```text
$ sudo mkdir -p /srv/data
$ sudo mount "$disk" /srv/data
$ findmnt /srv/data
TARGET    SOURCE     FSTYPE OPTIONS
/srv/data /dev/loop0 ext4   rw,relatime
$ df -h /srv/data
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop0      172M  152K  158M   1% /srv/data
$ sudo chown ubuntu:ubuntu /srv/data
$ echo 'first file' > /srv/data/hello.txt
```

From now on, everything below `/srv/data` is on the new disk. `df` (disk free) shows the space per file system; `du` adds up folders.

> [!NOTE]
> Files that were in the folder before you mounted something on it are hidden, not deleted. They come back when you unmount. If a disk's numbers don't add up, that may be why.

## Step 4: mount it at every boot

A mount lasts until the machine restarts. `/etc/fstab` lists what to mount at boot, with six fields per line. For a real disk you'd write:

```text
UUID=16ac31bf-3e86-4d37-bd24-f7a68a405f31  /srv/data  ext4  defaults,nofail  0  2
└ which file system                        │          │     │                │  └ check it at boot, after /
                                           │          │     └ options        └ old backup flag, leave it 0
                                           │          └ type
                                           └ where
```

Our disk is a file, so its line names the file and uses the option `loop`, which does the `losetup` step for you. Unmount first, then test the line **before** you ever restart:

```text
$ sudo umount /srv/data
$ sudo losetup -d "$disk"
$ ls /srv/data
$ echo "$HOME/disk/data.img /srv/data ext4 loop,nofail 0 2" | sudo tee -a /etc/fstab
/home/ubuntu/disk/data.img /srv/data ext4 loop,nofail 0 2
$ sudo systemctl daemon-reload
$ sudo findmnt --verify 2>&1 | grep errors
0 parse errors, 0 errors, 1 warning
$ sudo mount -a
$ cat /srv/data/hello.txt
first file
```

`mount -a` mounts everything in `fstab` that isn't mounted yet. If it's silent and your file is back, the line is right. (The warning only says that this "disk" is a file.)

> [!PITFALL]
> A mistake in `fstab` can stop the machine from booting. The option **`nofail`** says "carry on without this disk if it's missing", so use it for everything except the system disk. And always test with `sudo mount -a`.

If `umount` says the target is busy, someone is using it. `sudo lsof +f -- /srv/data` shows who. Often it's your own shell, standing in the folder.

## Step 5: full, the usual way

```text
$ head -c 170M /dev/zero > /srv/data/video.bin
head: error writing 'standard output': No space left on device
$ df -h /srv/data
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop0      172M  158M  132K 100% /srv/data
$ cp /usr/bin/bash /srv/data/
cp: error writing '/srv/data/bash': No space left on device
```

"No space left on device" causes odd problems. Services can't write logs or temporary files, databases stop, and sometimes you can't log in. Look for the cause in this order:

```text
$ df -h /srv/data
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop0      172M  158M  132K 100% /srv/data
$ sudo du -xh --max-depth=1 /srv/data | sort -h | tail -n 3
16K     /srv/data/lost+found
158M    /srv/data
$ sudo find /srv/data -xdev -type f -size +50M -exec ls -lh {} +
-rw-rw-r-- 1 ubuntu ubuntu 157M Dec 23 01:21 /srv/data/video.bin
```

`-x` and `-xdev` stay on this disk. Then check for deleted files that are still open (`sudo lsof +L1`, from [LX4](/tracks/linux-foundations/lx04-processes)). On a server, the usual suspects are logs (`journalctl --disk-usage`), old packages (`sudo apt clean`), container images and forgotten backups.

> [!NOTE]
> `df` may show 100% while `Used` is less than `Size`. ext4 keeps 5% back for root, so that services running as root can still write when users have filled the disk.

## Step 6: full, the strange way

Each file also needs an **inode**, the record with its owner, mode and dates. ext4 creates a fixed number of them. Millions of tiny files can use them all up while there's plenty of space left. Here's a small disk with room for few files:

```text
$ truncate -s 20M tiny.img && mkfs.ext4 -q -N 256 tiny.img
$ sudo mkdir -p /mnt/tiny && sudo mount -o loop tiny.img /mnt/tiny && sudo chown ubuntu /mnt/tiny
$ for n in {1..300}; do touch /mnt/tiny/session-$n 2>> errors.txt || break; done
$ cat errors.txt
touch: cannot touch '/mnt/tiny/session-245': No space left on device
$ df -h /mnt/tiny
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop1       16M  160K   15M   2% /mnt/tiny
$ df -i /mnt/tiny
Filesystem     Inodes IUsed IFree IUse% Mounted on
/dev/loop1        256   256     0  100% /mnt/tiny
```

The same message, with only a few percent of the space used. `df -i` shows the reason. To find the folder with too many files, count them: `sudo du --inodes -x / | sort -n | tail`. Session files, mail queues and caches are the usual ones.

```text
$ sudo umount /mnt/tiny
$ rm tiny.img errors.txt
```

## Step 7: make it bigger

First make the disk bigger, then the file system on it. The safe order is: unmount, check, grow, mount again.

```text
$ sudo umount /srv/data
$ truncate -s 400M data.img
$ sudo e2fsck -f -p data.img
data: 15/51200 files (0.0% non-contiguous), 47583/51200 blocks
$ sudo resize2fs data.img 2>&1 | tail -n 2
The filesystem on data.img is now 102400 (4k) blocks long.
$ sudo mount /srv/data
$ df -h /srv/data
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop0      359M  158M  174M  48% /srv/data
```

ext4 can also grow while it's **mounted**, which is what you'd do on a server that has to stay up. There, you make the disk bigger in the cloud provider's console, grow the partition with `sudo growpart /dev/sda 1`, and then run `sudo resize2fs /dev/sda1`. Making a file system *smaller* is a different matter. It has to be unmounted, and you want a backup.

## Step 8: packages

Software comes from Ubuntu's archive as **packages**. `apt` downloads them, along with everything they need, and checks their signatures. Below it, `dpkg` keeps track of every file. (`apt` prints a lot more than this; only the lines that matter are shown.)

```text
$ apt show cowsay 2> /dev/null | grep -E '^(Package|Version|Section|Description)'
Package: cowsay
Version: 3.03+dfsg2-8build1
Section: universe/games
Description: configurable talking cow
$ sudo apt install -y cowsay 2> /dev/null | grep -E 'Installing|cowsay'
Installing:
  cowsay
  filters  cowsay-off
  Upgrading: 0, Installing: 1, Removing: 0, Not Upgrading: 3
Selecting previously unselected package cowsay.
Preparing to unpack .../cowsay_3.03+dfsg2-8build1_all.deb ...
Unpacking cowsay (3.03+dfsg2-8build1) ...
Setting up cowsay (3.03+dfsg2-8build1) ...
$ /usr/games/cowsay 'It works'
 __________
< It works >
 ----------
        \   ^__^
         \  (oo)\_______
            (__)\       )\/\
                ||----w |
                ||     ||
```

The questions you'll ask most:

```text
$ dpkg -S /usr/bin/ss
iproute2: /usr/bin/ss
$ dpkg -L cowsay | head -n 5
/.
/usr
/usr/games
/usr/games/cowsay
/usr/share
$ apt policy bash
bash:
  Installed: 5.3-2ubuntu1
  Candidate: 5.3-2ubuntu1
  Version table:
 *** 5.3-2ubuntu1 500
        500 http://archive.ubuntu.com/ubuntu resolute/main amd64 Packages
        100 /var/lib/dpkg/status
```

| Question | Command |
|---|---|
| what's it called? | `apt search WORD` |
| which package owns this file? | `dpkg -S /path` |
| which files did it install? | `dpkg -L NAME` |
| which version do I have, which could I get, from where? | `apt policy NAME` |
| what's installed? | `apt list --installed` |
| what can be updated? | `apt list --upgradable` |

Every change is recorded, and with the version of `apt` in Ubuntu 26.04 you can take one back:

```text
$ apt history-list
ID Command line             Date and Time          Action    Changes

0  install -y cowsay        2026-12-23  01:21:40   Install   1
$ sudo apt history-undo 0 -y 2> /dev/null | grep -E 'REMOVING|Removing|cowsay'
REMOVING:
  cowsay
  Upgrading: 0, Installing: 0, Removing: 1, Not Upgrading: 0
Removing cowsay (3.03+dfsg2-8build1) ...
$ ls /usr/games/cowsay
ls: cannot access '/usr/games/cowsay': No such file or directory
```

- `apt remove X` leaves the settings in `/etc`; `apt purge X` deletes them too.
- `apt autoremove` removes packages that were only needed by something that's gone. Read its list before you agree.
- `sudo apt-mark hold X` keeps a package at its version, `unhold` lets it go. A held package gets no security fixes either, so write down why you did it.

> [!PITFALL]
> Adding other people's archives, or running `curl ... | sudo bash`, gives them **root** on your machine, today and with every update. Prefer Ubuntu's own packages. If you do need another source, use the project's official one, and tie its key to that source with `Signed-By`.

## Step 9: updates without you

Most break-ins through software use holes that had been fixed long before. Ubuntu installs security updates by itself, every day, with `unattended-upgrades`:

```text
$ cat /etc/apt/apt.conf.d/20auto-upgrades
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
$ systemctl list-timers 'apt-*' | head -n 3
NEXT                            LEFT LAST PASSED UNIT                    ACTIVATES
Wed 2026-12-23 06:01:22 UTC 4h 39min -         - apt-daily-upgrade.timer apt-daily-upgrade.service
Wed 2026-12-23 17:57:16 UTC      16h -         - apt-daily.timer         apt-daily.service
```

Both lines should end in `"1"`. The rules are in `/etc/apt/apt.conf.d/50unattended-upgrades`, and what happened is in `/var/log/unattended-upgrades/`.

An update replaces files on disk, but a running program still uses the old ones. Two checks tell you what's left to do:

```bash
ls /var/run/reboot-required
sudo needrestart
```

If the file exists, the kernel or a core library changed and the machine needs a restart. `needrestart` lists services that still run old code and offers to restart them. Plan a regular time for restarts, instead of letting machines run for years without one. Uptime isn't a prize; it's a list of kernel fixes you don't have.

For everything that isn't a security fix, update by hand and read what it wants to do: `sudo apt update && sudo apt upgrade`.

## Practice

**1.** How much space do the package files in `/var/cache/apt` use, and how do you free it?

:::solution
```text
$ sudo du -sh /var/cache/apt/archives
12K     /var/cache/apt/archives
$ sudo apt clean
$ sudo du -sh /var/cache/apt/archives
12K     /var/cache/apt/archives
```

This machine is new, so there's nothing to gain. After a year of updates it can be a gigabyte or more.
:::

**2.** Which package does the command `lsblk` come from?

:::hint
`command -v lsblk` prints its path.
:::

:::solution
```text
$ dpkg -S "$(command -v lsblk)"
util-linux: /usr/bin/lsblk
```
:::

**3.** `/srv/data` should be read-only while you copy it. Change it without unmounting, prove it, and change it back.

:::hint
`mount` takes `-o remount,ro`.
:::

:::solution
```text
$ sudo mount -o remount,ro /srv/data
$ touch /srv/data/test
touch: cannot touch '/srv/data/test': Read-only file system
$ sudo mount -o remount,rw /srv/data
$ touch /srv/data/test && echo 'writable again'
writable again
```

Linux does the same by itself when it finds errors on a disk. If a file system is suddenly read-only, look at `sudo dmesg | tail` before you do anything else.
:::

## Project solution

> [!PROJECT]
> Write `diskcheck.sh [-w PERCENT] [FOLDER...]`. For each real disk, or each folder you name, it says whether the used **space** or the used **inodes** have reached the limit (80 percent unless told otherwise), and ends with status 1 if any has. `check.sh` tries it on a tiny disk that it fills in both ways.

:::hint
`df --output=pcent,ipcent,target` prints exactly those columns. `-x tmpfs` leaves out file systems that live in memory. `${space%\%}` cuts off the percent sign.
:::

:::solution Project solution
`diskcheck.sh`:

```bash
#!/bin/bash
# diskcheck.sh - warn before a disk is full
# Usage: diskcheck.sh [-w PERCENT] [FOLDER...]    without folders it checks every real disk
set -euo pipefail

limit=80
while getopts 'w:' option; do
    case $option in
        w) limit=$OPTARG ;;
        *) echo "usage: diskcheck.sh [-w PERCENT] [FOLDER...]" >&2; exit 2 ;;
    esac
done
shift $((OPTIND - 1))
[[ $limit =~ ^[0-9]+$ ]] || { echo "-w needs a whole number" >&2; exit 2; }

if [[ $# -gt 0 ]]; then where=(-- "$@"); else where=(-x tmpfs -x devtmpfs -x efivarfs -x squashfs); fi
table=$(df --output=pcent,ipcent,target "${where[@]}")

status=0
while read -r space inodes folder; do
    space=${space%\%} inodes=${inodes%\%}
    [[ $inodes =~ ^[0-9]+$ ]] || inodes=0          # some file systems don't count inodes
    if (( space >= limit )); then
        echo "WARNING: $folder is $space% full"
        status=1
    elif (( inodes >= limit )); then
        echo "WARNING: $folder has used $inodes% of its inodes (too many small files)"
        status=1
    else
        echo "ok: $folder, $space% of space and $inodes% of inodes used"
    fi
done < <(tail -n +2 <<< "$table")
exit "$status"
```

`check.sh`:

```bash
#!/bin/bash
# check.sh - try diskcheck.sh on a tiny disk made for the purpose: sudo bash check.sh
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'umount "$work/disk" 2> /dev/null; rm -rf "$work"' EXIT
bad=0
expect() {   # expect "what" STATUS TEXT
    local out status=0
    out=$(bash "$here/diskcheck.sh" "$work/disk") || status=$?
    if [[ $status -eq $2 && $out == *"$3"* ]]; then echo "ok    $1"; else echo "FAIL  $1: status $status, $out"; bad=1; fi
}

mkdir "$work/disk"
truncate -s 20M "$work/disk.img"
mkfs.ext4 -q -N 256 "$work/disk.img"
mount -o loop "$work/disk.img" "$work/disk"

expect 'an empty disk is fine' 0 'ok:'
head -c 16M /dev/zero > "$work/disk/big" 2> /dev/null
expect 'a full disk is reported' 1 'full'
rm "$work/disk/big"
for n in {1..230}; do : > "$work/disk/$n"; done
expect 'and so is running out of inodes' 1 'inodes (too many'
if [[ $bad -eq 0 ]]; then echo 'all checks passed'; else exit 1; fi
```

```text
$ rm -f /srv/data/video.bin /srv/data/bash
$ bash diskcheck.sh /srv/data
ok: /srv/data, 1% of space and 1% of inodes used
$ bash diskcheck.sh -w 1 /srv/data; echo "status $?"
WARNING: /srv/data is 1% full
status 1
$ sudo bash check.sh
ok    an empty disk is fine
ok    a full disk is reported
ok    and so is running out of inodes
all checks passed
```

To make it useful, run it every hour from a timer, as in [LX6](/tracks/linux-foundations/lx06-services-and-timers). When a disk passes the limit, the service fails, and `systemctl --failed` shows it. [LX11](/tracks/linux-foundations/lx11-ship-it) does exactly that.
:::

To put your machine back as it was, unmount the disk and delete its line from `fstab`:

```text
$ sudo umount /srv/data
$ sudo sed -i '\#/srv/data#d' /etc/fstab
$ sudo systemctl daemon-reload
$ rm ~/disk/data.img
```

## Quick reference

| Job | Command |
|---|---|
| disks and what's on them | `lsblk -f` |
| space, inodes | `df -h`, `df -i` |
| what's using the space | `sudo du -xh --max-depth=1 / \| sort -h` |
| new file system, mount it | `sudo mkfs.ext4 DISK`, `sudo mount DISK FOLDER` |
| test `/etc/fstab` | `sudo findmnt --verify`, `sudo mount -a` |
| grow ext4 | `sudo resize2fs DISK` |
| install, remove, remove with settings | `sudo apt install`, `remove`, `purge` |
| whose file is this | `dpkg -S PATH` |
| what changed, take it back | `apt history-list`, `sudo apt history-undo N` |
| update everything | `sudo apt update && sudo apt upgrade` |

## Self-check

1. Why use a UUID in `/etc/fstab` instead of `/dev/sdb1`?

:::answer
Disk names depend on the order in which the kernel finds them, so adding or removing a disk can change them. The UUID belongs to the file system itself.
:::

2. "No space left on device", but `df -h` shows 40% free. What do you check?

:::answer
`df -i`. The file system has probably run out of inodes because of a huge number of small files. If inodes are fine, check whether you're looking at the right disk, and whether a quota applies.
:::

3. What does `nofail` do, and why does it matter?

:::answer
It lets the machine finish booting when that disk is missing or broken. Without it, one bad line for a data disk can leave a remote server that never comes back.
:::

4. A security update for a library was installed last night. Is the web server safe now?

:::answer
Only once it has been restarted. Until then it still runs with the old library in memory. `needrestart` shows which services are affected.
:::

## Checkpoint

That's the end of Part 2. You can run programs, services, disks and updates on a Linux machine, and check on all of them with scripts of your own. The [disk space lab](/labs/linux-disk-space) has a server with a full disk. Part 3 connects the machine to others, starting with [LX8](/tracks/linux-foundations/lx08-networking).
