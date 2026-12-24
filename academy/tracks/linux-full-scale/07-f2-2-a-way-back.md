---
title: "F2.2: The right order, and a way back"
group: "Level 2: Running (stokehold)"
summary: Tell services about new settings without ever forgetting one, check that things work, undo everything when they don't, and survive locking yourself out.
decks: [sysrecon-linux]
labs: [linux-hardening]
tags: [linux, bash, systemd, administration]
---
## What you'll build

You change the firewall of `web1` over SSH, and make a small mistake in the port. For everybody who has done this once, it's a bad memory:

```text
$ cd ~/stokehold
$ sed -i 's/ports="22, 80"/ports="2222, 80"/' site/roles/firewall.sh
$ ~/send web1; ssh web1 sudo STOKE_CAREFUL=20 stokehold/stokehold apply
file /etc/nftables.conf
    -    tcp dport { 22, 80 } accept
    +    tcp dport { 2222, 80 } accept
run 2 goes back in 20 seconds, unless you log in again and say: stokehold confirm
web1: 1 changed, 13 fine
$ ssh -o ConnectTimeout=3 web1 uptime
ssh: connect to host web1 port 22: Connection timed out
$ sleep 20; ssh web1 sudo stokehold/stokehold log | tail -2 | cut -c 1-90
   1  2026-12-24T20:33:05Z  kept     user ada /home/ada/.ssh /home/ada/.ssh/authorized_key
   2  2026-12-24T20:33:09Z  undone   /etc/nftables.conf
$ ssh web1 sudo journalctl -u stokehold-undo-2 -o cat --no-pager | grep run
Started stokehold-undo-2.service - [systemd-run] /home/ubuntu/stokehold/stokehold late.
nobody has confirmed run 2
run 2 is undone
```

The door was shut. Twenty seconds later, the server has opened it again by itself.

## What you'll learn

- telling a service that its settings have changed, even if you crash in between
- writing down the way back **before** taking a step
- checking whether something works, and not only whether it's there
- a **dead man's switch**: silence means no
- why an old login proves nothing

You need two machines from here on. `~/send web1` in the examples copies the folder: `tar -c . | ssh web1 'tar -x -C stokehold'`.

## Break it: the reload that never happened

A changed file is worth nothing until the service has read it. The obvious way:

```bash
mkdir -p ~/try; cd ~/try; echo 'old settings' | sudo tee /etc/app.conf > /dev/null
cat > naive.sh <<'END'
#!/bin/bash
if ! cmp -s app.conf /etc/app.conf; then
  cp app.conf /etc/app.conf
  [ -z "${CRASH:-}" ] || kill -9 $$                # the power goes out here
  echo "telling the service"                       # systemctl reload app
else
  echo "nothing to do"
fi
END
echo 'new settings' > app.conf
```

```text
$ sudo CRASH=1 bash naive.sh
Killed                     sudo CRASH=1 bash naive.sh
$ sudo bash naive.sh
nothing to do
```

The second run compares the files. They're the same, so there's nothing to do. The service still works with its old settings, and **no later run will ever notice**. It will show weeks from now, at the next restart, when nobody remembers what was changed.

This isn't a rare mistake. Tools that thousands of companies use have it, too. There, a changed file triggers a "handler", which runs at the end. If something else fails before the end, the handler is lost.

What's missing is a memory of what was going on. We could write down "nginx still has to be told". But there's something better, which solves this and three more problems: write down **how to go back**.

## Step 1: the way back

Every run that changes something gets a folder:

```bash
# The way back. Every run that changes something gets a folder, such as /var/lib/stokehold/runs/7:
#
#   undo     how to go back, one step on each line, written before the change is made
#   saved/   the files as they were
#   state    running (or dead), waiting (somebody has to confirm it), kept, or undone
#   until    when a waiting run goes back by itself, in seconds since 1970
```

```bash
# note WHAT HOW NAME: one step of the way back. It's on the disk before anything is changed.
note() { printf '%s\t%s\t%s\n' "$@" >>"$run/undo"; sync "$run/undo"; }

# save_path PATH: remember what's there now
save_path() {
  local copy kind
  copy=$run/saved/$(($(wc -l <"$run/undo") + 1))
  kind=$(what_is "$ROOT$1")
  case $kind in
    nothing) note nothing - "$1"; return ;;
    directory) mkdir "$copy"; chown --reference="$ROOT$1" "$copy"; chmod --reference="$ROOT$1" "$copy" ;;
    *) cp -a --no-dereference "$ROOT$1" "$copy" ;;
  esac
  sync -f "$run"                        # first the copy, then the line that speaks of it
  note path "${copy##*/}" "$1"
}
```

