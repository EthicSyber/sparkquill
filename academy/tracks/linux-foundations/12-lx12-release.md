---
title: "LX12: A release you can pull the plug on"
group: "Part 3: Networks, logs and defence"
summary: "Put new versions of a website online with a script that checks everything first and switches in one step, then test it properly - kill it before every single command, damage the download, fill the disk, and count the visitors who noticed."
labs: [linux-bash-scripting]
---
## What you'll build

`ship.sh` puts a new version of a website online. A short script can do that, and it goes well for months. Then one day the connection drops in the middle, and the site is half old, half new, or gone.

So you'll write it so that it can stop **anywhere**, and then prove it. One script kills it before its first command, then before its second, and so on, up to the last. Another counts what visitors see meanwhile:

```text
ship.sh: killed in 50 places
site broken: 0, second run failed: 0, something left behind: 0
```

## What you'll learn

- Preparing out of sight, and switching in one step
- Why `ln -sfn` isn't one step, and what is
- Checking arguments, downloads and the finished site before you trust them
- Going back automatically when the new version doesn't work
- Scripts that are safe to run again after anything
- **Fault injection** in Bash: `BASH_ENV`, a `DEBUG` trap and `kill -9`

You need [LX5](/tracks/linux-foundations/lx05-bash-scripts) for `set -euo pipefail`, `trap` and `flock`, and nginx from [LX11](/tracks/linux-foundations/lx11-ship-it). `sudo apt install nginx-light strace shellcheck` gets you what's missing. Use a practice machine: the tests empty `/srv/site` again and again.

## Step 1: a site and two versions

A small nginx site on a port of its own, `site.conf`:

```nginx
server {
    listen 127.0.0.1:8080;
    root /srv/site/current;
    server_tokens off;
}
```

```text
$ cd ~/ship
$ sudo install -d -o ubuntu -g ubuntu /srv/site
$ sudo cp site.conf /etc/nginx/conf.d/
$ sudo nginx -t
nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/nginx.conf test is successful
$ sudo systemctl restart nginx
```

`build.sh` plays the part of your build server. It packs a site with 201 pages and writes a checksum next to it:

```bash
#!/bin/bash
# build.sh VERSION - pack a small site into ~/builds, with its checksum
set -euo pipefail
version=$1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
printf '<!doctype html>\n<title>Tea shop</title>\n<h1>Tea of the week</h1>\n<p>version %s</p>\n' "$version" > "$work/index.html"
mkdir "$work/teas"
for n in {001..200}; do echo "<h1>Tea number $n</h1>" > "$work/teas/$n.html"; done
mkdir -p ~/builds
chmod 755 "$work"             # mktemp makes private folders, and tar remembers that
tar -czf ~/builds/"site-$version.tar.gz" -C "$work" .
cd ~/builds
sha256sum "site-$version.tar.gz" > "site-$version.tar.gz.sha256"
echo "built $version"
```

```text
$ for v in 1.0.0 1.1.0 1.2.0 1.3.0; do bash build.sh $v; done
built 1.0.0
built 1.1.0
built 1.2.0
built 1.3.0
```

And something has to hand out the builds. In a second terminal:

```bash
python3 -m http.server 9000 --bind 127.0.0.1 --directory ~/builds
```

## Step 2: the short script

```bash
#!/bin/bash
# careless.sh VERSION - put a new version of the site online
set -euo pipefail
cd /srv/site
curl -fsS -o new.tar.gz "http://127.0.0.1:9000/site-$1.tar.gz"
rm -rf current
mkdir current
tar -xzf new.tar.gz -C current
rm new.tar.gz
echo "$1 is live"
```

It even has `set -euo pipefail`. Try it, with a visitor who keeps reading a page during 20 releases (`visitors.sh` is in the project solution):

```text
$ bash careless.sh 1.0.0
1.0.0 is live
$ curl -s http://127.0.0.1:8080/ | tail -n 1
<p>version 1.0.0</p>
$ bash visitors.sh careless.sh
careless.sh: 6144 visits, 1528 errors
```

