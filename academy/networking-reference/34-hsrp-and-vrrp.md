---
title: HSRP and VRRP
group: Routing
summary: Two routers that share one gateway address, who is active and why, and how to read show standby brief and show vrrp brief.
decks: [ccna-routing]
labs: [cisco-gateway-redundancy]
tags: [routing, cisco-ios, hsrp, vrrp, ccna]
---
A PC knows one default gateway. When that router dies, the PC is cut off, even if a second router stands right next to it.

So two routers share an extra address, the **virtual IP**. The PCs use that one as gateway. One router answers for it, and the other waits. This is called **first-hop redundancy**.

| | HSRP | VRRP |
|---|---|---|
| Whose | Cisco | open standard |
| The router that works | **active** | **master** (newer texts say active) |
| The one that waits | **standby** | **backup** |
| More routers | listen | all of them are backups |
| Default priority | 100 | 100 |
| Takes the job back after a failure | only with `preempt` | yes, by default |
| Hello every | 3 seconds | 1 second |
| Takes over after | 10 seconds | a bit more than 3 seconds |
| Sent to | 224.0.0.2 (version 1), 224.0.0.102 (version 2) | 224.0.0.18 |

## The virtual MAC address

The virtual IP comes with a **virtual MAC address**. It stays the same when the other router takes over, so the PCs notice nothing and don't need a new ARP request. The new router sends one frame from that address, and the switches learn the new port.

The end is the group number in hex. For group 10:

| Protocol | Virtual MAC |
|---|---|
| HSRP version 1 | 0000.0c07.ac**0a** |
| HSRP version 2 | 0000.0c9f.f**00a** |
| VRRP for IPv4 | 0000.5e00.01**0a** |

`arp -a` on a PC shows the MAC address of its gateway. So you can tell from there which protocol is in use.

## Who becomes active?

1. The highest **priority** wins.
2. On a tie, the highest IP address on that interface wins.
3. In HSRP, a router that is already active **stays** active, even if a better one arrives. Only a better router with `preempt` takes over.

VRRP has one special case. If the virtual IP is the real address of one router, that router owns it and always has priority 255.

## HSRP, set up

Users are in 192.168.10.0/24. R1 has .2, R2 has .3, and the PCs use .1.

```text
R1(config)# interface g0/0
R1(config-if)# ip address 192.168.10.2 255.255.255.0
R1(config-if)# standby version 2
R1(config-if)# standby 10 ip 192.168.10.1
R1(config-if)# standby 10 priority 110
R1(config-if)# standby 10 preempt
```

R2 gets its own address, the same version, group and virtual IP, and keeps the priority of 100.

Version 1 is the default. It allows groups 0 to 255, and version 2 allows 0 to 4095. The two versions don't understand each other.

## VRRP, set up

```text
R1(config)# interface g0/1
R1(config-if)# ip address 192.168.20.2 255.255.255.0
R1(config-if)# vrrp 20 ip 192.168.20.1
R1(config-if)# vrrp 20 priority 110
```

VRRP version 3, on current IOS XE, also does IPv6 and is written a little differently:

```text
R1(config)# fhrp version vrrp v3
R1(config)# interface g0/1
R1(config-if)# vrrp 20 address-family ipv4
R1(config-if-vrrp)# address 192.168.20.1 primary
R1(config-if-vrrp)# priority 110
```

## Watch the way out

R1 is active, but its link to the internet fails. The PCs still send everything to R1, which has nowhere to go. **Tracking** solves this:

```text
R1(config)# track 1 interface g0/2 line-protocol
R1(config)# interface g0/0
R1(config-if)# standby 10 track 1 decrement 20
```

When g0/2, the way to the internet, goes down, R1's priority drops from 110 to 90. R2 has 100 and takes over.

> [!PITFALL]
> R2 needs `standby 10 preempt` for this. R1 is still alive and still active, so without preempt R2 leaves it in place. Without a number, the decrement is only 10. Then both have 100, and R2 doesn't win.

## Read the status

The CCNA topic is exactly this: reading the output and saying which router does what.

```text
R1# show standby brief
                     P indicates configured to preempt.
                     |
Interface   Grp  Pri P State   Active          Standby         Virtual IP
Gi0/0       10   110 P Active  local           192.168.10.3    192.168.10.1
```

- **local** means this router. R1 is active, and 192.168.10.3 waits.
- **P** means that preempt is set.
- On R2 the same line says `Standby`, with 192.168.10.2 under Active and `local` under Standby.

| HSRP state | Meaning |
|---|---|
| Initial | not running, usually because the interface is down |
| Learn | the virtual IP isn't known yet |
| Listen | hears the others, and is neither active nor standby |
| Speak | sends hellos and takes part in the election |
| **Standby** | next in line |
| **Active** | forwards the packets |

```text
R1# show vrrp brief
Interface          Grp Pri Time  Own Pre State   Master addr     Group addr
Gi0/1              20  110 3570       Y  Master  192.168.20.2    192.168.20.1
```

*Own* is marked if the router owns the address, *Pre* is preempt, and *Time* is how long a backup waits for the master, in milliseconds. *Group addr* is the virtual IP.

## What went wrong?

| You see | Usual cause |
|---|---|
| **Active on both** routers | they don't hear each other's hellos: VLAN missing on a trunk, an access list, different versions or groups |
| Standby is `unknown` | the other router is down, or its hellos don't arrive |
| State `Init` | the interface is down |
| The wrong router is active | priority, or `preempt` is missing |
| It changes all the time | a link that goes up and down, or a very busy router |
| Everything looks right, but one PC fails | its gateway is a router's real address and not the virtual one |

> [!TIP]
> Make the active router and the spanning tree root of a VLAN the same switch. Otherwise the frames take a detour through the other one.

**GLBP** is a third protocol, from Cisco. It lets several routers forward at the same time.

## Check yourself

:::answer R1 has priority 110 and R2 has 100. R1 restarts and comes back, but R2 stays active. Why?
R1 has no `standby 10 preempt`. HSRP doesn't take the job back by default.
:::

:::answer Both routers say Active for group 10. Can the hosts still work?
Perhaps, but not reliably: both answer for the same address, and the switches see its MAC address on two ports. Find out why the hellos don't arrive.
:::

:::answer Which router forwards for a host that uses 192.168.10.1, when R2 shows "Standby" and "192.168.10.2" under Active?
The router with 192.168.10.2.
:::
