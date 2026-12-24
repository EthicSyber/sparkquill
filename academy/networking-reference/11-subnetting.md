---
title: Subnetting
group: Addressing
summary: Finding the network, the first and last host and the broadcast address in seconds, and picking a mask for a number of hosts or subnets.
decks: [ccna-subnetting]
tags: [addressing, subnetting, ccna]
---
Subnetting questions all use one idea: networks of the same size start at every multiple of the **block size**.

## The four-step method

Take `192.168.10.56/27`.

1. **Find the octet that matters.** It is the one where the mask is neither 255 nor 0. /27 is `255.255.255.224`, so it is the fourth.
2. **Find the block size**: 256 minus that mask value. 256 − 224 = **32**.
3. **Count up in blocks** until you pass the address: 0, 32, **64**. 56 is between 32 and 64, so the network is `192.168.10.32`.
4. **Fill in the rest.** The next network is .64, so the broadcast address is one less.

| | |
|---|---|
| Network | 192.168.10.32 |
| First host | 192.168.10.33 |
| Last host | 192.168.10.62 |
| Broadcast | 192.168.10.63 |

The network address and the broadcast address can't be given to a host.

## When the third octet matters

Take `10.4.77.200/20`. The mask is `255.255.240.0`, so the third octet matters, and the block is 256 − 240 = 16. Count: 64, **80**. 77 is in the block that starts at 64.

- Network: `10.4.64.0`
- Broadcast: `10.4.79.255`. The octets after the one that matters are all 255.
- Hosts: `10.4.64.1` to `10.4.79.254`

> [!PITFALL]
> In a big subnet, `10.4.70.255` and `10.4.71.0` are ordinary host addresses. Only the ends of the whole block are special.

## The table to learn

| Prefix | Mask | Block | Addresses | Hosts |
|---|---|---|---|---|
| /24 | 255.255.255.0 | 256 | 256 | 254 |
| /25 | 255.255.255.128 | 128 | 128 | 126 |
| /26 | 255.255.255.192 | 64 | 64 | 62 |
| /27 | 255.255.255.224 | 32 | 32 | 30 |
| /28 | 255.255.255.240 | 16 | 16 | 14 |
| /29 | 255.255.255.248 | 8 | 8 | 6 |
| /30 | 255.255.255.252 | 4 | 4 | 2 |
| /31 | 255.255.255.254 | 2 | 2 | 2, only on a link between two routers |
| /32 | 255.255.255.255 | 1 | 1 | one single address |

The same mask values and block sizes repeat in the third octet for /17 to /24, and in the second for /9 to /16.

## Two formulas

- **Hosts** = 2 to the power of the host bits, minus 2. A /26 has 6 host bits: 64 − 2 = 62.
- **Subnets** = 2 to the power of the bits you add to the old prefix. Splitting a /16 into /22s adds 6 bits: 64 subnets.

## Pick a mask

**For a number of hosts**: find the smallest power of two that is at least the hosts plus 2. For 50 hosts you need 52, so 64 addresses, which is /26.

**For a number of subnets**: find the smallest power of two that is at least that many. To cut `10.0.0.0/8` into 4,000 subnets you need 4,096, which is 12 bits. 8 + 12 = /20.

> [!NOTE]
> 126 hosts fit in a /25, but 127 hosts don't. When the number is close to a power of two, do the "plus 2" on paper.

## Are two hosts in the same subnet?

Work out the network for both. `10.1.1.60/27` is in 10.1.1.32. `10.1.1.70/27` is in 10.1.1.64. They are in different subnets, so they need a router to talk, even on the same switch.

## Check yourself

:::answer What is the broadcast address of 172.16.50.0/23?
The block is 2 in the third octet, so the network runs from 172.16.50.0 to **172.16.51.255**.
:::

:::answer Which mask gives at least 500 hosts per subnet?
500 + 2 = 502, so 512 addresses: 9 host bits, /23, `255.255.254.0`.
:::

:::answer Can you give 192.168.1.96/27 to a server?
No. 96 is a multiple of 32, so it is the network address.
:::
