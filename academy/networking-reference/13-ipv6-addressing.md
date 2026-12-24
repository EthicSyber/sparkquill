---
title: IPv6 addressing
group: Addressing
summary: Reading and shortening IPv6 addresses, the kinds of address, how a host gets one, and the commands on a router.
decks: [ccna-routing]
labs: [cisco-ipv6-ospfv3]
tags: [addressing, ipv6, cisco-ios, ccna]
---
An IPv6 address is 128 bits. We write it as eight groups of four hex digits, with colons between them. Each group is 16 bits.

## Make it shorter

Start with `2001:0db8:0000:0000:0008:0000:0000:1000`.

1. **Drop the zeros at the front of each group**: `2001:db8:0:0:8:0:0:1000`.
2. **Replace one run of all-zero groups with `::`**: `2001:db8::8:0:0:1000`.

You may use `::` only once. With two of them, nobody could tell how many zeros belong to each. Use it on the longest run, and on the first when two runs are equally long.

> [!PITFALL]
> Only zeros at the front can go. `1000` stays `1000`.

To write it out again, count the groups you see. The rest, up to eight, are zeros.

## The kinds of address

| Kind | Starts with | Reaches |
|---|---|---|
| Global unicast | `2000::/3` (2 or 3) | the whole internet |
| Unique local | `fc00::/7`, in practice `fd` | your own organization, like private IPv4 |
| Link-local | `fe80::/10` | one link only, never routed |
| Multicast | `ff00::/8` | a group |
| Loopback | `::1` | the host itself |
| Documentation | `2001:db8::/32` | examples, such as this page |

There is no broadcast in IPv6. Multicast does that work:

| Group | Who listens |
|---|---|
| `ff02::1` | every node on the link |
| `ff02::2` | every router on the link |
| `ff02::5` and `ff02::6` | OSPF routers, and the designated ones |

Every interface with IPv6 has a **link-local address**, and usually a global one as well. Routers use the link-local address as the next hop.

## Prefixes

A normal subnet is a /64: 64 bits for the network and 64 for the host. A site often gets a /48, which leaves 16 bits, or 65,536 subnets.

## How a host gets an address

- **By hand.**
- **SLAAC**: the router announces the prefix, and the host makes up the last 64 bits. No server is needed.
- **DHCPv6**: a server gives out the address, or only extras such as the DNS server.

The host part can be random, or made from the MAC address with **EUI-64**: put `fffe` in the middle, then flip the seventh bit. `0050.56ab.1234` becomes `0250:56ff:feab:1234`.

**Neighbor Discovery** does the job of ARP. To find a MAC address, a host sends a neighbor solicitation to a multicast group, not to everybody.

## On a router

```text
R1(config)# ipv6 unicast-routing
R1(config)# interface g0/0
R1(config-if)# ipv6 address 2001:db8:10:1::1/64
R1(config-if)# no shutdown
R1(config-if)# end
R1# show ipv6 interface brief
R1# show ipv6 route
```

Without `ipv6 unicast-routing` the router has IPv6 addresses, but it doesn't forward IPv6 packets and doesn't announce prefixes for SLAAC.

A static route through a link-local next hop needs the interface too, because `fe80::` addresses exist on every link:

```text
R1(config)# ipv6 route 2001:db8:20::/48 g0/1 fe80::2
```

## Check yourself

:::answer Shorten 2001:0db8:0a00:0000:0000:0000:0000:0010.
`2001:db8:a00::10`
:::

:::answer A PC has only an fe80:: address. Can it reach the internet?
No. A link-local address works on its own link only. The PC didn't hear a router announcement, or got no answer from DHCPv6.
:::

:::answer Which IPv6 range works like 10.0.0.0/8?
Unique local addresses, `fc00::/7`.
:::
