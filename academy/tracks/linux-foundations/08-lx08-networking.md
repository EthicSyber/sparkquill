---
title: "LX8: Networking"
group: "Part 3: Networks, logs and defence"
summary: Find your way around addresses, routes, names and ports, log in with SSH keys, copy files and open tunnels, watch the packets go by, and write a script that names the broken part.
labs: [linux-networking]
---
## What you'll build

`netcheck.sh`. You give it a web address, and it tests the way there one step at a time. It stops at the first thing that's broken and tells you where to look:

```text
ok      address  192.0.2.10/24
ok      route    through 192.0.2.1
ok      dns      web1 is 192.0.2.20
BROKEN  port     192.0.2.20 port 80: refused, nothing listens there
        look at: sudo ss -tlnp on web1
```

## What you'll learn

- Addresses, networks, routes and gateways
- How a name becomes an address
- Which programs listen, and who can reach them
- SSH keys, `~/.ssh/config`, copying files and tunnels
- `tcpdump`, to see what really goes over the wire
- An order for finding faults that works every time

## A second machine

Networking needs somebody to talk to. If you use Multipass, start a second machine next to `sparkbox`, from your own computer:

```bash
multipass launch 26.04 --name web1
multipass list
multipass shell web1
```

`multipass list` shows the address of each machine. In this lesson `sparkbox` is `192.0.2.10` and `web1` is `192.0.2.20`. Yours are different, so put your own in their place. Commands with the prompt `$` run on `sparkbox`. The ones with `web1$` run on the second machine.

> [!NOTE]
> No second machine, or using WSL? Let the machine talk to itself: use `127.0.0.1` wherever the lesson says `192.0.2.20`, and install the SSH server with `sudo apt install openssh-server`. Everything works except the capture on `eth0`, where you use `lo`.

The site `www.sparkbox.example` in the examples exists only on the practice network of this lesson. Names that end in `.example` are reserved for documentation and never work on the internet. Use any real site instead.

## Step 1: who am I, and how do I get out?

```text
$ ip -br addr
lo               UNKNOWN        127.0.0.1/8
eth0             UP             192.0.2.10/24
$ ip route
default via 192.0.2.1 dev eth0
192.0.2.0/24 dev eth0 proto kernel scope link src 192.0.2.10
```

`-br` is short for brief. There are two network interfaces:

- `lo` is **loopback**. `127.0.0.1` always means "this machine". What you send there never leaves it.
- `eth0` is the network card. On your machine it may be called `ens3` or `enp0s1`.

`192.0.2.10/24` is the address and the size of the network. `/24` says that the first 24 of the 32 bits, here `192.0.2`, are the same for everyone on this network. That leaves the last number for the machines.

The **routing table** answers one question: where does a packet go next? Read it from the most exact line to the least:

- `192.0.2.0/24 dev eth0`: a neighbour. Send it straight out of `eth0`.
- `default via 192.0.2.1`: everything else goes to the **gateway**, the router that knows the way to other networks.

Ask the kernel which line it would use:

```text
$ ip route get 192.0.2.20
192.0.2.20 dev eth0 src 192.0.2.10 uid 1000
    cache
$ ip route get 198.51.100.80
198.51.100.80 via 192.0.2.1 dev eth0 src 192.0.2.10 uid 1000
    cache
```

Three ranges are set aside for private networks: `10.0.0.0/8`, `172.16.0.0/12` and `192.168.0.0/16`. They never appear on the internet, so your home and your office can use the same ones. A router translates them to one public address on the way out.

IPv6 works the same way with longer addresses. `ip -6 route` shows its routes, and an address that starts with `fe80:` only works on the local network.

> [!TIP]
> `ip` changes settings too, but only until the next restart. Ubuntu keeps the lasting ones in `/etc/netplan/`. On a remote machine, use `sudo netplan try`: it goes back to the old settings unless you confirm within two minutes.

