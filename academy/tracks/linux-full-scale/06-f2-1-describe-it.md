---
title: "F2.1: Describe it, don't command it"
group: "Level 2: Running (stokehold)"
summary: Replace a setup script by a description, look before you change, and get a program that can run a hundred times and only does what's missing.
decks: [sysrecon-linux]
labs: [linux-bash-scripting]
tags: [linux, bash, administration]
---
## What you'll build

A folder that says how a server should be, and a program that gets it there:

```text
$ cd ~/stokehold
$ sudo ./stokehold apply | tail -5
    remove the link
service nginx
    inactive -> active
    disabled -> enabled
sparkbox: 12 changed, 0 fine
$ sudo ./stokehold apply
sparkbox: 0 changed, 12 fine
```

The second time, nothing was changed. Now somebody works on the server by hand:

```text
$ echo 'server_tokens on;' | sudo tee -a /etc/nginx/sites-available/web > /dev/null
$ sudo chmod 644 /home/ada/.ssh/authorized_keys
$ sudo ./stokehold plan; echo "status $?"
file /home/ada/.ssh/authorized_keys
    ada:ada 644 -> ada:ada 600
file /etc/nginx/sites-available/web
    -server_tokens on;
sparkbox: 2 would change, 10 fine
status 1
$ sudo ./stokehold apply | tail -1
sparkbox: 2 changed, 10 fine
```

`plan` says what's different, in detail, and touches nothing. `apply` puts it right.

## What you'll learn

- why a setup script works only once
- **idempotent**: a word for "doing it twice is the same as doing it once"
- one shape for all kinds of things: look, change, look again
- a small language made of Bash functions
- testing a program that installs packages, without installing any

> [!PITFALL]
> `stokehold` changes users, files and services. Use a practice machine that you can throw away.

This level stands on its own. You don't need the program from level 1, but you do need what it taught: `set -e` and its holes, writing files with `mv`, and tests in Bash.

## Break it: the setup script, twice

Everybody has written one of these:

```bash
mkdir -p ~/try && cd ~/try
cat > setup.sh <<'END'
#!/bin/bash
echo 'vm.swappiness = 10' >> try.conf
sudo useradd --create-home bob
mkdir -p releases/1 && ln -s releases/1 current
echo 'setup done'
END
```

```text
$ bash setup.sh
setup done
$ bash setup.sh
useradd: user 'bob' already exists
setup done
$ cat try.conf; find current/ releases
vm.swappiness = 10
vm.swappiness = 10
current/
current/1
releases
releases/1
releases/1/1
```

The second run did three different wrong things:

1. The line is in the file twice. With two different values, the file would contradict itself.
2. `useradd` failed, and the script went on. With `set -e` it would have stopped there, and the rest would never have happened.
3. There's a link **inside** `releases/1`. `ln -s` found a folder with the name `current`, and put the new link into it. No error, and nobody notices for months.

So nobody dares to run the script again. The server gets changed by hand from then on, and after a year nobody can say how it's set up. The script was a list of **commands**. What we want to write down is a **state**.

## Step 1: the description

```bash
# shellcheck shell=bash
# A web server with one page
package nginx-light

dir /srv/web
file /srv/web/index.html text="<h1>Hello from $HOST</h1>"

file /etc/nginx/sites-available/web from=- <<'END'
server {
    listen 80 default_server;
    root /srv/web;
    server_tokens off;
}
END
link /etc/nginx/sites-enabled/web to=../sites-available/web
gone /etc/nginx/sites-enabled/default

service nginx
```

It reads like a list of things, and each line is a sentence about how the world should be. Nothing in it says "create" or "change". The order counts, as nginx needs its settings before it starts.

The description consists of **roles**, and a list says which machine has which:

```text
# name     what it is
sparkbox   base web
web1       base web
db1        base
```

That's Bash. `package`, `file` and `service` are functions, and because of that you get variables, loops and conditions for free. The other way would be a format of its own, such as YAML. That's easier to check, but sooner or later everybody needs a loop, and then the format grows into a bad programming language. For a program of a few hundred lines, Bash is the better deal. The price is that a description can do anything, so only people you trust may write one.

## Step 2: one shape for everything

There are nine kinds of things, and all work in the same way. Two functions each:

- `KIND_diff` prints what's different from the description. **If it prints nothing, all is well.**
- `KIND_make` changes it.

For a link:

```bash
# ------------------------------------------------------------------------------------ link PATH to=GOAL
knows link "to"
link_diff() {
  local kind now
  : "${O[to]?needs to=}"
  kind=$(what_is "$ROOT$1")
  case $kind in
    nothing) echo "new link to ${O[to]}" ;;
    link) now=$(readlink "$ROOT$1"); [ "$now" = "${O[to]}" ] || echo "$now -> ${O[to]}" ;;
    *) echo "there's a $kind in the way" >&2; return 1 ;;
  esac
}
```

