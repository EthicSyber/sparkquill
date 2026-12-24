---
title: "How to: write a script that lasts"
group: How to
summary: A template for a script that runs without you, with a lock, a cleanup, checked arguments, safe files and useful messages - and a checklist before it goes into a timer.
---
```text
$ cat > ~/keep7 <<'END'
> #!/bin/bash
> # keep7 FOLDER TARGET: pack FOLDER into TARGET, check the archive, and keep the last seven
> set -euo pipefail
> export LC_ALL=C PATH=/usr/sbin:/usr/bin
> 
> die() { echo "${0##*/}: $*" >&2; exit "${status:-1}"; }
> status=2
> [ $# = 2 ] || die "usage: ${0##*/} FOLDER TARGET"
> folder=$1 target=$2
> [ -d "$folder" ] || die "$folder isn't a folder"
> status=1
> 
> mkdir -p "$target"
> exec {lock}>"$target/.lock"
> flock -n "$lock" || die "another one is still running"
> 
> new=$target/.new.tgz
> trap 'rm -f "$new"' EXIT
> tar -czf "$new" -C "$folder" .
> gzip -t "$new"
> sync "$new"
> name=$target/$(date -u +%Y%m%dT%H%M%SZ).tgz
> mv "$new" "$name"
> 
> mapfile -t old < <(find "$target" -maxdepth 1 -name '2*.tgz' | sort | head -n -7)
> [ ${#old[@]} = 0 ] || rm -- "${old[@]}"
> echo "wrote $name ($(stat -c %s "$name") bytes), removed ${#old[@]}"
> END
$ chmod +x ~/keep7; shellcheck ~/keep7 && ~/keep7 /etc/systemd ~/backup
wrote /home/ubuntu/backup/20261224T194056Z.tgz (5189 bytes), removed 0
$ ~/keep7 /etc/ssh ~/backup 2>&1 | tail -2; ls -A ~/backup
tar: ./ssh_host_ed25519_key: Cannot open: Permission denied
tar: Exiting with failure status due to previous errors
.lock  20261224T194056Z.tgz
$ ~/keep7 /nowhere ~/backup; echo "status $?"
keep7: /nowhere isn't a folder
status 2
```

The second run may not read the private keys in `/etc/ssh`. `tar` says so, the script stops, and only the good archive from the first run is left.

## Why each part is there

| Part | Without it |
|---|---|
| `set -euo pipefail` | it goes on after a mistake |
| a fixed `PATH` and `LC_ALL` | it works for you, and not in a timer |
| checks at the top | it finds out halfway through that something's missing |
| `flock` | two runs write to the same file |
| write, check, `sync`, `mv` | a crash leaves half an archive under a good name |
| `trap ... EXIT` | rubbish is left behind |
| removing the old ones **last** | a failed run deletes the last good backup |
| one line at the end | nobody knows if it did anything |

## Before it goes into a timer

- [ ] Does it say what's wrong, on `stderr`, with its name?
- [ ] Can it run twice in a row? And at the same time?
- [ ] What's left if it's killed in the middle? Does the next run cope?
- [ ] What if the disk is full? (`/dev/full`, or a tiny `tmpfs`)
- [ ] What about a name with spaces, an empty folder, a file that disappears meanwhile?
- [ ] Who notices when it **doesn't** run any more?
- [ ] Has somebody restored a file from the backup?

[Bash scripts](/tracks/linux-foundations/lx05-bash-scripts) builds a backup script step by step, and [Linux full scale](/tracks/linux-full-scale) shows how to test a larger program by killing it before every single command.
