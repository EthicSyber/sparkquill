---
title: Binary, hex and IPv4 addresses
group: Addressing
summary: Converting between decimal, binary and hexadecimal, what an IPv4 address and mask are made of, and the private and special ranges.
decks: [ccna-subnetting]
tags: [addressing, ccna]
---
An IPv4 address is 32 bits. We write it as four numbers, one for each group of 8 bits, called an **octet**. That is why each number runs from 0 to 255.

## The eight place values

| 128 | 64 | 32 | 16 | 8 | 4 | 2 | 1 |
|---|---|---|---|---|---|---|---|

**Binary to decimal**: add the values where there is a 1. `10101100` is 128 + 32 + 8 + 4 = **172**.

**Decimal to binary**: go from left to right. If the value fits, write 1 and subtract it. If not, write 0. For 172:

| Value | 128 | 64 | 32 | 16 | 8 | 4 | 2 | 1 |
|---|---|---|---|---|---|---|---|---|
| Fits? | yes, 44 left | no | yes, 12 left | no | yes, 4 left | yes, 0 left | no | no |
| Bit | 1 | 0 | 1 | 0 | 1 | 1 | 0 | 0 |

## Hexadecimal

Hex has sixteen digits: 0 to 9, then A (10) to F (15). One hex digit is exactly four bits, so split the octet in two halves:

`10101100` → `1010` and `1100` → 10 and 12 → **AC**

MAC addresses and IPv6 addresses are written in hex. To go from hex to decimal, multiply the first digit by 16 and add the second: AC is 10 × 16 + 12 = 172.

## The mask splits the address

A **subnet mask** is 32 bits too: ones first, then zeros, never mixed. The ones mark the **network** part and the zeros mark the **host** part. The **prefix length** counts the ones.

```text
Address  192.168.2.24    11000000.10101000.00000010.00011000
Mask     255.255.255.0   11111111.11111111.11111111.00000000   = /24
Network  192.168.2.0     the network part, with zeros for the host
```

Only nine values can appear in a mask:

| Ones in the octet | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| Decimal | 0 | 128 | 192 | 224 | 240 | 248 | 252 | 254 | 255 |

So /13 is 8 + 5 ones: `255.248.0.0`. And `255.255.252.0` is 8 + 8 + 6 = /22.

## What a host needs

1. An **IP address** of its own.
2. A **subnet mask**, to know which addresses are local.
3. A **default gateway**: the router's address in the same subnet, for everything that isn't local.
4. A **DNS server**, to turn names into addresses.

## Classes, and why they still matter

Before 1993 the first bits of an address fixed its mask. Networks no longer work that way, but the classes still turn up in questions and in how `show ip route` groups its lines.

| Class | First octet | First bits | Mask then |
|---|---|---|---|
| A | 1 to 126 | `0` | /8 |
| B | 128 to 191 | `10` | /16 |
| C | 192 to 223 | `110` | /24 |
| D | 224 to 239 | `1110` | multicast, no mask |
| E | 240 to 255 | `1111` | reserved |

## Ranges to know by heart

| Range | Use |
|---|---|
| `10.0.0.0/8` | private |
| `172.16.0.0/12` (172.16 to 172.31) | private |
| `192.168.0.0/16` | private |
| `127.0.0.0/8` | loopback, the host itself |
| `169.254.0.0/16` | link-local: the host asked DHCP and got no answer |
| `255.255.255.255` | broadcast to the local network |

Private addresses are free to use inside, but no router on the internet carries them.

## Check yourself

:::answer Write 240 in binary and in hex.
`11110000`, and F0.
:::

:::answer Is 172.32.5.1 a private address?
No. The private range stops at 172.31.255.255.
:::

:::answer A PC shows 169.254.10.7. What happened?
It asked for an address with DHCP and nobody answered, so it picked one itself. Look at the DHCP server, the VLAN and the relay.
:::