```bash
link_make() {
  local new
  new=$(dirname "$ROOT$1")/.stokehold.$$
  ln -sfn "${O[to]}" "$new"
  mv -T "$new" "$ROOT$1"
}
```

One function answers two questions at once: is there something to do, and what is it? So the text that `plan` prints can't be wrong about what `apply` will do.

`ln -n` and `mv -T` are there because of what happened above. They treat a link to a folder as a link, and don't walk into it.

## Step 3: look, change, look again

```bash
# want KIND NAME [OPTION=VALUE...]
want() {
  local kind=$1 name=${2:-} arg
  shift 2 || fail "$kind needs a name"
  O=()
  for arg in "$@"; do
    [[ $arg == *=* && " ${MAY[$kind]} " == *" ${arg%%=*} "* ]] || fail "$kind $name: what's '$arg'?"
    O[${arg%%=*}]=${arg#*=}
  done
  [ "${O[from]-}" != - ] || cat >"$work/text"     # the text is right below, in the description

  try "${kind}_diff" "$name"
  [ "$status" = 0 ] || give_up "$kind $name" "can't be looked at"
  if [ -z "$answer" ]; then fine=$((fine + 1)); return; fi

  changed=$((changed + 1))
  printf '%s %s\n' "$kind" "$name"
  echo "    ${answer//$'\n'/$'\n    '}"
  [ "$MODE" = apply ] || return 0

  try "${kind}_make" "$name"
  [ "$status" = 0 ] || give_up "$kind $name" "couldn't be changed"
  try "${kind}_diff" "$name"
  [ -z "$answer" ] || give_up "$kind $name" "still isn't as described" "$answer"
}
```

This is the whole program, really. Three decisions are in it:

**It looks again after the change.** If the thing still isn't as described, one of the two functions is wrong, or something on the machine works against us. Try it with a small mistake:

```text
$ cat ~/typo/site/roles/base.sh
step swappiness unless='grep -qx "vm.swappiness=10" /etc/sysctl.d/x.conf' do='echo "vm.swappiness = 10" >> /etc/sysctl.d/x.conf'
$ sudo ~/typo/stokehold apply; echo "status $?"
step swappiness
    do: echo "vm.swappiness = 10" >> /etc/sysctl.d/x.conf
stokehold: step swappiness still isn't as described
    do: echo "vm.swappiness = 10" >> /etc/sysctl.d/x.conf
status 2
```

The test looks for a line without spaces, and the command writes one with spaces. Without the second look, the file would grow by one line every night, and each run would report success.

**It stops at the first thing that fails.** What comes later may need what came before. Half a web server that isn't started is better than one that starts with half of its settings.

**"Can't be looked at" is a mistake, and not a difference.** That's the lesson from sootprint. If `file` finds a folder where it expected a file, it doesn't delete the folder. It stops, and a person decides.

`try` runs each function in such a way that `set -e` works inside. You know the hole from F1.1: in an `if`, or to the left of `||`, it would be off.

## Step 4: a file, and what can go wrong with it

```bash
file_make() {
  local new
  new=$(mktemp "$(dirname "$ROOT$1")/.stokehold.XXXXXX")     # only for us, until it's complete
  file_text >"$new"
  chown "$(opt owner "$NOBODY")" "$new"
  chmod "$(opt mode 644)" "$new"
  sync "$new"
  mv -T "$new" "$ROOT$1"
}
```

- `mktemp` makes a file that only its owner can read. The rights are widened when it's complete. If the text is a password, there's no moment in which others can read it.
- The new file is in the **same folder**. Only then is `mv` a single step. A program that reads the settings right now gets all of the old ones, or all of the new ones.
- Its name begins with a dot. nginx, cron and `sudo` read whole folders, and all of them leave out such files.

And one more trap, in the function that finds the text:

```bash
file_text() {
  case ${O[from]-none} in
    -) cat "$work/text" ;;
    none) printf '%s\n' "${O[text]?needs from= or text=}" ;;
    *) cat "$SITE/files/${O[from]}" ;;
  esac
}
```

What if somebody writes `file /etc/ssh/sshd_config mode=600`, and wants to change only the rights? There's no text, so the program could take an empty one, and it would empty the file. Say it instead: `needs from= or text=`. **A forgotten word must never mean "delete".** For the same reason, `gone` removes files, links and empty folders, and refuses a folder with something in it.

A file with `secret=yes` never shows its contents. Otherwise, `plan` would print passwords, and they'd end up in a log.

## Step 5: test it without a server

A test that installs nginx takes a minute and needs root. Two tricks avoid it:

- `STOKE_ROOT` is a folder that's put before every path. It plays the disk.
- `STOKE_PATH` begins with a folder full of small actors. This is the one that plays `systemctl`:

