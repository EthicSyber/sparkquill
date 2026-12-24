---
title: VPNs
group: Security
summary: Site-to-site and remote access VPNs, what IPsec protects and how, ESP and AH, GRE, and GRE over IPsec.
decks: [access-lists-and-vpns, ccna-security]
tags: [network-security, vpn, cisco-ios, ccna]
---
A **VPN** sends private traffic through a network you don't trust. The packets travel inside other packets, and are usually encrypted.

## Two kinds

| | Site-to-site | Remote access |
|---|---|---|
| Connects | two offices | one person and the office |
| Runs on | the routers or firewalls | software on the laptop |
| Users notice it | no | they sign in |
| Up | all the time | when needed |
| Usually built with | IPsec | TLS or IPsec |

## What IPsec protects

| Goal | Question | Done with |
|---|---|---|
| Confidentiality | can others read it? | AES |
| Integrity | was it changed? | SHA-2 |
| Authentication | is it really the other site? | a shared key, or certificates |
| Anti-replay | was it sent before? | a number in every packet |

DES, 3DES and MD5 still appear in old configurations and exam answers. Don't use them.

**Keys**: with **Diffie-Hellman**, both sides work out the same secret without ever sending it. **IKE** (today IKEv2) uses that to agree on everything, in two steps. First the two routers make a safe channel for themselves. Then they make the tunnel for your data.

## ESP and AH

| | ESP | AH |
|---|---|---|
| IP protocol number | 50 | 51 |
| Encrypts | yes | no |
| Checks integrity | yes | yes, with most of the outer IP header |
| Works through NAT | yes, inside UDP 4500 | no |

In practice it's always ESP.

- **Tunnel mode** packs the whole original packet, addresses too, into a new one. Site-to-site VPNs use this.
- **Transport mode** keeps the original IP header and protects only what follows.

## GRE

**GRE** is a simple tunnel: it packs almost anything into an IP packet (protocol 47). Cisco made it, and it is now an open standard (RFC 2784). It encrypts nothing.

Why use it, then? Plain IPsec with crypto maps carries only unicast. OSPF talks in multicast, so OSPF can't run through it. GRE carries multicast.

```text
R1(config)# interface tunnel 0
R1(config-if)# ip address 10.255.0.1 255.255.255.252
R1(config-if)# tunnel source g0/1
R1(config-if)# tunnel destination 203.0.113.2
```

## GRE over IPsec

Use both: GRE carries the routing protocol, and IPsec encrypts the GRE packet.

```text
[ new IP header | ESP | [ GRE | [ original packet ] ] ]
```

To IPsec, a GRE packet is one ordinary unicast packet, whatever is inside.

Newer designs use a **virtual tunnel interface** (VTI): an IPsec tunnel that acts like an interface and carries multicast itself, without GRE.

> [!PITFALL]
> Every extra header takes space. Large packets no longer fit and get lost, while a ping still works. The usual fix on the tunnel is `ip mtu 1400` and `ip tcp adjust-mss 1360`.

## Check yourself

:::answer OSPF neighbors don't come up over a plain IPsec VPN with crypto maps. Why?
OSPF Hellos are multicast. Use GRE over IPsec, or a VTI.
:::

:::answer Is a GRE tunnel safe across the internet?
No, anyone on the way can read it. Put IPsec around it.
:::
