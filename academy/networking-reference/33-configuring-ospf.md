---
title: Configuring OSPF
group: Routing
summary: Turning on single-area OSPF, wildcard masks, passive interfaces, a default route for everyone, cost, and finding faults.
decks: [ccna-routing]
labs: [cisco-ospf-single-area]
tags: [routing, cisco-ios, ospf, ccna]
---
## A complete example

R1 has users on G0/0 (10.1.10.0/24) and a link to R2 on G0/1 (10.0.12.0/30).

```text
R1(config)# router ospf 1
R1(config-router)# router-id 1.1.1.1
R1(config-router)# auto-cost reference-bandwidth 100000
R1(config-router)# passive-interface g0/0
R1(config-router)# exit
R1(config)# interface g0/0
R1(config-if)# ip ospf 1 area 0
R1(config-if)# exit
R1(config)# interface g0/1
R1(config-if)# ip ospf 1 area 0
R1(config-if)# ip ospf network point-to-point
```

Do the same on R2 with router ID 2.2.2.2. After a few seconds the log says that the neighbor went to FULL.

If OSPF was already running, a new router ID is only used after `clear ip ospf process`.

## The other way: network statements

Many configurations turn OSPF on like this:

```text
R1(config)# router ospf 1
R1(config-router)# network 10.1.10.0 0.0.0.255 area 0
R1(config-router)# network 10.0.12.0 0.0.0.3 area 0
```

The second value is a **wildcard mask**, a subnet mask turned around: 255.255.255.255 minus the mask. For /30: 255.255.255.255 − 255.255.255.252 = `0.0.0.3`.

> [!NOTE]
> The statement doesn't announce the network you type. It means: "turn OSPF on for every interface whose *own address* is in this range". OSPF then announces the subnet of that interface.

`network 10.1.10.1 0.0.0.0 area 0` picks exactly one interface. `network 0.0.0.0 255.255.255.255 area 0` picks all of them, which is quick, and usually more than you want.

## Passive interfaces

Users don't need Hello packets, and nobody on their network should be able to become a neighbor. A **passive** interface sends no Hellos and makes no neighbors, but its subnet is still announced.

It is safer to make everything passive, and open only the links to routers:

```text
R1(config-router)# passive-interface default
R1(config-router)# no passive-interface g0/1
```

## One default route for everyone

The router with the internet connection has a static default route. It can tell the others:

```text
R1(config)# ip route 0.0.0.0 0.0.0.0 203.0.113.1
R1(config)# router ospf 1
R1(config-router)# default-information originate
```

The other routers then show `O*E2 0.0.0.0/0`. This only works while R1 itself has a default route. The word `always` at the end removes that condition.

## Change the cost of one link

```text
R1(config-if)# ip ospf cost 45
```

This beats the calculated value. Costs count in the direction out of the interface, so set both ends.

## Check it

```text
R1# show ip ospf neighbor
Neighbor ID     Pri   State           Dead Time   Address         Interface
2.2.2.2           0   FULL/  -        00:00:35    10.0.12.2       GigabitEthernet0/1
```

The dash means that there is no DR on this link, because it is point-to-point. On normal Ethernet you see `FULL/DR`, `FULL/BDR` or `2WAY/DROTHER`.

| Command | Shows |
|---|---|
| `show ip ospf interface brief` | area, cost and number of neighbors of each interface |
| `show ip ospf interface g0/1` | timers, network type, passive or not |
| `show ip protocols` | router ID, networks, passive interfaces |
| `show ip route ospf` | only OSPF routes |
| `show ip ospf database` | the map |

## No neighbor? Check in this order

1. Can the two routers ping each other? If not, it isn't an OSPF problem yet.
2. Is OSPF on at both interfaces? `show ip ospf interface brief`.
3. Is one of them passive? `show ip protocols`.
4. Same area, mask and timers? `show ip ospf interface g0/1` on both sides.
5. Different router IDs?
6. Is an access list blocking protocol 89?
7. Stuck in ExStart? Compare the MTU.

`debug ip ospf hello` shows mismatched timers and masks as they happen. Turn it off with `undebug all`.

## Check yourself

:::answer Which wildcard mask fits a /26?
`0.0.0.63`.
:::

:::answer The neighbor is up, but the users' network isn't in R2's table. What is likely?
OSPF isn't on at R1's user interface. Passive would be fine: a passive network is still announced.
:::

:::answer You set `default-information originate`, and nobody gets a default route. Why?
R1 has none of its own. Add the static default route, or the word `always`.
:::
