---
title: "F3.4: A network"
group: "Level 3: Engine (emberjar)"
summary: Plug every box into a virtual switch, let it out into the world, publish its ports, and find two ways in that you didn't mean to open.
decks: [sysrecon-linux]
labs: [linux-networking, linux-dns-and-routes]
tags: [linux, bash, containers, networking, nftables]
---

## What you'll build

Two boxes that know each other by name, and a port of the host that leads into one of them:

```bash
sudo ./emberjar run --name shop --publish 8080:80 nginx
sudo ./emberjar run --name test alpine wget -qO- http://shop
```

## What you'll learn

- virtual network cables, and a switch that only exists in the kernel
- **NAT** in both directions with nftables: out into the world, and in through a published port
- giving out addresses when ten boxes start at the same moment
- names without a DNS server
- two holes that real container programs have had

You need `sudo apt install iproute2 nftables jq`, and probably you have all of them.

## Break it: everybody on one network

So far, the boxes use the network of the host. Two web servers, each in its own box:

```text
$ cd ~/emberjar
$ sudo ./emberjar run --rm nginx >/dev/null 2>&1 &
$ sleep 12
$ sudo ./emberjar run --rm nginx 2>&1 | grep emerg | head -2
2026/12/24 21:59:20 [emerg] 1#1: bind() to 0.0.0.0:80 failed (98: Address in use)
nginx: [emerg] bind() to 0.0.0.0:80 failed (98: Address in use)
$ sudo ./emberjar run --rm alpine wget -qO- http://127.0.0.1:9000
the secret panel
$ sudo pkill -x nginx; wait
```

There's only one port 80. That's annoying. The last command is worse: a program on the host listens on port 9000, and only on `127.0.0.1`, because it's nobody's business. The box reads it without any trouble. Many databases and admin pages believe that whoever comes from `127.0.0.1` may do anything.

## Step 1: a cable and a switch

A new network namespace is empty, apart from an `lo` that's switched off. A **veth pair** is a cable with two ends. Whatever goes in at one end comes out at the other. One end goes into the box, and the other into a **bridge**, a switch made of software:

```text
 box shop          box api
 eth0 10.87.0.2    eth0 10.87.0.3
   |                 |
 ember0v2          ember0v3
   +------ember0-----+
       10.87.0.1
         host
           |
         enp1s0  --> the world
```

```bash
# connect NAME: a network of its own, with a cable to the switch
connect() {
  local number port proto
  exec {net}>"$JAR/net/lock"; flock "$net"
  net_up
  free_addresses "$1"                               # from an emberjar that was killed
  for number in {2..254} full; do
    [ -e "$JAR/net/$number" ] || break
    is_running "$(cat "$JAR/net/$number")" || break
  done
  [ "$number" != full ] || fail "there's no address left"
  unplug "$number"
  echo "$1" >"$JAR/net/$number"
  ip netns add "$BRIDGE-$number"
  ip link add "${BRIDGE}v$number" type veth peer name eth0 netns "$BRIDGE-$number"
  ip link set "${BRIDGE}v$number" master "$BRIDGE" up
  ip -n "$BRIDGE-$number" -batch - <<END
link set lo up
address add $NET.$number/24 dev eth0
link set eth0 up
route add default via $NET.1
END
  for port in "${PORTS[@]}"; do
    [[ $port == */* ]] || port=$port/tcp
    proto=${port#*/} port=${port%/*}
    nft add element ip "$BRIDGE" ports "{ $proto . ${port%:*} : $NET.$number . ${port#*:} }" 2>/dev/null \
      || fail "port ${port%:*} is taken"
  done
  write_hosts
  flock -u "$net"
  NETNS=/run/netns/$BRIDGE-$number
}
```

`ip netns add` makes the network before the box exists. That spares us a difficult problem: if `unshare` made it, we'd have to wait until it's there, find it, and make the box wait until we're done. Now everything's ready, and the box is started inside with `nsenter`.

`ip -batch` reads many commands from one input and needs only one process for all of them.

## Step 2: an address for everybody

Each address is a file, `net/2`, `net/3` and so on, with the name of the box in it. Between looking for a free number and taking it, another emberjar could do the same. That's why `flock` comes first. There's a test that starts ten boxes at once.