A good part of the visits ended in an error, because between `rm -rf current` and the end of `tar` there's no complete site. This one is small. With a big site and a slow disk, those are long seconds. And if `tar` fails, because the disk is full or the file is damaged, it stays that way: the old version has been deleted already.

## Step 3: prepare out of sight, switch in one step

The repair is a different order. **Everything that can go wrong happens before anyone can see it.** Each version gets a folder of its own, and `current` is only a link that says which one is live:

```text
/srv/site/
├── releases/
│   ├── 1.0.0/
│   └── 1.1.0/
└── current -> releases/1.1.0
```

Now a release is a change to one link, and going back is the same change in the other direction. Here's the whole script:

```bash
#!/bin/bash
# ship.sh VERSION - put a version of the site online, all of it or nothing
#   SITE   where it lives            (default /srv/site)
#   FROM   where the builds are      (default http://127.0.0.1:9000)
#   CHECK  the page that must work   (default http://127.0.0.1:8080/)
set -euo pipefail
umask 022

site=${SITE:-/srv/site}
from=${FROM:-http://127.0.0.1:9000}
check=${CHECK:-http://127.0.0.1:8080/}
keep=3

say() { echo "$*"; logger -t ship -- "$*" || true; }
die() { say "ERROR: $*" >&2; exit 1; }

healthy() {     # does the site answer, and with this version?
    local page
    page=$(curl -fsS --max-time 5 --retry 3 --retry-delay 1 "$check" 2>&1) && [[ $page == *"version $1<"* ]]
}

point_to() {    # let "current" point to a release, in one step
    ln -sfn "releases/$1" "$site/.next"
    mv -T "$site/.next" "$site/current"
}

# 1. Look before touching anything
[[ $# -eq 1 && $1 =~ ^[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}$ ]] || { echo "usage: ship.sh VERSION, such as 1.4.2" >&2; exit 2; }
version=$1
[[ -d $site ]] || die "no folder $site"
exec 9> "$site/.lock"
flock -n 9 || die "someone else is shipping right now"
rm -rf "$site"/.new-* "$site/.next"         # left behind by a run that was killed

live=$(readlink "$site/current" || true)
live=${live#releases/}
if [[ $live == "$version" ]]; then
    healthy "$version" || die "$version is live already, but it doesn't work"
    say "$version is live already"
    exit 0
fi

# 2. Get everything ready, out of sight
work=$(mktemp -d "$site/.new-XXXXXX")       # on the same disk, so that mv is one step
trap 'rm -rf "$work"' EXIT
file=site-$version.tar.gz
for f in "$file" "$file.sha256"; do
    curl -fsS --max-time 60 --retry 3 -o "$work/$f" "$from/$f" || die "can't get $f"
done
(cd "$work" && sha256sum --check --status "$file.sha256") || die "$file is damaged"
mkdir "$work/site"
tar -xzf "$work/$file" -C "$work/site" --no-same-owner || die "can't unpack $file"
[[ -s $work/site/index.html ]] || die "$file has no index.html"
mkdir -p "$site/releases"
rm -rf "$site/releases/$version"
mv -T "$work/site" "$site/releases/$version"

# 3. Switch, look, and switch back if it doesn't work
point_to "$version"
if ! healthy "$version"; then
    [[ -n $live ]] || die "$version doesn't work, and there's nothing to go back to"
    point_to "$live"
    die "$version doesn't work, went back to $live"
fi
say "$version is live (before: ${live:-nothing})"

# 4. Tidy up. The new version is live, so nothing here may count as a failure.
spare=$((keep - 2))                         # besides the new one and the one before
mapfile -t names < <(cd "$site/releases" && printf '%s\n' * | sort -rV)
for name in "${names[@]}"; do
    if [[ $name == "$version" || $name == "$live" ]]; then continue; fi
    if (( spare > 0 )); then spare=$((spare - 1)); continue; fi
    rm -rf "$site/releases/$name" || say "couldn't remove $name"
done
```

