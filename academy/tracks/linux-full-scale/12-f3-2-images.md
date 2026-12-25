---
title: "F3.2: Images"
group: "Level 3: Engine (emberjar)"
summary: Load a real image from Docker Hub, check every part, stack its layers with overlayfs, and turn a box into a new image that other programs can read.
decks: [sysrecon-linux]
labs: [linux-disk-space]
tags: [linux, bash, containers, overlayfs]
---
## What you'll build

```text
$ cd ~/emberjar
$ sudo ./emberjar load nginx ~/nginx.tar
nginx: 8 layers
$ sudo ./emberjar images
alpine       4982316723c1  da0a1c
nginx        fce2b71d8490  881fc9 430378 a9c6fa f4ebd0 d72716 efd59d 1dbf17 205980
$ sudo ./emberjar run --rm nginx nginx -v
/docker-entrypoint.sh: /docker-entrypoint.d/ is not empty, will attempt to perform configuration
/docker-entrypoint.sh: Looking for shell scripts in /docker-entrypoint.d/
/docker-entrypoint.sh: Launching /docker-entrypoint.d/10-listen-on-ipv6-by-default.sh
10-listen-on-ipv6-by-default.sh: info: Getting the checksum of /etc/nginx/conf.d/default.conf
10-listen-on-ipv6-by-default.sh: info: Enabled listen on IPv6 in /etc/nginx/conf.d/default.conf
/docker-entrypoint.sh: Sourcing /docker-entrypoint.d/15-local-resolvers.envsh
/docker-entrypoint.sh: Launching /docker-entrypoint.d/20-envsubst-on-templates.sh
/docker-entrypoint.sh: Launching /docker-entrypoint.d/30-tune-worker-processes.sh
/docker-entrypoint.sh: Configuration complete; ready for start up
nginx version: nginx/1.31.11
```

That's the real nginx from Docker Hub, on your own runtime. `alpine` is one layer, and nginx has eight, one on top of the other.

## What you'll learn

- what's in an image: two small JSON files and some `tar` archives
- names that are made from the contents
- **overlayfs**: a hundred boxes that share one image, and each can change everything
- how a layer says that a file is **gone**
- checking your work with somebody else's program

You need one more package, `sudo apt install attr skopeo`. `skopeo` fetches images without Docker:

```bash
skopeo copy docker://docker.io/library/nginx:alpine oci-archive:$HOME/nginx.tar
skopeo copy docker://docker.io/library/alpine:latest oci-archive:$HOME/alpine.tar
```

## Break it: a copy for each box

In the last lesson, all boxes used the same folder. If one of them deletes a file, it's gone for the others. The obvious way out is a copy for each box:

```text
$ for i in 1 2 3; do sudo cp -a /mnt/full ~/copies/box$i; done
$ sudo du -sh ~/copies
192M    /home/ubuntu/copies
```

Three boxes, and most of it is the same three times: on the disk, and also in memory, because the kernel doesn't know that these files are equal. Starting a box takes as long as copying it. And with fifty boxes on a server, a security update means copying everything again.

## Step 1: open an image

An image is a `tar` file with files in it whose names look like noise:

```text
$ mkdir -p ~/look && tar -C ~/look -xf ~/alpine.tar && cd ~/look
$ find . -type f | cut -c 1-60 | sort | head -5
./blobs/sha256/19992df94a42b92122f2a60ad3d65731ee0f2bd8499d4
./blobs/sha256/3110d30f97bb3a7653b906f4cfc1de3c7ff731d37156d
./blobs/sha256/4982316723c1242097cdb63f1362899011d8f95168da8
./blobs/sha256/614757873d93bbdde45e69e11b283aecbc5ead507eb1a
./blobs/sha256/81141c25da266f37cf12c757cdbd1336cfdfff7a8ee61
$ jq -c '.manifests[0] | {mediaType, digest}' index.json
{"mediaType":"application/vnd.oci.image.index.v1+json","digest":"sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e"}
$ cd ~/emberjar
```

The names are the SHA-256 of the contents. That's the same trick as in `sootprint`, and it does three jobs here:

- **A part can't be changed unnoticed.** The name would be wrong.
- **Nothing is stored twice.** Ten images that are built on the same Alpine share its layer.
- **One sum stands for everything.** The manifest contains the sums of the settings and of all layers. So if you know the sum of the manifest, you can fetch the parts from anywhere, even from somebody you don't trust.

| File | Contains |
|---|---|
| `index.json` | the entrance: the sum of the manifest, or of a list with one manifest for each kind of processor |
| manifest | the sums of the settings and the layers |
| settings ("config") | which program to start, variables, folder, user |
| layers | `tar` archives with files |