## Step 2: is the other side there?

```text
$ ping -c 3 192.0.2.20
PING 192.0.2.20 (192.0.2.20) 56(84) bytes of data.
64 bytes from 192.0.2.20: icmp_seq=1 ttl=64 time=0.130 ms
64 bytes from 192.0.2.20: icmp_seq=2 ttl=64 time=0.089 ms
64 bytes from 192.0.2.20: icmp_seq=3 ttl=64 time=0.083 ms

--- 192.0.2.20 ping statistics ---
3 packets transmitted, 3 received, 0% packet loss, time 2047ms
rtt min/avg/max/mdev = 0.083/0.100/0.130/0.020 ms
$ traceroute -n 198.51.100.80
traceroute to 198.51.100.80 (198.51.100.80), 30 hops max, 60 byte packets
 1  198.51.100.80  0.269 ms  0.180 ms  0.165 ms
```

`ping` sends a small packet and waits for the echo. Look at the loss and at the time. `traceroute` (`sudo apt install traceroute`) shows each router on the way. `mtr` does both and keeps running, which is best for a connection that only fails now and then.

> [!PITFALL]
> No answer to `ping` doesn't prove that a machine is down. Many firewalls drop ping and let web traffic through. Test the port you need, as in step 4.

## Step 3: names

People use names, and packets need addresses. **DNS** translates. `dig` (`sudo apt install bind9-dnsutils`) asks a DNS server and shows the answer:

```text
$ dig www.sparkbox.example +noall +answer
www.sparkbox.example.   295     IN      A       198.51.100.80
$ dig blog.sparkbox.example +noall +answer
blog.sparkbox.example.  295     IN      CNAME   www.sparkbox.example.
www.sparkbox.example.   295     IN      A       198.51.100.80
$ dig sparkbox.example MX +short
10 mail.sparkbox.example.
$ dig sparkbox.example TXT +short
"v=spf1 mx -all"
```

| Type | Holds |
|---|---|
| `A`, `AAAA` | the IPv4 address, the IPv6 address |
| `CNAME` | another name: "look there instead" |
| `MX` | which server takes the mail, with a priority |
| `TXT` | free text, often used against mail forgery |
| `NS` | which servers know this domain |

The number in the second column is the **TTL**, the time in seconds that others may remember the answer. That's why a DNS change doesn't reach everyone at once. Lower the TTL the day before you move a site.

A name that doesn't exist looks like this:

```text
$ dig nothing.sparkbox.example | grep status
;; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN, id: 43784
```

`NXDOMAIN` means "the server is sure that there's no such name". `SERVFAIL` or a timeout means that the question itself went wrong, so look at the DNS server and not at the name.

Programs don't ask DNS directly. They look in `/etc/hosts` first. Give the second machine a name there:

```text
$ echo '192.0.2.20 web1' | sudo tee -a /etc/hosts
192.0.2.20 web1
$ getent hosts web1
192.0.2.20      web1
$ dig web1 +short
```

`getent` finds it, because it looks names up the way programs do. `dig` prints nothing in our case, or the same address on a machine where the local resolver reads `/etc/hosts` too. When a browser and `dig` disagree, check that file.

On Ubuntu a local helper, `systemd-resolved`, passes the questions on and remembers the answers. `/etc/resolv.conf` only points to it. `resolvectl` shows the real servers:

```text
$ grep nameserver /etc/resolv.conf
nameserver 127.0.0.53
$ resolvectl dns
Global: 192.0.2.53
Link 2 (eth0):
```

## Step 4: ports

One machine runs many services. The **port** is the number that tells them apart: 22 for SSH, 53 for DNS, 80 for HTTP, 443 for HTTPS. `ss` shows which ports are open on this machine:

