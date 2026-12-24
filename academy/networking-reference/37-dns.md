---
title: DNS records and faults
group: Network services
summary: How a name becomes an address, the record types, dig and nslookup, what NXDOMAIN and SERVFAIL mean, and caches.
decks: [ip-services]
labs: [linux-dns-and-routes]
tags: [network-services, troubleshooting, dns, ccna]
---
People use names, and packets need addresses. **DNS** turns one into the other. When it fails, users say "the internet is down", although every link works.

> [!TIP]
> Two pings tell you where to look. If `ping 198.51.100.10` works and `ping www.example.com` doesn't, the network is fine and DNS is the problem.

## How a lookup works

1. The PC looks in its own cache, then asks its **resolver**. DHCP told it which one.
2. The resolver looks in its cache. If the answer is there, it is done.
3. If not, it asks a **root** server: who knows `.com`?
4. It asks a server for `.com`: who knows `example.com`?
5. It asks the server for `example.com`, the **authoritative** one, which holds the real records.
6. It gives the answer to the PC, and keeps it for a while.

Queries use **UDP port 53**. Large answers use TCP 53, so a firewall must allow both.

## The records

| Type | Holds | Example |
|---|---|---|
| **A** | IPv4 address | `mail.example.com` → 203.0.113.25 |
| **AAAA** | IPv6 address | `web.example.net` → 2001:db8:113::80 |
| **CNAME** | another name for this host | `www.example.com` → `web.example.net` |
| **MX** | mail server of the domain, with a preference | 10 `mail.example.com` |
| **NS** | name server of the domain | `ns1.example.com` |
| **PTR** | name for an address (reverse lookup) | 203.0.113.25 → `mail.example.com` |
| **TXT** | text, often for mail security | `v=spf1 mx -all` |
| **SOA** | facts about the zone: main server, serial number | one per zone |

Three rules that explain many faults:

- A name with a **CNAME** can't have other records. So `example.com` itself can't be a CNAME, because it already has NS and SOA records.
- An **MX** record points to a name, never to an address, and that name needs its own A or AAAA record. The *lowest* number is tried first.
- A **PTR** record is separate. Changing the A record doesn't change it.

## Ask with dig

`dig` is on macOS and most Linux systems. `+noall +answer` prints only the answer:

```text
$ dig +noall +answer www.example.com
www.example.com.        3600    IN      CNAME   web.example.net.
web.example.net.        300     IN      A       203.0.113.80
```

Name, **TTL** in seconds, class, type, value. Here the name leads to another one, and that one has the address.

| Command | Asks |
|---|---|
| `dig example.com MX` | for a type |
| `dig +short www.example.com` | only for the values |
| `dig @192.0.2.53 www.example.com` | one certain server |
| `dig -x 203.0.113.25` | for the name of an address |

## Ask with nslookup

It works on Windows too. The server comes last:

```text
C:\> nslookup www.example.com 192.0.2.53
C:\> nslookup -type=mx example.com
```

"Non-authoritative answer" isn't an error. It means that the answer came from a cache or a resolver and not from the zone's own server.

## Read the status

`dig` without options prints a line with `status:`.

| Status | Meaning | Look at |
|---|---|---|
| **NOERROR** with an answer | fine | is the value right? |
| **NOERROR** without an answer | the name exists, but not with this type | did you ask for the right type? |
| **NXDOMAIN** | the name doesn't exist | typing, missing record, wrong zone |
| **SERVFAIL** | the server tried and couldn't | the zone's own servers, DNSSEC |
| **REFUSED** | the server won't answer you | wrong server, or its access rules |
| no answer at all | timeout | the route, a firewall, the server is off |

```text
$ dig ftp.example.com | grep -E "status|SOA"
;; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN, id: 45702
example.com.            300     IN      SOA     ns1.example.com. admin.example.com. 2026122401 7200 900 1209600 300
```

## Old answers

Every record has a **TTL**. Until it runs out, resolvers and PCs may give the old answer. So after a change, some users see the new server and some the old one. Nothing is broken.

- Before a move, lower the TTL to 300 seconds, at least one old TTL ahead. Raise it again afterwards.
- "Doesn't exist" is cached as well. If you test a name *before* you create it, you may have to wait.

To find out if a cache is the reason, ask both:

```text
$ dig +short @192.0.2.53 mail.example.com        # the zone's own server
$ dig +short mail.example.com                    # your resolver
```

Different answers: wait, or clear the cache. The same wrong answer: the record is wrong.

| System | Clear its cache |
|---|---|
| Windows | `ipconfig /flushdns` |
| Linux with systemd | `resolvectl flush-caches` |
| macOS | `sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder` |

## One name works, another doesn't

| You see | Probably |
|---|---|
| no name works at all | the PC has a wrong DNS server, or can't reach it |
| `intranet` works, `intranet.corp.example` doesn't | the PC adds another ending than you think |
| the website works, mail doesn't | MX, or the A record of the mail server |
| it works in the office, but not from home | the name is only in the internal DNS |
| IPv4 works, and some users wait very long | a wrong AAAA record |

## DNS on a Cisco device

```text
R1(config)# ip domain lookup
R1(config)# ip name-server 192.0.2.53
```

Lookup is on by default. Without a name server, a mistyped command makes the router search for a host of that name, and you wait. `no ip domain lookup` stops that.

## Check yourself

:::answer Mail to example.com fails. `dig example.com MX` shows `20 mail2.example.com`, and `dig mail2.example.com` says NXDOMAIN. What is wrong?
The mail server's name has no address. Add an A record for `mail2.example.com`, or correct the MX record.
:::

:::answer Users get the old address of a server that moved an hour ago. The zone's own server gives the new one. What do you do?
Wait for the TTL, or clear the caches you control. The record is right.
:::

:::answer `dig intranet.example.com AAAA` says NOERROR and has no answer. Does the name exist?
Yes, but it has no IPv6 address. Ask for the A record.
:::