```text
$ rm -rf /srv/site/*
$ bash ship.sh 1.0.0
1.0.0 is live (before: nothing)
$ bash ship.sh 1.1.0
1.1.0 is live (before: 1.0.0)
$ bash ship.sh 1.1.0
1.1.0 is live already
$ ls -l /srv/site
total 4
lrwxrwxrwx 1 ubuntu ubuntu   14 Dec 23 03:18 current -> releases/1.1.0
drwxr-xr-x 4 ubuntu ubuntu 4096 Dec 23 03:18 releases
$ bash visitors.sh ship.sh
ship.sh: 20480 visits, 0 errors
```

Read it once more from the top, and ask at each line: what if it ends here?

- **Part 1** changes nothing except for leftovers. The version ends up in a path and in a web address, so it must look exactly like `1.4.2`. `../../etc` doesn't, and neither does `-rf`.
- **Part 2** works in a folder called `.new-` and some random letters. If it ends there, the site hasn't noticed. The finished folder is moved to `releases/` with one `mv`, so whatever is in `releases/` is **complete**.
- **Part 3** is the switch.
- **Part 4** may fail. The new version is live, so a problem with old folders gets a line in the log and nothing more.

> [!NOTE]
> The checksum finds a **damaged** download. It doesn't protect you from an attacker: whoever can change the build on that server can change the checksum too. For that you'd sign the builds, as `apt` does ([LX7](/tracks/linux-foundations/lx07-disks-packages-updates)).

## Step 4: is it really one step?

`point_to` uses two commands where one would do. `ln -sfn` replaces a link, so why not simply `ln -sfn "releases/$1" "$site/current"`? Ask **strace**, which shows what a program asks the kernel to do:

```text
$ cd /tmp
$ ln -sfn one demo
$ strace ln -sfn two demo 2>&1 | grep -E 'unlink|symlink|rename'
unlink("demo")                          = 0
symlink("two", "demo")                  = 0
```

Two steps: delete the old link, make the new one. In between there's no `current` at all. `mv` onto an existing name is a single `rename`, and the kernel promises that everyone sees the old one or the new one:

```text
$ ln -s three demo.next
$ strace mv -T demo.next demo 2>&1 | grep -E 'unlink|symlink|rename'
renameat2(AT_FDCWD, "demo.next", AT_FDCWD, "demo", RENAME_NOREPLACE) = -1 EEXIST (File exists)
renameat(AT_FDCWD, "demo.next", AT_FDCWD, "demo") = 0
$ cd ~/ship
```

(The first attempt asks not to overwrite anything, and the second one does the work.) `-T` is needed because `demo` leads to a folder in real life, and `mv` would otherwise put the new link **inside** it.

Does such a tiny gap matter? With `ln -sfn` in `point_to`, `visitors.sh` counted **8 errors in 22,528 visits**. With `mv -T`, none. Some versions of `ln` do it the safe way, others don't, and the script shouldn't depend on it.

## Step 5: kill it everywhere

Reading a script and asking "what if it ends here?" is good. Trying it is better. Bash gives you two things for that:

- `trap '...' DEBUG` runs something before **every** command.
- If the variable `BASH_ENV` is set, Bash reads that file before it starts a script. So you can slip the trap in without changing the script.

```bash
# shellcheck shell=bash disable=SC2034
# killat.sh - loaded by bash before a script (BASH_ENV): ends it with kill -9 just before command number KILL_AT
if [[ -n ${KILL_AT:-} ]]; then
    unset BASH_ENV                      # not for scripts that the script starts
    killat_count=0
    set -o functrace                    # inside functions too
    trap '(( ++killat_count == KILL_AT )) && kill -9 $$' DEBUG
fi
```

`kill -9` can't be caught, so no `trap ... EXIT` gets a chance. It's what a power cut looks like from the script's point of view. And then one kill for each command:

