---
title: Archives and copies
group: Files
summary: tar, gzip and zstd, cp, rsync with its traps, checksums, and copying to other machines.
---
## tar

```text
$ cd ~/demo && rm -rf site && mkdir -p site/img && echo hi > site/index.html && echo x > site/img/a.png
$ tar czf site.tgz site
$ tar tzf site.tgz
site/
site/img/
site/img/a.png
site/index.html
$ mkdir -p out && tar xzf site.tgz -C out && ls -R out | head -4
out:
site

out/site:
$ tar czf - --exclude='img' site | tar tzf -
site/
site/index.html
```

`c` make, `x` unpack, `t` list, `f` the file (`-` for the pipe), `z` gzip, `--zstd` faster and smaller, `v` names. `-C dir` goes there first.

> [!PITFALL]
> Look into a strange archive with `tar t` before you unpack it, and always unpack it in an empty folder. It may hold hundreds of files at the top.

To keep owners, ACLs and attributes for a backup: `sudo tar --acls --xattrs --numeric-owner -cpf`.

## rsync

```text
$ rsync -a --itemize-changes site/ copy/
created directory copy
cd+++++++++ ./
>f+++++++++ index.html
cd+++++++++ img/
>f+++++++++ img/a.png
$ echo changed >> site/index.html; rm site/img/a.png
$ rsync -an --delete --itemize-changes site/ copy/
>f.st...... index.html
*deleting   img/a.png
.d..t...... img/
$ rsync -a --delete site/ copy/ && diff -r site copy && echo same
same
```

| Option | Does |
|---|---|
| `-a` | folders, rights, times, links, owners |
| `-n` | only says what it would do. Always first with `--delete` |
| `--delete` | removes at the target what's gone at the source |
| `-z`, `--partial`, `--bwlimit=5M` | compress, keep half files, limit the speed |
| `-H -A -X` | hard links, ACLs, extended attributes |
| `-c` | compares contents, not only size and time |

**The slash at the end counts.** `site/` means the contents, and `site` the folder itself. `rsync -a site copy/` makes `copy/site`.

To another machine: `rsync -a site/ ada@web1:/srv/www/`. It uses SSH, and sends only what's different.

## Checksums

```text
$ sha256sum site/index.html > SUMS; sha256sum -c SUMS
site/index.html: OK
$ echo x >> site/index.html; sha256sum -c SUMS; echo "status $?"
site/index.html: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
status 1
```

A checksum from the same place as the file shows damage, and no attack. For that you need a signature, or a checksum that came another way.

## Atomic replacement

`cp new config` can be read by a program when it's half done. `cp new .config.tmp && mv .config.tmp config` can't, since `mv` within one file system is a single step.
