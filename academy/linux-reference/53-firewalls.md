---
title: Firewalls
group: The network
summary: nftables from the ground up, ufw for simple cases, changing rules without locking yourself out, counting and logging, and which tool owns the rules.
---
The kernel has one firewall, **nftables**. `ufw`, `firewalld`, Docker and even today's `iptables` all write rules for it. Choose **one** of them for your own rules.

## nftables

```text
$ cat > ~/fw.nft <<'END'
> flush ruleset
> table inet filter {
>   set admins { type ipv4_addr; elements = { 192.0.2.0/28 } ; flags interval; }
>   chain input {
>     type filter hook input priority filter; policy drop;
>     iif lo accept
>     ct state established,related accept
>     ct state invalid drop
>     meta l4proto { icmp, ipv6-icmp } accept
>     tcp dport 22 ip saddr @admins accept
>     tcp dport { 80, 443 } accept
>     limit rate 5/minute counter log prefix "dropped: "
>     counter
>   }
> }
> END
$ sudo nft -c -f ~/fw.nft && echo "syntax is fine"
syntax is fine
$ sudo nft -f ~/fw.nft
$ sudo nft list chain inet filter input | sed -n '3,5p'
                type filter hook input priority filter; policy drop;
                iif "lo" accept
                ct state established,related accept
```

- A **chain** hangs on a hook: `input` for packets to this machine, `forward` for those passing through, `output` for our own.
- Rules are tried from top to bottom. `accept`, `drop` and `reject` end the search. If nothing fits, the **policy** decides.
- `ct state established` lets answers in. Without it, your own connections don't work.
- **Don't block all of ICMP.** Without some of it, large packets vanish, and IPv6 doesn't work at all.
- `nft -f` applies the whole file in a single step, or nothing of it.

`drop` lets the other side wait, and `reject` tells it at once. Inside your own network, `reject` saves time when you're looking for a mistake.

## Without locking yourself out

```bash
sudo nft list ruleset > /tmp/before.nft
sudo systemd-run --on-active=60 --unit=fw-undo /bin/sh -c 'nft flush ruleset; nft -f /tmp/before.nft'
sudo nft -f new.nft
# open a SECOND session now. If it works:
sudo systemctl stop fw-undo.timer
```

If you've locked yourself out, the old rules come back after a minute.

`/etc/nftables.conf` is loaded at the start, once you've run `systemctl enable nftables`.

## Watching

Somebody has tried port 9 from another machine:

```text
$ sudo nft -a list chain inet filter input | grep counter
                limit rate 5/minute burst 5 packets counter packets 1 bytes 60 log prefix "dropped: " # handle 11
                counter packets 1 bytes 60 # handle 12
$ sudo nft add element inet filter admins '{ 192.0.2.77 }' && sudo nft list set inet filter admins | grep elements
                elements = { 192.0.2.0/28, 192.0.2.77 }
$ sudo nft flush ruleset
```

`-a` shows the handles: `sudo nft delete rule inet filter input handle 12`. `nft monitor trace` follows single packets, after a rule with `meta nftrace set 1`.

## ufw

| Command | Does |
|---|---|
| `sudo ufw allow OpenSSH` | **first**, before you switch it on |
| `sudo ufw enable` | on, also after a restart |
| `sudo ufw allow from 192.0.2.0/24 to any port 5432 proto tcp` | only from there |
| `sudo ufw limit ssh` | blocks an address after six tries in 30 seconds |
| `sudo ufw status numbered`, `sudo ufw delete 3` | list, remove |

> [!PITFALL]
> Docker writes its own rules, and ports published with `-p 8080:80` are open to everybody, whatever `ufw` says. Write `-p 127.0.0.1:8080:80` if only this machine should reach it.