```bash
# save_path PATH: remember what's there now
save_path() {
  local copy kind
  copy=$run/saved/$(($(wc -l <"$run/undo") + 1))
  kind=$(what_is "$ROOT$1")
  case $kind in
    nothing) note nothing - "$1"; return ;;
    directory) mkdir "$copy"; chown --reference="$ROOT$1" "$copy"; chmod --reference="$ROOT$1" "$copy" ;;
    *) cp -a --no-dereference "$ROOT$1" "$copy" ;;
  esac
  sync -f "$run"                        # first the copy, then the line that speaks of it
  note path "${copy##*/}" "$1"
}
```

It's the rule from sootprint again: first the thing, then the line that speaks of it. And now there's a third step after those two: **only then** the change. Whenever the machine stops, the file `undo` contains at least everything that has been changed.

```text
$ ssh web1 sudo cat /var/lib/stokehold/runs/2/undo
reload  -       nftables
path    2       /etc/nftables.conf
$ ssh web1 sudo ls /var/lib/stokehold/runs/2/saved
2
```

The next run looks at what the last one left behind. If its state is still `running`, it died, and is taken back first:

```bash
# recover: what did the last run leave behind?
recover() {
  local last; last=$(last_run)
  [ -n "$last" ] || return 0
  case $(state_of "$last") in
    running) echo "run $last never came to its end"; undo_run "$last" ;;
    waiting)
      if [ "$(date +%s)" -ge "$(cat "$STATE/runs/$last/until")" ]; then
        echo "nobody has confirmed run $last"; undo_run "$last"
      elif [ "$1" = strict ]; then
        fail "run $last is waiting: log in again, and then: stokehold confirm"
      fi ;;
  esac
}
```

So the lost reload can't happen any more. After a crash, the old file comes back, the service is told about it, and then the run starts again from the beginning.

Going back has a weak spot, too. What if the power goes out during **that**? Every step puts something in a state, and doesn't change it by some amount. Putting the same file back twice is the same as doing it once. So `undo_run` can simply start again, for as long as it takes.

## Step 2: tell each service once

In the description, a thing says who has to know about it:

```bash
# shellcheck shell=bash
# A web server with one page
package nginx-light

dir /srv/web
file /srv/web/index.html text="<h1>Hello from $HOST</h1>"

file /etc/nginx/sites-available/web tells=nginx from=- <<'END'
server {
    listen 80 default_server;
    root /srv/web;
    server_tokens off;
}
END
link /etc/nginx/sites-enabled/web to=../sites-available/web tells=nginx
gone /etc/nginx/sites-enabled/default tells=nginx

service nginx
healthy "the web page" 'curl -fsS http://127.0.0.1 | grep -q Hello'
```

If four files of nginx change, it's told once:

```bash
# tell_all: units that run already read their settings again, once each
tell_all() {
  local unit
  while read -r unit; do
    [ "$(systemctl is-active "$unit")" = active ] || continue
    try systemctl reload-or-restart "$unit"
    [ "$status" = 0 ] || give_up "$unit" "doesn't take its new settings"
  done < <(printf '%s\n' "${TOLD[@]}" | awk 'NF && !seen[$0]++')
  TOLD=()
}
```

`reload-or-restart` lets nginx read its settings without dropping a connection. If the new settings are wrong, nginx refuses them, and `give_up` is called.

## Step 3: does it work?

The last line of the role is new. A file with the right contents and a service that's `active` don't mean that anybody can see the page.

```bash
# healthy WHAT COMMAND [SECONDS]: does it work, and not only look right? It gets some time to start.
# After a change, one good answer isn't enough: it can come from the old process, on its way out.
healthy() {
  local end=$((SECONDS + ${3:-10})) good=0 enough=1
  [ "$MODE" = apply ] || return 0
  tell_all
  [ -z "$run" ] || enough=3
  while :; do
    try timeout 10 bash -c "$2"
    if [ "$status" = 0 ]; then good=$((good + 1)); else good=0; fi
    [ "$good" -lt "$enough" ] || return 0
    [ "$good" != 0 ] || [ "$SECONDS" -lt "$end" ] || give_up "$1" "doesn't work"
    sleep "${STOKE_PAUSE:-0.5}"
  done
}
```

The check runs on **every** `apply`, even if nothing was changed. And it has patience, as many programs need a moment after the start.

Why three good answers in a row? My first version was happy with one, and it accepted a broken web server. `systemctl reload` returns at once, while nginx starts new workers with the new settings and lets the old ones finish. The check was so fast that **an old worker answered it**. All was well, for another tenth of a second.

When it fails, `stokehold` ends, and it doesn't matter where. This runs at every end that isn't a `kill -9`:

```bash
# finish: however we end, a run that isn't complete is taken back
finish() {
  if [ -n "$run" ] && [ "$(state_of "${run##*/}")" = running ]; then undo_run "${run##*/}" >&2 || true; disarm "${run##*/}"; fi
  rm -rf "$work"
}
```