```bash
# load NAME FILE: an OCI archive, as `docker save` and `skopeo copy docker://... oci-archive:...` write it
load() {
  local arch entry digest kind part
  good_name "$1"
  tar -xf "$2" -C "$work" --no-same-owner
  case $(uname -m) in x86_64) arch=amd64 ;; aarch64) arch=arm64 ;; *) arch=$(uname -m) ;; esac
  # an archive can contain an image for each kind of processor, behind one or two lists
  entry=$(jq -c '.manifests[0]' "$work/index.json")
  while kind=$(jq -r .mediaType <<<"$entry"); [[ $kind == *index* || $kind == *list* ]]; do
    digest=$(jq -r .digest <<<"$entry")
    entry=$(jq -c --arg a "$arch" '[.manifests[] | select(.platform.architecture == $a)][0] // empty' "$(part_file "$digest")")
    [ -n "$entry" ] || fail "there's no image for $arch in it"
  done
  digest=$(jq -r .digest <<<"$entry")
  while read -r part; do keep "$(part_file "$part")" "${part#sha256:}" >/dev/null
  done < <(echo "$digest"; jq -r '.config.digest, .layers[].digest' "$(part_file "$digest")")
  while read -r part; do unpack "${part#sha256:}"; done < <(jq -r '.layers[].digest' "$JAR/blobs/${digest#sha256:}")
  echo "${digest#sha256:}" >"$JAR/images/$1"
  jq -r --arg n "$1" '.layers | length | "\($n): \(.) layer" + if . == 1 then "" else "s" end' "$JAR/blobs/${digest#sha256:}"
}
```

`keep` compares the sum before a part is accepted. Everything comes from the network in the end, so `part_file` also checks that a sum looks like one. `../../etc/passwd` isn't a sum.

## Step 2: unpack a layer

A layer contains what has changed compared with the layers below. New files and changed files are simply in there, complete. But how do you say in a `tar` archive that a file has been **removed**? By a convention: an empty file with the name `.wh.passwd` means "there's no `passwd`". That's called a **whiteout**.

The kernel has its own way to say the same: a device with the numbers 0 and 0. So we translate:

```bash
# unpack SUM: a layer is a tar file with the files that were added or changed. For a file that was removed,
# there's an empty one called .wh.NAME. In overlayfs, that's a device with the numbers 0 and 0.
unpack() {
  local to=$JAR/layers/$1 mark folder
  [ ! -d "$to" ] || return 0
  rm -rf "${to:?}.new"; mkdir -p "$to.new"
  tar --numeric-owner -xpf "$JAR/blobs/$1" -C "$to.new"
  while IFS= read -r -d '' mark; do
    folder=${mark%/*}
    rm "$mark"
    if [ "${mark##*/}" = .wh..wh..opq ]; then
      setfattr -n trusted.overlay.opaque -v y "$folder"        # nothing below this folder shines through
    else
      mknod "$folder/${mark##*/.wh.}" c 0 0
    fi
  done < <(find "$to.new" -name '.wh.*' -print0)
  mv "$to.new" "$to"
}
```

The second mark, `.wh..wh..opq`, makes a folder **opaque**. Nothing of the lower layers shines through. It appears when somebody has deleted a folder and made a new one with the same name.

The last line is an old friend. A layer has its name only when it's complete.

> [!NOTE]
> Files from the image are unpacked as root, with their owners and rights, SUID programs included. That's why `/var/lib/emberjar` has the mode 700. Otherwise, any user on the host could start such a program directly.

## Step 3: stack them

```bash
# The newest layer comes first. The names are long and there's one page of room, so we go where they are.
cd "$box/../../layers"
lower=''
for layer in "${LAYERS[@]}"; do lower=$layer${lower:+:$lower}; done
mount -t overlay -o "lowerdir=$lower,upperdir=$box/upper,workdir=$box/work" overlay "$root"
cd /
```

**overlayfs** shows several folders as one:

- `lowerdir` are the layers, the newest first. They're never changed.
- `upperdir` belongs to this box alone. Whatever it writes ends up here.
- When a box changes a file for the first time, the whole file is copied up, and then changed there.
- When it deletes one, a whiteout appears.

So a new box needs nothing but an empty folder:

```text
$ sudo ./emberjar run --name shop alpine sh -c 'echo open > /etc/shop; rm /etc/motd; echo "# more" >> /etc/profile'
$ sudo ./emberjar changes shop
- etc/motd
+ etc/profile
+ etc/shop
$ sudo ls -l /var/lib/emberjar/boxes/shop/upper/etc
total 8
c---------  2 root root 0, 0 Dec 24 20:59 motd
-rw-r--r--+ 1 root root  554 Dec 24 20:59 profile
-rw-r--r--  1 root root    5 Dec 24 20:59 shop
$ sudo ./emberjar boxes
shop         ended    alpine       20K
```

There it is, the whole truth about a box: two files and one device with the numbers 0, 0. And since all boxes read the **same** file of the lower layer, it's in memory only once.

Copying up has a price. Changing one byte of a database file with 10 GB copies 10 GB. That's why data of databases doesn't belong into the box.

## Step 4: do what the image says

The settings contain what to start. `jq` takes them out, and they're written to a file called `plan`:

```bash
# plan_image NAME: what the image says about the program. Words on the command line win.
plan_image() {
  local config; config=$(config_of "$1")
  mapfile -t LAYERS < <(layers_of "$1")
  # only NAME=value: `env` in inside.sh would take any other word for a program, and start it on the host
  mapfile -d '' -t ENVIRON < <(jq -j '.config.Env // [] | .[] | select(test("^[A-Za-z_][A-Za-z0-9_.-]*=")) + "\u0000"' "$config")
  DIR=$(jq -r '.config.WorkingDir // "" | if . == "" then "/" else . end' "$config")
  WHO=$(jq -r '.config.User // "" | if . == "" then "0" else . end' "$config")
  if [ ${#ARGS[@]} = 0 ]; then mapfile -d '' -t ARGS < <(jq -j '.config.Cmd // [] | .[] + "\u0000"' "$config"); fi
  mapfile -d '' -t ENTRY < <(jq -j '.config.Entrypoint // [] | .[] + "\u0000"' "$config")
  ARGS=("${ENTRY[@]}" "${ARGS[@]}")
}
```

`declare -p` writes variables as Bash commands, with everything quoted correctly. `inside.sh` just reads the file. The variables of a box can contain passwords, and in a file with the mode 600 they're safer than on a command line, which everybody can see with `ps`.

`Entrypoint` and `Cmd` are two lists, and both together are the command. The words on your command line replace only the second.

There are two traps in here, because **the image is the work of a stranger**. The first is in the variables. At the end of `inside.sh`, `env` sets them and starts `last`. How does `env` know where the variables end? It takes the first word without a `=` for the program. So an image that contains the "variable" `/bin/sh` would start a shell on the host, as root, before the door is closed. That's why only words of the form `NAME=value` get through, and there's a test that tries it.

The user is the second trap. `User` can be a name, such as `www`. Which number is that? It's written in `/etc/passwd` **of the box**. If we looked it up from outside, that file could be a link to `/etc/shadow` of the host, since whoever made the image decides what's in it. So `last` looks it up after the door is closed. In there, a link can only lead inside:

```c
// Names are looked up after the door is closed. If /etc/passwd is a link in there, it can't lead to our disk.
static void find_user(char *who, uid_t *uid, gid_t *gid) {
    char *group = strchr(who, ':'), *end;
    if (group) *group++ = 0;
    *uid = (uid_t)strtoul(who, &end, 10);
    int found = *who && !*end;
    FILE *f = fopen("/etc/passwd", "r");
    for (struct passwd *p; f && (p = fgetpwent(f));)
        if (found ? p->pw_uid == *uid : !strcmp(p->pw_name, who)) { *uid = p->pw_uid, *gid = p->pw_gid, found = 1; break; }
    if (f) fclose(f);
    if (!found) errx(125, "there's no user %s", who);
    if (!group) return;
    *gid = (gid_t)strtoul(group, &end, 10);
    found = *group && !*end;
    f = fopen("/etc/group", "r");
    for (struct group *g; !found && f && (g = fgetgrent(f));)
        if (!strcmp(g->gr_name, group)) *gid = g->gr_gid, found = 1;
    if (f) fclose(f);
    if (!found) errx(125, "there's no group %s", group);
}
```

Whenever you can, let the box look at its own files, and don't open them from outside. Where it can't be avoided, check first. `inside.sh` refuses a disk on which `/dev` or `/proc` is a link.

## Step 5: a box becomes an image

`upper` holds exactly what a layer holds. So a new image is a small step:

```bash
# commit BOX NAME: what the box has changed becomes one more layer on its image
commit() {
  local box=$JAR/boxes/$1 image path tarsum layer config manifest
  good_name "$2"
  image=$(cat "$box/image" 2>/dev/null) || fail "$1 wasn't made from an image"
  cp -a "$box/upper" "$work/layer"
  while IFS= read -r -d '' path; do rm "$path"; : >"${path%/*}/.wh.${path##*/}"; done \
    < <(find "$work/layer" -type c -exec sh -c '[ "$(stat -c %t%T "$1")" = 00 ]' - {} \; -print0)
  while IFS= read -r -d '' path; do
    [ "$(getfattr --only-values -n trusted.overlay.opaque "$path" 2>/dev/null)" != y ] || : >"$path/.wh..wh..opq"
  done < <(find "$work/layer" -type d -print0)
  tar --sort=name --numeric-owner -C "$work/layer" -cf "$work/layer.tar" .
  tarsum=$(sum <"$work/layer.tar")
  gzip -n "$work/layer.tar"
  layer=$(keep "$work/layer.tar.gz")
  unpack "$layer"
  jq -c --arg s "sha256:$tarsum" '.rootfs.diff_ids += [$s] | .history += [{created_by: "emberjar commit"}]' \
    "$(config_of "$image")" >"$work/config"
  config=$(keep "$work/config")
  jq -c --arg c "$config" --argjson cs "$(stat -c %s "$work/config")" --arg l "$layer" \
    --argjson ls "$(stat -c %s "$work/layer.tar.gz")" \
    '.config.digest = "sha256:" + $c | .config.size = $cs
     | .layers += [{mediaType: (.layers[0].mediaType | sub("tar$"; "tar+gzip")), digest: ("sha256:" + $l), size: $ls}]' \
    "$(manifest_of "$image")" >"$work/manifest"
  manifest=$(keep "$work/manifest")
  echo "$manifest" >"$JAR/images/$2"
  echo "$2: $image and one more layer, $(numfmt --to=iec --suffix=B "$(stat -c %s "$work/layer.tar.gz")")"
}
```

It's `unpack` backwards, plus two new small files. The old layers aren't touched, or even copied:

```text
$ sudo ./emberjar commit shop shop
shop: alpine and one more layer, 552B
$ sudo ./emberjar images
alpine       4982316723c1  da0a1c
nginx        fce2b71d8490  881fc9 430378 a9c6fa f4ebd0 d72716 efd59d 1dbf17 205980
shop         5bcd0100a757  da0a1c fc7c5e
$ sudo ./emberjar run --rm shop cat /etc/shop
open
```

`shop` and `alpine` begin with the same layer. Is it a proper image, though? We've read the format and written the format, so if we had misunderstood it, both would be wrong in the same way, and our tests would pass. **Ask somebody else:**

```text
$ sudo ./emberjar save shop ~/shop.tar && sudo chown $USER ~/shop.tar
$ skopeo inspect oci-archive:$HOME/shop.tar | jq -c '{Architecture, Layers: (.Layers | map(.[7:19]))}'
{"Architecture":"amd64","Layers":["da0a1c98e295","fc7c5e1567e0"]}
```

`skopeo` checks the archive and lists our new layer. With `skopeo copy oci-archive:shop.tar docker://...`, it would go to a registry, and everybody could run it with Docker.

You now know what `docker build` does, too: start a box, run one command in it, commit, and begin again with the next line.

## Practice

**1.** An image has a layer that adds a password file, and the next layer deletes it. Is the password gone?

:::answer
No. Layers are never changed. The second one only contains a whiteout, and the file is still in the first. Anybody can unpack that one alone. It happens all the time with `RUN rm key` in a Dockerfile. The secret must never be in a layer, not even for a moment.
:::

**2.** You remove an image with `rm /var/lib/emberjar/images/nginx`. What stays, and how would you clean it up?

:::solution One way to do it
```bash
# sweep: throw away blobs and layers that no image needs
sweep() {
  local name part
  for name in "$JAR"/images/*; do
    [ -f "$name" ] || continue
    cat "$name"; jq -r '.config.digest[7:], .layers[].digest[7:]' "$JAR/blobs/$(cat "$name")"
  done | sort -u >"$work/needed"
  for part in "$JAR"/blobs/* "$JAR"/layers/*; do
    grep -qxF "${part##*/}" "$work/needed" || rm -rf "${part:?}"
  done
}
```

The name is only 65 bytes. Blobs and layers stay. This is a small garbage collector: mark everything that can be reached from the names, and throw away the rest. What's missing here: a box that still runs uses the layers of an image whose name is gone. They have to be marked, too, and nobody may load an image at the same moment.
:::

**3.** Why is the list of layers in `lowerdir` a problem for an image with 100 layers, and how does the code help itself?

:::answer
The options of `mount` have to fit into one page of memory, 4096 bytes. With the full path, each layer needs 90 bytes, and 45 layers would be the end. The code changes to the folder with the layers first, so that names are enough. That's 65 bytes each, or about 60 layers. Docker makes short links with 26 letters, and allows 127 layers.
:::

## The files

Make the new program executable with `chmod +x tests/make_image.sh`, and run `./build.sh` again.

:::solution emberjar
```bash
#!/bin/bash
# emberjar: run a program in a world of its own
set -euo pipefail
export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
HERE=$(dirname "$(readlink -f "$0")")
# shellcheck source=lib/images.sh
. "$HERE/lib/images.sh"
# shellcheck source=lib/boxes.sh
. "$HERE/lib/boxes.sh"

usage() {
  cat <<'END'
usage: emberjar COMMAND

  run [--name NAME] [--rm] IMAGE [PROGRAM [WORD...]]
                        a new box from an image, or from a folder if there's a / in it
  boxes                 all boxes, running or ended
  changes BOX           which files has it changed?
  rm BOX...             throw them away

  load NAME FILE        an image from an OCI archive, as `docker save` writes it
  images                all images, and the layers they're made of
  commit BOX NAME       a new image from an ended box
  save NAME FILE        an image as an OCI archive

The exit status of run is that of the program. 125 is a mistake of emberjar.
END
}

fail() { echo "emberjar: $*" >&2; exit 125; }        # below 125, it could be the status of the program

[ "$(id -u)" = 0 ] || fail "only root can do that"
[ -x "$HERE/last" ] || fail "first: ./build.sh"
mkdir -p "$JAR"/{blobs,layers,images,boxes}
chmod 700 "$JAR"                                  # a box can contain programs with the rights of root
work=$(mktemp -d "$JAR/work.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
command=${1:-help}
[ $# = 0 ] || shift
case $command/$# in
  run/*) run "$@" ;;
  boxes/0) list_boxes ;;
  changes/1) [ -d "$JAR/boxes/$1" ] || fail "there's no box $1"; changes "$1" ;;
  rm/[1-9]*) for name in "$@"; do take_box "$name"; rm -rf "${JAR:?}/boxes/${name:?}"; done ;;
  load/2) load "$1" "$2" ;;
  images/0) list_images ;;
  commit/2) take_box "$1"; commit "$1" "$2" ;;
  save/2) save "$1" "$2" ;;
  help/* | -h/* | --help/*) usage ;;
  *) usage >&2; exit 125 ;;
esac
```
:::

:::solution src/last.c
```c
// last ROOT DIR USER[:GROUP] PROGRAM [WORD...]: the last step before the program starts. ROOT becomes the root of
// the disk, and the old one disappears. After that there are no tools left, so everything has to happen in here.
#define _GNU_SOURCE
#include <err.h>
#include <errno.h>
#include <grp.h>
#include <linux/close_range.h>
#include <pwd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/syscall.h>
#include <unistd.h>

// Names are looked up after the door is closed. If /etc/passwd is a link in there, it can't lead to our disk.
static void find_user(char *who, uid_t *uid, gid_t *gid) {
    char *group = strchr(who, ':'), *end;
    if (group) *group++ = 0;
    *uid = (uid_t)strtoul(who, &end, 10);
    int found = *who && !*end;
    FILE *f = fopen("/etc/passwd", "r");
    for (struct passwd *p; f && (p = fgetpwent(f));)
        if (found ? p->pw_uid == *uid : !strcmp(p->pw_name, who)) { *uid = p->pw_uid, *gid = p->pw_gid, found = 1; break; }
    if (f) fclose(f);
    if (!found) errx(125, "there's no user %s", who);
    if (!group) return;
    *gid = (gid_t)strtoul(group, &end, 10);
    found = *group && !*end;
    f = fopen("/etc/group", "r");
    for (struct group *g; !found && f && (g = fgetgrent(f));)
        if (!strcmp(g->gr_name, group)) *gid = g->gr_gid, found = 1;
    if (f) fclose(f);
    if (!found) errx(125, "there's no group %s", group);
}

int main(int argc, char **argv) {
    if (argc < 5) errx(125, "usage: last ROOT DIR USER[:GROUP] PROGRAM [WORD...]");
    const char *root = argv[1], *dir = argv[2];
    char **program = argv + 4;
    uid_t uid = 0;
    gid_t gid = 0;

    if (chdir(root)) err(125, "%s", root);
    // Swap the roots. With "." twice, the old one ends up on top of the new one, at the same place...
    if (syscall(SYS_pivot_root, ".", ".")) err(125, "pivot_root");
    // ...where we take it off. Nothing of the host is left.
    if (umount2(".", MNT_DETACH)) err(125, "umount");
    find_user(argv[3], &uid, &gid);
    if (chdir(dir)) err(125, "%s", dir);

    // An open file of the host would be a way back. Close everything but stdin, stdout and stderr.
    if (close_range(3, ~0U, CLOSE_RANGE_CLOEXEC)) err(125, "close_range");

    // The groups first: as soon as we aren't root any more, we can't change them.
    if (setgroups(1, &gid) || setgid(gid) || setuid(uid)) err(125, "user %u", uid);

    execvp(program[0], program);
    err(errno == ENOENT ? 127 : 126, "%s", program[0]);
}
```
:::

:::solution lib/boxes.sh
```bash
# shellcheck shell=bash disable=SC2153,SC2154
# Boxes. Each has a folder:
#
#   image   its name, or nothing if the box was made from a folder
#   upper/  everything that the box has changed. Its image is never touched.
#   plan    what inside.sh has to do
#   lock    held for as long as the box runs

take_box() {
  good_name "$1"
  [ -d "$JAR/boxes/$1" ] || fail "there's no box $1"
  exec {lock}>"$JAR/boxes/$1/lock"
  flock -n "$lock" || fail "$1 is running"
}

# plan_image NAME: what the image says about the program. Words on the command line win.
plan_image() {
  local config; config=$(config_of "$1")
  mapfile -t LAYERS < <(layers_of "$1")
  # only NAME=value: `env` in inside.sh would take any other word for a program, and start it on the host
  mapfile -d '' -t ENVIRON < <(jq -j '.config.Env // [] | .[] | select(test("^[A-Za-z_][A-Za-z0-9_.-]*=")) + "\u0000"' "$config")
  DIR=$(jq -r '.config.WorkingDir // "" | if . == "" then "/" else . end' "$config")
  WHO=$(jq -r '.config.User // "" | if . == "" then "0" else . end' "$config")
  if [ ${#ARGS[@]} = 0 ]; then mapfile -d '' -t ARGS < <(jq -j '.config.Cmd // [] | .[] + "\u0000"' "$config"); fi
  mapfile -d '' -t ENTRY < <(jq -j '.config.Entrypoint // [] | .[] + "\u0000"' "$config")
  ARGS=("${ENTRY[@]}" "${ARGS[@]}")
}

run() {
  local name="" rm='' status=0 box what
  while [[ ${1:-} == --* ]]; do
    case $1 in
      --name) name=${2:-}; good_name "$name"; shift 2 ;;
      --rm) rm=yes; shift ;;
      *) fail "what's $1?" ;;
    esac
  done
  [ $# -ge 1 ] || { usage >&2; exit 125; }
  what=$1; shift
  NAME=${name:-$(od -An -N4 -tx4 /dev/urandom | tr -d ' ')} FOLDER='' LAYERS=() ENVIRON=() DIR=/ WHO=0 ARGS=("$@")
  box=$JAR/boxes/$NAME
  if [[ $what == */* ]]; then
    [ -d "$what" ] || fail "there's no folder $what"
    FOLDER=$(readlink -e "$what")
  else
    plan_image "$what"
  fi
  [ ${#ARGS[@]} -gt 0 ] || ARGS=(/bin/sh)

  mkdir "$box" 2>/dev/null || fail "there's a box $NAME already"
  mkdir "$box"/{upper,work,disk}
  [ -n "$FOLDER" ] || echo "$what" >"$box/image"
  take_box "$NAME"
  declare -p NAME FOLDER LAYERS ENVIRON DIR WHO ARGS >"$box/plan"
  # if we die, unshare gets a signal, and with it the box
  setpriv --pdeathsig KILL unshare --mount --uts --ipc --pid --cgroup --fork --kill-child --propagation private \
    bash "$HERE/lib/inside.sh" "$box" || status=$?
  [ -z "$rm" ] || rm -rf "${JAR:?}/boxes/${NAME:?}"
  return "$status"
}

list_boxes() {
  local name state
  for name in "$JAR"/boxes/*; do
    [ -d "$name" ] || continue
    name=${name##*/}
    if (exec 9>"$JAR/boxes/$name/lock"; flock -n 9); then state=ended; else state=running; fi
    printf '%-12s %-8s %-12s %s\n' "$name" "$state" "$(cat "$JAR/boxes/$name/image" 2>/dev/null || echo -)" \
      "$(du -sh "$JAR/boxes/$name/upper" | cut -f 1)"
  done
}

# changes BOX: + new or changed, - removed
changes() {
  (cd "$JAR/boxes/$1/upper" && find . -mindepth 1 \( -type c -printf '- %P\n' -o ! -type d -printf '+ %P\n' \) | sort -k 2)
}
```
:::

:::solution lib/images.sh
```bash
# shellcheck shell=bash disable=SC2154
# Images. Everything's named after its own SHA-256, so nothing can change unnoticed, and nothing is stored twice.
#
#   blobs/<sum>      what came with the image, as it came: settings (JSON) and layers (tar)
#   layers/<sum>/    the same layer, unpacked, in the form that overlayfs understands
#   images/<name>    the sum of the manifest, which has the sums of all the rest

JAR=${EMBERJAR_HOME:-/var/lib/emberjar}

sum() { sha256sum | cut -d ' ' -f 1; }
good_name() { [[ $1 =~ ^[a-z0-9][a-z0-9.-]{0,30}$ ]] || fail "'$1' isn't a good name"; }

# keep FILE [SUM]: into blobs, if it's what it should be. Prints the sum.
keep() {
  local name; name=$(sum <"$1")
  [ "${2:-$name}" = "$name" ] || fail "a part of the image isn't what it should be: $2"
  if [ ! -e "$JAR/blobs/$name" ]; then
    cp "$1" "$JAR/blobs/$name.new"
    mv "$JAR/blobs/$name.new" "$JAR/blobs/$name"
  fi
  echo "$name"
}

# unpack SUM: a layer is a tar file with the files that were added or changed. For a file that was removed,
# there's an empty one called .wh.NAME. In overlayfs, that's a device with the numbers 0 and 0.
unpack() {
  local to=$JAR/layers/$1 mark folder
  [ ! -d "$to" ] || return 0
  rm -rf "${to:?}.new"; mkdir -p "$to.new"
  tar --numeric-owner -xpf "$JAR/blobs/$1" -C "$to.new"
  while IFS= read -r -d '' mark; do
    folder=${mark%/*}
    rm "$mark"
    if [ "${mark##*/}" = .wh..wh..opq ]; then
      setfattr -n trusted.overlay.opaque -v y "$folder"        # nothing below this folder shines through
    else
      mknod "$folder/${mark##*/.wh.}" c 0 0
    fi
  done < <(find "$to.new" -name '.wh.*' -print0)
  mv "$to.new" "$to"
}

# load NAME FILE: an OCI archive, as `docker save` and `skopeo copy docker://... oci-archive:...` write it
load() {
  local arch entry digest kind part
  good_name "$1"
  tar -xf "$2" -C "$work" --no-same-owner
  case $(uname -m) in x86_64) arch=amd64 ;; aarch64) arch=arm64 ;; *) arch=$(uname -m) ;; esac
  # an archive can contain an image for each kind of processor, behind one or two lists
  entry=$(jq -c '.manifests[0]' "$work/index.json")
  while kind=$(jq -r .mediaType <<<"$entry"); [[ $kind == *index* || $kind == *list* ]]; do
    digest=$(jq -r .digest <<<"$entry")
    entry=$(jq -c --arg a "$arch" '[.manifests[] | select(.platform.architecture == $a)][0] // empty' "$(part_file "$digest")")
    [ -n "$entry" ] || fail "there's no image for $arch in it"
  done
  digest=$(jq -r .digest <<<"$entry")
  while read -r part; do keep "$(part_file "$part")" "${part#sha256:}" >/dev/null
  done < <(echo "$digest"; jq -r '.config.digest, .layers[].digest' "$(part_file "$digest")")
  while read -r part; do unpack "${part#sha256:}"; done < <(jq -r '.layers[].digest' "$JAR/blobs/${digest#sha256:}")
  echo "${digest#sha256:}" >"$JAR/images/$1"
  jq -r --arg n "$1" '.layers | length | "\($n): \(.) layer" + if . == 1 then "" else "s" end' "$JAR/blobs/${digest#sha256:}"
}
part_file() {
  [[ $1 =~ ^sha256:[0-9a-f]{64}$ ]] || fail "strange sum: $1"
  [ -f "$work/blobs/sha256/${1#sha256:}" ] || fail "there's a part missing: $1"
  echo "$work/blobs/sha256/${1#sha256:}"
}

