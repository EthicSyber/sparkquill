---
title: VLANs and trunks
group: Switching
summary: Access ports, 802.1Q trunks, the native VLAN, allowed lists, DTP modes, VTP, and routing between VLANs.
decks: [ccna-switching]
labs: [cisco-vlans-and-trunks, cisco-router-on-a-stick]
tags: [switching, cisco-ios, vlan, ccna]
---
A **VLAN** splits one switch into several separate networks. Ports in different VLANs can't reach each other without a router, even on the same switch. One VLAN is normally one subnet.

## Access ports

An access port belongs to one VLAN and connects one device. Its frames carry no tag.

```text
SW1(config)# vlan 10
SW1(config-vlan)# name STAFF
SW1(config-vlan)# exit
SW1(config)# interface g1/0/5
SW1(config-if)# switchport mode access
SW1(config-if)# switchport access vlan 10
SW1(config-if)# switchport voice vlan 200
```

The last line is for an IP phone with a PC behind it. The phone tags its frames for VLAN 200, and the PC's frames stay untagged in VLAN 10.

## Trunks

A **trunk** carries many VLANs over one cable, usually between two switches. **802.1Q** adds a 4-byte tag with the VLAN number to each frame.

```text
SW1(config)# interface g1/0/24
SW1(config-if)# switchport mode trunk
SW1(config-if)# switchport trunk native vlan 999
SW1(config-if)# switchport trunk allowed vlan 10,20,200
SW1(config-if)# switchport nonegotiate
```

Some older switches also know Cisco's ISL tagging. They want `switchport trunk encapsulation dot1q` first.

- **Allowed VLANs**: a trunk carries all of them unless you list some. `switchport trunk allowed vlan 30` *replaces* the list. To keep the rest, write `switchport trunk allowed vlan add 30`.
- **Native VLAN**: the one VLAN that travels without a tag. It is VLAN 1 by default. Both ends must agree, or frames move from one VLAN into another. Use a VLAN with no devices in it.

> [!PITFALL]
> Forgetting `add` is a classic. The new VLAN works, and all the others stop.

For a VLAN to cross a trunk, it must exist on both switches, be allowed on the trunk, and not be blocked there by spanning tree. `show interfaces trunk` has one list for each of these.

## DTP: letting ports decide

Cisco switches can agree on a trunk by themselves, with **DTP**. It depends on both modes:

| | dynamic auto | dynamic desirable | trunk | access |
|---|---|---|---|---|
| **dynamic auto** | access | trunk | trunk | access |
| **dynamic desirable** | trunk | trunk | trunk | access |
| **trunk** | trunk | trunk | trunk | mismatch |
| **access** | access | access | mismatch | access |

*Auto* waits to be asked. *Desirable* asks. Two sides on auto both wait, so they stay access ports.

An attacker who speaks DTP can turn an access port into a trunk and reach every VLAN. So set the mode by hand on every port. `switchport mode access` stops DTP on that port, and trunks need `switchport nonegotiate`.

## VTP: copying the VLAN list

**VTP** copies the VLAN database from switch to switch over trunks, inside one VTP domain.

| Mode | Changes VLANs? | Takes over changes? | Passes them on? |
|---|---|---|---|
| Server (default) | yes | yes | yes |
| Client | no | yes | yes |
| Transparent | its own only | no | yes |
| Off | its own only | no | no |

Every change raises the **revision number**, and the highest number wins. That is the danger: connect an old switch from the same domain with a higher number, and its VLAN list replaces everyone's. Ports in a VLAN that disappears stop working.

To be safe, set a switch to transparent mode before you connect it, which also resets the number to 0. Many networks use transparent mode or off everywhere. VTP version 3 lets only one chosen server make changes.

## Between VLANs

Two VLANs need something that routes.

**On a layer 3 switch**, give each VLAN an interface of its own (an SVI):

```text
SW1(config)# ip routing
SW1(config)# interface vlan 10
SW1(config-if)# ip address 10.1.10.1 255.255.255.0
SW1(config-if)# no shutdown
```

**On a router with one cable** ("router on a stick"), give each VLAN a subinterface:

```text
R1(config)# interface g0/0.10
R1(config-subif)# encapsulation dot1q 10
R1(config-subif)# ip address 10.1.10.1 255.255.255.0
```

The hosts use that address as their default gateway. An SVI is only up when its VLAN exists and at least one port in it is up.

## Check yourself

:::answer Both ends of a link are "dynamic auto". What do you get?
An access link. Neither side asks for a trunk.
:::

:::answer Hosts in VLAN 20 on two switches can't reach each other, but VLAN 10 works. What do you check?
That VLAN 20 exists on both switches, and that both ends of the trunk allow it. `show interfaces trunk` shows both.
:::

:::answer You see "native VLAN mismatch" messages. Is it urgent?
Yes. Untagged frames from one VLAN arrive in another one. Set the same native VLAN on both ends.
:::