Try it with a mistake that no syntax check can find. The folder has a typing error:

```text
$ sed -i 's#root /srv/web;#root /srv/wbe;#' site/roles/web.sh; ~/send web1
$ ssh web1 sudo stokehold/stokehold apply
file /etc/nginx/sites-available/web
    -    root /srv/web;
    +    root /srv/wbe;
stokehold: the web page doesn't work
    curl: (22) The requested URL returned error: 404
run 3 is undone
$ curl -s web1
<h1>Hello from web1</h1>
```

nginx took these settings without a complaint. The check noticed, and everything was put back. The people who use the page haven't seen more than a second of it.

Even better is a mistake that never arrives. For some files, there's a program that can check them **before** they're in place, and `check=` runs it on the new file while it still has its temporary name:

```text
$ grep -n check= site/roles/firewall.sh
5:file /etc/nftables.conf careful=yes tells=nftables check='nft -c -f %' from=- <<END
$ sed -i 's/iif lo accept/iff lo accept/' site/roles/firewall.sh; ~/send web1
$ ssh web1 sudo stokehold/stokehold apply 2>&1 | head -12
file /etc/nftables.conf
    -    iif lo accept
    +    iff lo accept
stokehold: file /etc/nftables.conf couldn't be changed
    /etc/.stokehold.y6ZLMh:5:5-7: Error: No symbol type information
        iff lo accept
        ^^^
run 4 is undone
$ sed -i 's/iff lo accept/iif lo accept/' site/roles/firewall.sh; ~/send web1
```

Use it for `sshd -t -f %`, `visudo -cf %` and `nft -c -f %`. A mistake in these three files means that you can't get in to repair it.

## Step 4: the dead man's switch

The wrong port from the beginning passes every check. `2222` is a fine number for a port, and the web page works, too. The machine **can't know** that you're locked out. Only you can. So things that could lock you out have `careful=yes`, and then the run needs an answer from outside:

```bash
# arm SECONDS: from now on, this run goes back by itself, even if we're dead by then
arm() {
  local number=${run##*/}
  disarm "$number"
  echo $(($(date +%s) + $1)) >"$run/until"
  systemd-run --quiet --collect --unit="stokehold-undo-$number" --on-active="$1" --timer-property=AccuracySec=1s \
    "$HERE/stokehold" late
  armed=yes
}
```

`systemd-run --on-active=120` starts a command in two minutes, and doesn't need us for it. The timer belongs to systemd. If `stokehold` is killed, or the SSH connection breaks, it still goes off. For that reason it's set **before** the first careful change, and set again at the end.

It's called a dead man's switch because train drivers have one. As long as you hold it, the train moves. If you do nothing, for whatever reason, it stops. The rule behind it: **no answer has to mean no.**

And what's an answer? This was my first version of `confirm`: write "kept" and stop the timer. It's worth nothing, and here's why:

```text
$ sed -i 's/ports="22, 80"/ports="22, 80, 443"/' site/roles/firewall.sh; ~/send web1
$ ssh web1 'sudo stokehold/stokehold apply | tail -2; sudo stokehold/stokehold confirm'
run 5 goes back in 120 seconds, unless you log in again and say: stokehold confirm
web1: 1 changed, 13 fine
stokehold: this login is older than the change, and proves nothing: open a new one
```

A firewall lets connections go on that were there before the change. So you type `confirm` in your old window, all looks well, and nobody can ever log in again. Only a login that's **younger than the change** proves anything:

```bash
# login_time: since when has this SSH login been there? On the console, it's now.
login_time() {
  local pid=$$ name age=0
  while [ "$pid" -gt 1 ]; do
    name=$(ps -o comm= -p "$pid")
    if [[ $name == sshd* ]]; then age=$(ps -o etimes= -p "$pid"); break; fi
    pid=$(ps -o ppid= -p "$pid"); pid=${pid// /}
  done
  echo $(($(date +%s) - age))
}
```

It walks from process to parent until it finds the `sshd` that belongs to this login, and asks for its age.

```text
$ sleep 2; ssh web1 sudo stokehold/stokehold confirm
run 5 is kept
```

## Step 5: kill it everywhere

You know this test from F1.3. Here the goal is higher. After a `kill -9` at any point, the next run has to reach the right state, **and** the service must know about it:

```bash
test_kill_minus_nine_in_apply() {
  before_and_after; echo 'healthy "the app" "true" 1' >>site/roles/all.sh
  tar -cf start.tar disk system
  step=0
  while step=$((step + 11)); do
    rm -rf disk system; tar -xf start.tar
    if KILL_AT=$step BASH_ENV=$HERE/kill_at.sh stoke apply >log 2>&1; then break; fi
    answers 0 stoke apply || { echo "killed before $step"; return 1; }
    [ "$(paste -sd ' ' system/active/app)" = "new new new" ] || { echo "killed before $step: the app doesn't know"; return 1; }
  done
  [ "$step" -gt 300 ]
}
```