```bash
#!/bin/bash
# plays systemctl. What's on is a file in $FAKE/active and $FAKE/enabled, and every order is written down.
set -eu
mkdir -p "$FAKE"/{active,enabled}
words=()
for w in "$@"; do [[ $w == --* ]] || words+=("$w"); done
case ${words[0]} in
  is-active) [ -e "$FAKE/active/${words[1]}" ] || { echo inactive; exit 3; }; echo active ;;
  is-enabled) [ -e "$FAKE/enabled/${words[1]}" ] || { echo disabled; exit 1; }; echo enabled ;;
  enable) echo "$*" >>"$FAKE/log"; touch "$FAKE/enabled/${words[1]}" "$FAKE/active/${words[1]}" ;;
  disable) echo "$*" >>"$FAKE/log"; rm -f "$FAKE/enabled/${words[1]}" "$FAKE/active/${words[1]}" ;;
  *) echo "$*" >>"$FAKE/log" ;;
esac
```

Then one function can test every kind of thing for what matters most:

```bash
# twice: a plan that sees work, an apply that does it, and then nothing more to do
twice() {
  answers 1 stoke plan
  answers 0 stoke apply
  answers 0 stoke apply; has "0 changed" "$out"
  answers 0 stoke plan; has "0 would change" "$out"
}
```

```text
$ time bash tests/run.sh
17 passed, 0 failed

real    0m1.752s
user    0m1.392s
sys     0m0.418s
```

Actors have a weakness. They behave the way you **think** `systemctl` behaves. So you also need the real run from the top of this lesson. The tests catch your mistakes quickly, and the real machine catches your wrong ideas.

## What it can't do yet

Look closely at the first apply. `/etc/sysctl.d/60-local.conf` was written, but did the kernel hear about it?

```text
$ cat /etc/sysctl.d/60-local.conf; sysctl net.ipv4.conf.all.log_martians
net.ipv4.conf.all.log_martians = 1
net.ipv4.conf.all.log_martians = 0
$ sed -i 's/listen 80 default_server/listen 8080 default_server/' site/roles/web.sh
$ sudo ./stokehold apply; curl -s localhost:8080 || echo "nobody listens on 8080"
file /etc/nginx/sites-available/web
    -    listen 80 default_server;
    +    listen 8080 default_server;
sparkbox: 1 changed, 11 fine
nobody listens on 8080
```

The first file says 1, and the kernel says 0. The second file says 8080, and the running nginx has read its settings long ago, and nobody has told it. A second `apply` would say that all is fine. That's the first thing we'll fix in the next lesson, and it's harder than it looks.

## Practice

**1.** Write a kind `line PATH text=...` that makes sure that a file contains a line, and leaves the rest alone. When is it better than `file`, and when is it worse?

:::solution One way to do it
```bash
knows line "text"
line_diff() {
  [ -f "$ROOT$1" ] || { echo "there's no file $1" >&2; return 1; }
  grep -qxF -- "${O[text]?needs text=}" "$ROOT$1" || echo "+ ${O[text]}"
}
line_make() {
  local new; new=$(mktemp "$(dirname "$ROOT$1")/.stokehold.XXXXXX")
  cp --preserve=mode,ownership "$ROOT$1" "$new"
  [ -z "$(tail -c 1 "$new")" ] || echo >>"$new"      # the last line has no end
  printf '%s\n' "${O[text]}" >>"$new"
  sync "$new"; mv -T "$new" "$ROOT$1"
}
```

Add `line` to the list of kinds, too. It helps when several parties write to the same file. But it only knows about its own line. If you change the text later, the old line stays, and nobody remembers it. Whenever a program can read a folder such as `/etc/sudoers.d`, a whole file of your own is better.
:::

**2.** You delete the line `file /etc/sysctl.d/60-local.conf ...` from the description. What happens to the file on the servers?

:::answer
Nothing. The program knows only what's in the description, and "not mentioned" doesn't mean "should be gone". Otherwise it would have to delete everything it has never heard of. Write `gone /etc/sysctl.d/60-local.conf`, wait until all machines have done it, and then remove the line. Some tools keep a list of everything they've ever made, and clean up by themselves. Then the list has to be right, too.
:::

**3.** `package nginx-light` makes sure that it's installed, but not which version. Is that a mistake?

:::answer
It's a decision. Without a version, security updates come from the system's own service, and two servers may differ for a day. With a version, all are the same, but somebody has to raise the number every time there's a security update, and forgetting it is dangerous. Large installations do a third thing. They have a package mirror of their own, and it changes only when they say so.
:::

## The files

Make the program executable with `chmod +x stokehold`.

