---
title: Cables, fiber and interface faults
group: Switching
summary: Copper and fiber, transceivers that fit together, what the error counters say, duplex mismatches, and ports that shut themselves down.
decks: [network-connectivity, ccna-labs]
labs: [cisco-interface-faults]
tags: [switching, troubleshooting, cisco-ios, ccna]
---
A bad cable looks like a slow server, a broken application, or bad luck. The switch knows better: it counts every damaged frame.

## Copper

Twisted pair carries Ethernet for up to **100 meters**, patch cords included. After that you need a switch in between, or fiber.

| Cable | Good for |
|---|---|
| Cat 5e | 1 Gbps |
| Cat 6 | 1 Gbps, and 10 Gbps over shorter runs (about 55 m) |
| Cat 6A | 10 Gbps over 100 m |

Copper can also carry power (**PoE**) for phones, cameras and access points.

A **straight-through** cable has the same order of wires at both ends, and a **crossover** cable swaps the pairs that send and receive. Two switches used to need a crossover cable. Today **auto-MDIX** sorts it out, so a straight cable nearly always works.

## Fiber

Fiber carries light. It reaches further, and electrical noise doesn't disturb it.

| | Multimode (MMF) | Single-mode (SMF) |
|---|---|---|
| Core | wide, 50 or 62.5 µm | very thin, about 9 µm |
| Reach | some hundred meters | many kilometers |
| Use | inside a building | between buildings and cities |
| Usual jacket | aqua or orange | yellow |

The port takes a **transceiver** (SFP, SFP+ and others). Both ends and the fiber must fit together:

| Type | Speed | Light | Fiber |
|---|---|---|---|
| 1000BASE-SX | 1 Gbps | 850 nm | multimode, up to 550 m |
| 1000BASE-LX | 1 Gbps | 1310 nm | single-mode, up to 10 km |
| 10GBASE-SR | 10 Gbps | 850 nm | multimode, up to 400 m on OM4 |
| 10GBASE-LR | 10 Gbps | 1310 nm | single-mode, up to 10 km |

*S* is for short and *L* for long. An SR at one end and an LR at the other don't work together.

Most links use two strands, one for each direction. **Transmit must go to receive.** If a new link stays dark, swap the two strands at *one* end.

> [!PITFALL]
> Never look into a fiber or a port. The light is invisible, and it can damage your eyes. And don't touch the end of a connector: a speck of dust is larger than the core of a single-mode fiber.

## The two states

`show interfaces g1/0/1` starts with two words that matter:

| Interface | Line protocol | Usual reason |
|---|---|---|
| up | up | the link works, but look at the counters |
| administratively down | down | someone typed `shutdown` |
| down | down | no cable, wrong fiber, or the other end is off |
| down | down (err-disabled) | the switch closed the port itself |
| up | down | the two ends disagree at layer 2 |

For a whole switch, `show interfaces status` is faster: one line for each port.

## What the counters say

```text
SW1# show interfaces g1/0/7
GigabitEthernet1/0/7 is up, line protocol is up (connected)
  Full-duplex, 100Mb/s, media type is 10/100/1000BaseTX
     0 runts, 0 giants, 0 throttles
     4433 input errors, 4419 CRC, 0 frame, 0 overrun, 0 ignored
     0 output errors, 0 collisions, 1 interface resets
     0 babbles, 0 late collision, 0 deferred
```

| Counter | Counts | Points at |
|---|---|---|
| **CRC** | frames whose checksum is wrong | cable, connector, transceiver, noise |
| **runts** | frames under 64 bytes | duplex mismatch, bad network card |
| **giants** | frames that are too long | different MTU, bad network card |
| **input errors** | the sum of these and some more | look at the single ones |
| **collisions** | two sent at the same time | normal at half duplex, wrong at full |
| **late collisions** | a collision after the first 64 bytes | duplex mismatch, or a cable that is too long |
| **output drops** | frames for which the queue had no room | too much traffic, not a broken cable |

A counter alone says little: the errors may be a year old. So set it back and look again:

```text
SW1# clear counters g1/0/7
SW1# show interfaces g1/0/7 | include CRC|collision
```

If the number grows, the problem is there now.

In the example above, the link runs at 100 Mbps although both ends can do 1 Gbps, and CRC errors pile up. Gigabit needs all four pairs of wires, and 100 Mbps only two. So a wire is probably broken: replace the cable.

## Speed and duplex

At **half duplex**, only one side may send at a time. At **full duplex**, both send whenever they want. Both ends must agree, and normally they work it out with **autonegotiation**.

The classic fault: one end is fixed to 100 Mbps and full, and the other is on auto. The fixed end doesn't negotiate. The auto end can sense the speed, but not the duplex, and takes **half**.

- The link is up, and ping works.
- Under load it crawls.
- The half-duplex side counts **late collisions**, and the full-duplex side **CRC errors and runts**.

```text
SW1(config)# interface g1/0/7
SW1(config-if)# speed auto
SW1(config-if)# duplex auto
```

Leave both ends on auto. If a device can't negotiate, fix **both** ends to the same values. CDP reports a duplex mismatch between Cisco devices in the log.

Different *speeds* are easier to see: fixed to different values, the link doesn't come up at all.

## A port that shut itself down

**err-disabled** means that a protection feature closed the port:

```text
SW1# show interfaces status err-disabled
Port         Name       Status       Reason               Err-disabled Vlans
Gi1/0/9      Desk 9     err-disabled bpduguard
```

| Reason | Why |
|---|---|
| `bpduguard` | someone connected a switch to a user port |
| `psecure-violation` | port security saw an unknown MAC address |
| `udld` | a fiber works in one direction only |
| `link-flap` | the link went up and down too often |

1. Remove the cause.
2. Then `shutdown` and `no shutdown` on the port.

If the cause is still there, the port closes again at once. `errdisable recovery cause bpduguard` lets the switch try again by itself, after 300 seconds.

## Weak light

Many transceivers measure their own light:

```text
SW1# show interfaces te1/1/1 transceiver detail
```

Compare the **receive power** with the limits in the same output. Too low means: a dirty connector, a fiber that is bent too much, or a weak sender at the other end. Clean first, with the right tools.

## In which order?

1. `show interfaces status`: connected, notconnect, disabled or err-disabled?
2. `show interfaces`: speed, duplex, and which counters grow?
3. Replace the patch cable. It is cheap, and very often the cause.
4. Try another port, then another transceiver.
5. Test the cable in the wall.

Change **one thing at a time**. Otherwise you won't know what it was.

## Check yourself

:::answer Port A counts late collisions, and port B at the other end counts CRC errors. Both are up. What is it?
A duplex mismatch. A runs at half duplex, and B at full.
:::

:::answer Two buildings are 3 km apart. You have 10GBASE-SR transceivers and single-mode fiber. Does it work?
No. SR is for multimode and a few hundred meters. Use 10GBASE-LR at both ends.
:::

:::answer A port has many output drops, and no CRC errors. Do you replace the cable?
No. Too much traffic wants to leave through this port. Look at what uses it, and think about more bandwidth or QoS.
:::