The actor that plays `systemctl` helps with that. When it's told to reload, it copies the settings into `system/active/app`. So the test can see what the service **knows**, and not only what's on the disk.

```text
$ bash tests/run.sh
30 passed, 0 failed
```

## What can't be taken back

Be honest about it, in the program and in the documentation. `undo` puts back files, links, folders, and whether services run. It doesn't remove users and packages, and says so (`package nginx-light stays as it is now`). A program that was installed may have changed its data already, and an older version might not be able to read it. A `step` could have done anything.

Whoever needs a way back for everything needs snapshots of the whole disk, or two complete systems side by side. That's what level 4 is about.

## Practice

**1.** Why is a run undone when it was killed, and not simply finished?

:::answer
Because nobody knows whether it can be finished. Perhaps the change itself was the reason for the crash, for instance a kernel setting that stops the machine. Going back leads to a state that has worked. After that, the run may try again from a known start.
:::

**2.** After a restart of the machine, the timer from `systemd-run` is gone. What happens to a run that was waiting?

:::answer
For now, nothing, until `stokehold` is started the next time. `recover` compares the clock with the file `until` and takes the run back. So something has to start it after each boot. The timer in the next lesson does that.
:::

**3.** Your role changes a file that's `careful`, and later a health check fails. Which of the two ways back is used?

:::answer
The health check comes first. The run is still `running`, so `finish` takes everything back at once, and stops the timer. Nobody has to confirm anything. The dead man's switch is for what all checks have passed.
:::

**4.** What if the clock of the server jumps ahead by an hour while a run is waiting?

:::answer
The timer isn't affected. `--on-active` counts time that has passed, and not the time of day. But if another `stokehold` starts in those two minutes, it compares `until` with the clock, and takes the run back too early. That's annoying, and safe. It would be worse the other way round. With a clock that's been set **back**, the timer goes off, `recover` thinks that it's too early, and nothing is taken back until the clock has caught up. For a machine without a good clock, use `/proc/uptime` in place of `date`.
:::

## The files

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
# shellcheck source=lib/undo.sh
. "$HERE/lib/undo.sh"

usage() {
  cat <<'END'
usage: stokehold COMMAND

  plan     what differs from the description, and what would be done about it?
  apply    make this machine the way it's described
  confirm  the last run was a careful one, and I can still log in: keep it
  undo     take the last run back
  log      all runs, and what became of them
  roles    the parts of the description that this machine has

plan answers 0 when there's nothing to do, 1 when there is, and 2 when it couldn't find out.
apply answers 0 when everything is as described now, and 2 when it isn't. Then all is as it was before.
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

# finish: however we end, a run that isn't complete is taken back
finish() {
  if [ -n "$run" ] && [ "$(state_of "${run##*/}")" = running ]; then undo_run "${run##*/}" >&2 || true; disarm "${run##*/}"; fi
  rm -rf "$work"
}

[ $# = 1 ] || { usage >&2; exit 2; }
HOST=${STOKE_HOST:-$(uname -n)}
work=$(mktemp -d)
trap finish EXIT
case $1 in
  plan | apply | confirm | undo | late | log)
    [ "$(id -u)" = 0 ] || [ -n "$ROOT" ] || fail "only root can do that"
    open_state ;;
esac
case $1 in
  plan | apply)
    [ "$1" = plan ] || recover strict
    ROLES=$(roles_of "$HOST")
    MODE=$1
    describe
    if [ "$MODE" = apply ]; then tell_all; end_run; fi
    summary
    [ "$MODE" = apply ] || [ "$changed" = 0 ] || exit 1 ;;
  confirm) confirm ;;
  undo)
    last=$(last_run)
    [[ $(state_of "$last") =~ ^(kept|waiting)$ ]] || fail "there's nothing to undo"
    disarm "$last"
    undo_run "$last" ;;
  late) recover patient ;;                 # the timer from arm() comes here
  log) show_runs ;;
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
#                      [check=COMMAND]: is the new file fine? % is its name
knows file "from text owner mode secret check"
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
  [ -z "$(opt check)" ] || bash -c "${O[check]//%/$new}" >&2 || { rm "$new"; return 1; }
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