:::solution stokehold
```bash
#!/bin/bash
# stokehold: keep this machine the way it's described
set -euo pipefail
export LC_ALL=C PATH=${STOKE_PATH:-/usr/sbin:/usr/bin:/sbin:/bin}
HERE=$(dirname "$(readlink -f "$0")")
SITE=${STOKE_SITE:-$HERE/site}
# shellcheck source=lib/want.sh
. "$HERE/lib/want.sh"
# shellcheck source=lib/things.sh
. "$HERE/lib/things.sh"

usage() {
  cat <<'END'
usage: stokehold COMMAND

  plan     what differs from the description, and what would be done about it?
  apply    make this machine the way it's described
  roles    the parts of the description that this machine has

plan answers 0 when there's nothing to do, 1 when there is, and 2 when it couldn't find out.
apply answers 0 when everything is as described now, and 2 when it isn't.
END
}

fail() { echo "stokehold: $*" >&2; exit 2; }

# roles_of HOST: the line in the list of hosts, without the name
roles_of() {
  local name roles
  while read -r name roles; do
    [ "$name" != "$1" ] || { echo "$roles"; return; }
  done < <(sed 's/#.*//' "$SITE/hosts")
  fail "there's no $1 in $SITE/hosts"
}

# describe: read the description of this machine from top to bottom. Each thing is dealt with when it's read.
describe() {
  local role
  for role in $ROLES; do
    [ -f "$SITE/roles/$role.sh" ] || fail "there's no role $role"
    # shellcheck disable=SC1090
    . "$SITE/roles/$role.sh"
  done
}

[ $# = 1 ] || { usage >&2; exit 2; }
HOST=${STOKE_HOST:-$(uname -n)}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
case $1 in
  plan | apply)
    [ "$(id -u)" = 0 ] || [ -n "$ROOT" ] || fail "only root can do that"
    ROLES=$(roles_of "$HOST")
    MODE=$1
    describe
    summary
    [ "$MODE" = apply ] || [ "$changed" = 0 ] || exit 1 ;;
  roles) roles_of "$HOST" ;;
  help | -h | --help) usage ;;
  *) usage >&2; exit 2 ;;
esac
```
:::

