---
title: How OSPF works
group: Routing
summary: Link-state advertisements and the shared map, neighbor states, what must match, the designated router, cost and areas.
decks: [ccna-routing]
labs: [cisco-ospf-single-area]
tags: [routing, ospf, ccna]
---
With OSPF, routers don't tell each other "I know a way". Each one describes its own links, and passes on everyone else's description. In the end all routers in an area have the same map, and each works out its own best paths from it.

- A description is a **link-state advertisement** (LSA).
- The map is the **link-state database** (LSDB). It is identical on every router in the area.
- The calculation is **shortest path first** (SPF), also called Dijkstra's algorithm.

OSPFv2 is for IPv4 and OSPFv3 for IPv6. OSPF runs directly on IP as protocol 89, without TCP or UDP. It is an open standard with an administrative distance of 110.

## From strangers to neighbors

Routers find each other with **Hello** packets, sent to `224.0.0.5`.

| State | What it means |
|---|---|
| Down | no Hello heard yet |
| Init | I hear you, but your Hello doesn't name me |
| 2-Way | we hear each other |
| ExStart | who leads the exchange? The higher router ID |
| Exchange | we swap a list of what we have (DBD packets) |
| Loading | we ask for what's missing (LSR) and send it (LSU) |
| **Full** | our maps are the same |

**Full** is what you want. **2-Way** is fine too, between two routers that are neither DR nor BDR.

The five packet types are Hello, DBD (database description), LSR (request), LSU (update) and LSAck (acknowledgment).

## What must match

| Must be the same | If not |
|---|---|
| area | no neighbors |
| subnet and mask | no neighbors on Ethernet |
| Hello and dead timers (10 and 40 seconds on Ethernet) | no neighbors |
| authentication | no neighbors |
| area type, such as stub | no neighbors |
| MTU | stuck in ExStart or Exchange |

The router ID must be **different** on every router. The process number, as in `router ospf 1`, may differ: it only has a meaning inside the router.

## The designated router

With ten routers on one switch, each pair would have to swap maps: 10 × 9 ÷ 2 = 45 exchanges. So on Ethernet they elect a **designated router** (DR) and a **backup** (BDR), and everyone swaps only with those two.

- Highest **priority** on the interface wins. The default is 1, and 0 means "never".
- On a tie, the highest **router ID** wins.
- The rest are called DROTHER. They write to the DR and BDR at `224.0.0.6`, and the DR tells everyone at `224.0.0.5`.

> [!PITFALL]
> The election doesn't start again when a better router arrives. The DR stays the DR until it goes away. To move it, restart OSPF on the current DR with `clear ip ospf process`. This interrupts routing for a moment.

A link between exactly two routers needs no DR. Set the network type to point-to-point, and they skip the election.

| Network type | Hello and dead | DR? | Finds neighbors itself? |
|---|---|---|---|
| Broadcast (Ethernet) | 10 and 40 | yes | yes |
| Point-to-point (serial) | 10 and 40 | no | yes |
| Non-broadcast | 30 and 120 | yes | no |
| Point-to-multipoint | 30 and 120 | no | yes |

## The router ID

It looks like an IP address, but it is only a name. OSPF takes the first of these that exists:

1. the `router-id` you set
2. the highest IP address on a loopback interface that is up
3. the highest IP address on another interface that is up

Set it yourself. Otherwise it can change after a restart.

## Cost

The metric is the sum of the costs of the links on the way out to the network:

**cost = reference bandwidth ÷ interface bandwidth**, and never less than 1.

The default reference is 100 Mbps. That comes from a time when this was fast:

| Interface | Cost at 100 Mbps | Cost at 100,000 Mbps |
|---|---|---|
| 10 Mbps | 10 | 10,000 |
| 100 Mbps | 1 | 1,000 |
| 1 Gbps | 1 | 100 |
| 10 Gbps | 1 | 10 |

With the default, OSPF can't tell 100 Mbps from 10 Gbps. So raise the reference, to the same value on **every** router.

## Areas

A small network has one area, **area 0**. In a big one, every change makes every router calculate again, so you split it. All other areas connect to area 0, the **backbone**.

| Name | What it is |
|---|---|
| Internal router | all interfaces in one area |
| Backbone router | at least one interface in area 0 |
| Area border router (ABR) | in area 0 and another area |
| Boundary router (ASBR) | brings in routes from outside OSPF |

In the routing table, `O` is a route in your area, `O IA` comes from another area, and `O E2` from outside. The cost of an E2 route doesn't grow on its way through the network.

## Check yourself

:::answer Two neighbors stay in ExStart. What do you look at?
The MTU on both ends of the link.
:::

:::answer A route crosses links with costs 10, 10 and 1. What is its metric?
21, the sum.
:::

:::answer The DR has priority 1. You add a router with priority 200. Who is DR now?
Still the old one. The new router can only win the next election.
:::