:::solution lib/undo.sh
```bash
# shellcheck shell=bash disable=SC2034,SC2154
# The way back. Every run that changes something gets a folder, such as /var/lib/stokehold/runs/7:
#
#   undo     how to go back, one step on each line, written before the change is made
#   saved/   the files as they were
#   state    running (or dead), waiting (somebody has to confirm it), kept, or undone
#   until    when a waiting run goes back by itself, in seconds since 1970

STATE=$ROOT/var/lib/stokehold
CAREFUL=${STOKE_CAREFUL:-120}           # seconds to confirm a careful change
run=''                                  # the folder of this run, as soon as there's one
armed=''

# open_state: one of us at a time
open_state() {
  mkdir -p "$STATE/runs"
  chmod 700 "$STATE"
  exec {lock}>"$STATE/lock"
  flock -w "${STOKE_PATIENCE:-60}" "$lock" || fail "somebody else is busy here"
}

last_run() { find "$STATE/runs" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort -n | tail -n 1; }
state_of() { cat "$STATE/runs/$1/state" 2>/dev/null || echo running; }
set_state() { echo "$2" >"$STATE/runs/$1/state.new"; sync "$STATE/runs/$1/state.new"; mv "$STATE/runs/$1/state.new" "$STATE/runs/$1/state"; }

begin_run() {
  local number=$(($(last_run) + 1))
  run=$STATE/runs/$number
  mkdir -p "$run/saved"
  : >"$run/undo"
  set_state "$number" running
}

# note WHAT HOW NAME: one step of the way back. It's on the disk before anything is changed.
note() { printf '%s\t%s\t%s\n' "$@" >>"$run/undo"; sync "$run/undo"; }

# save_path PATH: remember what's there now
save_path() {
  local copy kind
  copy=$run/saved/$(($(wc -l <"$run/undo") + 1))
  kind=$(what_is "$ROOT$1")
  case $kind in
    nothing) note nothing - "$1"; return ;;
    directory) mkdir "$copy"; chown --reference="$ROOT$1" "$copy"; chmod --reference="$ROOT$1" "$copy" ;;
    *) cp -a --no-dereference "$ROOT$1" "$copy" ;;
  esac
  sync -f "$run"                        # first the copy, then the line that speaks of it
  note path "${copy##*/}" "$1"
}
save_service() { note service "$(systemctl is-active "$1" 2>/dev/null)/$(systemctl is-enabled "$1" 2>/dev/null)" "$1"; }

# put_back COPY PATH
put_back() {
  if [ -d "$1" ] && [ ! -L "$1" ]; then
    { [ -d "$2" ] || mkdir "$2"; } && chown --reference="$1" "$2" && chmod --reference="$1" "$2"
  else
    cp -a --no-dereference "$1" "$(dirname "$2")/.stokehold.back" && mv -T "$(dirname "$2")/.stokehold.back" "$2"
  fi
}

# undo_run NUMBER: from the last step to the first. It may be stopped and started again at any time.
undo_run() {
  local folder=$STATE/runs/$1 what how name wrong=0
  local -A reload=()
  while IFS=$'\t' read -r what how name; do
    case $what in
      nothing)
        if [ -d "$ROOT$name" ] && [ ! -L "$ROOT$name" ]; then rmdir --ignore-fail-on-non-empty "$ROOT$name"
        else rm -f "$ROOT$name"; fi ;;
      path) put_back "$folder/saved/$how" "$ROOT$name" || { echo "stokehold: can't put $name back" >&2; return 1; } ;;
      service)
        [[ $how == active/* ]] || systemctl stop "$name" || true
        [[ $how == */enabled ]] || systemctl disable --quiet "$name" 2>/dev/null || true
        if [[ $how == */enabled ]]; then systemctl enable --quiet "$name"; fi
        if [[ $how == active/* ]]; then reload[$name]=1; fi ;;
      reload) if [ "$(systemctl is-active "$name")" = active ]; then reload[$name]=1; fi ;;
      stays) echo "    $name stays as it is now" ;;
    esac
  done < <(tac "$folder/undo")
  for name in "${!reload[@]}"; do
    systemctl reload-or-restart "$name" || { echo "stokehold: $name doesn't come back" >&2; wrong=1; }
  done
  set_state "$1" undone
  echo "run $1 is undone"
  return "$wrong"
}

# recover: what did the last run leave behind?
recover() {
  local last; last=$(last_run)
  [ -n "$last" ] || return 0
  case $(state_of "$last") in
    running) echo "run $last never came to its end"; undo_run "$last" ;;
    waiting)
      if [ "$(date +%s)" -ge "$(cat "$STATE/runs/$last/until")" ]; then
        echo "nobody has confirmed run $last"; undo_run "$last"
      elif [ "$1" = strict ]; then
        fail "run $last is waiting: log in again, and then: stokehold confirm"
      fi ;;
  esac
}

# arm SECONDS: from now on, this run goes back by itself, even if we're dead by then
arm() {
  local number=${run##*/}
  disarm "$number"
  echo $(($(date +%s) + $1)) >"$run/until"
  systemd-run --quiet --collect --unit="stokehold-undo-$number" --on-active="$1" --timer-property=AccuracySec=1s \
    "$HERE/stokehold" late
  armed=yes
}
disarm() { systemctl stop "stokehold-undo-$1.timer" 2>/dev/null || true; }

# end_run: everything's done and healthy
end_run() {
  local number=${run##*/}
  [ -n "$run" ] || return 0
  if [ -z "$armed" ]; then set_state "$number" kept; return; fi
  arm "$CAREFUL"
  set_state "$number" waiting
  echo "run $number goes back in $CAREFUL seconds, unless you log in again and say: stokehold confirm"
}

# login_time: since when has this SSH login been there? On the console, it's now.
login_time() {
  local pid=$$ name age=0
  while [ "$pid" -gt 1 ]; do
    name=$(ps -o comm= -p "$pid")
    if [[ $name == sshd* ]]; then age=$(ps -o etimes= -p "$pid"); break; fi
    pid=$(ps -o ppid= -p "$pid"); pid=${pid// /}
  done
  echo $(($(date +%s) - age))
}

confirm() {
  local last; last=$(last_run)
  [ "$(state_of "$last")" = waiting ] || fail "nothing is waiting for you"
  # both times are whole seconds, so in case of doubt it's too early
  [ "$(login_time)" -gt $(($(stat -c %Y "$STATE/runs/$last/state") + 1)) ] ||
    fail "this login is older than the change, and proves nothing: open a new one"
  disarm "$last"
  set_state "$last" kept
  echo "run $last is kept"
}

show_runs() {
  local number
  while read -r number; do
    printf '%4d  %s  %-8s %s\n' "$number" "$(date -u -r "$STATE/runs/$number/undo" +%FT%TZ)" "$(state_of "$number")" \
      "$(grep -v '^reload' "$STATE/runs/$number/undo" | cut -f 3 | xargs | cut -c 1-60)"
  done < <(find "$STATE/runs" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort -n)
}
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
# The words after the name, such as mode=600, are in O while they run. Two of them work for every kind:
#
#   tells=UNIT       when this changes, UNIT has to read its settings again
#   careful=yes      this could lock us out: go back unless somebody confirms it

declare -A O=()
declare -A MAY=()
changed=0 fine=0
TOLD=()                  # units that have to be told about a change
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
    [[ $arg == *=* && " ${MAY[$kind]} tells careful " == *" ${arg%%=*} "* ]] || fail "$kind $name: what's '$arg'?"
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

  [ -n "$run" ] || begin_run
  [ "$(opt careful)" != yes ] || [ -n "$armed" ] || arm "$CAREFUL"
  [ -z "$(opt tells)" ] || { note reload - "${O[tells]}"; TOLD+=("${O[tells]}"); }
  case $kind in
    dir | file | link | gone) save_path "$name" ;;
    service) save_service "$name" ;;
    *) note stays - "$kind $name" ;;
  esac
  try "${kind}_make" "$name"
  [ "$status" = 0 ] || give_up "$kind $name" "couldn't be changed"
  try "${kind}_diff" "$name"
  [ -z "$answer" ] || give_up "$kind $name" "still isn't as described" "$answer"
}

# tell_all: units that run already read their settings again, once each
tell_all() {
  local unit
  while read -r unit; do
    [ "$(systemctl is-active "$unit")" = active ] || continue
    try systemctl reload-or-restart "$unit"
    [ "$status" = 0 ] || give_up "$unit" "doesn't take its new settings"
  done < <(printf '%s\n' "${TOLD[@]}" | awk 'NF && !seen[$0]++')
  TOLD=()
}

# healthy WHAT COMMAND [SECONDS]: does it work, and not only look right? It gets some time to start.
# After a change, one good answer isn't enough: it can come from the old process, on its way out.
healthy() {
  local end=$((SECONDS + ${3:-10})) good=0 enough=1
  [ "$MODE" = apply ] || return 0
  tell_all
  [ -z "$run" ] || enough=3
  while :; do
    try timeout 10 bash -c "$2"
    if [ "$status" = 0 ]; then good=$((good + 1)); else good=0; fi
    [ "$good" -lt "$enough" ] || return 0
    [ "$good" != 0 ] || [ "$SECONDS" -lt "$end" ] || give_up "$1" "doesn't work"
    sleep "${STOKE_PAUSE:-0.5}"
  done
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

:::solution site/hosts
```text
# name     what it is
sparkbox   base
web1       base web firewall
db1        base firewall
```
:::

:::solution site/roles/base.sh
```bash
# shellcheck shell=bash
# What every machine has
user ada groups=adm
dir /home/ada/.ssh owner=ada:ada mode=700
file /home/ada/.ssh/authorized_keys from=ada.pub owner=ada:ada mode=600