:::solution lib/things.sh
```bash
# shellcheck shell=bash disable=SC2154  # `work` comes from want.sh
# The kinds of things that a description can talk about

ROOT=${STOKE_ROOT:-}                    # for tests: a folder that plays the whole disk
NOBODY=${STOKE_OWNER:-root:root}        # who owns a file when the description doesn't say

for kind in dir file link gone user package service step; do
  eval "$kind() { want $kind \"\$@\"; }"
done

# what_is PATH: a word for what's there
what_is() { if [ -L "$1" ]; then echo link; else stat -c %F "$1" 2>/dev/null || echo nothing; fi; }

# rights_diff PATH DEFAULTMODE: owner and mode
rights_diff() {
  local now goal
  now=$(stat -c '%U:%G %a' "$1")
  goal="$(opt owner "$NOBODY") $(opt mode "$2")"
  [ "$now" = "$goal" ] || echo "$now -> $goal"
}

# ---------------------------------------------------------------- dir PATH [owner=USER:GROUP] [mode=755]
knows dir "owner mode"
dir_diff() {
  case $(what_is "$ROOT$1") in
    nothing) echo "new folder" ;;
    directory) rights_diff "$ROOT$1" 755 ;;
    *) echo "there's a $(what_is "$ROOT$1") in the way" >&2; return 1 ;;
  esac
}
dir_make() {
  [ -d "$ROOT$1" ] || mkdir -m 700 "$ROOT$1"
  chown "$(opt owner "$NOBODY")" "$ROOT$1"
  chmod "$(opt mode 755)" "$ROOT$1"
}

# ---------------------- file PATH from=FILE|text=TEXT|from=- [owner=USER:GROUP] [mode=644] [secret=yes]
knows file "from text owner mode secret"
file_text() {
  case ${O[from]-none} in
    -) cat "$work/text" ;;
    none) printf '%s\n' "${O[text]?needs from= or text=}" ;;
    *) cat "$SITE/files/${O[from]}" ;;
  esac
}
file_diff() {
  local kind
  file_text >"$work/goal"
  kind=$(what_is "$ROOT$1")
  case $kind in
    nothing) echo "new file, $(wc -l <"$work/goal") lines" ;;
    "regular file" | "regular empty file")
      if cmp -s "$ROOT$1" "$work/goal"; then :
      elif [ "$(opt secret)" = yes ]; then echo "different, and secret"
      else diff -U 0 "$ROOT$1" "$work/goal" | sed -n '3,$ { /^[-+]/p }' || true; fi
      rights_diff "$ROOT$1" 644 ;;
    *) echo "there's a $kind in the way" >&2; return 1 ;;
  esac
}
file_make() {
  local new
  new=$(mktemp "$(dirname "$ROOT$1")/.stokehold.XXXXXX")     # only for us, until it's complete
  file_text >"$new"
  chown "$(opt owner "$NOBODY")" "$new"
  chmod "$(opt mode 644)" "$new"
  sync "$new"
  mv -T "$new" "$ROOT$1"
}

# ------------------------------------------------------------------------------------ link PATH to=GOAL
knows link "to"
link_diff() {
  local kind now
  : "${O[to]?needs to=}"
  kind=$(what_is "$ROOT$1")
  case $kind in
    nothing) echo "new link to ${O[to]}" ;;
    link) now=$(readlink "$ROOT$1"); [ "$now" = "${O[to]}" ] || echo "$now -> ${O[to]}" ;;
    *) echo "there's a $kind in the way" >&2; return 1 ;;
  esac
}
link_make() {
  local new
  new=$(dirname "$ROOT$1")/.stokehold.$$
  ln -sfn "${O[to]}" "$new"
  mv -T "$new" "$ROOT$1"
}

# ------------------------------------------------------------- gone PATH: a file, a link or an empty folder
knows gone ""
gone_diff() { [ "$(what_is "$ROOT$1")" = nothing ] || echo "remove the $(what_is "$ROOT$1")"; }
gone_make() { if [ "$(what_is "$ROOT$1")" = directory ]; then rmdir "$ROOT$1"; else rm "$ROOT$1"; fi; }

# ------------------------------------------------------ user NAME [shell=PATH] [home=PATH] [groups=A,B]
knows user "shell home groups"
user_diff() {
  local line group mine groups
  if ! line=$(getent passwd "$1"); then echo "new user"; return; fi
  [ "$(opt shell "${line##*:}")" = "${line##*:}" ] || echo "shell ${line##*:} -> ${O[shell]}"
  mine=" $(id -Gn "$1") "
  groups=$(opt groups)
  for group in ${groups//,/ }; do
    [[ $mine == *" $group "* ]] || echo "also in group $group"
  done
}
user_make() {
  if ! getent passwd "$1" >/dev/null; then
    useradd --create-home --shell "$(opt shell /bin/bash)" ${O[home]:+--home-dir "${O[home]}"} "$1"
  fi
  [ -z "${O[shell]-}" ] || usermod --shell "${O[shell]}" "$1"
  [ -z "${O[groups]-}" ] || usermod --append --groups "${O[groups]}" "$1"
}

# ------------------------------------------------------------------------- package NAME [state=on|off]
knows package "state"
package_diff() {
  local now
  now=$(dpkg-query -W -f '${db:Status-Status}' "$1" 2>/dev/null) || now=none
  case $(opt state on)/$now in
    on/installed | off/none | off/not-installed | off/config-files) ;;
    on/*) echo "install it" ;;
    off/*) echo "remove it" ;;
    *) echo "state= is on or off" >&2; return 1 ;;
  esac
}
package_make() {
  local apt=(apt-get -qq -o DPkg::Lock::Timeout=120 -o Dpkg::Options::=--force-confold)
  export DEBIAN_FRONTEND=noninteractive
  if [ "$(opt state on)" = off ]; then "${apt[@]}" remove "$1"; return; fi
  apt-cache show "$1" >/dev/null 2>&1 || "${apt[@]}" update
  "${apt[@]}" install --no-install-recommends "$1"
}

# --------------------------------------- service UNIT [state=on|off]: runs now, and after the next start
knows service "state"
service_diff() {
  local now later
  now=$(systemctl is-active "$1" 2>/dev/null) || true
  later=$(systemctl is-enabled "$1" 2>/dev/null) || true
  case $(opt state on) in
    on)
      [ "$now" = active ] || echo "$now -> active"
      [[ $later =~ ^(enabled|static|generated|indirect|alias)$ ]] || echo "$later -> enabled" ;;
    off)
      [ "$now" = inactive ] || [ "$now" = failed ] || echo "$now -> inactive"
      [[ $later != enabled ]] || echo "$later -> disabled" ;;
    *) echo "state= is on or off" >&2; return 1 ;;
  esac
}
service_make() {
  if [ "$(opt state on)" = on ]; then systemctl enable --quiet --now "$1"
  else systemctl disable --quiet --now "$1"; fi
}

# --------------------------------- step NAME unless=TEST do=COMMAND: for what the other kinds can't do
knows step "unless do"
step_diff() { bash -c "${O[unless]?needs unless=}" >&2 || echo "do: ${O[do]?needs do=}"; }
step_make() { bash -euo pipefail -c "${O[do]}"; }
```
:::