```text
$ sudo ss -tlnp
State  Recv-Q Send-Q Local Address:Port  Peer Address:PortProcess
LISTEN 0      4096         0.0.0.0:22         0.0.0.0:*    users:(("systemd",pid=1,fd=57))
LISTEN 0      4096   127.0.0.53%lo:53         0.0.0.0:*    users:(("systemd-resolve",pid=175,fd=18))
LISTEN 0      4096      127.0.0.54:53         0.0.0.0:*    users:(("systemd-resolve",pid=175,fd=20))
```

`-t` is TCP, `-l` only listeners, `-n` numbers instead of names, `-p` the program. For UDP, use `-u`. The local address matters most:

- `0.0.0.0:22` or `[::]:22` listens on every interface, so other machines can reach it.
- `127.0.0.1:...` (or anything that starts with `127.`) is only for programs on this machine.

> [!INTERVIEW]
> "What's exposed on this server?" Start with `sudo ss -tulnp` and look for everything that isn't on `127.` or `::1`. Each line needs a reason to be there. Then check from outside, because a firewall may stand in between.

Now from the outside. `nc` tries to connect, and `-z` hangs up at once:

```text
$ nc -vz -w 3 web1 22
Connection to web1 (192.0.2.20) 22 port [tcp/ssh] succeeded!
$ nc -vz -w 3 web1 80
nc: connect to web1 (192.0.2.20) port 80 (tcp) failed: Connection refused
$ nc -vz -w 3 web1 9000
nc: connect to web1 (192.0.2.20) port 9000 (tcp) timed out: Operation now in progress
```

Three ports, three different answers. They're the most useful clue in this lesson:

| Answer | What it means | Look at |
|---|---|---|
| succeeded | something listens | the service itself |
| refused | the machine is there, but nothing listens | is the service running, and on which address? |
| timed out | nobody answers | a firewall, a wrong address, or the machine is off |

Start a web server on `web1`. Port 80 opens as soon as it's installed:

```bash
sudo apt install nginx-light
```

```text
web1$ echo '<h1>web1</h1>' | sudo tee /var/www/html/index.html
<h1>web1</h1>
```
```text
$ curl http://web1/
<h1>web1</h1>
$ curl -I http://web1/nothing-here
HTTP/1.1 404 Not Found
Server: nginx/1.28.3 (Ubuntu)
Date: Wed, 23 Dec 2026 01:49:58 GMT
Content-Type: text/html
Content-Length: 162
Connection: keep-alive
$ curl -so /dev/null -w 'status %{http_code}, dns %{time_namelookup}s, connect %{time_connect}s, total %{time_total}s\n' http://web1/
status 200, dns 0.000291s, connect 0.000506s, total 0.000904s
```

`-I` asks only for the headers. `-w` prints what you want to know, such as how long each part took. Add `-v` to see the whole conversation, including the certificate for HTTPS.

## Step 5: SSH keys

A password can be guessed. A **key pair** can't, in practice. The **private key** stays on your machine and proves who you are. The **public key** goes on every server that should let you in. It's not a secret.

```text
$ ssh-keygen -t ed25519 -N '' -C 'ubuntu@sparkbox' -f ~/.ssh/id_ed25519 -q
$ ls -l ~/.ssh
total 8
-rw------- 1 ubuntu ubuntu 411 Dec 23 01:49 id_ed25519
-rw-r--r-- 1 ubuntu ubuntu  97 Dec 23 01:49 id_ed25519.pub
$ cat ~/.ssh/id_ed25519.pub
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIG0874vahKhxdJk3099p7rVo/q2wRnzrvbS+YNldCa21 ubuntu@sparkbox
```

> [!PITFALL]
> `-N ''` means no passphrase, which is fine for practice. On your own computer, leave it out and type a passphrase. Without one, anybody who copies the file can log in as you. `ssh-agent` remembers it, so you type it once. Never send the file without `.pub` to anyone.

The public key belongs in `~/.ssh/authorized_keys` on the other machine, one key per line. If you can log in there with a password, `ssh-copy-id ubuntu@web1` does it for you. Multipass machines don't allow passwords, so do it by hand. In the shell of `web1`, paste the line that starts with `ssh-ed25519`:

```bash
mkdir -p ~/.ssh && chmod 700 ~/.ssh
echo 'ssh-ed25519 AAAA...the rest of your line... ubuntu@sparkbox' >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

Now log in for the first time:

```text
$ ssh ubuntu@web1 hostname
The authenticity of host 'web1 (192.0.2.20)' can't be established.
ED25519 key fingerprint is: SHA256:DjqtYs6p/o3AvipB8gXwl8S7+r2L66uNc/GsskJexEk
This key is not known by any other names.
Are you sure you want to continue connecting (yes/no/[fingerprint])? yes
Warning: Permanently added 'web1' (ED25519) to the list of known hosts.
web1
```

A command after the address runs there and comes straight back. Without one, you get a shell.

The question protects you. The server has a key too, and this is its **fingerprint**. Compare it with the real one before you say yes. On `web1`:

```text
web1$ ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
256 SHA256:DjqtYs6p/o3AvipB8gXwl8S7+r2L66uNc/GsskJexEk root@buildkitsandbox (ED25519)
```

From now on the key is in `~/.ssh/known_hosts`, and SSH checks it every time. If it ever says `REMOTE HOST IDENTIFICATION HAS CHANGED`, stop. Either the server was reinstalled, or somebody sits in between. Find out which. Only then remove the old key with `ssh-keygen -R web1`.

SSH refuses keys that others can read, on both sides. `~/.ssh` needs mode 700, and the private key and `authorized_keys` need 600. If a login fails, `ssh -v` shows which keys were tried, and the log on the server says why it refused:

```text
$ chmod 644 ~/.ssh/id_ed25519
$ ssh -o BatchMode=yes web1 hostname
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
Permissions 0644 for '/home/ubuntu/.ssh/id_ed25519' are too open.
It is required that your private key files are NOT accessible by others.
This private key will be ignored.
Load key "/home/ubuntu/.ssh/id_ed25519": bad permissions
ubuntu@web1: Permission denied (publickey,password).
$ chmod 600 ~/.ssh/id_ed25519
```

## Step 6: less typing

`~/.ssh/config` gives each server a short name:

```text
$ cat > ~/.ssh/config << 'EOF'
> Host web
>     HostName 192.0.2.20
>     User ubuntu
>     IdentityFile ~/.ssh/id_ed25519
> 
> Host *
>     ServerAliveInterval 60
> EOF
$ chmod 600 ~/.ssh/config
$ ssh -o StrictHostKeyChecking=accept-new web uptime -p
Warning: Permanently added '192.0.2.20' (ED25519) to the list of known hosts.
up 8 minutes
```

`Host *` holds for every server. `ServerAliveInterval 60` sends a sign of life each minute, so routers don't drop a quiet connection. `accept-new` says yes to a server that's new, but still refuses one whose key has changed. It's useful in scripts.

Every tool that uses SSH reads this file, so `scp`, `rsync` and `git` know the name `web` too. For a server that you can only reach through another one, add `ProxyJump OTHER`.

## Step 7: copy files

`scp file web:` copies a single file. For folders use `rsync`, which only sends what has changed:

```text
$ mkdir -p ~/net/site && cd ~/net
$ echo '<h1>Version 1</h1>' > site/index.html
$ echo 'body { color: navy }' > site/style.css
$ rsync -av site/ web:site/
sending incremental file list
created directory site
./
index.html
style.css

sent 237 bytes  received 84 bytes  642.00 bytes/sec
total size is 40  speedup is 0.12
$ echo '<h1>Version 2</h1>' > site/index.html
$ rm site/style.css
$ rsync -av --delete --dry-run site/ web:site/
sending incremental file list
deleting style.css
index.html