manifest_of() { [ -f "$JAR/images/$1" ] || fail "there's no image $1"; echo "$JAR/blobs/$(cat "$JAR/images/$1")"; }
config_of() { local m; m=$(manifest_of "$1"); echo "$JAR/blobs/$(jq -r '.config.digest[7:]' "$m")"; }
layers_of() { local m; m=$(manifest_of "$1"); jq -r '.layers[].digest[7:]' "$m"; }

list_images() {
  local name layer
  for name in "$JAR"/images/*; do
    [ -f "$name" ] || continue
    name=${name##*/}
    printf '%-12s %.12s ' "$name" "$(cat "$JAR/images/$name")"
    for layer in $(layers_of "$name"); do printf ' %.6s' "$layer"; done
    echo
  done
}

# commit BOX NAME: what the box has changed becomes one more layer on its image
commit() {
  local box=$JAR/boxes/$1 image path tarsum layer config manifest
  good_name "$2"
  image=$(cat "$box/image" 2>/dev/null) || fail "$1 wasn't made from an image"
  cp -a "$box/upper" "$work/layer"
  while IFS= read -r -d '' path; do rm "$path"; : >"${path%/*}/.wh.${path##*/}"; done \
    < <(find "$work/layer" -type c -exec sh -c '[ "$(stat -c %t%T "$1")" = 00 ]' - {} \; -print0)
  while IFS= read -r -d '' path; do
    [ "$(getfattr --only-values -n trusted.overlay.opaque "$path" 2>/dev/null)" != y ] || : >"$path/.wh..wh..opq"
  done < <(find "$work/layer" -type d -print0)
  tar --sort=name --numeric-owner -C "$work/layer" -cf "$work/layer.tar" .
  tarsum=$(sum <"$work/layer.tar")
  gzip -n "$work/layer.tar"
  layer=$(keep "$work/layer.tar.gz")
  unpack "$layer"
  jq -c --arg s "sha256:$tarsum" '.rootfs.diff_ids += [$s] | .history += [{created_by: "emberjar commit"}]' \
    "$(config_of "$image")" >"$work/config"
  config=$(keep "$work/config")
  jq -c --arg c "$config" --argjson cs "$(stat -c %s "$work/config")" --arg l "$layer" \
    --argjson ls "$(stat -c %s "$work/layer.tar.gz")" \
    '.config.digest = "sha256:" + $c | .config.size = $cs
     | .layers += [{mediaType: (.layers[0].mediaType | sub("tar$"; "tar+gzip")), digest: ("sha256:" + $l), size: $ls}]' \
    "$(manifest_of "$image")" >"$work/manifest"
  manifest=$(keep "$work/manifest")
  echo "$manifest" >"$JAR/images/$2"
  echo "$2: $image and one more layer, $(numfmt --to=iec --suffix=B "$(stat -c %s "$work/layer.tar.gz")")"
}