```bash
#!/bin/bash
# killtest.sh SCRIPT - from 1.0.0, ship 1.1.0, and kill the script before its first command, its second, its third...
# After each: is the site whole? Does a second run finish the job? It empties /srv/site first.
set -uo pipefail
script=$1
page=http://127.0.0.1:8080
broken=0 stuck=0 litter=0 n=0

whole() {       # one complete version, old or new
    local index
    index=$(curl -fs "$page/") && [[ $index == *'version 1.'[01]'.0<'* ]] && curl -fs "$page/teas/200.html" > /dev/null
}

while true; do
    n=$((n + 1))
    rm -rf /srv/site/{*,.[!.]*}
    bash "$script" 1.0.0 > /dev/null || exit 1
    KILL_AT=$n BASH_ENV=$PWD/killat.sh bash "$script" 1.1.0 > /dev/null 2>&1
    status=$?
    (( status == 137 )) || break        # it reached the end: every place has been tried
    whole || broken=$((broken + 1))
    { bash "$script" 1.1.0 > /dev/null 2>&1 && [[ $(curl -fs "$page/") == *'version 1.1.0<'* ]]; } || stuck=$((stuck + 1))
    if compgen -G '/srv/site/.n*' > /dev/null; then litter=$((litter + 1)); fi
done 2> /dev/null
echo "$script: killed in $((n - 1)) places"
echo "site broken: $broken, second run failed: $stuck, something left behind: $litter"
(( broken + stuck + litter == 0 ))
```

After every kill it asks three questions. Is the site whole, old or new? Does running it again finish the job? Is anything left lying around?

```text
$ bash killtest.sh careless.sh
careless.sh: killed in 8 places
site broken: 2, second run failed: 0, something left behind: 0
$ bash killtest.sh ship.sh
ship.sh: killed in 50 places
site broken: 0, second run failed: 0, something left behind: 0
```

Fifty ways to die, and after each one the site is fine and the next run puts things right.

It wasn't like that at the first attempt. The line that removes old `.new-*` folders used to be in part 2, where they're made. That looked tidy. But when the script was killed **after** the switch, the next run said "is live already" and stopped before it got there. `killtest.sh` reported 18 places with leftovers, and the line moved up.

> [!PITFALL]
> A test like this only finds what it tries. It kills **between** commands, so it doesn't see the gap inside `ln -sfn`: with that change, it still reports 0, 0 and 0. The visitors found it. Two different tests are worth more than one test run twice.

## Step 6: everything else that goes wrong

A kill is only one kind of trouble. `test_ship.sh` tries the others. For each it checks the message **and** that the right version is live afterwards:

```bash
expect 'a version nobody built' "can't get"                 1.0.0 -- bash ship.sh 8.8.8
expect 'the server is down'     "can't get"                 1.0.0 -- env FROM=http://127.0.0.1:9 bash ship.sh 1.1.0

mkdir "$work/empty"
pack 9.0.0 "$work/empty"
expect 'a build without a page' 'has no index.html'         1.0.0 -- bash ship.sh 9.0.0

mkdir "$work/private"
echo '<p>version 9.1.0</p>' > "$work/private/index.html"
chmod 700 "$work/private"
pack 9.1.0 "$work/private"
expect 'nginx may not read it'  'went back to 1.0.0'        1.0.0 -- bash ship.sh 9.1.0

pack 9.2.0 "$work/private"
truncate -s -20 ~/builds/site-9.2.0.tar.gz
expect 'a damaged download'     'is damaged'                1.0.0 -- bash ship.sh 9.2.0

expect 'the disk is full'       "can't get"                 1.0.0 -- bash -c 'ulimit -f 1; bash ship.sh 1.1.0'
expect 'two at the same time'   'someone else is shipping'  1.0.0 -- flock /srv/site/.lock bash ship.sh 1.1.0
expect 'and a good one'         '1.1.0 is live'             1.1.0 -- bash ship.sh 1.1.0
expect 'the same one again'     'is live already'           1.1.0 -- bash ship.sh 1.1.0
expect 'and back'               '1.0.0 is live'             1.0.0 -- bash ship.sh 1.0.0
```