What if emberjar is killed, and the file stays? Then its box isn't running, and nobody holds the lock of that box. `is_running` finds out, and the number is used again. **A lock tells the truth even after a crash**, because the kernel lets go of it. A file with a process number in it doesn't.

This lock had a mistake that only a test found. When a port was taken, `connect` stopped with an error, still holding the lock. Then `tidy` wanted to clean up, opened the file again, and waited for the lock, so for itself, for ever:

```bash
disconnect() {
  # After a mistake in `connect`, we still have the lock, and a second flock would wait for the first, so for ever.
  [ -z "${net:-}" ] || exec {net}>&-
  exec {net}>"$JAR/net/lock"; flock "$net"
  free_addresses "$1"
  flock -u "$net"
}
```

`flock` doesn't belong to a process, but to an **open file**. If you open it twice, you're two different people.

## Step 3: out into the world

Nobody out there knows where `10.87.0.2` is, so no answer would find its way back. The host replaces the address by its own on the way out, remembers that, and does the opposite with the answer. That's **masquerading**, and your router at home does it all day. Here are all the rules:

```bash
  nft list table ip "$BRIDGE" >/dev/null 2>&1 || nft -f - <<END
table ip $BRIDGE {
  map ports { type inet_proto . inet_service : ipv4_addr . inet_service; }

  # a published port: from outside, and from the host itself
  chain from_outside {
    type nat hook prerouting priority dstnat;
    fib daddr type local dnat ip to meta l4proto . th dport map @ports
  }
  chain from_host {
    type nat hook output priority -100;
    fib daddr type local dnat ip to meta l4proto . th dport map @ports
  }

  # nobody out there knows $NET.x, so the host puts its own address on what leaves
  chain leaving {
    type nat hook postrouting priority srcnat;
    ip saddr $NET.0/24 oifname != "$BRIDGE" masquerade
    ip saddr 127.0.0.0/8 oifname "$BRIDGE" masquerade
    ip saddr $NET.0/24 oifname "$BRIDGE" ct status dnat masquerade
  }

  # through the host: into a box only by a published port
  chain through {
    type filter hook forward priority filter;
    iifname "$BRIDGE" ip daddr 169.254.0.0/16 drop comment "in a cloud, that's where the keys are"
    oifname "$BRIDGE" iifname != "$BRIDGE" ct state established,related accept
    oifname "$BRIDGE" iifname != "$BRIDGE" ct status dnat accept
    oifname "$BRIDGE" iifname != "$BRIDGE" drop
  }

  # to the host itself: only ping, and answers
  chain to_host {
    type filter hook input priority filter;
    iifname "$BRIDGE" ct state established,related accept
    iifname "$BRIDGE" meta l4proto != icmp drop
  }
}
END
```

`198.51.100.7` is a server somewhere else that writes down its visitors:

```text
$ sudo ./emberjar run --rm alpine sh -c 'hostname -i; wget -qO- http://198.51.100.7'
10.87.0.2
hello from far away
$ tail -1 /tmp/far.log
198.51.100.1 - - [24/Dec/2026 21:59:43] "GET / HTTP/1.1" 200 -
```

The box is `10.87.0.2`, and the server has seen `198.51.100.1`. That's the host.

> [!NOTE]
> If you use `ufw`, or another firewall that forbids forwarding, a packet has to get past **both**. In nftables, `accept` only ends the check in this one table. Then you need `ufw route allow in on ember0`.

## Step 4: a published port

`--publish 8080:80` is one element in the map `ports`. The rule stays the same, however many boxes there are:

```text
$ sudo ./emberjar run --name shop --rm --publish 8080:80 nginx >/dev/null 2>&1 &
$ sleep 14
$ sudo nft list map ip ember0 ports
table ip ember0 {
        map ports {
                type inet_proto . inet_service : ipv4_addr . inet_service
                elements = { tcp . 8080 : 10.87.0.2 . 80 }
        }
}
$ curl -s http://127.0.0.1:8080 | grep title
<title>Welcome to nginx!</title>
$ sudo ./emberjar run --rm alpine wget -qO- http://shop | grep title
<title>Welcome to nginx!</title>
$ sudo ./emberjar run --name late --publish 8080:80 nginx
emberjar: port 8080 is taken
```