# save NAME FILE: an archive that other programs can read, too
save() {
  local manifest digest part
  manifest=$(manifest_of "$1"); digest=${manifest##*/}
  mkdir -p "$work/out/blobs/sha256"
  for part in "$digest" $(jq -r '.config.digest[7:], .layers[].digest[7:]' "$manifest"); do
    cp "$JAR/blobs/$part" "$work/out/blobs/sha256/"
  done
  echo '{"imageLayoutVersion":"1.0.0"}' >"$work/out/oci-layout"
  jq -c --arg d "sha256:$digest" --arg n "$1" --argjson s "$(stat -c %s "$manifest")" \
    '{schemaVersion: 2, manifests: [{mediaType, digest: $d, size: $s, annotations: {"org.opencontainers.image.ref.name": $n}}]}' \
    "$manifest" >"$work/out/index.json"
  tar -C "$work/out" -cf "$2" .
}
```
:::

:::solution lib/inside.sh
```bash
#!/bin/bash
# inside.sh BOX: number 1 in the new world. It's still the host's disk that we see, so all tools are here.
# We furnish the disk of the box, and then `last` closes the door behind us.
set -euo pipefail
HERE=$(dirname "$(readlink -f "$0")")
box=$1 root=$1/disk
declare NAME FOLDER DIR WHO
declare -a LAYERS ENVIRON ARGS
# shellcheck disable=SC1091
. "$box/plan"

hostname "$NAME"
if [ -n "$FOLDER" ]; then
  mount --bind "$FOLDER" "$root"
else
  # The newest layer comes first. The names are long and there's one page of room, so we go where they are.
  cd "$box/../../layers"
  lower=''
  for layer in "${LAYERS[@]}"; do lower=$layer${lower:+:$lower}; done
  mount -t overlay -o "lowerdir=$lower,upperdir=$box/upper,workdir=$box/work" overlay "$root"
  cd /
fi

# The disk is the work of a stranger. A link instead of a folder would lead us to a place on the host.
for folder in proc sys dev tmp; do
  [ ! -L "$root/$folder" ] || { echo "emberjar: /$folder is a link" >&2; exit 125; }
  mkdir -p "$root/$folder"
done
mount -t proc -o nosuid,nodev,noexec proc "$root/proc"
mount -t sysfs -o nosuid,nodev,noexec,ro sysfs "$root/sys"

# a /dev with the few devices that every program expects, and no disk
mount -t tmpfs -o nosuid,noexec,mode=755,size=64k dev "$root/dev"
for device in null zero full random urandom tty; do
  : >"$root/dev/$device"
  mount --bind "/dev/$device" "$root/dev/$device"
done
mkdir "$root"/dev/{pts,shm}
mount -t devpts -o nosuid,noexec,newinstance,ptmxmode=666,mode=620 devpts "$root/dev/pts"
mount -t tmpfs -o nosuid,nodev,noexec,mode=1777,size=64m shm "$root/dev/shm"
ln -s pts/ptmx "$root/dev/ptmx"
ln -s /proc/self/fd "$root/dev/fd"
ln -s fd/0 "$root/dev/stdin"; ln -s fd/1 "$root/dev/stdout"; ln -s fd/2 "$root/dev/stderr"

exec env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME=/root TERM="${TERM:-dumb}" \
  "${ENVIRON[@]}" "$HERE/../last" "$root" "$DIR" "$WHO" "${ARGS[@]}"
```
:::

:::solution tests/make_image.sh
```bash
#!/bin/bash
# tests/make_image.sh FILE CONFIG FOLDER...: an OCI archive with these folders as its layers
set -euo pipefail
file=$1 config=$2; shift 2
work=$(mktemp -d); trap 'rm -rf "${work:?}"' EXIT
mkdir -p "$work/out/blobs/sha256"
add() { local s; s=$(sha256sum <"$1" | cut -d ' ' -f 1); mv "$1" "$work/out/blobs/sha256/$s"; echo "sha256:$s"; }
layers='[]' ids='[]'
for folder in "$@"; do
  tar -C "$folder" -cf "$work/layer" .
  digest=$(add "$work/layer")
  layers=$(jq -c --arg d "$digest" '. + [{mediaType: "application/vnd.oci.image.layer.v1.tar", digest: $d, size: 1}]' <<<"$layers")
  ids=$(jq -c --arg d "$digest" '. + [$d]' <<<"$ids")
done
jq -nc --argjson c "$config" --argjson i "$ids" '{architecture: "amd64", os: "linux", config: $c, rootfs: {type: "layers", diff_ids: $i}}' >"$work/c"
c=$(add "$work/c")
m=application/vnd.oci.image.manifest.v1+json
jq -nc --arg c "$c" --argjson l "$layers" --arg m $m '{schemaVersion: 2, mediaType: $m,
  config: {mediaType: "application/vnd.oci.image.config.v1+json", digest: $c, size: 1}, layers: $l}' >"$work/m"
