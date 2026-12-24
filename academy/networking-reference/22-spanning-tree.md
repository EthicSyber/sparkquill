---
title: Spanning tree
group: Switching
summary: Why loops are dangerous, how switches elect the root and choose port roles, Rapid PVST+, and a worked example.
decks: [ccna-switching]
labs: [cisco-spanning-tree]
tags: [switching, cisco-ios, stp, ccna]
---
Two cables between switches are good: one can fail. But Ethernet frames have no lifetime. In a loop, a broadcast goes round forever and every switch copies it again. This **broadcast storm** stops a network within seconds.

**Spanning tree** (STP) keeps the extra cables and blocks just enough ports to leave no loop. When a link fails, it opens a blocked port.

## Four steps

1. **One root switch** per VLAN: the lowest bridge ID.
2. **One root port** on every other switch: its best way to the root.
3. **One designated port** on every link: the end that is closer to the root.
4. **Everything else blocks.**

### Step 1: the root

A **bridge ID** is a priority plus a MAC address. The lowest priority wins, and on a tie the lowest MAC address.

On Cisco switches the default priority is 32768, and the VLAN number is added to it. For VLAN 10 you see 32778. You can only set it in steps of 4096.

With every switch on the default, the lowest MAC address wins, which is often the oldest switch. So choose the root yourself:

```text
SW1(config)# spanning-tree vlan 10 root primary
SW2(config)# spanning-tree vlan 10 root secondary
```

`root primary` sets 24576, or goes 4096 below the current root if that is needed. `root secondary` sets 28672. You can also write the number: `spanning-tree vlan 10 priority 4096`.

### Step 2: the root ports

Each link has a cost, and the lowest total to the root wins:

| Speed | Short cost | Long cost |
|---|---|---|
| 10 Mbps | 100 | 2,000,000 |
| 100 Mbps | 19 | 200,000 |
| 1 Gbps | 4 | 20,000 |
| 10 Gbps | 2 | 2,000 |

On a tie, compare in this order: the neighbor with the lowest bridge ID, then the neighbor's lowest port priority and number.

### Step 3: the designated ports

On every link, the switch with the lowest cost to the root gets the designated port. On a tie, the lowest bridge ID wins. All ports of the root are designated.

## A worked example

Three switches in a triangle, all links 1 Gbps, all on the default priority. The MAC addresses end in A for SW1, B for SW2 and C for SW3.

1. SW1 has the lowest MAC address, so it is the root. Both of its ports are designated.
2. SW2 reaches SW1 directly for 4, or through SW3 for 8. The direct port is its root port. SW3 does the same.
3. On the link between SW2 and SW3, both are 4 away from the root. SW2 has the lower bridge ID, so its end is designated.
4. SW3's end of that link has no role left. It blocks.

## The versions

| Name | Standard | Trees | Speed after a failure |
|---|---|---|---|
| STP | 802.1D | one for all VLANs | up to 50 seconds |
| PVST+ | Cisco | one per VLAN | up to 50 seconds |
| RSTP | 802.1w | one for all VLANs | usually under a few seconds |
| Rapid PVST+ | Cisco | one per VLAN | usually under a few seconds |
| MST | 802.1s | one per group of VLANs | usually under a few seconds |

One tree per VLAN has a use: make SW1 the root for half the VLANs and SW2 for the rest, and both uplinks carry traffic.

```text
SW1(config)# spanning-tree mode rapid-pvst
```

> [!NOTE]
> Older switches start with PVST+. Many newer ones, such as the Catalyst 9000 series, start with Rapid PVST+. Check with `show spanning-tree summary`. Cisco's per-VLAN versions also work with other brands: they share a common tree with them through VLAN 1. For many VLANs over mixed brands, MST is the cleaner choice.

## Port states

| 802.1D and PVST+ | RSTP and Rapid PVST+ | Learns addresses? | Forwards? |
|---|---|---|---|
| Blocking (up to 20 s) | Discarding | no | no |
| Listening (15 s) | Discarding | no | no |
| Learning (15 s) | Learning | yes | no |
| Forwarding | Forwarding | yes | yes |

Classic STP waits for timers: 20 + 15 + 15 = 50 seconds. Rapid STP asks its neighbor and gets an answer, so it doesn't wait.

Rapid STP also has two names for a blocked port. An **alternate** port is a second way to the root and takes over from the root port. A **backup** port is a second port on the same shared segment, which you will hardly ever see today.

Switches send **BPDUs** every 2 seconds. A blocked port still listens to them. That is how it notices when it is needed.

## Read the output

```text
SW3# show spanning-tree vlan 10
VLAN0010
  Spanning tree enabled protocol rstp
  Root ID    Priority    24586
             Address     0011.2233.000a
             Cost        4
             Port        1 (GigabitEthernet1/0/1)
  Bridge ID  Priority    32778  (priority 32768 sys-id-ext 10)
             Address     0011.2233.000c

Interface           Role Sts Cost      Prio.Nbr Type
------------------- ---- --- --------- -------- ----
Gi1/0/1             Root FWD 4         128.1    P2p
Gi1/0/2             Altn BLK 4         128.2    P2p
Gi1/0/5             Desg FWD 4         128.5    P2p Edge
```

- `protocol rstp` means Rapid PVST+. `ieee` means PVST+.
- The root shows `This bridge is the root`, and has no root port.
- 24586 is 24576 + 10: somebody chose this root with `root primary`.

## Check yourself

:::answer Can you set the priority to 5000?
No, only multiples of 4096: 4096, 8192, and so on. IOS refuses the rest and lists the allowed values.
:::

:::answer Two switches have two cables between them. Which one blocks, and on which side?
The root's ports are both designated. The other switch has the same cost on both, from the same neighbor, so the root's lowest port number decides. The cable on the root's higher port number blocks, on the side of the switch that isn't the root.
:::

:::answer Why does an EtherChannel help here?
Spanning tree sees the bundle as one port. Nothing blocks, and you use all the cables.
:::