sent 89 bytes  received 35 bytes  248.00 bytes/sec
total size is 19  speedup is 0.15 (DRY RUN)
```

The second run sends one file. `--delete` removes files that are gone here, so test it with `--dry-run` (or `-n`) first. When the list is right, run it again without:

```text
$ rsync -a --delete site/ web:site/
$ ssh web ls site
index.html
```

> [!PITFALL]
> The slash at the end of the source matters. `site/` means "what's inside `site`". `site` without a slash means the folder itself, and you get `site/site`. With `--delete` and the wrong target, that's a way to lose files.

## Step 8: tunnels

A service that only listens on `127.0.0.1` is safe from the outside, and you can still reach it through SSH. Start one on `web1`:

```text
web1$ mkdir -p ~/admin && echo 'the secret admin page' > ~/admin/index.html
web1$ (python3 -m http.server 8080 --bind 127.0.0.1 --directory ~/admin > /dev/null 2>&1 &)
```

```text
$ curl http://web1:8080/
curl: (7) Failed to connect to web1 port 8080 after 0 ms: Could not connect to server
$ ssh -fN -L 9090:127.0.0.1:8080 web
$ curl http://127.0.0.1:9090/
the secret admin page
```

`-L 9090:127.0.0.1:8080` reads: open port 9090 **here**, and pass everything through SSH to `127.0.0.1` port 8080 **as seen from there**. `-N` runs no command, and `-f` goes to the background. That's how you use a database or an admin page without opening it to the world.

`-R` is the other way round: it opens a port on the server that leads back to you.

> [!CHECK]
> Who can reach port 9090 on `sparkbox` now?

:::answer
Only programs on `sparkbox`. SSH opens the port on `127.0.0.1` unless you give another address in front. Check with `ss -tln`.
:::

```text
$ pkill -f 'ssh -fN -L 9090'
```

## Step 9: look at the packets

When every tool says something different, look at the traffic. `tcpdump` (`sudo apt install tcpdump`) shows each packet. Here it records to a file for four seconds, while `curl` fetches a page:

```text
$ sudo resolvectl flush-caches
$ (sudo timeout 4 tcpdump -i eth0 -w /tmp/web.pcap 'port 53 or port 80' 2> /dev/null &)
$ sleep 1; curl -s http://www.sparkbox.example/ > /dev/null; sleep 4
$ tcpdump -nr /tmp/web.pcap 2> /dev/null | cut -c 1-96
01:50:04.716336 IP 192.0.2.10.37750 > 192.0.2.53.53: 33598+ [1au] A? www.sparkbox.example. (49)
01:50:04.716636 IP 192.0.2.53.53 > 192.0.2.10.37750: 33598* 1/0/1 A 198.51.100.80 (65)
01:50:04.716965 IP 192.0.2.10.60682 > 198.51.100.80.80: Flags [S], seq 103744852, win 64240, opt
01:50:04.717027 IP 198.51.100.80.80 > 192.0.2.10.60682: Flags [S.], seq 4072643435, ack 10374485
01:50:04.717044 IP 192.0.2.10.60682 > 198.51.100.80.80: Flags [.], ack 1, win 63, options [nop,n
01:50:04.717113 IP 192.0.2.10.60682 > 198.51.100.80.80: Flags [P.], seq 1:85, ack 1, win 63, opt
01:50:04.717122 IP 198.51.100.80.80 > 192.0.2.10.60682: Flags [.], ack 85, win 64, options [nop,
01:50:04.717300 IP 198.51.100.80.80 > 192.0.2.10.60682: Flags [P.], seq 1:281, ack 85, win 64, o
01:50:04.717322 IP 192.0.2.10.60682 > 198.51.100.80.80: Flags [.], ack 281, win 63, options [nop
01:50:04.717415 IP 192.0.2.10.60682 > 198.51.100.80.80: Flags [F.], seq 85, ack 281, win 63, opt
01:50:04.717460 IP 198.51.100.80.80 > 192.0.2.10.60682: Flags [F.], seq 281, ack 86, win 64, opt
01:50:04.717463 IP 192.0.2.10.60682 > 198.51.100.80.80: Flags [.], ack 282, win 63, options [nop
```

Read it from the top:

1. A question to the DNS server, `A?`, and the answer. (`AAAA?` is the same question for IPv6.)
2. `[S]`, `[S.]`, `[.]` is the start of a TCP connection: **SYN**, **SYN-ACK**, **ACK**. If you see only `[S]` again and again, nobody answers, and that's the timeout from step 4. An `[R]` in reply is "refused".
3. `[P.]` carries data: the request and the reply.
4. `[F.]` closes the connection.

Useful filters: `host 192.0.2.20`, `port 443`, `src net 203.0.113.0/24`, joined with `and`, `or`, `not`. Leave out `port 22` when you're logged in by SSH, or you'll watch yourself.

With `-A` you see the contents, and with plain HTTP that includes passwords:

```text
$ tcpdump -Anr /tmp/web.pcap 'tcp dst port 80' 2> /dev/null | grep -aE '^(Host|User-Agent)'
Host: www.sparkbox.example
User-Agent: curl/8.18.0
```

> [!NOTE]
> Capture only on machines and networks that are yours, or where you have permission. Other people's traffic is private, and in many countries listening in is a crime.

## Project: netcheck.sh

You now know the steps from here to there. Each one needs the one before it:

| Step | Question | Tool |
|---|---|---|
| address | do I have one? | `ip addr` |
| route | do I know a way out? | `ip route` |
| dns | does the name have an address? | `getent` |
| port | does somebody answer? | a TCP connection |
| http | is it a good answer? | `curl` |

If you test in this order, the first failure is the cause, and everything after it is only a result. Try to write it yourself. Print one line per step, and stop at the first failure with status 1.

:::hint
Bash can open a TCP connection without any other tool: `exec 3<> /dev/tcp/HOST/PORT`. Put it in `timeout 5 bash -c '...'`. Status 124 then means that nobody answered.
:::

:::solution
```bash
#!/bin/bash
# netcheck.sh - test the way to a web address, one step at a time, and stop at the first thing that's broken
# usage: netcheck.sh URL      for example: netcheck.sh http://web1/
set -uo pipefail

usage() { echo "usage: netcheck.sh http://HOST[:PORT][/PATH]" >&2; exit 2; }

pass() { printf 'ok      %-8s %s\n' "$1" "$2"; }
fail() {   # fail STEP "what's wrong" "what to look at next"
    printf 'BROKEN  %-8s %s\n' "$1" "$2"
    printf '        look at: %s\n' "$3"
    exit 1
}

[[ $# -eq 1 && $1 =~ ^(https?)://([A-Za-z0-9.-]+)(:([0-9]+))?(/.*)?$ ]] || usage
url=$1
host=${BASH_REMATCH[2]}
port=${BASH_REMATCH[4]}
if [[ -z $port ]]; then
    if [[ ${BASH_REMATCH[1]} == https ]]; then port=443; else port=80; fi
fi

# 1. Does this machine have an address of its own?
mine=$(ip -o addr show scope global | awk '{ print $4; exit }')
[[ -n $mine ]] || fail address 'this machine has no network address' 'ip -br addr'
pass address "$mine"

# 2. Does it know a way out of its own network?
gateway=$({ ip route show default; ip -6 route show default; } 2> /dev/null | awk '{ print $3; exit }')
[[ -n $gateway ]] || fail route 'there is no default route' 'ip route'
pass route "through $gateway"

# 3. Does the name have an address?
target=$(timeout 10 getent ahosts "$host" | awk '{ print $1; exit }')
[[ -n $target ]] || fail dns "no address for $host" "dig $host, resolvectl status"
pass dns "$host is $target"

# 4. Does something answer on that port?
error=$(timeout 5 bash -c 'exec 3<> "/dev/tcp/$0/$1"' "$target" "$port" 2>&1)
status=$?
if [[ $status -eq 124 ]]; then
    fail port "$target port $port: no answer at all" 'a firewall, or the machine is off'
elif [[ $status -ne 0 ]]; then
    case $error in
        *refused*) fail port "$target port $port: refused, nothing listens there" "sudo ss -tlnp on $host" ;;
        *) fail port "$target port $port: ${error##*: }" "ip route get $target" ;;
    esac
fi
pass port "$target port $port is open"

# 5. Is the answer a good one?
if ! code=$(curl --silent --show-error --max-time 10 --output /dev/null --write-out '%{http_code}' "$url" 2>&1); then
    fail http "${code%%$'\n'*}" "curl -v $url"
fi
[[ $code -lt 400 ]] || fail http "the server answered $code" "the logs on $host"
pass http "status $code"
```

- `[[ $1 =~ ... ]]` compares with a pattern, and each part in brackets ends up in `BASH_REMATCH`. Anything that isn't a plain web address is refused before it's used.
- `getent ahosts` looks names up the same way as programs do, so `/etc/hosts` counts.
- The host and the port go to the inner `bash` as `$0` and `$1`. They're never pasted into the command text, so they can't become commands.
:::

```text
$ cd ~/net
$ bash netcheck.sh http://web1/
ok      address  192.0.2.10/24
ok      route    through 192.0.2.1
ok      dns      web1 is 192.0.2.20
ok      port     192.0.2.20 port 80 is open
ok      http     status 200
$ bash netcheck.sh http://web1/admin
ok      address  192.0.2.10/24
ok      route    through 192.0.2.1
ok      dns      web1 is 192.0.2.20
ok      port     192.0.2.20 port 80 is open
BROKEN  http     the server answered 404
        look at: the logs on web1
$ bash netcheck.sh http://web1:9000/
ok      address  192.0.2.10/24
ok      route    through 192.0.2.1
ok      dns      web1 is 192.0.2.20
BROKEN  port     192.0.2.20 port 9000: no answer at all
        look at: a firewall, or the machine is off
$ bash netcheck.sh http://web2/
ok      address  192.0.2.10/24
ok      route    through 192.0.2.1
BROKEN  dns      no address for web2
        look at: dig web2, resolvectl status
```

`check.sh` breaks each step on purpose. For the first two it uses `unshare --net`, which starts a command in an empty network of its own. Your real network isn't touched:

```bash
#!/bin/bash
# check.sh - break the network in a safe place and see what netcheck.sh says: sudo bash check.sh
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
port=18080
bad=0

python3 -m http.server "$port" --bind 127.0.0.1 --directory "$work" > /dev/null 2>&1 &
server=$!
trap 'kill "$server"; rm -rf "$work"' EXIT
for _ in {1..50}; do curl -s "http://127.0.0.1:$port/" > /dev/null && break; sleep 0.1; done

expect() {   # expect "what" STATUS TEXT COMMAND...
    local what=$1 want=$2 text=$3 out status=0
    shift 3
    out=$("$@" 2>&1) || status=$?
    if [[ $status -eq $want && $out == *"$text"* ]]; then echo "ok    $what"
    else echo "FAIL  $what: status $status"; echo "$out"; bad=1; fi
}
# "unshare --net" runs a command in an empty network of its own: no address, no route
alone() { unshare --net bash -c "$1; bash '$here/netcheck.sh' http://web1/"; }

expect 'a working site passes'       0 'ok      http'    bash "$here/netcheck.sh" "http://127.0.0.1:$port/"
expect 'no address'                  1 'BROKEN  address' alone 'true'
expect 'an address but no way out'   1 'BROKEN  route'   alone 'ip link add d0 type veth peer name d1; ip addr add 192.0.2.99/24 dev d0'
expect 'a name that does not exist'  1 'BROKEN  dns'     bash "$here/netcheck.sh" http://nothing.invalid/
expect 'a closed port'               1 'BROKEN  port'    bash "$here/netcheck.sh" http://127.0.0.1:18099/
expect 'a page that is not there'    1 'BROKEN  http'    bash "$here/netcheck.sh" "http://127.0.0.1:$port/nope"
expect 'nonsense is refused'         2 'usage'           bash "$here/netcheck.sh" 'web1; reboot'
if [[ $bad -eq 0 ]]; then echo 'all checks passed'; else exit 1; fi
```

```text
$ sudo bash check.sh
ok    a working site passes
ok    no address
ok    an address but no way out
ok    a name that does not exist
ok    a closed port
ok    a page that is not there
ok    nonsense is refused
all checks passed
```

> [!CHALLENGE]
> Add a sixth step for `https://` addresses: how many days is the certificate still good for? Warn when there are fewer than 14.

:::hint
`echo | openssl s_client -connect HOST:443 -servername HOST 2> /dev/null | openssl x509 -noout -enddate` prints the last day. `date -d "..." +%s` turns it into seconds.
:::

:::solution
Put this at the end of the script:

```bash
# 6. How long is the certificate still good for?
if [[ $url == https://* ]]; then
    end=$(echo | timeout 10 openssl s_client -connect "$target:$port" -servername "$host" 2> /dev/null |
        openssl x509 -noout -enddate | cut -d = -f 2)
    days=$(( ($(date -d "$end" +%s) - $(date +%s)) / 86400 ))
    (( days >= 14 )) || fail cert "the certificate ends in $days days" 'the job that renews it'
    pass cert "good for $days more days"
fi
```

Without `echo |`, `s_client` waits for you to type something. `-servername` matters because one address can serve many sites, each with its own certificate.
:::

## Quick reference

| Job | Command |
|---|---|
| my addresses, my routes | `ip -br addr`, `ip route` |
| which way to this address? | `ip route get ADDRESS` |
| ask DNS, ask as a program does | `dig NAME +short`, `getent hosts NAME` |
| which DNS servers | `resolvectl dns` |
| who listens here | `sudo ss -tulnp` |
| is that port open? | `nc -vz -w 3 HOST PORT` |
| a new key, install it | `ssh-keygen -t ed25519`, `ssh-copy-id USER@HOST` |
| copy a folder | `rsync -av --dry-run FROM/ HOST:TO/` |
| reach a private port | `ssh -N -L 9090:127.0.0.1:8080 HOST` |
| record traffic, read it | `sudo tcpdump -i eth0 -w F.pcap FILTER`, `tcpdump -nr F.pcap` |

## Self-check

1. A colleague says "the web server is down". `nc` says "connection refused". What do you know already?

:::answer
The machine is on, the network works, and no firewall silently drops your packets. The service isn't running, or it listens on another port or only on `127.0.0.1`. Log in and run `sudo ss -tlnp`.
:::

2. The site works with its IP address but not with its name. Where do you look?

:::answer
At the name lookup: `getent hosts NAME`, then `dig NAME`, then `resolvectl dns` and `/etc/hosts`. The route and the port are fine.
:::

3. What do you put on a server so that you can log in with a key, and what never leaves your computer?

:::answer
The public key, a line in `~/.ssh/authorized_keys`. The private key, the file without `.pub`, stays with you.
:::

4. A database listens on `127.0.0.1:5432` on a server. How do you connect from your laptop without changing the server?

:::answer
With a tunnel: `ssh -N -L 5432:127.0.0.1:5432 SERVER`. Then connect to `127.0.0.1` port 5432 on the laptop.
:::

## Checkpoint

You can follow a connection from your own address to the answer of a web server, and say which step fails. The [networking lab](/labs/linux-networking) has a site that nobody can reach, for more than one reason. Next, [LX9](/tracks/linux-foundations/lx09-logs) reads what all these services write down.
