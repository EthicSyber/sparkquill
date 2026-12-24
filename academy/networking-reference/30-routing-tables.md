---
title: Routing tables and the best path
group: Routing
summary: How a router picks a route, with longest match first, then administrative distance and metric, and how to read show ip route.
decks: [ccna-routing]
labs: [cisco-troubleshooting]
tags: [routing, cisco-ios, ccna]
---
A router looks at the destination address of a packet and finds the best line in its routing table. No line fits? It drops the packet and tells the sender "destination unreachable". A router never floods.

## Where routes come from

- **Connected** (`C`): the subnet on an interface that is up. The router's own address on it is a **local** route (`L`), a /32.
- **Static** (`S`): somebody typed it.
- **Dynamic**: learned from other routers by a protocol such as OSPF (`O`), EIGRP (`D`), RIP (`R`), IS-IS (`i`) or BGP (`B`).

When an interface goes down, its connected route goes too, and so do static routes that use it.

## Read a line

```text
O     10.20.0.0/16 [110/3] via 10.1.12.2, 00:14:07, GigabitEthernet0/1
```

| Part | Meaning |
|---|---|
| `O` | learned from OSPF |
| `10.20.0.0/16` | where to |
| `110` | administrative distance |
| `3` | metric |
| `via 10.1.12.2` | next hop |
| `GigabitEthernet0/1` | out of this interface |

## Two different questions

People mix these up, and exam questions count on it.

**Which routes get into the table?** This is only about the *same* prefix from different places:

1. The lowest **administrative distance** wins: how much the router trusts the source.
2. Within one protocol, the lowest **metric** wins.
3. If both are equal, it installs both and shares the traffic (ECMP).

**Which line does a packet use?** The **longest match**: of all lines that fit, the one with the longest prefix. Distance and metric play no part any more.

## Administrative distance

| Source | Distance |
|---|---|
| Connected | 0 |
| Static | 1 |
| External BGP | 20 |
| EIGRP | 90 |
| OSPF | 110 |
| IS-IS | 115 |
| RIP | 120 |
| External EIGRP | 170 |
| Internal BGP | 200 |
| Never used | 255 |

## Metrics

| Protocol | Metric |
|---|---|
| RIP | number of routers on the way, at most 15 |
| OSPF | cost, from the bandwidth of each link |
| EIGRP | bandwidth and delay |
| BGP | a list of attributes, such as the AS path |

You can only compare metrics within one protocol. An OSPF cost of 20 is not better or worse than 2 hops in RIP.

## A worked example

```text
O     10.0.0.0/8 [110/20] via 192.168.1.1
D     10.40.0.0/16 [90/3072] via 192.168.1.2
O     10.40.12.0/24 [110/30] via 192.168.1.3
S     10.40.12.32/28 [1/0] via 192.168.1.4
```

A packet for `10.40.12.45`: all four fit. The /28 runs from .32 to .47, so 45 is inside. It is the longest, so the packet goes to 192.168.1.4.

A packet for `10.40.12.50`: 50 is outside the /28. The /24 is now the longest, so it goes to 192.168.1.3. The EIGRP route has a better distance, but that doesn't matter here.

## The default route

`0.0.0.0/0` fits every address, and it is the shortest prefix there is. So it is used only when nothing else fits. The table marks it with `*`, and shows it as the **gateway of last resort**.

## Kinds of routing protocol

- **Inside one organization** (IGP): RIP, EIGRP, OSPF, IS-IS.
- **Between organizations** (EGP): BGP, which runs the internet.
- **Distance vector** (RIP, EIGRP): a router knows only what its neighbors tell it.
- **Link state** (OSPF, IS-IS): every router has a map of the whole area, and works out the best paths itself.

## Check yourself

:::answer A router hears about 10.5.0.0/16 from OSPF and from EIGRP. Which one is in the table?
The EIGRP route: 90 is lower than 110.
:::

:::answer It also hears 10.5.5.0/24 from RIP. Where does a packet to 10.5.5.9 go?
Along the RIP route. It is a different, longer prefix, so both routes are in the table and the /24 wins.
:::