file /etc/sysctl.d/60-local.conf tells=systemd-sysctl from=- <<'END'
net.ipv4.conf.all.log_martians = 1
END

file /etc/motd text="This is $HOST ($ROLES). Changes by hand will be undone: see stokehold."
```
:::

:::solution site/roles/firewall.sh
```bash
# shellcheck shell=bash
# Only what this machine is for
case " $ROLES " in *" web "*) ports="22, 80" ;; *) ports="22" ;; esac

file /etc/nftables.conf careful=yes tells=nftables check='nft -c -f %' from=- <<END
flush ruleset
table inet filter {
  chain input {
    type filter hook input priority filter; policy drop;
    iif lo accept
    ct state established,related accept
    meta l4proto { icmp, ipv6-icmp } accept
    tcp dport { $ports } accept
  }
}
END
service nftables careful=yes
```
:::

:::solution site/roles/web.sh
```bash
# shellcheck shell=bash
# A web server with one page
package nginx-light

dir /srv/web
file /srv/web/index.html text="<h1>Hello from $HOST</h1>"

file /etc/nginx/sites-available/web tells=nginx from=- <<'END'
server {
    listen 80 default_server;
    root /srv/web;
    server_tokens off;
}
END
link /etc/nginx/sites-enabled/web to=../sites-available/web tells=nginx
gone /etc/nginx/sites-enabled/default tells=nginx