:::solution lib/want.sh
```bash
# shellcheck shell=bash
# The heart: look, and change only what's different.
#
# Every KIND of thing consists of two functions (see things.sh):
#
#   KIND_diff NAME   print what's different from the description. Nothing means: all is well.
#   KIND_make NAME   make it so
#
# The words after the name, such as mode=600, are in O while they run.

declare -A O=()
declare -A MAY=()
changed=0 fine=0
work=''                  # a folder for small files, made by stokehold

knows() { MAY[$1]=$2; }  # knows KIND "OPTION...": these options are allowed

opt() { echo "${O[$1]-${2-}}"; }

# try COMMAND...: run it so that `set -e` works inside. Afterwards, $status and $answer say how it went.
try() {
  set +e
  answer=$(set -e; "$@" 2>"$work/err" </dev/null)
  status=$?
  set -e
}

# want KIND NAME [OPTION=VALUE...]
want() {
  local kind=$1 name=${2:-} arg
  shift 2 || fail "$kind needs a name"
  O=()
  for arg in "$@"; do
    [[ $arg == *=* && " ${MAY[$kind]} " == *" ${arg%%=*} "* ]] || fail "$kind $name: what's '$arg'?"
    O[${arg%%=*}]=${arg#*=}
  done
  [ "${O[from]-}" != - ] || cat >"$work/text"     # the text is right below, in the description

  try "${kind}_diff" "$name"
  [ "$status" = 0 ] || give_up "$kind $name" "can't be looked at"
  if [ -z "$answer" ]; then fine=$((fine + 1)); return; fi

  changed=$((changed + 1))
  printf '%s %s\n' "$kind" "$name"
  echo "    ${answer//$'\n'/$'\n    '}"
  [ "$MODE" = apply ] || return 0

  try "${kind}_make" "$name"
  [ "$status" = 0 ] || give_up "$kind $name" "couldn't be changed"
  try "${kind}_diff" "$name"
  [ -z "$answer" ] || give_up "$kind $name" "still isn't as described" "$answer"
}

# give_up THING PROBLEM [MORE]: what comes next may rely on this thing, so stop here
give_up() {
  { echo "stokehold: $1 $2"; [ -z "${3:-}" ] || echo "$3"; tail -n 5 "$work/err"; } | sed '2,$s/^/    /' >&2
  exit 2
}

summary() {
  local verb=changed
  [ "$MODE" = apply ] || verb="would change"
  echo "$HOST: $changed $verb, $fine fine"
}
```
:::

:::solution site/files/ada.pub
```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIC0fl6FpNuCsSDhnzQcKIo/9f2d1/7GSxFnezHPb7Q4A ada@laptop
```
:::

:::solution site/hosts
```text
# name     what it is
sparkbox   base web
web1       base web
db1        base
```
:::

:::solution site/roles/base.sh
```bash
# shellcheck shell=bash
# What every machine has
user ada groups=adm
dir /home/ada/.ssh owner=ada:ada mode=700
file /home/ada/.ssh/authorized_keys from=ada.pub owner=ada:ada mode=600

file /etc/sysctl.d/60-local.conf from=- <<'END'
net.ipv4.conf.all.log_martians = 1
END

file /etc/motd text="This is $HOST ($ROLES). Changes by hand will be undone: see stokehold."
```
:::

:::solution site/roles/web.sh
```bash
# shellcheck shell=bash
# A web server with one page
package nginx-light

dir /srv/web
file /srv/web/index.html text="<h1>Hello from $HOST</h1>"

file /etc/nginx/sites-available/web from=- <<'END'
server {
    listen 80 default_server;
    root /srv/web;
    server_tokens off;
}
END
link /etc/nginx/sites-enabled/web to=../sites-available/web
gone /etc/nginx/sites-enabled/default

service nginx
```
:::

:::solution tests/fake/apt-cache
```bash
#!/bin/bash
exit 0
```
:::

:::solution tests/fake/apt-get
```bash
#!/bin/bash
# plays apt-get: install and remove
set -eu
mkdir -p "$FAKE/packages"; echo "apt-get ${*: -2}" >>"$FAKE/log"
[ "${!#}" != no-such-package ] || { echo "E: Unable to locate package no-such-package" >&2; exit 100; }
case " $* " in
  *" install "*) touch "$FAKE/packages/${!#}" ;;
  *" remove "*) rm -f "$FAKE/packages/${!#}" ;;
esac
```
:::

:::solution tests/fake/dpkg-query
```bash
#!/bin/bash
# plays dpkg-query: an installed package is a file in $FAKE/packages
[ -e "$FAKE/packages/${!#}" ] && printf installed
```
:::