```text
$ bash test_ship.sh
ok    version ''
ok    version 1.0
ok    version ../../etc
ok    version -rf
ok    version 1.0.0\ 1.1.0
ok    version $'1.0.0\n'
ok    version 1.0.0\;\ reboot
ok    version \$\(reboot\)
ok    no version at all
ok    a version nobody built
ok    the server is down
ok    a build without a page
ok    nginx may not read it
ok    a damaged download
ok    the disk is full
ok    two at the same time
ok    and a good one
ok    the same one again
ok    and back
```

Two of the tricks are useful elsewhere:

- `FROM=http://127.0.0.1:9` points to a port where nobody answers. Because `ship.sh` takes its addresses from variables with sensible defaults, a test can replace the world around it.
- `ulimit -f 1` forbids the script to write files of more than 1 KB. That's a full disk without filling one.

"nginx may not read it" is a true story. `mktemp -d` makes private folders, `tar` remembers the permissions, and the first build of this very site unpacked into a folder that nginx wasn't allowed to open. Every file was there and every checksum was right. Only the last check, "does the site answer, and with this version?", noticed. That's why `ship.sh` asks the **website** and doesn't just look at the files.

> [!INTERVIEW]
> "How do you deploy without downtime?" Whatever the tools are, the answer has the same parts. Build once, and check what you received. Prepare the new version next to the old one. Switch in one step. Look at it from the outside, and go back by yourself if it's wrong. Keep the old version for a while. Kubernetes, a cloud platform and these 75 lines of Bash all do that.

## Step 7: who did what, and when?

Everything that `say` prints also goes to the journal, so the server remembers it when your terminal is closed:

```text
$ journalctl -t ship -n 5 --no-pager -o short-iso
2026-12-23T03:19:02+00:00 sparkbox ship[5498]: ERROR: can't get site-1.1.0.tar.gz
2026-12-23T03:19:02+00:00 sparkbox ship[5505]: ERROR: someone else is shipping right now
2026-12-23T03:19:02+00:00 sparkbox ship[5529]: 1.1.0 is live (before: 1.0.0)
2026-12-23T03:19:02+00:00 sparkbox ship[5548]: 1.1.0 is live already
2026-12-23T03:19:02+00:00 sparkbox ship[5572]: 1.0.0 is live (before: 1.1.0)
```

"Since when is it slow?" is the first question in most incidents. "Since 14:05, and 1.4.2 went live at 14:04" is a good start.

## Practice

**1.** The build server is down, and 1.1.0 turns out to be a disaster. Write `back.sh VERSION`, which goes back to a release that's still on the machine.

:::hint
The folder in `releases/` is complete, or it wouldn't be there. So there's nothing to download and nothing to unpack. You need the check of the version, the lock and the switch.
:::

:::solution
```bash
#!/bin/bash
# back.sh VERSION - go back to a release that's still here, without the build server
set -euo pipefail
site=${SITE:-/srv/site}
[[ $# -eq 1 && $1 =~ ^[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}$ ]] || { echo "usage: back.sh VERSION" >&2; exit 2; }
exec 9> "$site/.lock"
flock -n 9 || { echo "someone is shipping right now" >&2; exit 1; }
if [[ ! -d $site/releases/$1 ]]; then
    echo "$1 isn't here any more. There are:" "$(cd "$site/releases" && echo *)" >&2
    exit 1
fi
ln -sfn "releases/$1" "$site/.next"
mv -T "$site/.next" "$site/current"
echo "$1 is live"
```

```text
$ bash back.sh 1.0.0
1.0.0 is live
$ bash back.sh 7.0.0
7.0.0 isn't here any more. There are: 1.0.0 1.1.0
```

In the message, `echo *` lists the folder. That's fine here, because only `ship.sh` puts names there, and it checked them.
:::

**2.** `killtest.sh` kills the script between commands. What if the kill comes in the middle of `tar`, `rm -rf` or `mv`? Go through `ship.sh` and answer for each.