From outside, the packet goes through `prerouting`. A connection from the host itself never gets there, so `output` needs the same rule.

## Step 5: names

In the box, `shop` was enough. There's no DNS server behind that. Every box sees the same file as its `/etc/hosts`:

```text
$ sudo ./emberjar run --name api --rm alpine cat /etc/hosts
127.0.0.1 localhost
10.87.0.2 shop
10.87.0.3 api
```

It's mounted into all of them. When a box starts or ends, emberjar writes the file again. That has to be the **same** file. We've always written a new one and renamed it, but the running boxes would keep the old one, since a mount points to the file and not to its name.

For other names, a box needs the DNS servers of the host. On Ubuntu, `/etc/resolv.conf` says `127.0.0.53`, and in a box that's the box itself. `write_resolv` gives it the servers behind it.

Mounting those two files brings back the stranger from F3.2. What if `/etc/hosts` in an image is a link to `/etc/shadow`? With `: > "$root/etc/hosts"`, we'd empty the password file of the **host**. So `inside.sh` removes links, and never follows them.

## Step 6: two holes

**The first one.** For `127.0.0.1:8080` on the host, a packet with the sender `127.0.0.1` has to leave through a cable. The kernel finds that absurd and throws it away, unless `route_localnet` is on. So we switch it on, and it works, and that's where most people stop. But the switch works in both directions. Now a **box** can send packets to `127.0.0.1` of the host. It only has to change its own routes. Kubernetes had exactly this hole, CVE-2020-8558.

Our chain `to_host` closes it. Let's take it away for a moment and try:

```text
$ cat > /tmp/try.sh <<'END'
> ip addr del 127.0.0.1/8 dev lo; ip link set lo down
> echo 1 >/proc/sys/net/ipv4/conf/all/route_localnet
> ip route del local 127.0.0.0/8 table local 2>/dev/null
> ip route add 127.0.0.0/8 via 10.87.0.1
> wget -T 3 -qO- http://127.0.0.1:9000
> END
$ sudo nft flush chain ip ember0 to_host
$ sudo ./emberjar run --rm alpine sh -c "$(cat /tmp/try.sh)"
the secret panel
```

The secret panel again. After putting the rules back:

```text
$ sudo ./emberjar kill shop; wait
$ sudo nft delete table ip ember0
$ sudo ./emberjar run --rm alpine sh -c "$(cat /tmp/try.sh)"
wget: download timed out
```

**The second one.** `ip_forward` makes the host a router, for **everybody**. A computer on the same network can say "for `10.87.0.0/24`, ask that host", and it's in your boxes, although no port was published. Docker had this for years. That's what the last three rules of `through` are for: into a box only with an answer, or by a published port. The test `out_into_the_world` tries it from the server outside.

And one line for later: `169.254.169.254` is where servers in a cloud get their keys. A box with a hole in it has no business there.

## Practice

**1.** Box `a` publishes port 8080. In box `b`, you open `http://10.87.0.1:8080`, so the address of the host. Why does that need the third rule in `leaving`?

:::answer
The packet goes from `b` to the host, and the host sends it to `a`. With `b` as the sender, `a` would answer directly, because both are on the same switch. But `b` is waiting for an answer from `10.87.0.1` and throws away one from `a`. With masquerading, the answer goes back the same way.
:::

**2.** A box publishes a port, and you only want to reach it from the host itself. What would you change?

:::solution One way to do it
Leave it out of the chain that sees the packets from outside. A second map is the simplest way:

```bash
map local_ports { type inet_proto . inet_service : ipv4_addr . inet_service; }
```

```bash
chain from_host {
  type nat hook output priority -100;
  fib daddr type local dnat ip to meta l4proto . th dport map @ports
  ip daddr 127.0.0.0/8 dnat ip to meta l4proto . th dport map @local_ports
}
```

`connect` puts `127.0.0.1:8080:80` into the second one, and `unplug` has to look in both. In Docker, that's `-p 127.0.0.1:8080:80`, and for a database it's nearly always what you want. A published port goes past `ufw`, because the packet never comes to the chain `input`.
:::

**3.** Can box `api` pretend to be `shop`?

:::answer
Yes. It's root in its box, so it can give itself the address `10.87.0.2` or send wrong ARP answers to the switch. The next lesson takes away the rights that it needs for that.
:::

