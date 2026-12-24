---
title: Static routes
group: Routing
summary: Network, host, default and floating static routes, the next hop or the interface, and why traffic needs a way back.
decks: [ccna-routing, ccna-labs]
labs: [cisco-static-routes, cisco-troubleshooting]
tags: [routing, cisco-ios, ccna]
---
A static route is a line that you type into the routing table. It is right for small networks, for a site with one way out, and as a backup. It doesn't notice a failure further away.

## The command

```text
R1(config)# ip route 10.2.0.0 255.255.0.0 10.1.12.2
```

"To reach 10.2.0.0/16, give the packet to 10.1.12.2." The next hop is the address of the *neighbor*, on a subnet that you share with it.

| Kind | Example | For |
|---|---|---|
| Network route | `ip route 10.2.0.0 255.255.0.0 10.1.12.2` | one subnet or a range |
| Host route | `ip route 10.2.9.9 255.255.255.255 10.1.12.2` | one address |
| Default route | `ip route 0.0.0.0 0.0.0.0 203.0.113.1` | everything else |
| Floating route | `ip route 10.2.0.0 255.255.0.0 10.1.13.3 130` | a backup |

## Next hop or interface?

You can name the next hop, the interface, or both:

```text
R1(config)# ip route 10.2.0.0 255.255.0.0 g0/1 10.1.12.2
```

Use the interface alone only on a link between exactly two routers, such as a serial link. On Ethernet the router would send an ARP request for every single destination.

A static route is in the table only while its next hop is reachable, or its interface is up.

## A floating route

The number at the end is the administrative distance. The main route comes from OSPF, with 110. The backup has 130, so it stays out of the table. When OSPF loses its route, the backup appears.

If the main route is static too, its distance is 1, so a backup with 5 is enough.

> [!PITFALL]
> A floating route isn't in `show ip route` while the main one works. That is right. Look for it in `show running-config | include ip route`.

## There and back

A route is one way. If R1 knows the way to R2's network, but R2 doesn't know the way back, the ping still fails. When you set up static routes, configure **both** sides, then test:

```text
R1# show ip route static
R1# ping 10.2.0.1 source 10.1.0.1
R1# traceroute 10.2.0.1
```

Without `source`, the ping comes from the address on the link between the routers. That may work while your users' network still has no way back.

## Find the fault

1. `show ip interface brief`: is the interface up and up?
2. `show ip route`: is the route there? If not, the next hop is probably wrong.
3. `traceroute`: the last router that answers is where to look next.
4. On that router, check the route onward *and* the route back.

`show cdp neighbors detail` tells you a Cisco neighbor's address, so you don't have to guess the next hop.

## Check yourself

:::answer "Gateway of last resort is not set." What does that mean?
There is no default route. Packets to a network that isn't in the table are dropped.
:::

:::answer Your backup route is in the table, and the OSPF route isn't, though OSPF works. Why?
Its distance is lower than 110. Perhaps nobody typed one, so it is 1.
:::
