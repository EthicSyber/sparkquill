---
title: How switches forward frames
group: Switching
summary: Learning MAC addresses, forwarding and flooding, collision and broadcast domains, ARP, and what changes in a packet on its way.
decks: [ccna-switching]
labs: [cisco-ios-basics]
tags: [switching, cisco-ios, ccna]
---
A switch connects devices in one local network. It looks at the **MAC addresses** in each frame, and never at the IP addresses.

## Learn from the source, forward by the destination

For every frame that comes in, a switch does two things:

1. **Learn.** It reads the *source* MAC address and writes it in its MAC address table with the port and the VLAN.
2. **Forward.** It looks up the *destination* MAC address in the same table.

| Destination | What the switch does |
|---|---|
| in the table | sends the frame out of that one port |
| not in the table (unknown unicast) | **floods** it: out of every port in the VLAN, except the one it came in on |
| `ffff.ffff.ffff` (broadcast) | floods it |
| a multicast group | floods it, unless IGMP snooping knows who listens |
| on the port it came in on | drops it (filtering) |

An entry leaves the table after **300 seconds** without a frame from that address. It also goes when the port goes down. If a device moves, its first frame on the new port updates the entry.

Switches don't send each other their tables. Each one learns only from the frames that pass through it.

```text
SW1# show mac address-table dynamic
Vlan    Mac Address       Type        Ports
----    -----------       --------    -----
  10    0050.7966.6801    DYNAMIC     Gi1/0/1
  10    0050.7966.6802    DYNAMIC     Gi1/0/2
  10    0050.7966.6803    DYNAMIC     Gi1/0/24
```

> [!TIP]
> Many addresses on one port means that another switch is behind it.

## Two kinds of domain

- In a **collision domain**, two devices that send at the same time destroy each other's frames.
- In a **broadcast domain**, every device receives every broadcast.

| Device | Collision domains | Broadcast domains |
|---|---|---|
| Hub | one for all ports | one |
| Switch | one per port | one per VLAN |
| Router | one per interface | one per interface |

A hub repeats every signal out of all other ports, so its devices must take turns (**half duplex**). They use CSMA/CD: listen first, and after a collision wait for a random time. On a switch port in **full duplex**, both sides send at once and collisions can't happen.

If one end is full duplex and the other half, the link works but is slow under load. Look for late collisions and CRC errors in `show interfaces`.

Most switches **store and forward**: they take in the whole frame and check its checksum (FCS) before they pass it on. A damaged frame goes no further.

## ARP: from IP address to MAC address

A host knows the IP address it wants, but a frame needs a MAC address. So it asks everyone with ARP: "Who has 10.1.10.7?" The request is a broadcast. The owner answers with a unicast, and the host remembers the answer.

If the destination is in another subnet, the host asks for the MAC address of its **default gateway** instead.

## What changes on the way

A PC (10.1.10.25) opens a page on a server (198.51.100.8) behind two routers:

| Part | From the PC to R1 | From R1 to R2 | From R2 to the server |
|---|---|---|---|
| Source IP | 10.1.10.25 | the same | the same |
| Destination IP | 198.51.100.8 | the same | the same |
| Source MAC | the PC | R1 | R2 |
| Destination MAC | R1 | R2 | the server |

**IP addresses stay, MAC addresses change at every router.** A switch changes neither. (NAT is the exception: a router that does NAT rewrites the IP address too.)

The names for each layer's data: a **segment** (TCP) sits in a **packet** (IP), which sits in a **frame** (Ethernet).

## Check yourself

:::answer A switch was just turned on. PC1 sends a unicast frame to PC3. Who receives it?
Every device in the VLAN except PC1. The switch doesn't know PC3's port yet, so it floods. It learns PC3's port from the answer.
:::

:::answer A 24-port switch has three VLANs in use. How many broadcast domains is that?
Three, one per VLAN. It has up to 24 collision domains.
:::