## The files

:::solution emberjar
```bash
#!/bin/bash
# emberjar: run a program in a world of its own
set -euo pipefail
export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
HERE=$(dirname "$(readlink -f "$0")")
# shellcheck source=lib/images.sh
. "$HERE/lib/images.sh"
# shellcheck source=lib/groups.sh
. "$HERE/lib/groups.sh"
# shellcheck source=lib/net.sh
. "$HERE/lib/net.sh"
# shellcheck source=lib/boxes.sh
. "$HERE/lib/boxes.sh"

usage() {
  cat <<'END'
usage: emberjar COMMAND

  run [OPTIONS] IMAGE [PROGRAM [WORD...]]
                        a new box from an image, or from a folder if there's a / in it
    --name NAME         otherwise it gets a random one
    --rm                throw it away at the end
    --memory 64M        with more, it's ended
    --cpus 0.5          half a processor at most
    --pids 1000         that many processes and threads at most
    --publish 8080:80   port 8080 of the host leads to port 80 of the box. Also 5353:53/udp.
    --no-net            no network at all
  boxes                 all boxes, running or ended
  stats                 what the running boxes use
  kill BOX...           end everything in them, at once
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
mkdir -p "$JAR"/{blobs,layers,images,boxes,net}
chmod 700 "$JAR"                                  # a box can contain programs with the rights of root
work=$(mktemp -d "$JAR/work.XXXXXX")
NAME='' THROW_AWAY=''
trap tidy EXIT
command=${1:-help}
[ $# = 0 ] || shift
case $command/$# in
  run/*) run "$@" ;;
  boxes/0) list_boxes ;;
  stats/0) stats ;;
  kill/[1-9]*) for name in "$@"; do [ -d "$TREE/$name" ] || fail "$name isn't running"; kill_group "$name"; done ;;
  changes/1) [ -d "$JAR/boxes/$1" ] || fail "there's no box $1"; changes "$1" ;;
  rm/[1-9]*) for name in "$@"; do take_box "$name"; remove_group "$name"; disconnect "$name"; rm -rf "${JAR:?}/boxes/${name:?}"; done ;;
  load/2) load "$1" "$2" ;;
  images/0) list_images ;;
  commit/2) take_box "$1"; commit "$1" "$2" ;;
  save/2) save "$1" "$2" ;;
  help/* | -h/* | --help/*) usage ;;
  *) usage >&2; exit 125 ;;
esac
```
:::