:::solution tests/fake/systemctl
```bash
#!/bin/bash
# plays systemctl. What's on is a file in $FAKE/active and $FAKE/enabled, and every order is written down.
set -eu
mkdir -p "$FAKE"/{active,enabled}
words=()
for w in "$@"; do [[ $w == --* ]] || words+=("$w"); done
case ${words[0]} in
  is-active) [ -e "$FAKE/active/${words[1]}" ] || { echo inactive; exit 3; }; echo active ;;
  is-enabled) [ -e "$FAKE/enabled/${words[1]}" ] || { echo disabled; exit 1; }; echo enabled ;;
  enable) echo "$*" >>"$FAKE/log"; touch "$FAKE/enabled/${words[1]}" "$FAKE/active/${words[1]}" ;;
  disable) echo "$*" >>"$FAKE/log"; rm -f "$FAKE/enabled/${words[1]}" "$FAKE/active/${words[1]}" ;;
  *) echo "$*" >>"$FAKE/log" ;;
esac
```
:::

:::solution tests/run.sh
```bash
#!/bin/bash
# tests/run.sh [WORD]: run every function called test_* in tests/test_*.sh, or only those with WORD
# in their name. Each test gets a process, an empty folder, and a small disk and system of its own.
set -euo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)

same() { [ "$1" = "$2" ] || { diff <(echo "$1") <(echo "$2") | sed 's/^/    /'; return 1; }; }
has() { [[ $2 == *"$1"* ]] || { printf '    "%s" is missing in:\n%s\n' "$1" "$2"; return 1; }; }
hasnt() { [[ $2 != *"$1"* ]] || { printf '    "%s" is in:\n%s\n' "$1" "$2"; return 1; }; }

if [ "${1:-}" = --one ]; then
  export STOKE_ROOT=$PWD/disk STOKE_SITE=$PWD/site FAKE=$PWD/system STOKE_HOST=web1
  export STOKE_PATH=$HERE/fake:$PATH STOKE_OWNER
  STOKE_OWNER=$(id -un):$(id -gn)
  mkdir -p disk/etc system site/{roles,files}
  echo "web1 all" >site/hosts
  # shellcheck disable=SC2317,SC2329  # the tests call these
  stoke() { bash "$HERE/../stokehold" "$@"; }
  # shellcheck disable=SC2317,SC2329
  role() { cat >site/roles/all.sh; }
  # answers STATUS COMMAND...: it has to end with this status. What it says is in $out.
  # shellcheck disable=SC2317,SC2329
  answers() { local s=0 want=$1; shift; out=$("$@" 2>&1) || s=$?; [ "$s" = "$want" ] || { echo "    status $s, not $want: $out"; return 1; }; }
  # shellcheck disable=SC1090
  . "$2"
  "$3"
  exit
fi

chmod +x "$HERE"/fake/*                # the actors have to be programs
good=0 bad=0
for file in "$HERE"/test_*.sh; do
  while read -r name; do
    [[ $name == *"${1:-}"* ]] || continue
    folder=$(mktemp -d)
    if (cd "$folder" && bash "$HERE/run.sh" --one "$file" "$name" </dev/null) >"$folder.log" 2>&1; then
      good=$((good + 1))
    else
      bad=$((bad + 1)); echo "FAILED  $name"; cat "$folder.log"
    fi
    rm -rf "$folder" "$folder.log"
  done < <(sed -n 's/^\(test_[a-z0-9_]*\)().*/\1/p' "$file")
done
echo "$good passed, $bad failed"
[ "$bad" = 0 ]
```
:::