jq -nc --arg d "$(add "$work/m")" --arg m $m '{schemaVersion: 2, manifests: [{mediaType: $m, digest: $d, size: 1}]}' >"$work/out/index.json"
tar -C "$work/out" -cf "$file" .
```
:::

:::solution tests/run.sh
```bash
#!/bin/bash
# tests/run.sh [WORD]: run every function called test_* in tests/test_*.sh, or only those with WORD
# in their name. Needs root, because it makes real boxes.
set -euo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
[ "$(id -u)" = 0 ] || { echo "only root can do that: sudo bash tests/run.sh" >&2; exit 2; }

same() { [ "$1" = "$2" ] || { diff <(echo "$1") <(echo "$2") | sed 's/^/    /'; return 1; }; }
has() { [[ $2 == *"$1"* ]] || { printf '    "%s" is missing in:\n%s\n' "$1" "$2"; return 1; }; }
hasnt() { [[ $2 != *"$1"* ]] || { printf '    "%s" is in:\n%s\n' "$1" "$2"; return 1; }; }
not() { ! "$@"; }
# soon COMMAND...: it becomes true within ten seconds
soon() { for _ in {1..100}; do "$@" >/dev/null 2>&1 && return; sleep 0.1; done; echo "    not in time: $*"; return 1; }