:::solution lib/boxes.sh
```bash
# shellcheck shell=bash disable=SC2034,SC2153,SC2154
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

is_running() { [ -d "$JAR/boxes/$1" ] && ! (exec 9>"$JAR/boxes/$1/lock"; flock -n 9); }

# tidy: whatever happens, this comes last. Only the disk of the box stays.
tidy() {
  if [ -n "$NAME" ]; then
    remove_group "$NAME"
    disconnect "$NAME"
    [ -z "$THROW_AWAY" ] || rm -rf "${JAR:?}/boxes/$NAME"
  fi
  rm -rf "${work:?}"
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
  MEMORY=max CPUS=max PIDS=1000 PORTS=() NETNS=''
  while [[ ${1:-} == --* ]]; do
    case $1 in
      --name) name=${2:-}; good_name "$name"; shift 2 ;;
      --rm) rm=yes; shift ;;
      --memory) MEMORY=${2:-}; shift 2 ;;
      --cpus) CPUS=${2:-}; shift 2 ;;
      --publish) PORTS+=("${2:-}"); shift 2 ;;
      --no-net) NETNS=none; shift ;;
      --pids) PIDS=${2:-}; shift 2 ;;
      *) fail "what's $1?" ;;
    esac
  done
  [ $# -ge 1 ] || { usage >&2; exit 125; }
  read_limits
  read_ports
  what=$1; shift
  name=${name:-$(od -An -N4 -tx4 /dev/urandom | tr -d ' ')}
  FOLDER='' LAYERS=() ENVIRON=() DIR=/ WHO=0 ARGS=("$@")
  box=$JAR/boxes/$name
  if [[ $what == */* ]]; then
    [ -d "$what" ] || fail "there's no folder $what"
    FOLDER=$(readlink -e "$what")
  else
    plan_image "$what"
  fi
  [ ${#ARGS[@]} -gt 0 ] || ARGS=(/bin/sh)

  mkdir "$box" 2>/dev/null || fail "there's a box $name already"
  NAME=$name THROW_AWAY=yes                         # from here on, there's something to tidy up
  mkdir "$box"/{upper,work,disk}
  [ -n "$FOLDER" ] || echo "$what" >"$box/image"
  take_box "$NAME"
  declare -p NAME FOLDER LAYERS ENVIRON DIR WHO ARGS >"$box/plan"
  write_resolv "$box/resolv.conf"
  make_group "$NAME"
  if [ "$NETNS" = none ]; then echo "127.0.0.1 localhost" >"$box/hosts"; else connect "$NAME"; fi
  THROW_AWAY=$rm
  local enter=(unshare --net)
  [ "$NETNS" = none ] || enter=(nsenter --net="$NETNS" unshare)
  exec {err}>&2                                     # bash itself has nothing to say if the box is killed
  { (
    enter_group "$NAME"
    # if we die, unshare gets a signal, and with it the box
    exec {err}>&-
    exec setpriv --pdeathsig KILL "${enter[@]}" --mount --uts --ipc --pid --cgroup --fork --kill-child --propagation private \
      bash "$HERE/lib/inside.sh" "$box"
  ) 2>&"$err" || status=$?; } 2>/dev/null
  if out_of_memory "$NAME"; then echo "emberjar: $NAME ran out of memory" >&2; status=137; fi
  return "$status"
}

list_boxes() {
  local name state
  for name in "$JAR"/boxes/*; do
    [ -d "$name" ] || continue
    name=${name##*/}
    if is_running "$name"; then state=running; else state=ended; fi
    printf '%-12s %-8s %-12s %s\n' "$name" "$state" "$(cat "$JAR/boxes/$name/image" 2>/dev/null || echo -)" \
      "$(du -sh "$JAR/boxes/$name/upper" | cut -f 1)"
  done
}

# changes BOX: + new or changed, - removed
changes() {
  (cd "$JAR/boxes/$1/upper" && find . -mindepth 1 \( -type c -printf '- %P\n' -o ! -type d ! -path ./etc/hosts ! -path ./etc/resolv.conf -printf '+ %P\n' \) | sort -k 2)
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
for folder in proc sys dev tmp etc; do
  [ ! -L "$root/$folder" ] || { echo "emberjar: /$folder is a link" >&2; exit 125; }
  mkdir -p "$root/$folder"
done
mount -t proc -o nosuid,nodev,noexec proc "$root/proc"
mount -t sysfs -o nosuid,nodev,noexec,ro sysfs "$root/sys"
# only its own group. Java, Go and others look here to find out how much they may use.
mount -t cgroup2 -o nosuid,nodev,noexec,ro cgroup2 "$root/sys/fs/cgroup"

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

# The same with files: remove a link instead of following it.
for file in hosts resolv.conf; do
  if [ -L "$root/etc/$file" ] || [ ! -f "$root/etc/$file" ]; then rm -rf "${root:?}/etc/$file"; : >"$root/etc/$file"; fi
done
hosts=$box/../../net/hosts
[ ! -f "$box/hosts" ] || hosts=$box/hosts
mount --bind -o ro "$hosts" "$root/etc/hosts"
mount --bind -o ro "$box/resolv.conf" "$root/etc/resolv.conf"

exec env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME=/root TERM="${TERM:-dumb}" \
  "${ENVIRON[@]}" "$HERE/../last" "$root" "$DIR" "$WHO" "${ARGS[@]}"
```
:::