service nginx
healthy "the web page" 'curl -fsS http://127.0.0.1 | grep -q Hello'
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
  reload-or-restart)
    echo "$*" >>"$FAKE/log"
    [ ! -e "$FAKE/broken" ] || ! grep -q "$(cat "$FAKE/broken")" "$STOKE_ROOT"/etc/* || { echo "Job for ${words[1]} failed" >&2; exit 1; }
    cat "$STOKE_ROOT"/etc/* >"$FAKE/active/${words[1]}" 2>/dev/null || true ;;   # now it knows its settings
  start) echo "$*" >>"$FAKE/log"; touch "$FAKE/active/${words[1]}" ;;
  stop) echo "$*" >>"$FAKE/log"; rm -f "$FAKE/active/${words[1]}" ;;
  enable) echo "$*" >>"$FAKE/log"; touch "$FAKE/enabled/${words[1]}" "$FAKE/active/${words[1]}" ;;
  disable) echo "$*" >>"$FAKE/log"; rm -f "$FAKE/enabled/${words[1]}" "$FAKE/active/${words[1]}" ;;
  *) echo "$*" >>"$FAKE/log" ;;
esac
```
:::

:::solution tests/fake/systemd-run
```bash
#!/bin/bash
# plays systemd-run: only writes down what it was asked for
echo "systemd-run $*" >>"$FAKE/log"
```
:::

:::solution tests/kill_at.sh
```bash
# shellcheck shell=bash
# Bash reads this file first when BASH_ENV names it. Before command number KILL_AT, the process gets a kill -9.
if [ -n "${KILL_AT:-}" ] && [[ $0 == *stokehold ]]; then
  set -T                                # in functions and subshells too
  step=0
  trap 'step=$((step + 1)); [ "$step" != "$KILL_AT" ] || kill -9 $$ $BASHPID' DEBUG
fi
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
  export STOKE_ROOT=$PWD/disk STOKE_SITE=$PWD/site FAKE=$PWD/system STOKE_HOST=web1 STOKE_PAUSE=0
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

:::solution tests/test_undo.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# The way back

# before_and_after: a small system with a service that knows the old settings, and a description of the new one
before_and_after() {
  mkdir -p system/{active,enabled,packages}; touch system/enabled/app
  echo old >disk/etc/a; echo old >disk/etc/b; chmod 600 disk/etc/b; ln -s a disk/etc/l
  cat disk/etc/* >system/active/app
  role <<'R'
file /etc/a tells=app text=new
gone /etc/b tells=app
link /etc/l to=c tells=app
file /etc/c tells=app text=new
service app
R
}
photo() { (cd disk/etc && find . -mindepth 1 -printf '%p %M %l ' -exec sh -c '[ ! -f "$1" ] || cat "$1"' - {} \; | sort); cat system/active/app; }

test_who_is_told_reads_the_new_settings() {
  before_and_after
  answers 0 stoke apply
  same "reload-or-restart app" "$(cat system/log)"      # once, not four times
  same "new new new" "$(paste -sd ' ' system/active/app)"
}

test_nobody_is_told_when_nothing_changes() {
  before_and_after
  answers 0 stoke apply; rm system/log
  answers 0 stoke apply
  [ ! -e system/log ]
}

test_sick_afterwards_means_back_to_before() {
  before_and_after; old=$(photo)
  echo 'healthy "the app" "false" 1' >>site/roles/all.sh
  answers 2 stoke apply
  has "the app doesn't work" "$out"; has "run 1 is undone" "$out"
  same "$old" "$(photo)"
}

test_one_good_answer_can_come_from_the_old_process() {
  before_and_after; old=$(photo)
  echo "healthy 'the app' 'echo >>$PWD/asked; [ \$(wc -l <$PWD/asked) = 1 ]' 1" >>site/roles/all.sh
  answers 2 stoke apply; has "the app doesn't work" "$out"
  same "$old" "$(photo)"
}

test_settings_that_are_refused() {
  before_and_after; old=$(photo)
  echo new >system/broken
  answers 2 stoke apply
  has "app doesn't take its new settings" "$out"
  same "$old" "$(photo)"
}

test_a_checked_file_never_arrives_if_it_is_wrong() {
  echo good >disk/etc/sudoers
  role <<<'file /etc/sudoers text=bad check="grep -q good %"'
  answers 2 stoke apply
  same "good sudoers" "$(cat disk/etc/sudoers) $(ls -A disk/etc)"
}

test_undo_by_hand_and_only_once() {
  before_and_after; old=$(photo)
  answers 0 stoke apply
  answers 0 stoke undo; same "$old" "$(photo)"
  answers 2 stoke undo; has "nothing to undo" "$out"
  answers 0 stoke log; has "undone   /etc/a /etc/b /etc/l /etc/c" "$out"
}

test_new_folders_go_and_full_ones_stay() {
  role <<<'dir /etc/new
file /etc/new/x text=1'
  answers 0 stoke apply; touch disk/etc/new/from-somebody-else
  answers 0 stoke undo
  same "from-somebody-else" "$(ls -A disk/etc/new)"
}

careful_role() { role <<<'file /etc/firewall text=new careful=yes'; echo old >disk/etc/firewall; }

test_careful_and_confirmed() {
  careful_role
  answers 0 stoke apply; has "stokehold confirm" "$out"
  has "--on-active=120" "$(cat system/log)"
  answers 2 stoke apply; has "is waiting" "$out"
  answers 2 stoke confirm; has "older than the change" "$out"
  touch -d '5 seconds ago' disk/var/lib/stokehold/runs/1/state
  answers 0 stoke confirm
  answers 0 stoke apply; has "0 changed" "$out"
  answers 0 stoke late; same new "$(cat disk/etc/firewall)"
}

test_careful_and_nobody_answers() {
  careful_role
  STOKE_CAREFUL=0 answers 0 stoke apply; same new "$(cat disk/etc/firewall)"
  answers 0 stoke late; has "nobody has confirmed run 1" "$out"
  same old "$(cat disk/etc/firewall)"
}

test_an_alarm_that_comes_too_early_does_nothing() {
  careful_role
  answers 0 stoke apply
  answers 0 stoke late; same new "$(cat disk/etc/firewall)"
}

# Again and again from the same start, each time killed a few commands later. (With step + 1, it takes minutes.)
test_kill_minus_nine_in_apply() {
  before_and_after; echo 'healthy "the app" "true" 1' >>site/roles/all.sh
  tar -cf start.tar disk system
  step=0
  while step=$((step + 11)); do
    rm -rf disk system; tar -xf start.tar
    if KILL_AT=$step BASH_ENV=$HERE/kill_at.sh stoke apply >log 2>&1; then break; fi
    answers 0 stoke apply || { echo "killed before $step"; return 1; }
    [ "$(paste -sd ' ' system/active/app)" = "new new new" ] || { echo "killed before $step: the app doesn't know"; return 1; }
  done
  [ "$step" -gt 300 ]
}

test_kill_minus_nine_in_undo() {
  before_and_after; old=$(photo)
  answers 0 stoke apply
  tar -cf start.tar disk system
  step=0
  while step=$((step + 5)); do
    rm -rf disk system; tar -xf start.tar
    if KILL_AT=$step BASH_ENV=$HERE/kill_at.sh stoke undo >log 2>&1; then break; fi
    [ "$(photo)" = "$old" ] || answers 0 stoke undo
    [ "$(photo)" = "$old" ] || { echo "killed before $step"; diff <(photo) <(echo "$old"); return 1; }
  done
  [ "$step" -gt 100 ]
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
  same "" "$(ls disk/etc)"              # and what was done before it is taken back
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

## Self-check

- [ ] I know why "reload if the file has changed" loses reloads
- [ ] I can say in which order these three come: the change, the saved copy, the line that speaks of it
- [ ] I know why a timer has to be set before a dangerous step, and who has to own it
- [ ] I know why `confirm` from an old login is refused
- [ ] All 30 tests pass

> [!CHECK]
> Lock yourself out of a practice machine on purpose. After two minutes, you're in again, and `stokehold log` shows a run that's `undone`.

Next: [F2.3: Servers that fetch their own orders](/tracks/linux-full-scale/f2-3-signed-bundles)
