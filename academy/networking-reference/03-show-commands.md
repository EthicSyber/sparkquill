---
title: The show commands
group: Start here
summary: Which show command answers which question, for interfaces, switching, routing and security, and what to look for in the output.
decks: [ccna-labs, network-connectivity]
labs: [cisco-neighbor-map, cisco-interface-faults]
tags: [device-management, cisco-ios, ccna]
---
Most exam questions with output, and most real faults, come down to knowing which `show` command answers the question. All of these run from `R1#`.

## The device and its interfaces

| Question | Command | Look for |
|---|---|---|
| Which model and software is it? | `show version` | the version, the uptime, a switch's base MAC address |
| Which interfaces are up, with which address? | `show ip interface brief` | the last two columns: `up` and `up` |
| Is the cable or the speed the problem? | `show interfaces g0/1` | errors, CRC, duplex, the two states |
| Which switch ports are down or disabled? | `show interfaces status` | `connected`, `notconnect`, `disabled`, `err-disabled` |
| Who is on the other end? | `show cdp neighbors` | local interface, platform, port ID |
| And what is its IP address? | `show cdp neighbors detail` | the address and software version |

The two states in `show ip interface brief` are the hardware (**Status**) and the link layer (**Protocol**):

| Status | Protocol | Usual reason |
|---|---|---|
| up | up | it works |
| administratively down | down | `shutdown` is on the interface |
| down | down | no cable, or the other end is off |
| up | down | the two ends disagree at layer 2 |

CDP is Cisco's own protocol and works at layer 2, so it still shows a neighbor when an IP address is wrong. LLDP is the open standard that does the same: `show lldp neighbors`.

## Switching

| Question | Command |
|---|---|
| Which port is this MAC address on? | `show mac address-table` |
| Which ports are in which VLAN? | `show vlan brief` |
| Which links are trunks, and what do they carry? | `show interfaces trunk` |
| How is one port set up, trunk or access? | `show interfaces g0/1 switchport` |
| Who is the root, and which ports block? | `show spanning-tree vlan 10` |
| Is the bundle up? | `show etherchannel summary` |

> [!PITFALL]
> A trunk port does not appear in `show vlan brief`. A port that is missing there may be a working trunk.

## Routing

| Question | Command |
|---|---|
| Where would this packet go? | `show ip route 10.1.5.9` |
| Which routes are there, and from whom? | `show ip route` |
| Which routing protocols run, and on which networks? | `show ip protocols` |
| Are my OSPF neighbors up? | `show ip ospf neighbor` |
| Which interfaces run OSPF, at what cost? | `show ip ospf interface brief` |
| Which addresses did DHCP hand out? | `show ip dhcp binding` |

## Security

| Question | Command |
|---|---|
| Why did port security shut the port? | `show port-security interface g0/5` |
| Which addresses did snooping learn? | `show ip dhcp snooping binding` |
| Is an access list matching anything? | `show access-lists` |
| Which list is on which interface? | `show ip interface g0/0` |
| Who is logged in? | `show users` |

## Check yourself

:::answer An interface is "administratively down". What fixes it?
`no shutdown` on that interface. The cable isn't the problem.
:::

:::answer A host can't reach its gateway. Which layer do you check first, and with what?
Start at the bottom. `show interfaces status` tells you if the port is connected and in which VLAN. Then `show mac address-table` tells you if the switch has heard the host.
:::