:::solution lib/net.sh
```bash
# shellcheck shell=bash disable=SC2034,SC2154
# The network. All boxes are plugged into a switch that only exists in the kernel, and the host is their router.
#
#   net/<number>   an address that's taken, with the name of the box in it
#   net/hosts      the names of all boxes. Every box sees this file as its /etc/hosts.
#   net/lock       whoever changes something here holds it

BRIDGE=${EMBERJAR_BRIDGE:-ember0}
NET=${EMBERJAR_NET:-10.87.0}

net_up() {
  [ -e "/sys/class/net/$BRIDGE" ] || ip link add "$BRIDGE" type bridge
  ip -batch - <<END
address replace $NET.1/24 dev $BRIDGE
link set $BRIDGE up
END
  echo 1 >/proc/sys/net/ipv4/ip_forward
  echo 1 >"/proc/sys/net/ipv4/conf/$BRIDGE/route_localnet"      # for published ports on 127.0.0.1
  nft list table ip "$BRIDGE" >/dev/null 2>&1 || nft -f - <<END
table ip $BRIDGE {
  map ports { type inet_proto . inet_service : ipv4_addr . inet_service; }

  # a published port: from outside, and from the host itself
  chain from_outside {
    type nat hook prerouting priority dstnat;
    fib daddr type local dnat ip to meta l4proto . th dport map @ports
  }
  chain from_host {
    type nat hook output priority -100;
    fib daddr type local dnat ip to meta l4proto . th dport map @ports
  }

  # nobody out there knows $NET.x, so the host puts its own address on what leaves
  chain leaving {
    type nat hook postrouting priority srcnat;
    ip saddr $NET.0/24 oifname != "$BRIDGE" masquerade
    ip saddr 127.0.0.0/8 oifname "$BRIDGE" masquerade
    ip saddr $NET.0/24 oifname "$BRIDGE" ct status dnat masquerade
  }

  # through the host: into a box only by a published port
  chain through {
    type filter hook forward priority filter;
    iifname "$BRIDGE" ip daddr 169.254.0.0/16 drop comment "in a cloud, that's where the keys are"
    oifname "$BRIDGE" iifname != "$BRIDGE" ct state established,related accept
    oifname "$BRIDGE" iifname != "$BRIDGE" ct status dnat accept
    oifname "$BRIDGE" iifname != "$BRIDGE" drop
  }

  # to the host itself: only ping, and answers
  chain to_host {
    type filter hook input priority filter;
    iifname "$BRIDGE" ct state established,related accept
    iifname "$BRIDGE" meta l4proto != icmp drop
  }
}
END
}

# read_ports: 8080:80 or 5353:53/udp
read_ports() {
  local port host
  for port in "${PORTS[@]}"; do
    [[ $port =~ ^([1-9][0-9]{0,4}):([1-9][0-9]{0,4})(/(tcp|udp))?$ ]] || fail "--publish needs something like 8080:80"
    host=${BASH_REMATCH[1]}
    if [ "$host" -gt 65535 ] || [ "${BASH_REMATCH[2]}" -gt 65535 ]; then fail "there's no such port: $port"; fi
    [ -z "$(ss -H -ln "$([[ $port == */udp ]] && echo -u || echo -t)" "sport = :$host")" ] || fail "port $host is taken"
  done
}

# connect NAME: a network of its own, with a cable to the switch
connect() {
  local number port proto
  exec {net}>"$JAR/net/lock"; flock "$net"
  net_up
  free_addresses "$1"                               # from an emberjar that was killed
  for number in {2..254} full; do
    [ -e "$JAR/net/$number" ] || break
    is_running "$(cat "$JAR/net/$number")" || break
  done
  [ "$number" != full ] || fail "there's no address left"
  unplug "$number"
  echo "$1" >"$JAR/net/$number"
  ip netns add "$BRIDGE-$number"
  ip link add "${BRIDGE}v$number" type veth peer name eth0 netns "$BRIDGE-$number"
  ip link set "${BRIDGE}v$number" master "$BRIDGE" up
  ip -n "$BRIDGE-$number" -batch - <<END
link set lo up
address add $NET.$number/24 dev eth0
link set eth0 up
route add default via $NET.1
END
  for port in "${PORTS[@]}"; do
    [[ $port == */* ]] || port=$port/tcp
    proto=${port#*/} port=${port%/*}
    nft add element ip "$BRIDGE" ports "{ $proto . ${port%:*} : $NET.$number . ${port#*:} }" 2>/dev/null \
      || fail "port ${port%:*} is taken"
  done
  write_hosts
  flock -u "$net"
  NETNS=/run/netns/$BRIDGE-$number
}

disconnect() {
  # After a mistake in `connect`, we still have the lock, and a second flock would wait for the first, so for ever.
  [ -z "${net:-}" ] || exec {net}>&-
  exec {net}>"$JAR/net/lock"; flock "$net"
  free_addresses "$1"
  flock -u "$net"
}

free_addresses() {
  local file
  for file in "$JAR"/net/[0-9]*; do
    if [ -f "$file" ] && [ "$(cat "$file")" = "$1" ]; then unplug "${file##*/}"; write_hosts; fi
  done
}

# unplug NUMBER: the cable goes away together with the network at its end
unplug() {
  nft -j list map ip "$BRIDGE" ports 2>/dev/null \
    | jq -r --arg a "$NET.$1" '.nftables[].map.elem // [] | .[] | select(.[1].concat[0] == $a) | .[0].concat | "\(.[0]) . \(.[1])"' \
    | while read -r port; do nft delete element ip "$BRIDGE" ports "{ $port }"; done
  ip link delete "${BRIDGE}v$1" 2>/dev/null || true
  ip netns delete "$BRIDGE-$1" 2>/dev/null || true
  rm -f "$JAR/net/$1"
}

# Into the same file, not into a new one: the running boxes have this one open.
write_hosts() {
  local file
  {
    echo "127.0.0.1 localhost"
    for file in "$JAR"/net/[0-9]*; do [ ! -f "$file" ] || echo "$NET.${file##*/} $(cat "$file")"; done
  } >"$work/hosts"
  cat "$work/hosts" >"$JAR/net/hosts"
}

# Our own resolver listens on 127.0.0.53, and in a box, that's the box. So give it the ones behind.
write_resolv() {
  local file=/etc/resolv.conf
  [ ! -f /run/systemd/resolve/resolv.conf ] || file=/run/systemd/resolve/resolv.conf
  grep -vE '^(#|nameserver (127\.|::1))' "$file" >"$1" || true
}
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
  export EMBERJAR_GROUP=/sys/fs/cgroup/emberjar-tests EMBERJAR_BRIDGE=ember9 EMBERJAR_NET=10.87.9
  # shellcheck disable=SC1090
  . "$2"
  "$3"
  exit
fi

small=$(mktemp -d "${EMBERJAR_TMP:-/var/tmp}/emberjar.XXXXXX")
export SMALL=$small/root
bash "$HERE/small_root.sh" "$SMALL"
gcc -static -o "$SMALL/bin/escape" "$HERE/escape.c"

trap 'rm -rf "${small:?}"; rmdir /sys/fs/cgroup/emberjar-tests/{*/,} 2>/dev/null; ip link delete ember9; nft delete table ip ember9' EXIT

good=0 bad=0
for file in "$HERE"/test_*.sh; do
  while read -r name; do
    [[ $name == *"${1:-}"* ]] || continue
    folder=$small/$name; mkdir "$folder"
    if (cd "$folder" && timeout -k 5 180 bash "$HERE/run.sh" --one "$file" "$name" </dev/null) >"$small/log" 2>&1; then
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

:::solution tests/test_net.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# The network

# box NAME OPTIONS... -- WORDS...: in the background, until the test ends
box() {
  local name=$1 options=(); shift
  while [ "$1" != -- ]; do options+=("$1"); shift; done; shift
  "$HERE/../emberjar" run --name "$name" --rm "${options[@]}" "$SMALL" "$@" & boxes+=("$name")
}
boxes=()
the_end() { for name in "${boxes[@]}"; do ember kill "$name" 2>/dev/null || true; done; wait; }
trap the_end EXIT
# a server that says hello
hello='while :; do echo "hello from $(hostname)" | nc -l -p 80; done'
ask() { nc -w 2 "$1" "$2" </dev/null 2>/dev/null; }
says() { [[ $("${@:2}") == *"$1"* ]]; }

test_boxes_find_each_other_by_name() {
  box web -- sh -c "$hello"; soon says "hello from web" ask 10.87.9.2 80
  answers 0 ember run --rm "$SMALL" sh -c 'nc -w 5 web 80 </dev/null'; same "hello from web" "$out"
  answers 0 ember run --rm --name two "$SMALL" sh -c 'cat /etc/hosts; grep nameserver /etc/resolv.conf'
  has "10.87.9.2 web" "$out"; has "10.87.9.3 two" "$out"; hasnt "nameserver 127" "$out"
}

test_a_published_port() {
  box web --publish 8099:80 -- sh -c "$hello"
  soon says "hello from web" ask 127.0.0.1 8099
  soon says "hello from web" ask 10.87.9.1 8099
  # from another box, by the address of the host
  answers 0 ember run --rm "$SMALL" sh -c 'sleep 1; nc -w 5 10.87.9.1 8099 </dev/null'; same "hello from web" "$out"
  answers 125 ember run --name other --publish 8099:80 "$SMALL" true; has "port 8099 is taken" "$out"
  answers 0 ember boxes; hasnt other "$out"
  # when the box is gone, the port is, too
  ember kill web; wait; soon not grep -q web jar/net/hosts
  answers 0 nft list map ip ember9 ports; hasnt 8099 "$out"
}

test_a_port_of_the_host_is_safe() {
  nc -lk 127.0.0.1 8098 & soon says 8098 ss -Hltn
  answers 125 ember run --rm --publish 8098:80 "$SMALL" true; kill $!; has "port 8098 is taken" "$out"
}

test_the_host_is_closed() {
  nc -lk 0.0.0.0 8097 & soon says 8097 ss -Hltn
  # by its address, and by the way that route_localnet would open
  answers 1 ember run --rm "$SMALL" sh -c 'ping -c 1 -W 5 10.87.9.1 >/dev/null || exit 7; nc -w 2 10.87.9.1 8097 </dev/null'
  answers 1 ember run --rm "$SMALL" sh -c 'ip addr del 127.0.0.1/8 dev lo; ip link set lo down
    echo 1 >/proc/sys/net/ipv4/conf/all/route_localnet; ip route del local 127.0.0.0/8 table local 2>/dev/null
    ip route add 127.0.0.0/8 via 10.87.9.1; nc -w 2 127.0.0.1 8097 </dev/null'
  kill $!
}

test_out_into_the_world() {
  # a server somewhere else, which doesn't know the way to our boxes
  ip netns add ember9-far; ip link add ember9far type veth peer name eth0 netns ember9-far
  ip addr add 198.51.100.1/24 dev ember9far; ip link set ember9far up
  ip -n ember9-far addr add 198.51.100.7/24 dev eth0; ip -n ember9-far link set eth0 up
  ip netns exec ember9-far sh -c 'echo far away | nc -lvn 198.51.100.7 80' >log 2>&1 & soon grep -qi listening log
  answers 0 ember run --rm "$SMALL" sh -c 'nc -w 5 198.51.100.7 80 </dev/null'; same "far away" "$out"
  has "198.51.100.1 " "$(cat log)"                          # the address of the host, not of the box
  # and from there straight into a box: no
  box web -- sh -c "$hello"; soon says hello ask 10.87.9.2 80
  ip -n ember9-far route add 10.87.9.0/24 via 198.51.100.1
  answers 1 ip netns exec ember9-far nc -w 2 10.87.9.2 80
  ip netns delete ember9-far
}

test_no_net() {
  answers 0 ember run --rm --no-net "$SMALL" sh -c 'ls /sys/class/net'; same lo "$out"
}

test_ten_at_once() {
  for i in {0..9}; do box "b$i" -- sleep 4324; done
  soon says 11 wc -l jar/net/hosts
  same 10 "$(sort -u jar/net/[0-9]* | wc -l)"
}

test_addresses_after_a_crash() {
  "$HERE/../emberjar" run --name a --publish 8096:80 "$SMALL" sleep 4325 & soon pgrep -xf 'sleep 4325'
  kill -9 $!; soon not pgrep -xf 'sleep 4325'
  same a "$(cat jar/net/2)"
  answers 0 ember run --name b --publish 8096:80 "$SMALL" hostname -i; same 10.87.9.2 "$out"
  same "" "$(find jar/net -name '[0-9]*')"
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
  same "bin dev etc proc root sys tmp 15" "$(paste -sd ' ' <<<"$out")"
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

- [ ] I can draw the way of a packet from a box to the world and back
- [ ] I know why a published port needs two chains
- [ ] I can say what a lock knows after a crash that a file doesn't
- [ ] I know what `route_localnet` opens, and which rule closes it
- [ ] All 36 tests pass

> [!CHECK]
> `curl http://127.0.0.1:8080` shows the page of nginx. After `emberjar kill shop`, the port is free, and `ip link` shows no cable any more.

Next: [F3.5: Locks](/tracks/linux-full-scale/f3-5-locks)