:::answer
- `tar` unpacks into `.new-...`. Half a site is left there, nobody sees it, and the next run removes it.
- `rm -rf "$site/releases/$version"` removes a folder that isn't live, since a live version never gets this far. Half of it may be left, and the next run removes the rest. In between, it's the one moment when something in `releases/` isn't complete.
- `mv` inside one disk is a single `rename`. It has happened or it hasn't.
- `rm -rf` in part 4 can leave half of an old release. That one stays until the next release, and `back.sh` might use it. If that worries you, rename the folder to `.new-old` first and delete that.
:::

**3.** `kill -9` stops the script, but the machine goes on. What's different in a real power cut?

:::answer
Linux keeps freshly written files in memory for a while and writes them to disk later. After a power cut, the link could already point to 1.1.0 while some of its files are empty. `sync -f "$work/site"` before the `mv` waits until that disk has everything. For a site that you can ship again in a minute, it hardly matters. For data that exists only once, it does.
:::

## Project solution

> [!PROJECT]
> **ship**: a release script that prepares in private, switches in one step, checks from the outside and goes back by itself, together with three tests: killed before every command, every kind of bad input, and visitors who keep reading.

:::solution Project solution
`site.conf`, `build.sh`, `careless.sh`, `ship.sh`, `killat.sh` and `killtest.sh` are complete in the steps above. `visitors.sh`:

```bash
#!/bin/bash
# visitors.sh SCRIPT - 20 releases in a row while visitors keep reading a page. It empties /srv/site first.
set -euo pipefail
script=$1
rm -rf /srv/site/{*,.[!.]*}
bash "$script" 1.0.0 > /dev/null
answers=$(mktemp)
trap 'rm -f "$answers"' EXIT
curl -s -o /dev/null -w '%{http_code}\n' 'http://127.0.0.1:8080/teas/200.html?[1-1000000]' > "$answers" &
visitor=$!
for _ in {1..10}; do
    bash "$script" 1.1.0 > /dev/null
    bash "$script" 1.0.0 > /dev/null
done
kill "$visitor"
wait "$visitor" 2> /dev/null || true
echo "$script: $(wc -l < "$answers") visits, $(grep -cv '^200$' "$answers" || true) errors"
```

`test_ship.sh`:

```bash
#!/bin/bash
# test_ship.sh - everything that should stop a release, and what the site looks like afterwards.
# It empties /srv/site and expects nginx on 8080 and ~/builds on 9000.
set -uo pipefail
page=http://127.0.0.1:8080/
failed=0

expect() {      # NAME, PART OF THE MESSAGE, VERSION THAT MUST BE LIVE; the command comes after --
    local name=$1 message=$2 live=$3 output
    shift 4
    output=$("$@" 2>&1)
    if [[ $output == *"$message"* && $(curl -fs "$page") == *"version $live<"* ]]; then
        echo "ok    $name"
    else
        echo "FAIL  $name: $output"
        failed=1
    fi
}

pack() {        # VERSION, FOLDER: a build made by hand, with a correct checksum
    tar -czf ~/builds/"site-$1.tar.gz" -C "$2" .
    (cd ~/builds && sha256sum "site-$1.tar.gz" > "site-$1.tar.gz.sha256")
}

work=$(mktemp -d)
trap 'rm -rf "$work" ~/builds/site-9.*' EXIT
rm -rf /srv/site/{*,.[!.]*}
bash ship.sh 1.0.0 > /dev/null

# shellcheck disable=SC2016
for bad in '' '1.0' '../../etc' '-rf' '1.0.0 1.1.0' $'1.0.0\n' '1.0.0; reboot' '$(reboot)'; do
    expect "version $(printf '%q' "$bad")" 'usage:' 1.0.0 -- bash ship.sh "$bad"
done
expect 'no version at all'      'usage:'                    1.0.0 -- bash ship.sh
expect 'a version nobody built' "can't get"                 1.0.0 -- bash ship.sh 8.8.8
expect 'the server is down'     "can't get"                 1.0.0 -- env FROM=http://127.0.0.1:9 bash ship.sh 1.1.0

mkdir "$work/empty"
pack 9.0.0 "$work/empty"
expect 'a build without a page' 'has no index.html'         1.0.0 -- bash ship.sh 9.0.0

mkdir "$work/private"
echo '<p>version 9.1.0</p>' > "$work/private/index.html"
chmod 700 "$work/private"
pack 9.1.0 "$work/private"
expect 'nginx may not read it'  'went back to 1.0.0'        1.0.0 -- bash ship.sh 9.1.0

pack 9.2.0 "$work/private"
truncate -s -20 ~/builds/site-9.2.0.tar.gz
expect 'a damaged download'     'is damaged'                1.0.0 -- bash ship.sh 9.2.0

expect 'the disk is full'       "can't get"                 1.0.0 -- bash -c 'ulimit -f 1; bash ship.sh 1.1.0'
expect 'two at the same time'   'someone else is shipping'  1.0.0 -- flock /srv/site/.lock bash ship.sh 1.1.0
expect 'and a good one'         '1.1.0 is live'             1.1.0 -- bash ship.sh 1.1.0
expect 'the same one again'     'is live already'           1.1.0 -- bash ship.sh 1.1.0
expect 'and back'               '1.0.0 is live'             1.0.0 -- bash ship.sh 1.0.0
exit "$failed"
```

