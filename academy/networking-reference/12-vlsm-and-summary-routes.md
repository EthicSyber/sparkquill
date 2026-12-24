---
title: VLSM and summary routes
group: Addressing
summary: Cutting one block into subnets of different sizes, largest first, and joining neighboring subnets into one short route.
decks: [ccna-subnetting, ccna-routing]
tags: [addressing, routing, ccna]
---
**VLSM** means variable length subnet masks: subnets of different sizes in one network. **Summarizing** is the reverse: describing several subnets with one shorter prefix.

## Why sizes differ

With a /24 everywhere, a link between two routers gets 254 host addresses and uses 2. With VLSM, each part gets what it needs:

| Where | Typical prefix | Hosts |
|---|---|---|
| Users in one VLAN | /24 | 254 |
| Servers | /26 | 62 |
| A small site | /28 | 14 |
| A link between two routers | /30 or /31 | 2 |

## The method: largest first

You have `192.168.50.0/24` and need subnets for 100, 50 and 25 hosts, plus one router link.

1. Sort by size, largest first.
2. Give each one the smallest block that fits.
3. Start each block where the last one ended.

| Need | Block | Prefix | Subnet | Ends at |
|---|---|---|---|---|
| 100 hosts | 128 | /25 | 192.168.50.0 | .127 |
| 50 hosts | 64 | /26 | 192.168.50.128 | .191 |
| 25 hosts | 32 | /27 | 192.168.50.192 | .223 |
| router link | 4 | /30 | 192.168.50.224 | .227 |

Addresses .228 to .255 stay free.

> [!PITFALL]
> A block must start at a multiple of its own size. A /26 can start at 0, 64, 128 or 192, never at 32. Working from large to small makes this happen by itself.

A routing protocol has to send the mask with every route for this to work. RIPv2, EIGRP, OSPF, IS-IS and BGP all do. The original RIP doesn't.

## Summary routes

One router has these four networks:

```text
10.1.4.0/24    third octet 000001 00
10.1.5.0/24    third octet 000001 01
10.1.6.0/24    third octet 000001 10
10.1.7.0/24    third octet 000001 11
```

The first 22 bits are the same in all four, so `10.1.4.0/22` describes them all. The quick way: four /24s are a block of 4, and 4 is a multiple of 4, so it fits. The prefix gets 2 bits shorter: /24 becomes /22.

A summary makes routing tables smaller. It also hides trouble: when 10.1.6.0/24 goes down and comes back, the other routers don't notice.

> [!PITFALL]
> Don't announce more than you have. `10.1.0.0/16` would also cover those four networks, and it would draw in traffic for 250 networks that are somewhere else.

## Automatic summaries

Old versions of EIGRP, and RIPv2 to this day, shorten a route to its class when it crosses into another major network. If two sites both use parts of `10.0.0.0/8`, both announce the same 10.0.0.0/8, and traffic goes to the wrong site. The fix is `no auto-summary`. OSPF never summarizes by itself. You set a summary by hand, on the router between two areas or at the edge of the network.

## Check yourself

:::answer What is the shortest single route for 172.16.8.0/24 to 172.16.15.0/24?
Eight networks are a block of 8, and 8 is a multiple of 8. Three bits shorter than /24 is **172.16.8.0/21**.
:::

:::answer Can 10.0.3.0/24 and 10.0.4.0/24 become one /23?
No. A /23 starts at an even number: 10.0.2.0/23 covers 2 and 3, and 10.0.4.0/23 covers 4 and 5.
:::