if [ "${1:-}" = --one ]; then
  # shellcheck disable=SC2317,SC2329  # the tests call these
  ember() { "$HERE/../emberjar" "$@"; }
  # answers STATUS COMMAND...: it has to end with this status. What it says is in $out.
  # shellcheck disable=SC2317,SC2329
  answers() { local s=0 want=$1; shift; out=$("$@" 2>&1) || s=$?; [ "$s" = "$want" ] || { echo "    status $s, not $want: $out"; return 1; }; }
  export EMBERJAR_HOME=$PWD/jar          # every test has its own images and boxes
  # shellcheck disable=SC1090
  . "$2"
  "$3"
  exit
fi

small=$(mktemp -d "${EMBERJAR_TMP:-/var/tmp}/emberjar.XXXXXX"); trap 'rm -rf "${small:?}"' EXIT
export SMALL=$small/root
bash "$HERE/small_root.sh" "$SMALL"
gcc -static -o "$SMALL/bin/escape" "$HERE/escape.c"

good=0 bad=0
for file in "$HERE"/test_*.sh; do
  while read -r name; do
    [[ $name == *"${1:-}"* ]] || continue
    folder=$small/$name; mkdir "$folder"
    if (cd "$folder" && timeout 60 bash "$HERE/run.sh" --one "$file" "$name" </dev/null) >"$small/log" 2>&1; then
      good=$((good + 1))
    else
      bad=$((bad + 1)); echo "FAILED  $name"; cat "$small/log"
    fi
  done < <(sed -n 's/^\(test_[a-z0-9_]*\)().*/\1/p' "$file")