`check.sh` runs all of it, and ShellCheck first:

```bash
#!/bin/bash
# check.sh - ShellCheck, then every test. It empties /srv/site: for a practice machine only.
set -euo pipefail
cd "$(dirname "$0")"
shellcheck ./*.sh
bash test_ship.sh
bash killtest.sh ship.sh
result=$(bash visitors.sh ship.sh)
echo "$result"
[[ $result == *' 0 errors' ]]
echo "all good"
```

```text
$ bash check.sh | tail -n 6
ok    the same one again
ok    and back
ship.sh: killed in 50 places
site broken: 0, second run failed: 0, something left behind: 0
ship.sh: 22528 visits, 0 errors
all good
```
:::

## Quick reference

| Need | Use |
|---|---|
| replace a link in one step | `ln -sfn NEW .next`, then `mv -T .next current` |
| prepare on the same disk | `mktemp -d "$site/.new-XXXXXX"` |
| only accept a real version | `[[ $1 =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]` |
| check a download | `sha256sum --check --status FILE.sha256` |
| does the site work? | `curl -fsS --max-time 5 URL`, and look for the version |
| leftovers of a killed run | remove them at the start, once you have the lock |
| run something before each command | `trap '...' DEBUG`, with `set -o functrace` for functions |
| slip a file into a script | `BASH_ENV=file bash script.sh` |
| pretend that the disk is full | `ulimit -f 1` |
| see what a program really does | `strace PROGRAM 2>&1 \| grep rename` |

## Self-check

**Q1.** `careless.sh` has `set -euo pipefail`. Why isn't that enough?

:::answer
It stops the script at the first error, which is right. But by then the old site has been deleted. Stopping in time isn't the same as leaving things in order. For that, the steps have to be in an order in which you can stop anywhere.
:::

**Q2.** Why does `ship.sh` unpack inside `/srv/site` and not in `/tmp`?

:::answer
`mv` is a single step only within one disk. `/tmp` is often a disk of its own (on Ubuntu 26.04 it's in memory), and then `mv` copies file by file, and someone can see half of it.
:::

**Q3.** Why does the script check a version that's live already, when it could simply say so and stop?

:::answer
The run before may have been killed between the switch and the check. Then the version is live, but nobody ever looked whether it works.
:::

**Q4.** Your script can't be killed in 50 places without someone noticing, but it only has 75 lines. Is a test like this worth it?

:::answer
It took fewer than 40 lines and runs in a few seconds, and it found a mistake that reading hadn't. For a script that you run once, no. For one that touches something people depend on, every week, for years, yes.
:::
