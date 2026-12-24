---
title: Access lists
group: Security
summary: How an IPv4 access list is read, wildcard masks, standard and extended lists, where to place them, and how to edit one.
decks: [access-lists-and-vpns, ccna-security, ccna-routing]
labs: [cisco-secure-access, cisco-access-lists]
tags: [network-security, cisco-ios, acl, ccna]
---
An **access list** (ACL) is a list of rules that permit or deny packets. A router also uses such lists to *pick* traffic for other jobs, such as NAT.

## Three rules

1. **From top to bottom.** The router starts at the first line.
2. **The first match decides.** It doesn't read on.
3. **The end is "deny everything".** You don't see that line, but it is always there.

So put the special cases above the general ones. A list with only `deny` lines blocks everything.

## Wildcard masks

A wildcard mask says which bits must match: **0 means "must match", 1 means "doesn't matter"**. For one subnet, take 255.255.255.255 and subtract the mask:

| You want | Mask | Wildcard | Write |
|---|---|---|---|
| 10.1.1.0/24 | 255.255.255.0 | 0.0.0.255 | `10.1.1.0 0.0.0.255` |
| 10.1.1.64/28 | 255.255.255.240 | 0.0.0.15 | `10.1.1.64 0.0.0.15` |
| one host | 255.255.255.255 | 0.0.0.0 | `host 10.1.1.5` |
| everyone | 0.0.0.0 | 255.255.255.255 | `any` |

For a range of networks, subtract the first address from the last. 172.16.0.0 to 172.16.31.255 gives `0.0.31.255`, so one line covers 32 networks:

```text
R1(config)# access-list 10 permit 172.16.0.0 0.0.31.255
```

> [!PITFALL]
> This only works if the range is a real block. Its size must be a power of two, and it must start at a multiple of that size.

## Two kinds

| | Standard | Extended |
|---|---|---|
| Looks at | the source address | protocol, source, destination, ports |
| Numbers | 1 to 99, 1300 to 1999 | 100 to 199, 2000 to 2699 |
| Place it | close to the **destination** | close to the **source** |

A standard list doesn't know where a packet is going. Near the source it would block too much. An extended list is exact, so stop the traffic early and save the bandwidth.

## A standard list

"The guests in 10.1.50.0/24 can't reach the server network. Everyone else can."

```text
R1(config)# ip access-list standard NO-GUESTS
R1(config-std-nacl)# deny 10.1.50.0 0.0.0.255
R1(config-std-nacl)# permit any
R1(config-std-nacl)# exit
R1(config)# interface g0/2
R1(config-if)# ip access-group NO-GUESTS out
```

G0/2 is the interface to the servers. **In** and **out** are seen from the router: *out* is a packet that leaves through this interface.

## An extended list

"Staff in 10.1.10.0/24 may only use HTTPS on the server 10.1.80.5, and may ping it."

```text
R1(config)# ip access-list extended STAFF-IN
R1(config-ext-nacl)# permit tcp 10.1.10.0 0.0.0.255 host 10.1.80.5 eq 443
R1(config-ext-nacl)# permit icmp 10.1.10.0 0.0.0.255 host 10.1.80.5 echo
R1(config-ext-nacl)# deny ip 10.1.10.0 0.0.0.255 host 10.1.80.5 log
R1(config-ext-nacl)# permit ip any any
R1(config-ext-nacl)# exit
R1(config)# interface g0/0
R1(config-if)# ip access-group STAFF-IN in
```

The order is always action, protocol, source, destination. A port after the destination is the destination port, and that is nearly always the one you mean.

There is one list per interface, per direction. A new `ip access-group` replaces the old one.

## Look at it and change it

```text
R1# show access-lists
Extended IP access list STAFF-IN
    10 permit tcp 10.1.10.0 0.0.0.255 host 10.1.80.5 eq 443 (212 matches)
    20 permit icmp 10.1.10.0 0.0.0.255 host 10.1.80.5 echo
    30 deny ip 10.1.10.0 0.0.0.255 host 10.1.80.5 log (8 matches)
    40 permit ip any any (1507 matches)
```

Use the numbers to add or remove a line:

```text
R1(config)# ip access-list extended STAFF-IN
R1(config-ext-nacl)# no 20
R1(config-ext-nacl)# 15 permit tcp 10.1.10.0 0.0.0.255 host 10.1.80.5 eq 80
```

A numbered list can be changed the same way: `ip access-list standard 5`. But `no access-list 5` removes the **whole** list.

The match counters are your best tool. A line that never counts is in the wrong place, or on the wrong interface.

> [!NOTE]
> A list on an interface doesn't filter packets that the router itself sends out. For logins to the router, use `access-class` on the VTY lines.

## Check yourself

:::answer A list has `permit ip any any` first, then `deny ip host 10.1.1.9 any`. Is 10.1.1.9 blocked?
No. The first line already matched.
:::

:::answer Which wildcard covers 192.168.4.0/22?
`0.0.3.255`.
:::

:::answer You put a list with one deny line on an interface, and everything stops. Why?
Because of the hidden "deny everything" at the end. Add `permit ip any any`, or `permit any` in a standard list.
:::