done
echo "$good passed, $bad failed"
[ "$bad" = 0 ]
```
:::

:::solution tests/test_images.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# Images, layers and boxes

# two layers: the small system, and one that changes, adds and removes something
two_layers() {
  mkdir -p top/etc top/data; echo "from the top" >top/etc/issue; echo new >top/data/file; : >top/bin.wh
  mkdir -p top/root; : >top/etc/.wh.passwd; rm top/bin.wh
  mkdir -p "$SMALL/old"; echo below >"$SMALL/old/below"; mkdir top/old; : >top/old/.wh..wh..opq; echo above >top/old/above
  bash "$HERE/make_image.sh" image.tar "${1:-"{}"}" "$SMALL" top
  rm -r "$SMALL/old"
  answers 0 ember load two image.tar; same "two: 2 layers" "$out"
}

test_the_top_layer_wins() {
  two_layers
  answers 0 ember run --rm two sh -c 'cat /etc/issue /data/file; ls /old; ls /etc/passwd 2>&1 || true'
  same "from the top new above ls: /etc/passwd: No such file or directory" "$(paste -sd ' ' <<<"$out")"
}

test_boxes_never_change_the_image() {
  two_layers
  answers 0 ember run --name a two sh -c 'echo mine >/etc/issue; rm /data/file; echo x >/root/x'
  answers 0 ember run --rm two cat /etc/issue /data/file; same "from the top new" "$(paste -sd ' ' <<<"$out")"
  answers 0 ember changes a; same "- data/file
+ etc/issue
+ root/x" "$out"
}

test_what_the_image_says() {
  two_layers '{"Env": ["COLOR=red and blue"], "WorkingDir": "/data", "Entrypoint": ["sh", "-c"], "Cmd": ["pwd; echo $COLOR; id -u"], "User": "7"}'
  answers 0 ember run --rm two; same "/data red and blue 7" "$(paste -sd ' ' <<<"$out")"
  answers 0 ember run --rm two 'echo other'; same other "$out"
}

test_a_user_by_name() {
  mkdir -p top/etc; echo 'www:x:33:44::/:/bin/sh' >top/etc/passwd; echo 'web:x:55:' >top/etc/group
  bash "$HERE/make_image.sh" i.tar '{"User": "www"}' "$SMALL" top; ember load www i.tar
  answers 0 ember run --rm www sh -c 'id -u; id -g'; same "33 44" "$(paste -sd ' ' <<<"$out")"
  bash "$HERE/make_image.sh" i.tar '{"User": "www:web"}' "$SMALL" top; ember load www i.tar
  answers 0 ember run --rm www id -g; same 55 "$out"
  bash "$HERE/make_image.sh" i.tar '{"User": "nobody-here"}' "$SMALL" top; ember load www i.tar
  answers 125 ember run --rm www id; has "no user nobody-here" "$out"
}

test_an_image_that_wants_out() {
  # `env` starts the first word without a "="
  two_layers "$(jq -nc --arg p "touch $PWD/out" '{Env: ["A=1", "-S", "/bin/\($p)", "B=1\ntouch"], Cmd: ["sh", "-c", "echo $A$B"]}')"
  answers 0 ember run --rm two; same "11 touch" "$out"
  same "" "$(ls out 2>/dev/null)"                       # it didn't run a program on the host
  # a link where we want to mount something
  mkdir -p bad; ln -s /etc bad/dev
  bash "$HERE/make_image.sh" bad.tar '{"Cmd": ["true"]}' "$SMALL" bad; ember load bad bad.tar
  answers 125 ember run --rm bad; has "/dev is a link" "$out"
}

test_a_changed_image_is_refused() {
  bash "$HERE/make_image.sh" i.tar '{}' "$SMALL"
  mkdir i; tar -C i -xf i.tar; big=$(find i/blobs -size +100k); printf x | dd of="$big" bs=1 seek=5000 conv=notrunc status=none
  tar -C i -cf i.tar .
  answers 125 ember load bad i.tar; has "isn't what it should be" "$out"
  answers 0 ember images; same "" "$out"
}

test_commit_and_save() {
  two_layers
  ember run --name a two sh -c 'echo mine >/etc/issue; rm -r /old; mkdir /old; echo again >/old/file'
  answers 0 ember commit a three; has "two and one more layer" "$out"
  answers 0 ember run --rm three sh -c 'cat /etc/issue; ls /old'; same "mine file" "$(paste -sd ' ' <<<"$out")"
  # out, and in again somewhere else
  answers 0 ember save three three.tar
  EMBERJAR_HOME=$PWD/other answers 0 ember load again three.tar; same "again: 3 layers" "$out"
  EMBERJAR_HOME=$PWD/other answers 0 ember run --rm again sh -c 'cat /etc/issue; ls /old'
  same "mine file" "$(paste -sd ' ' <<<"$out")"
}

test_others_can_read_what_we_save() {
  command -v skopeo >/dev/null || return 0
  two_layers; ember run --name a two sh -c 'echo mine >/etc/issue'; ember commit a three
  ember save three three.tar
  answers 0 skopeo inspect oci-archive:three.tar; same 3 "$(jq '.Layers | length' <<<"$out")"
}

test_names_and_locks() {
  two_layers
  "$HERE/../emberjar" run --name a two sleep 4321 & soon pgrep -xf 'sleep 4321'
  answers 0 ember boxes; has "a            running" "$out"
  answers 125 ember rm a; has "a is running" "$out"
  answers 125 ember run --name a two true; has "there's a box a already" "$out"
  pkill -xf 'sleep 4321'; pkill -9 -xf 'sleep 4321'; wait
  answers 0 ember boxes; has "a            ended" "$out"
  answers 0 ember rm a; answers 0 ember boxes; same "" "$out"
}
```
:::