:::solution tests/test_things.sh
```bash
# shellcheck shell=bash disable=SC2154  # `answers` sets $out
# Each kind of thing: does it see the difference, does it remove it, and does it then leave it alone?

# twice: a plan that sees work, an apply that does it, and then nothing more to do
twice() {
  answers 1 stoke plan
  answers 0 stoke apply
  answers 0 stoke apply; has "0 changed" "$out"
  answers 0 stoke plan; has "0 would change" "$out"
}

test_a_folder() {
  role <<<'dir /etc/app mode=750'
  twice
  same 750 "$(stat -c %a disk/etc/app)"
  chmod 777 disk/etc/app
  answers 0 stoke apply; has "777 -> " "$out"
  same 750 "$(stat -c %a disk/etc/app)"
}

test_a_file_from_the_site() {
  echo hello >site/files/greeting
  role <<<'file /etc/greeting from=greeting mode=600'
  twice
  same "hello 600" "$(cat disk/etc/greeting) $(stat -c %a disk/etc/greeting)"
}

test_a_file_shows_what_differs() {
  printf 'a\nb\nc\n' >disk/etc/x
  role <<'R'
file /etc/x from=- <<'END'
a
B
c
END
R
  answers 1 stoke plan
  has "    -b
    +B" "$out"
  hasnt "-a" "$out"
  twice
}

test_a_secret_is_never_printed() {
  echo old-password >disk/etc/token
  role <<<'file /etc/token text=new-password mode=600 secret=yes'
  answers 1 stoke plan
  hasnt password "$out"; has "secret" "$out"
}

test_a_file_is_replaced_in_one_step() {
  echo old >disk/etc/x; exec 5<disk/etc/x
  role <<<'file /etc/x text=new'
  answers 0 stoke apply
  same old "$(cat <&5)"                 # whoever is reading keeps the old file, complete
  same "x" "$(ls -A disk/etc)"          # and nothing's left over
}

test_a_file_without_a_text_is_a_mistake() {
  echo precious >disk/etc/x
  role <<<'file /etc/x mode=600'
  answers 2 stoke apply
  has "needs from= or text=" "$out"
  same precious "$(cat disk/etc/x)"
}

test_a_link() {
  mkdir disk/etc/{one,two}
  role <<<'link /etc/current to=one'; twice
  role <<<'link /etc/current to=two'; twice
  same two "$(readlink disk/etc/current)"
  same "" "$(find disk/etc/one disk/etc/two -mindepth 1)"
}

test_something_else_in_the_way() {
  mkdir disk/etc/x; touch disk/etc/x/precious
  role <<<'file /etc/x text=a'
  answers 2 stoke apply; has "there's a directory in the way" "$out"
  role <<<'gone /etc/x'
  answers 2 stoke apply; has "not empty" "$out"
  [ -e disk/etc/x/precious ]
}

test_gone() {
  touch disk/etc/x; ln -s nowhere disk/etc/y
  role <<<'gone /etc/x
gone /etc/y'
  twice
  same "" "$(ls -A disk/etc)"
}

test_a_package_and_a_service() {
  role <<<'package nginx
service nginx'
  twice
  same "apt-get --no-install-recommends nginx
enable --quiet --now nginx" "$(cat system/log)"
  role <<<'service nginx state=off
package nginx state=off'
  twice
}

test_a_user_who_is_there() {
  role <<<"user $(id -un)"
  answers 0 stoke plan
  role <<<"user $(id -un) groups=$(id -gn),no-such-group"
  answers 1 stoke plan; has "also in group no-such-group" "$out"; hasnt "$(id -gn)," "$out"
}

test_a_step() {
  role <<R
step greeting unless='test -e $PWD/done' do='echo hi >$PWD/done'
R
  twice
}
```
:::

:::solution tests/test_want.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# The heart: order, mistakes, and what's printed

test_from_top_to_bottom_and_it_stops_at_the_first_failure() {
  role <<'R'
file /etc/one text=1
package no-such-package
file /etc/three text=3
R
  answers 2 stoke apply
  has "package no-such-package couldn't be changed" "$out"
  has "Unable to locate" "$out"
  same "one" "$(ls disk/etc)"
}

test_a_plan_changes_nothing() {
  role <<'R'
dir /etc/a
file /etc/a/b text=1
link /etc/c to=a
service nginx
R
  answers 1 stoke plan
  has "4 would change, 0 fine" "$out"
  same "" "$(ls -A disk/etc)"
  [ ! -e system/log ]
}

test_a_change_that_changes_nothing_is_a_mistake() {
  role <<<"step typo unless='grep -q swappiness=10 disk/etc/s' do='echo swappiness = 10 >>disk/etc/s'"
  answers 2 stoke apply
  has "step typo still isn't as described" "$out"
}

test_words_it_does_not_know() {
  role <<<'file /etc/x text=1 mod=600'
  answers 2 stoke plan; has "what's 'mod=600'?" "$out"
  role <<<'service nginx state=maybe'
  answers 2 stoke plan; has "state= is on or off" "$out"
}

test_only_the_roles_of_this_machine() {
  printf 'web1 base web # comment\ndb1  base\n' >site/hosts
  echo 'file /etc/base text="$HOST"' >site/roles/base.sh
  echo 'file /etc/web text=1' >site/roles/web.sh
  answers 0 stoke apply; same "disk/etc/base disk/etc/web" "$(echo disk/etc/*)"
  rm disk/etc/*
  STOKE_HOST=db1 answers 0 stoke apply; same "disk/etc/base" "$(echo disk/etc/*)"
  same db1 "$(cat disk/etc/base)"
  STOKE_HOST=nobody answers 2 stoke apply; has "there's no nobody" "$out"
}
```
:::

:::solution .github/workflows/check.yml
```yaml
name: check
on: [push, pull_request]
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: shellcheck -x stokehold lib/*.sh site/roles/*.sh tests/*.sh tests/fake/*
      - run: bash tests/run.sh
```
:::

## Self-check

- [ ] I can say what idempotent means, and show three commands that aren't
- [ ] I know why the program looks again after each change
- [ ] I know why a forgotten option must be an error
- [ ] I can explain what a test with actors proves, and what it doesn't
- [ ] All 17 tests pass

> [!CHECK]
> `sudo ./stokehold apply` twice in a row: the second one says `0 changed`. Change a file by hand, and `plan` shows exactly what you did.

Next: [F2.2: The right order, and a way back](/tracks/linux-full-scale/f2-2-a-way-back)
