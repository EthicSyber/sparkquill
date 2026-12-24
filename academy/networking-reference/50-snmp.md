---
title: SNMP
group: Operations
summary: How monitoring reads routers and switches, with managers and agents, MIBs and OIDs, traps and informs, and a safe version 3 setup.
decks: [network-operations]
labs: [cisco-monitoring]
tags: [device-management, cisco-ios, snmp, ccna]
---
You can't log in to every switch each morning to see how it feels. **SNMP** lets a monitoring system ask all of them, all the time: Is the port up? How full is the link? How hot is it?

## The parts

| Part | What it is |
|---|---|
| **Manager** (NMS) | the monitoring system: it asks, stores and draws |
| **Agent** | the software on the device that answers |
| **OID** | the number of one value, such as 1.3.6.1.2.1.1.5 for the device's name |
| **MIB** | the book that gives those numbers names and meaning |

The OIDs form a tree. If the manager doesn't have the right MIB, it still gets the value, but you see a number and not a name.

## The messages

| Message | From | Port | Does |
|---|---|---|---|
| **Get**, GetNext, GetBulk | manager | UDP 161 | reads one value, the next one, or many |
| **Set** | manager | UDP 161 | changes a value |
| **Trap** | agent | UDP 162 | reports something, once, without an answer |
| **Inform** | agent | UDP 162 | reports something, and repeats it until the manager confirms |

You need both directions. *Asking* finds slow changes, such as a link that fills up. A *trap* tells you at once that a port went down. But a device without power sends nothing, so the manager must keep asking too.

A trap can get lost on the way, and nobody notices. An inform costs a little more, and is safer.

## From counters to a graph

An interface counts bytes, and the number only goes up. The manager reads it twice and calculates:

**rate = (second − first) × 8 ÷ seconds**

First 1,000,000,000 bytes, and 300 seconds later 4,750,000,000 bytes: 3,750,000,000 × 8 ÷ 300 = 100,000,000. That is 100 Mbps.

> [!PITFALL]
> The old counters have 32 bits. On a full 1 Gbps link they start again from zero after about 34 seconds, and the graph shows nonsense. Use the 64-bit counters (`ifHCInOctets`), which need version 2c or 3.

## Three versions

| Version | Who may ask | Encrypted |
|---|---|---|
| 1 | whoever knows the **community** | no |
| 2c | the same | no |
| **3** | a **user** | yes, if you want |

A community is a password that travels in plain text with every question. Version 3 has three levels:

| Level | Checks the sender | Encrypts |
|---|---|---|
| noAuthNoPriv | only a user name | no |
| authNoPriv | yes | no |
| **authPriv** | yes | yes |

Use authPriv, with SHA and AES.

## Version 3 on IOS

```text
R1(config)# ip access-list standard NMS
R1(config-std-nacl)# permit host 10.0.99.41
R1(config-std-nacl)# exit
R1(config)# snmp-server group OPS v3 priv access NMS
R1(config)# snmp-server user monitor OPS v3 auth sha Auth-Phrase-1 priv aes 128 Priv-Phrase-2
R1(config)# snmp-server host 10.0.99.41 version 3 priv monitor
R1(config)# snmp-server enable traps snmp linkdown linkup
R1(config)# snmp-server location Branch 7, rack 2
```

1. The access list says who may ask at all.
2. The **group** sets the level, and what its users may do. Without a `write` view they can only read.
3. The **user** belongs to the group and has two passwords: one to prove who it is, one to encrypt.
4. The **host** line says where traps go. Without it, nothing is sent.
5. Name the traps you want. Without names, the device sends every kind it knows.

Newer IOS XE versions also offer `sha-2 256` in place of `sha`.

> [!NOTE]
> `show running-config` doesn't show version 3 users. Look with `show snmp user`.

## Version 2c, if there is no other way

```text
R1(config)# snmp-server community Quill-RO ro NMS
R1(config)# snmp-server host 10.0.99.41 version 2c Quill-RO
```

- `ro` is read only. With `rw`, anybody who learns the word can change the device.
- Never use `public` or `private`. Those are the first two that attackers try.
- Keep the access list at the end.

## Check it

| Command | Shows |
|---|---|
| `show snmp` | counters, also for wrong communities |
| `show snmp user` | version 3 users and their level |
| `show snmp group` | groups, levels and access lists |
| `show snmp host` | where traps go |

## The manager gets no answer

A wrong community or user usually gives no error. The question just stays without an answer. So check in this order:

1. Does the manager reach the device with ping?
2. Same version on both sides?
3. Community, or user, level and both passwords?
4. Does the access list allow the manager's address?
5. Does a firewall on the way let UDP 161 through? For traps, it is 162 in the other direction.

## Check yourself

:::answer Ping works, the community is right, and only one new monitoring server gets no answer. What do you look at?
The access list at the end of the community or group. It probably doesn't have the new server's address.
:::

:::answer Traps are set up and work. Why does the manager still ask every few minutes?
A trap can get lost, and a device without power can't send one. Also, graphs need regular values.
:::

:::answer Which level hides the values from someone who listens on the network?
Only authPriv.
:::
