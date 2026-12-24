---
title: NAT and PAT
group: Network services
summary: Inside, outside, local and global, static NAT, pools, PAT with overload, port forwarding, and why nothing is translated.
decks: [ip-services]
labs: [cisco-nat-pat]
tags: [network-services, routing, cisco-ios, nat, ccna]
---
Private addresses (10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16) don't work on the internet. Thousands of networks use the same ones, and nobody could send an answer back. **NAT** rewrites the addresses in a packet as it leaves your network, and again when the answer returns.

## Three kinds

| Kind | What it does | Use |
|---|---|---|
| **Static NAT** | one private address, always the same public one | a server that people reach from outside |
| **Dynamic NAT** | the next free address from a pool | rare today |
| **PAT** | many hosts share one address, told apart by **port** | offices, homes |

IOS calls PAT **overload**. It is what almost everybody means by "NAT".

## Four names

| Name | Meaning | Example |
|---|---|---|
| **Inside local** | your host, as you know it | 192.168.10.21 |
| **Inside global** | your host, as the internet sees it | 203.0.113.2 |
| **Outside global** | the other side, as the internet knows it | 198.51.100.10 |
| **Outside local** | the other side, as your hosts see it | usually the same |

*Inside* or *outside* says whose host it is. *Local* or *global* says from which side you look.

## PAT on the internet router

G0/0 faces the users, and G0/1 faces the provider. It takes four steps.

```text
R1(config)# interface g0/0
R1(config-if)# ip nat inside
R1(config-if)# exit
R1(config)# interface g0/1
R1(config-if)# ip nat outside
R1(config-if)# exit
R1(config)# ip access-list standard LAN
R1(config-std-nacl)# permit 192.168.10.0 0.0.0.255
R1(config-std-nacl)# exit
R1(config)# ip nat inside source list LAN interface g0/1 overload
```

1. Mark the inside interfaces.
2. Mark the outside interface.
3. Say **which** addresses to translate. This list blocks nothing: it only picks.
4. Put the list, the public address and `overload` together.

`interface g0/1` means "use the address of that interface". That also works when the provider gives it by DHCP.

> [!PITFALL]
> Without `overload`, each host takes a whole public address for itself. With one address, the first host works and the second doesn't. And don't write `permit any` in the list: name your own networks.

## A pool of addresses

```text
R1(config)# ip nat pool OFFICE 203.0.113.4 203.0.113.6 netmask 255.255.255.248
R1(config)# ip nat inside source list LAN pool OFFICE overload
```

Without `overload` this is dynamic NAT: three addresses for three hosts. The fourth gets nothing, and the router drops its packets.

## Reach a server from outside

One fixed pair for the whole host:

```text
R1(config)# ip nat inside source static 192.168.10.80 203.0.113.3
```

Or a single port, called **port forwarding**. The rest of the public address stays free:

```text
R1(config)# ip nat inside source static tcp 192.168.10.80 443 203.0.113.2 443
```

The order is always inside first, then outside. A static entry is there all the time, so a connection can start from outside. Dynamic entries only appear when an inside host starts.

## Read the table

```text
R1# show ip nat translations
Pro Inside global         Inside local          Outside local         Outside global
icmp 203.0.113.2:1        192.168.10.21:1       198.51.100.10:1       198.51.100.10:1
tcp 203.0.113.2:51514     192.168.10.22:51514   198.51.100.10:443     198.51.100.10:443
--- 203.0.113.3           192.168.10.80         ---                   ---
```

- Two hosts share 203.0.113.2. The port tells the router who gets which answer.
- The router keeps the host's port number if it is free, and picks another if not.
- The line with dashes is static. It never expires.

Dynamic entries go away when they aren't used: after 24 hours for TCP, 5 minutes for UDP and 60 seconds for ping and DNS. After a TCP connection is closed, it takes 60 seconds.

## The order inside the router

| Direction | First | Then | Then |
|---|---|---|---|
| Inside to outside | incoming access list | **routing** | **NAT** |
| Outside to inside | incoming access list | **NAT** | **routing** |

This explains two things people get wrong:

- An access list *in* on the outside interface sees the **public** address of your server, because NAT comes later.
- The router needs a route to the destination *before* it translates. No default route, no NAT.

## Nothing is translated: check in this order

1. `show ip nat statistics`: is each interface on the right side? This is the most common mistake.
2. The same command: do the **hits** go up when a host sends something?
3. `show access-lists`: does the list match the hosts' network? Look at the wildcard mask.
4. `show ip route`: is there a route out?
5. Is `overload` there?
6. A static entry: private address first, then the public one?

If the table has an entry but no answer comes, NAT did its work. Then look at the provider, a firewall, or the server.

> [!NOTE]
> IOS doesn't let you change a NAT rule while translations use it. `clear ip nat translation *` empties the table first. This cuts running connections, so choose the moment.

## What NAT is not

- **Not a firewall.** Outsiders can't start connections to your PCs, but that is a side effect. Use access lists or a firewall to protect them.
- **Not free.** Protocols that carry addresses inside their data, such as some VoIP and VPN types, need extra help.
- **Not needed for IPv6**, where every host can have a public address.

## Check yourself

:::answer A host with 192.168.20.5 can't reach the internet, and 192.168.10.x can. NAT uses `permit 192.168.10.0 0.0.0.255`. What is wrong?
The list doesn't pick 192.168.20.0. The host's packets leave with a private address, and no answer comes back. Add a line for that network.
:::

:::answer Your PC is 192.168.10.21, and a website says your address is 203.0.113.2. What are the names for the two?
Inside local, and inside global.
:::

:::answer People outside should reach a web server, and you have only one public address, which PAT uses. Is that possible?
Yes. Forward only TCP 443 of that address to the server.
:::
