---
title: Addresses, routes and sockets
group: The network
summary: ip and ss - addresses, interfaces, routes, neighbours and open ports - settings that last, and a fixed order for finding out where a connection fails.
---
```text
$ ip -br address
lo               UNKNOWN        127.0.0.1/8
eth0             UP             192.0.2.10/24
$ ip route
default via 192.0.2.1 dev eth0
192.0.2.0/24 dev eth0 proto kernel scope link src 192.0.2.10
$ ip route get 198.51.100.80
198.51.100.80 via 192.0.2.1 dev eth0 src 192.0.2.10 uid 1000
    cache
$ ss -tlnp
State      Recv-Q     Send-Q         Local Address:Port           Peer Address:Port     Process
LISTEN     0          4096                 0.0.0.0:22                  0.0.0.0:*
LISTEN     0          4096           127.0.0.53%lo:53                  0.0.0.0:*
LISTEN     0          4096              127.0.0.54:53                  0.0.0.0:*
```

| Command | Shows or does |
|---|---|
| `ip -br link` | interfaces, and whether a cable is in |
| `ip address add 192.0.2.99/24 dev eth0` | a second address, until the restart |
| `ip link set eth0 up` | switches it on |
| `ip route add 10.0.0.0/8 via 192.0.2.1` | a route, until the restart |
| `ip neigh` | who has which hardware address |
| `ip -s link show eth0` | packets, errors, drops |
| `ip -d`, `ip -j` | more details, as JSON |

`0.0.0.0:22` in the output of `ss` means every address of the machine. `127.0.0.1:53` can only be reached from the machine itself.

## ss

| Command | Shows |
|---|---|
| `ss -tlnp`, `ss -ulnp` | who listens, TCP or UDP. The names need `sudo` |
| `ss -tnp state established` | open connections |
| `ss -tn dst 198.51.100.80` | connections to an address |
| `ss -tn sport = :443` | connections to our port 443 |
| `ss -s` | a summary |

`-n` leaves names out, and that's faster. `ifconfig`, `route`, `arp` and `netstat` are the old names, and no longer installed on many systems.

## Settings that last

`ip` changes only what's in memory. On Ubuntu servers, the lasting settings are in `/etc/netplan/*.yaml`:

```yaml
network:
  version: 2
  ethernets:
    enp1s0:
      addresses: [192.0.2.10/24]
      routes: [{to: default, via: 192.0.2.1}]
      nameservers: {addresses: [192.0.2.53]}
```

`sudo netplan try` applies them, and takes them back after two minutes unless you confirm. Always use it over SSH. Red Hat and desktops use NetworkManager (`nmcli`).

## Where does it fail?

Go from the inside to the outside, and stop at the first step that fails:

| Step | Command | If it fails |
|---|---|---|
| 1. Have I got an address? | `ip -br a` | cable, DHCP, settings |
| 2. Have I got a route? | `ip route get ADDRESS` | no gateway |
| 3. Is the gateway there? | `ping -c 2 GATEWAY` | local network |
| 4. Does the name work? | `resolvectl query NAME` | [DNS](/linux-reference/dns-and-curl) |
| 5. Is the port open? | `nc -vz -w 3 NAME 443` | see below |
| 6. Does the program answer? | `curl -v URL` | the program itself |

```text
$ nc -vz -w 2 web1.sparkbox.example 22; nc -vz -w 2 web1.sparkbox.example 81
Connection to web1.sparkbox.example (192.0.2.20) 22 port [tcp/ssh] succeeded!
nc: connect to web1.sparkbox.example (192.0.2.20) port 81 (tcp) failed: Connection refused
```

**"Connection refused"** means that the machine is there, and nothing listens on this port. **A timeout** means that packets disappear: a firewall, a wrong route, or a machine that's off. The first is usually a problem of the service, and the second of the network.