:::solution tests/test_world.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# What a program in the box can see, and what it can't

test_it_is_number_one_and_alone() {
  answers 0 ember run --rm "$SMALL" sh -c 'echo $$; ps -o pid,args | wc -l'
  same "1 4" "$(paste -sd ' ' <<<"$out")"      # the title, sh, ps and wc
}

test_it_sees_only_its_folder() {
  answers 0 ember run --rm "$SMALL" cat /etc/issue; same "a small system" "$out"
  answers 0 ember run --rm "$SMALL" sh -c 'ls /; grep -c . /proc/mounts'
  same "bin dev etc proc root sys tmp 12" "$(paste -sd ' ' <<<"$out")"
}

test_the_old_way_out_is_shut() {
  answers 0 chroot "$SMALL" escape; hasnt "a small system" "$out"       # a chroot is open
  answers 0 ember run --rm "$SMALL" escape; has "out: this is a small system" "$out"
}

test_a_name_of_its_own() {
  before=$(uname -n)
  answers 0 ember run --rm --name jar7 "$SMALL" hostname; same jar7 "$out"
  same "$before" "$(uname -n)"
  answers 125 ember run --name '../x' "$SMALL" hostname; has "good name" "$out"
}

test_nothing_is_left_on_the_host() {
  before=$(cat /proc/self/mounts)
  answers 0 ember run --rm "$SMALL" sh -c 'mount -t tmpfs x /tmp; echo hi >/tmp/file'
  same "$before" "$(cat /proc/self/mounts)"
  [ ! -e "$SMALL/tmp/file" ]
}

test_the_exit_status() {
  answers 0 ember run --rm "$SMALL" true
  answers 7 ember run --rm "$SMALL" sh -c 'exit 7'
  answers 127 ember run --rm "$SMALL" no-such-program
  answers 126 ember run --rm "$SMALL" /etc/issue
  answers 125 ember run /no/such/folder true
}

test_input_and_output_go_through() {
  same HELLO "$(echo hello | ember run --rm "$SMALL" tr a-z A-Z)"
}

test_no_settings_of_ours_get_in() {
  SECRET=1 answers 0 ember run --rm "$SMALL" env; hasnt SECRET "$out"; has HOME=/root "$out"
}

test_no_open_file_of_ours_gets_in() {
  exec 7</etc 8</
  answers 0 ember run --rm "$SMALL" sh -c 'ls /proc/self/fd/7/ /proc/self/fd/8/ 2>&1 | grep -c "No such"'
  same 2 "$out"
}

test_devices() {
  answers 0 ember run --rm "$SMALL" sh -c 'head -c 5 /dev/urandom | wc -c; echo x >/dev/null; echo y | cat /dev/stdin; ls /dev | wc -l'
  same "5 y 13" "$(paste -sd ' ' <<<"$out")"
}

test_when_emberjar_dies_the_box_dies() {
  "$HERE/../emberjar" run --rm "$SMALL" sleep 54321 & soon pgrep -xf 'sleep 54321'
  kill -9 $!; soon not pgrep -xf 'sleep 54321'
}
```
:::

## Self-check

- [ ] I can say what an image consists of, and what one sum guarantees
- [ ] I know how a layer says that a file or a whole folder is gone
- [ ] I can explain what happens in overlayfs when a box changes a big file
- [ ] I know why the user is looked up inside
- [ ] All 20 tests pass

> [!CHECK]
> Two boxes from the same image: delete `/etc/passwd` in one of them. The other still has it, and `changes` shows a single line.

Next: [F3.3: Limits](/tracks/linux-full-scale/f3-3-limits)
