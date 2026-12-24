---
title: "How to: free a full disk"
group: How to
summary: Find what fills the disk, including deleted files that are still open and folders hidden under a mount, free space without breaking anything, and keep it from happening again.
---
```text
$ df -h / /tmp
Filesystem      Size  Used Avail Use% Mounted on
/dev/vda        7.8G  1.6G  5.9G  21% /
tmpfs           1.5G     0  1.5G   0% /tmp
$ df -i / | tail -1
/dev/vda       524288 47623 476665   10% /
$ sudo du -xh --max-depth=2 / 2>/dev/null | sort -h | tail -5
231M    /usr/bin
250M    /usr/share
802M    /usr/lib
1.4G    /usr
1.6G    /
```

`-x` stays on this one disk. Go deeper into the largest folder until you've found it. `ncdu -x /` does the same with arrow keys.

## `df` says full, and `du` finds nothing

**A deleted file that's still open.** The name is gone, but the space comes back only when the program closes it:

```text
$ cd ~; python3 -c '
> import os, time
> f = open("big.log", "wb"); f.write(b"x" * 50_000_000); f.flush(); os.remove("big.log"); time.sleep(60)' & sleep 2
$ sudo lsof -nP +L1 | awk 'NR == 1 || $7 > 1e6 { print $1, $2, $7, $NF, $(NF-1) }'
COMMAND PID SIZE/OFF NAME NODE
python3 2097 50000000 (deleted) /home/ubuntu/big.log
$ sudo truncate -s 0 /proc/$!/fd/3 && sudo lsof -nP +L1 | awk '$2 == '$!' { print "now", $7 }'; kill $!
now 0
```

Restarting the program is the clean way. If that isn't possible, `truncate` empties the file through `/proc`.

**No inodes left.** `df -i` shows 100%. Millions of tiny files are the reason, often old sessions or a mail queue: `sudo find / -xdev -printf '%h\n' | sort | uniq -c | sort -n | tail`.

**Files under a mount.** Something was written to `/data` before the disk was mounted there. `sudo mount --bind / /mnt && sudo du -sh /mnt/data` shows what's below.

**The reserve.** ext4 keeps 5% for root. On a large data disk, `sudo tune2fs -m 1 /dev/sdb1` frees most of it. Leave it on `/`.

## What can go?

| Where | How |
|---|---|
| the journal | `sudo journalctl --vacuum-size=200M` |
| packages that were downloaded | `sudo apt clean` |
| old kernels | `sudo apt autoremove --purge` |
| old snaps | `snap list --all`, then `sudo snap remove NAME --revision=N` |
| Docker | `docker system df`, then `docker system prune` |
| core dumps | `coredumpctl list`, `/var/lib/systemd/coredump` |
| logs | don't delete a file that's in use: `sudo truncate -s 0 file` |

> [!PITFALL]
> `rm` on a log that a program has open frees **nothing** until the program is restarted. And never delete anything in `/var/lib` because it's large. That's where the databases live.

## So that it doesn't happen again

- `SystemMaxUse=` for the [journal](/linux-reference/the-journal-and-other-logs), and `logrotate` for every other log.
- A disk of its own for `/var` or for the data. Then a full log doesn't stop the whole machine.
- An alarm at 80%, and one for how fast it grows. A disk that's 60% full and grows by 10% each day is more urgent than one that has been at 85% for a year.
