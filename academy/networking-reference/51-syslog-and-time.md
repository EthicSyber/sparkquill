---
title: Syslog and the right time
group: Operations
summary: Reading a log message part by part, the eight severity levels, facilities, sending logs to a server, and NTP.
decks: [network-operations, network-design]
labs: [cisco-monitoring]
tags: [device-management, troubleshooting, cisco-ios, syslog, ntp, ccna]
---
Routers and switches write down what happens to them. If you can read these messages, many faults explain themselves.

## One message, part by part

```text
*Dec 23 02:14:07.118: %LINK-3-UPDOWN: Interface GigabitEthernet0/1, changed state to down
```

| Part | Here | Meaning |
|---|---|---|
| Time | `*Dec 23 02:14:07.118` | when |
| **Facility** | `LINK` | which part of IOS reports |
| **Severity** | `3` | how serious, from 0 to 7 |
| **Mnemonic** | `UPDOWN` | a short name for the event |
| Description | the rest | what happened, in words |

If you don't know a message, search for `LINK-3-UPDOWN`. Interface names and addresses are different on every device, but this part isn't.

A **star** before the time means that the clock was never set properly. A **dot** means that it was, but has lost its time server.

## The eight levels

| Level | Name | Meaning |
|---|---|---|
| 0 | emergencies | the system can't be used |
| 1 | alerts | act at once |
| 2 | critical | a critical condition |
| 3 | errors | something failed |
| 4 | warnings | something may fail |
| 5 | notifications | normal, but worth knowing |
| 6 | informational | just information |
| 7 | debugging | output of `debug` |

A **lower** number is **more** serious. A sentence for the order: *Every Awesome Cisco Engineer Will Need Ice cream Daily*.

When you set a level, you get that one **and everything more serious**. `warnings` means 0 to 4.

## Where messages go

| Place | Command | Good to know |
|---|---|---|
| Console | on by default | a flood of messages can slow the device |
| SSH session | `terminal monitor` | only for this session |
| Buffer in memory | `logging buffered 16384` | read with `show logging`, gone after a restart |
| **Syslog server** | `logging host 10.0.99.40` | keeps everything, over UDP 514 |

```text
R1(config)# service timestamps log datetime msec
R1(config)# logging buffered 16384 informational
R1(config)# logging host 10.0.99.40
R1(config)# logging trap warnings
```

`logging trap` sets the level for the **server** only. It has nothing to do with SNMP traps. The default is informational, so 0 to 6.

On the console, add `logging synchronous`. Then a message doesn't break the line that you are typing.

> [!NOTE]
> UDP doesn't check if a message arrives. A missing message on the server doesn't prove that nothing happened.

## The other facility

The word *facility* has a second meaning. For the **server**, it is a label that says which kind of system sent the message, so that it can sort. Cisco devices use `local7` unless you change it:

```text
R1(config)# logging facility local5
```

On the wire, both are packed into one number: facility × 8 + severity. local7 is 23, so a level 5 message starts with `<189>`: 23 × 8 + 5.

## Messages worth knowing

| Message | What happened |
|---|---|
| `%LINK-3-UPDOWN` | the interface itself went up or down |
| `%LINEPROTO-5-UPDOWN` | the link layer on it went up or down |
| `%LINK-5-CHANGED` ... administratively down | someone typed `shutdown` |
| `%SYS-5-CONFIG_I` | someone changed the configuration: who, and from where |
| `%SYS-5-RESTART` | the device started again |
| `%OSPF-5-ADJCHG` | an OSPF neighbor came or went |
| `%HSRP-5-STATECHANGE` | another router became active |
| `%IP-4-DUPADDR` | two devices have the same address |
| `%PM-4-ERR_DISABLE` | the switch shut a port to protect itself |
| `%PORT_SECURITY-2-PSECURE_VIOLATION` | an unknown MAC address on a protected port |

## Read a story

```text
02:13:51 %SYS-5-CONFIG_I: Configured from console by ops on vty0 (10.0.99.31)
02:14:07 %LINK-3-UPDOWN: Interface GigabitEthernet0/1, changed state to down
02:14:08 %LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/1, changed state to down
02:14:09 %OSPF-5-ADJCHG: Process 1, Nbr 203.0.113.1 on GigabitEthernet0/1 from FULL to DOWN
```

Look for the **first** message of the group, not the loudest. OSPF lost its neighbor *because* the interface went down. And seconds before, someone was changing the configuration. That is the person to ask.

## The right time

You can only put the messages of two devices in order if their clocks agree. **NTP** takes care of that:

```text
R1(config)# ntp server 10.0.99.5
R1(config)# clock timezone CET 1 0
R1# show ntp status
R1# show ntp associations
```

- The **stratum** says how far a clock is from a reference such as GPS. 1 is right next to it, and each step adds one. **16** means: not synchronized.
- In `show ntp associations`, the `*` marks the server that the device follows.
- The first synchronization can take some minutes.
- NTP uses UDP port 123.

In a company with several time zones, use UTC on all devices.

## Check yourself

:::answer You set `logging trap errors`, and the server never shows `%LINEPROTO-5-UPDOWN`. Why?
Errors is level 3, so only 0 to 3 are sent. The message has level 5.
:::

:::answer You log in with SSH, someone pulls a cable, and you see nothing. What do you type?
`terminal monitor`. Or look back with `show logging`.
:::

:::answer Two routers log the same failure four minutes apart. Which one saw it first?
You can't tell until you know that both have the right time. Check `show ntp status` on both.
:::
