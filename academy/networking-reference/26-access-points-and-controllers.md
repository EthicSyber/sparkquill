---
title: Access points and controllers
group: Wireless
summary: Autonomous, lightweight and cloud-managed access points, CAPWAP, how an access point finds its controller, and its switch port.
decks: [wireless-networking, ccna-switching]
labs: [cisco-edge-ports]
tags: [networking, wireless, switching, cisco-ios, ccna]
---
One access point is easy to set up by hand. With two hundred, nobody wants to type the same Wi-Fi password two hundred times. So something central does it.

| Type | Where the settings are | Fits |
|---|---|---|
| **Autonomous** | on each AP | one or two APs |
| **Lightweight** | on a **wireless LAN controller** (WLC) | offices, campuses |
| **Cloud-managed** | on the vendor's website, such as the Meraki dashboard | many small sites |

The controller also picks channels and power for all APs together, and helps clients to **roam**: to move from one AP to the next without a new login. For that, SSID and security must be the same on both. The channels should differ.

## CAPWAP

A lightweight AP and its controller talk through a tunnel called **CAPWAP**:

| Tunnel | Port | Carries |
|---|---|---|
| Control | UDP 5246 | settings and status, always encrypted |
| Data | UDP 5247 | the clients' traffic |

Because of the tunnel, the AP and the controller can be in different subnets. A firewall between them must let both ports through.

## How an access point starts

1. It gets power, usually through the network cable (PoE), and an IP address from DHCP.
2. It looks for a controller.
3. It builds the encrypted tunnel and joins.
4. If its software differs from the controller's, it downloads the right version and restarts.
5. It gets its settings and offers the SSIDs.

How does it find the controller in step 2?

| Way | How |
|---|---|
| Broadcast | reaches only a controller in the same subnet |
| DHCP option 43 | the DHCP server sends the controller's address along |
| DNS | the AP looks up `CISCO-CAPWAP-CONTROLLER` in its own domain |
| Set by hand, or remembered | from an earlier connection |

> [!TIP]
> When an AP doesn't show up, follow the same order. Power? Address? Can it reach the controller? The AP's console shows at which step it stops.

## Where the clients' traffic goes

| Mode | Path of the traffic | Switch port |
|---|---|---|
| **Local** | through the tunnel to the controller | **access** port |
| **FlexConnect** with local switching | straight into the switch | **trunk** with the clients' VLANs |

In local mode the switch only sees the tunnel, so one VLAN is enough, no matter how many SSIDs there are. The VLANs appear at the controller, and *its* port is the trunk.

FlexConnect is for branch offices. The traffic to the printer next door doesn't go through the head office and back. If the link to the controller fails, clients that are connected can keep working.

Other modes serve no clients: **monitor** only listens, for example for foreign APs, and **sniffer** records frames for analysis. A **bridge** links two buildings by radio.

## The switch port

Local mode, with the APs in VLAN 50:

```text
SW1(config)# interface g1/0/10
SW1(config-if)# description AP-FLOOR-2
SW1(config-if)# switchport mode access
SW1(config-if)# switchport access vlan 50
SW1(config-if)# spanning-tree portfast
```

FlexConnect, with staff in VLAN 10 and guests in VLAN 20:

```text
SW1(config)# interface g1/0/11
SW1(config-if)# description AP-BRANCH
SW1(config-if)# switchport mode trunk
SW1(config-if)# switchport trunk native vlan 50
SW1(config-if)# switchport trunk allowed vlan 10,20,50
SW1(config-if)# spanning-tree portfast trunk
```

The AP itself sends without a tag, so its own VLAN is the native one.

`show power inline` tells you if the port gives power, and how much. An AP that gets too little may run with fewer radios.

## The controller's ports

| Port | For |
|---|---|
| Distribution ports | all normal traffic, as a trunk, often bundled |
| Service port | management outside the normal network |
| Console | the first setup, and when nothing else works |

You connect an SSID to a VLAN on the controller. If clients of one SSID get addresses from the wrong subnet, look there.

## Check yourself

:::answer An AP in local mode offers three SSIDs in three VLANs. Which VLANs must its switch port carry?
Only the AP's own. The clients' traffic is inside the tunnel.
:::

:::answer New APs in a branch get an address but never find the controller at the head office. What is likely missing?
Option 43 in the branch's DHCP pool, or the DNS name. A broadcast doesn't leave the subnet.
:::

:::answer After a change to FlexConnect, guests get no address, and staff are fine. What do you check?
Whether the trunk to the AP allows the guests' VLAN.
:::
