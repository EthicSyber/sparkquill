---
title: Securing switch ports
group: Security
summary: Unused ports, port security and its violation modes, DHCP snooping, dynamic ARP inspection and IP source guard.
decks: [ccna-security]
labs: [cisco-port-security]
tags: [switching, network-security, cisco-ios, ccna]
---
Anyone who can reach a wall socket is inside your network. These features limit what they can do there.

| Attack | How it works | Defense |
|---|---|---|
| MAC flooding | thousands of fake addresses fill the table, so the switch floods everything | port security |
| Rogue DHCP server | a fake server hands out the attacker as gateway | DHCP snooping |
| ARP spoofing | "I am the gateway", with the attacker's MAC address | dynamic ARP inspection |
| IP spoofing | using someone else's address | IP source guard |
| VLAN hopping | talking a port into being a trunk | access mode, no DTP, unused native VLAN |

## Unused ports

```text
SW1(config)# vlan 333
SW1(config-vlan)# name PARKING
SW1(config-vlan)# exit
SW1(config)# interface range g1/0/20 - 40
SW1(config-if-range)# switchport mode access
SW1(config-if-range)# switchport access vlan 333
SW1(config-if-range)# shutdown
```

VLAN 333 has no gateway, so a port that somebody opens by mistake still leads nowhere.

## Port security

It limits how many MAC addresses, or which ones, may use a port.

```text
SW1(config)# interface g1/0/2
SW1(config-if)# switchport mode access
SW1(config-if)# switchport port-security maximum 2
SW1(config-if)# switchport port-security mac-address sticky
SW1(config-if)# switchport port-security violation restrict
SW1(config-if)# switchport port-security
```

- The last line turns it on. Without it, the other lines do nothing.
- The port must be set to access or trunk by hand. IOS refuses a dynamic port.
- The default maximum is 1. A phone with a PC behind it needs more.
- **Sticky** writes the learned addresses into the running configuration. Save it, or they are gone after a restart.

What happens when an address too many shows up:

| Mode | Drops the frame | Log message and counter | Port goes down |
|---|---|---|---|
| `protect` | yes | no | no |
| `restrict` | yes | yes | no |
| `shutdown` (default) | yes | yes | yes, err-disabled |

To bring an err-disabled port back: remove the cause, then `shutdown` and `no shutdown`.

```text
SW1# show port-security interface g1/0/2
Port Security              : Enabled
Port Status                : Secure-up
Violation Mode             : Restrict
Maximum MAC Addresses      : 2
Total MAC Addresses        : 1
Sticky MAC Addresses       : 1
Security Violation Count   : 0
```

`Secure-shutdown` means that the port is err-disabled.

## DHCP snooping

The switch reads DHCP messages. Ports are **untrusted** until you say otherwise, and an Offer or Acknowledge that comes *in* on an untrusted port is dropped.

```text
SW1(config)# ip dhcp snooping
SW1(config)# ip dhcp snooping vlan 10,20
SW1(config)# interface g1/0/48
SW1(config-if)# ip dhcp snooping trust
SW1(config-if)# exit
SW1(config)# interface range g1/0/1 - 19
SW1(config-if-range)# ip dhcp snooping limit rate 10
```

You need both of the first two lines. Trust only the port that leads to the real server.

The switch also keeps a **binding table**: which MAC address got which IP address, on which port and VLAN. The next two features use it.

> [!NOTE]
> The switch adds "option 82" to the messages, and some servers drop those. If clients get no address after you turn snooping on, try `no ip dhcp snooping information option`.

## Dynamic ARP inspection

ARP believes everyone. DAI compares each ARP message on an untrusted port with the binding table and drops what doesn't match.

```text
SW1(config)# ip arp inspection vlan 10,20
SW1(config)# interface g1/0/48
SW1(config-if)# ip arp inspection trust
```

> [!PITFALL]
> A device with a fixed address isn't in the binding table, so DAI drops its ARP messages. Give it an ARP access list, or a static binding.

DHCP snooping trust and ARP inspection trust are two settings. A port to another switch normally needs both.

## IP source guard

DAI checks ARP only. IP source guard checks every packet on the port against the table:

```text
SW1(config)# interface g1/0/5
SW1(config-if)# ip verify source
```

This compares the IP address. `ip verify source port-security` compares the MAC address as well. On some newer models that is `ip verify source mac-check`.

## The order to turn them on

1. DHCP snooping, with the uplink trusted.
2. Wait until the clients have renewed, and look at `show ip dhcp snooping binding`.
3. ARP inspection, then IP source guard.

The other way round, the table is empty and you cut off everyone.

## Check yourself

:::answer Which violation mode drops frames, and tells nobody?
`protect`.
:::

:::answer You turned on snooping, and now no PC gets an address. What did you forget?
To trust the port towards the DHCP server.
:::
