---
title: DHCP
group: Network services
summary: The four messages, a DHCP server on a router, the relay with ip helper-address, and why a PC gets no address.
decks: [ip-services, ccna-routing, ccna-labs]
labs: [cisco-router-on-a-stick, cisco-dhcp-relay]
tags: [network-services, cisco-ios, dhcp, ccna]
---
DHCP gives a host its address, mask, default gateway and DNS server. Servers and network devices usually get fixed addresses. Everyone else gets one from DHCP.

## Four messages: DORA

| Step | From | Message | Sent to |
|---|---|---|---|
| **D**iscover | client | is there a DHCP server? | everybody |
| **O**ffer | server | you can have 10.0.1.15 | the client |
| **R**equest | client | I take that one | everybody |
| **A**cknowledge | server | it's yours for 8 hours | the client |

The Request goes to everybody so that other servers hear that their offer wasn't taken. The client listens on UDP port 68 and the server on 67.

> [!NOTE]
> Offer and Acknowledge are usually unicast. A client that can't take a unicast before it has an address sets a flag, and the server answers with a broadcast.

Halfway through the lease, the client asks the same server to renew it.

## A server on a router

```text
R1(config)# ip dhcp excluded-address 10.0.1.1 10.0.1.9
R1(config)# ip dhcp pool VLAN10
R1(dhcp-config)# network 10.0.1.0 255.255.255.0
R1(dhcp-config)# default-router 10.0.1.1
R1(dhcp-config)# dns-server 10.0.1.5
R1(dhcp-config)# domain-name example.com
R1(dhcp-config)# lease 0 8 0
```

- Exclude the fixed addresses **first**. Otherwise a PC may get the address of your printer.
- `lease 0 8 0` is days, hours, minutes. The default is one day.
- `option 150 ip 10.0.3.66` tells Cisco phones where their TFTP server is.

```text
R1# show ip dhcp binding
R1# show ip dhcp pool
R1# show ip dhcp conflict
```

*Conflict* lists addresses that were already in use when the server wanted to give them out.

## A server somewhere else: the relay

The first message is a broadcast, and routers don't forward broadcasts. If the server is in another subnet, the router next to the *clients* has to pass the message on:

```text
SW1(config)# interface vlan 10
SW1(config-if)# ip address 10.0.1.1 255.255.255.0
SW1(config-if)# ip helper-address 10.0.3.8
```

1. The PC's broadcast reaches interface VLAN 10.
2. The router sends it as unicast to 10.0.3.8, and writes its own address, 10.0.1.1, in a field called **giaddr**.
3. The server sees 10.0.1.1, picks the pool for that subnet, and answers the router.
4. The router hands the answer to the PC.

> [!PITFALL]
> The helper address goes on the clients' interface, not on the one towards the server.

## A router as a client

On an internet line, the provider often gives out the address:

```text
R1(config)# interface g0/1
R1(config-if)# ip address dhcp
R1(config-if)# no shutdown
```

`show ip interface brief` then says `DHCP` in the **Method** column. The router usually gets a default route as well.

## A PC gets no address

It shows 169.254.something. Check in this order:

1. The port: is it up, and in the right VLAN?
2. The trunk: does it carry that VLAN?
3. The gateway: is the interface up, and does it have the right helper address?
4. The server: does the pool have free addresses, and does its `network` match?
5. DHCP snooping: is the port towards the server trusted?

If other PCs in the same VLAN work, look at steps 1 and 4. If the whole VLAN fails, start with 2 and 3.

## Check yourself

:::answer How does a server with ten pools know which one to use?
From the giaddr, the address of the relay's interface in the clients' subnet.
:::

:::answer PCs get an address and reach each other, but nothing else. What is missing?
Probably `default-router` in the pool, or it is wrong.
:::
