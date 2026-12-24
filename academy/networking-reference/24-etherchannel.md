---
title: EtherChannel
group: Switching
summary: Bundling links into one, LACP and PAgP modes, layer 2 and layer 3 bundles, and the reasons a bundle doesn't come up.
decks: [ccna-switching]
labs: [cisco-etherchannel]
tags: [switching, cisco-ios, ccna]
---
Connect two switches with four cables, and spanning tree blocks three. **EtherChannel** makes the four look like one link, a **port channel**. Spanning tree sees one port, all four carry traffic, and if a cable breaks, the others go on.

## The modes

| Mode | Protocol | What it does |
|---|---|---|
| `active` | LACP | asks the other side |
| `passive` | LACP | waits to be asked |
| `desirable` | PAgP | asks the other side |
| `auto` | PAgP | waits to be asked |
| `on` | none | bundles without asking |

**LACP** is the open standard (802.3ad, now 802.1AX), so it works with every brand. **PAgP** is Cisco's own.

Which pairs form a bundle:

| Side A | Side B | Bundle? |
|---|---|---|
| active | active | yes |
| active | passive | yes |
| passive | passive | no, both wait |
| desirable | desirable | yes |
| desirable | auto | yes |
| auto | auto | no, both wait |
| on | on | yes |
| on | anything else | no |
| an LACP mode | a PAgP mode | no |

Up to 8 links can be active. LACP can hold 8 more in reserve.

> [!TIP]
> Use `active` on both sides. With `on`, a mistake at one end isn't noticed and can cause a loop.

## A trunk over a bundle

```text
SW1(config)# interface range g1/0/23 - 24
SW1(config-if-range)# shutdown
SW1(config-if-range)# channel-group 1 mode active
SW1(config-if-range)# exit
SW1(config)# interface port-channel 1
SW1(config-if)# switchport mode trunk
SW1(config-if)# switchport trunk allowed vlan 10,20
SW1(config-if)# exit
SW1(config)# interface range g1/0/23 - 24
SW1(config-if-range)# no shutdown
```

Shutting the ports first avoids a half-built bundle. After that, make changes on the **port channel**. Its ports copy them.

## A routed bundle

Between two layer 3 switches, the bundle can have an IP address:

```text
SW1(config)# interface range g1/0/21 - 22
SW1(config-if-range)# no switchport
SW1(config-if-range)# channel-group 2 mode active
SW1(config-if-range)# exit
SW1(config)# interface port-channel 2
SW1(config-if)# ip address 10.100.1.1 255.255.255.252
```

`no switchport` comes before `channel-group`, so that the port channel is made as a layer 3 one.

## Is it up?

```text
SW1# show etherchannel summary
Group  Port-channel  Protocol    Ports
------+-------------+-----------+-----------------------------
1      Po1(SU)         LACP      Gi1/0/23(P) Gi1/0/24(P)
2      Po2(RU)         LACP      Gi1/0/21(P) Gi1/0/22(P)
```

| Flag | Meaning |
|---|---|
| `S` | layer 2 |
| `R` | layer 3 |
| `U` | in use |
| `D` | down |
| `P` | this port is in the bundle |
| `s` | suspended: its settings don't match |
| `I` | stand-alone: it works, but outside the bundle |

You want `SU` or `RU`, with `P` on every port.

## When it doesn't come up

All ports in the bundle need the same:

1. speed and duplex
2. mode, access or trunk
3. access VLAN, or native and allowed VLANs

And the two sides need modes that fit together. All the cables must end at the same switch, or at a stack that acts as one.

## One conversation, one cable

A bundle of four 1 Gbps links isn't one link of 4 Gbps. The switch picks a cable for each conversation from its addresses, so one file copy never goes faster than 1 Gbps. Many conversations together use all four. `show etherchannel load-balance` shows what it looks at.

## Check yourself

:::answer Both sides are set to passive. What do you see?
No bundle. Set at least one side to active.
:::

:::answer One port shows (s). What do you do?
Compare its settings with the others, usually the VLANs or the speed. Fix the difference, and it joins.
:::
